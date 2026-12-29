"""
aiming.py - how a crowd user aims at a urinal.

A real user does not just let the stream leave horizontally: he points it at
the urinal. We model this simply. For each design, each user launches his
PEAK-flow stream at the angle that passes exactly through a target point
inside the urinal (config.AIM_TARGET_FRACTION along the inner surface; 0.5 is
the middle of the inner wall). His random aim error is then added on top.

The angle is chosen in two ways (choose_aim_angle_deg, a "hybrid"):
  1. first the projectile formula (aim_by_formula): one quick calculation;
  2. if the target is out of reach, or the formula's peak stream is not
     caught by the urinal (its path is blocked, e.g. by the lip), the user
     falls back to the search (aim_by_search): try every angle and keep the
     one that lands closest to the target. This is slower, so it is only used
     for those users.

As the flow falls to a dribble, the user cannot re-aim it: every dribble slice
leaves at the SAME angle, but at its own lower speed, so the weaker slices
fall shorter. (This is done in evaluate.py.)

aim_by_search() was first used for every user; it is now the fallback.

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


def aim_by_formula(inseam_height_cm, distance_from_wall_cm, peak_flow_l_per_min,
                   outlet_diameter_mm, target_x_m, target_z_m):
    """
    The launch angle that sends a user's peak-flow stream exactly through the
    target point, from the projectile formula.

    The formula: a stream leaving at speed v and angle theta follows
        y = x * tan(theta) - g * x^2 / (2 * v^2 * cos(theta)^2),
    where x is the horizontal distance travelled and y the height gained.
    Asking it to pass through the target (x, y) and solving for tan(theta)
    gives a quadratic with two answers:
        tan(theta) = (v^2 -/+ sqrt(v^4 - g * (g * x^2 + 2 * y * v^2))) / (g * x)
    The minus sign gives the flatter shot (the plus sign a high lob). We use
    minus: it is the natural way to aim, and it arrives sooner, so it is less
    likely to hit something else first.

    If the number under the square root is negative, no angle reaches the
    target: the stream is too slow. The user then aims at
    config.AIM_OUT_OF_REACH_DEG (45 degrees, the longest throw) and the
    stream misses naturally. The angle is finally clipped to the allowed range
    config.AIM_MIN_DEG to config.AIM_MAX_DEG.

    The formula ignores what the stream might hit on the way (e.g. the lip).
    The simulator still finds where it really lands.

    Inputs:
        inseam_height_cm       - the user's inseam height (stream start height), in cm.
        distance_from_wall_cm  - where the user stands, from the wall, in cm.
        peak_flow_l_per_min    - the user's peak flow rate, in L/min.
        outlet_diameter_mm     - the user's outlet diameter, in mm.
        target_x_m, target_z_m - the target point (aim_target_point()), in metres.
    Outputs:
        angle_deg   - the launch angle, in degrees above horizontal (before aim error).
        in_reach    - True if the formula found an angle, False if the target
                      is out of reach.
    """
    speed_m_per_s = stream.exit_speed_m_per_s(peak_flow_l_per_min, outlet_diameter_mm)
    g = config.GRAVITY_M_PER_S2

    # Horizontal distance to the target (towards the wall, so positive), and
    # the target's height above the outlet (negative if below), in metres.
    x_m = distance_from_wall_cm * config.CM_TO_M - target_x_m
    y_m = target_z_m - inseam_height_cm * config.CM_TO_M

    # The user always stands in front of the urinal, so x is positive. Just in
    # case it is not, fall back to the paper's horizontal launch.
    if x_m <= 0.0:
        return config.AIM_ANGLE_DEG, False

    # The number under the square root. Negative = the target is out of reach.
    v2 = speed_m_per_s * speed_m_per_s
    under_root = v2 * v2 - g * (g * x_m * x_m + 2.0 * y_m * v2)
    if under_root < 0.0:
        angle_deg = config.AIM_OUT_OF_REACH_DEG
        in_reach = False
    else:
        tan_theta = (v2 - math.sqrt(under_root)) / (g * x_m)
        angle_deg = math.degrees(math.atan(tan_theta))
        in_reach = True

    # Keep the angle inside the allowed range.
    if angle_deg < config.AIM_MIN_DEG:
        angle_deg = config.AIM_MIN_DEG
    if angle_deg > config.AIM_MAX_DEG:
        angle_deg = config.AIM_MAX_DEG
    return angle_deg, in_reach


def aim_by_search(inseam_height_cm, distance_from_wall_cm, peak_flow_l_per_min,
                  outlet_diameter_mm, surfaces, target_x_m, target_z_m,
                  time_step_s=config.AIM_SEARCH_TIME_STEP_S):
    """
    The launch angle that lands a user's peak-flow stream closest to the
    target, found by trying every angle from config.AIM_MIN_DEG to
    config.AIM_MAX_DEG in steps of config.AIM_SEARCH_STEP_DEG. Much slower
    than aim_by_formula(); used as its fallback (choose_aim_angle_deg) and to
    check it in the tests.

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
    number_of_angles = int(round((config.AIM_MAX_DEG - config.AIM_MIN_DEG)
                                 / config.AIM_SEARCH_STEP_DEG)) + 1
    best_angle_deg = None
    best_distance_m = None

    # The surfaces' boxes are the same for every angle: work them out once.
    boxes = simulator.surface_boxes(surfaces)

    # Try every angle in turn; keep the one whose landing point is closest.
    for angle_number in range(number_of_angles):
        angle_deg = config.AIM_MIN_DEG + angle_number * config.AIM_SEARCH_STEP_DEG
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


def choose_aim_angle_deg(inseam_height_cm, distance_from_wall_cm, peak_flow_l_per_min,
                         outlet_diameter_mm, profile_x_m, profile_z_m, surfaces,
                         target_x_m, target_z_m):
    """
    The hybrid aim: the formula first, the search only where the formula fails.

    Inputs:
        inseam_height_cm       - the user's inseam height (stream start height), in cm.
        distance_from_wall_cm  - where the user stands, from the wall, in cm.
        peak_flow_l_per_min    - the user's peak flow rate, in L/min.
        outlet_diameter_mm     - the user's outlet diameter, in mm.
        profile_x_m, profile_z_m - the urinal profile, in metres.
        surfaces               - surfaces of the design (simulator.build_surfaces()).
        target_x_m, target_z_m - the target point (aim_target_point()), in metres.
    Outputs:
        angle_deg - the launch angle, in degrees above horizontal (before aim error).
        method    - "formula", "search: out of reach" or "search: blocked".
    """
    angle_deg, in_reach = aim_by_formula(inseam_height_cm, distance_from_wall_cm,
                                         peak_flow_l_per_min, outlet_diameter_mm,
                                         target_x_m, target_z_m)

    # Out of reach: the formula has no answer, so search instead.
    if not in_reach:
        angle_deg = aim_by_search(inseam_height_cm, distance_from_wall_cm, peak_flow_l_per_min,
                                  outlet_diameter_mm, surfaces, target_x_m, target_z_m)
        return angle_deg, "search: out of reach"

    # In reach: simulate the formula's peak stream (no aim error). If the
    # urinal does not catch it, something is in the way, so search instead.
    user = users.make_user(inseam_height_cm, distance_from_wall_cm, peak_flow_l_per_min, angle_deg)
    stream_x_m, stream_z_m = stream.stream_trajectory(user, outlet_diameter_mm)
    result = simulator.simulate(stream_x_m, stream_z_m, profile_x_m, profile_z_m)
    if result["result"] != "caught":
        angle_deg = aim_by_search(inseam_height_cm, distance_from_wall_cm, peak_flow_l_per_min,
                                  outlet_diameter_mm, surfaces, target_x_m, target_z_m)
        return angle_deg, "search: blocked"

    return angle_deg, "formula"
