"""Near-edge red tape detection and a one-way calibrated handover."""
import math
import cv2
import numpy as np


def red_edge(frame):
    """Return the nearest long red stripe spanning the centre of the road."""
    h,w=frame.shape[:2]
    hue,sat,val=cv2.split(cv2.cvtColor(frame,cv2.COLOR_BGR2HSV))
    mask=(((hue<12)|(hue>168)) & (sat>=55) & (val>=48)).astype(np.uint8)*255
    # A sunlit pink line may lose saturation. Compare local redness with
    # adjacent pavement to avoid treating a warm colour cast as tape.
    blue,green,red=cv2.split(frame.astype(np.int16))
    excess=red-np.maximum(blue,green)
    contrast=excess-cv2.blur(excess,(1,21))
    mask[(excess>=12)&(contrast>=9)&(val>=65)]=255
    mask[:int(.28*h)]=0
    mask=cv2.morphologyEx(mask,cv2.MORPH_CLOSE,np.ones((3,5),np.uint8))
    lines=cv2.HoughLinesP(mask,1,np.pi/360,35,minLineLength=int(.27*w),maxLineGap=int(.025*w))
    candidates=[]
    if lines is not None:
        for x,y,u,v in lines[:,0]:
            if x>.44*w or u<.56*w or u-x<.27*w or abs(v-y)>.25*(u-x):
                continue
            slope=(v-y)/(u-x)
            cols=np.arange(x,u+1)
            rows=np.rint(y+slope*(cols-x)).astype(int)
            if np.mean(mask[rows,cols]>0)<.72:
                continue
            candidates.append((float(y+slope*(w/2-x)),float(slope),int(x),int(u)))
    if not candidates:
        return None
    edge=max(candidates)
    return edge


class FinishRange:
    def __init__(self,config):
        self.points=np.asarray(config['row_gap_m'],dtype=float)
        if (self.points.ndim!=2 or self.points.shape[1]!=2 or len(self.points)<4
                or not np.isfinite(self.points).all()):
            raise ValueError('Need four or more measured [row, bumper distance] pairs')
        y,d=self.points.T
        if not (np.all(np.diff(y)>0) and np.all(np.diff(d)<0)
                and 0<=y[0]<y[-1]<544 and d[-1]>=0):
            raise ValueError('Rows must rise as distance decreases')
        self.speed=float(config['max_speed_m_s'])
        self.latency=float(config['latency_s'])
        self.brake=float(config['coast_m'])
        self.margin=float(config['margin_m'])
        self.tolerance=float(config['agreement_m'])
        self.shift=float(config['line_beyond_pillars_m'])
        if not all(math.isfinite(x) and x>0 for x in
                   (self.speed,self.latency,self.brake,self.margin,self.tolerance)) or not math.isfinite(self.shift):
            raise ValueError('Invalid measured stopping or geometry parameters')
        self.stop=self.brake+self.speed*self.latency+self.margin
        if not (config.get('verified') is True and self.latency>=.35
                and self.margin>=self.tolerance and d[-1]<self.stop<d[0]
                and self.stop<6 and d[0]>6+self.tolerance):
            raise ValueError('Verify calibration, braking reserve and overlap before driving')
        self.reset()

    def reset(self):
        self.locked=False
        self.count=0
        self.previous=None
        self.last_time=None

    def update(self,pillar,edge,steer,now):
        # The approach is deliberately one-way. Never revert to far ranging.
        near=None
        y,d=self.points.T
        if edge is not None and y[0]<=edge[0]<=y[-1]:
            near=float(np.interp(edge[0],y,d))
        far=None if pillar is None else pillar+self.shift
        if self.locked:
            if near is None:
                return None,0,'RED_LINE_LOST'
            if not self.consistent(near,now):
                return None,0,'RED_LINE_JUMP'
            self.previous,self.last_time=near,now
            return near,0,'RED_LINE'
        if far is None:
            self.count=0
            return None,0,'NO_PILLAR_RANGE'
        if near is not None and far<=d[0]+self.tolerance:
            if abs(far-near)>self.tolerance or not self.consistent(near,now):
                self.count=0
                self.previous=None
                return None,0,'RANGE_DISAGREEMENT'
            self.count+=1
            self.previous,self.last_time=near,now
            if self.count>=3 and abs(steer)<=5:
                self.locked=True
                return min(far,near),0,'RED_LINE'
        else:
            self.count=0
            self.previous=None
        if far<=6:
            return None,0,'NO_CONFIRMED_HANDOVER'
        return far,steer,'PILLARS'

    def consistent(self,distance,now):
        if self.previous is None:
            return True
        elapsed=now-self.last_time
        return (0<elapsed<=.25 and -self.tolerance<=self.previous-distance
                <=self.speed*elapsed+self.tolerance)
