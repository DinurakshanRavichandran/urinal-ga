"""
run_step4.py - Step 4: how well does a random forest predict the scores?

Reads the scored designs in outputs/dataset.csv (as many rows as are saved so
far: it can run while make_dataset.py is still going), and for each score
(splash_fraction and miss_fraction) runs 5-fold cross-validation of a random
forest that predicts the score from the 7 genes. It prints, per score:
    R^2                - mean and spread over the folds (1 is perfect, 0 is
                         no better than always guessing the average);
    mean absolute error - mean over the folds, as a fraction, next to the
                         error of always guessing the average, for scale.
It also saves outputs/step4_predicted_vs_true.png.

Run from the project folder with:
    python run_step4.py
"""

import os
import time

import numpy as np

import config
from src import surrogate

DATASET_PATH = os.path.join("outputs", "dataset.csv")
PLOT_PATH = os.path.join("outputs", "step4_predicted_vs_true.png")


def main():
    """
    Cross-validate the surrogate on the saved rows, print the scores, save the plot.

    Inputs: none.  Outputs: none (prints, and writes PLOT_PATH).
    """
    start_s = time.time()
    genes, scores = surrogate.load_dataset(DATASET_PATH)
    number_of_rows = genes.shape[0]
    print("Designs in " + DATASET_PATH + ": " + str(number_of_rows))
    if number_of_rows < 2 * config.SURROGATE_FOLDS:
        print("Too few designs for " + str(config.SURROGATE_FOLDS) + "-fold cross-validation.")
        return

    # Cross-validate each score and keep the out-of-fold predictions for the plot.
    predicted = {}
    for score_name in config.SURROGATE_SCORE_NAMES:
        values = scores[score_name]
        result = surrogate.cross_validate_score(genes, values, config.SURROGATE_FOLDS,
                                                config.SURROGATE_SEED)
        predicted[score_name] = result["predicted"]

        # For scale: the error of always guessing the average score.
        guess_mean_error = np.mean(np.abs(values - np.mean(values)))

        print(score_name + ":")
        print("  R^2:                  " + str(round(np.mean(result["r2_per_fold"]), 3))
              + " (sd over folds " + str(round(np.std(result["r2_per_fold"]), 3)) + ")")
        print("  mean absolute error:  " + str(round(np.mean(result["mae_per_fold"]), 4))
              + " (guessing the average: " + str(round(guess_mean_error, 4)) + ")")

    surrogate.plot_predicted_vs_true(scores, predicted, PLOT_PATH)
    print("Saved " + PLOT_PATH)
    print("Time: " + str(round(time.time() - start_s, 1)) + " s")


if __name__ == "__main__":
    main()
