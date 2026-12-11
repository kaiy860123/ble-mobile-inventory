"""Surveyed-marker capture and RSSI-difference localization; no Anchor XY input.

Grid likelihood/intercept elimination adapted from the member's locate_targets.py
(SHA256 65af53b6fce836ce71c90b8ffd82a062ad6b8ec488d4ae9f5dc6724742a99b6c).
Original numerical baseline retained, with explicit geometry, provenance and regions.
"""
import collections
import copy
import csv
import hashlib
import io
import json
import math
import os
import re
import statistics
import time
import uuid
import zipfile
from pathlib import Path

import numpy as np
from .contracts import validate_batch

POINT_IDS = [f"P{i:02}" for i in range(1, 13)]


class MarkerConflict(ValueError):
    pass


def number(value, name, low, high):
    if type(value) not in (int, float) or not math.isfinite(value) or not low <= value <= high:
        raise ValueError(f"{name} 必須為 {low} 至 {high} 的有限數值")
    return float(value)


def default_settings(ids):
    return {"kind": "marker-demo-settings-v1", "bounds_m": [0., 0., 10., 8.], "grid_m": .1,
            "points": [{"id": p, "x_m": None, "y_m": None, "z_m": None} for p in POINT_IDS],
            "survey_confirmed": False, "target_height_m": None, "beacon_heights_m": {},
            "n": 2., "sigma_db": 4.5, "model_status": "assumed", "model_note": "未校正工程假設",
            "duration_s": 10., "settle_s": 1., "skip_end_s": 0., "region_mass": .9,
            "other_ble_static_assumed": True, "other_ble_height_m": 1.,
            "sampling_mode": "fixed", "min_valid_seconds": 4,
            "stable_window_s": 4, "stable_std_db": 2.5, "stable_drift_db": 2., "stable_fraction": 1.}


def geometry(xy):
    q = np.asarray(xy, dtype=float)
    if len(q) < 3 or len(np.unique(q, axis=0)) < 3:
        raise ValueError("至少需要三個不同位置")
    singular = np.linalg.svd(q-q.mean(axis=0), compute_uv=False)
    if singular[-1] < 1e-6 or singular[0]/singular[-1] > 100:
        raise ValueError("採樣位置共線或幾何過差，不能求唯一位置")
    return float(singular[0]/singular[-1])


def validate_settings(value, ids):
    base = default_settings(ids)
    # Accept the saved first-release settings without discarding the user's survey.
    if isinstance(value,dict):
        value={**{k:base[k] for k in ('sampling_mode','min_valid_seconds','stable_window_s','stable_std_db','stable_drift_db','stable_fraction','other_ble_static_assumed','other_ble_height_m')},**value}
    if not isinstance(value, dict) or set(value) != set(base) or value.get("kind") != base['kind']:
        raise ValueError("貼紙設定欄位不符；不接受發射器真值XY")
    v = copy.deepcopy(value)
    if type(v['survey_confirmed']) is not bool:
        raise ValueError("survey_confirmed 必須是布林值")
    if not isinstance(v['bounds_m'], list) or len(v['bounds_m']) != 4:
        raise ValueError("教室邊界需四個數值")
    v['bounds_m'] = [number(x, '邊界', -10000, 10000) for x in v['bounds_m']]
    x0, y0, x1, y1 = v['bounds_m']
    if not .5 <= x1-x0 <= 100 or not .5 <= y1-y0 <= 100:
        raise ValueError("教室長寬須為0.5至100公尺，最大值須大於最小值")
    v['grid_m'] = number(v['grid_m'], '格點間距', .05, 1.)
    if math.ceil((x1-x0)/v['grid_m'])*math.ceil((y1-y0)/v['grid_m']) > 20000:
        raise ValueError("格點超過20000個，請加大格點間距")
    if not isinstance(v['points'], list) or len(v['points']) != 12:
        raise ValueError("必須保留P01至P12共12點")
    found = {}
    for p in v['points']:
        if not isinstance(p, dict) or set(p) != {'id', 'x_m', 'y_m', 'z_m'} or p['id'] not in POINT_IDS or p['id'] in found:
            raise ValueError("貼紙ID必須唯一且為P01至P12")
        for axis in ('x_m', 'y_m', 'z_m'):
            if p[axis] is not None:
                p[axis] = number(p[axis], axis, 0 if axis == 'z_m' else -10000, 50 if axis == 'z_m' else 10000)
        if p['x_m'] is not None and not x0 <= p['x_m'] <= x1:
            raise ValueError(f"{p['id']} X超出教室邊界")
        if p['y_m'] is not None and not y0 <= p['y_m'] <= y1:
            raise ValueError(f"{p['id']} Y超出教室邊界")
        found[p['id']] = p
    v['points'] = [found[p] for p in POINT_IDS]
    if v['target_height_m'] is not None:
        v['target_height_m'] = number(v['target_height_m'], '發射器高度', 0, 50)
    if not isinstance(v['beacon_heights_m'], dict) or len(v['beacon_heights_m'])>len(ids)+128 or any(k not in ids and not re.fullmatch(r'BLE_[0-9a-f]{12}',k) for k in v['beacon_heights_m']):
        raise ValueError("裝置高度名單不符")
    v['beacon_heights_m'] = {k: number(z, '裝置高度', 0, 50) for k, z in v['beacon_heights_m'].items()}
    if type(v['other_ble_static_assumed']) is not bool:raise ValueError('其他BLE靜止假設必須為布林值')
    v['other_ble_height_m']=number(v['other_ble_height_m'],'其他BLE假設高度',0,50)
    v['n'] = number(v['n'], '路徑損耗n', .5, 5.)
    v['sigma_db'] = number(v['sigma_db'], '模型誤差sigma', 2., 30.)
    v['duration_s'] = number(v['duration_s'], '採樣秒數／自動上限', 5, 180)
    v['settle_s'] = number(v['settle_s'], '安定秒數', 0, 30)
    v['skip_end_s'] = number(v['skip_end_s'], '尾端排除秒數', 0, 30)
    for key,high in [('min_valid_seconds',60),('stable_window_s',30)]:
        val=number(v[key],key,3,high)
        if not val.is_integer():raise ValueError('秒格與窗口須為整數')
        v[key]=int(val)
    for key,low,high in [('stable_std_db',.1,15),('stable_drift_db',.1,15),('stable_fraction',.5,1)]:
        v[key]=number(v[key],key,low,high)
    if v['sampling_mode'] not in ('fixed','auto'): raise ValueError('採樣模式不符')
    if v['duration_s']-v['settle_s']-v['skip_end_s'] < v['min_valid_seconds']:
        raise ValueError("有效採樣時間不足最少實收秒格")
    v['region_mass'] = number(v['region_mass'], '模型權重比例', .5, .99)
    if v['model_status'] not in ('assumed', 'calibrated') or not isinstance(v['model_note'], str) or len(v['model_note']) > 500:
        raise ValueError("模型來源欄位不符")
    if v['model_status'] == 'calibrated' and not v['model_note'].strip():
        raise ValueError("請填寫校正來源；不能只標示已校正")
    if v['survey_confirmed']:
        ready_points(v)
    return v


def ready_points(settings):
    if any(p[a] is None for p in settings['points'] for a in ('x_m', 'y_m', 'z_m')):
        raise ValueError("請先填齊12個貼紙的XIAO天線XYZ")
    xy = [(p['x_m'], p['y_m']) for p in settings['points']]
    if len(set(xy)) != 12:
        raise ValueError("12個貼紙的平面位置不可重複")
    geometry(xy)


def revision(value):
    return hashlib.sha256(json.dumps(value, sort_keys=True, allow_nan=False).encode()).hexdigest()


def atomic_json(path, value):
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    temp = path.with_name(path.name+'.'+uuid.uuid4().hex+'.tmp')
    try:
        with temp.open('x', encoding='utf-8') as f:
            json.dump(value, f, ensure_ascii=False, allow_nan=False, indent=2)
            f.flush()
            os.fsync(f.fileno())
        os.replace(temp, path)
    finally:
        if temp.exists():
            temp.unlink()


def solve_grid(views, settings, height):
    """Member baseline: same views yield same mean and radial RMS; MAP/region added."""
    if len(views) < 6:
        raise ValueError(f"只有{len(views)}個有效貼紙，至少需6點")
    condition = geometry([(v['x_m'], v['y_m']) for v in views])
    height = number(height, '發射器高度', 0, 50)
    x0, y0, x1, y1 = settings['bounds_m']
    nx = math.ceil((x1-x0)/settings['grid_m']-1e-9)
    ny = math.ceil((y1-y0)/settings['grid_m']-1e-9)
    sx, sy = (x1-x0)/nx, (y1-y0)/ny
    cells = np.array([(x0+(i+.5)*sx, y0+(j+.5)*sy) for i in range(nx) for j in range(ny)])
    q = np.array([[v['x_m'], v['y_m'], v['z_m']] for v in views])
    rssi = np.array([v['mean_rssi_dbm'] for v in views])
    distance = np.maximum(np.sqrt(np.sum((cells[:, None, :]-q[None, :, :2])**2, axis=2)+(height-q[:, 2])**2), .1)
    intercepts = rssi[None, :]+10*settings['n']*np.log10(distance)
    p1 = intercepts.mean(axis=1)
    ss = np.sum((intercepts-p1[:, None])**2, axis=1)
    logw = -ss/(2*settings['sigma_db']**2)
    weights = np.exp(logw-logw.max())
    weights /= weights.sum()
    best = int(np.argmax(weights))
    mean = np.sum(weights[:, None]*cells, axis=0)
    rms = float(np.sqrt(np.sum(weights*np.sum((cells-mean)**2, axis=1))))
    order = np.argsort(-weights, kind='stable')
    count = min(len(order), int(np.searchsorted(np.cumsum(weights[order]), settings['region_mass']))+1)
    chosen = order[:count]
    # Include equal-score boundary cells rather than arbitrary tie-breaking a uniform map.
    chosen = np.flatnonzero(weights >= weights[chosen[-1]]*(1-1e-12))
    edge = any(k//ny in (0, nx-1) or k % ny in (0, ny-1) for k in chosen)
    return {'estimate': {'x_m': float(cells[best, 0]), 'y_m': float(cells[best, 1]), 'z_m': height},
            'weighted_mean': {'x_m': float(mean[0]), 'y_m': float(mean[1])},
            'radial_rms_m': rms, 'best_fit_p1_dbm': float(p1[best]),
            'residual_rms_db': float(np.sqrt(ss[best]/len(views))), 'geometry_condition': condition,
            'points_used': len(views), 'point_ids': [v['point_id'] for v in views],
            'region': {'kind': 'conditional_model_weight_region', 'mass_requested': settings['region_mass'],
                       'mass_actual': float(weights[chosen].sum()), 'area_m2': float(len(chosen)*sx*sy),
                       'cell_width_m': sx, 'cell_height_m': sy, 'nx': nx, 'ny': ny,
                       'indices': chosen.tolist(), 'touches_boundary': edge,
                       'room_fraction': float(len(chosen)/len(cells))},
            'status': 'candidate', 'warning': '模型條件候選範圍，非真實涵蓋率保證'+('；區域觸及教室邊界' if edge else '')}


class MarkerDemo:
    def __init__(self, root, ids, scanner_id, clock=None):
        self.root, self.ids, self.scanner_id = Path(root), list(ids), scanner_id
        self.clock = clock or time
        self.settings_file = self.root/'config/marker-demo.local.json'
        self.base = self.root/'data/marker'
        self.pointer = self.base/'current.json'
        self.live = {}
        self.environment = {}
        self.error = ''
        self.active_mono = None
        self.results = None
        self.last_sequence = -1
        self.last_timestamp = None
        value = json.loads(self.settings_file.read_text(encoding='utf-8')) if self.settings_file.exists() else default_settings(ids)
        self.settings = validate_settings(value, ids)
        self.rev = revision(self.settings)
        self.session = None
        if self.pointer.exists():
            sid = json.loads(self.pointer.read_text())['session_id']
            if not re.fullmatch(r'[0-9a-f]{32}', sid):
                raise ValueError("Invalid saved marker session")
            state = json.loads((self.base/sid/'session.json').read_text(encoding='utf-8'))
            if state['settings_revision'] == self.rev:
                self.session = state
                for visit in state['visits']:
                    if visit['status'] == 'sampling':
                        visit.update(status='interrupted', reason='服務重啟，未完成的採樣不納入解算')
                rp = self.directory/'results.json'
                if rp.exists():
                    saved = json.loads(rp.read_text(encoding='utf-8'))
                    if (saved.get('result_revision') == state['result_revision'] and
                            saved.get('data_revision') == state['data_revision']):
                        self.results = saved
                self.persist()
        if self.session is None:
            self.new_session()

    @property
    def directory(self):
        return self.base/self.session['session_id']

    def create_session(self, settings):
        value = {'session_id': uuid.uuid4().hex, 'kind': 'surveyed-marker-session-v1',
                 'source': 'physical', 'position_source': 'surveyed_marker', 'scanner_id': self.scanner_id,
                 'created_at': self.clock.time(), 'settings_revision': revision(settings), 'visits': [],
                 'data_revision': 0, 'result_revision': None}
        folder = self.base/value['session_id']
        folder.mkdir(parents=True, exist_ok=False)
        atomic_json(folder/'settings.json', settings)
        atomic_json(folder/'session.json', value)
        return value

    def persist(self):
        atomic_json(self.directory/'session.json', self.session)

    def active(self):
        return next((v for v in self.session['visits'] if v['status'] == 'sampling'), None)

    def new_session(self):
        if self.session and self.active():
            raise MarkerConflict("請先中止目前採樣")
        value = self.create_session(self.settings)
        atomic_json(self.pointer, {'session_id': value['session_id']})
        self.session, self.results, self.active_mono = value, None, None
        self.error = ''
        self.event('new_session')

    def save_settings(self, value, expected):
        if self.active():
            raise MarkerConflict("採樣中不能修改座標或模型")
        if expected != self.rev:
            raise MarkerConflict("設定已變更，請重新載入")
        value = validate_settings(value, self.ids)
        candidate = self.create_session(value)
        previous = self.settings
        try:
            atomic_json(self.settings_file, value)
            atomic_json(self.pointer, {'session_id': candidate['session_id']})
        except OSError:
            atomic_json(self.settings_file, previous)
            raise
        self.settings, self.rev = value, revision(value)
        self.session, self.results, self.active_mono = candidate, None, None
        self.error = ''
        self.event('settings_saved_new_session')

    def event(self, action, **extra):
        with (self.directory/'events.jsonl').open('a', encoding='utf-8') as f:
            f.write(json.dumps({'timestamp': self.clock.time(), 'event': action, **extra}, ensure_ascii=False, allow_nan=False)+'\n')

    def start_point(self, point, include_environment=False):
        if self.active():
            raise MarkerConflict("已有正在採樣的貼紙")
        if point not in POINT_IDS:
            raise ValueError("未知貼紙ID")
        ready_points(self.settings)
        if not self.settings['survey_confirmed']:
            raise ValueError("請先確認貼紙與教室座標已實測")
        visit = {'id': uuid.uuid4().hex, 'point_id': point, 'status': 'sampling', 'start_utc': self.clock.time(),
                 'duration_s': self.settings['duration_s'], 'settle_s': self.settings['settle_s'],
                 'skip_end_s': self.settings['skip_end_s'], 'accepted_records': 0,
                 'include_environment': bool(include_environment),
                 'stability_ids': self.ids+([e['id'] for e in self.environment_snapshot()] if include_environment else [])}
        self.active_mono = self.clock.monotonic()
        self.session['visits'].append(visit)
        self.results = None
        self.session['result_revision'] = None
        self.session['data_revision'] += 1
        self.persist()
        self.event('point_start', point_id=point, visit_id=visit['id'])

    def abort(self, reason='手動中止，資料保留但不納入'):
        v = self.active()
        if v:
            v.update(status='aborted', reason=reason, end_utc=self.clock.time())
            self.active_mono = None
            self.persist()
            self.event('point_abort', visit_id=v['id'], reason=reason)

    def tick(self):
        v = self.active()
        if not v:
            return
        elapsed = self.clock.monotonic()-self.active_mono
        if abs(self.clock.time()-v['start_utc']-elapsed) > 1:
            self.abort('主機時鐘跳動，本次採樣不納入')
        else:
            stability=self.stability(v)
            v['stability']=stability
            auto_done=self.settings['sampling_mode']=='auto' and elapsed>=5 and stability['stable']
            if elapsed < v['duration_s'] and not auto_done:return
            seconds = collections.defaultdict(set)
            for row in self.rows(v):
                if row['eligible']:
                    seconds[row['device_id']].add(row['second_bin'])
            v.update(status='complete', end_utc=self.clock.time(), valid_seconds_by_device={k: len(vals) for k, vals in seconds.items()},
                     completion_reason='stable' if auto_done else 'time_limit', stable=stability['stable'])
            self.active_mono = None
            self.persist()
            self.event('point_complete', visit_id=v['id'])

    def stability(self,visit):
        now=self.clock.time();bins=collections.defaultdict(list);total=collections.defaultdict(set)
        for row in self.rows(visit):
            if row['eligible']:total[row['device_id']].add(row['second_bin'])
            if row['eligible'] and now-row['timestamp']<=self.settings['stable_window_s']:
                bins[(row['device_id'],row['second_bin'])].append(row['rssi_dbm'])
        details={}
        required_ids=visit.get('stability_ids',self.ids)
        for key in required_ids:
            values=[statistics.median(v) for (d,sec),v in sorted(bins.items()) if d==key]
            enough=len(values)>=self.settings['stable_window_s'] and len(total[key])>=self.settings['min_valid_seconds']
            std=statistics.pstdev(values) if values else None
            half=max(1,len(values)//2)
            drift=abs(statistics.fmean(values[:half])-statistics.fmean(values[-half:])) if values else None
            details[key]={'seconds':len(values),'std_db':std,'drift_db':drift,
                          'stable':bool(enough and std<=self.settings['stable_std_db'] and drift<=self.settings['stable_drift_db'])}
        needed=math.ceil(len(required_ids)*self.settings['stable_fraction'])
        count=sum(v['stable'] for v in details.values())
        return {'stable':count>=needed,'stable_count':count,'required_count':needed,'devices':details,
                'note':'RSSI短窗穩定不代表定位準確；缺測不補值'}

    def ingest_environment(self,event):
        if not isinstance(event,dict) or set(event)!={'id','rssi_dbm','timestamp'}:raise ValueError('Invalid ambient event')
        key=event['id']
        if not isinstance(key,str) or not re.fullmatch(r'BLE_[0-9a-f]{12}',key):raise ValueError('Invalid anonymous ID')
        number(event['rssi_dbm'],'RSSI',-127,20)
        if abs(number(event['timestamp'],'time',0,1e12)-self.clock.time())>2:raise ValueError('Stale ambient event')
        catalog=self.session.setdefault('other_ble_ids',[])
        if key not in catalog and len(catalog)>=128:return
        if key not in self.environment and len(self.environment)>=128:return
        self.environment[key]={'id':key,'rssi_dbm':event['rssi_dbm'],'last_seen':event['timestamp'],
                               'kind':'other_ble','position_status':'教室靜止假設；位置與區域受高度／RSSI模型限制'}
        visit=self.active()
        if visit and visit.get('include_environment',False):
            if key not in catalog:
                catalog.append(key);self.persist()
            host_elapsed=self.clock.monotonic()-self.active_mono
            sample_elapsed=event['timestamp']-visit['start_utc']
            valid=(visit['settle_s']<=host_elapsed<visit['duration_s']-visit['skip_end_s'] and
                   visit['settle_s']<=sample_elapsed<visit['duration_s']-visit['skip_end_s'])
            row={'timestamp':event['timestamp'],'received_utc':self.clock.time(),'device_id':key,
                 'rssi_dbm':event['rssi_dbm'],'eligible':valid,'second_bin':math.floor(sample_elapsed),'kind':'other_ble'}
            with (self.directory/(visit['id']+'.jsonl')).open('a',encoding='utf-8') as f:
                f.write(json.dumps(row,allow_nan=False)+'\n')
            visit['accepted_records']+=int(valid)
            with (self.directory/(visit['id']+'-ambient.jsonl')).open('a',encoding='utf-8') as f:
                f.write(json.dumps(event)+'\n')

    def environment_snapshot(self):
        return [v for v in self.environment.values() if self.clock.time()-v['last_seen']<=10]

    def all_ids(self):
        return self.ids+list(self.session.get('other_ble_ids',[]))

    def ingest(self, batch):
        b = validate_batch(batch)
        if b['source'] != 'physical' or b['scanner_id'] != self.scanner_id:
            raise ValueError("貼紙模式只接受目前接收器的實體觀測")
        if abs(b['timestamp']-self.clock.time()) > 2:
            raise ValueError("USB觀測過時或時鐘不一致")
        if b['sequence'] <= self.last_sequence or (self.last_timestamp is not None and b['timestamp'] < self.last_timestamp):
            raise ValueError("USB觀測重複或倒序")
        self.last_sequence, self.last_timestamp = b['sequence'], b['timestamp']
        self.tick()
        for obs in b['observations']:
            if obs['device_id'] in self.ids:
                self.live[obs['device_id']] = {'rssi_dbm': obs['rssi_dbm'], 'last_seen': b['timestamp']}
        v = self.active()
        if v is None:
            return
        host_elapsed = self.clock.monotonic()-self.active_mono
        sample_elapsed = b['timestamp']-v['start_utc']
        valid = (v['settle_s'] <= host_elapsed < v['duration_s']-v['skip_end_s'] and
                 v['settle_s'] <= sample_elapsed < v['duration_s']-v['skip_end_s'])
        rows = [{'timestamp': b['timestamp'], 'received_utc': self.clock.time(), 'device_id': o['device_id'],
                 'rssi_dbm': o['rssi_dbm'], 'eligible': valid, 'second_bin': math.floor(sample_elapsed),
                 'sequence': b['sequence']} for o in b['observations'] if o['device_id'] in self.ids]
        if rows:
            with (self.directory/(v['id']+'.jsonl')).open('a', encoding='utf-8') as f:
                for row in rows:
                    f.write(json.dumps(row, allow_nan=False)+'\n')
            v['accepted_records'] += sum(r['eligible'] for r in rows)

    def selected_visits(self):
        chosen = {}
        for visit in self.session['visits']:
            if visit['status'] == 'complete':
                chosen[visit['point_id']] = visit
        return chosen

    def rows(self, visit):
        p = self.directory/(visit['id']+'.jsonl')
        return [json.loads(line) for line in p.read_text(encoding='utf-8').splitlines()] if p.exists() else []

    def views(self):
        result = {k: [] for k in self.all_ids()}
        points = {p['id']: p for p in self.settings['points']}
        for pid, visit in self.selected_visits().items():
            bins = collections.defaultdict(list)
            for row in self.rows(visit):
                if row['eligible']:
                    bins[(row['device_id'], row['second_bin'])].append(row['rssi_dbm'])
            for key in result:
                values = [statistics.median(v) for (d, _), v in bins.items() if d == key]
                if len(values) >= self.settings['min_valid_seconds']:
                    p = points[pid]
                    result[key].append({'point_id': pid, 'x_m': p['x_m'], 'y_m': p['y_m'], 'z_m': p['z_m'],
                                        'mean_rssi_dbm': statistics.fmean(values), 'valid_seconds': len(values),
                                        'std_db': statistics.pstdev(values)})
        return result

    def solve(self):
        if self.active():
            raise MarkerConflict("請先完成或中止目前採樣")
        data = self.views()
        results = []
        for key in self.all_ids():
            ambient=key not in self.ids
            height = self.settings['beacon_heights_m'].get(key, self.settings['other_ble_height_m'] if ambient else self.settings['target_height_m'])
            row = {'device_id': key, 'points_used': len(data[key]),'kind':'other_ble' if ambient else 'project',
                   'height_source':'device_override' if key in self.settings['beacon_heights_m'] else 'assumed_other_ble_height' if ambient else 'common_project_height',
                   'static_assumed': self.settings['other_ble_static_assumed'] if ambient else True}
            try:
                if ambient and not self.settings['other_ble_static_assumed']:raise ValueError('未啟用教室設備靜止假設')
                if height is None:
                    raise ValueError("發射器高度尚未設定")
                row.update(solve_grid(data[key], self.settings, height))
                if ambient:row['warning']+='；教室靜止／高度假設；隨機位址變更不合併'
            except ValueError as error:
                row.update(status='insufficient', reason=str(error))
            results.append(row)
        result = {'kind': 'surveyed-marker-estimates-v1', 'source': 'physical', 'session_id': self.session['session_id'],
                  'settings_revision': self.rev, 'data_revision': self.session['data_revision'],
                  'model_status': self.settings['model_status'], 'model_note': self.settings['model_note'],
                  'n': self.settings['n'], 'sigma_db': self.settings['sigma_db'], 'beacons': results,
                  'unknown_beacon_XY_used': False, 'range_label': '模型條件權重候選區域，非實驗涵蓋率保證',
                  'solver': 'member_profile_RSSI_grid_MAP',
                  'original_member_sha256': '65af53b6fce836ce71c90b8ffd82a062ad6b8ec488d4ae9f5dc6724742a99b6c',
                  'implementation_sha256': hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),
                  'aggregation': 'one-second median then equal point mean',
                  'min_spatial_points': 6, 'min_seconds_per_point': self.settings['min_valid_seconds']}
        result['other_ble_assumptions']={'static':self.settings['other_ble_static_assumed'],'common_height_m':self.settings['other_ble_height_m'],
                                         'identity':'private persistent salted address; rotating addresses remain separate'}
        result['result_revision'] = revision(result)
        atomic_json(self.directory/'results.json', result)
        self.results = result
        self.session['result_revision'] = result['result_revision']
        self.persist()
        self.event('solve', result_revision=result['result_revision'])
        return result

    def snapshot(self):
        v = self.active()
        sampling = None
        if v:
            elapsed = max(0., self.clock.monotonic()-self.active_mono)
            sampling = {**v, 'elapsed_s': elapsed, 'remaining_s': max(0, v['duration_s']-elapsed),
                        'phase': 'settling' if elapsed < v['settle_s'] else 'tail' if elapsed >= v['duration_s']-v['skip_end_s'] else 'collecting'}
        summaries = []
        if self.results:
            for r in self.results['beacons']:
                summaries.append({k: val for k, val in r.items() if k != 'region'})
        return {'session_id': self.session['session_id'], 'settings_revision': self.rev,
                'data_revision': self.session['data_revision'], 'result_revision': self.session['result_revision'],
                'sampling': sampling, 'points_complete': sorted(self.selected_visits()),
                'visits': copy.deepcopy(self.session['visits']), 'beacons': [dict(id=k,kind='project', **self.live.get(k, {})) for k in self.ids]+
                   [dict(self.environment.get(k,{'id':k}),kind='other_ble') for k in self.session.get('other_ble_ids',[])],
                'result_summaries': summaries, 'settings': self.settings, 'storage_error': self.error}

    def export(self):
        if self.active():
            raise MarkerConflict("採樣中請等待結束再匯出")
        stream = io.BytesIO()
        def csv_text(header, rows):
            output = io.StringIO(newline='')
            writer = csv.writer(output)
            writer.writerow(header)
            writer.writerows(rows)
            return '\ufeff'+output.getvalue()
        with zipfile.ZipFile(stream, 'w', zipfile.ZIP_DEFLATED) as z:
            z.writestr('points.csv', csv_text(['point', 'x_m', 'y_m', 'z_m'], [[p['id'], p['x_m'], p['y_m'], p['z_m']] for p in self.settings['points']]))
            z.writestr('metadata.json', json.dumps({**self.session, 'clock': 'unix_utc_seconds', 'frame': 'classroom-local-m',
                           'note': 'Export CSV includes only eligible rows; when using member CLI set warmup=0 skip-end=0. Source aggregates 1s medians then point mean.',
                           'aggregation': 'one-second median then equal point mean', 'unknown_beacon_XY_used': False}, ensure_ascii=False))
            z.writestr('settings.json', json.dumps(self.settings, ensure_ascii=False))
            for pid, visit in self.selected_visits().items():
                rows = [r for r in self.rows(visit) if r['eligible']]
                # Export one RSSI per observed second to reproduce the solver exactly.
                bins = collections.defaultdict(list)
                for r in rows:
                    bins[(r['device_id'], r['second_bin'])].append(r['rssi_dbm'])
                selected = sorted([[visit['start_utc']+sec, key, statistics.median(values)] for (key, sec), values in bins.items()])
                z.writestr(pid+'/rssi.csv', csv_text(['timestamp', 'device_id', 'rssi_dbm'], selected))
            for p in self.directory.iterdir():
                if p.is_file():
                    z.write(p, 'evidence/'+p.name)
            if self.results:
                z.writestr('results.json', json.dumps(self.results, ensure_ascii=False, allow_nan=False))
        return stream.getvalue()
