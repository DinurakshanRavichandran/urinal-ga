"""
test_step2.py - checks for the simulated crowd and the design scores.

Run from the project folder with:
    python -m tests.test_step2

Each test is a plain function that uses "assert". If an assert is false,
Python stops with an AssertionError and the test has failed.
"""

import numpy as np

import config
from src import population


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


def test_dribble_settings_are_consistent():
    """One volume share per flow fraction, and the shares add up to 1."""
    assert len(config.DRIBBLE_FLOW_FRACTIONS) == len(config.DRIBBLE_VOLUME_SHARES)
    total_share = 0.0
    for share in config.DRIBBLE_VOLUME_SHARES:
        total_share = total_share + share
    assert abs(total_share - 1.0) < 1e-9


# Run every test when this file is run directly, and report the results.
if __name__ == "__main__":
    tests_to_run = [
        test_same_seed_gives_same_crowd,
        test_different_seed_gives_different_crowd,
        test_crowd_values_follow_config,
        test_inseam_spread_matches_hand_calculation,
        test_population_outlet_range_inside_sourced_range,
        test_dribble_settings_are_consistent,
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
