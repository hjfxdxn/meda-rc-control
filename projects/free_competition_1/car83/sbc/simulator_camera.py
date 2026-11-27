"""Perspective camera from the supplied map and the simulated vehicle pose."""
from pathlib import Path
import math
import numpy as np
import cv2


def curve(a, b, c, d):
    return [tuple((1-t)**3*np.array(a)+3*(1-t)**2*t*np.array(b)+
                  3*(1-t)*t*t*np.array(c)+t**3*np.array(d)) for t in np.linspace(0, 1, 33)]


import json
COURSE = json.loads(Path(__file__).with_name('course_layout.json').read_text(encoding='utf-8'))
ROADS = COURSE['roads']
MARKS = [(m['color'],m['a'],m['b']) for m in COURSE['marks']]
SIGNS = [(s['label'] if s['id']!='light' else 'light',s['x'],s['y'],s['heading']) for s in COURSE['signs']]


class MapCamera:
    def __init__(self, course=None):
        course=course or COURSE
        self.roads=course['roads']
        self.marks=[(m['color'],m['a'],m['b']) for m in course['marks']]
        self.signs=[(s['label'] if s['id']!='light' else 'light',s['x'],s['y'],s['heading']) for s in course['signs']]
        root = Path(__file__).parent / 'trainning/sign-assets'
        self.art = {name: cv2.imread(str(root / (name+'.png'))) for name in
                    ('stop','arrow_right','arrow_left','no_entry','slow','traffic_red','traffic_green')}
        if any(image is None for image in self.art.values()):
            raise FileNotFoundError(f'Copy the original sign images to {root}')

    def render(self, pose):
        width, height, focal = 640, 480, 440.
        pitch, camera_height = pose.get('pitch', .32), pose.get('camera_height', .30)
        co, si = math.cos(pose['heading']), math.sin(pose['heading'])
        cp, sp = math.cos(pitch), math.sin(pitch)
        image = np.full((height,width,3), (236,232,223), np.uint8)
        horizon = max(0,min(height,int(height/2-focal*math.tan(pitch))))
        image[horizon:] = 248

        def point(p, z=0):
            dx,dy = (p[0]-pose['x'])/50, (p[1]-pose['y'])/50
            forward, side, down = dx*co+dy*si, -dx*si+dy*co, camera_height-z
            return np.array([side,cp*down-sp*forward,cp*forward+sp*down])

        def screen(p):
            return np.array([width/2+focal*p[0]/p[2],height/2+focal*p[1]/p[2]])

        def segment(a,b,thickness,color):
            a,b=np.array(a,dtype=float),np.array(b,dtype=float)
            delta=b-a
            length=np.linalg.norm(delta)
            if length < .01:
                return
            a,b=a-delta/length*.3,b+delta/length*.3
            normal=np.array([-delta[1],delta[0]])/length*thickness/2
            corners=[point(p) for p in (a+normal,b+normal,b-normal,a-normal)]
            clipped=[]
            for p,q in zip(corners,corners[1:]+corners[:1]):
                if p[2]>=.08:
                    clipped.append(p)
                if (p[2]>=.08)!=(q[2]>=.08):
                    clipped.append(p+(.08-p[2])/(q[2]-p[2])*(q-p))
            if len(clipped)>=3:
                polygon=np.array([screen(p) for p in clipped],np.int32)
                cv2.fillPoly(image,[polygon],color,lineType=cv2.LINE_AA)

        for road in self.roads:
            for a,b in zip(road,road[1:]):
                segment(a,b,5,(17,17,17))
        colors={'red':(52,37,239),'yellow':(25,188,255),'green':(48,159,67)}
        for color,a,b in self.marks:
            segment(a,b,2,colors[color])
        visible=[]
        for label,x,y,heading in self.signs:
            center=point((x,y),.22)
            towards=(pose['x']-x)*math.cos(heading)+(pose['y']-y)*math.sin(heading)
            if not .2 <= center[2] <= 8 or towards > 10:
                continue
            label=pose.get('light','traffic_red') if label=='light' else label
            art=self.art[label]
            bottom,top=screen(point((x,y),.04)),screen(point((x,y),.40))
            h=bottom[1]-top[1]
            w=.36*focal/center[2]*art.shape[1]/art.shape[0]
            px,py=top[0]-w/2,top[1]
            if h<8 or px+w<=0 or px>=width or py+h<=0 or py>=height:
                continue
            visible.append((center[2],art,int(px),int(py),max(1,int(w)),max(1,int(h))))
        for _,art,x,y,w,h in sorted(visible,key=lambda v:-v[0]):
            art=cv2.resize(art,(w,h))
            x1,y1,x2,y2=max(0,x),max(0,y),min(width,x+w),min(height,y+h)
            image[y1:y2,x1:x2]=art[y1-y:y2-y,x1-x:x2-x]
        return image


class HttpCamera:
    """Camera-compatible adapter. Each read requests the current simulated pose."""
    def __init__(self, server):
        import urllib.request
        self.url = server.rstrip('/')
        self.request = urllib.request
        with self.request.urlopen(self.url+'/session', timeout=2) as response:
            import json
            self.token=json.load(response)['token']

    def set(self,*args):
        pass

    def read(self):
        with self.request.urlopen(self.url+'/camera.jpg',timeout=2) as response:
            data=response.read()
        image=cv2.imdecode(np.frombuffer(data,np.uint8),cv2.IMREAD_COLOR)
        return image is not None,image

    def preview(self,frame):
        ok,data=cv2.imencode('.jpg',frame,[cv2.IMWRITE_JPEG_QUALITY,80])
        if ok:
            request=self.request.Request(self.url+'/preview',data=data.tobytes(),method='POST',
                headers={'Content-Type':'image/jpeg','X-Simulator-Token':self.token})
            with self.request.urlopen(request,timeout=.2) as response:
                response.read()

    def release(self):
        pass
