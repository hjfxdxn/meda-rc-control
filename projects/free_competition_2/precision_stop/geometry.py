"""Frontoparallel pair ranging and advisory braking. No hardware output."""
import math

def pair_distance(left_u, right_u, config):
    disparity=right_u-left_u
    if not math.isfinite(disparity) or disparity <= 4:
        raise ValueError('Invalid pillar separation')
    z=config['fx']*config['pillar_center_spacing_m']/disparity
    gap=z-config['camera_to_front_m']-config['pillar_plane_beyond_line_m']
    return z, gap

def desired_speed(gap, config, valid=True):
    if not valid or not math.isfinite(gap): return 0.0
    available=gap-config['stop_margin_m']
    if available<=0: return 0.0
    a=config['deceleration_m_s2']; lag=config['command_latency_s']
    if a<=0 or lag<0: raise ValueError('Invalid braking parameters')
    return min(config['cruise_speed_m_s'], -a*lag+math.sqrt((a*lag)**2+2*a*available))
