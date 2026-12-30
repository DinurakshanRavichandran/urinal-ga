"""
test_step2.py - checks for the simulated crowd and the design scores.

Run from the project folder with:
    python -m tests.test_step2

Each test is a plain function that uses "assert". If an assert is false,
Python stops with an AssertionError and the test has failed.
"""

import numpy as np

import config
from src import evaluate
from src import geometry
from src import population
from src import simulator


def baseline_profiles():
    """
    The two baseline profiles used by several tests.

    Inputs: none.
    Output: list of two (profile_x_m, profile_z_m) pairs, in metres:
            the baseline bowl and the Cornucopia.
    """
    control_offsets_m, lip_height_m, top_height_m = geometry.baseline_bowl_offsets()
    bowl_x_m, bowl_z_m = geometry.build_profile(control_offsets_m, lip_height_m, top_height_m)
    cornucopia_x_m, cornucopia_z_m = geometry.cornucopia_profile_crowd()
    return [(bowl_x_m, bowl_z_m), (cornucopia_x_m, cornucopia_z_m)]


def test_same_seed_gives_same_crowd():
    """Two crowds made with the same seed must be exactly the same."""
    first_crowd = population.make_population(50, seed=7)
    second_crowd = population.make_population(50, seed=7)
    for index in range(50):
        assert first_crowd[index] == second_crowd[index]


def test_different_seed_gives_different_crowd():
    """A different seed must give a different crowd."""
    first_crowd = population.make_population(50, seed=7)
    second_crowd = population.make_population(50, seed=8)
    assert first_crowd[0]["inseam_height_cm"] != second_crowd[0]["inseam_height_cm"]


def test_crowd_values_follow_config():
    """Uniform values stay inside their ranges; inseam mean and spread match config."""
    crowd = population.make_population(config.POPULATION_SIZE, config.POPULATION_SEED)

    heights_cm = []
    for user in crowd:
        heights_cm.append(user["inseam_height_cm"])
        assert config.STANDING_DISTANCE_RANGE_CM[0] <= user["standing_distance_cm"]
        assert user["standing_distance_cm"] <= config.STANDING_DISTANCE_RANGE_CM[1]
        assert config.PEAK_FLOW_RANGE_L_PER_MIN[0] <= user["flow_rate_l_per_min"]
        assert user["flow_rate_l_per_min"] <= config.PEAK_FLOW_RANGE_L_PER_MIN[1]
        assert config.POPULATION_OUTLET_DIAMETER_RANGE_MM[0] <= user["outlet_diameter_mm"]
        assert user["outlet_diameter_mm"] <= config.POPULATION_OUTLET_DIAMETER_RANGE_MM[1]

    # With 1000 users the sample mean and spread should be close to the
    # values asked for (within 0.5 cm).
    assert abs(np.mean(heights_cm) - config.INSEAM_HEIGHT_MEAN_CM) < 0.5
    assert abs(np.std(heights_cm) - config.INSEAM_HEIGHT_SD_CM) < 0.5


def test_inseam_spread_matches_hand_calculation():
    """sd = (93.3 - 79.6) / (2 * 1.645) = 4.16 cm."""
    assert abs(config.INSEAM_HEIGHT_SD_CM - 4.164) < 0.001


def test_population_outlet_range_inside_sourced_range():
    """The crowd's outlet diameters must lie inside the sourced physiological range."""
    assert config.POPULATION_OUTLET_DIAMETER_RANGE_MM[0] >= config.OUTLET_DIAMETER_RANGE_MM[0]
    assert config.POPULATION_OUTLET_DIAMETER_RANGE_MM[1] <= config.OUTLET_DIAMETER_RANGE_MM[1]
    # The wide sensitivity case must also stay inside the sourced range.
    assert config.SENSITIVITY_WIDE_OUTLET_DIAMETER_RANGE_MM[0] >= config.OUTLET_DIAMETER_RANGE_MM[0]
    assert config.SENSITIVITY_WIDE_OUTLET_DIAMETER_RANGE_MM[1] <= config.OUTLET_DIAMETER_RANGE_MM[1]


def test_crowd_flow_range_inside_paper_flow_rates():
    """The crowd's peak flows lie between the paper's lowest and highest tested rates."""
    assert config.PEAK_FLOW_RANGE_L_PER_MIN[0] >= min(config.FLOW_RATES_L_PER_MIN)
    assert config.PEAK_FLOW_RANGE_L_PER_MIN[1] <= max(config.FLOW_RATES_L_PER_MIN)
    assert config.PEAK_FLOW_RANGE_L_PER_MIN[0] < config.PEAK_FLOW_RANGE_L_PER_MIN[1]


def test_dribble_settings_are_consistent():
    """One volume share per flow fraction, and the shares add up to 1."""
    assert len(config.DRIBBLE_FLOW_FRACTIONS) == len(config.DRIBBLE_VOLUME_SHARES)
    total_share = 0.0
    for share in config.DRIBBLE_VOLUME_SHARES:
        total_share = total_share + share
    assert abs(total_share - 1.0) < 1e-9


def test_scores_are_between_0_and_1():
    """Both scores must lie between 0 and 1 for both baseline designs."""
    crowd = population.make_population(40, seed=1)
    for profile in baseline_profiles():
        scores = evaluate.evaluate_design(profile[0], profile[1], crowd)
        assert 0.0 <= scores["splash_fraction"] <= 1.0
        assert 0.0 <= scores["miss_fraction"] <= 1.0
        assert scores["number_of_streams"] == 40 * len(config.DRIBBLE_FLOW_FRACTIONS)


def test_same_seed_gives_same_scores():
    """Scoring a design twice on crowds with the same seed gives exactly the same scores."""
    profile = baseline_profiles()[0]
    first_scores = evaluate.evaluate_design(profile[0], profile[1],
                                            population.make_population(40, seed=3))
    second_scores = evaluate.evaluate_design(profile[0], profile[1],
                                             population.make_population(40, seed=3))
    assert first_scores["splash_fraction"] == second_scores["splash_fraction"]
    assert first_scores["miss_fraction"] == second_scores["miss_fraction"]
    assert first_scores["angles_deg"] == second_scores["angles_deg"]


def test_design_that_catches_nothing_misses_everything():
    """A urinal far above everyone catches nothing: miss_fraction 1, splash_fraction 0."""
    # Lip at 2.0 m, more than a metre above the users' streams, which start
    # at inseam height (about 0.87 m on average).
    high_offsets_m = [0.3, 0.2, 0.1]
    profile_x_m, profile_z_m = geometry.build_profile(high_offsets_m, 2.0, 2.4)
    crowd = population.make_population(40, seed=1)
    scores = evaluate.evaluate_design(profile_x_m, profile_z_m, crowd)
    assert scores["miss_fraction"] == 1.0
    assert scores["splash_fraction"] == 0.0
    assert len(scores["angles_deg"]) == 0


def test_urinal_front_is_the_furthest_point():
    """The front edge is the profile point furthest from the wall (0.30 m here, not the lip's 0.25 m)."""
    profile_x_m = np.array([0.25, 0.30, 0.10, 0.0])
    assert simulator.urinal_front_m(profile_x_m) == 0.30


def test_users_stand_in_front_of_the_urinal():
    """Moving a urinal 10 cm out from the wall moves the users with it, so the scores stay the same."""
    profile_x_m, profile_z_m = baseline_profiles()[0]
    moved_x_m = profile_x_m + 0.10
    crowd = population.make_population(40, seed=1)
    scores = evaluate.evaluate_design(profile_x_m, profile_z_m, crowd)
    moved_scores = evaluate.evaluate_design(moved_x_m, profile_z_m, crowd)
    assert abs(scores["splash_fraction"] - moved_scores["splash_fraction"]) < 1e-9
    assert scores["miss_fraction"] == moved_scores["miss_fraction"]


# Run every test when this file is run directly, and report the results.
if __name__ == "__main__":
    tests_to_run = [
        test_same_seed_gives_same_crowd,
        test_different_seed_gives_different_crowd,
        test_crowd_values_follow_config,
        test_inseam_spread_matches_hand_calculation,
        test_population_outlet_range_inside_sourced_range,
        test_crowd_flow_range_inside_paper_flow_rates,
        test_dribble_settings_are_consistent,
        test_scores_are_between_0_and_1,
        test_same_seed_gives_same_scores,
        test_design_that_catches_nothing_misses_everything,
        test_urinal_front_is_the_furthest_point,
        test_users_stand_in_front_of_the_urinal,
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
