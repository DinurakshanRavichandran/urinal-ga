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
from src import geometry
from src import population
from src import sampling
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
    angle_deg = aiming.aim_by_search(86.6, distance_from_wall_cm, 1.9, 3.0,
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
        coarse_deg = aiming.aim_by_search(case[0], case[1], case[2], case[3],
                                               surfaces, target_x_m, target_z_m)
        fine_deg = aiming.aim_by_search(case[0], case[1], case[2], case[3],
                                             surfaces, target_x_m, target_z_m,
                                             config.TIME_STEP_S)
        assert coarse_deg == fine_deg


def test_formula_hits_target_by_hand():
    """Hand check: 2 m/s, target 0.30 m ahead and 0.20 m below: -15.20 degrees, and the stream passes through it."""
    # 2 m/s needs a flow of speed x outlet area: 2 x pi x 0.0025^2 m^3/s,
    # in L/min (x 1000 x 60).
    flow_l_per_min = 2.0 * math.pi * 0.0025 * 0.0025 * 1000.0 * 60.0
    angle_deg, in_reach = aiming.aim_by_formula(86.6, 50.0, flow_l_per_min, 5.0, 0.20, 0.666)
    assert in_reach
    assert abs(angle_deg - (-15.20)) < 0.01

    # The free stream at that angle passes through the target (0.20, 0.666).
    user = users.make_user(86.6, 50.0, flow_l_per_min, angle_deg)
    stream_x_m, stream_z_m = stream.stream_trajectory(user, 5.0)
    closest_m = 1.0
    for index in range(len(stream_x_m)):
        distance_m = math.hypot(stream_x_m[index] - 0.20, stream_z_m[index] - 0.666)
        if distance_m < closest_m:
            closest_m = distance_m
    assert closest_m < 0.001


def test_out_of_reach_uses_45_degrees():
    """A very slow stream cannot reach a target 0.3 m away: 45 degrees, flagged out of reach."""
    angle_deg, in_reach = aiming.aim_by_formula(86.6, 50.0, 0.4, 7.0, 0.20, 0.50)
    assert not in_reach
    assert angle_deg == config.AIM_OUT_OF_REACH_DEG


def lob_angle_deg(inseam_height_cm, distance_from_wall_cm, peak_flow_l_per_min,
                  outlet_diameter_mm, target_x_m, target_z_m):
    """
    The OTHER exact answer of the formula (the plus sign): a high lob through
    the target. Used only by the test below. Same inputs as aim_by_formula();
    the target must be in reach. Output: the angle in degrees.
    """
    speed_m_per_s = stream.exit_speed_m_per_s(peak_flow_l_per_min, outlet_diameter_mm)
    g = config.GRAVITY_M_PER_S2
    x_m = distance_from_wall_cm * config.CM_TO_M - target_x_m
    y_m = target_z_m - inseam_height_cm * config.CM_TO_M
    v2 = speed_m_per_s * speed_m_per_s
    under_root = v2 * v2 - g * (g * x_m * x_m + 2.0 * y_m * v2)
    return math.degrees(math.atan((v2 + math.sqrt(under_root)) / (g * x_m)))


def test_formula_agrees_with_search():
    """
    150 users (the first 30 of the crowd on the bowl, the crowd Cornucopia and
    3 random designs). Where the target is in reach and the flat shot lands on
    it, the 1 degree search must find the same angle within 1 degree, or the
    other exact answer (the lob) within 1 degree. Prints how many users fall
    in each group.
    """
    crowd = population.make_population(30, config.POPULATION_SEED)
    designs, number_checked = sampling.make_valid_designs(3, config.DATASET_DESIGN_SEED)
    control_offsets_m, lip_height_m, top_height_m = geometry.baseline_bowl_offsets()
    profiles = [geometry.build_profile(control_offsets_m, lip_height_m, top_height_m),
                geometry.cornucopia_profile_crowd()]
    for genes in designs:
        profiles.append(chromosome.decode_chromosome(genes))

    number_out_of_reach = 0
    number_blocked = 0
    number_clear = 0
    for profile_x_m, profile_z_m in profiles:
        surfaces = simulator.build_surfaces(profile_x_m, profile_z_m)
        target_x_m, target_z_m = aiming.aim_target_point(profile_x_m, profile_z_m)
        front_cm = simulator.urinal_front_m(profile_x_m) / config.CM_TO_M
        for user in crowd:
            distance_from_wall_cm = front_cm + user["standing_distance_cm"]
            formula_deg, in_reach = aiming.aim_by_formula(user["inseam_height_cm"], distance_from_wall_cm,
                                                          user["flow_rate_l_per_min"],
                                                          user["outlet_diameter_mm"],
                                                          target_x_m, target_z_m)
            if not in_reach:
                number_out_of_reach = number_out_of_reach + 1
                continue

            # Does the flat shot really land on the target (within 1 cm), or
            # does it hit something else first (e.g. a bulge or the lip)?
            aimed_user = users.make_user(user["inseam_height_cm"], distance_from_wall_cm,
                                         user["flow_rate_l_per_min"], formula_deg)
            stream_x_m, stream_z_m = stream.stream_trajectory(aimed_user, user["outlet_diameter_mm"])
            result = simulator.simulate(stream_x_m, stream_z_m, profile_x_m, profile_z_m)
            if math.hypot(result["hit_x_m"] - target_x_m, result["hit_z_m"] - target_z_m) > 0.01:
                number_blocked = number_blocked + 1
                continue

            number_clear = number_clear + 1
            search_deg = aiming.aim_by_search(user["inseam_height_cm"], distance_from_wall_cm,
                                              user["flow_rate_l_per_min"], user["outlet_diameter_mm"],
                                              surfaces, target_x_m, target_z_m)
            lob_deg = lob_angle_deg(user["inseam_height_cm"], distance_from_wall_cm,
                                    user["flow_rate_l_per_min"], user["outlet_diameter_mm"],
                                    target_x_m, target_z_m)
            assert abs(search_deg - formula_deg) <= 1.0 or abs(search_deg - lob_deg) <= 1.0

    print("      150 users: " + str(number_out_of_reach) + " out of reach, "
          + str(number_blocked) + " blocked before the target, " + str(number_clear) + " clear")
    assert number_out_of_reach + number_blocked + number_clear == 150


def test_hybrid_uses_search_only_where_formula_fails():
    """
    30 users on the bowl: a user aimed by the formula has his peak stream
    caught; every other user gets exactly the search's angle.
    """
    crowd = population.make_population(30, config.POPULATION_SEED)
    control_offsets_m, lip_height_m, top_height_m = geometry.baseline_bowl_offsets()
    profile_x_m, profile_z_m = geometry.build_profile(control_offsets_m, lip_height_m, top_height_m)
    surfaces = simulator.build_surfaces(profile_x_m, profile_z_m)
    target_x_m, target_z_m = aiming.aim_target_point(profile_x_m, profile_z_m)
    front_cm = simulator.urinal_front_m(profile_x_m) / config.CM_TO_M

    for user in crowd:
        distance_from_wall_cm = front_cm + user["standing_distance_cm"]
        angle_deg, method = aiming.choose_aim_angle_deg(user["inseam_height_cm"], distance_from_wall_cm,
                                                        user["flow_rate_l_per_min"],
                                                        user["outlet_diameter_mm"],
                                                        profile_x_m, profile_z_m, surfaces,
                                                        target_x_m, target_z_m)
        if method == "formula":
            aimed_user = users.make_user(user["inseam_height_cm"], distance_from_wall_cm,
                                         user["flow_rate_l_per_min"], angle_deg)
            stream_x_m, stream_z_m = stream.stream_trajectory(aimed_user, user["outlet_diameter_mm"])
            result = simulator.simulate(stream_x_m, stream_z_m, profile_x_m, profile_z_m)
            assert result["result"] == "caught"
        else:
            search_deg = aiming.aim_by_search(user["inseam_height_cm"], distance_from_wall_cm,
                                              user["flow_rate_l_per_min"], user["outlet_diameter_mm"],
                                              surfaces, target_x_m, target_z_m)
            assert angle_deg == search_deg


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
        test_formula_hits_target_by_hand,
        test_out_of_reach_uses_45_degrees,
        test_formula_agrees_with_search,
        test_hybrid_uses_search_only_where_formula_fails,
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
