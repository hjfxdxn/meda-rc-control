"""Latched approach policy. Fixed distance thresholds need physical validation."""
import math

class PrecisionPolicy:
    def __init__(self,slow_m=8.,stop_m=6.,maximum_seconds=15.):
        if not all(math.isfinite(x) for x in (slow_m,stop_m,maximum_seconds)) or not 0<stop_m<slow_m or maximum_seconds<=0:
            raise ValueError('Require 0 < stop distance < slow distance and positive timeout')
        self.slow_m=slow_m;self.stop_m=stop_m;self.maximum_seconds=maximum_seconds
        self.started=None;self.halt=None;self.slow=False
        self.last_range=None
        self.rechecking=False

    def step(self,now,uno_state,valid,gap,steer,recoverable=False):
        if self.halt:return 0,0,self.halt
        if uno_state!='RUNNING':return 0,0,uno_state or 'NO_UNO'
        if self.started is None:self.started=now
        if now-self.started>=self.maximum_seconds:self.halt='TIME_LIMIT'
        elif self.rechecking and now-self.last_range[0]>.45:self.halt='VISION_LOST'
        elif not valid or gap is None or not math.isfinite(gap):
            if (recoverable and not self.slow and self.last_range and
                    self.last_range[1]>self.slow_m+1 and 0<now-self.last_range[0]<=.45):
                self.rechecking=True
                return 0,0,'RECHECK_RANGE'
            self.halt='VISION_LOST'
        elif gap<=self.stop_m:self.halt='STOP_DISTANCE_REACHED'
        if self.halt:return 0,0,self.halt
        if self.rechecking:
            if gap>self.last_range[1]+.5 or gap<self.last_range[1]-2:
                self.halt='VISION_LOST'
                return 0,0,self.halt
            self.rechecking=False
            self.slow=True
        self.last_range=(now,gap)
        if gap<=self.slow_m:self.slow=True
        return max(-80,min(80,int(steer))),1 if self.slow else 2,'SLOW_APPROACH' if self.slow else 'APPROACH'
