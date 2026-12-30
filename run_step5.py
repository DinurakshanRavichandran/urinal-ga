"""
run_step5.py - Step 5: optimise with NSGA-II on the surrogate, then check
the best designs with the real simulator on new users.

What it does, in order:
    1. Reads outputs/dataset.csv. Stops if it does not hold all
       config.DATASET_SIZE designs.
    2. Surrogate gate: cross-validates the random forest for each score
       (as run_step4.py does). Stops, and says why, if R^2 is below
       config.SURROGATE_MIN_R2 for either score.
    3. Trains the forests on all rows and runs NSGA-II once per seed in
       config.GA_SEEDS.
    4. Joins the final fronts of all seeds, keeps the designs no other beats,
       and picks about config.GA_DESIGNS_TO_VERIFY spread along that front.
    5. Scores those designs and both baselines with the REAL simulator on a
       NEW crowd (config.VERIFY_CROWD_SIZE users, seed
       config.VERIFY_CROWD_SEED), which the dataset was not scored on.
    6. Prints predicted against real scores, and which designs beat the
       bowl and the Cornucopia on both scores. Saves the table to
       outputs/step5_verified.csv and the plot to outputs/step5_pareto.png.

Run from the project folder with:
    python run_step5.py
"""

import os
import time

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

import config
from run_step1 import warn_about_placeholders
from score_baselines import score_baselines
from src import chromosome
from src import constraints
from src import evaluate
from src import ga
from src import population
from src import surrogate

DATASET_PATH = os.path.join("outputs", "dataset.csv")
PLOT_PATH = os.path.join("outputs", "step5_pareto.png")
TABLE_PATH = os.path.join("outputs", "step5_verified.csv")

# Plot colours: each seed's front in light grey, the joined front (predicted)
# in the project's blue, the verified real scores in orange, the baselines
# in near-black.
SEED_FRONT_COLOUR = "#c8c8c8"
PREDICTED_COLOUR = "#257de0"
REAL_COLOUR = "#f47230"
BASELINE_COLOUR = "#191919"
GRID_COLOUR = "#e6e6e6"


def check_surrogate_gate(r2_by_score):
    """
    Is the surrogate good enough to optimise on?

    Inputs:
        r2_by_score - dictionary: score name -> mean cross-validated R^2.
    Outputs:
        passed   - True if every score's R^2 is at least config.SURROGATE_MIN_R2.
        messages - list of text lines, one per score that fails, saying why.
    """
    messages = []
    for score_name in r2_by_score:
        if r2_by_score[score_name] < config.SURROGATE_MIN_R2:
            messages.append(score_name + ": cross-validated R^2 = "
                            + str(round(r2_by_score[score_name], 3)) + ", below "
                            + str(config.SURROGATE_MIN_R2) + ". The forest explains too little "
                            + "of the differences between designs to trust its ranking.")
    passed = len(messages) == 0
    return passed, messages


def beats_on_both(design_scores, baseline_scores):
    """
    True if a design has lower splash AND lower miss than a baseline.

    Inputs:
        design_scores, baseline_scores - dictionaries with "splash_fraction"
        and "miss_fraction".
    Output: True or False.
    """
    lower_splash = design_scores["splash_fraction"] < baseline_scores["splash_fraction"]
    lower_miss = design_scores["miss_fraction"] < baseline_scores["miss_fraction"]
    return lower_splash and lower_miss


def plot_pareto(seed_fronts, front_objectives, picked_rows, real_rows, baselines, crowd_size, path):
    """
    Save the Pareto front plot.

    Inputs:
        seed_fronts      - list of numpy arrays: each seed's final front
                           (predicted splash, predicted miss).
        front_objectives - numpy array: the joined front, predicted.
        picked_rows      - list of row numbers of the verified designs.
        real_rows        - list of dictionaries, the verified designs' real
                           scores, in the same order as picked_rows.
        baselines        - list of dictionaries from score_baselines(), real
                           scores on the verification crowd.
        crowd_size       - users in the verification crowd (for the title).
        path             - where to save the PNG.
    Outputs: none (writes the file).
    """
    figure, axes = plt.subplots(figsize=(8.0, 6.0))

    # Every seed's front, faint, to show how much they differ.
    for seed_number in range(len(seed_fronts)):
        label = None
        if seed_number == 0:
            label = "each seed's front (predicted)"
        axes.scatter(seed_fronts[seed_number][:, 0], seed_fronts[seed_number][:, 1], s=8,
                     color=SEED_FRONT_COLOUR, edgecolors="none", label=label)

    # The joined front as a line.
    axes.plot(front_objectives[:, 0], front_objectives[:, 1], color=PREDICTED_COLOUR,
              linewidth=2.0, label="joined front (predicted)")

    # The verified designs: predicted point, real point, and a thin line between.
    for pick_number in range(len(picked_rows)):
        row = picked_rows[pick_number]
        predicted_splash = front_objectives[row, 0]
        predicted_miss = front_objectives[row, 1]
        real_splash = real_rows[pick_number]["real_splash_fraction"]
        real_miss = real_rows[pick_number]["real_miss_fraction"]
        axes.plot([predicted_splash, real_splash], [predicted_miss, real_miss],
                  color=REAL_COLOUR, linewidth=1.0, alpha=0.6)
        predicted_label = None
        real_label = None
        if pick_number == 0:
            predicted_label = "picked designs (predicted)"
            real_label = "picked designs (real, new crowd)"
        axes.scatter([predicted_splash], [predicted_miss], s=40, facecolors="white",
                     edgecolors=PREDICTED_COLOUR, linewidths=1.5, zorder=3, label=predicted_label)
        axes.scatter([real_splash], [real_miss], s=40, color=REAL_COLOUR, edgecolors="white",
                     linewidths=1.0, zorder=4, label=real_label)

    # The baselines, labelled next to their markers.
    for baseline in baselines:
        axes.scatter([baseline["splash_fraction"]], [baseline["miss_fraction"]], s=70,
                     marker="s", color=BASELINE_COLOUR, edgecolors="white", zorder=5)
        axes.annotate(baseline["name"] + " (real)",
                      (baseline["splash_fraction"], baseline["miss_fraction"]),
                      textcoords="offset points", xytext=(8, 4), fontsize=9,
                      color=BASELINE_COLOUR)

    axes.set_xlabel("splash_fraction (lower is better)")
    axes.set_ylabel("miss_fraction (lower is better)")
    axes.set_title("Step 5: NSGA-II on the surrogate, checked on "
                   + str(crowd_size) + " new users\n"
                   + "placeholder values in config.py - not final results")
    axes.grid(True, color=GRID_COLOUR)
    axes.set_axisbelow(True)
    for side in ["top", "right"]:
        axes.spines[side].set_visible(False)
    axes.legend(loc="upper right", fontsize=8, frameon=False)
    figure.tight_layout()
    figure.savefig(path, dpi=150)
    plt.close(figure)


def run_pipeline(dataset_path, seeds, population_size, generations, number_to_verify,
                 verify_crowd_size, plot_path, table_path):
    """
    Steps 2 to 6 of this script (see the top of the file).

    Inputs:
        dataset_path      - the scored designs, e.g. outputs/dataset.csv.
        seeds             - list of GA seeds, one run each.
        population_size   - NSGA-II designs per generation.
        generations       - NSGA-II generations.
        number_to_verify  - designs to pick from the front and simulate.
        verify_crowd_size - users in the new crowd (seed config.VERIFY_CROWD_SEED).
        plot_path, table_path - where to save the plot and the table.
    Output:
        list of dictionaries, one per verified design (also saved to
        table_path); None if the surrogate gate failed.
    """
    genes, scores = surrogate.load_dataset(dataset_path)
    print("Designs in " + dataset_path + ": " + str(genes.shape[0]))

    # Surrogate gate: cross-validated R^2 for each score.
    r2_by_score = {}
    for score_name in config.SURROGATE_SCORE_NAMES:
        result = surrogate.cross_validate_score(genes, scores[score_name], config.SURROGATE_FOLDS,
                                                config.SURROGATE_SEED)
        r2_by_score[score_name] = float(np.mean(result["r2_per_fold"]))
        print("  " + score_name + ": cross-validated R^2 = " + str(round(r2_by_score[score_name], 3)))
    passed, messages = check_surrogate_gate(r2_by_score)
    if not passed:
        print("SURROGATE GATE FAILED: the GA will not run on this surrogate.")
        for message in messages:
            print("  " + message)
        return None
    print("Surrogate gate passed (R^2 at least " + str(config.SURROGATE_MIN_R2) + " for both scores).")

    # Train on all rows, then one NSGA-II run per seed.
    forests = surrogate.train_surrogate(genes, scores, config.SURROGATE_SEED)
    seed_fronts = []
    all_front_genes = []
    for seed in seeds:
        start_s = time.time()
        front_genes, front_objectives = ga.run_nsga2(forests, seed, population_size, generations)
        print("  GA seed " + str(seed) + ": " + str(front_genes.shape[0]) + " designs on the front ("
              + str(round(time.time() - start_s, 1)) + " s)")
        if front_genes.shape[0] > 0:
            seed_fronts.append(front_objectives)
            all_front_genes.append(front_genes)
    if len(seed_fronts) == 0:
        print("No seed found a valid design.")
        return None

    # Join the fronts and pick designs spread along the joined front.
    front_genes, front_objectives = ga.merge_fronts(all_front_genes, seed_fronts)
    picked_rows = ga.pick_spread_designs(front_objectives, number_to_verify)
    print("Joined front: " + str(front_genes.shape[0]) + " designs; checking "
          + str(len(picked_rows)) + " with the real simulator.")

    # Real scores on a NEW crowd, for the picked designs and both baselines.
    crowd = population.make_population(verify_crowd_size, config.VERIFY_CROWD_SEED)
    print("Verification crowd: " + str(len(crowd)) + " users (seed "
          + str(config.VERIFY_CROWD_SEED) + ")")
    baselines = score_baselines(crowd)

    rows = []
    for row in picked_rows:
        design_genes = list(front_genes[row])
        # The GA only keeps valid designs; check again before simulating.
        broken = constraints.check_constraints(design_genes)
        profile_x_m, profile_z_m = chromosome.decode_chromosome(design_genes)
        real = evaluate.evaluate_design(profile_x_m, profile_z_m, crowd)
        result_row = {}
        for gene_index in range(len(config.GENE_NAMES)):
            result_row[config.GENE_NAMES[gene_index]] = design_genes[gene_index]
        result_row["predicted_splash_fraction"] = front_objectives[row, 0]
        result_row["real_splash_fraction"] = real["splash_fraction"]
        result_row["predicted_miss_fraction"] = front_objectives[row, 1]
        result_row["real_miss_fraction"] = real["miss_fraction"]
        result_row["broken_rules"] = len(broken)
        real_scores = {"splash_fraction": real["splash_fraction"],
                       "miss_fraction": real["miss_fraction"]}
        result_row["beats_bowl_on_both"] = beats_on_both(real_scores, baselines[0])
        result_row["beats_cornucopia_on_both"] = beats_on_both(real_scores, baselines[1])
        rows.append(result_row)

    # Report.
    print()
    for baseline in baselines:
        print(baseline["name"] + " (real, new crowd): splash_fraction "
              + str(round(baseline["splash_fraction"], 4)) + ", miss_fraction "
              + str(round(baseline["miss_fraction"], 4)))
    table = pd.DataFrame(rows)
    columns_to_print = ["predicted_splash_fraction", "real_splash_fraction",
                        "predicted_miss_fraction", "real_miss_fraction",
                        "beats_bowl_on_both", "beats_cornucopia_on_both"]
    print(table[columns_to_print].round(4).to_string())
    splash_error = np.mean(np.abs(table["predicted_splash_fraction"] - table["real_splash_fraction"]))
    miss_error = np.mean(np.abs(table["predicted_miss_fraction"] - table["real_miss_fraction"]))
    print("Mean |predicted - real|: splash " + str(round(splash_error, 4))
          + ", miss " + str(round(miss_error, 4)))
    print("Beat the bowl on both scores: " + str(int(table["beats_bowl_on_both"].sum()))
          + " of " + str(len(rows)))
    print("Beat the Cornucopia on both scores: " + str(int(table["beats_cornucopia_on_both"].sum()))
          + " of " + str(len(rows)))

    os.makedirs(os.path.dirname(table_path), exist_ok=True)
    table.to_csv(table_path, index=False)
    plot_pareto(seed_fronts, front_objectives, picked_rows, rows, baselines, len(crowd), plot_path)
    print("Saved " + table_path + " and " + plot_path)
    return rows


def main():
    """
    Run Step 5 with the settings in config.py, on the full dataset only.

    Inputs: none.  Outputs: none (prints, writes the table and the plot).
    """
    warn_about_placeholders()
    start_s = time.time()

    # Only run on the complete dataset.
    genes, scores = surrogate.load_dataset(DATASET_PATH)
    if genes.shape[0] < config.DATASET_SIZE:
        print("The dataset holds " + str(genes.shape[0]) + " of " + str(config.DATASET_SIZE)
              + " designs. Finish make_dataset.py first.")
        return

    run_pipeline(DATASET_PATH, config.GA_SEEDS, config.GA_POPULATION_SIZE, config.GA_GENERATIONS,
                 config.GA_DESIGNS_TO_VERIFY, config.VERIFY_CROWD_SIZE, PLOT_PATH, TABLE_PATH)
    print("Time: " + str(round(time.time() - start_s, 1)) + " s")


if __name__ == "__main__":
    main()
