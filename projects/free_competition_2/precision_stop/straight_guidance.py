"""Conservative image-centre guidance; not calibrated pose or distance control."""
import math

class Guidance:
    def __init__(self):
        self.stable = 0
        self.error = 0.0

    def update(self, detections, width, height):
        boxes = []
        for d in sorted(detections, key=lambda d: d['confidence'], reverse=True):
            if d['confidence'] < .5 or d['class_id'] != 0:
                continue
            b = d['xyxy']
            if len(b) != 4 or not all(math.isfinite(v) for v in b):
                continue
            x0,y0,x1,y1 = b
            if x1 <= x0 or y1 <= y0:
                continue
            duplicate = False
            for a in boxes:
                intersection = max(0,min(x1,a[2])-max(x0,a[0]))*max(0,min(y1,a[3])-max(y0,a[1]))
                union = (x1-x0)*(y1-y0)+(a[2]-a[0])*(a[3]-a[1])-intersection
                if intersection/union > .5: duplicate = True
            if not duplicate: boxes.append(b)
        valid = len(boxes) == 2
        if valid:
            boxes.sort(key=lambda b: b[0])
            a,b = boxes
            heights = [v[3]-v[1] for v in boxes]
            valid = all(3<v[0]<v[2]<width-3 and 3<v[1]<v[3]<height-3
                        and .2<(v[2]-v[0])/(v[3]-v[1])<.8 for v in boxes)
            valid = valid and min(heights)>15 and min(heights)/max(heights)>.65
            valid = valid and a[2]<b[0] and abs(a[3]-b[3])<.3*max(heights)
        if not valid:
            self.stable = 0
            self.error = 0.0
            return {'valid':False,'offset_us':0,'reason':'Need two complete, consistent pillars'}
        error = ((a[0]+a[2]+b[0]+b[2])/4-width/2)/(width/2)
        if self.stable and abs(error-self.error)>.25:
            self.stable=0
        self.error = error if not self.stable else .7*self.error+.3*error
        self.stable += 1
        return {'valid':self.stable>=3,'offset_us':round(max(-80,min(80,120*self.error))),
                'reason':'Gate-centre guidance' if self.stable>=3 else 'Confirming pillar pair'}
