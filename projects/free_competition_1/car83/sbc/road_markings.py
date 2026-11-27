"""Geometric color-bar observations; semantics are advisory, not actuator commands."""
import cv2
import numpy as np


def detect_markings(frame, surface, detections=None):
    hsv = cv2.cvtColor(frame, cv2.COLOR_BGR2HSV)
    h, w = surface.shape
    hue, sat, value = cv2.split(hsv)
    colors = {'red': (hue < 12) | (hue > 168),
              'yellow': (hue >= 12) & (hue <= 38),
              'green': (hue >= 39) & (hue <= 88)}
    output = []
    for color, condition in colors.items():
        mask = ((condition & (sat >= 75) & (value >= 55)).astype(np.uint8)*255) & surface
        for detection in detections or []:
            x1,y1,x2,y2 = detection.box
            mask[y1:y2,x1:x2] = 0
        mask = cv2.morphologyEx(mask, cv2.MORPH_CLOSE, np.ones((3,3),np.uint8))
        for contour in cv2.findContours(mask, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)[0]:
            rect = cv2.minAreaRect(contour)
            length, thickness = sorted(rect[1], reverse=True)
            if length < w*.16 or thickness < 1 or thickness > h*.045 or length/max(1,thickness) < 5:
                continue
            corners = cv2.boxPoints(rect)
            edges = np.roll(corners,-1,axis=0)-corners
            axis = edges[np.argmax(np.linalg.norm(edges,axis=1))]
            axis = axis/np.linalg.norm(axis)
            if abs(axis[0]) < .65:
                continue
            center = np.array(rect[0])
            a,b = center-axis*length/2,center+axis*length/2
            labels = {d.label for d in detections or []}
            meaning = {'yellow':'SLOW BOUNDARY: entry/exit unknown',
                       'green':'START LINE candidate',
                       'red':'RED LINE: stop/signal/finish unknown'}[color]
            if color == 'red':
                stop = 'stop' in labels
                signal = bool(labels & {'traffic_red','traffic_green'})
                if stop and not signal:
                    meaning = 'STOP LINE candidate: stop required'
                elif signal and not stop:
                    state = 'conflict' if {'traffic_red','traffic_green'} <= labels else 'red' if 'traffic_red' in labels else 'green'
                    meaning = 'SIGNAL LINE candidate: '+state
            output.append({'color':color,'a':a,'b':b,'thickness':thickness,
                           'contour':contour,'meaning':meaning})
    return output


def separate_markings(ink, frame, markings):
    """Remove saturated colors; bridge only narrow color gaps with black above/below."""
    hsv = cv2.cvtColor(frame, cv2.COLOR_BGR2HSV)
    clean = ink.copy()
    clean[(hsv[:,:,1] >= 75) & (hsv[:,:,2] >= 55)] = 0
    for mark in markings:
        band = np.zeros_like(ink)
        cv2.drawContours(band,[mark['contour']],-1,255,-1)
        band = cv2.dilate(band,np.ones((3,3),np.uint8))
        gap = min(45, int(mark['thickness']*2)+7)
        closed = cv2.morphologyEx(clean,cv2.MORPH_CLOSE,np.ones((gap,1),np.uint8))
        clean |= closed & band
    return clean


def intersection(a,b,c,d):
    direction = b-a; path = d-c
    matrix = np.column_stack((direction,-path))
    if abs(np.linalg.det(matrix)) < 1e-6:
        return None
    t,u = np.linalg.solve(matrix,c-a)
    return a+t*direction if 0 <= t <= 1 and 0 <= u <= 1 else None


def draw_markings(marked, markings, path):
    points = np.asarray(path,dtype=float)
    on_route = []
    for mark in markings:
        a,b = mark['a'],mark['b']
        hit = next((hit for c,d in zip(points,points[1:])
                    if (hit := intersection(a,b,c,d)) is not None),None)
        mark['hit_y'] = float(hit[1]) / marked.shape[0] if hit is not None else None
        color = (0,165,255) if hit is not None else (180,120,180)
        cv2.line(marked,tuple(a.astype(int)),tuple(b.astype(int)),color,2)
        if hit is not None:
            cv2.circle(marked,tuple(hit.astype(int)),7,color,2)
            on_route.append(mark['meaning'])
        label = mark['color'].upper()+(' ON ROUTE' if hit is not None else ' candidate')
        x,y = np.minimum(a,b).astype(int)
        cv2.putText(marked,label,(max(4,x),max(16,y-6)),cv2.FONT_HERSHEY_SIMPLEX,.42,color,1)
    for i,text in enumerate(on_route[:3]):
        y=130+i*20
        cv2.putText(marked,text,(6,y),cv2.FONT_HERSHEY_SIMPLEX,.43,(0,0,0),3)
        cv2.putText(marked,text,(6,y),cv2.FONT_HERSHEY_SIMPLEX,.43,(0,230,255),1)
    return on_route
