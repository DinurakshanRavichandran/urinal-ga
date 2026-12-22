"""
splash_model.py - how much splash an impact makes, as a function of the
impact angle, relative to a head-on (90 degree) impact: Q*/Q*90.

TODO: THIS IS A PLACEHOLDER CURVE, NOT THE PAPER'S MODEL.
Replace relative_splash() with Eq. 7 of Thurairajah et al. 2025.
The placeholder only matches two facts:
    - a head-on hit (90 degrees) gives 1.0 (full splash), and
    - a hit at the critical angle (30 degrees) gives about 0.05,
      because the paper says splash drops by about 95% at 30 degrees.
Between and below these points its shape is made up.
"""

import math

import config


def relative_splash(angle_deg):
    """
    Relative splash Q*/Q*90 for one impact (PLACEHOLDER curve - see module docstring).

    Placeholder formula: Q*/Q*90 = sin(angle) ^ p.
    sin(90 deg) = 1, so a head-on hit always gives 1.
    The power p is chosen so that the value at the critical angle is
    SPLASH_RELATIVE_AT_CRITICAL (0.05):
        sin(30 deg) ^ p = 0.05   ->   p = log(0.05) / log(sin(30 deg))  (about 4.3)
    A large power makes the curve fall steeply as the angle gets smaller.

    Input:
        angle_deg - impact angle between stream and surface, in degrees (0 to 90).
    Output:
        relative splash, a number from 0 (no splash) to 1 (head-on splash).
    """
    # Work out the power p from the value wanted at the critical angle.
    sin_critical = math.sin(math.radians(config.CRITICAL_ANGLE_DEG))
    power = math.log(config.SPLASH_RELATIVE_AT_CRITICAL) / math.log(sin_critical)

    # Apply the placeholder curve.
    sin_angle = math.sin(math.radians(angle_deg))
    return sin_angle ** power
