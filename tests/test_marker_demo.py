import copy
import csv
import io
import json
import math
import zipfile
import pytest
from ble_inventory.marker_demo import MarkerDemo, MarkerConflict, default_settings, validate_settings, solve_grid


class Clock:
    def __init__(self): self.t = 1000.
    def time(self): return self.t
    def monotonic(self): return self.t+100
    def advance(self, seconds): self.t += seconds


def settings(ids=('A01', 'T01')):
    s = default_settings(ids)
    s.update(bounds_m=[0, 0, 6, 6], survey_confirmed=True, target_height_m=.8, sigma_db=2.,
             duration_s=30.,settle_s=5.,skip_end_s=2.,min_valid_seconds=10)
    s['points'] = [dict(id=f'P{i+1:02}', x_m=x, y_m=y, z_m=1.)
                   for i, (x, y) in enumerate((x, y) for y in (0., 3., 6.) for x in (0., 2., 4., 6.))]
    return s


def setup_demo(tmp_path):
    clock = Clock()
    d = MarkerDemo(tmp_path, ['A01', 'T01'], 'S01', clock)
    d.save_settings(settings(), d.rev)
    return d, clock


def record_point(d, clock, point, rssi=-70, device='T01'):
    d.start_point(point)
    for _ in range(30):
        clock.advance(1)
        d.ingest(dict(schema_version='1.0', timestamp=clock.time(), source='physical', scanner_id='S01',
                      sequence=d.last_sequence+1, observations=[dict(device_id=device, rssi_dbm=rssi)]))


def test_member_numeric_parity_and_P1_elimination():
    s = settings()
    p = (1.3, 2.2, .8)
    views = [dict(point_id=q['id'], x_m=q['x_m'], y_m=q['y_m'], z_m=q['z_m'],
                  mean_rssi_dbm=-60-20*math.log10(math.dist((q['x_m'], q['y_m'], q['z_m']), p))) for q in s['points']]
    result = solve_grid(views, s, .8)
    # Independent member baseline probe; see TEST-078 and source hash in module.
    assert result['weighted_mean']['x_m'] == pytest.approx(1.300598517193654, abs=1e-11)
    assert result['weighted_mean']['y_m'] == pytest.approx(2.1836625369219673, abs=1e-11)
    assert result['radial_rms_m'] == pytest.approx(.3586377692552727, abs=1e-11)
    changed = solve_grid([{**v, 'mean_rssi_dbm': v['mean_rssi_dbm']+10} for v in views], s, .8)
    assert changed['estimate'] == result['estimate']
    assert changed['region']['indices'] == result['region']['indices']
    assert result['region']['mass_actual'] >= .9
    assert result['region']['area_m2'] == pytest.approx(len(result['region']['indices'])*.01)


def test_each_device_geometry_and_sample_count():
    s = settings()
    line = [dict(point_id=f'P{i:02}', x_m=i, y_m=0, z_m=1, mean_rssi_dbm=-70) for i in range(6)]
    with pytest.raises(ValueError, match='共線'): solve_grid(line, s, .8)
    with pytest.raises(ValueError, match='至少需6'): solve_grid(line[:4], s, .8)


@pytest.mark.parametrize('mutate', [
    lambda s: s.update(n=float('nan')),
    lambda s: s.update(grid_m=0),
    lambda s: s.update(n=True),
    lambda s: s.update(sigma_db=-1),
    lambda s: s.update(bounds_m=[0, 0, 100, 100], grid_m=.05),
    lambda s: s.update(truth={'T01': [1, 2]}),
    lambda s: s['points'][0].update(target_x=1),
    lambda s: s['points'][0].update(x_m=99),
    lambda s: s['points'][1].update(id='P01'),
    lambda s: s.update(beacon_heights_m={'bad': 1}),
    lambda s: s.update(duration_s=10, settle_s=5, skip_end_s=2),
])
def test_invalid_settings_no_truth_input(mutate):
    s = settings(); mutate(s)
    with pytest.raises(ValueError): validate_settings(s, ['A01', 'T01'])


def test_blank_draft_cannot_sample(tmp_path):
    d = MarkerDemo(tmp_path, ['T01'], 'S01', Clock())
    assert all(p['x_m'] is None for p in d.settings['points'])
    with pytest.raises(ValueError, match='填齊'): d.start_point('P01')


def test_timing_movement_no_fill_duplicates_and_export(tmp_path):
    d, clock = setup_demo(tmp_path)
    # Idle packets never become a point measurement.
    idle = dict(schema_version='1.0', timestamp=clock.time(), source='physical', scanner_id='S01', sequence=1,
                observations=[dict(device_id='T01', rssi_dbm=-70)])
    d.ingest(idle)
    assert not list(d.directory.glob('*.jsonl')) or not list(d.directory.glob('????????????????????????????????.jsonl'))
    record_point(d, clock, 'P01')
    visit = d.selected_visits()['P01']
    rows = d.rows(visit)
    eligible = [r for r in rows if r['eligible']]
    assert len(eligible) == 23  # Seconds 5..27 only; no warmup/tail leakage.
    assert d.views()['T01'][0]['valid_seconds'] == 23
    assert d.views()['A01'] == []
    old = d.last_sequence
    bad = {**idle, 'timestamp': clock.time(), 'sequence': old}
    with pytest.raises(ValueError, match='重複'): d.ingest(bad)
    with zipfile.ZipFile(io.BytesIO(d.export())) as z:
        data = list(csv.DictReader(io.StringIO(z.read('P01/rssi.csv').decode('utf-8-sig'))))
        assert len(data) == 23 and all(r['device_id'] == 'T01' for r in data)
        meta = json.loads(z.read('metadata.json'))
        assert meta['source'] == 'physical' and meta['position_source'] == 'surveyed_marker'
        assert 'known.csv' not in z.namelist()


def test_abort_resample_and_restart_preserve_history(tmp_path):
    d, clock = setup_demo(tmp_path)
    record_point(d, clock, 'P01', -70)
    first = d.selected_visits()['P01']['id']
    d.start_point('P01'); d.abort()
    assert d.selected_visits()['P01']['id'] == first
    record_point(d, clock, 'P01', -60)
    assert d.views()['T01'][0]['mean_rssi_dbm'] == -60
    d.start_point('P02')
    resumed = MarkerDemo(tmp_path, ['A01', 'T01'], 'S01', clock)
    assert not resumed.active() and resumed.session['visits'][-1]['status'] == 'interrupted'
    assert resumed.selected_visits()['P01']['id'] != first
    assert (resumed.directory/(first+'.jsonl')).exists()


def test_settings_conflict_sampling_and_new_session(tmp_path):
    d, clock = setup_demo(tmp_path); old = d.directory
    d.start_point('P01')
    with pytest.raises(MarkerConflict): d.save_settings(settings(), d.rev)
    with pytest.raises(MarkerConflict): d.start_point('P02')
    with pytest.raises(MarkerConflict): d.solve()
    d.abort()
    with pytest.raises(MarkerConflict): d.save_settings(settings(), 'stale')
    d.save_settings(settings(), d.rev)
    assert d.directory != old and old.exists() and not d.session['visits']


def test_results_stale_after_new_visit_do_not_resurrect(tmp_path):
    d, clock = setup_demo(tmp_path)
    d.solve()
    assert d.results is not None
    d.start_point('P01'); d.abort()
    resumed = MarkerDemo(tmp_path, d.ids, 'S01', clock)
    assert resumed.results is None


def test_clock_jump_aborts(tmp_path):
    d, clock = setup_demo(tmp_path); d.start_point('P01')
    clock.monotonic = lambda: 100+clock.t-5
    d.tick()
    assert d.session['visits'][-1]['status'] == 'aborted'


def test_setting_write_failure_retains_previous_session(tmp_path, monkeypatch):
    import ble_inventory.marker_demo as module
    d, clock = setup_demo(tmp_path); old_id = d.session['session_id']; old = copy.deepcopy(d.settings)
    original = module.atomic_json
    def fail_pointer(path, value):
        if path == d.pointer: raise OSError('disk unavailable')
        original(path, value)
    monkeypatch.setattr(module, 'atomic_json', fail_pointer)
    updated = settings(); updated['n'] = 3
    with pytest.raises(OSError): d.save_settings(updated, d.rev)
    assert d.session['session_id'] == old_id
    assert json.loads(d.settings_file.read_text(encoding='utf-8')) == old


def test_five_second_capture_and_auto_stability(tmp_path):
    d,clock=setup_demo(tmp_path)
    s=settings();s.update(duration_s=5,settle_s=1,skip_end_s=0,min_valid_seconds=4)
    d.save_settings(s,d.rev);d.start_point('P01')
    for i in range(5):
        clock.advance(1)
        d.ingest(dict(schema_version='1.0',timestamp=clock.time(),source='physical',scanner_id='S01',sequence=i,
                      observations=[dict(device_id=k,rssi_dbm=-65) for k in d.ids]))
    assert d.selected_visits()['P01']['valid_seconds_by_device']=={'A01':4,'T01':4}
    assert len(d.views()['T01'])==1
    s.update(sampling_mode='auto',duration_s=10)
    d.save_settings(s,d.rev);d.start_point('P02');start=clock.time()
    for _ in range(5):
        clock.advance(1)
        d.ingest(dict(schema_version='1.0',timestamp=clock.time(),source='physical',scanner_id='S01',sequence=d.last_sequence+1,
                      observations=[dict(device_id=k,rssi_dbm=-65) for k in d.ids]))
    assert not d.active() and clock.time()-start==5
    assert d.selected_visits()['P02']['completion_reason']=='stable'


def test_auto_missing_or_fluctuating_does_not_finish_early(tmp_path):
    d,clock=setup_demo(tmp_path)
    s=settings();s.update(sampling_mode='auto',duration_s=10,settle_s=1,skip_end_s=0,min_valid_seconds=4)
    d.save_settings(s,d.rev);d.start_point('P01')
    for i in range(9):
        clock.advance(1)
        d.ingest(dict(schema_version='1.0',timestamp=clock.time(),source='physical',scanner_id='S01',sequence=i,
                      observations=[dict(device_id='T01',rssi_dbm=-60 if i%2 else -80)]))
        assert d.active()
    clock.advance(1);d.tick();v=d.selected_visits()['P01']
    assert v['completion_reason']=='time_limit' and not v['stable']
    assert not v['stability']['devices']['A01']['stable']


def test_ambient_is_separate_and_exported_without_target_pollution(tmp_path):
    d,clock=setup_demo(tmp_path);d.start_point('P01')
    e={'id':'BLE_123456abcdef','rssi_dbm':-70,'timestamp':clock.time()}
    d.ingest_environment(e)
    assert d.environment_snapshot()[0]['id']==e['id']
    assert e['id'] not in d.ids and d.views()=={'A01':[],'T01':[]}
    d.abort()
    with zipfile.ZipFile(io.BytesIO(d.export())) as z:
        assert not any(n.endswith('-ambient.jsonl') for n in z.namelist())  # Capture switch was off.
    clock.advance(11);assert d.environment_snapshot()==[]


def capture_other(d,clock,pid,key='BLE_123456abcdef',point=(1.3,2.2,1.),limit=None):
    q=next(q for q in d.settings['points'] if q['id']==pid)
    d.start_point(pid,include_environment=True)
    rssi=-60-20*math.log10(max(.1,math.dist((q['x_m'],q['y_m'],q['z_m']),point)))
    for i in range(10):
        clock.advance(.5);d.tick()
        if limit is None or i<limit:
            d.ingest_environment({'id':key,'rssi_dbm':rssi,'timestamp':clock.time()})


def test_other_BLE_12_points_estimate_region_export_and_restart(tmp_path):
    d,clock=setup_demo(tmp_path);s=settings();s.update(duration_s=5,settle_s=1,skip_end_s=0,min_valid_seconds=4)
    d.save_settings(s,d.rev);key='BLE_123456abcdef'
    for q in s['points']:capture_other(d,clock,q['id'])
    result=d.solve();r=next(r for r in result['beacons'] if r['device_id']==key)
    assert r['kind']=='other_ble' and r['static_assumed'] and r['points_used']==12
    assert math.dist((r['estimate']['x_m'],r['estimate']['y_m']),(1.3,2.2))<.2
    assert r['region']['mass_actual']>=.9 and r['region']['area_m2']>0
    assert r['height_source']=='assumed_other_ble_height' and r['estimate']['z_m']==1.
    assert key not in d.ids and d.views()['T01']==[] and not result['unknown_beacon_XY_used']
    with zipfile.ZipFile(io.BytesIO(d.export())) as z:
        rows=list(csv.DictReader(io.StringIO(z.read('P01/rssi.csv').decode('utf-8-sig'))))
        assert len(rows)==4 and all(row['device_id']==key for row in rows)
        assert all(r['timestamp']>=d.selected_visits()['P01']['start_utc']+1 for r in d.rows(d.selected_visits()['P01']) if r['eligible'])
        assert 'known.csv' not in z.namelist() and not any('salt' in n for n in z.namelist())
    resumed=MarkerDemo(tmp_path,d.ids,'S01',clock)
    assert key in resumed.all_ids() and resumed.results['result_revision']==result['result_revision']


def test_other_BLE_missing_points_static_assumption_and_height_override(tmp_path):
    d,clock=setup_demo(tmp_path);s=settings();s.update(duration_s=5,settle_s=1,skip_end_s=0,min_valid_seconds=4)
    key='BLE_123456abcdef';s['beacon_heights_m'][key]=.8;d.save_settings(s,d.rev)
    for q in s['points'][:5]:capture_other(d,clock,q['id'],point=(1,2,.8))
    capture_other(d,clock,'P06',limit=2)
    r=next(r for r in d.solve()['beacons'] if r['device_id']==key)
    assert r['points_used']==5 and r['status']=='insufficient' and '至少需6' in r['reason']
    capture_other(d,clock,'P06',point=(1,2,.8))
    r=next(r for r in d.solve()['beacons'] if r['device_id']==key)
    assert r['estimate']['z_m']==.8 and r['height_source']=='device_override'
    d.settings['other_ble_static_assumed']=False
    r=next(r for r in d.solve()['beacons'] if r['device_id']==key)
    assert r['status']=='insufficient' and '靜止假設' in r['reason']


def test_other_BLE_ids_do_not_merge_and_disabled_capture_keeps_history(tmp_path):
    d,clock=setup_demo(tmp_path);d.start_point('P01',True)
    for key in ['BLE_000000000001','BLE_000000000002']:
        d.ingest_environment({'id':key,'rssi_dbm':-60,'timestamp':clock.time()})
    assert len(d.all_ids())==4
    d.abort();assert all(not v for v in d.views().values())
    d.start_point('P02',False);clock.advance(6)
    d.ingest_environment({'id':'BLE_000000000003','rssi_dbm':-60,'timestamp':clock.time()})
    assert 'BLE_000000000003' not in d.all_ids()
    d.abort()
