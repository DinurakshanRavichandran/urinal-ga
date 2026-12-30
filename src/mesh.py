"""
mesh.py - turn a 2D side profile into a closed 3D solid, for display and STL.

The simulation is 2D. This module only makes a picture and a printable model
of a profile; nothing here feeds back into any score.

How the solid is built:
    - The user stands in front (+x) and above, so the surface the streams
      hit faces that way. The solid lies on the other side: its "back".
    - At every profile point we draw one cross-section, in the plane made by
      the width direction (y) and the profile's back normal (the direction
      at right angles to the profile, pointing away from the user).
    - Each cross-section is a rectangle: as wide as the solid, and as deep
      as the distance along the back normal to the wall (x = 0). Where the
      back normal does not reach the wall (a surface that faces upwards,
      like the Cornucopia's slope), it is a plate of fixed thickness.
    - The two front corners of that rectangle are rounded, so the sides of
      the solid curve smoothly into the front surface. The middle of the
      front is flat and follows the 2D profile exactly.
    - Neighbouring cross-sections are joined with triangles, and the first
      and last cross-sections are closed with flat caps. The result is a
      closed (watertight) surface.

All lengths are in metres unless the name says otherwise.
"""

import numpy as np

# The thinnest a cross-section may be, in metres. Where the profile meets the
# wall its depth would be 0 and the section would shrink to a line, leaving
# a hole in the STL. [NUMERICAL] our choice: 1 mm, too small to see.
MIN_SECTION_DEPTH_M = 0.001


def rounded_section(depth_m, half_width_m, corner_radius_m, points_per_part):
    """
    One cross-section in its own flat frame: a rectangle, front corners rounded.

    The first coordinate runs from the back (0) to the front (depth); the
    second runs across the width. The points go round the outline from the
    back left corner (0, -half width), along the left side, round the left
    front corner, across the front, round the right front corner and back
    along the right side to (0, +half width). The back edge closes the loop.

    Inputs:
        depth_m          - distance from the back to the front, in metres.
        half_width_m     - half the width of the solid, in metres.
        corner_radius_m  - radius of the rounded front corners, in metres;
                           made smaller if the section is too shallow.
        points_per_part  - number of points on each of the five parts
                           (left side, left corner, front, right corner,
                           right side).
    Outputs:
        section_x_m, section_y_m - numpy arrays of the outline points
        (back-to-front, across), in metres; 5 * points_per_part + 1 each.
    """
    # A shallow section cannot hold the full corner radius.
    radius_m = min(corner_radius_m, depth_m, half_width_m)

    section_x_m = []
    section_y_m = []
    for part in range(5):
        for step in range(points_per_part):
            fraction = step / points_per_part
            if part == 0:
                # Left side: from the wall forward to where the corner starts.
                x_m = fraction * (depth_m - radius_m)
                y_m = -half_width_m
            elif part == 1:
                # Left front corner: a quarter circle.
                angle_rad = -np.pi / 2.0 + fraction * np.pi / 2.0
                x_m = depth_m - radius_m + radius_m * np.cos(angle_rad)
                y_m = -half_width_m + radius_m + radius_m * np.sin(angle_rad)
            elif part == 2:
                # Front: flat, at the profile's distance from the wall.
                x_m = depth_m
                y_m = -half_width_m + radius_m + fraction * 2.0 * (half_width_m - radius_m)
            elif part == 3:
                # Right front corner: a quarter circle.
                angle_rad = fraction * np.pi / 2.0
                x_m = depth_m - radius_m + radius_m * np.cos(angle_rad)
                y_m = half_width_m - radius_m + radius_m * np.sin(angle_rad)
            else:
                # Right side: from the corner back to the wall.
                x_m = (depth_m - radius_m) * (1.0 - fraction)
                y_m = half_width_m
            section_x_m.append(x_m)
            section_y_m.append(y_m)

    # The last point, back right corner on the wall.
    section_x_m.append(0.0)
    section_y_m.append(half_width_m)
    return np.array(section_x_m), np.array(section_y_m)


def back_normals(profile_x_m, profile_z_m):
    """
    The unit normal at each profile point that points away from the user.

    The normal is the profile's direction turned by 90 degrees. Of the two
    ways to turn it, we keep the one that, added over all points, points
    away from the front-and-above direction (1, 1) the streams come from.
    The same turn is used at every point, so the back side never swaps.

    Inputs:
        profile_x_m, profile_z_m - the side profile, in metres.
    Outputs:
        normal_x, normal_z - numpy arrays, the normal's x and z parts.
    """
    tangent_x = np.gradient(profile_x_m)
    tangent_z = np.gradient(profile_z_m)
    lengths = np.sqrt(tangent_x ** 2 + tangent_z ** 2)
    normal_x = tangent_z / lengths
    normal_z = -tangent_x / lengths

    # Does this turn point towards the user overall? If so, use the other one.
    towards_user = np.sum(normal_x + normal_z)
    if towards_user > 0.0:
        normal_x = -normal_x
        normal_z = -normal_z
    return normal_x, normal_z


def profile_solid(profile_x_m, profile_z_m, width_m, corner_radius_m, points_per_part,
                  plate_thickness_m):
    """
    A closed triangle mesh of the profile, made solid with rounded front edges.

    Inputs:
        profile_x_m, profile_z_m - the side profile, in metres.
        width_m           - the full width of the solid, in metres.
        corner_radius_m   - radius of the rounded front corners, in metres.
        points_per_part   - points on each part of a cross-section (see
                            rounded_section).
        plate_thickness_m - depth of a cross-section whose back normal does
                            not reach the wall, in metres.
    Outputs:
        vertices_m - numpy array (number of vertices, 3) of x, y, z, in metres.
        faces      - numpy array (number of triangles, 3) of vertex numbers.
                     Every triangle is wound so its normal points outwards.
    """
    number_of_slices = len(profile_x_m)
    half_width_m = width_m / 2.0
    normal_x, normal_z = back_normals(profile_x_m, profile_z_m)

    # Vertices: one cross-section per profile point, in order. A section
    # point at distance "along" from the back lies (depth - along) behind
    # the profile point, in the direction of the back normal.
    vertex_list = []
    section_depths_m = []
    points_per_section = 0
    for slice_number in range(number_of_slices):
        front_x_m = profile_x_m[slice_number]
        front_z_m = profile_z_m[slice_number]

        # Depth: to the wall if the back normal points at it (within 60
        # degrees of straight at the wall), else a plate.
        if normal_x[slice_number] < -0.5:
            depth_m = front_x_m / -normal_x[slice_number]
        else:
            depth_m = plate_thickness_m
        depth_m = max(depth_m, MIN_SECTION_DEPTH_M)
        section_depths_m.append(depth_m)

        section_along_m, section_y_m = rounded_section(depth_m, half_width_m,
                                                       corner_radius_m, points_per_part)
        points_per_section = len(section_along_m)
        for point in range(points_per_section):
            behind_m = depth_m - section_along_m[point]
            vertex_list.append([front_x_m + behind_m * normal_x[slice_number],
                                section_y_m[point],
                                front_z_m + behind_m * normal_z[slice_number]])

    # Two extra vertices: the centres of the first and last caps, half way
    # between the front and the back of those sections.
    first_centre = len(vertex_list)
    half_depth_m = section_depths_m[0] / 2.0
    vertex_list.append([profile_x_m[0] + half_depth_m * normal_x[0], 0.0,
                        profile_z_m[0] + half_depth_m * normal_z[0]])
    last_centre = len(vertex_list)
    half_depth_m = section_depths_m[-1] / 2.0
    vertex_list.append([profile_x_m[-1] + half_depth_m * normal_x[-1], 0.0,
                        profile_z_m[-1] + half_depth_m * normal_z[-1]])

    # Sides: join each cross-section to the next with two triangles per gap.
    # The outline is a closed loop: the last point joins back to the first,
    # which makes the flat back face against the wall.
    face_list = []
    for slice_number in range(number_of_slices - 1):
        this_start = slice_number * points_per_section
        next_start = (slice_number + 1) * points_per_section
        for point in range(points_per_section):
            next_point = (point + 1) % points_per_section
            a = this_start + point
            b = this_start + next_point
            c = next_start + next_point
            d = next_start + point
            face_list.append([a, b, c])
            face_list.append([a, c, d])

    # Caps: a fan of triangles from the centre to the outline. The first cap
    # is wound the opposite way to the last, so both face outwards.
    last_start = (number_of_slices - 1) * points_per_section
    for point in range(points_per_section):
        next_point = (point + 1) % points_per_section
        face_list.append([first_centre, next_point, point])
        face_list.append([last_centre, last_start + point, last_start + next_point])

    vertices_m = np.array(vertex_list)
    faces = np.array(face_list)

    # If the volume comes out negative, every normal points inwards: flip all.
    if signed_volume_m3(vertices_m, faces) < 0.0:
        flipped = faces.copy()
        flipped[:, 1] = faces[:, 2]
        flipped[:, 2] = faces[:, 1]
        faces = flipped
    return vertices_m, faces


def signed_volume_m3(vertices_m, faces):
    """
    The volume enclosed by a closed mesh; positive if the normals point outwards.

    Each triangle and the origin make a small cone (tetrahedron); adding up
    their signed volumes gives the enclosed volume.

    Inputs:
        vertices_m - numpy array (vertices, 3), in metres.
        faces      - numpy array (triangles, 3) of vertex numbers.
    Output: the volume, in cubic metres.
    """
    first = vertices_m[faces[:, 0]]
    second = vertices_m[faces[:, 1]]
    third = vertices_m[faces[:, 2]]
    tetra_volumes = np.einsum("ij,ij->i", first, np.cross(second, third)) / 6.0
    return float(np.sum(tetra_volumes))


def face_normals(vertices_m, faces):
    """
    The unit outward normal of each triangle.

    Inputs:
        vertices_m - numpy array (vertices, 3), in metres.
        faces      - numpy array (triangles, 3) of vertex numbers.
    Outputs:
        normals - numpy array (triangles, 3) of unit vectors; zero for a
                  triangle with no area.
        areas_m2 - numpy array (triangles,) of triangle areas, in square metres.
    """
    first = vertices_m[faces[:, 0]]
    second = vertices_m[faces[:, 1]]
    third = vertices_m[faces[:, 2]]
    crosses = np.cross(second - first, third - first)
    lengths = np.linalg.norm(crosses, axis=1)
    areas_m2 = lengths / 2.0
    normals = np.zeros_like(crosses)
    for triangle in range(len(faces)):
        if lengths[triangle] > 0.0:
            normals[triangle] = crosses[triangle] / lengths[triangle]
    return normals, areas_m2


def save_stl(vertices_m, faces, path):
    """
    Save the mesh as a binary STL file, in millimetres, without zero-area triangles.

    Inputs:
        vertices_m - numpy array (vertices, 3), in metres.
        faces      - numpy array (triangles, 3) of vertex numbers.
        path       - where to write the file.
    Output: none (writes the file).
    """
    # Imported here so the rest of the module works without numpy-stl.
    from stl import mesh as stl_mesh

    # Leave out triangles with no area (where a section shrinks to a line,
    # e.g. where the profile meets the wall); slicing programs dislike them.
    normals, areas_m2 = face_normals(vertices_m, faces)
    kept_faces = []
    for triangle in range(len(faces)):
        if areas_m2[triangle] > 1e-12:
            kept_faces.append(faces[triangle])

    vertices_mm = vertices_m * 1000.0
    model = stl_mesh.Mesh(np.zeros(len(kept_faces), dtype=stl_mesh.Mesh.dtype))
    for triangle in range(len(kept_faces)):
        for corner in range(3):
            model.vectors[triangle][corner] = vertices_mm[kept_faces[triangle][corner]]
    model.update_normals()
    model.save(path)


def save_profile_csv(profile_x_m, profile_z_m, path):
    """
    Save a side profile as a CSV file with columns x_mm and z_mm.

    Inputs:
        profile_x_m, profile_z_m - the side profile, in metres.
        path - where to write the file.
    Output: none (writes the file).
    """
    with open(path, "w") as csv_file:
        csv_file.write("x_mm,z_mm\n")
        for point in range(len(profile_x_m)):
            csv_file.write(str(round(profile_x_m[point] * 1000.0, 4)) + ","
                           + str(round(profile_z_m[point] * 1000.0, 4)) + "\n")
