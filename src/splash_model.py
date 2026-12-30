"""
splash_model.py - how much splash an impact makes, as a function of the
impact angle, relative to a head-on (90 degree) impact: Q*/Q*90.

Which curve the scores use is set by config.SPLASH_CURVE:
    "paper_centre" - the centre of the "Theoretical - Medium Height Medium
                     Flow" band of Fig. 2 of Thurairajah et al. 2025,
                     digitised by hand into docs/fig2_digitised.csv (D30).
    "paper_lower", "paper_upper" - the lower and upper edges of that band
                     (for the sensitivity analysis).
    "placeholder"  - the old PLACEHOLDER curve sin(angle)^4.32 (D6), kept so
                     old results can be reproduced.

Why not the paper's Eq. 7: coded as printed it gives negative values and
1/pi at 90 degrees, so the curve is taken from Fig. 2 instead (D30).

Between digitised angles the paper curves are linear interpolation. Below
the smallest digitised angle (13 degrees) they give 0; at 90 degrees and
above they give 1 (Q*/Q*90 = 1 at 90 degrees by definition).
"""

import math
import os

import numpy as np

import config

# The digitised Fig. 2 band, read once from the CSV file the first time a
# paper curve is used.
FIG2_PATH = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))),
                         "docs", "fig2_digitised.csv")
_fig2_table = {}

# The angle at and above which every curve gives 1, in degrees.
HEAD_ON_ANGLE_DEG = 90.0


def load_fig2_table(path=FIG2_PATH):
    """
    Read the digitised Fig. 2 band.

    Where the band is too narrow to separate its two edges ("one edge only"),
    the file gives the same value in all three columns. At 90 degrees the
    edges are left empty in the file; they are set to 1, like the centre.

    Input:
        path - the CSV file (columns angle_deg, band_lower, band_upper,
               splash_ratio_centre, note).
    Output:
        dictionary of numpy arrays: "angle_deg", "lower", "upper", "centre",
        sorted by angle.
    """
    angles_deg = []
    lowers = []
    uppers = []
    centres = []
    with open(path) as csv_file:
        header = csv_file.readline().strip().split(",")
        for line in csv_file:
            if line.strip() == "":
                continue
            values = line.strip().split(",")
            row = {}
            for column in range(len(header)):
                if column < len(values):
                    row[header[column]] = values[column]
                else:
                    row[header[column]] = ""
            centre = float(row["splash_ratio_centre"])
            # Empty band edges (only at 90 degrees) take the centre value.
            lower = centre
            upper = centre
            if row["band_lower"] != "":
                lower = float(row["band_lower"])
            if row["band_upper"] != "":
                upper = float(row["band_upper"])
            angles_deg.append(float(row["angle_deg"]))
            lowers.append(lower)
            uppers.append(upper)
            centres.append(centre)

    order = np.argsort(angles_deg)
    return {"angle_deg": np.array(angles_deg)[order],
            "lower": np.array(lowers)[order],
            "upper": np.array(uppers)[order],
            "centre": np.array(centres)[order]}


def fig2_table():
    """
    The digitised Fig. 2 band, read from the file only once.

    Inputs: none.
    Output: the dictionary from load_fig2_table().
    """
    if "table" not in _fig2_table:
        _fig2_table["table"] = load_fig2_table()
    return _fig2_table["table"]


def interpolate_fig2(angle_deg, column):
    """
    Linear interpolation of one column of the Fig. 2 band.

    Inputs:
        angle_deg - impact angle, in degrees.
        column    - "lower", "upper" or "centre".
    Output:
        relative splash Q*/Q*90: 0 below the smallest digitised angle, 1 at
        90 degrees and above, straight lines between digitised angles.
    """
    table = fig2_table()
    if angle_deg >= HEAD_ON_ANGLE_DEG:
        return 1.0
    if angle_deg < table["angle_deg"][0]:
        return 0.0
    return float(np.interp(angle_deg, table["angle_deg"], table[column]))


def paper_splash_centre(angle_deg):
    """
    Relative splash from the centre of the Fig. 2 band (see module docstring).

    Input:  angle_deg - impact angle, in degrees (0 to 90).
    Output: relative splash Q*/Q*90.
    """
    return interpolate_fig2(angle_deg, "centre")


def paper_splash_lower(angle_deg):
    """
    Relative splash from the lower edge of the Fig. 2 band.

    Input:  angle_deg - impact angle, in degrees (0 to 90).
    Output: relative splash Q*/Q*90.
    """
    return interpolate_fig2(angle_deg, "lower")


def paper_splash_upper(angle_deg):
    """
    Relative splash from the upper edge of the Fig. 2 band. Above about 77
    degrees this edge is above 1 (the digitised band reaches 1.11 at 85
    degrees), then falls to 1 at 90 degrees.

    Input:  angle_deg - impact angle, in degrees (0 to 90).
    Output: relative splash Q*/Q*90.
    """
    return interpolate_fig2(angle_deg, "upper")


def placeholder_splash(angle_deg):
    """
    The old PLACEHOLDER curve (D6), kept so old results can be reproduced.

    Formula: Q*/Q*90 = sin(angle) ^ p. sin(90 deg) = 1, so a head-on hit
    gives 1. The power p makes the value at the critical angle equal to
    SPLASH_RELATIVE_AT_CRITICAL (0.05):
        sin(30 deg) ^ p = 0.05   ->   p = log(0.05) / log(sin(30 deg))  (about 4.3)
    Only these two points are sourced; the shape in between is made up.

    Input:  angle_deg - impact angle, in degrees (0 to 90).
    Output: relative splash, from 0 (no splash) to 1 (head-on splash).
    """
    # Work out the power p from the value wanted at the critical angle.
    sin_critical = math.sin(math.radians(config.CRITICAL_ANGLE_DEG))
    power = math.log(config.SPLASH_RELATIVE_AT_CRITICAL) / math.log(sin_critical)

    # Apply the placeholder curve.
    sin_angle = math.sin(math.radians(angle_deg))
    return sin_angle ** power


def splash_by_curve(angle_deg, curve_name):
    """
    Relative splash from a named curve.

    Inputs:
        angle_deg  - impact angle, in degrees (0 to 90).
        curve_name - "paper_centre", "paper_lower", "paper_upper" or
                     "placeholder".
    Output: relative splash Q*/Q*90.
    """
    if curve_name == "paper_centre":
        return paper_splash_centre(angle_deg)
    if curve_name == "paper_lower":
        return paper_splash_lower(angle_deg)
    if curve_name == "paper_upper":
        return paper_splash_upper(angle_deg)
    if curve_name == "placeholder":
        return placeholder_splash(angle_deg)
    raise ValueError("unknown splash curve: " + str(curve_name))


def relative_splash(angle_deg):
    """
    Relative splash Q*/Q*90 for one impact, from the curve set in config.SPLASH_CURVE.

    Input:  angle_deg - impact angle between stream and surface, in degrees (0 to 90).
    Output: relative splash Q*/Q*90.
    """
    return splash_by_curve(angle_deg, config.SPLASH_CURVE)
