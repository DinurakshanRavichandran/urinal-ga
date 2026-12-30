"""
Tests for the 3D models (src/mesh.py).

They use simple made-up profiles with known answers, so they do not need any
outputs. Run from the project folder with:
    python -m tests.test_mesh
"""

import os
import tempfile

import numpy as np

from src import mesh

WIDTH_M = 0.40
RADIUS_M = 0.05
POINTS_PER_PART = 6
PLATE_M = 0.03


def straight_profile():
    """
    A vertical profile 0.1 m from the wall, from 0.2 m to 1.0 m high.

    Inputs: none.
    Outputs: profile_x_m, profile_z_m - numpy arrays, in metres.
    """
    profile_z_m = np.linspace(0.2, 1.0, 50)
    profile_x_m = np.full(50, 0.1)
    return profile_x_m, profile_z_m


def sloping_profile():
    """
    A slope facing upwards, like the Cornucopia: from (0.35, 0.6) down to the wall at (0, 0.4).

    Inputs: none.
    Outputs: profile_x_m, profile_z_m - numpy arrays, in metres.
    """
    profile_x_m = np.linspace(0.35, 0.0, 60)
    profile_z_m = np.linspace(0.6, 0.4, 60)
    return profile_x_m, profile_z_m


def edge_counts(faces):
    """
    How many times each directed edge (from one vertex to the next) is used.

    Inputs: faces - numpy array (triangles, 3) of vertex numbers.
    Output: dictionary from (start, end) to a count.
    """
    counts = {}
    for face in faces:
        for corner in range(3):
            edge = (int(face[corner]), int(face[(corner + 1) % 3]))
            counts[edge] = counts.get(edge, 0) + 1
    return counts


def wall_meeting_profile():
    """
    A profile that leans back to meet the wall at the top, like the GA designs.

    Inputs: none.
    Outputs: profile_x_m, profile_z_m - numpy arrays, in metres.
    """
    profile_z_m = np.linspace(0.2, 1.0, 50)
    profile_x_m = 0.1 * (1.0 - (profile_z_m - 0.2) / 0.8)
    return profile_x_m, profile_z_m


def welded_stl_is_closed(model):
    """
    Whether an STL is watertight once points at the same place are merged.

    Inputs: model - a numpy-stl Mesh.
    Output: True if every edge is used once in each direction.
    """
    numbers = {}
    faces = []
    for triangle in model.vectors:
        face = []
        for corner in triangle:
            key = (round(float(corner[0]), 4), round(float(corner[1]), 4), round(float(corner[2]), 4))
            if key not in numbers:
                numbers[key] = len(numbers)
            face.append(numbers[key])
        faces.append(face)
    counts = edge_counts(np.array(faces))
    for edge in counts:
        if counts[edge] != 1 or (edge[1], edge[0]) not in counts:
            return False
    return True


def test_solid_is_closed_and_consistently_wound():
    """Every edge is used once in each direction: no holes, no flipped triangles."""
    for profile_x_m, profile_z_m in [straight_profile(), sloping_profile(), wall_meeting_profile()]:
        vertices_m, faces = mesh.profile_solid(profile_x_m, profile_z_m, WIDTH_M, RADIUS_M,
                                               POINTS_PER_PART, PLATE_M)
        counts = edge_counts(faces)
        for edge in counts:
            assert counts[edge] == 1
            assert (edge[1], edge[0]) in counts


def test_straight_profile_volume():
    """A 0.1 m deep, 0.4 m wide, 0.8 m tall box, less its two rounded corners."""
    profile_x_m, profile_z_m = straight_profile()
    vertices_m, faces = mesh.profile_solid(profile_x_m, profile_z_m, WIDTH_M, RADIUS_M,
                                           200, PLATE_M)
    # Each rounded corner removes a square less a quarter circle.
    corner_area_m2 = RADIUS_M ** 2 - np.pi * RADIUS_M ** 2 / 4.0
    expected_m3 = (0.1 * WIDTH_M - 2.0 * corner_area_m2) * 0.8
    volume_m3 = mesh.signed_volume_m3(vertices_m, faces)
    assert volume_m3 > 0.0
    assert abs(volume_m3 - expected_m3) / expected_m3 < 0.001


def test_straight_profile_reaches_the_wall():
    """For a wall-facing profile the back of the solid lies on the wall, x = 0."""
    profile_x_m, profile_z_m = straight_profile()
    vertices_m, faces = mesh.profile_solid(profile_x_m, profile_z_m, WIDTH_M, RADIUS_M,
                                           POINTS_PER_PART, PLATE_M)
    assert abs(np.min(vertices_m[:, 0])) < 1e-12
    assert abs(np.max(vertices_m[:, 0]) - 0.1) < 1e-12


def test_slope_is_a_plate_below_the_surface():
    """An upward-facing slope becomes a plate of the set thickness, under the slope."""
    profile_x_m, profile_z_m = sloping_profile()
    vertices_m, faces = mesh.profile_solid(profile_x_m, profile_z_m, WIDTH_M, RADIUS_M,
                                           POINTS_PER_PART, PLATE_M)
    slope_length_m = np.sqrt(0.35 ** 2 + 0.2 ** 2)
    corner_area_m2 = PLATE_M ** 2 - np.pi * PLATE_M ** 2 / 4.0
    expected_m3 = (PLATE_M * WIDTH_M - 2.0 * corner_area_m2) * slope_length_m
    volume_m3 = mesh.signed_volume_m3(vertices_m, faces)
    assert abs(volume_m3 - expected_m3) / expected_m3 < 0.02

    # No point of the solid is above the slope's line z = 0.4 + x * 0.2 / 0.35.
    for vertex in vertices_m:
        assert vertex[2] <= 0.4 + vertex[0] * 0.2 / 0.35 + 1e-9


def test_front_follows_the_profile():
    """The middle of the front (y = 0) passes through every profile point."""
    profile_x_m, profile_z_m = sloping_profile()
    vertices_m, faces = mesh.profile_solid(profile_x_m, profile_z_m, WIDTH_M, RADIUS_M,
                                           POINTS_PER_PART, PLATE_M)
    for point in range(len(profile_x_m)):
        distances_m = np.sqrt((vertices_m[:, 0] - profile_x_m[point]) ** 2
                              + vertices_m[:, 1] ** 2
                              + (vertices_m[:, 2] - profile_z_m[point]) ** 2)
        assert np.min(distances_m) < 1e-9


def test_stl_and_csv_files():
    """The STL is watertight and in mm, even where the profile meets the wall; the CSV gives the profile back in mm."""
    from stl import mesh as stl_mesh

    profile_x_m, profile_z_m = wall_meeting_profile()
    vertices_m, faces = mesh.profile_solid(profile_x_m, profile_z_m, WIDTH_M, RADIUS_M,
                                           POINTS_PER_PART, PLATE_M)
    folder = tempfile.mkdtemp()
    stl_path = os.path.join(folder, "test.stl")
    csv_path = os.path.join(folder, "test.csv")
    mesh.save_stl(vertices_m, faces, stl_path)
    mesh.save_profile_csv(profile_x_m, profile_z_m, csv_path)

    model = stl_mesh.Mesh.from_file(stl_path)
    assert welded_stl_is_closed(model)
    assert abs(np.max(model.vectors[:, :, 2]) - 1000.0) < 1e-3

    table = np.loadtxt(csv_path, delimiter=",", skiprows=1)
    assert table.shape == (len(profile_x_m), 2)
    assert abs(table[0, 0] - 100.0) < 1e-3
    assert abs(table[-1, 0]) < 1e-3
    assert abs(table[-1, 1] - 1000.0) < 1e-3


if __name__ == "__main__":
    tests_to_run = [
        test_solid_is_closed_and_consistently_wound,
        test_straight_profile_volume,
        test_straight_profile_reaches_the_wall,
        test_slope_is_a_plate_below_the_surface,
        test_front_follows_the_profile,
        test_stl_and_csv_files,
    ]
    number_failed = 0
    for test_function in tests_to_run:
        try:
            test_function()
            print("PASS  " + test_function.__name__)
        except AssertionError:
            print("FAIL  " + test_function.__name__)
            number_failed = number_failed + 1
    print(str(len(tests_to_run) - number_failed) + " of " + str(len(tests_to_run)) + " tests passed")

    # Exit with code 1 if anything failed, so scripts and CI can notice.
    if number_failed > 0:
        raise SystemExit(1)
