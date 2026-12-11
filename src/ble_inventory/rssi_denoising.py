"""Causal RSSI filter candidates; opt-in experiments, not wired to the engine.

One instance per transmitter. No prediction is emitted without an observation.
The caller retains observation time and freshness. RSSI smoothing is not calibration.
"""
from collections import deque
import math
from statistics import median


class CausalRssiFilter:
    def __init__(self, method="ema", *, window=3, alpha=.4, tau_s=2.,
                 q=1., r=36., max_gap_s=10., adaptive=False):
        if method not in {"raw", "mean", "median", "ema", "median_ema", "time_ema", "hampel_ema", "kalman", "hampel_kalman"}:
            raise ValueError("Unknown RSSI filter")
        if isinstance(window, bool) or not isinstance(window, int) or not 1 <= window <= 101:
            raise ValueError("Invalid window")
        numeric = (alpha, tau_s, q, r, max_gap_s)
        if any(isinstance(v, bool) or not isinstance(v, (int, float)) or not math.isfinite(v) for v in numeric):
            raise ValueError("Nonfinite parameters")
        if not 0 < alpha <= 1 or min(tau_s, q, r, max_gap_s) <= 0:
            raise ValueError("Invalid parameters")
        self.method, self.alpha, self.tau_s = method, alpha, tau_s
        self.q, self.r, self.max_gap_s, self.adaptive = q, r, max_gap_s, adaptive
        self.values = deque(maxlen=window)
        self.last_t = self.state = None
        self.p = r

    def add(self, timestamp_s, rssi_dbm):
        if any(isinstance(v, bool) or not isinstance(v, (int, float)) or not math.isfinite(v) for v in (timestamp_s, rssi_dbm)):
            raise ValueError("Invalid observation")
        if not -127 <= rssi_dbm <= 20:
            raise ValueError("RSSI outside supported range")
        if self.last_t is not None and timestamp_s <= self.last_t:
            raise ValueError("Observation time must increase")
        dt = timestamp_s-self.last_t if self.last_t is not None else 0.
        if self.last_t is None or dt > self.max_gap_s:
            self.values.clear()
            self.state, self.p = None, self.r
        value = float(rssi_dbm)
        if self.method.startswith("hampel") and len(self.values) >= 3:
            center = median(self.values)
            scale = max(2., 1.4826*median(abs(v-center) for v in self.values))
            if abs(value-center) > 3*scale:
                value = center
        # Keep raw observations in the robust history so a persistent real step
        # eventually replaces the old regime rather than remaining rejected.
        self.values.append(float(rssi_dbm))
        if self.method in {"median", "median_ema", "time_ema"}:
            value = median(self.values)
        elif self.method == "mean":
            value = sum(self.values)/len(self.values)
        if self.state is None or self.method in {"raw", "mean", "median"}:
            self.state = value
        elif self.method.endswith("kalman"):
            prior = self.p+self.q*dt
            gain = prior/(prior+self.r)
            self.state += gain*(value-self.state)
            self.p = (1-gain)*prior
        else:
            alpha = self.alpha
            if self.method == "time_ema":
                tau = self.tau_s
                recent = list(self.values)[-3:]
                if self.adaptive and len(recent) == 3 and (all(v-self.state > 6 for v in recent) or all(v-self.state < -6 for v in recent)):
                    tau = .5
                alpha = -math.expm1(-dt/tau)
            self.state += alpha*(value-self.state)
        self.last_t = float(timestamp_s)
        return self.state


def candidate_configs():
    """Fixed candidate grid, shared by the benchmark and reproducible replay."""
    configs = {"raw": {"method":"raw"}, "current_m3_a065": {"method":"median_ema", "window":3, "alpha":.65}}
    for a in (.15,.25,.4,.65):
        configs[f"ema_a{a}"] = {"method":"ema", "alpha":a}
    for w in (3,5,9):
        configs[f"mean_w{w}"] = {"method":"mean", "window":w}
        configs[f"median_w{w}"] = {"method":"median", "window":w}
    for w in (3,5,7):
        for a in (.25,.4):
            configs[f"median_ema_w{w}_a{a}"] = {"method":"median_ema", "window":w, "alpha":a}
    for a in (.25,.4):
        configs[f"hampel_ema_a{a}"] = {"method":"hampel_ema", "window":5, "alpha":a}
    for q in (.2,1.,4.):
        for method in ("kalman","hampel_kalman"):
            configs[f"{method}_q{q}"] = {"method":method, "window":5, "q":q, "r":36.}
    for tau in (1.,2.,4.):
        for adaptive in (False,True):
            configs[f"time_ema_tau{tau}_adaptive{adaptive}"] = {"method":"time_ema", "window":3, "tau_s":tau, "adaptive":adaptive}
    return configs
