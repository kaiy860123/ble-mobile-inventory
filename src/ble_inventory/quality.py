"""Optional causal localization quality primitives; no ground truth or network access.

Covariance values are local model proxies, not calibrated confidence regions.
The legacy solver is unchanged; callers explicitly opt into these candidates.
"""
from collections import deque
import math
import numpy as np
from .positioning import multilaterate


DEFAULTS = {
    'enabled': False, 'weighting': False, 'age_weighting': False,
    'consensus': False, 'tracking': False, 'target_quality': False,
    'rssi_window_s': 12.0, 'rssi_sigma_floor_db': 2.0,
    'distance_sigma_floor_m': 0.75, 'age_tau_s': 1.5,
    'target_max_scanner_sigma_m': 2.5, 'target_motion_sigma_factor': 0.5,
    'tracker_max_gap_s': 5.0, 'tracker_acceleration_std': 1.0,
    'tracker_innovation_gate': 16.0,
}
FLAGS = ('weighting', 'age_weighting', 'consensus', 'tracking', 'target_quality')


def _number(value, label, positive=False, nonnegative=False):
    if isinstance(value, bool) or not isinstance(value, (int, float)) or not math.isfinite(value):
        raise ValueError(f'{label} must be finite')
    if (positive and value <= 0) or (nonnegative and value < 0):
        raise ValueError(f'Invalid {label}')
    return float(value)


def quality_options(config):
    raw = config.get('localization_quality', {})
    if not isinstance(raw, dict) or set(raw) - set(DEFAULTS):
        raise ValueError('Unknown localization_quality options')
    result = {**DEFAULTS, **raw}
    for key in ('enabled', *FLAGS):
        if not isinstance(result[key], bool):
            raise ValueError(f'{key} must be boolean')
    for key in set(DEFAULTS) - {'enabled', *FLAGS}:
        result[key] = _number(result[key], key, positive=True)
    if not result['enabled']:
        for key in FLAGS:
            result[key] = False
    return result


class RssiWindow:
    def __init__(self, seconds=12.0, floor_db=2.0):
        self.seconds = _number(seconds, 'window', positive=True)
        self.floor_db = _number(floor_db, 'floor_db', positive=True)
        self.values = deque(maxlen=240)

    def add(self, timestamp, rssi):
        timestamp = _number(timestamp, 'timestamp', positive=True)
        rssi = _number(rssi, 'RSSI')
        if self.values and timestamp < self.values[-1][0]:
            raise ValueError('Out-of-order RSSI quality observation')
        self.values.append((timestamp, rssi))
        while self.values and timestamp - self.values[0][0] > self.seconds:
            self.values.popleft()

    def summary(self):
        values = np.asarray([v for _, v in self.values])
        if len(values) < 4:
            return {'samples': len(values), 'sigma_db': self.floor_db}
        median = float(np.median(values))
        # MAD is causal and robust; the SD term still notices isolated spikes.
        sigma = max(self.floor_db, 1.4826 * float(np.median(np.abs(values-median))),
                    0.5 * float(np.std(values)))
        return {'samples': len(values), 'sigma_db': sigma}


def range_sigma(distance_m, rssi_sigma_db, exponent, height_difference_m=0.0, floor_m=0.75):
    d = _number(distance_m, 'distance', positive=True)
    sigma = _number(rssi_sigma_db, 'RSSI sigma', nonnegative=True)
    n = _number(exponent, 'exponent', positive=True)
    height = _number(height_difference_m, 'height difference')
    floor = _number(floor_m, 'distance floor', positive=True)
    if d <= abs(height):
        raise ValueError('Range inconsistent with height')
    horizontal = math.sqrt(d*d-height*height)
    propagated = math.log(10)/(10*n)*d*sigma*d/horizontal
    return math.hypot(propagated, floor)


def covariance_proxy(points, xy, sigmas, age_weights=None):
    p = np.asarray(points, dtype=float)
    xy = np.asarray(xy, dtype=float)
    sigma = np.asarray(sigmas, dtype=float)
    age = np.ones(len(p)) if age_weights is None else np.asarray(age_weights, dtype=float)
    if (p.ndim != 2 or p.shape[1] != 2 or xy.shape != (2,) or sigma.shape != (len(p),)
            or age.shape != (len(p),) or not all(np.isfinite(v).all() for v in (p, xy, sigma, age))
            or np.any(sigma <= 0) or np.any(age <= 0) or np.any(age > 1)):
        raise ValueError('Invalid local covariance inputs')
    delta = xy-p
    lengths = np.linalg.norm(delta, axis=1)
    if np.any(lengths < 1e-6):
        raise ValueError('Covariance geometry coincides with a reference')
    jacobian = delta/lengths[:, None]
    information = jacobian.T @ ((age/sigma**2)[:, None]*jacobian)
    if np.linalg.matrix_rank(information) < 2:
        raise ValueError('Degenerate local covariance geometry')
    covariance = np.linalg.inv(information)
    if not np.isfinite(covariance).all():
        raise ValueError('Nonfinite covariance proxy')
    return covariance.tolist()


def solve_quality(points, distances, sigmas, age_weights=None, consensus=False, min_baseline_m=0.0):
    p, d, s = (np.asarray(v, dtype=float) for v in (points, distances, sigmas))
    age = np.ones(len(p)) if age_weights is None else np.asarray(age_weights, dtype=float)
    if (not isinstance(consensus, bool) or s.shape != d.shape or d.ndim != 1
            or age.shape != d.shape or not np.isfinite(s).all() or not np.isfinite(age).all()
            or np.any(s <= 0) or np.any(age <= 0) or np.any(age > 1)):
        raise ValueError('Invalid quality scales or weights')
    # Legacy checks provide the same minimum sample, geometry and baseline guard.
    initial = multilaterate(p, d, min_baseline_m)

    def fit(indices):
        indices = np.asarray(indices, dtype=int)
        pp, dd, ss, aa = p[indices], d[indices], s[indices], age[indices]
        seed = multilaterate(pp, dd, min_baseline_m)
        estimate = np.array([seed['x_m'], seed['y_m']])
        for _ in range(40):
            delta = estimate-pp
            predicted = np.maximum(np.linalg.norm(delta, axis=1), 1e-6)
            residual = predicted-dd
            normalized = np.abs(residual)/ss
            weights = aa/ss**2*np.minimum(1.0, 1.5/np.maximum(normalized, 1e-6))
            jacobian = delta/predicted[:, None]
            step = np.linalg.lstsq(jacobian*np.sqrt(weights[:, None]), residual*np.sqrt(weights), rcond=None)[0]
            if not np.isfinite(step).all():
                raise ValueError('Unstable quality solution')
            length = np.linalg.norm(step)
            if length > 5:
                step *= 5/length
            estimate -= step
            if length < 1e-6:
                break
        errors = np.linalg.norm(estimate-p, axis=1)-d
        standardized = np.abs(errors)/s
        score = float(np.mean(np.minimum(standardized, 3.0)**2))
        return estimate, errors, standardized, score, seed

    selected = list(range(len(p)))
    best = fit(selected)
    # A four-anchor set cannot independently support dropping one bad link.
    if consensus and len(p) >= 5:
        for excluded in range(len(p)):
            indices = [i for i in range(len(p)) if i != excluded]
            try:
                candidate = fit(indices)
            except ValueError:
                continue
            _, _, normalized, score, _ = candidate
            prior_kept_score = float(np.mean(best[2][indices]**2))
            kept_score = float(np.mean(normalized[indices]**2))
            if (normalized[excluded] > 3 and np.max(normalized[indices]) <= 2.5
                    and kept_score < prior_kept_score*0.8 and score < best[3]):
                best, selected = candidate, indices
    estimate, errors, normalized, _, seed = best
    selected_array = np.asarray(selected, dtype=int)
    rms = float(np.sqrt(np.mean(errors[selected_array]**2)))
    result = {**initial, 'x_m': float(estimate[0]), 'y_m': float(estimate[1]),
              'residual_m': rms, 'samples': len(selected), 'geometry_condition': seed['geometry_condition'],
              'all_residual_m': float(np.sqrt(np.mean(errors**2))),
              'normalized_residual_rms': float(np.sqrt(np.mean(normalized[selected_array]**2))),
              'selected_indices': selected, 'excluded_indices': [i for i in range(len(p)) if i not in selected],
              'link_weights': (age/s**2).tolist(),
              'covariance_m2': covariance_proxy(p[selected_array], estimate, s[selected_array], age[selected_array])}
    if not math.isfinite(rms) or not np.isfinite(estimate).all():
        raise ValueError('Nonfinite quality position')
    return result


def geometry_score(anchors, point):
    anchors, point = np.asarray(anchors, dtype=float), np.asarray(point, dtype=float)
    if anchors.ndim != 2 or anchors.shape[1] != 2 or point.shape != (2,):
        raise ValueError('Invalid geometry shapes')
    if not np.isfinite(anchors).all() or not np.isfinite(point).all():
        raise ValueError('Geometry must be finite')
    p = anchors[:, :2]
    if len(p) < 3 or np.linalg.matrix_rank(p-p.mean(axis=0)) < 2:
        return math.inf
    delta = point[:2]-p
    lengths = np.linalg.norm(delta, axis=1)
    if np.any(lengths < 1e-6):
        return math.inf
    delta, lengths = delta[lengths > 1e-6], lengths[lengths > 1e-6]
    if len(delta) < 3:
        return math.inf
    g = delta/lengths[:, None]
    info = g.T@g
    if np.linalg.matrix_rank(info) < 2:
        return math.inf
    return float(math.sqrt(np.trace(np.linalg.inv(info))))


class PositionTracker:
    def __init__(self, max_gap_s=5.0, acceleration_std=1.0, innovation_gate=16.0):
        self.max_gap_s = _number(max_gap_s, 'max gap', positive=True)
        self.acceleration_std = _number(acceleration_std, 'acceleration', nonnegative=True)
        self.innovation_gate = _number(innovation_gate, 'innovation gate', positive=True)
        self.state = None
        self.covariance = None
        self.last_time = None
        self.last_accepted = None

    def update(self, xy, timestamp, variance_m2=1.0):
        xy = np.asarray(xy, dtype=float)
        timestamp = _number(timestamp, 'tracker timestamp', positive=True)
        variance = _number(variance_m2, 'measurement variance', positive=True)
        if xy.shape != (2,) or not np.isfinite(xy).all():
            raise ValueError('Invalid tracker position')
        if self.last_time is not None and timestamp <= self.last_time:
            raise ValueError('Tracker timestamps must increase')
        reset = self.state is None or timestamp-self.last_accepted > self.max_gap_s
        accepted, reason = True, ''
        if reset:
            self.state = np.array([xy[0], xy[1], 0., 0.])
            self.covariance = np.diag([variance, variance, 4*variance, 4*variance])
        else:
            dt = timestamp-self.last_time
            f = np.array([[1, 0, dt, 0], [0, 1, 0, dt], [0, 0, 1, 0], [0, 0, 0, 1.]])
            noise = np.array([[dt**4/4, 0, dt**3/2, 0], [0, dt**4/4, 0, dt**3/2],
                              [dt**3/2, 0, dt**2, 0], [0, dt**3/2, 0, dt**2]])*self.acceleration_std**2
            predicted = f@self.state
            p = f@self.covariance@f.T+noise
            h = np.array([[1., 0, 0, 0], [0, 1., 0, 0]])
            innovation = xy-h@predicted
            r = np.eye(2)*variance
            innovation_cov = h@p@h.T+r
            distance = float(innovation@np.linalg.solve(innovation_cov, innovation))
            accepted = distance <= self.innovation_gate
            if accepted:
                gain = np.linalg.solve(innovation_cov, h@p).T
                self.state = predicted+gain@innovation
                identity = np.eye(4)-gain@h
                self.covariance = identity@p@identity.T+gain@r@gain.T
            else:
                self.state, self.covariance = predicted, p
                reason = 'Position innovation exceeds quality gate'
        self.last_time = timestamp
        if accepted:
            self.last_accepted = timestamp
        return {'accepted': accepted, 'x_m': float(self.state[0]), 'y_m': float(self.state[1]),
                'raw_x_m': float(xy[0]), 'raw_y_m': float(xy[1]),
                'reinitialized': reset, 'reason': reason}
