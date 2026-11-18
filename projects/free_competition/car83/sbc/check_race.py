"""Exercise the three-fork course and optical stop through the vision pipeline."""
from itertools import product
from pathlib import Path

import cv2
import numpy as np

from race_state import RaceState
from track_vision import analyze_request

files = sorted((Path(__file__).resolve().parent / "trainning").glob("*.png"))
targets = [cv2.resize(cv2.imread(str(p)), (640, 480)) for p in files]
straight = targets[3]
unsigned_fork = targets[1]
blank = np.full_like(straight, 255)
finish = straight.copy()
for y in (350, 385):
    cv2.rectangle(finish, (30, y), (610, y+9), (0, 0, 0), -1)


def request(frame):
    return analyze_request(frame, 1000, race)[2]


for course in product(("left", "right"), repeat=3):
    race = RaceState()
    for direction in course:
        sign = targets[2 if direction == "left" else 5]
        approach = straight.copy()
        approach[:, :175] = sign[:, :175]
        for _ in range(3):
            assert request(approach)[1] == "follow"
        assert request(unsigned_fork)[:2] == (direction, direction)
        for _ in range(4):
            assert request(straight)[1] == "follow"
    assert race.completed == 3
    assert request(unsigned_fork)[1:] == ("undecided", 0, 0)
    for _ in range(2):
        assert request(finish)[2:] == (0, 0)
    assert race.halt == "finished" and request(straight)[3] == 0

race = RaceState()
assert request(blank)[3] == 0
assert [request(straight)[3] for _ in range(3)] == [0, 0, 1000]
race.choose("unknown", False, False, False, 100)
assert race.choose("unknown", False, True, False, 110) == "expired"
assert race.choose("right", True, True, False, 111) == "expired"
print("Passed: all eight courses, sign consumption, unsigned fork, recovery, DNF and finish latch.")
race = RaceState()
for observation in ("left", "unknown", "left", "unknown", "left"):
    race.choose(observation, False, False, False, 1)
assert race.pending == "left"
for _ in range(3):
    route = race.choose("unknown", True, True, False, 2)
assert route == "left"
print("Passed: sign-only approach with intermittent detections.")
