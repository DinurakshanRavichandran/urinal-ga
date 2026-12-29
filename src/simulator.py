"""
simulator.py - find where the stream first meets a surface.

The world (side view) is made of straight-line "surfaces":
    - the urinal profile                     -> stream is CAUGHT
    - the front face, from the lip to floor  -> stream is MISSED
    - the wall below the profile's end       -> stream is MISSED
    - the wall above the profile's end       -> stream is MISSED
    - the floor                              -> stream is MISSED

The stream is also a chain of short straight lines (from stream.py). We walk
along the stream from the body and stop at the first surface it crosses
(a quick "box test" first skips pairs that cannot cross; see first_crossing).
If it is caught, we also report the impinging angle: the angle between the
stream and the surface, where 90 degrees means it hits head-on and small
angles mean it glances along the surface (little splash).
"""

import math

import numpy as np

import config


def make_surface(x1_m, z1_m, x2_m, z2_m, kind):
    """
    Make one straight surface.

    Inputs:
        x1_m, z1_m - start point, in metres (distance from wall, height).
        x2_m, z2_m - end point, in metres.
        kind       - text label: "urinal", "front_face", "wall_below",
                     "wall_above" or "floor".

    Output:
        a dictionary holding the two end points and the kind.
    """
    surface = {"x1_m": x1_m, "z1_m": z1_m, "x2_m": x2_m, "z2_m": z2_m, "kind": kind}
    return surface


def build_surfaces(profile_x_m, profile_z_m):
    """
    Turn a urinal profile into the list of surfaces the stream can hit.

    Inputs:
        profile_x_m - array of profile distances from the wall, in metres
                      (point 0 is the lip, the last point is on the wall).
                      The profile may go up (bowl) or down (Cornucopia)
                      from the lip to the wall.
        profile_z_m - array of profile heights above the floor, in metres.

    Output:
        list of surface dictionaries (see make_surface).
    """
    surfaces = []

    # One surface for each pair of neighbouring profile points.
    # These are the inside of the urinal, so hitting them means "caught".
    for index in range(len(profile_x_m) - 1):
        surface = make_surface(profile_x_m[index], profile_z_m[index],
                               profile_x_m[index + 1], profile_z_m[index + 1],
                               "urinal")
        surfaces.append(surface)

    # Read the lip (first point) and the end on the wall (last point).
    lip_x_m = profile_x_m[0]
    lip_z_m = profile_z_m[0]
    end_z_m = profile_z_m[len(profile_z_m) - 1]

    # The front face of the urinal, straight down from the lip to the floor.
    # A stream that falls short of the lip lands here (or on the floor).
    surfaces.append(make_surface(lip_x_m, lip_z_m, lip_x_m, 0.0, "front_face"))

    # The wall below the urinal, from the floor up to the lower of the lip
    # and the profile's end. Stopping there means this surface never lies
    # on top of the profile itself (e.g. a profile that runs up the wall).
    wall_below_top_m = end_z_m
    if lip_z_m < end_z_m:
        wall_below_top_m = lip_z_m
    surfaces.append(make_surface(0.0, 0.0, 0.0, wall_below_top_m, "wall_below"))

    # The wall above that point, up to the top of the scene. A stream that
    # flies over the urinal lands here.
    surfaces.append(make_surface(0.0, end_z_m, 0.0, config.WALL_TOP_HEIGHT_M, "wall_above"))

    # The floor, from the wall out into the room.
    surfaces.append(make_surface(0.0, 0.0, config.FLOOR_LENGTH_M, 0.0, "floor"))

    return surfaces


def segment_intersection(ax_m, az_m, bx_m, bz_m, surface):
    """
    Check whether the stream piece A->B crosses one surface.

    Method: write the stream piece as A + s*(B - A) and the surface as
    C + u*(D - C). Where they cross, both give the same point; solving the
    two equations (x and z) gives s and u. They cross only if both s and u
    are between 0 and 1.

    Inputs:
        ax_m, az_m - start of the stream piece, in metres.
        bx_m, bz_m - end of the stream piece, in metres.
        surface    - a surface dictionary.

    Output:
        s, the fraction (0 to 1) along the stream piece where it crosses,
        or None if it does not cross.
    """
    # Direction of the stream piece (r) and of the surface (d).
    rx_m = bx_m - ax_m
    rz_m = bz_m - az_m
    dx_m = surface["x2_m"] - surface["x1_m"]
    dz_m = surface["z2_m"] - surface["z1_m"]

    # The "cross product" of the two directions. If it is zero the two
    # lines are parallel (or the surface has no length) and never cross.
    denominator = rx_m * dz_m - rz_m * dx_m
    if abs(denominator) < 1e-15:
        return None

    # Vector from the start of the stream piece to the start of the surface.
    qx_m = surface["x1_m"] - ax_m
    qz_m = surface["z1_m"] - az_m

    # Solve for s (along the stream) and u (along the surface).
    s = (qx_m * dz_m - qz_m * dx_m) / denominator
    u = (qx_m * rz_m - qz_m * rx_m) / denominator

    # Only a real crossing if the point is inside both pieces.
    if s < 0.0 or s > 1.0:
        return None
    if u < 0.0 or u > 1.0:
        return None
    return s


def impinging_angle_deg(stream_dx_m, stream_dz_m, surface):
    """
    Angle between the stream direction and a surface, in degrees.

    Inputs:
        stream_dx_m, stream_dz_m - direction of the stream where it hits.
        surface                  - the surface dictionary it hits.

    Output:
        angle in degrees, from 0 (stream runs along the surface) to
        90 (stream hits the surface head-on).
    """
    surface_dx_m = surface["x2_m"] - surface["x1_m"]
    surface_dz_m = surface["z2_m"] - surface["z1_m"]

    # Dot product and lengths of the two directions.
    dot = stream_dx_m * surface_dx_m + stream_dz_m * surface_dz_m
    stream_length = math.sqrt(stream_dx_m * stream_dx_m + stream_dz_m * stream_dz_m)
    surface_length = math.sqrt(surface_dx_m * surface_dx_m + surface_dz_m * surface_dz_m)

    # cos(angle) = |dot| / (lengths). We use the absolute value because we
    # want the angle between two lines (0 to 90), not between two arrows.
    # min(..., 1.0) protects acos from tiny rounding errors above 1.
    cos_angle = abs(dot) / (stream_length * surface_length)
    cos_angle = min(cos_angle, 1.0)
    angle_deg = math.degrees(math.acos(cos_angle))
    return angle_deg


def surface_boxes(surfaces):
    """
    The box around every surface: its smallest and largest x and z.

    The surfaces of a design never change, so a caller that tests many
    streams on one design (the aim search) works the boxes out once with this
    function and passes them to first_crossing().

    Input:
        surfaces - list of surface dictionaries (build_surfaces).
    Outputs:
        x_min_m, x_max_m, z_min_m, z_max_m - numpy arrays, one value per surface, in metres.
    """
    x_min_list_m = []
    x_max_list_m = []
    z_min_list_m = []
    z_max_list_m = []
    for surface in surfaces:
        x_min_list_m.append(min(surface["x1_m"], surface["x2_m"]))
        x_max_list_m.append(max(surface["x1_m"], surface["x2_m"]))
        z_min_list_m.append(min(surface["z1_m"], surface["z2_m"]))
        z_max_list_m.append(max(surface["z1_m"], surface["z2_m"]))
    return (np.array(x_min_list_m), np.array(x_max_list_m),
            np.array(z_min_list_m), np.array(z_max_list_m))


def first_crossing(stream_x_m, stream_z_m, surfaces, boxes=None):
    """
    Find the first place where the stream crosses any surface.

    The plain way is to test every stream piece against every surface with
    segment_intersection(). That is exact but slow: a stream has about 800
    pieces and a profile up to about 700 surfaces, so about half a million
    tests per stream.

    So we first do a cheap "box test". Put a box around each stream piece
    and around each surface (smallest and largest x, smallest and largest z).
    Two straight pieces can only cross if their boxes overlap. numpy does
    this box test for every pair at once. Only the few pairs whose boxes
    overlap are then checked exactly with segment_intersection(). The answer
    is the same as the plain way (a test in tests/test_simulator.py checks this).

    Inputs:
        stream_x_m, stream_z_m - stream points, in metres.
        surfaces               - list of surface dictionaries (build_surfaces).
        boxes                  - the surfaces' boxes from surface_boxes(), or
                                 None to work them out here.

    Outputs:
        best_index   - index of the stream piece where the first crossing
                       happens (the piece from point best_index to best_index + 1),
                       or None if the stream crosses nothing.
        best_s       - fraction (0 to 1) along that piece where it crosses, or None.
        best_surface - the surface dictionary crossed, or None.
    """
    # Tiny margin added to the boxes, in metres, so that rounding errors
    # can never throw away a pair that really touches.
    margin_m = 1e-9

    # Box around each stream piece. Piece i goes from point i to point i + 1.
    start_x_m = stream_x_m[0:len(stream_x_m) - 1]
    end_x_m = stream_x_m[1:len(stream_x_m)]
    start_z_m = stream_z_m[0:len(stream_z_m) - 1]
    end_z_m = stream_z_m[1:len(stream_z_m)]
    piece_x_min_m = np.minimum(start_x_m, end_x_m) - margin_m
    piece_x_max_m = np.maximum(start_x_m, end_x_m) + margin_m
    piece_z_min_m = np.minimum(start_z_m, end_z_m) - margin_m
    piece_z_max_m = np.maximum(start_z_m, end_z_m) + margin_m

    # Box around each surface (worked out here unless the caller gave them).
    if boxes is None:
        boxes = surface_boxes(surfaces)
    surface_x_min_m, surface_x_max_m, surface_z_min_m, surface_z_max_m = boxes

    # Turn the piece arrays into columns. numpy then compares every piece
    # (one row each) with every surface (one column each), giving a table
    # of True/False: True where the two boxes overlap.
    number_of_pieces = len(piece_x_min_m)
    piece_x_min_m = piece_x_min_m.reshape(number_of_pieces, 1)
    piece_x_max_m = piece_x_max_m.reshape(number_of_pieces, 1)
    piece_z_min_m = piece_z_min_m.reshape(number_of_pieces, 1)
    piece_z_max_m = piece_z_max_m.reshape(number_of_pieces, 1)
    x_overlap = (piece_x_min_m <= surface_x_max_m) & (piece_x_max_m >= surface_x_min_m)
    z_overlap = (piece_z_min_m <= surface_z_max_m) & (piece_z_max_m >= surface_z_min_m)
    boxes_overlap = x_overlap & z_overlap

    # Row and column of every True in the table. numpy lists them row by row,
    # so they come in stream order (earliest piece first), and within a row
    # in the same order as the surfaces list.
    candidate_pieces, candidate_surfaces = np.nonzero(boxes_overlap)

    # Check the candidates exactly, in stream order.
    best_index = None
    best_s = None
    best_surface = None
    for candidate in range(len(candidate_pieces)):
        index = int(candidate_pieces[candidate])

        # Once a crossing is found on one piece, later pieces cannot be
        # reached first, so stop looking.
        if best_index is not None and index > best_index:
            break

        surface = surfaces[int(candidate_surfaces[candidate])]
        s = segment_intersection(stream_x_m[index], stream_z_m[index],
                                 stream_x_m[index + 1], stream_z_m[index + 1], surface)
        if s is not None:
            if best_s is None or s < best_s:
                best_index = index
                best_s = s
                best_surface = surface

    return best_index, best_s, best_surface


def urinal_front_m(profile_x_m):
    """
    How far the front of the urinal is from the wall: the largest distance
    from the wall of any point on the profile. For our designs this is the lip.

    Users stand a distance from this front edge, not from the wall, because
    real users stand relative to the urinal in front of them.

    Input:
        profile_x_m - numpy array of the profile's distances from the wall, in metres.
    Output:
        distance of the front edge from the wall, in metres.
    """
    front_m = 0.0
    for x_m in profile_x_m:
        if x_m > front_m:
            front_m = float(x_m)
    return front_m


def simulate(stream_x_m, stream_z_m, profile_x_m, profile_z_m):
    """
    Find where the stream first meets the urinal, the wall or the floor.

    Inputs:
        stream_x_m, stream_z_m   - stream points from stream.stream_trajectory(), metres.
        profile_x_m, profile_z_m - urinal profile from geometry.build_profile(), metres.

    Output:
        a dictionary with:
            "result"      - "caught" or "missed"
            "angle_deg"   - impinging angle in degrees if caught, else None
            "splash_free" - True if caught at or below the critical angle,
                            False if caught above it, None if missed
            "hit_surface" - kind of surface hit ("urinal", "floor", ...),
                            or "none" if nothing was hit
            "hit_x_m", "hit_z_m" - where it hit, in metres (None if nothing hit)
            "hit_index"   - index of the last stream point before the hit
                            (useful for drawing the stream only up to the hit)
    """
    surfaces = build_surfaces(profile_x_m, profile_z_m)

    # Find the first crossing. If one stream piece crosses more than one
    # surface (e.g. near a corner), keep the crossing closest to the start
    # of the piece, because the stream reaches that one first.
    best_index, best_s, best_surface = first_crossing(stream_x_m, stream_z_m, surfaces)

    if best_surface is not None:
        index = best_index
        ax_m = stream_x_m[index]
        az_m = stream_z_m[index]
        bx_m = stream_x_m[index + 1]
        bz_m = stream_z_m[index + 1]

        # Work out the hit point on the stream piece.
        hit_x_m = ax_m + best_s * (bx_m - ax_m)
        hit_z_m = az_m + best_s * (bz_m - az_m)

        # Hitting the urinal is a catch: also report the angle.
        if best_surface["kind"] == "urinal":
            angle_deg = impinging_angle_deg(bx_m - ax_m, bz_m - az_m, best_surface)
            splash_free = angle_deg <= config.CRITICAL_ANGLE_DEG
            return {"result": "caught", "angle_deg": angle_deg, "splash_free": splash_free,
                    "hit_surface": "urinal", "hit_x_m": hit_x_m, "hit_z_m": hit_z_m,
                    "hit_index": index}

        # Anything else (wall, floor, front face) is a miss.
        return {"result": "missed", "angle_deg": None, "splash_free": None,
                "hit_surface": best_surface["kind"], "hit_x_m": hit_x_m, "hit_z_m": hit_z_m,
                "hit_index": index}

    # The stream ended without touching anything (should not normally happen).
    return {"result": "missed", "angle_deg": None, "splash_free": None,
            "hit_surface": "none", "hit_x_m": None, "hit_z_m": None,
            "hit_index": len(stream_x_m) - 1}
