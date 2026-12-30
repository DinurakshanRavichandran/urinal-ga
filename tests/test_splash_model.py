"""
Tests for the splash curves (src/splash_model.py).

They check the paper curve against values read straight from
docs/fig2_digitised.csv, worked out by hand. Run from the project folder with:
    python -m tests.test_splash_model
"""

import config
from src import splash_model


def test_centre_matches_digitised_points():
    """At a digitised angle the centre curve gives the file's value."""
    assert abs(splash_model.paper_splash_centre(13.0) - 0.0034) < 1e-12
    assert abs(splash_model.paper_splash_centre(45.0) - 0.2892) < 1e-12
    assert abs(splash_model.paper_splash_centre(85.0) - 0.9783) < 1e-12


def test_linear_between_points():
    """30 deg lies 3/4 of the way from 27 deg (0.0398) to 31 deg (0.0945)."""
    expected = 0.0398 + 0.75 * (0.0945 - 0.0398)
    assert abs(splash_model.paper_splash_centre(30.0) - expected) < 1e-12
    # 87.5 deg, half way between 85 (0.9783) and 90 (1.0).
    assert abs(splash_model.paper_splash_centre(87.5) - (0.9783 + 1.0) / 2.0) < 1e-12


def test_zero_below_smallest_angle_and_one_at_90():
    """0 below 13 deg; 1 at 90 deg for all three curves."""
    assert splash_model.paper_splash_centre(12.9) == 0.0
    assert splash_model.paper_splash_lower(0.0) == 0.0
    assert splash_model.paper_splash_upper(5.0) == 0.0
    assert splash_model.paper_splash_centre(90.0) == 1.0
    assert splash_model.paper_splash_lower(90.0) == 1.0
    assert splash_model.paper_splash_upper(90.0) == 1.0


def test_band_edges():
    """Edges from the file; one-edge-only rows give one value; lower <= centre <= upper."""
    assert abs(splash_model.paper_splash_lower(51.0) - 0.3797) < 1e-12
    assert abs(splash_model.paper_splash_upper(51.0) - 0.494) < 1e-12
    assert splash_model.paper_splash_lower(21.0) == splash_model.paper_splash_upper(21.0)
    for angle_tenths in range(0, 901):
        angle_deg = angle_tenths / 10.0
        lower = splash_model.paper_splash_lower(angle_deg)
        centre = splash_model.paper_splash_centre(angle_deg)
        upper = splash_model.paper_splash_upper(angle_deg)
        assert lower <= centre + 1e-12
        assert centre <= upper + 1e-12


def test_centre_never_falls_as_angle_rises():
    """The centre curve rises (or stays level) from 0 to 90 deg."""
    previous = -1.0
    for angle_tenths in range(0, 901):
        value = splash_model.paper_splash_centre(angle_tenths / 10.0)
        assert value >= previous
        previous = value


def test_relative_splash_follows_config():
    """relative_splash() uses the curve named in config.SPLASH_CURVE (the paper centre)."""
    assert config.SPLASH_CURVE == "paper_centre"
    assert splash_model.relative_splash(45.0) == splash_model.paper_splash_centre(45.0)
    assert splash_model.splash_by_curve(45.0, "placeholder") == splash_model.placeholder_splash(45.0)


if __name__ == "__main__":
    tests_to_run = [
        test_centre_matches_digitised_points,
        test_linear_between_points,
        test_zero_below_smallest_angle_and_one_at_90,
        test_band_edges,
        test_centre_never_falls_as_angle_rises,
        test_relative_splash_follows_config,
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
