"""Limit motion using current-frame evidence. Never override a stop request."""


class PathContinuity:
    def __init__(self):
        self.last = self.strong = self.anchor = None
        self.good = self.steer = 0
        self.route = None

    def filter(self, obs, request, steer, drive, reason, now):
        if not drive:
            self.__init__()
            return steer, 0, reason
        path = obs.get('path', [])
        h, w = obs['shape'][:2]
        if len(path) < 4 or path[0][1] < .70*h or request[1] not in ('follow', 'left', 'right'):
            self.__init__()
            return 0, 0, 'PATH_LOST'
        x = path[0][0]
        span = path[0][1] - path[-1][1]
        if self.last is not None and (not 0 < now-self.last <= .25 or abs(x-self.anchor) > .10*w):
            self.__init__()
        self.last = now
        if span < .19*h:
            budget = .12 if span < .14*h else .20
            # Only a short, still visible straight trunk may extend a confirmed track.
            if (span < .10*h or self.strong is None or now-self.strong > budget
                    or self.route != 'follow' or request[1] != 'follow'
                    or obs.get('visible_fork') or abs(x-self.anchor) > .045*w
                    or abs(steer-self.steer) > 8):
                self.__init__()
                return 0, 0, 'PATH_LOST'
            self.good = 1
            self.steer = round(.7*self.steer + .3*steer)
            return self.steer, 1, 'PARTIAL_TRACK'
        if self.route != request[1]:
            joined = (self.strong is not None and now-self.strong<=.20 and
                      'follow' in (self.route,request[1]) and len(path)>=8 and
                      abs(x-self.anchor)<.05*w and abs(steer-self.steer)<=12)
            if joined:
                self.good=1
            else:
                self.good = 0
                self.strong = None
        if self.good and abs(steer-self.steer) > 16:
            # Only follow a sharp bend if the current path is spatially continuous.
            curve = (len(path)>=8 and not obs.get('visible_fork') and
                     abs(x-self.anchor)<.04*w and
                     all(abs(b[0]-a[0])<=.045*w for a,b in zip(path,path[1:])))
            if curve:
                self.good = 1
                steer = max(self.steer-10,min(self.steer+10,steer))
            else:
                self.good = 0
                self.strong = None
        self.route = request[1]
        self.anchor = x
        self.good += 1
        if self.good == 1:
            self.steer = steer
            return 0, 0, 'CONFIRM_PATH'
        self.strong = now
        self.steer = round(.35*self.steer + .65*steer)
        if abs(x-.5*w)>.34*w and drive==2:
            return self.steer, 1, 'EDGE_TRACK'
        if self.good < 4 and drive == 2:
            return self.steer, 1, 'RECOVER_PATH'
        return self.steer, drive, reason
