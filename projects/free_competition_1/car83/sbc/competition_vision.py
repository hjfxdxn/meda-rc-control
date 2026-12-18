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


def fork_geometry(rows, width):
    """Check persistence, separation and divergence, not just split pixel counts."""
    streak = []
    for y, c in rows:
        if len(c) != 2:
            streak = []
            continue
        if streak and max(abs(x-z) for x,z in zip(c,streak[-1][1])) > .12*width:
            streak = []
        streak.append((y, c))
        span = c[1]-c[0]
        if len(streak) >= 3 and span >= .045*width and (
                span - (streak[0][1][1]-streak[0][1][0]) >= .009*width
                or (span >= .09*width and span >= .95*(streak[0][1][1]-streak[0][1][0]))):
            return True
    return False


def road_support(gray, labels, index, rows):
    """Check for light pavement on both sides of a near, tape-sized trunk."""
    h,w = gray.shape
    support = []
    clipped = []
    # A genuine edge bend must lead back into view on a continuous trunk.
    trunk = []
    for y,c in rows[:20]:
        if len(c)!=1 or (trunk and abs(trunk[-1]-c[0])>.045*w):
            break
        trunk.append(c[0])
    inward = (len(trunk)>=12 and abs(trunk[0]-w/2)>.32*w and
              abs(trunk[-1]-w/2)<abs(trunk[0]-w/2)-.055*w)
    for y,centers in rows[:12]:
        if len(centers)!=1:
            continue
        x = centers[0]
        xs = np.flatnonzero(labels[y]==index)
        if not len(xs):
            continue
        l,r = int(xs[0]),int(xs[-1])+1
        width = r-l
        # A clipped edge needs a long, tapering strip and one clean road margin.
        if (l<=.015*w or r>=.985*w) and .08*w<=width<=.30*w:
            margin=gray[y,r+4:r+24] if l<=.015*w else gray[y,l-24:l-4]
            if margin.mean()>=max(125,gray[y,l:r].mean()+75):
                clipped.append((y,width,l<=.015*w))
        if not .009*w <= width <= .40*w or abs(x-w*.5)>(.40 if inward else .34)*w:
            continue
        pad = max(6, int(w*.026))
        if l<pad+4 or r+pad+4>=w:
            continue
        left = gray[y,l-pad-4:l-4]
        right = gray[y,r+4:r+4+pad]
        tape = gray[y,l:r]
        threshold = max(105, float(tape.mean())+58)
        if min(left.mean(),right.mean())>=threshold and abs(left.mean()-right.mean())<67:
            support.append((y,width))
    if (len(clipped)>=9 and len(trunk)>=16 and clipped[0][0]-clipped[-1][0]>.17*h
            and len({q[2] for q in clipped})==1
            and clipped[-1][1]<.83*clipped[0][1]
            and all(b[1]<=a[1]+4 for a,b in zip(clipped,clipped[1:]))):
        return True
    if len(support)<5:
        return False
    # At a fork the stem tapers before the two arms join it.
    if (len(support)>=8 and max(q[1] for q in support[:7])<=1.12*support[0][1]
            and fork_geometry(rows[8:],w)):
        return True
    return support[-1][1] <= support[0][1]*1.25+3


def scan_track(mask, gray=None):
    """Find a connected trunk and follow its horizontal cross-sections upward."""
    height, width = mask.shape
    count, labels, stats, _ = cv2.connectedComponentsWithStats(mask)
    best_score = 0
    best = []
    for i in range(1, count):
        x, y, w, h, area = stats[i]
        if h < height * .12 or area < height * width * .001 or y+h < height*.76:
            continue
        # Require actual near-field tape, not a distant wall or a vertical frame edge.
        base = labels[y+h-max(3, int(.045*height)):y+h, int(.12*width):int(.88*width)]
        if np.count_nonzero(base == i) < .0005 * width * height:
            continue
        rows = []
        for row in np.unique(np.linspace(y+h*.94, y+min(3, h*.02), 32).astype(int))[::-1]:
            xs = np.flatnonzero(labels[row, x:x+w] == i)
            runs = np.split(xs, np.flatnonzero(np.diff(xs) > 1)+1)
            usable = [r for r in runs if 2 <= len(r) <= width*.65]
            # A narrow, enclosed reflection is not a separate lane.
            if (len(usable)==2 and usable[1][0]-usable[0][-1] <= .013*width
                    and usable[1][-1]-usable[0][0] < .18*width
                    and min(map(len,usable)) >= 4):
                centers = [x + int((usable[0][0]+usable[1][-1])/2)]
            else:
                centers = [x+int(run.mean()) for run in usable]
            rows.append((int(row), centers))
        anchors = [c[0] for _, c in rows[:5] if len(c) == 1]
        if len(anchors) < 3:
            continue
        if gray is not None and not road_support(gray,labels,i,rows):
            continue
        offset = abs(float(np.median(anchors)) / width - .5)
        if offset > .40:
            continue
        valid = sum(len(c) in (1, 2) for _, c in rows)
        if valid < len(rows)*.60:
            continue
        score = (1 - offset) * (y+h) / height * h * (valid / len(rows)) * min(1, area / (h*8))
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
            if run[0]<.025*w or run[-1]>.975*w:
                continue
            # Both ends must overhang the stem. A bend continues through one wing.
            wing=max(3,len(run)//5)
            below=ink[y+int(.055*h):y+int(.12*h)]
            above=ink[y-int(.12*h):y-int(.045*h)]
            if any(np.mean(region[:,side]>0)>.15 for region in (above,below)
                   for side in (run[:wing],run[-wing:])):
                continue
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
            # Close-up tape can span a quarter of the image. A T has open
            # pavement below the arms, whereas a broad trunk continues down.
            below = ink[y+int(.05*h):y+int(.12*h)]
            edge = max(3, len(run)//5)
            if all(np.mean(below[:,side]>0)>.80 for side in (run[:edge],run[-edge:])):
                continue
            candidates.append((y,int(run[0]),int(run[-1])))
    if not candidates:
        return None
    # The near edge reaches the decision boundary before the bar centre.
    y,left,right = candidates[-1]
    return trunk,y,left,right


def analyze_request(frame, cruise_mm_s=0, race=None, sign_detections=None, prediction_pixels=80,
                    observation=None, direction_policy=None):
    gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)
    # Limit ink detection to the light sheet or display surface.
    white = int(np.percentile(gray[gray.shape[0]//2::4, ::4], 90))
    bright = cv2.inRange(gray, max(88, white - 65), 255)
    contours, _ = cv2.findContours(bright, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
    large = [c for c in contours if cv2.contourArea(c) > gray.size*.045]
    surface = np.zeros_like(gray)
    if large:
        cv2.fillConvexPoly(surface, cv2.convexHull(np.vstack(large)), 255)
    surface = cv2.erode(surface, np.ones((7, 7), np.uint8))
    # Estimate illumination locally. Require contrast against the nearby road.
    local_white = cv2.dilate(gray, cv2.getStructuringElement(cv2.MORPH_RECT, (129, 31)))
    local_white = cv2.max(local_white, max(88,white-24))
    limit = np.clip((local_white.astype(np.uint16)*56)//100, 52, 115).astype(np.uint8)
    ink = cv2.compare(gray, limit, cv2.CMP_LE) & surface & cv2.inRange(local_white, 88, 255)
    # The white-surface hull can cut away a strip touching the image boundary.
    # Restore only edge-connected dark pixels ending next to bright pavement.
    n=int(.25*gray.shape[1])
    for side,threshold,dest in ((gray,limit,ink),(gray[:,::-1],limit[:,::-1],ink[:,::-1])):
        border=side[:,:n+1]<=threshold[:,:n+1]
        end=np.argmax(~border,axis=1)
        valid=(end>=.06*gray.shape[1]) & (end<n) & (side[np.arange(len(end)),end+4]>=125)
        dest[:,:n][valid[:,None] & (np.arange(n)<end[:,None])]=255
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
    # Fill small glare holes inside dark tape. Never bridge a white fork gap.
    closed = cv2.morphologyEx(ink, cv2.MORPH_CLOSE, np.ones((5, 13), np.uint8))
    ink |= closed & surface & cv2.inRange(gray, 0, 125)
    for detection in sign_detections or ():
        x1, y1, x2, y2 = detection.box
        ink[y1:y2, x1:x2] = 0
    rows = scan_track(ink, gray)
    # A foreshortened side arm can occupy just two scans. Only reconnect
    # it on the already selected side, with a stable stem and diverging arm.
    locked = getattr(race,'active',None)
    short_split=False
    if locked and not fork_geometry(rows,gray.shape[1]):
        w=gray.shape[1]
        for i in range(4,len(rows)-2):
            group=rows[i:i+3]
            if not all(2<=len(c)<=3 for _,c in group):
                continue
            stem=[c[0] if locked=='right' else c[-1] for _,c in group]
            arm=[c[1] if locked=='right' else c[-2] for _,c in group]
            gaps=[abs(a-b) for a,b in zip(stem,arm)]
            if (max(stem)-min(stem)<.04*w and min(gaps)>.07*w and
                    gaps[0]<gaps[1]<gaps[2] and gaps[2]-gaps[0]>.06*w and
                    len(rows[i-1][1])==1 and abs(rows[i-1][1][0]-stem[0])<.14*w):
                rows[i:i+3]=[(y,sorted((a,b))) for (y,_),a,b in zip(group,stem,arm)]
                short_split=True
                break
    split = short_split or fork_geometry(rows, gray.shape[1])
    fork = split
    junction = transverse_junction(ink, rows) if not fork else None
    fork = fork or junction is not None
    # Commit to a fork only when it enters the near field.
    fork_y = max([y for y, centers in rows if len(centers) == 2] +
                 ([junction[1]] if junction is not None else [0]))
    near_fork = fork and fork_y >= gray.shape[0] * .43
    # A wide unresolved split must not silently become straight travel.
    ambiguous = not fork and any(y >= .43*gray.shape[0] and
        (len(c)>2 or (len(c)==2 and c[1]-c[0]>.07*gray.shape[1])) for y,c in rows)
    if direction_policy is not None:
        arrow = direction_policy(arrow, rows, near_fork, junction, gray.shape)
    route = "lost" if not rows else "follow"
    if fork:
        route = arrow if arrow != "unknown" else "undecided"
    if race is not None:
        usable = len(rows) >= 4 and all(centers for _, centers in rows[:4])
        route = race.choose(arrow, near_fork, usable, finish_marker(ink), monotonic(),
                            uncertain=ambiguous or (fork and not near_fork))
        # Preview the remembered branch without consuming it at a distant junction.
        if fork and not near_fork and route == 'follow' and race.pending:
            route = race.pending
    if ambiguous and route in ('follow','left','right'):
        route = 'undecided'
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
            # Use a shorter preview on tight curves and a longer one on straights.
            horizon = [p for p in ground if p[1]<=GEOMETRY.lookahead*1.6]
            bend=0.
            if len(horizon)>=5:
                a,b,c=horizon[0],horizon[len(horizon)//2],horizon[-1]
                heading=lambda u,v: math.atan2(v[0]-u[0],v[1]-u[1])
                bend=min(1.,abs(heading(b,c)-heading(a,b))/.8)
            look=GEOMETRY.lookahead*(1.12-.35*bend)
            target = ground[-1]
            for a, b in zip(ground, ground[1:]):
                if a[1] <= look <= b[1]:
                    t = (look-a[1]) / max(.001,b[1]-a[1])
                    target = (a[0]+t*(b[0]-a[0]),look)
                    break
            if near_fork and route in ('left','right'):
                # Aim into the observed arm rather than back at the incoming stem.
                sign=1 if route=='right' else -1
                arm=[p for p in ground if p[1]<=min(1.55,GEOMETRY.lookahead*2.5)
                     and sign*(p[0]-ground[0][0])>.12 and sign*p[0]>.055]
                if len(arm)>=2:
                    target=arm[len(arm)//2]
                    # Blend the observed branch heading into the preview target.
                    # Bound its effect so the vehicle still tracks the near stem.
                    dx=arm[-1][0]-arm[0][0]
                    dz=arm[-1][1]-arm[0][1]
                    if sign*dx>.06:
                        heading_x=dx/max(.1,math.hypot(dx,dz))
                        target=(target[0]+.10*heading_x,target[1])
            if observation is not None:
                observation['target_m']=target
                observation['lookahead_m']=look
            x,z = target
            steer = round(max(-25,min(25,math.degrees(math.atan2(2*GEOMETRY.wheelbase*x,x*x+z*z)))))
        else:
            route, valid = "lost", False
    wire_arrow = route if route in ("left", "right") else arrow
    wire_route = route if route not in ("finished", "expired") else "lost"
    request = (wire_arrow, wire_route, steer, cruise_mm_s if valid else 0)
    if observation is not None:
        observation.update(terminal_bar=bool(race and race.completed and terminal_bar(ink)),path=path, markings=markings, fork=near_fork, route=route,
                           shape=gray.shape, rows=rows, visible_fork=fork, split=split,
                           finish_conflict=split or ambiguous or (junction is not None and arrow != 'unknown'))
    return marked, status, request


def analyze(frame):
    marked, status, _ = analyze_request(frame)
    return marked, status
