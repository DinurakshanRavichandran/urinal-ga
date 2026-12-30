"""
rescore_paper_splash.py - Stage A: the paper's splash curve, and a rescore.

1. Draws outputs/splash_curve_check.png: the centre of the digitised Fig. 2
   band, its two edges, the digitised points and the old PLACEHOLDER curve.
2. Scores, on the 1000-user verification crowd (seed 2027):
       - the baseline bowl and the crowd Cornucopia,
       - the 10 verified GA designs (outputs/step5_verified.csv, rows 0 to 9,
         called "GA design 0" to "GA design 9" as in the figures),
       - the 10 best random designs of outputs/dataset.csv (D31).
   Each design is simulated once. The splash curve only changes how much
   each caught stream splashes, not where it goes, so the old (placeholder)
   and new (paper centre) splash scores come from the same impacts, and the
   miss scores cannot change.
3. Checks that the old curve gives back the stored Step 5 scores exactly.
4. Prints the old-against-new table and saves outputs/stageA_rescore.csv.

Needs outputs/step5_verified.csv and outputs/dataset.csv.
About 8 minutes (4 designs at a time). Run from the project folder with:
    python rescore_paper_splash.py
"""

import concurrent.futures
import os

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

import config
from run_step1 import warn_about_placeholders
from score_baselines import baseline_profiles
from src import chromosome
from src import evaluate
from src import ga
from src import population
from src import splash_model

VERIFIED_PATH = os.path.join("outputs", "step5_verified.csv")
DATASET_PATH = os.path.join("outputs", "dataset.csv")
PLOT_PATH = os.path.join("outputs", "splash_curve_check.png")
TABLE_PATH = os.path.join("outputs", "stageA_rescore.csv")

# How many of the best random designs to rescore.
RANDOM_DESIGNS_TO_RESCORE = 10

# How many designs to score at the same time (one per processor core).
NUMBER_OF_WORKERS = 4

# Stored Step 5 scores of the baselines on this crowd (placeholder curve),
# from docs/RESULTS_SUMMARY.md, to check the rescore reproduces them.
STORED_BASELINE_SCORES = {"Baseline bowl": (0.4736, 0.4466),
                          "Cornucopia": (0.0170, 0.6334)}

# The curves worked out for every design.
CURVE_NAMES = ["placeholder", "paper_centre", "paper_lower", "paper_upper"]

# Plot colours.
CENTRE_COLOUR = "#1f5fa8"
BAND_COLOUR = "#bcd3ec"
PLACEHOLDER_COLOUR = "#c4562b"
GUIDE_COLOUR = "#555555"


def make_curve_plot():
    """
    Draw the paper's curve (centre and band) against the old placeholder.

    Inputs: none.  Output: none (writes PLOT_PATH).
    """
    table = splash_model.fig2_table()
    angles_deg = np.linspace(0.0, 90.0, 901)
    centres = []
    lowers = []
    uppers = []
    placeholders = []
    for angle_deg in angles_deg:
        centres.append(splash_model.paper_splash_centre(angle_deg))
        lowers.append(splash_model.paper_splash_lower(angle_deg))
        uppers.append(splash_model.paper_splash_upper(angle_deg))
        placeholders.append(splash_model.placeholder_splash(angle_deg))

    figure, axes = plt.subplots(figsize=(8.0, 5.0))
    axes.fill_between(angles_deg, lowers, uppers, color=BAND_COLOUR, linewidth=0,
                      label="band edges (digitised, linear between points)")
    axes.plot(angles_deg, centres, color=CENTRE_COLOUR, linewidth=2.0,
              label="paper centre (used for the scores)")
    axes.plot(table["angle_deg"], table["centre"], "o", color=CENTRE_COLOUR, markersize=4,
              label="digitised centre points")
    axes.plot(angles_deg, placeholders, color=PLACEHOLDER_COLOUR, linewidth=2.0, linestyle="--",
              label="old PLACEHOLDER sin(angle)^4.32")
    axes.axvline(config.CRITICAL_ANGLE_DEG, color=GUIDE_COLOUR, linewidth=1.0, linestyle=":")
    axes.text(config.CRITICAL_ANGLE_DEG + 1.0, 1.05, "critical angle 30 deg", fontsize=9,
              color=GUIDE_COLOUR)

    axes.set_xlim(0.0, 90.0)
    axes.set_ylim(0.0, 1.15)
    axes.set_xticks(np.arange(0.0, 91.0, 10.0))
    axes.set_xlabel("impact angle (degrees)")
    axes.set_ylabel("relative splash Q*/Q*90")
    axes.set_title("Splash curve: Fig. 2 of Thurairajah et al. 2025, \"Theoretical - Medium Height "
                   "Medium Flow\" band,\ndigitised by hand; 0 below 13 deg, 1 at 90 deg", fontsize=10)
    axes.grid(True, color="#e6e6e6")
    axes.set_axisbelow(True)
    for side in ["top", "right"]:
        axes.spines[side].set_visible(False)
    axes.legend(loc="lower right", fontsize=9, frameon=False)
    figure.tight_layout()
    figure.savefig(PLOT_PATH, dpi=150)
    plt.close(figure)
    print("Saved " + PLOT_PATH)


def genes_of_row(table, row):
    """
    The 7 genes of one row of a table that has the gene columns.

    Inputs:
        table - a pandas DataFrame with columns config.GENE_NAMES.
        row   - the row number.
    Output: list of 7 gene values.
    """
    genes = []
    for gene_name in config.GENE_NAMES:
        genes.append(float(table[gene_name].iloc[row]))
    return genes


def designs_to_rescore():
    """
    Every design for Stage A, with where it came from.

    Inputs: none.
    Output: list of dictionaries with "name", "group" ("baseline", "GA" or
            "random"), "profile_x_m", "profile_z_m", and for GA designs the
            stored real scores "stored_splash" and "stored_miss".
    """
    designs = []
    for name, profile_x_m, profile_z_m in baseline_profiles():
        designs.append({"name": name, "group": "baseline",
                        "profile_x_m": profile_x_m, "profile_z_m": profile_z_m,
                        "stored_splash": STORED_BASELINE_SCORES[name][0],
                        "stored_miss": STORED_BASELINE_SCORES[name][1]})

    # The 10 verified GA designs, in table order.
    verified = pd.read_csv(VERIFIED_PATH)
    for row in range(len(verified)):
        profile_x_m, profile_z_m = chromosome.decode_chromosome(genes_of_row(verified, row))
        designs.append({"name": "GA design " + str(row), "group": "GA",
                        "profile_x_m": profile_x_m, "profile_z_m": profile_z_m,
                        "stored_splash": float(verified["real_splash_fraction"].iloc[row]),
                        "stored_miss": float(verified["real_miss_fraction"].iloc[row])})

    # The best random designs: the dataset's Pareto front (old curve, 300
    # users), 10 picked spread along it, as for the GA designs (D31).
    dataset = pd.read_csv(DATASET_PATH)
    objectives = dataset[["splash_fraction", "miss_fraction"]].to_numpy()
    row_numbers = np.arange(len(dataset)).reshape(-1, 1)
    front_rows, front_objectives = ga.merge_fronts([row_numbers], [objectives])
    picked = ga.pick_spread_designs(front_objectives, RANDOM_DESIGNS_TO_RESCORE)
    print("Dataset Pareto front: " + str(len(front_rows)) + " designs; picked "
          + str(len(picked)) + " spread along it")
    for pick in picked:
        row = int(front_rows[pick, 0])
        profile_x_m, profile_z_m = chromosome.decode_chromosome(genes_of_row(dataset, row))
        designs.append({"name": "random design " + str(int(dataset["design_id"].iloc[row])),
                        "group": "random",
                        "profile_x_m": profile_x_m, "profile_z_m": profile_z_m,
                        "stored_splash": None, "stored_miss": None})
    return designs


def score_one_design(profile_x_m, profile_z_m):
    """
    Simulate one design on the verification crowd and score it with every curve.

    Runs in a separate process, so it builds the crowd itself (the same
    crowd every time: same size and seed).

    Inputs:
        profile_x_m, profile_z_m - the profile, in metres.
    Output:
        dictionary: "miss_fraction", and "splash_<curve>" for every curve in
        CURVE_NAMES, plus "splash_from_evaluate" (the score evaluate_design()
        gave with config.SPLASH_CURVE, for a consistency check).
    """
    crowd = population.make_population(config.VERIFY_CROWD_SIZE, config.VERIFY_CROWD_SEED)
    scores = evaluate.evaluate_design(profile_x_m, profile_z_m, crowd)

    # Every user voids the same total volume, split into the dribble shares.
    total_volume = 0.0
    for user_number in range(len(crowd)):
        for share in config.DRIBBLE_VOLUME_SHARES:
            total_volume = total_volume + share

    result = {"miss_fraction": scores["miss_fraction"],
              "splash_from_evaluate": scores["splash_fraction"]}
    for curve_name in CURVE_NAMES:
        splash_volume = 0.0
        for stream_number in range(len(scores["angles_deg"])):
            angle_deg = scores["angles_deg"][stream_number]
            volume = scores["caught_volumes"][stream_number]
            splash_volume = splash_volume + volume * splash_model.splash_by_curve(angle_deg, curve_name)
        result["splash_" + curve_name] = splash_volume / total_volume
    return result


def beats_on_both(splash, miss, other_splash, other_miss):
    """
    Whether a design is strictly lower than another on both scores.

    Inputs: the two scores of each design.  Output: True or False.
    """
    return splash < other_splash and miss < other_miss


def main():
    """
    Draw the curve plot, rescore every design, check and print the table.

    Inputs: none.  Outputs: none (writes two files, prints).
    """
    # PRE-RUN CHECK: every placeholder this run depends on.
    print("PRE-RUN CHECK")
    warn_about_placeholders()
    print("Splash curve for the new scores: " + config.SPLASH_CURVE)
    print("Crowd: " + str(config.VERIFY_CROWD_SIZE) + " users, seed " + str(config.VERIFY_CROWD_SEED))
    print()

    make_curve_plot()
    designs = designs_to_rescore()

    # Score the designs, several at a time.
    jobs = []
    with concurrent.futures.ProcessPoolExecutor(max_workers=NUMBER_OF_WORKERS) as pool:
        for design in designs:
            jobs.append(pool.submit(score_one_design, design["profile_x_m"], design["profile_z_m"]))
        results = []
        for job in jobs:
            results.append(job.result())

    # Checks: the old curve gives back the stored scores; evaluate_design()
    # used the paper centre.
    largest_stored_difference = 0.0
    largest_evaluate_difference = 0.0
    for design_number in range(len(designs)):
        design = designs[design_number]
        result = results[design_number]
        difference = abs(result["splash_from_evaluate"] - result["splash_paper_centre"])
        largest_evaluate_difference = max(largest_evaluate_difference, difference)
        if design["stored_splash"] is not None:
            # Baselines are stored to 4 decimals; GA designs in full.
            difference = max(abs(result["splash_placeholder"] - design["stored_splash"]),
                             abs(result["miss_fraction"] - design["stored_miss"]))
            if design["group"] == "baseline":
                difference = max(0.0, difference - 0.00005)
            largest_stored_difference = max(largest_stored_difference, difference)
    print()
    print("CHECK old curve against stored Step 5 scores: largest difference "
          + str(largest_stored_difference) + (" - OK" if largest_stored_difference < 1e-9 else " - FAILED"))
    print("CHECK evaluate_design() used the paper centre: largest difference "
          + str(largest_evaluate_difference) + (" - OK" if largest_evaluate_difference < 1e-12 else " - FAILED"))

    # The baselines' scores, old and new.
    bowl = results[0]
    cornucopia = results[1]

    # Build and save the table.
    rows = []
    for design_number in range(len(designs)):
        result = results[design_number]
        old_splash = result["splash_placeholder"]
        new_splash = result["splash_paper_centre"]
        miss = result["miss_fraction"]
        rows.append({"design": designs[design_number]["name"],
                     "group": designs[design_number]["group"],
                     "old_splash_placeholder": old_splash,
                     "new_splash_paper_centre": new_splash,
                     "splash_paper_lower": result["splash_paper_lower"],
                     "splash_paper_upper": result["splash_paper_upper"],
                     "miss_fraction": miss,
                     "old_beats_bowl_on_both": beats_on_both(old_splash, miss, bowl["splash_placeholder"],
                                                             bowl["miss_fraction"]),
                     "old_beats_cornucopia_on_both": beats_on_both(old_splash, miss,
                                                                   cornucopia["splash_placeholder"],
                                                                   cornucopia["miss_fraction"]),
                     "new_beats_bowl_on_both": beats_on_both(new_splash, miss, bowl["splash_paper_centre"],
                                                             bowl["miss_fraction"]),
                     "new_beats_cornucopia_on_both": beats_on_both(new_splash, miss,
                                                                   cornucopia["splash_paper_centre"],
                                                                   cornucopia["miss_fraction"])})
    table = pd.DataFrame(rows)
    table.to_csv(TABLE_PATH, index=False)

    # Print the table.
    print()
    print("design               old splash  new splash   miss    beats bowl  beats Cornucopia")
    print("                     placeholder paper centre         old  new    old  new")
    for row in rows:
        print(row["design"].ljust(20)
              + str(round(row["old_splash_placeholder"], 4)).rjust(11)
              + str(round(row["new_splash_paper_centre"], 4)).rjust(12)
              + str(round(row["miss_fraction"], 4)).rjust(9)
              + ("yes" if row["old_beats_bowl_on_both"] else "no").rjust(7)
              + ("yes" if row["new_beats_bowl_on_both"] else "no").rjust(5)
              + ("yes" if row["old_beats_cornucopia_on_both"] else "no").rjust(7)
              + ("yes" if row["new_beats_cornucopia_on_both"] else "no").rjust(5))
    print("Saved " + TABLE_PATH)

    # Count how many designs in each group beat each baseline, new curve.
    for group in ["GA", "random"]:
        number_in_group = 0
        number_beat_bowl = 0
        number_beat_cornucopia = 0
        for row in rows:
            if row["group"] == group:
                number_in_group = number_in_group + 1
                if row["new_beats_bowl_on_both"]:
                    number_beat_bowl = number_beat_bowl + 1
                if row["new_beats_cornucopia_on_both"]:
                    number_beat_cornucopia = number_beat_cornucopia + 1
        print(group + " designs, paper centre: " + str(number_beat_bowl) + " of " + str(number_in_group)
              + " beat the bowl on both, " + str(number_beat_cornucopia) + " beat the Cornucopia on both")


if __name__ == "__main__":
    main()
