"""
Tests for Step 5: NSGA-II on the surrogate (src/ga.py) and the surrogate
gate (run_step5.py).

They use a tiny made-up problem, so they do not need outputs/dataset.csv.
Run from the project folder with:
    python -m tests.test_ga
"""

import numpy as np

import config
from run_step5 import check_surrogate_gate
from src import constraints
from src import ga
from src import surrogate

# The made-up problem: 150 random designs; their "splash" is the first gene
# scaled to 0..1 and their "miss" is 1 minus that, so the two objectives
# conflict and every design is on the true front.
NUMBER_OF_TEST_DESIGNS = 150
TEST_SEED = 4
TINY_POPULATION = 20
TINY_GENERATIONS = 10


def made_up_forests():
    """
    Forests trained on the made-up problem.

    Inputs: none.
    Output: dictionary: score name -> trained forest (see surrogate.py).
    """
    generator = np.random.default_rng(TEST_SEED)
    genes = np.zeros((NUMBER_OF_TEST_DESIGNS, len(config.GENE_NAMES)))
    for gene_index in range(len(config.GENE_NAMES)):
        genes[:, gene_index] = generator.uniform(config.GENE_LOWER_BOUNDS[gene_index],
                                                 config.GENE_UPPER_BOUNDS[gene_index],
                                                 NUMBER_OF_TEST_DESIGNS)
    first_scaled = ((genes[:, 0] - config.GENE_LOWER_BOUNDS[0])
                    / (config.GENE_UPPER_BOUNDS[0] - config.GENE_LOWER_BOUNDS[0]))
    scores = {"splash_fraction": first_scaled, "miss_fraction": 1.0 - first_scaled}
    return surrogate.train_surrogate(genes, scores, 0)


def test_nsga2_runs_on_tiny_problem():
    """A tiny run gives a front with both objectives spread out (they conflict)."""
    front_genes, front_objectives = ga.run_nsga2(made_up_forests(), 1, TINY_POPULATION,
                                                 TINY_GENERATIONS)
    assert front_genes.shape[0] >= 2
    assert front_genes.shape[1] == len(config.GENE_NAMES)
    assert front_objectives.shape == (front_genes.shape[0], 2)
    # The front should reach low values of each objective at its two ends.
    assert np.min(front_objectives[:, 0]) < 0.3
    assert np.min(front_objectives[:, 1]) < 0.3


def test_every_final_design_passes_the_constraints():
    """Constrained domination keeps only valid designs on the final front."""
    front_genes, front_objectives = ga.run_nsga2(made_up_forests(), 2, TINY_POPULATION,
                                                 TINY_GENERATIONS)
    for row in range(front_genes.shape[0]):
        assert constraints.check_constraints(list(front_genes[row])) == []


def test_same_seed_gives_same_front():
    """Two runs with the same seed give exactly the same front."""
    forests = made_up_forests()
    first_genes, first_objectives = ga.run_nsga2(forests, 3, TINY_POPULATION, TINY_GENERATIONS)
    second_genes, second_objectives = ga.run_nsga2(forests, 3, TINY_POPULATION, TINY_GENERATIONS)
    assert np.array_equal(first_genes, second_genes)


def test_history_has_one_entry_per_generation():
    """The convergence record has one [splash, miss] pair per generation, never rising."""
    history = ga.run_nsga2_with_history(made_up_forests(), 1, TINY_POPULATION, TINY_GENERATIONS)
    assert len(history) == TINY_GENERATIONS
    # NSGA-II keeps the two ends of the front, so the best value never gets worse.
    for generation in range(1, TINY_GENERATIONS):
        assert history[generation][0] <= history[generation - 1][0] + 1e-12
        assert history[generation][1] <= history[generation - 1][1] + 1e-12


def test_count_broken_rules():
    """A valid design breaks 0 rules; one with every gene above its bounds breaks some."""
    middle = []
    too_big = []
    for gene_index in range(len(config.GENE_NAMES)):
        low = config.GENE_LOWER_BOUNDS[gene_index]
        high = config.GENE_UPPER_BOUNDS[gene_index]
        middle.append(0.5 * (low + high))
        too_big.append(high + 0.5 * (high - low))
    counts = ga.count_broken_rules(np.array([middle, too_big]))
    assert counts[0, 0] == len(constraints.check_constraints(middle))
    assert counts[1, 0] >= len(config.GENE_NAMES)


def test_merge_fronts_keeps_only_unbeaten_designs():
    """(0.1, 0.9), (0.5, 0.5), (0.9, 0.1) are unbeaten; (0.6, 0.6) is beaten by (0.5, 0.5)."""
    genes_a = np.array([[1.0], [2.0]])
    objectives_a = np.array([[0.5, 0.5], [0.6, 0.6]])
    genes_b = np.array([[3.0], [4.0]])
    objectives_b = np.array([[0.9, 0.1], [0.1, 0.9]])
    merged_genes, merged_objectives = ga.merge_fronts([genes_a, genes_b], [objectives_a, objectives_b])
    assert merged_objectives.shape[0] == 3
    # Sorted by the first objective: 0.1, 0.5, 0.9.
    assert list(merged_genes[:, 0]) == [4.0, 1.0, 3.0]


def test_pick_spread_designs():
    """From 11 evenly spaced front points, picking 3 gives the two ends and the middle."""
    front = np.zeros((11, 2))
    for row in range(11):
        front[row, 0] = row / 10.0
        front[row, 1] = 1.0 - row / 10.0
    assert ga.pick_spread_designs(front, 3) == [0, 5, 10]
    # Asking for more than the front holds gives all of it.
    assert ga.pick_spread_designs(front[:4], 10) == [0, 1, 2, 3]


def test_surrogate_gate():
    """The gate passes at R^2 0.7 or above for every score, and fails below."""
    passed, messages = check_surrogate_gate({"splash_fraction": 0.85, "miss_fraction": 0.70})
    assert passed
    passed, messages = check_surrogate_gate({"splash_fraction": 0.85, "miss_fraction": 0.69})
    assert not passed
    assert len(messages) == 1


def test_verification_crowd_is_new():
    """The verification crowd uses a different seed from the dataset's crowd."""
    assert config.VERIFY_CROWD_SEED != config.POPULATION_SEED


if __name__ == "__main__":
    tests_to_run = [
        test_nsga2_runs_on_tiny_problem,
        test_every_final_design_passes_the_constraints,
        test_same_seed_gives_same_front,
        test_history_has_one_entry_per_generation,
        test_count_broken_rules,
        test_merge_fronts_keeps_only_unbeaten_designs,
        test_pick_spread_designs,
        test_surrogate_gate,
        test_verification_crowd_is_new,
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
