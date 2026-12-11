"""Single-factor quality experiments and prospective evidence checks.

Truth is consumed only after replay. Previously inspected recordings are always
development evidence; model-informed simulations are never physical evidence.
"""
import bisect
import copy
import csv
import hashlib
import json
import math
from pathlib import Path
import platform
import subprocess
import time
import numpy as np
from .config import normalize_config
from .contracts import validate_batch
from .engine import InventoryEngine
from .quality import FLAGS


def digest(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def object_digest(value):
    return hashlib.sha256(json.dumps(value, sort_keys=True, ensure_ascii=False, allow_nan=False).encode()).hexdigest()


def read_jsonl(path):
    return [json.loads(line) for line in Path(path).read_text(encoding='utf-8').splitlines() if line.strip()]


def profile_matrix(calibration=True):
    profiles = {'baseline': {'flags': [], 'calibration': False}}
    for flag in FLAGS:
        profiles[flag] = {'flags': [flag], 'calibration': False}
    if calibration:
        profiles['calibration_p1m'] = {'flags': [], 'calibration': True}
    profiles['combined'] = {'flags': list(FLAGS), 'calibration': calibration}
    for flag in FLAGS:
        profiles['without_'+flag] = {'flags': [f for f in FLAGS if f != flag], 'calibration': calibration}
    if calibration:
        profiles['without_calibration'] = {'flags': list(FLAGS), 'calibration': False}
    return profiles


def calibration_p1m(path, exponent=2.0):
    """Robust P1m-only candidate: n is fixed, never fit on evaluation truth."""
    if not math.isfinite(exponent) or exponent <= 0:
        raise ValueError('Calibration exponent must be positive')
    values = {}
    with Path(path).open(encoding='utf-8', newline='') as f:
        for row in csv.DictReader(f):
            d, r = float(row['distance_m']), float(row['rssi_dbm'])
            if not math.isfinite(d) or d <= 0 or not math.isfinite(r) or not -127 <= r <= 20:
                raise ValueError('Invalid calibration sample')
            values.setdefault(row['device_id'], []).append(r+10*exponent*math.log10(d))
    if not values or any(len(v) < 6 for v in values.values()):
        raise ValueError('Calibration needs at least six samples per supplied device')
    return {key: {'rssi_at_1m_dbm': float(np.median(v)), 'path_loss_exponent': exponent}
            for key, v in values.items()}


def profile_config(base, profile, models=None, overrides=None):
    if overrides and set(overrides) & {'enabled', *FLAGS}:
        raise ValueError('Numerical overrides cannot change the experiment flags')
    for device in base['devices']:
        if device['role'] == 'target' and any(device.get(k) is not None for k in ('position', 'position_wgs84', 'xy_m', 'true_position')):
            raise ValueError('Target XY truth is not algorithm configuration')
    result = copy.deepcopy(base)
    result.pop('localization_quality', None)
    if profile['flags']:
        result['localization_quality'] = {'enabled': True, **{k: k in profile['flags'] for k in FLAGS}, **(overrides or {})}
    if profile['calibration']:
        if not models:
            raise ValueError('Calibration profile has no training models')
        for device in result['devices']:
            if device['id'] in models:
                device.update(models[device['id']])
    return normalize_config(result)


def replay(batches, config, replay_id='quality-replay'):
    if not batches:
        raise ValueError('No observation batches')
    source = batches[0].get('source')
    previous_seq, previous_t = -1, -math.inf
    for batch in batches:
        validate_batch(batch)
        if (isinstance(batch['sequence'], bool) or isinstance(batch['timestamp'], bool)
                or batch['source'] != source or batch['scanner_id'] != config['scanner_id']
                or batch['sequence'] <= previous_seq or batch['timestamp'] < previous_t):
            raise ValueError('Mixed, duplicate or out-of-order observation stream')
        previous_seq, previous_t = batch['sequence'], batch['timestamp']
    engine = InventoryEngine(config)
    engine.start(source)
    engine.run_id = replay_id
    engine.started_at = batches[0]['timestamp']
    frames = []
    for batch in batches:
        engine.ingest(copy.deepcopy(batch))
        frame = engine.snapshot(now=batch['timestamp'])
        frame['trajectory'] = frame['trajectory'][-1:]
        frames.append(frame)
    return frames


def positions(frames):
    result = {}
    for frame in frames:
        for row in [{**frame['scanner'], 'role': 'scanner'}, *frame['devices']]:
            if row['role'] == 'anchor' or row.get('quality') != 'valid' or not row.get('position'):
                continue
            p, stamp = row['position'], row.get('position_at')
            if stamp is None:
                continue
            xy = (p['x_m'], p['y_m'])
            if not all(math.isfinite(float(v)) for v in (*xy, stamp)):
                raise ValueError('Nonfinite evaluated position')
            result.setdefault(row['id'], {}).setdefault(float(stamp), xy)
    return result


def error_statistics(values):
    if not values:
        return None
    a = np.asarray(values, dtype=float)
    return {'samples': len(a), 'mae_m': float(a.mean()), 'rmse_m': float(np.sqrt(np.mean(a*a))),
            'p50_m': float(np.percentile(a, 50)), 'p95_m': float(np.percentile(a, 95))}


def match_errors(maps, truth, scanner_id, tolerance=0.25):
    if not math.isfinite(tolerance) or tolerance < 0:
        raise ValueError('Invalid truth tolerance')
    for row in truth:
        stamp = row.get('timestamp')
        if isinstance(stamp, bool) or not isinstance(stamp, (int, float)) or not math.isfinite(stamp) or stamp <= 0:
            raise ValueError('Invalid truth timestamp')
        targets = row.get('targets')
        if targets is not None and not isinstance(targets, dict):
            raise ValueError('Invalid truth targets')
        for point in [row.get('scanner'), *(targets or {}).values()]:
            if point is not None and (not isinstance(point, (list, tuple)) or len(point) < 2
                                      or any(isinstance(v, bool) or not isinstance(v, (int, float)) or not math.isfinite(v) for v in point[:2])):
                raise ValueError('Invalid truth point')
    truth = sorted(truth, key=lambda r: r['timestamp'])
    times = [r['timestamp'] for r in truth]
    if len(times) != len(set(times)):
        raise ValueError('Duplicate truth timestamps are ambiguous')
    errors = {key: {} for key in maps}
    for key, points in maps.items():
        for stamp, xy in points.items():
            i = bisect.bisect_left(times, stamp)
            nearby = [j for j in (i-1, i) if 0 <= j < len(times)]
            if not nearby:
                continue
            j = min(nearby, key=lambda j: abs(times[j]-stamp))
            if abs(times[j]-stamp) > tolerance:
                continue
            expected = truth[j].get('scanner') if key == scanner_id else (truth[j].get('targets') or {}).get(key)
            if expected is not None:
                if len(expected) < 2 or not all(math.isfinite(float(v)) for v in expected[:2]):
                    raise ValueError('Nonfinite truth position')
                errors[key][stamp] = math.dist(xy, expected[:2])
    return errors


def grid_success(frames, device_id, grid, config):
    if grid is None:
        return None
    step, count = grid['step_s'], grid['count']
    freshness, offset = grid['freshness_s'], grid.get('offset_s', 0.)
    if (not isinstance(count, int) or isinstance(count, bool) or count <= 0
            or not all(math.isfinite(v) for v in (step, freshness, offset))
            or step <= 0 or freshness < 0 or offset < 0):
        raise ValueError('Invalid predeclared evaluation grid')
    stamps = [f['timestamp'] for f in frames]
    start = stamps[0]+offset
    matched, used = 0, set()
    for k in range(count):
        stamp = start+k*step
        i = bisect.bisect_right(stamps, stamp)-1
        if i < 0:
            continue
        f = frames[i]
        scanner = device_id == config['scanner_id']
        row = f['scanner'] if scanner else next((d for d in f['devices'] if d['id'] == device_id), {})
        pos_at = row.get('position_at')
        fresh_input = (f.get('last_observation_at') if scanner else row.get('last_seen'))
        ttl = config['anchor_ttl_s'] if scanner else config['stale_after_s']
        if (row.get('quality') == 'valid' and pos_at is not None and pos_at not in used
                and 0 <= stamp-pos_at <= freshness and fresh_input is not None
                and 0 <= stamp-fresh_input <= ttl):
            matched += 1
            used.add(pos_at)
    return {'scheduled_points': count, 'fresh_unique_valid_points': matched, 'rate': matched/count,
            'definition': 'predeclared relative grid; causal as-of state; each position_at counted at most once'}


def summarize(frames, config, truth=None, kind='motion', grid=None):
    maps = positions(frames)
    errors = match_errors(maps, truth or [], config['scanner_id'])
    roles = {config['scanner_id']: 'scanner', **{d['id']: d['role'] for d in config['devices'] if d['role'] == 'target'}}
    result = {}
    for key, role in roles.items():
        points = maps.get(key, {})
        xy = np.asarray(list(points.values()))
        ordered = sorted(points)
        jumps = [math.dist(points[a], points[b]) for a, b in zip(ordered, ordered[1:])]
        scatter = None
        if len(xy) and (role == 'target' or kind == 'static'):
            scatter = float(np.percentile(np.linalg.norm(xy-xy.mean(axis=0), axis=1), 95))
        result[key] = {'role': role, 'valid_unique_positions': len(points),
                       'error_metrics': error_statistics(list(errors.get(key, {}).values())),
                       'position_scatter_p95_m': scatter,
                       'consecutive_jump_p95_m': float(np.percentile(jumps, 95)) if jumps else None,
                       'formal_success': grid_success(frames, key, grid, config),
                       'static_scanner_target_valid_positions': len(points) if kind == 'static' and role == 'target' else None}
    return result, maps, errors


def compare_positions(baseline_maps, candidate_maps, baseline_errors, candidate_errors):
    result = {}
    for key in set(baseline_maps) | set(candidate_maps):
        common = set(baseline_maps.get(key, {})) & set(candidate_maps.get(key, {}))
        matched = sorted(common & set(baseline_errors.get(key, {})) & set(candidate_errors.get(key, {})))
        b = error_statistics([baseline_errors[key][t] for t in matched])
        c = error_statistics([candidate_errors[key][t] for t in matched])
        result[key] = {'common_valid_positions': len(common), 'matched_truth_positions': len(matched),
                       'baseline': b, 'candidate': c,
                       'paired_rmse_delta_m': c['rmse_m']-b['rmse_m'] if b and c else None}
    return result


def code_hashes():
    root = Path(__file__).resolve().parents[2]
    paths = [*(root/'src/ble_inventory').glob('*.py'),
             root/'scripts/evaluate-quality-improvements.py', root/'scripts/simulate-quality-stress.py']
    return {str(p.relative_to(root)).replace('\\', '/'): digest(p) for p in sorted(paths)}


def archive_source(output_dir, hashes):
    root = Path(__file__).resolve().parents[2]
    for relative, expected in hashes.items():
        raw = (root/relative).read_bytes()
        if hashlib.sha256(raw).hexdigest() != expected:
            raise ValueError('Source changed during experiment preparation')
        target = output_dir/'source-snapshot'/relative
        target.parent.mkdir(parents=True, exist_ok=True);target.write_bytes(raw)
    proc = subprocess.run(['git', 'rev-parse', 'HEAD'], cwd=root, capture_output=True, text=True)
    return proc.stdout.strip() if proc.returncode == 0 else None


def freeze_protocol(manifest_path, receipt_path):
    manifest_path, receipt_path = Path(manifest_path), Path(receipt_path)
    manifest = json.loads(manifest_path.read_text(encoding='utf-8'))
    if manifest.get('phase') != 'prospective_validation' or not manifest.get('runs'):
        raise ValueError('Only a nonempty prospective protocol can be frozen')
    if not isinstance(manifest.get('layout_version'), str) or not manifest['layout_version'].strip():
        raise ValueError('Prospective protocol requires an explicit new layout_version')
    for run in manifest['runs']:
        protected = [manifest_path, Path(run['observations']), Path(run['config'])]
        if run.get('truth'):protected.append(Path(run['truth']))
        if any(receipt_path.resolve() == p.resolve() for p in protected):
            raise ValueError('Freeze receipt must not overwrite an input or future recording')
    configs = {}
    models = calibration_p1m(manifest['calibration_csv']) if manifest.get('calibration_csv') else None
    for run in manifest['runs']:
        if Path(run['observations']).exists():
            raise ValueError('Cannot preregister after observations already exist')
        if not run.get('evaluation_grid'):
            raise ValueError('Prospective protocol requires an explicit evaluation grid')
        configs[run['id']] = digest(run['config'])
        config = normalize_config(json.loads(Path(run['config']).read_text(encoding='utf-8')))
        if models and any(d['id'] not in models for d in config['devices']):
            raise ValueError('Prospective calibration profiles require training coverage of every device')
    if receipt_path.exists():
        raise ValueError('Freeze receipt already exists; preserve it')
    receipt = {'schema_version': '1.0', 'frozen_at': time.time(), 'protocol_sha256': digest(manifest_path),
               'code_hashes': code_hashes(), 'config_hashes': configs,
               'calibration_sha256': digest(manifest['calibration_csv']) if manifest.get('calibration_csv') else None,
               'profiles': profile_matrix(bool(manifest.get('calibration_csv'))),
               'scope': 'Local preregistration receipt, not third-party time attestation'}
    receipt_path.parent.mkdir(parents=True, exist_ok=True)
    receipt_path.write_text(json.dumps(receipt, ensure_ascii=False, indent=2), encoding='utf-8')
    return receipt


def verify_prospective(manifest_path, manifest, receipt, batches_by_id):
    if (receipt['protocol_sha256'] != digest(manifest_path) or receipt['code_hashes'] != code_hashes()
            or receipt['profiles'] != profile_matrix(bool(manifest.get('calibration_csv')))):
        raise ValueError('Frozen protocol, profiles or code changed')
    calibration_hash = digest(manifest['calibration_csv']) if manifest.get('calibration_csv') else None
    if receipt['calibration_sha256'] != calibration_hash:
        raise ValueError('Calibration changed after freeze')
    for run in manifest['runs']:
        batches = batches_by_id[run['id']]
        if (digest(run['config']) != receipt['config_hashes'][run['id']]
                or not run.get('evaluation_grid') or batches[0]['timestamp'] <= receipt['frozen_at']
                or any(b['source'] != 'physical' for b in batches)):
            raise ValueError('Prospective recording predates freeze, changed config or is not physical')


def development_gate(baseline, candidate, paired, kind):
    """Conservative screening, not independent validation or permission to deploy."""
    reasons = []
    for key, b in baseline.items():
        c = candidate[key]
        if kind == 'static' and b['role'] == 'target':
            if c['valid_unique_positions'] > b['valid_unique_positions']:
                reasons.append(key+': more Target solves without actual scanner motion')
            continue
        if c['valid_unique_positions'] < b['valid_unique_positions']:
            reasons.append(key+': valid position count decreased')
        comparison = paired.get(key, {})
        be, ce = comparison.get('baseline'), comparison.get('candidate')
        if be and ce and ce['rmse_m'] > be['rmse_m']*1.05+0.001:
            reasons.append(key+': common-time RMSE regressed >5%')
        if b['error_metrics'] and c['error_metrics'] and c['error_metrics']['p95_m'] > b['error_metrics']['p95_m']*1.05+0.001:
            reasons.append(key+': own-valid P95 regressed >5%')
    return {'passed': not reasons, 'reasons': reasons,
            'meaning': 'development screen only; never automatically enables runtime defaults'}


def event_metrics(frames, maps, config, run):
    """Predeclared synthetic/prospective events; no inferred physical event times."""
    turns, recovery = [], []
    scanner = maps.get(config['scanner_id'], {})
    ordered = sorted(scanner)
    for event in run.get('turns', []):
        direction = np.asarray(event['direction'], dtype=float)
        if direction.shape != (2,) or not np.isfinite(direction).all() or np.linalg.norm(direction) <= 0:
            raise ValueError('Invalid declared turn direction')
        direction /= np.linalg.norm(direction)
        streak, detected = 0, None
        for a, b in zip(ordered, ordered[1:]):
            if a < event['timestamp']:
                continue
            delta = np.asarray(scanner[b])-scanner[a]
            length = float(np.linalg.norm(delta))
            good = b-a <= 1.5 and length > 0.05 and float(delta@direction)/length >= math.sqrt(0.5)
            streak = streak+1 if good else 0
            if streak >= 3:
                detected = b-event['timestamp'];break
        turns.append({'timestamp': event['timestamp'], 'response_delay_s': detected,
                      'definition': '3 consecutive new estimates aligned within 45 degrees, <=1.5s apart; not network latency'})
    for event in run.get('fault_events', []):
        after = [f for f in frames if f['timestamp'] >= event['end']]
        if event['kind'] == 'target_outage':
            key = event['id']
            found = next((f for f in after if any(d['id'] == key and d['visible'] for d in f['devices'])), None)
        else:
            found = next((f for f in after if f['scanner']['quality'] == 'valid'
                          and f['scanner'].get('position_at') is not None
                          and f['scanner']['position_at'] >= event['end']), None)
        recovery.append({'kind': event['kind'], 'end': event['end'],
                         'visible_or_valid_output_recovery_s': found['timestamp']-event['end'] if found else None,
                         'scope': 'Output recovery only; not proof of position accuracy'})
    inventoried = [f['counts']['inventoried'] for f in frames]
    expected = len([d for d in config['devices'] if d['role'] == 'target'])
    return {'turns': turns, 'recovery': recovery, 'expected_targets': expected,
            'inventory_recall': inventoried[-1]/expected if expected else None,
            'inventory_never_decreased': all(b >= a for a, b in zip(inventoried, inventoried[1:])),
            'inventory_never_exceeded_roster': max(inventoried) <= expected,
            'minimum_visible_targets': min(f['counts']['visible'] for f in frames)}


def run_experiments(manifest_path, output_dir, receipt_path=None, save_states=False):
    manifest_path, output_dir = Path(manifest_path), Path(output_dir)
    manifest = json.loads(manifest_path.read_text(encoding='utf-8'))
    phase = manifest.get('phase')
    if phase not in ('development_replay', 'synthetic_stress', 'prospective_validation') or not manifest.get('runs'):
        raise ValueError('Explicit experiment phase and nonempty runs are required')
    if phase == 'development_replay' and manifest.get('previously_inspected') is not True:
        raise ValueError('Development replay must declare previously inspected data')
    ids = [r['id'] for r in manifest['runs']]
    if len(set(ids)) != len(ids):
        raise ValueError('Run IDs must be unique')
    if any(not isinstance(i, str) or not i or any(c not in 'abcdefghijklmnopqrstuvwxyzABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789_-' for c in i) for i in ids):
        raise ValueError('Unsafe experiment ID')
    if output_dir.exists() and any(output_dir.iterdir()):
        raise ValueError('Output directory must be new or empty; preserve previous evidence')
    output_dir.mkdir(parents=True, exist_ok=True)
    batches_by_id = {r['id']: read_jsonl(r['observations']) for r in manifest['runs']}
    if any(not b for b in batches_by_id.values()):
        raise ValueError('Empty recording')
    if phase == 'synthetic_stress' and any(b['source'] != 'simulation' for stream in batches_by_id.values() for b in stream):
        raise ValueError('Synthetic stress cannot contain physical observations')
    if phase == 'prospective_validation':
        if receipt_path is None:
            raise ValueError('Prospective validation requires a freeze receipt')
        verify_prospective(manifest_path, manifest, json.loads(Path(receipt_path).read_text(encoding='utf-8')), batches_by_id)
    models = calibration_p1m(manifest['calibration_csv']) if manifest.get('calibration_csv') else None
    profiles = profile_matrix(models is not None)
    rows = []
    result = {'schema_version': '1.0', 'phase': phase, 'manifest_sha256': digest(manifest_path),
              'code_hashes': code_hashes(), 'python': platform.python_version(), 'numpy': np.__version__,
              'profiles': profiles, 'truth_used_by_solver': False, 'runs': {},
              'calibration_sha256': digest(manifest['calibration_csv']) if models else None,
              'limitations': ['Same-input single-on, combined and leave-one-off comparisons; effects need not add linearly.',
                              'Development replays and synthetic results do not establish new physical improvement.',
                              'No dynamic scanner truth means no scanner motion error; scatter is not accuracy.',
                              'Runtime defaults remain baseline; prospective checks require preregistration and new physical data.']}
    result['code_commit_sha'] = archive_source(output_dir, result['code_hashes'])
    result['code_reference_scope'] = 'Commit reference plus exact archived working-tree source snapshot'
    for run in manifest['runs']:
        batches = batches_by_id[run['id']]
        base = normalize_config(json.loads(Path(run['config']).read_text(encoding='utf-8')))
        truth = read_jsonl(run['truth']) if run.get('truth') else None
        # Ground truth is not passed to profile construction, replay or engines.
        run_result = {'source': batches[0]['source'], 'kind': run.get('kind', 'motion'),
                      'origin': run.get('origin', 'synthetic' if phase == 'synthetic_stress' else 'ble' if batches[0]['source'] == 'physical' else 'unspecified_simulation'),
                      'dataset_role': run.get('dataset_role', phase),
                      'layout_version': run.get('layout_version', manifest.get('layout_version')),
                      'recording_run_id': run.get('recording_run_id'),
                      'observations_sha256': digest(run['observations']), 'config_sha256': digest(run['config']),
                      'truth_sha256': digest(run['truth']) if truth is not None else None,
                      'input_batches': len(batches), 'profiles': {}, 'comparisons': {}, 'marginal_comparisons': {},
                      'calibration_missing_ids': [d['id'] for d in base['devices'] if models and d['id'] not in models]}
        baseline_maps = baseline_errors = baseline_summary = combined_maps = combined_errors = None
        for name, profile in profiles.items():
            cfg = profile_config(base, profile, models, manifest.get('quality_overrides'))
            started = time.perf_counter()
            frames = replay(batches, cfg, run['id']+'_'+name)
            compute_s = time.perf_counter()-started
            metrics, maps, errors = summarize(frames, cfg, truth, run_result['kind'], run.get('evaluation_grid'))
            run_result['profiles'][name] = {'devices': metrics, 'replay_compute_s': compute_s, 'effective_config_sha256': object_digest(cfg),
                                             'quality_options': cfg.get('localization_quality', {'enabled': False}),
                                             'events': event_metrics(frames, maps, cfg, run)}
            if name == 'baseline':
                baseline_maps, baseline_errors, baseline_summary = maps, errors, metrics
            else:
                paired = compare_positions(baseline_maps, maps, baseline_errors, errors)
                run_result['comparisons'][name] = {'paired': paired, 'screen': development_gate(baseline_summary, metrics, paired, run_result['kind'])}
            if name == 'combined':
                combined_maps, combined_errors = maps, errors
            elif name.startswith('without_'):
                run_result['marginal_comparisons'][name] = {
                    'baseline_profile': name, 'candidate_profile': 'combined',
                    'paired': compare_positions(maps, combined_maps, errors, combined_errors)}
            for device_id, metric in metrics.items():
                error = metric['error_metrics'] or {}
                rows.append({'run_id': run['id'], 'phase': phase, 'source': run_result['source'], 'profile': name,
                             'device_id': device_id, 'valid_positions': metric['valid_unique_positions'],
                             'rmse_m': error.get('rmse_m'), 'p95_m': error.get('p95_m'),
                             'scatter_p95_m': metric['position_scatter_p95_m'],
                             'jump_p95_m': metric['consecutive_jump_p95_m'],
                             'formal_success_rate': metric['formal_success']['rate'] if metric['formal_success'] else None})
            if save_states:
                folder = output_dir/'states'/run['id'];folder.mkdir(parents=True, exist_ok=True)
                (folder/(name+'.jsonl')).write_text(''.join(json.dumps(f, ensure_ascii=False, allow_nan=False)+'\n' for f in frames), encoding='utf-8')
        result['runs'][run['id']] = run_result
        (output_dir/'progress.json').write_text(json.dumps({'completed_runs':list(result['runs']),
                    'total_runs':len(manifest['runs'])}),encoding='utf-8')
    if code_hashes() != result['code_hashes']:
        raise ValueError('Source changed during replay; preserve partial evidence and rerun a new version')
    output_dir.mkdir(parents=True, exist_ok=True)
    (output_dir/'results.json').write_text(json.dumps(result, ensure_ascii=False, indent=2, allow_nan=False), encoding='utf-8')
    with (output_dir/'metrics.csv').open('w', encoding='utf-8', newline='') as f:
        writer = csv.DictWriter(f, fieldnames=list(rows[0]));writer.writeheader();writer.writerows(rows)
    lines = ['# Quality experiment results', '', 'Phase: '+phase,
             '', 'Development/synthetic results are exploratory. No automatic default activation.', '',
             '| Run | Profile | Device | Valid N | RMSE m | P95 m |', '| --- | --- | --- | ---: | ---: | ---: |']
    for row in rows:
        values = [str(row[k]) if row[k] is not None else 'unavailable' for k in ('run_id', 'profile', 'device_id', 'valid_positions', 'rmse_m', 'p95_m')]
        lines.append('| '+' | '.join(values)+' |')
    (output_dir/'report.md').write_text('\n'.join(lines)+'\n', encoding='utf-8')
    return result
