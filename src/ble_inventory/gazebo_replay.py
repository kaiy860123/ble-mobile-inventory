"""Convert member estimator snapshots, without solving positions or reading truth."""
import argparse
import copy
import hashlib
import json
import math
from pathlib import Path


def number(value, label):
    if isinstance(value, bool) or not isinstance(value, (int, float)) or not math.isfinite(value):
        raise ValueError(f'{label}: finite number required')
    return value


def keys(value, allowed, label):
    if not isinstance(value, dict) or set(value) - set(allowed):
        raise ValueError(f'{label}: unknown fields (truth must stay separate)')


def identifier(value):
    if not isinstance(value, str) or not value.strip() or len(value) > 64:
        raise ValueError('IDs must be nonempty strings, at most 64 characters')
    return value


def convert(metadata, snapshots):
    keys(metadata, ['kind', 'origin', 'run_id', 'frame_id', 'bounds_m', 'start_utc_s',
                    'scanner_id', 'target_ids', 'ttl_s', 'position_kind', 'estimator', 'versions'], 'metadata')
    if metadata['kind'] != 'gazebo-web-recording-v1' or metadata['origin'] not in ('gazebo', 'synthetic'):
        raise ValueError('Unsupported recording kind/origin')
    if metadata['position_kind'] not in ('gnss', 'fused', 'ideal_reference'):
        raise ValueError('Declare GNSS/fused/ideal_reference position source')
    run = identifier(metadata['run_id'])
    frame_id = identifier(metadata['frame_id'])
    scanner_id = identifier(metadata['scanner_id'])
    targets = metadata['target_ids']
    if not isinstance(targets, list) or not targets or len(targets) > 256:
        raise ValueError('Provide 1–256 expected target IDs')
    targets = [identifier(t) for t in targets]
    if len(set(targets + [scanner_id])) != len(targets) + 1:
        raise ValueError('Duplicate scanner/target ID')
    bounds = metadata['bounds_m']
    if not isinstance(bounds, list) or len(bounds) != 4:
        raise ValueError('bounds_m requires [xmin,ymin,xmax,ymax]')
    for v in bounds:
        number(v, 'bounds')
    if bounds[0] >= bounds[2] or bounds[1] >= bounds[3]:
        raise ValueError('Invalid bounds')
    start = number(metadata['start_utc_s'], 'start_utc_s')
    ttl = number(metadata['ttl_s'], 'ttl_s')
    if start <= 0 or ttl <= 0:
        raise ValueError('Positive UTC start and TTL required')
    if not isinstance(metadata['estimator'], str) or not metadata['estimator'].strip():
        raise ValueError('Declare estimator name/version')
    frames, seen, previous, history = [], set(), -1, {}

    def device(row, now, is_scanner=False):
        keys(row, ['id', 'quality', 'reason', 'position', 'position_t_s', 'last_seen_t_s', 'rssi_dbm'], 'device')
        key = identifier(row['id'])
        quality = row['quality']
        if quality not in ('valid', 'insufficient', 'stale', 'unseen'):
            raise ValueError('Use valid/insufficient/stale/unseen, not confirmed')
        last, pt = row.get('last_seen_t_s'), row.get('position_t_s')
        for label, value in [('last_seen_t_s', last), ('position_t_s', pt)]:
            if value is not None and not 0 <= number(value, label) <= now:
                raise ValueError(f'{label}: future/negative time')
        pos = row.get('position')
        if pos is not None:
            keys(pos, ['x_m', 'y_m', 'z_m', 'residual_m'], 'position')
            for axis in ('x_m', 'y_m', 'z_m'):
                number(pos[axis], axis)
            if pt is None:
                raise ValueError('Position requires its actual estimate time')
            if 'residual_m' in pos and number(pos['residual_m'], 'residual_m') < 0:
                raise ValueError('Negative residual')
        elif pt is not None:
            raise ValueError('Position time without position')
        if quality == 'valid' and (pos is None or last is None):
            raise ValueError('Valid requires position and last observation time')
        if quality == 'unseen' and (last is not None or pos is not None):
            raise ValueError('Unseen cannot contain observations/position')
        old = history.get(key)
        if old:
            for idx, value in enumerate((last, pt)):
                if old[idx] is not None and (value is None or value < old[idx]):
                    raise ValueError('Device time must not regress or disappear')
            if pt is not None and pt == old[1] and pos != old[2]:
                raise ValueError('Changed position requires a new estimate time')
        history[key] = (last, pt, copy.deepcopy(pos))
        visible = last is not None and now - last <= ttl
        if last is not None and not is_scanner:
            seen.add(key)
        if quality == 'valid' and (not visible or now - pt > ttl):
            quality = 'stale'
        if quality == 'stale' and pos is None:
            quality = 'insufficient' if last is not None else 'unseen'
        rssi = row.get('rssi_dbm')
        if rssi is not None and not -127 <= number(rssi, 'rssi_dbm') <= 0:
            raise ValueError('RSSI outside [-127,0] dBm')
        reason = row.get('reason', '')
        if not isinstance(reason, str):
            raise ValueError('reason must be text')
        if quality == 'stale':
            reason = '資料或位置過期；保留最後估計'
        return {'id': key, 'role': 'scanner' if is_scanner else 'target', 'quality': quality,
                'reason': reason, 'visible': visible, 'last_seen': start + last if last is not None else None,
                'position_at': start + pt if pt is not None else None, 'rssi_dbm': rssi,
                'position': {**pos, 'frame_id': frame_id, 'wgs84': None} if pos else None,
                'age_s': now - last if last is not None else None}

    for snapshot in snapshots:
        if len(frames) >= 20000:
            raise ValueError('Web supports at most 20,000 frames; split the run explicitly')
        keys(snapshot, ['t_s', 'scanner', 'targets'], 'snapshot')
        t = number(snapshot['t_s'], 't_s')
        if t < 0 or t <= previous:
            raise ValueError('Snapshot simulation times must strictly increase')
        previous = t
        if snapshot['scanner']['id'] != scanner_id:
            raise ValueError('Wrong scanner ID')
        rows = snapshot['targets']
        if not isinstance(rows, list) or len(rows) != len(targets) or {r['id'] for r in rows} != set(targets):
            raise ValueError('Each snapshot must include the full expected target roster exactly once')
        scanner = device(snapshot['scanner'], t, True)
        devices = [device(r, t) for r in rows]
        stamp = number(start + t, 'mapped UTC')
        frames.append({'schema_version': '1.0', 'run_id': run, 'source': 'simulation',
                       'input_mode': 'gazebo-results', 'timestamp': stamp, 'simulation_time_s': t,
                       'active': True, 'started_at': start, 'last_observation_at': scanner['last_seen'],
                       'counts': {'inventoried': len(seen), 'visible': sum(d['visible'] for d in devices),
                                  'expected': len(targets)}, 'scanner': scanner, 'devices': devices,
                       'trajectory': [], 'site': {'frame_id': frame_id, 'bounds_m': bounds,
                                                  'georeference': None, 'configuration_status': 'simulation'},
                       'provenance': copy.deepcopy(metadata)})
    if not frames:
        raise ValueError('Empty recording')
    frames[-1]['active'] = False
    return {'schema_version': '1.0', 'kind': 'ble-inventory-replay', 'frames': frames}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('recording', type=Path, help='Directory with metadata.json and snapshots.jsonl')
    parser.add_argument('--output', type=Path, required=True)
    args = parser.parse_args()
    try:
        metadata_path = args.recording / 'metadata.json'
        snapshots_path = args.recording / 'snapshots.jsonl'
        metadata = json.loads(metadata_path.read_text(encoding='utf-8-sig'))
        snapshots = (json.loads(line) for line in snapshots_path.read_text(encoding='utf-8-sig').splitlines() if line.strip())
        replay = convert(metadata, snapshots)
        replay['input_sha256'] = {p.name: hashlib.sha256(p.read_bytes()).hexdigest()
                                  for p in (metadata_path, snapshots_path)}
        encoded = json.dumps(replay, ensure_ascii=False, allow_nan=False)
        if len(encoded.encode('utf-8')) > 50 * 1024 * 1024:
            raise ValueError('Web import limit is 50 MB; split the run explicitly')
        args.output.parent.mkdir(parents=True, exist_ok=True)
        with args.output.open('x', encoding='utf-8') as output:
            output.write(encoded)
        print(f'Created {args.output}: {len(replay["frames"])} frames; simulation only')
    except (ValueError, KeyError, TypeError, OSError) as error:
        parser.exit(1, f'Conversion failed: {error}\n')


if __name__ == '__main__':
    main()
