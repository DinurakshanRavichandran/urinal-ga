"""
aiming.py - how a crowd user aims at a urinal.

A real user does not just let the stream leave horizontally: he points it at
the urinal. We model this simply. For each design, each user picks the launch
angle that lands his PEAK-flow stream closest to a target point inside the
urinal (config.AIM_TARGET_FRACTION along the inner surface; 0.5 is the middle
of the inner wall). His random aim error is then added on top.

As the flow falls to a dribble, the user cannot re-aim it: every dribble slice
leaves at the SAME angle, but at its own lower speed, so the weaker slices
fall shorter. (This is done in evaluate.py.)

The search is a simple loop over angles from config.AIM_SEARCH_MIN_DEG to
config.AIM_SEARCH_MAX_DEG in steps of config.AIM_SEARCH_STEP_DEG. Its streams
use a coarser time step (config.AIM_SEARCH_TIME_STEP_S) to save time.

Step 1 does not use this file: it keeps the paper's horizontal launch.
"""

import math

import config
from src import simulator
from src import stream
from src import users


def aim_target_point(profile_x_m, profile_z_m):
    """
    The point the users aim at: config.AIM_TARGET_FRACTION of the way along
    the urinal's inner surface, measured along the surface from the lip.

    Inputs:
        profile_x_m, profile_z_m - the urinal profile, in metres (point 0 is the lip).
    Outputs:
        target_x_m - distance of the target from the wall, in metres.
        target_z_m - height of the target above the floor, in metres.
    """
    # Total length of the surface: add up the length of every piece.
    total_length_m = 0.0
    for index in range(len(profile_x_m) - 1):
        total_length_m = total_length_m + math.hypot(profile_x_m[index + 1] - profile_x_m[index],
                                                     profile_z_m[index + 1] - profile_z_m[index])
    wanted_length_m = config.AIM_TARGET_FRACTION * total_length_m

    # Walk along the surface from the lip until the wanted length is reached,
    # then go the right fraction of the way along that piece.
    walked_m = 0.0
    for index in range(len(profile_x_m) - 1):
        piece_m = math.hypot(profile_x_m[index + 1] - profile_x_m[index],
                             profile_z_m[index + 1] - profile_z_m[index])
        if piece_m > 0.0 and walked_m + piece_m >= wanted_length_m:
            fraction = (wanted_length_m - walked_m) / piece_m
            target_x_m = profile_x_m[index] + fraction * (profile_x_m[index + 1] - profile_x_m[index])
            target_z_m = profile_z_m[index] + fraction * (profile_z_m[index + 1] - profile_z_m[index])
            return float(target_x_m), float(target_z_m)
        walked_m = walked_m + piece_m

    # Only reached if the fraction is 1 (or rounding): the end of the surface.
    last = len(profile_x_m) - 1
    return float(profile_x_m[last]), float(profile_z_m[last])


def landing_point(user, outlet_diameter_mm, surfaces, time_step_s, boxes=None):
    """
    Where a stream first lands on anything: urinal, wall or floor.

    Inputs:
        user               - a user dictionary from users.make_user().
        outlet_diameter_mm - outlet diameter, in mm.
        surfaces           - surfaces of the design (simulator.build_surfaces()).
        time_step_s        - time step of the stream, in seconds.
        boxes              - the surfaces' boxes (simulator.surface_boxes()),
                             or None to work them out here.
    Outputs:
        landing_x_m, landing_z_m - the landing point, in metres
                                   (None, None if the stream hits nothing).
    """
    stream_x_m, stream_z_m = stream.stream_trajectory(user, outlet_diameter_mm, time_step_s)
    best_index, best_s, best_surface = simulator.first_crossing(stream_x_m, stream_z_m, surfaces, boxes)
    if best_surface is None:
        return None, None

    # The point a fraction best_s along the stream piece that crosses.
    landing_x_m = stream_x_m[best_index] + best_s * (stream_x_m[best_index + 1] - stream_x_m[best_index])
    landing_z_m = stream_z_m[best_index] + best_s * (stream_z_m[best_index + 1] - stream_z_m[best_index])
    return landing_x_m, landing_z_m


def best_aim_angle_deg(inseam_height_cm, distance_from_wall_cm, peak_flow_l_per_min,
                       outlet_diameter_mm, surfaces, target_x_m, target_z_m,
                       time_step_s=config.AIM_SEARCH_TIME_STEP_S):
    """
    The launch angle that lands a user's peak-flow stream closest to the target.

    Inputs:
        inseam_height_cm      - the user's inseam height (stream start height), in cm.
        distance_from_wall_cm - where the user stands, from the wall, in cm.
        peak_flow_l_per_min   - the user's peak flow rate, in L/min.
        outlet_diameter_mm    - the user's outlet diameter, in mm.
        surfaces              - surfaces of the design (simulator.build_surfaces()).
        target_x_m, target_z_m - the target point (aim_target_point()), in metres.
        time_step_s           - time step of the search streams, in seconds.
    Output:
        the best angle, in degrees above horizontal (before any aim error).
        If two angles land equally close, the lower one is kept.
    """
    number_of_angles = int(round((config.AIM_SEARCH_MAX_DEG - config.AIM_SEARCH_MIN_DEG)
                                 / config.AIM_SEARCH_STEP_DEG)) + 1
    best_angle_deg = None
    best_distance_m = None

    # The surfaces' boxes are the same for every angle: work them out once.
    boxes = simulator.surface_boxes(surfaces)

    # Try every angle in turn; keep the one whose landing point is closest.
    for angle_number in range(number_of_angles):
        angle_deg = config.AIM_SEARCH_MIN_DEG + angle_number * config.AIM_SEARCH_STEP_DEG
        user = users.make_user(inseam_height_cm, distance_from_wall_cm, peak_flow_l_per_min, angle_deg)
        landing_x_m, landing_z_m = landing_point(user, outlet_diameter_mm, surfaces, time_step_s, boxes)
        if landing_x_m is None:
            continue
        distance_m = math.hypot(landing_x_m - target_x_m, landing_z_m - target_z_m)
        if best_distance_m is None or distance_m < best_distance_m:
            best_distance_m = distance_m
            best_angle_deg = angle_deg

    # Should not happen (every stream reaches the floor), but be safe: fall
    # back to the paper's horizontal launch.
    if best_angle_deg is None:
        best_angle_deg = config.AIM_ANGLE_DEG
    return best_angle_deg
