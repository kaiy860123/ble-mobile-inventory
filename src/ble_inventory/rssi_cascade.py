"""Explicit causal RSSI cascades for experiments; engine defaults are unchanged."""
from collections import deque
import math
from statistics import median
from .rssi_denoising import CausalRssiFilter


class RssiCascade:
    def __init__(self, stages, hampel_window=0, max_gap_s=10.):
        if not stages:
            raise ValueError("At least one filter stage required")
        if isinstance(hampel_window, bool) or not isinstance(hampel_window, int) or hampel_window not in (0,5,7):
            raise ValueError("Unsupported Hampel window")
        if isinstance(max_gap_s, bool) or not isinstance(max_gap_s,(int,float)) or not math.isfinite(max_gap_s) or max_gap_s<=0:
            raise ValueError("Invalid gap")
        self.filters=[CausalRssiFilter(**{**stage,'max_gap_s':max_gap_s}) for stage in stages]
        self.history=deque(maxlen=hampel_window or 1)
        self.hampel_window=hampel_window
        self.max_gap_s=max_gap_s
        self.last_t=None

    def add(self, timestamp_s, rssi_dbm):
        if any(isinstance(v,bool) or not isinstance(v,(int,float)) or not math.isfinite(v) for v in (timestamp_s,rssi_dbm)):
            raise ValueError("Invalid observation")
        if not -127<=rssi_dbm<=20 or (self.last_t is not None and timestamp_s<=self.last_t):
            raise ValueError("Invalid RSSI or observation order")
        if self.last_t is None or timestamp_s-self.last_t>self.max_gap_s:
            self.history.clear()
        value=float(rssi_dbm)
        if self.hampel_window and len(self.history)>=3:
            center=median(self.history)
            scale=max(2.,1.4826*median(abs(x-center) for x in self.history))
            if abs(value-center)>3*scale:
                value=center
        self.history.append(float(rssi_dbm))
        for filt in self.filters:
            value=filt.add(timestamp_s,value)
        self.last_t=float(timestamp_s)
        return value


def cascade_configs():
    result={
        'raw':{'stages':[{'method':'raw'}]},
        'current_m3_ema065':{'stages':[{'method':'median_ema','window':3,'alpha':.65}]},
        'previous_median9':{'stages':[{'method':'median','window':9}]},
    }
    for w in (3,5,7,9):
        for a in (.15,.25,.4,.65):
            result[f'm{w}_ema{a}']={'stages':[{'method':'median','window':w},{'method':'ema','alpha':a}]}
    for w in (3,5,9):
        for q in (1.,4.):
            result[f'm{w}_kalman{q}']={'stages':[{'method':'median','window':w},{'method':'kalman','q':q,'r':36.}]}
    for h in (5,7):
        for w in (3,5):
            for a in (.25,.4,.65):
                result[f'h{h}_m{w}_ema{a}']={'hampel_window':h,'stages':[{'method':'median','window':w},{'method':'ema','alpha':a}]}
    for w in (3,5):
        for q in (1.,4.):
            result[f'h5_m{w}_kalman{q}']={'hampel_window':5,'stages':[{'method':'median','window':w},{'method':'kalman','q':q,'r':36.}]}
    result['m3_ema04_kalman4']={'stages':[{'method':'median','window':3},{'method':'ema','alpha':.4},{'method':'kalman','q':4.,'r':36.}]}
    return result
