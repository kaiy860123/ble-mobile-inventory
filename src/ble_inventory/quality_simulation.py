"""Empirical-noise-informed synthetic fixtures, never new physical observations."""
import copy
import csv
import json
import math
from pathlib import Path
import random
import numpy as np
from .quality import geometry_score
from .quality_experiments import digest, calibration_p1m, object_digest


SCENARIOS = ('nominal_noise', 'single_spike', 'persistent_bias', 'common_bias',
             'asynchronous_loss', 'anchor_outage', 'target_outage', 'static',
             'layout_one_side', 'layout_collinear', 'calibration_shift')


def empirical_noise(path):
    groups = {}
    with Path(path).open(encoding='utf-8', newline='') as f:
        for row in csv.DictReader(f):
            value, distance = float(row['rssi_dbm']), float(row['distance_m'])
            if not math.isfinite(value) or not -127 <= value <= 20 or not math.isfinite(distance) or distance <= 0:
                raise ValueError('Invalid empirical calibration observation')
            groups.setdefault((row['device_id'], distance), []).append(value)
    residuals = {}
    for (key, _), values in groups.items():
        median = float(np.median(values))
        residuals.setdefault(key, []).extend(v-median for v in values)
    if not residuals:
        raise ValueError('No empirical observations')
    return residuals


def simulation_config(base, scenario):
    cfg = copy.deepcopy(base)
    cfg.pop('localization_quality', None)
    cfg.update(site_id='synthetic-quality-fixture', label='Synthetic 6x6m quality fixture; not the measured room',
               configuration_status='synthetic', bounds_m=[0, 0, 6, 6], frame_id='synthetic-local',
               georeference=None, scanner_height_m=1.2, path_loss_exponent=2., rssi_at_1m_dbm=-59.)
    cfg['cloud'] = {'enabled': False}
    points = [(0, 0), (6, 0), (6, 6), (0, 6), (3, 0), (3, 6)]
    if scenario in ('layout_one_side', 'layout_collinear'):
        points = [(1.2*i, 0.1*(i % 2) if scenario == 'layout_one_side' else 0) for i in range(6)]
    cfg['devices'] = [{'id': f'A{i+1:02d}', 'role': 'anchor', 'position': [x, y, 1.2]} for i, (x, y) in enumerate(points)]
    cfg['devices'] += [{'id': 'T01', 'role': 'target', 'height_m': 1.2}, {'id': 'T02', 'role': 'target', 'height_m': 1.2}]
    return cfg


def build_stress_suite(calibration_csv, base_config, output_dir, seeds=(11, 29, 47), frames=64):
    output_dir = Path(output_dir)
    if output_dir.exists() and any(output_dir.iterdir()):
        raise ValueError('Synthetic input directory must be new or empty')
    if not isinstance(frames, int) or frames < 48 or not seeds:
        raise ValueError('Stress suite needs >=48 frames and explicit seeds')
    noise = empirical_noise(calibration_csv)
    pooled = [v for values in noise.values() for v in values]
    models = calibration_p1m(calibration_csv)
    output_dir.mkdir(parents=True, exist_ok=True)
    runs, layout_scores = [], {}
    targets = {'T01': [2.5, 3.2, 1.2], 'T02': [3.8, 2.6, 1.2]}
    for scenario in SCENARIOS:
        cfg = simulation_config(base_config, scenario)
        config_path = output_dir/(scenario+'-config.json')
        config_path.write_text(json.dumps(cfg, ensure_ascii=False, indent=2), encoding='utf-8')
        anchors = [d['position'][:2] for d in cfg['devices'] if d['role'] == 'anchor']
        scores = [geometry_score(anchors, [x, y]) for x in np.linspace(0.5, 5.5, 11) for y in np.linspace(0.5, 5.5, 11)]
        finite = [v for v in scores if math.isfinite(v)]
        layout_scores[scenario] = {'assessed_grid_points': len(scores), 'degenerate_points': len(scores)-len(finite),
                                   'median_geometry_score': float(np.median(finite)) if finite else None,
                                   'p95_geometry_score': float(np.percentile(finite, 95)) if finite else None,
                                   'worst_finite_geometry_score': max(finite) if finite else None}
        for seed in seeds:
            rng, ar = random.Random(seed), {d['id']: 0. for d in cfg['devices']}
            raw, truth, clipped = [], [], 0
            for k in range(frames):
                u = k/((frames-1)/3)
                if u <= 1:x, y = 1+4*u, 1.
                elif u <= 2:x, y = 5., 1+4*(u-1)
                else:x, y = 5-4*(u-2), 5.
                if scenario == 'static':x, y = 2.7, 2.8
                scanner = [x, y, 1.2]
                observations = []
                for device in cfg['devices']:
                    key = device['id']
                    point = device['position'] if device['role'] == 'anchor' else targets[key]
                    distance = max(0.2, math.dist(scanner, point))
                    ar[key] = 0.6*ar[key]+0.8*rng.choice(noise.get(key, pooled))
                    ref = models.get(key, {}).get('rssi_at_1m_dbm', -59.) if scenario == 'calibration_shift' else -59.
                    rssi = ref-20*math.log10(distance)+ar[key]
                    if scenario == 'single_spike' and key == 'A06' and k == 24:rssi -= 18
                    if scenario == 'persistent_bias' and key == 'A06' and 20 <= k < 44:rssi -= 12
                    if scenario == 'common_bias' and device['role'] == 'anchor' and 20 <= k < 44:rssi -= 6
                    if scenario == 'asynchronous_loss' and key in ('A02', 'A03', 'A04', 'A05') and k % 3:continue
                    if scenario == 'anchor_outage' and device['role'] == 'anchor' and key not in ('A01', 'A02') and 20 <= k < 32:continue
                    if scenario == 'target_outage' and key == 'T02' and 20 <= k < 36:continue
                    bounded = min(20., max(-127., rssi));clipped += bounded != rssi
                    observations.append({'device_id': key, 'rssi_dbm': round(bounded, 4), 'rssi_at_1m_dbm': -59.})
                timestamp = 1700000000.+k
                raw.append({'schema_version': '1.0', 'source': 'simulation', 'timestamp': timestamp,
                            'scanner_id': cfg['scanner_id'], 'sequence': k, 'scanner_height_m': 1.2, 'observations': observations})
                truth.append({'timestamp': timestamp, 'scanner': scanner, 'targets': targets})
            identifier = scenario+'_'+str(seed)
            obs_path, truth_path = output_dir/(identifier+'-observations.jsonl'), output_dir/(identifier+'-truth.jsonl')
            for path, values in ((obs_path, raw), (truth_path, truth)):
                path.write_text(''.join(json.dumps(v, allow_nan=False)+'\n' for v in values), encoding='utf-8')
            run = {'id': identifier, 'observations': str(obs_path), 'config': str(config_path), 'truth': str(truth_path),
                   'kind': 'static' if scenario == 'static' else 'motion', 'scenario': scenario, 'seed': seed,
                   'evaluation_grid': {'offset_s': 0, 'step_s': 1, 'count': frames, 'freshness_s': 1.5},
                   'synthetic_rssi_clipped_values': clipped,
                   'turns': [] if scenario == 'static' else [
                       {'timestamp': 1700000000.+(frames-1)/3, 'direction': [0, 1]},
                       {'timestamp': 1700000000.+2*(frames-1)/3, 'direction': [-1, 0]}]}
            if scenario in ('anchor_outage', 'target_outage', 'persistent_bias', 'common_bias'):
                end = 32 if scenario == 'anchor_outage' else 36 if scenario == 'target_outage' else 44
                run['fault_events'] = [{'kind': scenario, 'id': 'T02' if scenario == 'target_outage' else 'A06',
                                        'start': 1700000020., 'end': 1700000000.+end}]
            runs.append(run)
    manifest = {'schema_version': '1.0', 'phase': 'synthetic_stress', 'calibration_csv': str(calibration_csv),
                'layout_version': 'hypothetical-6x6-v1', 'generator_code_sha256': digest(__file__),
                'base_config_object_sha256': object_digest(base_config),
                'runs': runs, 'empirical_training_sha256': digest(calibration_csv), 'layout_scores': layout_scores,
                'assumptions': ['Centered within each measured calibration pose/device; no physical NLOS labels inferred.',
                                'AR coefficient 0.6 is an explicit simulation assumption, not estimated from missing packet timestamps.',
                                'Virtual A05/A06 use pooled historical noise; no new six-anchor physical measurements exist.',
                                'Synthetic 6x6m room, layout changes and biases are hypothetical; not the new measured site.',
                                'Channel-bias scenario is intentionally matched to old P1m training; nominal scenario tests mismatch.']}
    path = output_dir/'manifest.json';path.write_text(json.dumps(manifest, ensure_ascii=False, indent=2), encoding='utf-8')
    return path
