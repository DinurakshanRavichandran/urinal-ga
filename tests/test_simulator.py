"""
test_simulator.py - simple checks that the simulator behaves sensibly.

Run from the project folder with:
    python -m tests.test_simulator

Each test is a plain function that uses "assert". If an assert is false,
Python stops with an AssertionError and the test has failed.
"""

import math

import config
from src import geometry
from src import simulator
from src import splash_model
from src import stream
from src import users


def test_exit_speed_matches_hand_calculation():
    """Exit speed should equal flow rate / outlet area, worked out by hand."""
    # 0.6 L/min = 0.6 / 1000 / 60 = 1e-5 m^3/s.
    # A 2 mm diameter outlet has area pi * (0.001 m)^2.
    expected_speed_m_per_s = 1e-5 / (math.pi * 0.001 * 0.001)
    speed_m_per_s = stream.exit_speed_m_per_s(0.6, 2.0)
    assert abs(speed_m_per_s - expected_speed_m_per_s) < 1e-9


def test_flat_wall_head_on_gives_about_90_degrees():
    """A fast horizontal stream hitting a flat vertical wall should hit at about 90 degrees."""
    # A "urinal" whose offsets are all 0 is just the flat wall itself,
    # from 0.4 m up to 1.2 m.
    flat_offsets_m = [0.0, 0.0, 0.0, 0.0]
    profile_x_m, profile_z_m = geometry.build_profile(flat_offsets_m, 0.4, 1.2)

    # User 10 cm from the wall, stream leaving horizontally at 80 cm.
    # A 1 mm outlet makes the stream very fast, so gravity bends it very
    # little before it reaches the wall.
    user = users.make_user(80.0, 10.0, 1.9, 0.0)
    stream_x_m, stream_z_m = stream.stream_trajectory(user, outlet_diameter_mm=1.0)

    result = simulator.simulate(stream_x_m, stream_z_m, profile_x_m, profile_z_m)
    assert result["result"] == "caught"
    assert result["angle_deg"] > 85.0


def test_45_degree_slope_gives_about_45_degrees():
    """A fast horizontal stream hitting a 45 degree slope should hit at about 45 degrees."""
    # Slope from (0.4 m out, 0.4 m high) back to the wall at (0, 0.8 m):
    # each step up of 0.1 m moves 0.1 m closer to the wall.
    slope_offsets_m = [0.4, 0.3, 0.2, 0.1]
    profile_x_m, profile_z_m = geometry.build_profile(slope_offsets_m, 0.4, 0.8)

    user = users.make_user(60.0, 60.0, 1.9, 0.0)
    stream_x_m, stream_z_m = stream.stream_trajectory(user, outlet_diameter_mm=1.0)

    result = simulator.simulate(stream_x_m, stream_z_m, profile_x_m, profile_z_m)
    assert result["result"] == "caught"
    assert abs(result["angle_deg"] - 45.0) < 2.0


def test_stream_aimed_away_misses():
    """A stream aimed away from the wall (180 degrees) should miss and land on the floor."""
    control_offsets_m, lip_height_m, top_height_m = geometry.baseline_bowl_offsets()
    profile_x_m, profile_z_m = geometry.build_profile(control_offsets_m, lip_height_m, top_height_m)

    user = users.make_user(86.6, 40.0, 0.7, 180.0)
    stream_x_m, stream_z_m = stream.stream_trajectory(user, outlet_diameter_mm=5.0)

    result = simulator.simulate(stream_x_m, stream_z_m, profile_x_m, profile_z_m)
    assert result["result"] == "missed"
    assert result["hit_surface"] == "floor"
    assert result["angle_deg"] is None


def test_stream_below_lip_misses():
    """A stream that starts below the lip and falls should miss (hits wall below or floor)."""
    flat_offsets_m = [0.3, 0.2, 0.1]
    profile_x_m, profile_z_m = geometry.build_profile(flat_offsets_m, 0.4, 1.0)

    # Exit height 20 cm is below the 40 cm lip.
    user = users.make_user(20.0, 10.0, 1.9, 0.0)
    stream_x_m, stream_z_m = stream.stream_trajectory(user, outlet_diameter_mm=1.0)

    result = simulator.simulate(stream_x_m, stream_z_m, profile_x_m, profile_z_m)
    assert result["result"] == "missed"


def test_cornucopia_hit_at_30_degrees_from_design_point():
    """Streams from the Cornucopia's design source point should hit it at 30 +/- 2 degrees."""
    profile_x_m, profile_z_m = geometry.cornucopia_profile_step1()

    # Two different stream speeds from the design source point (median
    # height, standing distance from config), both leaving horizontally.
    # Different speeds follow different parabolas and land on different
    # parts of the curve, but all should meet it at the critical angle.
    for outlet_diameter_mm in [3.0, 5.0]:
        user = users.make_user(config.CORNUCOPIA_DESIGN_HEIGHT_CM,
                               config.DESIGN_SOURCE_DISTANCE_CM, 0.7, 0.0)
        stream_x_m, stream_z_m = stream.stream_trajectory(user, outlet_diameter_mm)
        result = simulator.simulate(stream_x_m, stream_z_m, profile_x_m, profile_z_m)
        assert result["result"] == "caught"
        assert abs(result["angle_deg"] - config.CRITICAL_ANGLE_DEG) < 2.0


def test_crowd_cornucopia_hit_at_30_degrees_from_its_design_point():
    """The re-traced Cornucopia: streams from the median user, 20 cm in front of its lip, hit at 30 +/- 2 degrees."""
    profile_x_m, profile_z_m = geometry.cornucopia_profile_crowd()

    # The design point: median inseam height, the median standing distance
    # in front of the lip. Horizontal streams of two speeds that reach it:
    # from 20 cm away it only catches streams with k between about 1.5 and
    # 6 per metre (1.4 and 1.9 L/min through 5 mm give k = 3.5 and 1.9).
    distance_from_wall_cm = config.CORNUCOPIA_LIP_DISTANCE_CM + config.CORNUCOPIA_CROWD_START_DISTANCE_CM
    for flow_rate_l_per_min in [1.4, 1.9]:
        user = users.make_user(config.CORNUCOPIA_DESIGN_HEIGHT_CM, distance_from_wall_cm,
                               flow_rate_l_per_min, 0.0)
        stream_x_m, stream_z_m = stream.stream_trajectory(user, 5.0)
        result = simulator.simulate(stream_x_m, stream_z_m, profile_x_m, profile_z_m)
        assert result["result"] == "caught"
        assert abs(result["angle_deg"] - config.CRITICAL_ANGLE_DEG) < 2.0


def test_stream_stops_just_below_the_floor():
    """The stream ends at its first point below the floor, and follows z = z0 - g t^2 / 2."""
    user = users.make_user(86.6, 40.0, 0.7, 0.0)
    stream_x_m, stream_z_m = stream.stream_trajectory(user, 5.0)
    last = len(stream_z_m) - 1
    assert stream_z_m[last] < 0.0
    assert stream_z_m[last - 1] >= 0.0

    # Point 200 is at t = 0.1 s: z = 0.866 - 0.5 * 9.81 * 0.01 = 0.81695 m.
    assert abs(stream_z_m[200] - 0.81695) < 1e-9


def test_placeholder_splash_model_anchor_points():
    """The placeholder splash curve gives 1 head-on and about 0.05 at the critical angle."""
    assert abs(splash_model.placeholder_splash(90.0) - 1.0) < 1e-9
    assert abs(splash_model.placeholder_splash(config.CRITICAL_ANGLE_DEG) - 0.05) < 1e-9


def first_crossing_brute_force(stream_x_m, stream_z_m, surfaces):
    """
    The plain, slow way to find the first crossing: test every stream piece
    against every surface, in order. Used only to check the fast version.

    Inputs and outputs are the same as simulator.first_crossing().
    """
    for index in range(len(stream_x_m) - 1):
        best_s = None
        best_surface = None
        for surface in surfaces:
            s = simulator.segment_intersection(stream_x_m[index], stream_z_m[index],
                                               stream_x_m[index + 1], stream_z_m[index + 1],
                                               surface)
            if s is not None:
                if best_s is None or s < best_s:
                    best_s = s
                    best_surface = surface
        if best_surface is not None:
            return index, best_s, best_surface
    return None, None, None


def test_fast_first_crossing_matches_brute_force():
    """The box-test shortcut must find exactly the same hit as checking every pair."""
    control_offsets_m, lip_height_m, top_height_m = geometry.baseline_bowl_offsets()
    bowl_x_m, bowl_z_m = geometry.build_profile(control_offsets_m, lip_height_m, top_height_m)
    cornucopia_x_m, cornucopia_z_m = geometry.cornucopia_profile_step1()
    profiles = [(bowl_x_m, bowl_z_m), (cornucopia_x_m, cornucopia_z_m)]

    # A mix of users: caught, falling short, flying over, aimed away.
    cases = [(86.6, 0.7, 0.0), (79.6, 0.4, 0.0), (93.3, 1.9, 0.0), (86.6, 0.7, 10.0),
             (86.6, 0.7, 180.0)]
    for profile in profiles:
        surfaces = simulator.build_surfaces(profile[0], profile[1])
        for case in cases:
            user = users.make_user(case[0], config.DESIGN_SOURCE_DISTANCE_CM, case[1], case[2])
            stream_x_m, stream_z_m = stream.stream_trajectory(user, outlet_diameter_mm=5.0)
            fast = simulator.first_crossing(stream_x_m, stream_z_m, surfaces)
            slow = first_crossing_brute_force(stream_x_m, stream_z_m, surfaces)
            assert fast[0] == slow[0]
            assert fast[1] == slow[1]
            assert fast[2] is slow[2]


def test_outlet_sensitivity_cases_inside_sourced_range():
    """Every outlet diameter we run must lie inside the sourced physiological range."""
    smallest_mm = config.OUTLET_DIAMETER_RANGE_MM[0]
    largest_mm = config.OUTLET_DIAMETER_RANGE_MM[1]
    for outlet_diameter_mm in config.URETHRA_OUTLET_DIAMETERS_MM:
        assert outlet_diameter_mm >= smallest_mm
        assert outlet_diameter_mm <= largest_mm


# Run every test when this file is run directly, and report the results.
if __name__ == "__main__":
    tests_to_run = [
        test_exit_speed_matches_hand_calculation,
        test_flat_wall_head_on_gives_about_90_degrees,
        test_45_degree_slope_gives_about_45_degrees,
        test_stream_aimed_away_misses,
        test_stream_below_lip_misses,
        test_cornucopia_hit_at_30_degrees_from_design_point,
        test_crowd_cornucopia_hit_at_30_degrees_from_its_design_point,
        test_stream_stops_just_below_the_floor,
        test_placeholder_splash_model_anchor_points,
        test_fast_first_crossing_matches_brute_force,
        test_outlet_sensitivity_cases_inside_sourced_range,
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
