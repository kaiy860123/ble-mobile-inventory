import copy
import json
from pathlib import Path
import subprocess
import sys

import pytest

from ble_inventory.gazebo_replay import convert


def fixture():
    metadata = {'kind': 'gazebo-web-recording-v1', 'origin': 'synthetic', 'run_id': 'test-run',
                'frame_id': 'ENU_m', 'bounds_m': [-10, -10, 10, 10], 'start_utc_s': 1796860800,
                'scanner_id': 'UAV01', 'target_ids': ['T01', 'T02'], 'ttl_s': 3,
                'position_kind': 'gnss', 'estimator': 'test-only'}
    def row(key, x):
        return {'id': key, 'quality': 'valid', 'last_seen_t_s': 0, 'position_t_s': 0,
                'position': {'x_m': x, 'y_m': 2, 'z_m': 1}}
    first = {'t_s': 0, 'scanner': row('UAV01', 1),
             'targets': [row('T01', 3), {'id': 'T02', 'quality': 'unseen'}]}
    last = copy.deepcopy(first)
    last['t_s'] = 4
    return metadata, [first, last]


def test_no_fake_freshness_or_inventory_and_no_relocalization():
    meta, rows = fixture()
    frames = convert(meta, rows)['frames']
    assert frames[0]['counts'] == {'inventoried': 1, 'visible': 1, 'expected': 2}
    assert frames[1]['counts'] == {'inventoried': 1, 'visible': 0, 'expected': 2}
    assert frames[1]['scanner']['quality'] == 'stale'
    target = frames[1]['devices'][0]
    assert target['position']['x_m'] == 3
    assert target['position_at'] == meta['start_utc_s']
    assert target['quality'] == 'stale'
    assert frames[1]['devices'][1]['quality'] == 'unseen'
    assert frames[1]['devices'][1]['position'] is None
    assert frames[1]['timestamp'] - frames[0]['timestamp'] == 4
    assert frames[1]['provenance']['origin'] == 'synthetic'


@pytest.mark.parametrize('case', ['truth', 'nan', 'future', 'order', 'duplicate', 'missing',
                                  'confirmed', 'changed', 'regress', 'valid_null', 'bad_bounds'])
def test_rejects_misleading_inputs(case):
    meta, rows = fixture()
    if case == 'truth': rows[0]['targets'][0]['truth_x_m'] = 3
    if case == 'nan': rows[0]['scanner']['position']['x_m'] = float('nan')
    if case == 'future': rows[0]['scanner']['last_seen_t_s'] = 1
    if case == 'order': rows[1]['t_s'] = 0
    if case == 'duplicate': rows[0]['targets'][1] = copy.deepcopy(rows[0]['targets'][0])
    if case == 'missing': rows[0]['targets'].pop()
    if case == 'confirmed': rows[0]['targets'][0]['quality'] = 'confirmed'
    if case == 'changed': rows[1]['targets'][0]['position']['x_m'] = 5
    if case == 'regress': rows[1]['targets'][0]['last_seen_t_s'] = None
    if case == 'valid_null': rows[0]['scanner'].pop('position')
    if case == 'bad_bounds': meta['bounds_m'] = [0, 0, 0, 1]
    with pytest.raises(ValueError):
        convert(meta, rows)


def test_old_estimate_is_stale_even_with_new_observation():
    meta, rows = fixture()
    rows[1]['targets'][0]['last_seen_t_s'] = 4
    target = convert(meta, rows)['frames'][1]['devices'][0]
    assert target['visible'] is True
    assert target['quality'] == 'stale'


def test_real_gazebo_label_and_insufficient_not_promoted():
    meta, rows = fixture()
    meta['origin'] = 'gazebo'
    rows[1]['targets'][0].update(quality='insufficient', last_seen_t_s=4)
    frame = convert(meta, rows)['frames'][1]
    assert frame['provenance']['origin'] == 'gazebo'
    assert frame['devices'][0]['quality'] == 'insufficient'


def test_cli_provenance_no_truth_read_and_no_overwrite(tmp_path):
    meta, rows = fixture()
    (tmp_path / 'metadata.json').write_text(json.dumps(meta), encoding='utf-8')
    (tmp_path / 'snapshots.jsonl').write_text('\n'.join(map(json.dumps, rows)), encoding='utf-8')
    (tmp_path / 'truth.csv').write_text('invalid truth that must never be read', encoding='utf-8')
    output = tmp_path / 'replay.json'
    script = Path(__file__).resolve().parents[1] / 'scripts/convert-gazebo-replay.py'
    command = [sys.executable, str(script), str(tmp_path), '--output', str(output)]
    result = subprocess.run(command, capture_output=True)
    assert result.returncode == 0, result.stderr
    replay = json.loads(output.read_text(encoding='utf-8'))
    assert set(replay['input_sha256']) == {'metadata.json', 'snapshots.jsonl'}
    original = output.read_bytes()
    assert subprocess.run(command, capture_output=True).returncode != 0
    assert output.read_bytes() == original


def test_frame_limit_and_empty():
    meta, rows = fixture()
    with pytest.raises(ValueError, match='Empty'):
        convert(meta, [])
    with pytest.raises(ValueError, match='20,000'):
        convert(meta, ({**rows[0], 't_s': i} for i in range(20001)))
