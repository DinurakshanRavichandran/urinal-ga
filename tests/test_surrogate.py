"""
Tests for Step 4: the random forest surrogate (src/surrogate.py).

They use made-up data with a known answer, so they do not need
outputs/dataset.csv. Run from the project folder with:
    python -m tests.test_surrogate
"""

import os

import numpy as np

import config
from src import surrogate

# Made-up data: 200 designs, genes drawn uniformly inside the gene bounds.
NUMBER_OF_TEST_DESIGNS = 200
TEST_SEED = 3


def make_test_data():
    """
    Random genes and a score that depends simply on the first gene.

    Inputs: none.
    Outputs:
        genes  - numpy array, NUMBER_OF_TEST_DESIGNS rows, 7 columns, inside
                 config.GENE_LOWER_BOUNDS and config.GENE_UPPER_BOUNDS.
        values - numpy array, the made-up score: the first gene scaled to
                 0..1 between its bounds. No noise, so it can be learned well.
    """
    generator = np.random.default_rng(TEST_SEED)
    genes = np.zeros((NUMBER_OF_TEST_DESIGNS, len(config.GENE_NAMES)))
    for gene_index in range(len(config.GENE_NAMES)):
        low = config.GENE_LOWER_BOUNDS[gene_index]
        high = config.GENE_UPPER_BOUNDS[gene_index]
        genes[:, gene_index] = generator.uniform(low, high, NUMBER_OF_TEST_DESIGNS)

    first_low = config.GENE_LOWER_BOUNDS[0]
    first_high = config.GENE_UPPER_BOUNDS[0]
    values = (genes[:, 0] - first_low) / (first_high - first_low)
    return genes, values


def test_forest_learns_a_simple_rule():
    """A score that is just the first gene, scaled, is predicted with R^2 above 0.95."""
    genes, values = make_test_data()
    result = surrogate.cross_validate_score(genes, values, 5, 0)
    assert np.mean(result["r2_per_fold"]) > 0.95
    assert np.mean(result["mae_per_fold"]) < 0.05


def test_every_design_gets_one_unseen_prediction():
    """5 folds give 5 R^2 values, and one prediction per design."""
    genes, values = make_test_data()
    result = surrogate.cross_validate_score(genes, values, 5, 0)
    assert len(result["r2_per_fold"]) == 5
    assert len(result["mae_per_fold"]) == 5
    assert len(result["predicted"]) == NUMBER_OF_TEST_DESIGNS
    # No prediction left at its starting value of exactly 0 by mistake:
    # every made-up score is above 0, so every forest prediction is too.
    assert np.min(result["predicted"]) > 0.0


def test_same_seed_gives_same_predictions():
    """Cross-validating twice with the same seed gives the same predictions."""
    genes, values = make_test_data()
    first = surrogate.cross_validate_score(genes, values, 5, 0)
    second = surrogate.cross_validate_score(genes, values, 5, 0)
    assert np.array_equal(first["predicted"], second["predicted"])


def test_trained_surrogate_predicts_both_scores():
    """train_surrogate and predict_scores give one prediction per design for each score."""
    genes, values = make_test_data()
    scores = {"splash_fraction": values, "miss_fraction": 1.0 - values}
    forests = surrogate.train_surrogate(genes, scores, 0)
    predictions = surrogate.predict_scores(forests, genes[:10])
    for score_name in scores:
        assert len(predictions[score_name]) == 10
    # On designs it has seen, the forest should be close to the truth.
    assert np.max(np.abs(predictions["miss_fraction"] - scores["miss_fraction"][:10])) < 0.05


def test_load_dataset_skips_unfinished_row():
    """A last row with missing values (still being written) is skipped."""
    header = ",".join(["design_id"] + config.GENE_NAMES
                      + ["splash_fraction", "miss_fraction", "seconds"])
    full_row = ",".join(["0"] + ["1.0"] * len(config.GENE_NAMES) + ["0.2", "0.6", "7.5"])
    short_row = ",".join(["1"] + ["1.0"] * 3)
    path = os.path.join("outputs", "test_surrogate_tmp.csv")
    with open(path, "w") as file:
        file.write(header + "\n" + full_row + "\n" + short_row + "\n")
    try:
        genes, scores = surrogate.load_dataset(path)
    finally:
        os.remove(path)
    assert genes.shape == (1, len(config.GENE_NAMES))
    assert scores["miss_fraction"][0] == 0.6


if __name__ == "__main__":
    tests_to_run = [
        test_forest_learns_a_simple_rule,
        test_every_design_gets_one_unseen_prediction,
        test_same_seed_gives_same_predictions,
        test_trained_surrogate_predicts_both_scores,
        test_load_dataset_skips_unfinished_row,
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
