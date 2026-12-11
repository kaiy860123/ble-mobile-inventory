"""Generate synthetic wiring data only. No Gazebo or localization accuracy evidence."""
import json
import argparse
from pathlib import Path

parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument('--output', type=Path, default=Path(__file__).resolve().parent / 'synthetic-run')
root = parser.parse_args().output
root.mkdir(parents=True, exist_ok=True)
metadata = {
    'kind': 'gazebo-web-recording-v1', 'origin': 'synthetic', 'run_id': 'synthetic-wiring-001',
    'frame_id': 'ENU_m', 'bounds_m': [-5, -5, 20, 15], 'start_utc_s': 1796860800,
    'scanner_id': 'UAV01', 'target_ids': ['T01', 'T02'], 'ttl_s': 3,
    'position_kind': 'gnss', 'estimator': 'synthetic-wiring-only',
    'versions': {'generator': '1.0', 'gazebo': 'not used'},
}
with (root / 'metadata.json').open('x', encoding='utf-8') as f:
    json.dump(metadata, f, ensure_ascii=False, indent=2)
with (root / 'snapshots.jsonl').open('x', encoding='utf-8') as f:
    for t in range(20):
        scanner = {'id': 'UAV01', 'quality': 'valid', 'last_seen_t_s': t, 'position_t_s': t,
                   'position': {'x_m': t * 0.7, 'y_m': 2 + (t % 5) * 0.5, 'z_m': 5}}
        tag = {'id': 'T01', 'quality': 'unseen'}
        if t >= 2:
            tag = {'id': 'T01', 'quality': 'insufficient', 'last_seen_t_s': min(t, 10),
                   'rssi_dbm': -65, 'reason': '合成範例：移動觀測不足'}
        if t >= 6:
            tag.update(quality='valid', position_t_s=min(t, 10),
                       position={'x_m': 8, 'y_m': 7, 'z_m': 1}, reason='合成接線位置，非精度結果')
        f.write(json.dumps({'t_s': t, 'scanner': scanner,
                            'targets': [tag, {'id': 'T02', 'quality': 'unseen'}]}, ensure_ascii=False) + '\n')
print(root)
