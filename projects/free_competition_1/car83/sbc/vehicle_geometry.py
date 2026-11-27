"""Provisional real-car geometry, referenced to a 640 x 480 camera image."""
from dataclasses import dataclass
import math


@dataclass
class Geometry:
    height: float = .30
    pitch: float = .32
    focal: float = 440.
    wheelbase: float = .26
    lookahead: float = .60


GEOMETRY = Geometry()


def configure(height, pitch_degrees, focal, wheelbase, lookahead):
    values=(height,pitch_degrees,focal,wheelbase,lookahead)
    if not all(math.isfinite(v) for v in values):
        raise ValueError('Geometry must be finite')
    if not (.08 <= height <= 1 and 5 <= pitch_degrees <= 60 and 150 <= focal <= 2000
            and .1 <= wheelbase <= .6 and .2 <= lookahead <= 2):
        raise ValueError('Geometry outside supported test range')
    GEOMETRY.height=height
    GEOMETRY.pitch=math.radians(pitch_degrees)
    GEOMETRY.focal=focal
    GEOMETRY.wheelbase=wheelbase
    GEOMETRY.lookahead=lookahead
