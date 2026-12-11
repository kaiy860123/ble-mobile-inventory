"""Synthetic fixtures test evidence bookkeeping, not physical performance."""
import copy
import json
import math
from pathlib import Path
import pytest
from ble_inventory.inputs import SyntheticSource
from ble_inventory.quality_experiments import (
    error_statistics, match_errors, profile_matrix, profile_config, replay, summarize,
    grid_success, freeze_protocol, verify_prospective, run_experiments, read_jsonl,
)
from ble_inventory.quality_simulation import build_stress_suite


def write_jsonl(path, rows):
    path.write_text(''.join(json.dumps(r)+'\n' for r in rows), encoding='utf-8')


def test_hand_errors_missing_truth_and_cached_position_are_not_inflated(config):
    values = error_statistics([1, 3, 5, 7])
    assert values['rmse_m'] == pytest.approx(math.sqrt(21))
    assert values['mae_m'] == 4 and values['p95_m'] == pytest.approx(6.7)
    source = SyntheticSource(config, noise_db=0)
    batches = [source.sample(1000+i)[0] for i in range(12)]
    frames = replay(batches, config)
    a, _, _ = summarize(frames, config)
    b, _, _ = summarize([*frames, copy.deepcopy(frames[-1])], config)
    assert a == b
    assert all(v['error_metrics'] is None and v['formal_success'] is None for v in a.values())


def test_truth_is_only_evaluation_and_malformed_truth_is_rejected():
    maps = {'RPi01': {1000.: (0., 0.)}, 'T01': {1000.: (0., 0.)}}
    truth = [{'timestamp': 1000., 'targets': {'T01': [3., 4., 99.]}}]
    errors = match_errors(maps, truth, 'RPi01')
    assert errors['RPi01'] == {} and errors['T01'][1000.] == 5
    with pytest.raises(ValueError, match='Duplicate truth'):
        match_errors(maps, truth*2, 'RPi01')
    for row in ({'timestamp': float('nan')}, {'timestamp': 1000, 'scanner': [True, 0]},
                {'timestamp': 1000, 'targets': []}):
        with pytest.raises(ValueError):match_errors(maps, [row], 'RPi01')


def test_profiles_isolate_each_factor_and_overrides_cannot_reenable_it(config):
    profiles = profile_matrix(True)
    assert len(profiles) == 14 and len(profile_matrix(False)) == 12
    assert profiles['without_weighting']['flags'] == [k for k in profiles['combined']['flags'] if k != 'weighting']
    base = copy.deepcopy(config)
    base['localization_quality'] = {'enabled': True, 'tracking': True}
    assert 'localization_quality' not in profile_config(base, profiles['baseline'])
    with pytest.raises(ValueError, match='flags'):
        profile_config(base, profiles['age_weighting'], overrides={'weighting': True})
    contaminated = copy.deepcopy(config)
    next(d for d in contaminated['devices'] if d['role'] == 'target')['position'] = [1, 2, 3]
    with pytest.raises(ValueError, match='Target XY'):
        profile_config(contaminated, profiles['baseline'])


def test_grid_is_causal_unique_and_keeps_missing_scheduled_points(config):
    state = {'timestamp': 1000., 'last_observation_at': 1000.,
             'scanner': {'quality': 'valid', 'position_at': 1000.}, 'devices': []}
    future = {**copy.deepcopy(state), 'timestamp': 1002., 'last_observation_at': 1002.,
              'scanner': {'quality': 'valid', 'position_at': 1002.}}
    grid = {'step_s': 1., 'count': 4, 'freshness_s': 2.}
    r = grid_success([state, future], 'RPi01', grid, config)
    assert r['scheduled_points'] == 4 and r['fresh_unique_valid_points'] == 2 and r['rate'] == .5
    assert grid_success([state], 'RPi01', None, config) is None


def prospective_fixture(tmp_path, config):
    cfg = tmp_path/'site.json';cfg.write_text(json.dumps(config), encoding='utf-8')
    obs = tmp_path/'new-observations.jsonl'
    manifest = {'phase': 'prospective_validation', 'layout_version': 'synthetic-unit-test-v1', 'runs': [
        {'id': 'new_trial', 'config': str(cfg), 'observations': str(obs),
         'evaluation_grid': {'step_s': 1., 'count': 3, 'freshness_s': 1.5}}]}
    path = tmp_path/'protocol.json';path.write_text(json.dumps(manifest), encoding='utf-8')
    return path, manifest, obs, cfg


def test_prospective_freeze_rejects_existing_data_and_changed_or_old_inputs(tmp_path, config):
    path, manifest, obs, cfg = prospective_fixture(tmp_path, config)
    receipt_path = tmp_path/'receipt.json'
    with pytest.raises(ValueError, match='future recording'):
        freeze_protocol(path, obs)
    receipt = freeze_protocol(path, receipt_path)
    source = SyntheticSource(config, noise_db=0)
    batch = source.sample(receipt['frozen_at']+1)[0]
    # Test-only source marker exercises validation; these are synthetic unit fixtures.
    batch['source'] = 'physical'
    verify_prospective(path, manifest, receipt, {'new_trial': [batch]})
    old = {**batch, 'timestamp': receipt['frozen_at']-1}
    with pytest.raises(ValueError, match='predates'):
        verify_prospective(path, manifest, receipt, {'new_trial': [old]})
    with pytest.raises(ValueError, match='not physical'):
        verify_prospective(path, manifest, receipt, {'new_trial': [{**batch, 'source': 'simulation'}]})
    cfg.write_text(json.dumps({**config, 'scanner_height_m': 9}), encoding='utf-8')
    with pytest.raises(ValueError, match='changed config'):
        verify_prospective(path, manifest, receipt, {'new_trial': [batch]})
    write_jsonl(obs, [batch])
    with pytest.raises(ValueError, match='already exist'):
        freeze_protocol(path, tmp_path/'late-receipt.json')


def test_prospective_rejects_changed_protocol_or_code_receipt(tmp_path, config):
    path, manifest, _, _ = prospective_fixture(tmp_path, config)
    receipt = freeze_protocol(path, tmp_path/'receipt.json')
    source = SyntheticSource(config, noise_db=0)
    batch = source.sample(receipt['frozen_at']+1)[0];batch['source'] = 'physical'
    bad = copy.deepcopy(receipt);bad['code_hashes'] = {}
    with pytest.raises(ValueError, match='code changed'):
        verify_prospective(path, manifest, bad, {'new_trial': [batch]})
    path.write_text(path.read_text(encoding='utf-8')+'\n', encoding='utf-8')
    with pytest.raises(ValueError, match='protocol'):
        verify_prospective(path, manifest, receipt, {'new_trial': [batch]})


def test_prospective_end_to_end_after_freeze_is_executable(tmp_path, config):
    path, _, obs, _ = prospective_fixture(tmp_path, config)
    receipt_path = tmp_path/'receipt.json';receipt = freeze_protocol(path, receipt_path)
    source = SyntheticSource(config, noise_db=0)
    batches = [source.sample(receipt['frozen_at']+1+i)[0] for i in range(3)]
    # Synthetic unit fixtures using a physical marker to exercise the phase guard.
    for batch in batches:batch['source'] = 'physical'
    write_jsonl(obs, batches)
    result = run_experiments(path, tmp_path/'validated-unit', receipt_path)
    assert result['phase'] == 'prospective_validation'
    assert result['runs']['new_trial']['profiles']['baseline']['devices']['RPi01']['formal_success']['scheduled_points'] == 3
    assert (tmp_path/'validated-unit/source-snapshot/src/ble_inventory/quality.py').exists()


def test_runner_phase_guards_output_protection_and_target_only_truth(tmp_path, config):
    source = SyntheticSource(config, noise_db=0)
    pairs = [source.sample(1000+i) for i in range(12)]
    obs, tr, cfg = (tmp_path/n for n in ('raw.jsonl', 'truth.jsonl', 'site.json'))
    write_jsonl(obs, [p[0] for p in pairs])
    write_jsonl(tr, [{'timestamp': t['timestamp'], 'targets': t['targets']} for _, t in pairs])
    cfg.write_text(json.dumps(config), encoding='utf-8')
    manifest = {'phase': 'development_replay', 'previously_inspected': True,
                'runs': [{'id': 'unit', 'observations': str(obs), 'config': str(cfg), 'truth': str(tr)}]}
    p = tmp_path/'manifest.json';p.write_text(json.dumps(manifest), encoding='utf-8')
    before = obs.read_bytes()
    r = run_experiments(p, tmp_path/'out')
    assert r['phase'] == 'development_replay' and not r['truth_used_by_solver']
    assert r['runs']['unit']['profiles']['baseline']['devices']['RPi01']['error_metrics'] is None
    assert obs.read_bytes() == before
    with pytest.raises(ValueError, match='new or empty'):run_experiments(p, tmp_path/'out')
    unsafe = tmp_path/'alias-out';unsafe.mkdir()
    (unsafe/'metrics.csv').hardlink_to(obs)
    with pytest.raises(ValueError, match='new or empty'):run_experiments(p, unsafe)
    assert obs.read_bytes() == before
    manifest['phase'] = 'prospective_validation';p.write_text(json.dumps(manifest), encoding='utf-8')
    with pytest.raises(ValueError, match='receipt'):run_experiments(p, tmp_path/'no-receipt')


def test_empirical_suite_is_reproducible_and_explicitly_synthetic(tmp_path, config):
    csv = tmp_path/'training.csv'
    csv.write_text('device_id,distance_m,rssi_dbm\n'+''.join(f'A01,1,{r}\n' for r in (-59,-60,-58,-61,-57,-59)), encoding='utf-8')
    a = build_stress_suite(csv, config, tmp_path/'a', seeds=(11,), frames=48)
    b = build_stress_suite(csv, config, tmp_path/'b', seeds=(11,), frames=48)
    aa, bb = (json.loads(p.read_text(encoding='utf-8')) for p in (a, b))
    assert len(aa['runs']) == 11 and aa['phase'] == 'synthetic_stress'
    for ra, rb in zip(aa['runs'], bb['runs']):
        assert Path(ra['observations']).read_bytes() == Path(rb['observations']).read_bytes()
        assert all(row['source'] == 'simulation' and 'targets' not in row for row in read_jsonl(ra['observations']))
    assert aa['layout_scores']['layout_collinear']['degenerate_points'] == 121
