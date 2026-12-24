"""
test_step3.py - checks for the chromosome, the constraints and the sampling.

Run from the project folder with:
    python -m tests.test_step3

Each test is a plain function that uses "assert". If an assert is false,
Python stops with an AssertionError and the test has failed.
"""

import config
from src import chromosome

# A simple valid design used by several tests: lip 300 mm high and 250 mm out,
# top at 900 mm, inner wall leaning back evenly (0.8, 0.6, 0.4, 0.2 of the lip).
SIMPLE_GENES = [300.0, 250.0, 900.0, 0.8, 0.6, 0.4, 0.2]


def test_chromosome_has_one_bound_per_gene():
    """Every gene has a name, a lower bound and an upper bound, with lower < upper."""
    assert len(config.GENE_NAMES) == 7
    assert len(config.GENE_LOWER_BOUNDS) == len(config.GENE_NAMES)
    assert len(config.GENE_UPPER_BOUNDS) == len(config.GENE_NAMES)
    for gene_index in range(len(config.GENE_NAMES)):
        assert config.GENE_LOWER_BOUNDS[gene_index] < config.GENE_UPPER_BOUNDS[gene_index]


def test_decode_gives_profile_of_expected_length():
    """Decoding gives PROFILE_SAMPLES points, from the lip to the wall at the top."""
    profile_x_m, profile_z_m = chromosome.decode_chromosome(SIMPLE_GENES)
    assert len(profile_x_m) == config.PROFILE_SAMPLES
    assert len(profile_z_m) == config.PROFILE_SAMPLES

    # Lip at (0.25 m out, 0.30 m high); last point on the wall at 0.90 m.
    assert abs(profile_x_m[0] - 0.25) < 1e-9
    assert abs(profile_z_m[0] - 0.30) < 1e-9
    assert profile_x_m[len(profile_x_m) - 1] == 0.0
    assert abs(profile_z_m[len(profile_z_m) - 1] - 0.90) < 1e-9


# Run every test when this file is run directly, and report the results.
if __name__ == "__main__":
    tests_to_run = [
        test_chromosome_has_one_bound_per_gene,
        test_decode_gives_profile_of_expected_length,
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
