"""
surrogate.py - the machine-learning surrogate (Step 4).

A surrogate is a fast stand-in for the simulator. It learns, from the
designs already scored in outputs/dataset.csv, to predict a design's two
scores (splash_fraction and miss_fraction) straight from its 7 genes. The GA
can then judge a design in a fraction of a millisecond instead of about 8 s.

The model is a random forest (scikit-learn): many decision trees, each fitted
to a random resample of the rows, whose predictions are averaged. There is
one forest per score. Why a random forest: it works well on small tables of
numbers, needs no scaling of the genes, and trains in seconds
(see docs/DECISIONS.md, D24).

How good it is, is measured by 5-fold cross-validation: the rows are split
into 5 groups; each group in turn is predicted by a forest trained on the
other 4, so every prediction is for a design the forest has not seen.
"""

import numpy as np
import pandas as pd
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from sklearn.ensemble import RandomForestRegressor
from sklearn.metrics import mean_absolute_error
from sklearn.metrics import r2_score
from sklearn.model_selection import KFold

import config

# Plot colours: the project's blue for the designs, near-black for the
# "perfect prediction" line, light grey for the grid.
POINT_COLOUR = "#257de0"
PERFECT_LINE_COLOUR = "#191919"
GRID_COLOUR = "#e6e6e6"


def load_dataset(path):
    """
    Read the scored designs.

    Inputs:
        path - the dataset file, e.g. outputs/dataset.csv.
    Outputs:
        genes  - numpy array, one row per design, one column per gene
                 (config.GENE_NAMES order; mm or fractions, as in the
                 gene bounds in config.py).
        scores - dictionary: score name -> numpy array of that score, one
                 value per design (fractions, 0 to 1).
    A row still being written by make_dataset.py (missing values) is skipped.
    """
    table = pd.read_csv(path)
    table = table.dropna()

    genes = table[config.GENE_NAMES].to_numpy(dtype=float)
    scores = {}
    for score_name in config.SURROGATE_SCORE_NAMES:
        scores[score_name] = table[score_name].to_numpy(dtype=float)
    return genes, scores


def make_forest(seed):
    """
    An untrained random forest with the project's settings.

    Inputs:
        seed - integer, so the same data always gives the same forest.
    Output:
        a scikit-learn RandomForestRegressor.
    """
    forest = RandomForestRegressor(n_estimators=config.SURROGATE_NUMBER_OF_TREES,
                                   random_state=seed)
    return forest


def cross_validate_score(genes, values, number_of_folds, seed):
    """
    k-fold cross-validation of a random forest for one score.

    Inputs:
        genes           - numpy array, one row per design (see load_dataset).
        values          - numpy array of the score, one value per design.
        number_of_folds - how many groups to split the rows into, e.g. 5.
        seed            - integer, fixes the split and the forests.
    Output:
        dictionary with
            "r2_per_fold"  - list of R^2 values, one per fold (1 is perfect,
                             0 is no better than guessing the mean);
            "mae_per_fold" - list of mean absolute errors, one per fold
                             (same units as the score: a fraction);
            "predicted"    - numpy array: each design's prediction from the
                             forest that did not see it.
    """
    splitter = KFold(n_splits=number_of_folds, shuffle=True, random_state=seed)
    predicted = np.zeros(len(values))
    r2_per_fold = []
    mae_per_fold = []

    # Each fold: train on the other folds, predict this one, and score it.
    for train_rows, test_rows in splitter.split(genes):
        forest = make_forest(seed)
        forest.fit(genes[train_rows], values[train_rows])
        fold_predicted = forest.predict(genes[test_rows])
        predicted[test_rows] = fold_predicted
        r2_per_fold.append(r2_score(values[test_rows], fold_predicted))
        mae_per_fold.append(mean_absolute_error(values[test_rows], fold_predicted))

    return {"r2_per_fold": r2_per_fold, "mae_per_fold": mae_per_fold, "predicted": predicted}


def train_surrogate(genes, scores, seed):
    """
    Train one forest per score on all the rows (for the GA to use later).

    Inputs:
        genes  - numpy array, one row per design (see load_dataset).
        scores - dictionary: score name -> numpy array (see load_dataset).
        seed   - integer, fixes the forests.
    Output:
        dictionary: score name -> trained RandomForestRegressor.
    """
    forests = {}
    for score_name in scores:
        forest = make_forest(seed)
        forest.fit(genes, scores[score_name])
        forests[score_name] = forest
    return forests


def predict_scores(forests, genes):
    """
    Predict both scores for some designs.

    Inputs:
        forests - dictionary from train_surrogate().
        genes   - numpy array, one row per design (config.GENE_NAMES order).
    Output:
        dictionary: score name -> numpy array of predictions (fractions).
    """
    predictions = {}
    for score_name in forests:
        predictions[score_name] = forests[score_name].predict(genes)
    return predictions


def plot_predicted_vs_true(scores, predicted, path):
    """
    Save one panel per score: cross-validated prediction against the true score.

    Inputs:
        scores    - dictionary: score name -> numpy array of true scores.
        predicted - dictionary: score name -> numpy array of cross-validated
                    predictions, same order.
        path      - where to save the PNG, e.g. outputs/step4_predicted_vs_true.png.
    Outputs: none (writes the file). A point on the diagonal line is a
    perfect prediction.
    """
    score_names = list(scores.keys())
    figure, all_axes = plt.subplots(1, len(score_names), figsize=(10.0, 4.8))

    for panel_number in range(len(score_names)):
        score_name = score_names[panel_number]
        axes = all_axes[panel_number]
        true_values = scores[score_name]
        predicted_values = predicted[score_name]

        # The diagonal covers the range of both the true and predicted values.
        low = min(np.min(true_values), np.min(predicted_values))
        high = max(np.max(true_values), np.max(predicted_values))
        margin = 0.05 * (high - low)
        low = low - margin
        high = high + margin

        axes.plot([low, high], [low, high], color=PERFECT_LINE_COLOUR, linewidth=1.0)
        axes.text(high, high, "perfect prediction ", color=PERFECT_LINE_COLOUR,
                  ha="right", va="bottom", fontsize=8)
        axes.scatter(true_values, predicted_values, s=12, color=POINT_COLOUR, alpha=0.7,
                     edgecolors="none")
        axes.set_xlim(low, high)
        axes.set_ylim(low, high)
        axes.set_aspect("equal")
        axes.set_xlabel("true " + score_name + " (simulator)")
        axes.set_ylabel("predicted " + score_name + " (5-fold cross-validation)")
        axes.grid(True, color=GRID_COLOUR)
        axes.set_axisbelow(True)
        for side in ["top", "right"]:
            axes.spines[side].set_visible(False)

    figure.suptitle("Random forest surrogate: " + str(len(true_values)) + " designs")
    figure.tight_layout()
    figure.savefig(path, dpi=150)
    plt.close(figure)
