"""Preview a dark track and horizontal arrow on a light surface."""

from pathlib import Path
from time import monotonic

import cv2
import numpy as np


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
        for row in np.linspace(y+h*.92, y+h*.10, 15).astype(int):
            xs = np.flatnonzero(labels[row, x:x+w] == i)
            runs = np.split(xs, np.flatnonzero(np.diff(xs) > 1)+1)
            centers = [x+int(run.mean()) for run in runs if 2 <= len(run) <= width*.35]
            rows.append((int(row), centers))
        trunk = sum(len(c) == 1 for _, c in rows[:5])
        valid = sum(len(c) in (1, 2) for _, c in rows)
        if trunk < 4 or valid < 12:
            continue
        score = h * (valid / len(rows)) * min(1, area / (h*8))
        if score > best_score:
            best_score, best = score, rows
    return best


def finish_marker(ink):
    # Proposed course marker: two separated broad black bars near the vehicle.
    h, w = ink.shape
    band = ink[int(.65*h):int(.96*h), int(.16*w):int(.84*w)]
    dark_rows = np.flatnonzero(np.mean(band > 0, axis=1) > .90)
    runs = np.split(dark_rows, np.flatnonzero(np.diff(dark_rows) > 1)+1)
    bars = [r for r in runs if .008*h <= len(r) <= .055*h]
    return any(.012*h <= b[0]-a[-1] <= .09*h for a,b in zip(bars,bars[1:]))


def analyze_request(frame, cruise_mm_s=0, race=None, sign_detections=None):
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
    route = "lost" if not rows else "follow"
    if fork:
        route = arrow if arrow != "unknown" else "undecided"
    if race is not None:
        usable = len(rows) >= 4 and all(centers for _, centers in rows[:4])
        route = race.choose(arrow, fork, usable, finish_marker(ink), monotonic())
    path = []
    for y, centers in rows:
        for x in centers:
            cv2.circle(marked, (x,y), 3, (255,160,0), -1)
        if not centers or (len(centers) > 1 and route not in ("left","right")):
            break
        path.append((centers[-1] if route == "right" else centers[0], y))
    if len(path) > 1:
        cv2.polylines(marked, [np.array(path, np.int32)], False, (0,210,0), 4)
    if route in ("follow", "left", "right") and len(path) < 4:
        route = "lost"
    status = f"Arrow: {arrow} | Track: {'fork' if fork else 'line' if rows else 'lost'} | Route: {route}"
    cv2.putText(marked, status, (6,24), cv2.FONT_HERSHEY_SIMPLEX,.55,(0,0,0),4)
    cv2.putText(marked, status, (6,24), cv2.FONT_HERSHEY_SIMPLEX,.55,(255,255,255),1)
    if race is not None:
        memory = f"Next fork: {race.active or race.pending or 'none'}"
        cv2.putText(marked, memory, (6, 76), cv2.FONT_HERSHEY_SIMPLEX, .6, (0,0,0), 4)
        cv2.putText(marked, memory, (6, 76), cv2.FONT_HERSHEY_SIMPLEX, .6, (255,255,255), 1)
    valid = route in ("follow", "left", "right") and len(path) >= 4
    # Provisional image-space steering gain, in degrees relative to straight.
    steer = 0
    if valid:
        near_x = path[len(path)//4][0]
        lookahead_x = path[-1][0]
        target_x = .35 * near_x + .65 * lookahead_x
        steer = round(25 * (2 * target_x / gray.shape[1] - 1))
    wire_arrow = route if route in ("left", "right") else arrow
    wire_route = route if route not in ("finished", "expired") else "lost"
    request = (wire_arrow, wire_route, steer, cruise_mm_s if valid else 0)
    return marked, status, request


def analyze(frame):
    marked, status, _ = analyze_request(frame)
    return marked, status
