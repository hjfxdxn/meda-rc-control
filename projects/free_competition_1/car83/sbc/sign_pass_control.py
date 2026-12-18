"""Sign-only course: pass stop signs, stop before signals, no colored-line dependency."""
from competition_policy import RouteControl


class Passage:
    def __init__(self, coast_seconds=.6):
        self.coast_seconds=coast_seconds
        self.hits=0
        self.near=False
        self.edge=False
        self.close_exit=False
        self.largest=0
        self.missing_motion=0.
        self.last_time=None
        self.last_seen=None
        self.served=False
        self.served_at=0.
        self.phase='SEARCH'

    def update(self, detections, shape, now, moving):
        dt=min(.2,max(0,now-self.last_time)) if self.last_time is not None else 0
        self.last_time=now
        h,w=shape[:2]
        d=max(detections,key=lambda d:(d.box[3]-d.box[1]),default=None)
        if d and self.near and d.box[3]-d.box[1]<self.largest*.5:
            d=None  # A different small sign ahead does not replace the near sign.
        if self.served:
            if d:
                self.last_seen=now
            elif self.last_seen is None or now-self.last_seen>1.2:
                if now-self.served_at>2:
                    coast=self.coast_seconds
                    self.__init__(coast)
                    self.last_time=now
            return False
        if d:
            self.last_seen=now
            self.hits+=1
            x1,y1,x2,y2=d.box
            size=y2-y1
            self.largest=max(self.largest,size)
            self.missing_motion=0
            if self.hits>=3:
                self.phase='APPROACH'
                self.near |= size>=h*.25 or (size>=h*.12 and y2>=h*.7)
                if self.near:
                    self.phase='NEAR'
                    self.edge |= x1<=w*.08 or x2>=w*.92 or y2>=h*.88
                    if self.edge:
                        self.phase='EXIT_EDGE'
                        self.close_exit |= d.label=='stop' and (y2>=.84*h or
                                            (size>=.35*h and (x1<=.03*w or x2>=.97*w)))
            return False
        if self.hits<3:
            self.hits=0
        if self.near and self.edge:
            self.phase='PASS_CONFIRM'
            if moving:
                self.missing_motion+=dt
            # A brief missed detection is not enough; require commanded travel.
            delay=.4+self.coast_seconds*(.5 if self.close_exit else 1.)
            if moving and self.missing_motion>=delay:
                self.served=True
                self.served_at=now
                self.phase='PASSED'
                return True
        elif self.near and self.last_seen is not None and now-self.last_seen>1:
            self.phase='LOST_BEFORE_PASS'
        return False


class SignPassControl(RouteControl):
    def __init__(self, line_y=.65, hold_seconds=2., goal_after_stops=0, pass_seconds=.6):
        # The old red-line finish/count inference is deliberately disabled.
        super().__init__(line_y,hold_seconds,0)
        if not 0<=pass_seconds<=3:
            raise ValueError('Pass delay must be between 0 and 3 seconds')
        self.stop_pass=Passage(pass_seconds)
        self.slow_pass=Passage(pass_seconds)
        self.slow_passages=0
        self.previous_drive=0
        self.signal_served=False
        self.signal_absent=None
        self.sign_status='SEARCH'

    def step(self, observation, request, now):
        # Retain route/no-entry logic while excluding all former colored-line events.
        clean=dict(observation,markings=[])
        steer,drive,reason=super().step(clean,request,now)
        moving=self.previous_drive>0 and observation.get('motion_confirmed',True) and request[1] in ('follow','left','right')
        shape=observation.get('shape',(480,640))
        stops=[d for d in self.detections if d.label=='stop']
        slows=[d for d in self.detections if d.label=='slow']
        stop_event=self.stop_pass.update(stops,shape,now,moving)
        slow_event=self.slow_pass.update(slows,shape,now,moving)
        if stop_event:
            self.stop_count+=1
            if self.hold!='SIGNAL':
                self.hold='STOP_SIGN'
                self.hold_until=now+self.hold_seconds
        # Enter as soon as the first near sign is stable. Never speed up on a lost exit.
        if self.slow_pass.near and not self.slow_pass.served:
            self.slow=True
        if slow_event:
            self.slow_passages+=1
            self.slow=self.slow_passages!=2
        signals=[d for d in self.detections if d.label in ('traffic_red','traffic_green')]
        if signals:
            self.signal_absent=None
        elif self.signal_absent is None:
            self.signal_absent=now
        elif now-self.signal_absent>1.5 and self.hold is None:
            self.signal_served=False
        stable_signal=bool(self.stable & {'traffic_red','traffic_green'})
        close_signal=any(d.box[3]>=shape[0]*.55 or d.box[3]-d.box[1]>=shape[0]*.22 for d in signals)
        if stable_signal and close_signal and not self.signal_served:
            self.signal_served=True
            self.hold='SIGNAL'
            self.hold_until=now+self.hold_seconds
        if self.hold:
            drive=0
            reason=self.hold
        elif self.stop_pass.phase=='LOST_BEFORE_PASS':
            drive=0
            reason='STOP_SIGN_LOST_BEFORE_PASS'
        elif drive:
            drive=1 if self.slow else 2
            reason='SLOW_ZONE' if self.slow else 'FOLLOW_PATH'
        self.sign_status='Stop: '+self.stop_pass.phase+' | Slow: '+self.slow_pass.phase
        self.previous_drive=drive
        return steer,drive,reason
