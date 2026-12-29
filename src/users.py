"""
users.py - describe one user of the urinal.

A user is stored as a plain Python dictionary so that every value can be
looked up by name, e.g. user["flow_rate_l_per_min"].
"""

import config


def make_user(inseam_height_cm, distance_from_wall_cm, flow_rate_l_per_min, aim_angle_deg):
    """
    Create one user.

    Inputs:
        inseam_height_cm      - inseam height of the user, in cm. The stream
                                is assumed to leave the body at this height.
        distance_from_wall_cm - horizontal distance from the WALL to the
                                stream's exit point, in cm. (A crowd user's
                                standing distance is measured from the
                                urinal's front instead; evaluate.py adds the
                                two to get this distance.)
        flow_rate_l_per_min   - urine flow rate, in litres per minute.
        aim_angle_deg         - direction of the stream as it leaves the body,
                                in degrees above horizontal, towards the wall.
                                0 = horizontal, 180 = horizontal but away from
                                the wall.

    Output:
        a dictionary with the inputs, plus the exit position in metres
        (exit_x_m = distance from wall, exit_z_m = height above floor).
    """
    # Convert the lengths from centimetres to metres, because the
    # simulator works in SI units (metres, seconds).
    exit_z_m = inseam_height_cm * config.CM_TO_M
    exit_x_m = distance_from_wall_cm * config.CM_TO_M

    # Put everything about the user into one dictionary.
    user = {
        "inseam_height_cm": inseam_height_cm,
        "distance_from_wall_cm": distance_from_wall_cm,
        "flow_rate_l_per_min": flow_rate_l_per_min,
        "aim_angle_deg": aim_angle_deg,
        "exit_x_m": exit_x_m,
        "exit_z_m": exit_z_m,
    }
    return user
