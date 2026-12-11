"""Bounded, reversible image-based straight-running compensation, not mechanical calibration."""
from collections import deque
import math
import statistics

class AdaptiveTrim:
    def __init__(self,initial_us=0,backlash_us=8):
        if not -30<=initial_us<=30 or not 0<=backlash_us<=20:
            raise ValueError('Trim must be within +/-30 us; backlash estimate 0..20 us')
        self.accepted=float(initial_us);self.bias=float(initial_us)
        self.backlash=backlash_us;self.samples=deque();self.phase='COLLECT'
        self.reason='Waiting for steady forward evidence';self.cooldown=0.
        self.last_time=None;self.last_sign=0;self.last_step=0.;self.probe_start=0.
        self.origin=self.bias;self.direction=0;self.baseline=0.;self.accepted_probes=0

    def _rollback(self,reason,now):
        self.bias=self.accepted;self.samples.clear();self.phase='FROZEN'
        self.cooldown=now+2.;self.reason=reason

    def reset_window(self):
        # Retain only verified temporary compensation, never a partly tested probe.
        self.bias=self.accepted;self.samples.clear();self.phase='COLLECT'
        self.last_time=None;self.last_sign=0;self.reason='Fresh run evidence required'

    def snapshot(self):
        return {'phase':self.phase,'temporary_offset_us':round(self.bias),
                'accepted_temporary_offset_us':round(self.accepted),
                'accepted_probes':self.accepted_probes,'reason':self.reason,
                'backlash_estimate_us':self.backlash,'physical_centre_confirmed':False}

    def update(self,now,error,gap,*,moving,valid,feedback_ok=True):
        if not all(isinstance(v,(int,float)) and math.isfinite(v) for v in (now,error,gap)):
            self._rollback('Invalid observation',now if math.isfinite(now) else 0);return self.snapshot()
        elapsed=0 if self.last_time is None else now-self.last_time
        self.last_time=now
        if not moving or not valid or not feedback_ok or gap<=8 or abs(error)>.15 or elapsed>.3 or elapsed<0:
            self._rollback('Paused: motion, vision, range or servo feedback unsuitable',now)
            return self.snapshot()
        sign=1 if error>.02 else -1 if error<-.02 else 0
        if sign and self.last_sign and sign!=self.last_sign:
            self._rollback('Direction reversal: allow linkage backlash to settle',now)
            self.last_sign=sign;return self.snapshot()
        if sign:self.last_sign=sign
        if now<self.cooldown:return self.snapshot()
        if self.phase=='FROZEN':self.phase='COLLECT';self.samples.clear()
        self.samples.append((now,error,gap))
        while self.samples and now-self.samples[0][0]>1.5:self.samples.popleft()
        if len(self.samples)<6 or now-self.samples[0][0]<1.2:
            self.reason='Collecting continuous observations';return self.snapshot()
        mean=statistics.mean(s[1] for s in self.samples)
        progress=self.samples[0][2]-self.samples[-1][2]
        spread=statistics.pstdev(s[1] for s in self.samples)
        trend=abs(self.samples[-1][1]-self.samples[0][1])/(now-self.samples[0][0])
        if progress<.03 or spread>.015 or trend>.025:
            self._rollback('No reliable forward progress or still correcting initial heading',now)
            return self.snapshot()
        if self.phase=='COLLECT':
            if abs(mean)<.025:
                self.reason='Inside visual deadband: keep temporary centre';return self.snapshot()
            self.direction=1 if mean>0 else -1
            if abs(self.accepted+2*self.direction)>30:
                self.phase='LIMIT';self.reason='Trim bound reached: inspect mechanics';return self.snapshot()
            self.origin=self.accepted;self.baseline=abs(mean);self.probe_start=now
            self.last_step=now-.5;self.phase='RAMP'
        if self.phase=='RAMP':
            # Gradual take-up, never a sudden reversal kick or a fictitious measured dead zone.
            if abs(mean)<.02 or abs(self.bias-self.origin)>=self.backlash+2 or abs(self.bias)>=30:
                self.phase='SETTLE';self.probe_start=now;self.samples.clear()
            elif now-self.last_step>=.5:
                self.bias=max(-30,min(30,self.bias+2*self.direction));self.last_step=now
                self.reason='Testing +/-2 us steps through estimated linkage play'
        elif self.phase=='SETTLE' and now-self.probe_start>=2:
            if abs(mean)<=self.baseline*.8:
                self.accepted=self.bias;self.accepted_probes+=1;self.phase='COLLECT'
                self.reason='Image error reduced; retain temporary compensation'
                self.cooldown=now+2.;self.samples.clear()
            else:
                self._rollback('No verified improvement: rolled back probe',now)
                self.cooldown=now+5.
        return self.snapshot()

    def command(self,correction):
        # Reserve 30 us for trim and 50 us for ordinary steering within ps1 limits.
        return int(round(max(-80,min(80,self.bias+max(-50,min(50,correction))))))
