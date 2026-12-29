"""
stream.py - the path of the urine stream in side view.

The stream is treated as simple projectile motion: after leaving the body
it keeps its horizontal speed and gravity pulls it down. With a horizontal
start this gives the parabola z = k * r^2 used in the paper, where r is the
horizontal distance travelled and k = g / (2 * v^2).
"""

import math

import numpy as np

import config


def exit_speed_m_per_s(flow_rate_l_per_min, outlet_diameter_mm):
    """
    Speed of the stream as it leaves the body.

    Inputs:
        flow_rate_l_per_min - flow rate, in litres per minute.
        outlet_diameter_mm  - diameter of the stream at the outlet, in mm.

    Output:
        exit speed, in metres per second (speed = flow rate / outlet area).
    """
    # Convert the flow rate from litres per minute to cubic metres per second.
    flow_rate_m3_per_s = flow_rate_l_per_min * config.LITRES_TO_M3 / config.MINUTES_TO_S

    # Area of a circle of the given diameter, in square metres.
    outlet_radius_m = (outlet_diameter_mm * config.MM_TO_M) / 2.0
    outlet_area_m2 = math.pi * outlet_radius_m * outlet_radius_m

    # Volume per second divided by area gives the speed.
    speed_m_per_s = flow_rate_m3_per_s / outlet_area_m2
    return speed_m_per_s


def stream_trajectory(user, outlet_diameter_mm, time_step_s=config.TIME_STEP_S):
    """
    Points along the stream, from the body until just below the floor.

    Inputs:
        user               - a user dictionary from users.make_user().
        outlet_diameter_mm - diameter of the stream at the outlet, in mm
                             (one of config.URETHRA_OUTLET_DIAMETERS_MM).
        time_step_s        - time between two points, in seconds. Normally
                             config.TIME_STEP_S; the aim search uses the
                             coarser config.AIM_SEARCH_TIME_STEP_S
                             (aiming.aim_by_search, for testing).

    Outputs:
        x_m - numpy array of horizontal distances from the wall, in metres.
        z_m - numpy array of heights above the floor, in metres.
        The two arrays have the same length; point i is (x_m[i], z_m[i]).
    """
    # Work out how fast the stream leaves the body.
    speed_m_per_s = exit_speed_m_per_s(user["flow_rate_l_per_min"], outlet_diameter_mm)

    # Split the speed into a horizontal and a vertical part.
    # The wall is at x = 0 and the user stands at positive x, so moving
    # towards the wall means x gets smaller: hence the minus sign.
    aim_angle_rad = math.radians(user["aim_angle_deg"])
    velocity_x_m_per_s = -speed_m_per_s * math.cos(aim_angle_rad)
    velocity_z_m_per_s = speed_m_per_s * math.sin(aim_angle_rad)

    # Work out where the stream is at every time step at once, with numpy
    # arrays (one value per time step). This gives exactly the same numbers
    # as a loop over the steps, but is much faster.
    # Horizontal: constant speed. Vertical: starts at velocity_z and gravity
    # slows it / speeds it downwards (z = z0 + v*t - g*t^2/2).
    number_of_steps = int(config.MAX_TIME_S / time_step_s)
    times_s = np.arange(number_of_steps + 1) * time_step_s
    x_array_m = user["exit_x_m"] + velocity_x_m_per_s * times_s
    z_array_m = (user["exit_z_m"]
                 + velocity_z_m_per_s * times_s
                 - 0.5 * config.GRAVITY_M_PER_S2 * times_s * times_s)

    # Stop at the first point below the floor. We keep that last point so the
    # simulator can find where the stream crosses the floor.
    below_floor = np.nonzero(z_array_m < 0.0)[0]
    if len(below_floor) > 0:
        last_index = int(below_floor[0])
        x_array_m = x_array_m[0:last_index + 1]
        z_array_m = z_array_m[0:last_index + 1]
    return x_array_m, z_array_m
