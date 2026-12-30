"""
constraints.py - check whether a design is allowed.

check_constraints(genes) returns a list of text messages, one per broken
rule. An empty list means the design is valid. It does NOT decide what to do
with an invalid design: the GA (src/ga.py) uses the number of broken rules
for constrained domination, so a valid design always beats an invalid one
(see docs/DECISIONS.md, D12).

The rules:
    1. every gene inside its bounds, including the lip height inside the
       paper's accessibility range (140 to 430 mm);
    2. no part of the urinal sticks out from the wall further than
       MAX_PROTRUSION_MM;
    3. the profile does not cross itself;
    4. the surface drains: going down the surface towards the drain at the
       lip end (the lowest point of the profile), it must always go down,
       and never be flatter than MIN_DRAIN_SLOPE_DEG. So there are no flat
       patches or upward pockets where liquid would sit.

Note: a profile made by decode_chromosome() always rises in height from the
lip to the top (the spline is sampled at evenly spaced, increasing heights).
Such a profile can never cross itself or have an upward pocket. Rules 3 and
the "always go down" part of rule 4 are therefore safety nets, in case the
way profiles are built ever changes; they are tested on hand-made profiles.
The flat-patch part of rule 4 CAN fail for decoded designs.
"""

import math

import numpy as np

import config
from src import chromosome
from src import simulator


def profile_crosses_itself(profile_x_m, profile_z_m):
    """
    Check whether any two pieces of a profile cross each other.

    Neighbouring pieces always share an end point, so they are not counted.
    For every other pair, a quick box test on height skips pairs that are
    far apart; the rest are checked exactly with segment_intersection().
    The box test is done with numpy arrays for all later pieces at once
    (about 20 times faster than one pair at a time; the same pairs are
    tested, so the answer is the same).

    Inputs:
        profile_x_m, profile_z_m - profile points, in metres.
    Output:
        True if two non-neighbouring pieces cross, otherwise False.
    """
    number_of_pieces = len(profile_x_m) - 1

    # Lowest and highest point of every piece, as numpy arrays.
    start_z_m = np.asarray(profile_z_m[:-1], dtype=float)
    end_z_m = np.asarray(profile_z_m[1:], dtype=float)
    piece_z_min_m = np.minimum(start_z_m, end_z_m)
    piece_z_max_m = np.maximum(start_z_m, end_z_m)

    for first in range(number_of_pieces):
        first_z_min_m = piece_z_min_m[first]
        first_z_max_m = piece_z_max_m[first]

        # Quick test on every later piece at once, skipping the direct
        # neighbour: if their heights do not overlap, they cannot cross.
        later_z_min_m = piece_z_min_m[first + 2:]
        later_z_max_m = piece_z_max_m[first + 2:]
        overlaps = (later_z_min_m <= first_z_max_m) & (later_z_max_m >= first_z_min_m)
        candidate_offsets = np.nonzero(overlaps)[0]

        for offset in candidate_offsets:
            second = first + 2 + int(offset)

            # Exact test, treating the second piece as a surface.
            surface = simulator.make_surface(profile_x_m[second], profile_z_m[second],
                                             profile_x_m[second + 1], profile_z_m[second + 1],
                                             "urinal")
            s = simulator.segment_intersection(profile_x_m[first], profile_z_m[first],
                                               profile_x_m[first + 1], profile_z_m[first + 1],
                                               surface)
            if s is not None:
                return True
    return False


def count_drainage_problems(profile_x_m, profile_z_m):
    """
    Count the pieces of a profile that would stop liquid draining.

    The drain is at the lip end (point 0, the lowest point). Walking up the
    profile from the lip, every piece must go UP (so walking down it, liquid
    runs towards the drain), and must be at least MIN_DRAIN_SLOPE_DEG steep.

    Inputs:
        profile_x_m, profile_z_m - profile points, in metres (point 0 = lip).
    Outputs:
        number_not_rising - pieces that are level or go down (upward pockets
                            when seen from the drain).
        number_too_flat   - rising pieces flatter than MIN_DRAIN_SLOPE_DEG.
    """
    number_not_rising = 0
    number_too_flat = 0
    for index in range(len(profile_x_m) - 1):
        rise_m = profile_z_m[index + 1] - profile_z_m[index]
        run_m = abs(profile_x_m[index + 1] - profile_x_m[index])

        if rise_m <= 0.0:
            number_not_rising = number_not_rising + 1
            continue

        # Angle of this piece above horizontal (90 = vertical).
        slope_deg = math.degrees(math.atan2(rise_m, run_m))
        if slope_deg < config.MIN_DRAIN_SLOPE_DEG:
            number_too_flat = number_too_flat + 1
    return number_not_rising, number_too_flat


def check_constraints(genes):
    """
    List every rule a design breaks.

    Input:
        genes - list of 7 numbers, in the order of config.GENE_NAMES.
    Output:
        list of text messages, one per broken rule. Empty list = valid design.
    """
    violations = []

    # Rule 1: every gene inside its bounds. The lip height bound is the
    # paper's accessibility range.
    for gene_index in range(len(config.GENE_NAMES)):
        value = genes[gene_index]
        lower = config.GENE_LOWER_BOUNDS[gene_index]
        upper = config.GENE_UPPER_BOUNDS[gene_index]
        if value < lower or value > upper:
            violations.append(config.GENE_NAMES[gene_index] + " = " + str(round(value, 3))
                              + " is outside " + str(lower) + " to " + str(upper))

    # The other rules need the shape itself.
    profile_x_m, profile_z_m = chromosome.decode_chromosome(genes)

    # Rule 2: total protrusion, measured on the whole profile. decode_chromosome()
    # never lets the curve bulge past the lip, so for a decoded design this is
    # the lip projection; measuring the whole curve keeps the rule correct if
    # the way profiles are built ever changes.
    furthest_mm = 0.0
    for index in range(len(profile_x_m)):
        distance_mm = profile_x_m[index] / config.MM_TO_M
        if distance_mm > furthest_mm:
            furthest_mm = distance_mm
    if furthest_mm > config.MAX_PROTRUSION_MM:
        violations.append("sticks out " + str(round(furthest_mm, 1)) + " mm from the wall"
                          + " (maximum " + str(config.MAX_PROTRUSION_MM) + " mm)")

    # Rule 3: the profile must not cross itself.
    if profile_crosses_itself(profile_x_m, profile_z_m):
        violations.append("profile crosses itself")

    # Rule 4: the surface must drain towards the lip end.
    number_not_rising, number_too_flat = count_drainage_problems(profile_x_m, profile_z_m)
    if number_not_rising > 0:
        violations.append(str(number_not_rising) + " pieces do not slope down towards the drain")
    if number_too_flat > 0:
        violations.append(str(number_too_flat) + " pieces are flatter than "
                          + str(config.MIN_DRAIN_SLOPE_DEG) + " deg, so liquid would not drain")

    return violations
