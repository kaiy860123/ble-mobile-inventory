"""Copyable numerical primitives, NOT a complete/validated BLE tracker.

Caller owns initialization/multimodality, clocks, per-target state, calibration,
independent GNSS errors, prediction horizon and quality decisions. No truth input.
"""
import math
import numpy as np


def _state(mean, covariance):
    x, p = np.asarray(mean, float), np.asarray(covariance, float)
    if x.shape != (4,) or p.shape != (4,4) or not np.isfinite(x).all() or not np.isfinite(p).all():
        raise ValueError('Expected finite [x,y,vx,vy] and 4x4 P')
    if not np.allclose(p,p.T,rtol=1e-9,atol=1e-12) or np.linalg.eigvalsh(p).min() <= 0:
        raise ValueError('P must be symmetric positive definite')
    return x,p


def cv_predict(mean, covariance, dt_s, accel_psd):
    """White continuous acceleration PSD: q has units m^2/s^3, not (m/s^2)^2."""
    x,p=_state(mean,covariance)
    dt,q=float(dt_s),float(accel_psd)
    if not math.isfinite(dt) or not math.isfinite(q) or dt < 0 or q < 0:
        raise ValueError('dt and q must be finite nonnegative values')
    f=np.array([[1,0,dt,0],[0,1,0,dt],[0,0,1,0],[0,0,0,1]],float)
    noise=q*np.array([[dt**3/3,0,dt**2/2,0],[0,dt**3/3,0,dt**2/2],
                      [dt**2/2,0,dt,0],[0,dt**2/2,0,dt]],float)
    out=f@p@f.T+noise
    return f@x,(out+out.T)/2


def rssi_observation(mean, scanner_xyz, target_height_m, p1_dbm, n):
    x=np.asarray(mean,float);q=np.asarray(scanner_xyz,float)
    if x.shape!=(4,) or q.shape!=(3,) or not np.isfinite(x).all() or not np.isfinite(q).all():
        raise ValueError('State/scanner shape or values invalid')
    if not all(math.isfinite(float(v)) for v in (target_height_m,p1_dbm,n)) or n<=0:
        raise ValueError('Link parameters must be finite; n>0')
    delta=np.array([x[0]-q[0],x[1]-q[1],target_height_m-q[2]])
    d2=float(delta@delta)
    if d2<.25:raise ValueError('Near-field <0.5m: this log-distance linearization is not applicable')
    gradient=-10*n/math.log(10)*delta/d2
    h=float(p1_dbm-5*n*math.log10(d2))
    H=np.array([gradient[0],gradient[1],0,0])
    return h,H,-gradient,gradient[2]


def rssi_update(mean,covariance,*,rssi_dbm,scanner_xyz,scanner_cov_m2,
                target_height_m,p1_dbm,n,sigma_rssi_db,target_height_sigma_m=0.,
                extra_variance_db2=0.,nis_gate=6.6348966010212145):
    """Update once per new measurement, at its own timestamp. Independent GNSS approximation."""
    x,p=_state(mean,covariance);s=np.asarray(scanner_cov_m2,float)
    if s.shape!=(3,3) or not np.isfinite(s).all() or not np.allclose(s,s.T) or np.linalg.eigvalsh(s).min() < -1e-12:
        raise ValueError('Scanner covariance must be 3x3 PSD')
    vals=(rssi_dbm,sigma_rssi_db,target_height_sigma_m,extra_variance_db2,nis_gate)
    if not all(math.isfinite(float(v)) for v in vals) or not -127<=rssi_dbm<=0 or sigma_rssi_db<=0 or target_height_sigma_m<0 or extra_variance_db2<0 or nis_gate<=0:
        raise ValueError('Invalid measurement/noise/gate')
    h,H,Js,Jz=rssi_observation(x,scanner_xyz,target_height_m,p1_dbm,n)
    R=float(sigma_rssi_db**2+Js@s@Js+Jz**2*target_height_sigma_m**2+extra_variance_db2)
    innovation=float(rssi_dbm-h);S=float(H@p@H+R);nis=innovation**2/S
    diagnostics={'accepted':nis<=nis_gate,'innovation_db':innovation,'innovation_variance_db2':S,'nis':nis}
    if not diagnostics['accepted']:return x.copy(),p.copy(),diagnostics
    gain=p@H/S;new_mean=x+gain*innovation
    a=np.eye(4)-np.outer(gain,H)
    new_cov=a@p@a.T+np.outer(gain,gain)*R  # Joseph form
    return new_mean,(new_cov+new_cov.T)/2,diagnostics
