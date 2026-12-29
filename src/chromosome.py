"""
chromosome.py - the GA chromosome: a urinal design as a list of 7 numbers.

This is a real-coded GA: each gene is a real number between a lower and an
upper bound (config.GENE_LOWER_BOUNDS and config.GENE_UPPER_BOUNDS).

What each gene changes in the shape (side view):

    gene 0  lip_height_mm      Height of the front rim above the floor.
                               Raises or lowers the bottom of the urinal. A
                               low lip suits shorter users and can catch slow
                               streams that would fall short of a higher lip.
    gene 1  lip_projection_mm  How far the front rim sticks out from the wall.
                               Makes the urinal deeper or shallower. It also
                               scales genes 3 to 6.
    gene 2  top_height_mm      Height where the urinal meets the wall, above
                               the floor. Makes the urinal taller or shorter;
                               a tall top catches fast streams that would
                               otherwise fly over onto the wall.
    genes 3-6  wall_offset_1   How far the inner wall sits out from the back
       ...     wall_offset_4   wall at 4 evenly spaced heights between the lip
                               and the top, as a fraction of the lip
                               projection (0 = on the back wall, 1 = as far
                               out as the lip). Together they set the curve
                               of the surface: e.g. falling fractions give a
                               surface that leans back, like a bowl; equal
                               fractions make the middle of the surface vertical.

The control points are therefore:
    the lip:          (lip_projection, lip_height)
    4 wall points:    (fraction_i * lip_projection, lip_height + i * step), i = 1..4
    the top:          (0, top_height), on the back wall
where step = (top_height - lip_height) / 5. A smooth curve is drawn through
them by geometry.build_profile().

The inner wall can never stick out past the lip. The wall offsets are
fractions of at most 1, so every control point is at or behind the lip. But a
smooth spline can still bulge a little past its points, so decode_chromosome()
also limits every point of the curve to at most lip_projection from the wall.
The "no bulge past the lip" rule is therefore built into the encoding: every
chromosome decodes to a profile whose furthest point from the wall is its lip,
and no design has to be rejected for it (see docs/DECISIONS.md, D19).
"""

import config
from src import geometry


def gene_value(genes, gene_name):
    """
    Read one gene from a chromosome by its name.

    Inputs:
        genes     - list of 7 numbers, in the order of config.GENE_NAMES.
        gene_name - one of config.GENE_NAMES, e.g. "lip_height_mm".
    Output:
        the value of that gene.
    """
    gene_index = config.GENE_NAMES.index(gene_name)
    return genes[gene_index]


def decode_chromosome(genes):
    """
    Turn a chromosome into a smooth urinal profile.

    Inputs:
        genes - list of 7 numbers, in the order of config.GENE_NAMES
                (heights and projection in mm, wall offsets as fractions 0 to 1).

    Outputs:
        profile_x_m - numpy array (PROFILE_SAMPLES values) of distances from the wall, in metres.
        profile_z_m - numpy array (PROFILE_SAMPLES values) of heights above the floor, in metres.
        Point 0 is the lip; the last point is on the wall at the top.
        No point is further from the wall than the lip (lip_projection).
    """
    # Read the three size genes and convert millimetres to metres.
    lip_height_m = gene_value(genes, "lip_height_mm") * config.MM_TO_M
    lip_projection_m = gene_value(genes, "lip_projection_mm") * config.MM_TO_M
    top_height_m = gene_value(genes, "top_height_mm") * config.MM_TO_M

    # Control offsets: the lip itself, then the 4 wall offsets turned from
    # fractions of the lip projection into metres.
    control_offsets_m = [lip_projection_m]
    for wall_number in range(1, 5):
        fraction = gene_value(genes, "wall_offset_" + str(wall_number))
        control_offsets_m.append(fraction * lip_projection_m)

    # The existing smooth-curve code places these 5 offsets at evenly spaced
    # heights from the lip upwards, adds the top point on the wall, and
    # samples a cubic spline through them.
    profile_x_m, profile_z_m = geometry.build_profile(control_offsets_m, lip_height_m, top_height_m)

    # The spline can bulge out past the lip between its points, even though
    # no control point is past the lip. Pull any such point back to the lip's
    # distance from the wall, so the inner wall never sticks out past the lip.
    # (The same idea as build_profile() pulling points back to the wall.)
    # Where this happens, that short part of the surface becomes vertical.
    for index in range(len(profile_x_m)):
        if profile_x_m[index] > lip_projection_m:
            profile_x_m[index] = lip_projection_m

    return profile_x_m, profile_z_m
