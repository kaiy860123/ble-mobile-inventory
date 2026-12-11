"""Validation only: moving-target estimator outputs, never a tracking solver."""
import math

EXTENSION = 'moving-target-uncertainty-v1'


def finite(value, label):
    if isinstance(value, bool) or not isinstance(value, (int, float)) or not math.isfinite(value):
        raise ValueError(f'{label}: finite number required')
    return value


def validate_tracking(tracking, uncertainty, *, now, position_time, last_seen, position, frame_id):
    """Canonical replay uses UTC seconds; raw simulation seconds use the same checks."""
    if tracking is None:
        if uncertainty is not None:
            raise ValueError('uncertainty requires tracking')
        return
    if not isinstance(tracking, dict) or set(tracking) != {
            'model', 'phase', 'state_at', 'last_update_at', 'prediction_horizon_s', 'velocity_mps'}:
        raise ValueError('Invalid moving tracking fields')
    if not isinstance(tracking['model'], str) or not tracking['model'].strip() or len(tracking['model']) > 128:
        raise ValueError('tracking.model required')
    if tracking['phase'] not in ('updated', 'predicted', 'lost') or position is None:
        raise ValueError('tracking phase/position invalid')
    state, update = (finite(tracking[k], k) for k in ('state_at', 'last_update_at'))
    horizon = finite(tracking['prediction_horizon_s'], 'prediction horizon')
    if not 0 < horizon <= 300 or not 0 <= update <= state <= now or last_seen is None or update > last_seen:
        raise ValueError('tracking time/horizon invalid')
    if position_time is None or abs(state-position_time) > 1e-6:
        raise ValueError('tracking and position epochs must match')
    phase = tracking['phase']
    if phase != 'lost' and abs(state-now) > 1e-6:
        raise ValueError('Active moving state must be propagated to snapshot time')
    if phase == 'updated' and abs(state-update) > 1e-6:
        raise ValueError('updated state must be at its accepted measurement time')
    if phase == 'predicted' and (state <= update or state-update > horizon or now-update > horizon):
        raise ValueError('prediction beyond horizon or without elapsed time')
    velocity = tracking['velocity_mps']
    if not isinstance(velocity, list) or len(velocity) != 2:
        raise ValueError('velocity_mps requires [vx,vy]')
    for value in velocity:
        finite(value, 'velocity')
    if phase == 'lost' and uncertainty is not None:
        raise ValueError('lost must not publish a current uncertainty region')
    if phase != 'lost' and now-state > horizon:
        raise ValueError('active tracking state too old')
    if uncertainty is None:
        return
    if not isinstance(uncertainty, dict) or set(uncertainty) != {
            'kind', 'probability', 'frame_id', 'at', 'covariance_xy_m2', 'method', 'calibration'}:
        raise ValueError('Invalid uncertainty fields')
    if uncertainty['kind'] != 'gaussian_xy_covariance' or uncertainty['frame_id'] != frame_id:
        raise ValueError('uncertainty kind/frame mismatch')
    if uncertainty['method'] != tracking['model'] or uncertainty['calibration'] not in ('model_only', 'validated_simulation'):
        raise ValueError('uncertainty method/calibration mismatch')
    if not .5 <= finite(uncertainty['probability'], 'probability') <= .999:
        raise ValueError('uncertainty probability must be 0.5..0.999')
    if abs(finite(uncertainty['at'], 'uncertainty.at')-state) > 1e-6:
        raise ValueError('uncertainty/position epochs differ')
    c = uncertainty['covariance_xy_m2']
    if not isinstance(c, list) or len(c) != 2 or any(not isinstance(r, list) or len(r) != 2 for r in c):
        raise ValueError('XY covariance requires 2x2 matrix')
    a,b,d,e = (finite(v, 'covariance') for r in c for v in r)
    if max(abs(v) for v in (a,b,d,e)) > 1e12:
        raise ValueError('Covariance exceeds web numeric limit')
    scale = max(1., abs(a), abs(b), abs(d), abs(e))
    if abs(b-d) > 1e-9*scale or a <= 0 or e <= 0 or a*e-((b+d)/2)**2 <= 0:
        raise ValueError('XY covariance must be symmetric positive definite')
