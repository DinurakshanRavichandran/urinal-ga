"""
geometry.py - the side profile of a urinal.

A profile is the inside surface of the urinal seen from the side: a chain
of straight lines joining points (x, z), where
    x = horizontal distance out from the wall, in metres
    z = height above the floor, in metres.

The shape is controlled by a short list of numbers ("control offsets").
Each number says how far the surface sticks out from the wall at one
height. The heights are evenly spaced, starting at the lip and going up.
The chain always finishes at the wall at the top of the urinal.
A smooth curve (cubic spline) is drawn through these points.
Later, this list of numbers will be the GA chromosome.
"""

import math

import numpy as np
from scipy.interpolate import CubicSpline

import config


def control_points(control_offsets_m, lip_height_m, top_height_m):
    """
    Place the control points of a profile (the corners before smoothing).

    Inputs:
        control_offsets_m - list of N distances out from the wall, in metres.
                            The first one is the lip (front rim).
        lip_height_m      - height of the lip above the floor, in metres.
        top_height_m      - height where the urinal meets the wall, in metres.

    Outputs:
        x_m - numpy array (N + 1 values) of distances from the wall, in metres.
        z_m - numpy array (N + 1 values) of heights above the floor, in metres.
        Point 0 is the lip; the last point is on the wall at top_height_m.
    """
    number_of_points = len(control_offsets_m)

    # Gap in height between two control points. The N control points share
    # the height from the lip to the top, and the extra last point sits at
    # the top itself.
    height_step_m = (top_height_m - lip_height_m) / number_of_points

    # Place each control point at its height, at its distance from the wall.
    x_list_m = []
    z_list_m = []
    for index in range(number_of_points):
        x_list_m.append(control_offsets_m[index])
        z_list_m.append(lip_height_m + index * height_step_m)

    # Finish the chain on the wall at the top, so the urinal is joined
    # to the wall with no gap.
    x_list_m.append(0.0)
    z_list_m.append(top_height_m)

    x_array_m = np.array(x_list_m)
    z_array_m = np.array(z_list_m)
    return x_array_m, z_array_m


def build_profile(control_offsets_m, lip_height_m, top_height_m):
    """
    Build a smooth urinal side profile through a list of control offsets.

    A cubic spline is a smooth curve made of cubic pieces that passes
    exactly through every control point, with no sudden change of direction
    at the points. We then sample it at many heights, so the simulator sees
    many very short straight pieces instead of a few long ones with corners.

    Inputs:
        control_offsets_m - list of N distances out from the wall, in metres.
                            The first one is the lip (front rim).
        lip_height_m      - height of the lip above the floor, in metres.
        top_height_m      - height where the urinal meets the wall, in metres.

    Outputs:
        x_m - numpy array (PROFILE_SAMPLES values) of distances from the wall, in metres.
        z_m - numpy array (PROFILE_SAMPLES values) of heights above the floor, in metres.
        Point 0 is the lip; the last point is on the wall at top_height_m.
    """
    # The corners the smooth curve must pass through.
    control_x_m, control_z_m = control_points(control_offsets_m, lip_height_m, top_height_m)

    # Fit the spline: distance from the wall as a function of height.
    spline = CubicSpline(control_z_m, control_x_m)

    # Sample the spline at many evenly spaced heights from lip to top.
    z_array_m = np.linspace(lip_height_m, top_height_m, config.PROFILE_SAMPLES)
    x_array_m = spline(z_array_m)

    # A spline can bend slightly past its points. The surface must not go
    # behind the wall, so any negative distance is set back to 0.
    for index in range(len(x_array_m)):
        if x_array_m[index] < 0.0:
            x_array_m[index] = 0.0

    # Make sure the last point is exactly on the wall.
    x_array_m[len(x_array_m) - 1] = 0.0
    return x_array_m, z_array_m


def baseline_bowl_offsets():
    """
    Control offsets for a simple "commercial" bowl, used as the baseline.

    The bowl is a quarter of an ellipse: almost flat at the lip (like the
    bottom of a basin) and curving up until it is vertical against the wall.
    Its size comes from the BASELINE_* values in config.py (placeholders).

    Inputs:  none (reads config.py).
    Outputs:
        control_offsets_m - list of NUM_CONTROL_POINTS distances from the wall, in metres.
        lip_height_m      - height of the lip above the floor, in metres.
        top_height_m      - height of the top of the bowl, in metres.
    """
    # Read the bowl size from config and convert millimetres to metres.
    lip_height_m = config.BASELINE_LIP_HEIGHT_MM * config.MM_TO_M
    bowl_depth_m = config.BASELINE_BOWL_DEPTH_MM * config.MM_TO_M
    bowl_height_m = config.BASELINE_BOWL_HEIGHT_MM * config.MM_TO_M
    top_height_m = lip_height_m + bowl_height_m

    # Quarter ellipse with its centre out in front of the wall at the top of
    # the bowl: for a height z above the lip, the fraction "up" goes from 0
    # (at the lip) to 1 (at the top). Using a parameter angle t with
    #   up_fraction = 1 - cos(t)  and  offset = depth * (1 - sin(t))
    # the surface is flat at the lip (t = 0) and vertical at the top (t = 90 deg).
    number_of_points = config.NUM_CONTROL_POINTS
    height_step_m = bowl_height_m / number_of_points
    control_offsets_m = []
    for index in range(number_of_points):
        height_above_lip_m = index * height_step_m
        up_fraction = height_above_lip_m / bowl_height_m
        cos_t = 1.0 - up_fraction
        sin_t = math.sqrt(1.0 - cos_t * cos_t)
        offset_m = bowl_depth_m * (1.0 - sin_t)
        control_offsets_m.append(offset_m)

    return control_offsets_m, lip_height_m, top_height_m


def trace_cornucopia(source_height_m, source_distance_m, start_distance_m, start_drop_m):
    """
    Side profile of the paper's Cornucopia, traced so that every horizontal
    stream from a design source point meets it at the critical angle (30 degrees).

    How it works (paper, Eqs. 1 and 4):
      Put the origin at the design source point. Let r be the horizontal
      distance from the source towards the wall, and z the drop BELOW the
      source (z measured downward). A stream that leaves horizontally
      follows a parabola z = k * r^2; faster streams have smaller k.

      Through any point (r, z) passes exactly one of these parabolas, the one
      with k = z / r^2. Its slope there is dz/dr = 2 * k * r = 2 * z / r, so
      the stream's direction is atan(2z/r) below horizontal.

      We want the wall to cross that stream at exactly 30 degrees, so the
      wall's direction must be atan(2z/r) - 30 deg or atan(2z/r) + 30 deg.
      We use MINUS: the wall is then 30 deg shallower than the stream, so the
      stream arrives from above, from the open side of the urinal. With PLUS
      the wall would be steeper and the stream would reach it from
      underneath, through the solid part. (The paper writes +/- and does
      not say which sign the Cornucopia uses: TODO, confirm.)

      So the wall slope is  dz/dr = tan(atan(2z/r) - 30 deg).
      We cannot write the curve down directly in this simple form, so we
      trace it with Euler steps: from the current point, take a small step
      in r and move z by (slope * step). Repeat until the wall is reached.

    Inputs:
        source_height_m   - height of the design source point above the floor, in metres.
        source_distance_m - distance of the design source point from the wall, in metres.
        start_distance_m  - horizontal distance from the source point to the
                            lip (towards the wall), in metres.
        start_drop_m      - drop of the lip below the source point, in metres.
    Outputs:
        x_m - numpy array of distances from the wall, in metres.
        z_m - numpy array of heights above the floor, in metres.
        Point 0 is the lip; the last point is on the wall (x = 0).
    """
    # Start point of the curve (the lip), in the source coordinates (r, z down).
    r_m = start_distance_m
    z_down_m = start_drop_m
    step_m = config.CORNUCOPIA_STEP_MM * config.MM_TO_M
    critical_angle_rad = math.radians(config.CRITICAL_ANGLE_DEG)

    # Store each traced point, converted to wall/floor coordinates:
    #   distance from wall = source distance - r
    #   height above floor = source height - drop
    x_list_m = [source_distance_m - r_m]
    z_list_m = [source_height_m - z_down_m]

    # Trace the curve with Euler steps until it reaches the wall (r equals
    # the source's distance from the wall) or the floor.
    while r_m < source_distance_m and z_down_m < source_height_m:
        # Direction of the stream through this point, and of the wall.
        stream_angle_rad = math.atan(2.0 * z_down_m / r_m)
        wall_slope = math.tan(stream_angle_rad - critical_angle_rad)

        # Do not step past the wall: shorten the last step if needed.
        this_step_m = step_m
        if r_m + this_step_m > source_distance_m:
            this_step_m = source_distance_m - r_m

        # One Euler step: move along the wall direction.
        r_m = r_m + this_step_m
        z_down_m = z_down_m + wall_slope * this_step_m

        x_list_m.append(source_distance_m - r_m)
        z_list_m.append(source_height_m - z_down_m)

    x_array_m = np.array(x_list_m)
    z_array_m = np.array(z_list_m)
    return x_array_m, z_array_m


def cornucopia_profile_step1():
    """
    The Step 1 Cornucopia: traced for the design source point used in the
    Step 1 check against the paper (median inseam height, 40 cm from the
    wall; the lip 5 cm from the source towards the wall, and 6 cm below it).

    Inputs:  none (reads CORNUCOPIA_DESIGN_HEIGHT_CM, DESIGN_SOURCE_DISTANCE_CM,
             CORNUCOPIA_START_DISTANCE_CM and CORNUCOPIA_START_DROP_CM in config.py).
    Outputs: x_m, z_m - numpy arrays in metres, from the lip to the wall
             (see trace_cornucopia).
    """
    source_height_m = config.CORNUCOPIA_DESIGN_HEIGHT_CM * config.CM_TO_M
    source_distance_m = config.DESIGN_SOURCE_DISTANCE_CM * config.CM_TO_M
    start_distance_m = config.CORNUCOPIA_START_DISTANCE_CM * config.CM_TO_M
    start_drop_m = config.CORNUCOPIA_START_DROP_CM * config.CM_TO_M
    return trace_cornucopia(source_height_m, source_distance_m, start_distance_m, start_drop_m)


def cornucopia_profile_crowd():
    """
    The Cornucopia used as a baseline for the crowd: traced for the median
    user (median inseam height) standing at the median standing distance in
    front of its lip (20 cm). Its lip is as far from the wall as the Step 1
    version's (35 cm), and its lip drop is scaled so the curve has the same
    shape as the Step 1 version.

    Inputs:  none (reads CORNUCOPIA_DESIGN_HEIGHT_CM, CORNUCOPIA_LIP_DISTANCE_CM,
             CORNUCOPIA_CROWD_START_DISTANCE_CM and CORNUCOPIA_CROWD_START_DROP_CM
             in config.py).
    Outputs: x_m, z_m - numpy arrays in metres, from the lip to the wall
             (see trace_cornucopia).
    """
    source_height_m = config.CORNUCOPIA_DESIGN_HEIGHT_CM * config.CM_TO_M
    start_distance_m = config.CORNUCOPIA_CROWD_START_DISTANCE_CM * config.CM_TO_M
    start_drop_m = config.CORNUCOPIA_CROWD_START_DROP_CM * config.CM_TO_M

    # The source stands start_distance in front of the lip, and the lip is
    # CORNUCOPIA_LIP_DISTANCE_CM from the wall.
    source_distance_m = config.CORNUCOPIA_LIP_DISTANCE_CM * config.CM_TO_M + start_distance_m
    return trace_cornucopia(source_height_m, source_distance_m, start_distance_m, start_drop_m)
