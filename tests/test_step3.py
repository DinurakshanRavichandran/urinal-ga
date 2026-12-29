"""
test_step3.py - checks for the chromosome, the constraints and the sampling.

Run from the project folder with:
    python -m tests.test_step3

Each test is a plain function that uses "assert". If an assert is false,
Python stops with an AssertionError and the test has failed.
"""

import numpy as np

import config
from src import chromosome
from src import constraints
from src import sampling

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


def test_valid_design_passes_constraints():
    """The simple leaning-back design breaks no rule."""
    assert constraints.check_constraints(SIMPLE_GENES) == []


def test_too_high_lip_fails():
    """A lip at 500 mm is above the paper's 430 mm accessibility limit."""
    genes = list(SIMPLE_GENES)
    genes[0] = 500.0
    violations = constraints.check_constraints(genes)
    assert len(violations) == 1
    assert "lip_height_mm" in violations[0]


def test_design_sticking_out_too_far_fails():
    """Lip 350 mm out from the wall: outside the gene's bounds and past the 300 mm cap."""
    genes = [140.0, 350.0, 700.0, 1.0, 1.0, 1.0, 1.0]
    violations = constraints.check_constraints(genes)
    assert len(violations) == 2
    assert "lip_projection_mm" in violations[0]
    assert "sticks out" in violations[1]


def test_lip_projection_bound_within_size_cap():
    """The lip projection gene can never ask for more than the size cap."""
    assert config.LIP_PROJECTION_RANGE_MM[1] <= config.MAX_PROTRUSION_MM


def test_inner_wall_never_sticks_out_past_lip():
    """No decoded profile goes further from the wall than its lip."""
    # Wall level with the lip all the way up: without the limit in
    # decode_chromosome() the spline bulges out to about 367 mm here.
    genes = [140.0, 350.0, 700.0, 1.0, 1.0, 1.0, 1.0]
    profile_x_m, profile_z_m = chromosome.decode_chromosome(genes)
    assert abs(np.max(profile_x_m) - 0.350) < 1e-12

    # The same must hold for many random designs inside the bounds.
    generator = np.random.default_rng(11)
    for genes in sampling.latin_hypercube(200, generator):
        lip_projection_m = genes[1] * config.MM_TO_M
        profile_x_m, profile_z_m = chromosome.decode_chromosome(genes)
        assert np.max(profile_x_m) <= lip_projection_m
        assert profile_x_m[0] == lip_projection_m


def test_profile_that_crosses_itself_is_found():
    """A hand-made profile that loops back across itself is caught.

    A decoded design can never do this (its height always rises), so the
    check is tested on a hand-made profile: up and out, back across the
    first piece, then up the wall.
    """
    crossing_x_m = np.array([0.30, 0.10, 0.10, 0.30, 0.00])
    crossing_z_m = np.array([0.40, 0.60, 0.40, 0.60, 0.90])
    assert constraints.profile_crosses_itself(crossing_x_m, crossing_z_m)

    simple_x_m, simple_z_m = chromosome.decode_chromosome(SIMPLE_GENES)
    assert not constraints.profile_crosses_itself(simple_x_m, simple_z_m)


def test_drainage_problems_are_found():
    """A hand-made profile with a dip (pocket) and a flat patch is caught."""
    # Pieces, walking up from the lip at (0.30, 0.40):
    #   1. down to (0.25, 0.35)        -> goes DOWN: a pocket below the lip
    #   2. straight up to (0.25, 0.36) -> vertical, fine
    #   3. across to (0.00, 0.37)      -> 1 cm up over 25 cm = 2.3 deg: too flat
    #   4. straight up the wall to 0.90 -> vertical, fine
    pocket_x_m = np.array([0.30, 0.25, 0.25, 0.00, 0.00])
    pocket_z_m = np.array([0.40, 0.35, 0.36, 0.37, 0.90])
    number_not_rising, number_too_flat = constraints.count_drainage_problems(pocket_x_m, pocket_z_m)
    assert number_not_rising == 1
    assert number_too_flat == 1

    simple_x_m, simple_z_m = chromosome.decode_chromosome(SIMPLE_GENES)
    assert constraints.count_drainage_problems(simple_x_m, simple_z_m) == (0, 0)


def test_latin_hypercube_values_inside_bounds():
    """Every gene of every Latin hypercube design lies inside its bounds."""
    generator = np.random.default_rng(5)
    designs = sampling.latin_hypercube(50, generator)
    assert len(designs) == 50
    for design in designs:
        for gene_index in range(len(config.GENE_NAMES)):
            assert config.GENE_LOWER_BOUNDS[gene_index] <= design[gene_index]
            assert design[gene_index] <= config.GENE_UPPER_BOUNDS[gene_index]


def test_latin_hypercube_puts_one_design_in_each_slice():
    """With N designs, each of the N equal slices of every gene holds exactly one."""
    number_of_samples = 20
    designs = sampling.latin_hypercube(number_of_samples, np.random.default_rng(5))
    for gene_index in range(len(config.GENE_NAMES)):
        lower = config.GENE_LOWER_BOUNDS[gene_index]
        upper = config.GENE_UPPER_BOUNDS[gene_index]
        designs_in_slice = [0] * number_of_samples
        for design in designs:
            fraction = (design[gene_index] - lower) / (upper - lower)
            slice_number = int(fraction * number_of_samples)
            designs_in_slice[slice_number] = designs_in_slice[slice_number] + 1
        assert designs_in_slice == [1] * number_of_samples


def test_same_seed_gives_same_designs():
    """make_valid_designs with the same seed gives exactly the same designs."""
    first_designs, first_checked = sampling.make_valid_designs(15, seed=3)
    second_designs, second_checked = sampling.make_valid_designs(15, seed=3)
    assert first_designs == second_designs
    assert first_checked == second_checked


def test_sampled_designs_are_valid():
    """Every design from make_valid_designs passes the constraints."""
    designs, number_checked = sampling.make_valid_designs(15, seed=3)
    assert len(designs) == 15
    assert number_checked >= 15
    for design in designs:
        assert constraints.check_constraints(design) == []


# Run every test when this file is run directly, and report the results.
if __name__ == "__main__":
    tests_to_run = [
        test_chromosome_has_one_bound_per_gene,
        test_decode_gives_profile_of_expected_length,
        test_valid_design_passes_constraints,
        test_too_high_lip_fails,
        test_design_sticking_out_too_far_fails,
        test_lip_projection_bound_within_size_cap,
        test_inner_wall_never_sticks_out_past_lip,
        test_profile_that_crosses_itself_is_found,
        test_drainage_problems_are_found,
        test_latin_hypercube_values_inside_bounds,
        test_latin_hypercube_puts_one_design_in_each_slice,
        test_same_seed_gives_same_designs,
        test_sampled_designs_are_valid,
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
