"""Generate an explicitly synthetic contract fixture; NOT estimator accuracy evidence."""
import argparse,copy,json,sys
from pathlib import Path
import numpy as np
sys.path.insert(0,str(Path(__file__).resolve().parents[2]/'src'))
from ble_inventory.gazebo_replay import convert
from reference_ekf import cv_predict

def fixture():
    metadata={'kind':'gazebo-web-recording-v1','origin':'synthetic',
              'run_id':'moving-contract-fixture-001','frame_id':'ENU_m_example',
              'bounds_m':[0,0,50,50],'start_utc_s':1797033600,
              'scanner_id':'UAV01','target_ids':['T01','T02'],'ttl_s':3,
              'position_kind':'ideal_reference','estimator':'contract-fixture-not-performance',
              'extensions':['moving-target-uncertainty-v1'],
              'georeference':{'latitude_deg':23.450583,'longitude_deg':120.285399,'height_m':7.,
                              'rotation_deg':25.,'transform_id':'example-rot25','source':'simulation'},
              'versions':{'purpose':'Illustrative chosen initial state/P, then analytic CV prediction; no Gazebo or RSSI tracking run'}}
    x=np.array([20.,20.,.4,.2]);P=np.diag([4.,2.25,.25,.25]);P[0,1]=P[1,0]=1.2
    rows=[]
    for t in (0.,2.,4.,6.):
        if 0<t<=4:x,P=cv_predict(x,P,2.,.3)
        epoch=min(t,4.)
        tracking={'model':'cv_contract_fixture_v1','phase':'updated' if t==0 else 'predicted' if t<=4 else 'lost',
                  'state_t_s':epoch,'last_update_t_s':0.,'prediction_horizon_s':4.,'velocity_mps':x[2:].tolist()}
        uncertainty=None if t>4 else {'kind':'gaussian_xy_covariance','probability':.95,
                  'frame_id':metadata['frame_id'],'at_t_s':epoch,'covariance_xy_m2':P[:2,:2].tolist(),
                  'method':tracking['model'],'calibration':'model_only'}
        target={'id':'T01','quality':'valid' if t==0 else 'stale','position_t_s':epoch,
                'last_seen_t_s':0.,'rssi_dbm':-70.,'position':{'x_m':float(x[0]),'y_m':float(x[1]),'z_m':1.45},
                'tracking':tracking,'uncertainty':uncertainty,'reason':'Synthetic interface fixture, not estimated accuracy'}
        scanner={'id':'UAV01','quality':'valid','position_t_s':t,'last_seen_t_s':t,
                 'position':{'x_m':5.+t,'y_m':8.,'z_m':15.}}
        rows.append({'t_s':t,'scanner':scanner,'targets':[target,{'id':'T02','quality':'unseen'}]})
    return metadata,rows

def main():
    parser=argparse.ArgumentParser(description=__doc__);parser.add_argument('--output',type=Path,required=True);args=parser.parse_args()
    if args.output.exists():raise SystemExit('Choose a new output directory; existing evidence is not overwritten')
    metadata,rows=fixture();replay=convert(metadata,rows);args.output.mkdir(parents=True)
    for name,data in [('metadata.json',metadata),('example-replay.json',replay)]:
        (args.output/name).write_text(json.dumps(data,ensure_ascii=False,indent=2,allow_nan=False),encoding='utf-8')
    (args.output/'snapshots.jsonl').write_text('\n'.join(json.dumps(r,ensure_ascii=False,allow_nan=False) for r in rows)+'\n',encoding='utf-8')
    print(f'Created 4 synthetic contract frames: updated -> predicted -> predicted -> lost in {args.output}')
if __name__=='__main__':main()
