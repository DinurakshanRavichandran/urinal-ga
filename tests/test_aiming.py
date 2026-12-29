"""
test_aiming.py - checks for how the crowd's users aim (src/aiming.py).

Run from the project folder with:
    python -m tests.test_aiming

Each test is a plain function that uses "assert". If an assert is false,
Python stops with an AssertionError and the test has failed.
"""

import math

import config
from src import aiming
from src import chromosome
from src import evaluate
from src import simulator
from src import stream
from src import users

# A design whose profile is a straight slope from the lip (0.25, 0.30) to the
# wall at (0, 0.90), so its middle is easy to work out by hand.
SLOPE_GENES = [300.0, 250.0, 900.0, 0.8, 0.6, 0.4, 0.2]


def test_target_is_middle_of_straight_slope():
    """Halfway along the slope from (0.25, 0.30) to (0, 0.90) is (0.125, 0.60)."""
    profile_x_m, profile_z_m = chromosome.decode_chromosome(SLOPE_GENES)
    target_x_m, target_z_m = aiming.aim_target_point(profile_x_m, profile_z_m)
    assert abs(target_x_m - 0.125) < 1e-6
    assert abs(target_z_m - 0.60) < 1e-6


def test_aimed_stream_lands_near_target():
    """A fast stream, aimed by the search, lands within 2 cm of the target."""
    profile_x_m, profile_z_m = chromosome.decode_chromosome(SLOPE_GENES)
    surfaces = simulator.build_surfaces(profile_x_m, profile_z_m)
    target_x_m, target_z_m = aiming.aim_target_point(profile_x_m, profile_z_m)

    # 86.6 cm tall, 20 cm in front of the lip (0.25 m from the wall),
    # 1.9 L/min through 3 mm: about 4.5 m/s, fast enough to reach anywhere.
    distance_from_wall_cm = 25.0 + 20.0
    angle_deg = aiming.best_aim_angle_deg(86.6, distance_from_wall_cm, 1.9, 3.0,
                                          surfaces, target_x_m, target_z_m)

    # Check the landing point with the normal (fine) time step.
    user = users.make_user(86.6, distance_from_wall_cm, 1.9, angle_deg)
    stream_x_m, stream_z_m = stream.stream_trajectory(user, 3.0)
    result = simulator.simulate(stream_x_m, stream_z_m, profile_x_m, profile_z_m)
    assert result["result"] == "caught"
    assert math.hypot(result["hit_x_m"] - target_x_m, result["hit_z_m"] - target_z_m) < 0.02


def test_coarse_search_finds_same_angle_as_fine():
    """The search's coarser time step picks the same angle as the normal time step."""
    profile_x_m, profile_z_m = chromosome.decode_chromosome(SLOPE_GENES)
    surfaces = simulator.build_surfaces(profile_x_m, profile_z_m)
    target_x_m, target_z_m = aiming.aim_target_point(profile_x_m, profile_z_m)

    # (inseam height cm, distance from wall cm, peak flow L/min, outlet mm)
    cases = [(86.6, 45.0, 1.9, 3.0), (80.0, 35.0, 0.7, 5.0), (93.0, 55.0, 1.2, 4.0)]
    for case in cases:
        coarse_deg = aiming.best_aim_angle_deg(case[0], case[1], case[2], case[3],
                                               surfaces, target_x_m, target_z_m)
        fine_deg = aiming.best_aim_angle_deg(case[0], case[1], case[2], case[3],
                                             surfaces, target_x_m, target_z_m,
                                             config.TIME_STEP_S)
        assert coarse_deg == fine_deg


def test_dribble_slices_share_one_angle():
    """Every dribble slice leaves at the user's one aim angle, with less and less flow."""
    crowd_user = {"inseam_height_cm": 86.6, "standing_distance_cm": 20.0,
                  "flow_rate_l_per_min": 1.0, "outlet_diameter_mm": 5.0,
                  "aim_error_deg": 2.0}
    slices = evaluate.slice_users(crowd_user, 45.0, 12.0)
    assert len(slices) == len(config.DRIBBLE_FLOW_FRACTIONS)
    for slice_index in range(len(slices)):
        slice_user = slices[slice_index][0]
        assert slice_user["aim_angle_deg"] == 12.0
        expected_flow = 1.0 * config.DRIBBLE_FLOW_FRACTIONS[slice_index]
        assert slice_user["flow_rate_l_per_min"] == expected_flow


# Run every test when this file is run directly, and report the results.
if __name__ == "__main__":
    tests_to_run = [
        test_target_is_middle_of_straight_slope,
        test_aimed_stream_lands_near_target,
        test_coarse_search_finds_same_angle_as_fine,
        test_dribble_slices_share_one_angle,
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
