"""Offline integration example: measured ENU poses + BLE RSSI, no Anchor input.

This module is deliberately separate from InventoryEngine and its HTTP contract.
Only the Python standard library and NumPy are required by the handoff bundle.
"""
import bisect
from collections import deque
import csv
import hashlib
import json
import math
from pathlib import Path
import numpy as np


def finite(value, name):
    value = float(value)
    if not math.isfinite(value):
        raise ValueError(f'{name} must be finite')
    return value


class SimulationRecorder:
    """Call gnss() and ble() at the two existing simulator callbacks."""
    def __init__(self, directory, *, origin='gazebo', position_kind='gnss'):
        if origin not in ('gazebo', 'synthetic') or position_kind not in ('gnss', 'fused', 'ideal_reference'):
            raise ValueError('Declare origin and position_kind explicitly')
        self.directory = Path(directory)
        self.directory.mkdir(parents=True, exist_ok=False)
        self.last_pose = -math.inf
        self.last_ble = -math.inf
        self.handles = []
        for name, fields in [('gnss.csv', ['t_s','x_m','y_m','z_m','fix','sigma_m']),
                             ('ble.csv', ['t_s','device_id','rssi_dbm'])]:
            handle = (self.directory/name).open('x', newline='', encoding='utf-8')
            self.handles.append(handle)
            writer = csv.writer(handle)
            writer.writerow(fields)
            setattr(self, 'pose_writer' if name == 'gnss.csv' else 'ble_writer', writer)
        (self.directory/'metadata.json').write_text(json.dumps({
            'kind':'gnss-ble-recording-v1', 'origin':origin, 'source':'simulation',
            'position_kind':position_kind, 'frame':'ENU_m', 'clock':'simulation_seconds',
            'height_reference':'same_local_origin'}, indent=2), encoding='utf-8')

    def gnss(self, t_s, x_m, y_m, z_m, *, fix, sigma_m):
        values = [finite(v, 'GNSS') for v in (t_s,x_m,y_m,z_m,sigma_m)]
        if type(fix) is not bool or values[-1] < 0 or values[0] <= self.last_pose:
            raise ValueError('GNSS time must increase, fix is bool, sigma is nonnegative')
        self.pose_writer.writerow([*values[:4], int(fix), values[4]])
        self.handles[0].flush()
        self.last_pose = values[0]

    def ble(self, t_s, device_id, rssi_dbm):
        t, r = finite(t_s, 'BLE time'), finite(rssi_dbm, 'RSSI')
        if not isinstance(device_id, str) or not device_id or not -127 <= r <= 20 or t < self.last_ble:
            raise ValueError('BLE requires an ID, chronological time and valid RSSI')
        self.ble_writer.writerow([t,device_id,r])
        self.handles[1].flush()
        self.last_ble = t

    def close(self):
        for handle in self.handles:
            handle.close()

    def __enter__(self):
        return self

    def __exit__(self, *_):
        self.close()


def pair_pose(poses, times, t, max_gap_s):
    """Offline bracketing interpolation. No extrapolation or invalid-fix bridging."""
    k = bisect.bisect_left(times, t)
    if k < len(times) and times[k] == t:
        p = poses[k]
        if not p['fix']:
            raise ValueError('GNSS fix invalid')
        return p['xyz'].copy(), p['sigma_m'], 0.0
    if k == 0 or k == len(times):
        raise ValueError('No bracketing GNSS poses')
    p0, p1 = poses[k-1], poses[k]
    gap = times[k]-times[k-1]
    if not p0['fix'] or not p1['fix'] or gap > max_gap_s:
        raise ValueError('GNSS gap too large or fix invalid')
    beta = (t-times[k-1])/gap
    # Conservative isotropic proxy, does not assume independent GNSS errors.
    sigma = max(p0['sigma_m'], p1['sigma_m'])
    return (1-beta)*p0['xyz']+beta*p1['xyz'], sigma, times[k]-t


def solve_target(samples, height_m, *, robust=False, weighted=False, min_baseline_m=1.5):
    """Known-height 3D slant-range residuals, solving only Target X and Y."""
    if len(samples) < 6:
        raise ValueError(f'Need 6 spatial samples; got {len(samples)}')
    q = np.array([v['xyz'] for v in samples], dtype=float)
    d = np.array([v['distance_m'] for v in samples], dtype=float)
    sig = np.array([v['sigma_range_m'] for v in samples], dtype=float)
    gs = np.array([v['sigma_gnss_m'] for v in samples], dtype=float)
    z = finite(height_m, 'Target height')
    if not np.isfinite(q).all() or not np.isfinite(d).all() or np.any(d <= 0):
        raise ValueError('Invalid ranges or GNSS positions')
    if not np.isfinite(sig).all() or not np.isfinite(gs).all() or np.any(sig<0) or np.any(gs<0):
        raise ValueError('Uncertainty must be finite and nonnegative')
    singular = np.linalg.svd(q[:,:2]-q[:,:2].mean(axis=0), compute_uv=False)
    if singular[-1] < 1e-6 or singular[0]/singular[-1] > 100:
        raise ValueError('Collinear or ill-conditioned flight geometry')
    if np.linalg.norm(np.ptp(q[:,:2], axis=0)) < min_baseline_m:
        raise ValueError('Insufficient flight baseline')
    # Difference of squared 3D ranges gives a known-height XY initialization.
    aa = 2*(q[1:,:2]-q[0,:2])
    bb = (d[0]**2-d[1:]**2 + np.sum(q[1:,:2]**2,axis=1)-np.sum(q[0,:2]**2)
          +(z-q[1:,2])**2-(z-q[0,2])**2)
    init = np.linalg.lstsq(aa, bb, rcond=None)[0]
    scales = np.sqrt(sig**2+gs**2+0.75**2) if weighted else np.ones(len(d))
    if not np.isfinite(scales).all() or np.any(scales <= 0):
        raise ValueError('Invalid uncertainty scale')

    def evaluate(x):
        delta = np.column_stack((x-q[:,:2], z-q[:,2]))
        predicted = np.linalg.norm(delta, axis=1)
        if np.any(predicted <= 1e-8):
            raise ValueError('Coincident pose and Target hypothesis')
        residual = predicted-d
        u = residual/scales
        cost = np.sum(np.where(np.abs(u)<=1.5, .5*u*u, 1.5*(np.abs(u)-.75))) if robust else .5*np.sum(u*u)
        return float(cost), residual, delta[:,:2]/predicted[:,None], u

    best = None
    for start in (init, q[:,:2].mean(axis=0)):
        x = start.copy()
        for _ in range(80):
            cost, residual, jac, u = evaluate(x)
            weights = (np.minimum(1, 1.5/np.maximum(np.abs(u), 1e-12)) if robust else np.ones(len(u)))/scales**2
            normal = jac.T@(weights[:,None]*jac)+np.eye(2)*1e-7
            step = np.linalg.solve(normal, jac.T@(weights*residual))
            if not np.isfinite(step).all():
                raise ValueError('Nonfinite solve step')
            if np.linalg.norm(step) < 1e-7:
                break
            accepted = False
            for fraction in (1,.5,.25,.125,.0625,.03125):
                candidate = x-step*fraction
                if evaluate(candidate)[0] <= cost:
                    x = candidate
                    accepted = True
                    break
            if not accepted:
                break
        cost, residual, jac, u = evaluate(x)
        if best is None or cost < best[0]:
            best = (cost,x,residual,jac)
    _, x, residual, jac = best
    info = jac.T@jac
    if np.linalg.cond(info) > 1e8 or not np.isfinite(x).all():
        raise ValueError('Local solution geometry is ill-conditioned')
    return {'x_m':float(x[0]),'y_m':float(x[1]),'z_m':z,
            'residual_rms_m':float(np.sqrt(np.mean(residual**2))),
            'samples':len(samples),'geometry_condition':float(singular[0]/singular[-1])}


def run_recording(directory, config, output):
    root, out = Path(directory), Path(output)
    if out.exists():
        raise ValueError('Output directory must be new')
    meta = json.loads((root/'metadata.json').read_text(encoding='utf-8'))
    if (meta.get('kind') != 'gnss-ble-recording-v1' or meta.get('frame') != 'ENU_m'
            or meta.get('clock') != 'simulation_seconds' or meta.get('source') != 'simulation'
            or meta.get('height_reference') != 'same_local_origin'):
        raise ValueError('Require declared ENU metres and shared simulation clock')
    if meta.get('position_kind') not in ('gnss','fused','ideal_reference') or meta.get('origin') not in ('gazebo','synthetic'):
        raise ValueError('Missing position provenance')
    if set(config)-{'targets','algorithm','max_pose_gap_s','min_baseline_m','max_residual_m','spatial_step_m','window_s'}:
        raise ValueError('Unknown config field')
    targets = config['targets']
    if not isinstance(targets,dict) or not targets:
        raise ValueError('Declare Target IDs and known heights, never Target XY')
    for key, model in targets.items():
        if set(model) != {'height_m','p1m_dbm','path_loss_n','rssi_sigma_db'}:
            raise ValueError('Target config accepts height and channel parameters only, not true XY')
        for k,v in model.items():finite(v,k)
        if model['path_loss_n']<=0 or model['rssi_sigma_db']<0:
            raise ValueError('Invalid path-loss model')
    algorithm = config.get('algorithm','baseline')
    if algorithm not in ('baseline','huber','weighted_huber'):
        raise ValueError('Unknown algorithm')
    defaults={'max_pose_gap_s':1.0,'min_baseline_m':1.5,'max_residual_m':2.5,'spatial_step_m':0.15,'window_s':120.0}
    settings={k:finite(config.get(k,v),k) for k,v in defaults.items()}
    if any(v<=0 for v in settings.values()):raise ValueError('Thresholds must be positive')
    poses=[]
    with (root/'gnss.csv').open(encoding='utf-8',newline='') as f:
        rows=csv.DictReader(f)
        if rows.fieldnames!=['t_s','x_m','y_m','z_m','fix','sigma_m']:raise ValueError('GNSS CSV columns mismatch')
        for row in rows:
            t=finite(row['t_s'],'GNSS time');sigma=finite(row['sigma_m'],'sigma')
            if (poses and t<=poses[-1]['t_s']) or row['fix'] not in ('0','1') or sigma<0:raise ValueError('Invalid GNSS row')
            poses.append({'t_s':t,'xyz':np.array([finite(row[k],k) for k in ('x_m','y_m','z_m')]),'fix':row['fix']=='1','sigma_m':sigma})
    times=[p['t_s'] for p in poses]
    with (root/'ble.csv').open(encoding='utf-8',newline='') as f:
        reader=csv.DictReader(f)
        if reader.fieldnames!=['t_s','device_id','rssi_dbm']:raise ValueError('BLE CSV columns mismatch')
        ble=list(reader)
    out.mkdir(parents=True)
    samples={key:deque(maxlen=240) for key in targets};seen=set();states={};previous=-math.inf;processed=0;rejected=0
    with (out/'estimates.jsonl').open('x',encoding='utf-8') as estimates, (out/'matched-samples.csv').open('x',encoding='utf-8',newline='') as matched:
        writer=csv.writer(matched);writer.writerow(['t_s','device_id','x_m','y_m','z_m','rssi_dbm','distance_m','sigma_gnss_m','interpolation_wait_s'])
        for row in ble:
            t=finite(row['t_s'],'BLE time');key=row['device_id'];r=finite(row['rssi_dbm'],'RSSI')
            if t<previous or not -127<=r<=20:raise ValueError('Invalid BLE order or RSSI')
            previous=t
            if key not in targets:continue
            seen.add(key);processed+=1
            state=states.setdefault(key,{'position':None,'position_at':None})
            state.update(t_s=t,device_id=key,quality='insufficient',reason='')
            try:
                xyz, sigma, wait=pair_pose(poses,times,t,settings['max_pose_gap_s'])
                model=targets[key];distance=10**((model['p1m_dbm']-r)/(10*model['path_loss_n']))
                if not math.isfinite(distance) or distance<=0:raise ValueError('Invalid RSSI range')
                sigma_range=math.log(10)/(10*model['path_loss_n'])*distance*model['rssi_sigma_db']
                writer.writerow([t,key,*xyz,r,distance,sigma,wait])
                bank=samples[key]
                while bank and t-bank[0]['t_s']>settings['window_s']:bank.popleft()
                if bank and np.linalg.norm(xyz[:2]-bank[-1]['xyz'][:2])<settings['spatial_step_m']:
                    state['reason']='No new spatial sample; last position retained'
                else:
                    bank.append({'t_s':t,'xyz':xyz,'distance_m':distance,'sigma_range_m':sigma_range,'sigma_gnss_m':sigma})
                    position=solve_target(bank,model['height_m'],robust=algorithm!='baseline',weighted=algorithm=='weighted_huber',min_baseline_m=settings['min_baseline_m'])
                    if position['residual_rms_m']>settings['max_residual_m']:raise ValueError('Range residual above preset limit')
                    state.update(position=position,position_at=t,quality='valid',reason='')
            except (ValueError,OverflowError,np.linalg.LinAlgError) as error:
                state['reason']=str(error)
            rejected+=int(state['quality']!='valid')
            estimates.write(json.dumps({**state,'inventoried':len(seen),'kind':'gnss-ble-target-estimate-v1'},allow_nan=False)+'\n')
    hashes={name:hashlib.sha256((root/name).read_bytes()).hexdigest() for name in ('metadata.json','gnss.csv','ble.csv')}
    summary={'origin':meta['origin'],'position_kind':meta['position_kind'],'algorithm':algorithm,
             'processed_ble':processed,'without_new_valid_solution':rejected,'inventoried':len(seen),
             'expected':len(targets),'final':states,'input_sha256':hashes,'config':config,
             'limitations':['Offline interpolation waits for the next GNSS pose.','No Target XY enters the solver.','Not the existing HTTP or replay schema.','Position validity is a model gate, not proven location accuracy.']}
    (out/'summary.json').write_text(json.dumps(summary,indent=2,allow_nan=False),encoding='utf-8')
    return summary


def main():
    import argparse
    parser=argparse.ArgumentParser(description='Offline GNSS + BLE Target integration example')
    parser.add_argument('recording');parser.add_argument('--config',required=True);parser.add_argument('--output',required=True)
    args=parser.parse_args()
    result=run_recording(args.recording,json.loads(Path(args.config).read_text(encoding='utf-8')),args.output)
    print(json.dumps({'origin':result['origin'],'algorithm':result['algorithm'],'inventoried':result['inventoried'],'output':args.output}))


if __name__=='__main__':main()
