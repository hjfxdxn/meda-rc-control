"""Preview a dark track and horizontal arrow on a light surface."""

from pathlib import Path
from time import monotonic

import cv2
import numpy as np
from vehicle_geometry import GEOMETRY
from road_markings import detect_markings, separate_markings, draw_markings


ARROW_WEIGHTS = np.load(Path(__file__).with_name("arrow_weights.npy"), allow_pickle=False)


def arrow_direction(contour):
    x, y, w, h = cv2.boundingRect(contour)
    if w < 14 or h < 7 or not 1.15 < w / h < 4.8:
        return None
    tile = np.zeros((h, w), np.uint8)
    cv2.drawContours(tile, [contour - (x, y)], -1, 255, -1)
    heights = np.count_nonzero(tile, axis=0) / h
    for name, profile in (("right", heights), ("left", heights[::-1])):
        tail, head, tip = [np.median(profile[int(a*w):int(b*w)])
                           for a, b in ((.10, .28), (.65, .82), (.93, .99))]
        head = np.percentile(profile[int(.43*w):int(.85*w)], 85)
        if .2 < tail < .80 and head > tail * 1.18 and tip < tail * .82:
            patch = cv2.resize(tile, (24, 16), interpolation=cv2.INTER_AREA)
            score = float((patch.ravel().astype(np.float32) / 255) @ ARROW_WEIGHTS)
            if abs(score) >= .45 and name == ("right" if score > 0 else "left"):
                return name
    return None


def scan_track(mask):
    """Find a connected trunk and follow its horizontal cross-sections upward."""
    height, width = mask.shape
    count, labels, stats, _ = cv2.connectedComponentsWithStats(mask)
    best_score = 0
    best = []
    for i in range(1, count):
        x, y, w, h, area = stats[i]
        if h < height * .20 or area < height * width * .001 or y+h < height*.48:
            continue
        rows = []
        for row in np.unique(np.linspace(y+h*.94, y+min(3, h*.02), 32).astype(int))[::-1]:
            xs = np.flatnonzero(labels[row, x:x+w] == i)
            runs = np.split(xs, np.flatnonzero(np.diff(xs) > 1)+1)
            centers = [x+int(run.mean()) for run in runs if 2 <= len(run) <= width*.65]
            rows.append((int(row), centers))
        trunk = sum(len(c) == 1 for _, c in rows[:5])
        valid = sum(len(c) in (1, 2) for _, c in rows)
        if valid < len(rows)*.60:
            continue
        score = h * (valid / len(rows)) * min(1, area / (h*8))
        if score > best_score:
            best_score, best = score, rows
    return best


def predict_path(path, shape, pixels=80):
    """Short image-space tangent extension for display only, never steering."""
    height, width = shape[:2]
    if len(path) < 6 or pixels <= 0:
        return []
    points = np.asarray(path, dtype=float)
    span = points[0, 1] - points[-1, 1]
    if span < height*.20:
        return []
    far = points[-min(8, len(points)):]
    if np.ptp(far[:, 1]) < 8:
        return []
    slope, intercept = np.polyfit(far[:, 1], far[:, 0], 1)
    residual = np.sqrt(np.mean((far[:, 0]-(slope*far[:, 1]+intercept))**2))
    if residual > max(4, width*.015) or abs(slope) > 3:
        return []
    x0, y0 = points[-1]
    distance = min(float(pixels), height*.18, span*.40)
    result = [(int(round(x0)), int(round(y0)))]
    for dy in np.arange(2, distance+1, 2):
        x, y = x0-slope*dy, y0-dy
        if not (2 <= x < width-2 and 2 <= y < height-2):
            break
        result.append((int(round(x)), int(round(y))))
    return result


def draw_dashed_path(image, points):
    """Draw equal-length dashes along a polyline in screen pixels."""
    distance = 0.0
    for a, b in zip(points, points[1:]):
        if distance % 14 < 8:
            cv2.line(image, a, b, (70, 230, 70), 3, cv2.LINE_AA)
        distance += float(np.linalg.norm(np.subtract(b, a)))


def terminal_bar(ink):
    """A black end cap across the near trunk, with white road beyond the cap."""
    h,w=ink.shape
    for y in range(int(.80*h),int(.48*h),-3):
        xs=np.flatnonzero(ink[y])
        if len(xs)<.12*w:
            continue
        for run in np.split(xs,np.flatnonzero(np.diff(xs)>1)+1):
            if not .12*w<=len(run)<=.85*w:
                continue
            x=int(run.mean())
            pad=max(2,int(.012*w))
            trunk=ink[y+int(.045*h):y+int(.15*h),x-pad:x+pad]
            ahead=ink[y-int(.13*h):y-int(.045*h),x-2*pad:x+2*pad]
            if (np.mean(trunk>0)>.75 and np.mean(ahead>0)<.05
                    and np.mean(ink[y:y+3,run]>0)>.85):
                return True
    return False


def finish_marker(ink):
    # Proposed course marker: two separated broad black bars near the vehicle.
    h, w = ink.shape
    band = ink[int(.65*h):int(.96*h), int(.16*w):int(.84*w)]
    dark_rows = np.flatnonzero(np.mean(band > 0, axis=1) > .90)
    runs = np.split(dark_rows, np.flatnonzero(np.diff(dark_rows) > 1)+1)
    bars = [r for r in runs if .008*h <= len(r) <= .055*h]
    return any(.012*h <= b[0]-a[-1] <= .09*h for a,b in zip(bars,bars[1:]))


def transverse_junction(ink, rows):
    """Find a visible near-horizontal T branch attached to the tracked trunk."""
    if len(rows) < 8 or not all(c for _,c in rows[:5]):
        return None
    h,w = ink.shape
    trunk = int(np.median([c[0] for _,c in rows[:5]]))
    candidates = []
    for y in range(max(2,rows[-1][0]-12),min(int(h*.65),rows[0][0]-int(h*.2))):
        xs = np.flatnonzero(ink[y])
        for run in np.split(xs,np.flatnonzero(np.diff(xs)>1)+1):
            if len(run) < w*.25 or not run[0]+w*.08 < trunk < run[-1]-w*.08:
                continue
            # The stem must reach this bar from below, not be a disconnected object.
            if np.mean(ink[y+2:min(h,y+24),max(0,trunk-3):trunk+4]>0) < .6:
                continue
            candidates.append((y,int(run[0]),int(run[-1])))
    if not candidates:
        return None
    y,left,right = candidates[len(candidates)//2]
    return trunk,y,left,right


def analyze_request(frame, cruise_mm_s=0, race=None, sign_detections=None, prediction_pixels=80,
                    observation=None, direction_policy=None):
    gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)
    # Limit ink detection to the light sheet or display surface.
    bright = cv2.inRange(gray, max(115, int(np.percentile(gray, 90)) - 65), 255)
    contours, _ = cv2.findContours(bright, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
    large = [c for c in contours if cv2.contourArea(c) > gray.size*.045]
    surface = np.zeros_like(gray)
    if large:
        cv2.fillConvexPoly(surface, cv2.convexHull(np.vstack(large)), 255)
    surface = cv2.erode(surface, np.ones((7, 7), np.uint8))
    ink = cv2.inRange(gray, 0, 90) & surface
    markings = detect_markings(frame, surface, sign_detections)
    ink = separate_markings(ink, frame, markings)
    contours, _ = cv2.findContours(ink, cv2.RETR_LIST, cv2.CHAIN_APPROX_SIMPLE)
    signs = []
    for c in (contours if sign_detections is None else []):
        if cv2.contourArea(c) < 50:
            continue
        direction = arrow_direction(c)
        if direction:
            signs.append((cv2.contourArea(c), direction, cv2.boundingRect(c)))
    marked = frame.copy()
    arrow = "unknown"
    if signs:
        _, arrow, (x, y, w, h) = max(signs)
        cv2.rectangle(marked, (x,y), (x+w,y+h), (0,165,255), 2)
        ink[y:y+h, x:x+w] = 0
    if sign_detections is not None:
        from yolo_signs import select_arrow
        # YOLO is authoritative in this mode, including no detection/conflict.
        arrow = select_arrow(sign_detections)
        for detection in sign_detections:
            x1, y1, x2, y2 = detection.box
            ink[y1:y2, x1:x2] = 0
    rows = scan_track(ink)
    fork = sum(len(c) == 2 for _, c in rows[5:]) >= 2
    junction = transverse_junction(ink, rows) if not fork else None
    fork = fork or junction is not None
    # Commit to a fork only when it enters the near field.
    fork_y = max([y for y, centers in rows if len(centers) == 2] +
                 ([junction[1]] if junction is not None else [0]))
    near_fork = fork and fork_y >= gray.shape[0] * .43
    if direction_policy is not None:
        arrow = direction_policy(arrow, rows, near_fork, junction, gray.shape)
    route = "lost" if not rows else "follow"
    if fork:
        route = arrow if arrow != "unknown" else "undecided"
    if race is not None:
        usable = len(rows) >= 4 and all(centers for _, centers in rows[:4])
        route = race.choose(arrow, near_fork, usable, finish_marker(ink), monotonic())
        # Preview the remembered branch without consuming it at a distant junction.
        if fork and not near_fork and route == 'follow' and race.pending:
            route = race.pending
    path = []
    for y, centers in rows:
        if junction is not None and y <= junction[1]+4:
            break
        for x in centers:
            cv2.circle(marked, (x,y), 3, (255,160,0), -1)
        if not centers or (len(centers) > 1 and route not in ("left","right")):
            break
        point = (centers[-1] if route == "right" else centers[0], y)
        # Do not jump back to the other branch when the selected arm leaves view.
        if path and abs(point[0]-path[-1][0]) > max(gray.shape[1]*(.20 if len(centers)>1 else .10), 3*abs(y-path[-1][1])):
            break
        path.append(point)
    if junction is not None and path:
        x,y,left,right = junction
        path.append((x,y))
        if route in ('left','right'):
            endpoint = left+3 if route == 'left' else right-3
            path.extend((int(px),y) for px in np.linspace(x,endpoint,12)[1:])
    if len(path) > 1:
        cv2.polylines(marked, [np.array(path, np.int32)], False, (0,210,0), 4)
    if route in ("follow", "left", "right") and junction is None:
        draw_dashed_path(marked, predict_path(path, gray.shape, prediction_pixels))
    if route in ('left','right') and len(path)>3:
        cv2.arrowedLine(marked,path[-4],path[-1],(0,240,0),4,tipLength=.35)
        cv2.putText(marked,'SELECTED '+route.upper(),(6,184),cv2.FONT_HERSHEY_SIMPLEX,.6,(0,0,0),4)
        cv2.putText(marked,'SELECTED '+route.upper(),(6,184),cv2.FONT_HERSHEY_SIMPLEX,.6,(0,240,0),1)
    crossing = draw_markings(marked, markings, path)
    cv2.putText(marked, "Solid: observed | Dashed: prediction (display only)",
                (6, marked.shape[0]-10), cv2.FONT_HERSHEY_SIMPLEX, .42, (0,0,0), 3)
    cv2.putText(marked, "Solid: observed | Dashed: prediction (display only)",
                (6, marked.shape[0]-10), cv2.FONT_HERSHEY_SIMPLEX, .42, (255,255,255), 1)
    if route in ("follow", "left", "right") and len(path) < 4:
        route = "lost"
    status = f"Arrow: {arrow} | Track: {'fork' if fork else 'line' if rows else 'lost'} | Route: {route}"
    if crossing:
        status += ' | Marks: '+ '; '.join(crossing)
    headline = status.split(' | Marks:')[0]
    cv2.putText(marked, headline, (6,24), cv2.FONT_HERSHEY_SIMPLEX,.55,(0,0,0),4)
    cv2.putText(marked, headline, (6,24), cv2.FONT_HERSHEY_SIMPLEX,.55,(255,255,255),1)
    if race is not None:
        memory = f"Next fork: {race.active or race.pending or 'none'}"
        cv2.putText(marked, memory, (6, 76), cv2.FONT_HERSHEY_SIMPLEX, .6, (0,0,0), 4)
        cv2.putText(marked, memory, (6, 76), cv2.FONT_HERSHEY_SIMPLEX, .6, (255,255,255), 1)
    valid = route in ("follow", "left", "right") and len(path) >= 4
    # Configurable pinhole inverse projection and pure pursuit, using observed pixels only.
    steer = 0
    if valid:
        import math
        ground = []
        for px, py in path:
            v = (py - 240.) / GEOMETRY.focal
            denominator = v * math.cos(GEOMETRY.pitch) + math.sin(GEOMETRY.pitch)
            if denominator <= .001:
                continue
            z = GEOMETRY.height * (math.cos(GEOMETRY.pitch) - v * math.sin(GEOMETRY.pitch)) / denominator
            x = (px - 320.) / GEOMETRY.focal * (math.cos(GEOMETRY.pitch) * z + math.sin(GEOMETRY.pitch) * GEOMETRY.height)
            if .08 <= z <= 5:
                ground.append((x, z))
        if ground:
            target = ground[-1]
            for a, b in zip(ground, ground[1:]):
                if a[1] <= GEOMETRY.lookahead <= b[1]:
                    t = (GEOMETRY.lookahead-a[1]) / max(.001,b[1]-a[1])
                    target = (a[0]+t*(b[0]-a[0]),GEOMETRY.lookahead)
                    break
            x,z = target
            steer = round(max(-25,min(25,math.degrees(math.atan2(2*GEOMETRY.wheelbase*x,x*x+z*z)))))
    wire_arrow = route if route in ("left", "right") else arrow
    wire_route = route if route not in ("finished", "expired") else "lost"
    request = (wire_arrow, wire_route, steer, cruise_mm_s if valid else 0)
    if observation is not None:
        observation.update(terminal_bar=bool(race and race.completed and terminal_bar(ink)),path=path, markings=markings, fork=near_fork, route=route,
                           shape=gray.shape, rows=rows)
    return marked, status, request


def analyze(frame):
    marked, status, _ = analyze_request(frame)
    return marked, status
