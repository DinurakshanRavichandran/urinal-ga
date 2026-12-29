"""
run_step2.py - Step 2: test one urinal shape on a simulated crowd of users.

It scores the two baselines from Step 1, the commercial bowl and the
Cornucopia, on the same crowd of config.POPULATION_SIZE users (fixed seed
config.POPULATION_SEED). Each user's void is split into dribble slices, so
each design is tested on POPULATION_SIZE x (number of slices) streams.

For each design it prints:
    splash_fraction - volume-weighted relative splash (0 to 1, lower is better)
    miss_fraction   - share of the volume not caught (0 to 1, lower is better)
    the time taken to score the design.
It also saves outputs/step2_scores.png: a histogram of impact angles for each
design, with a line at the critical angle.

Run from the project folder with:
    python run_step2.py
"""

import os
import time

import matplotlib
matplotlib.use("Agg")  # draw to a file only; no window needed
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

import config
from run_step1 import splash_free_for_display
from run_step1 import warn_about_placeholders
from src import evaluate
from src import geometry
from src import population

# One colour per design, always in this order (bowl first, Cornucopia second).
BOWL_COLOUR = "#257de0"
CORNUCOPIA_COLOUR = "#f47230"
CRITICAL_LINE_COLOUR = "#191919"


def count_splash_free(angles_deg):
    """
    Count how many caught streams hit at or below the critical angle.

    Uses the same small display tolerance as run_step1.py, because the
    Cornucopia's angles come out a tiny bit over 30 degrees.

    Input:
        angles_deg - list of impact angles, in degrees.
    Output:
        number of angles that count as splash-free.
    """
    number_splash_free = 0
    for angle_deg in angles_deg:
        if splash_free_for_display(angle_deg):
            number_splash_free = number_splash_free + 1
    return number_splash_free


def plot_angle_histogram(axes, angles_deg, colour, title):
    """
    Draw a histogram of impact angles on one set of axes, with a line at the
    critical angle.

    Inputs:
        axes       - the matplotlib axes to draw on.
        angles_deg - list of impact angles of caught streams, in degrees.
        colour     - bar colour.
        title      - text shown above the axes.
    Output: none (draws on the axes).
    """
    # Bins 2 degrees wide, from 0 to 90 degrees.
    bin_edges_deg = np.arange(0.0, 92.0, 2.0)
    axes.hist(angles_deg, bins=bin_edges_deg, color=colour, rwidth=0.85)

    # Dashed line at the critical angle, labelled in text.
    axes.axvline(config.CRITICAL_ANGLE_DEG, color=CRITICAL_LINE_COLOUR,
                 linestyle="--", linewidth=1.5)
    axes.text(config.CRITICAL_ANGLE_DEG - 1.0, 0.95,
              str(int(config.CRITICAL_ANGLE_DEG)) + " deg\ncritical angle",
              transform=axes.get_xaxis_transform(), ha="right", va="top", fontsize=8)

    axes.set_xlim(0.0, 90.0)
    axes.set_ylabel("caught streams")
    axes.set_title(title, fontsize=10, loc="left")
    axes.grid(True, axis="y", color="#e6e6e6")
    axes.set_axisbelow(True)


def main():
    """
    Score both baselines on the same crowd, print the scores and timing, and
    save the histogram plot.

    Inputs: none.  Outputs: none (prints a table, writes outputs/step2_scores.png).
    """
    warn_about_placeholders()

    # The two designs to compare.
    control_offsets_m, lip_height_m, top_height_m = geometry.baseline_bowl_offsets()
    bowl_x_m, bowl_z_m = geometry.build_profile(control_offsets_m, lip_height_m, top_height_m)
    cornucopia_x_m, cornucopia_z_m = geometry.cornucopia_profile_crowd()
    design_names = ["Baseline bowl", "Cornucopia"]
    design_profiles = [(bowl_x_m, bowl_z_m), (cornucopia_x_m, cornucopia_z_m)]
    design_colours = [BOWL_COLOUR, CORNUCOPIA_COLOUR]

    # One crowd, made once with the fixed seed, used for BOTH designs.
    crowd = population.make_population(config.POPULATION_SIZE, config.POPULATION_SEED)
    print("Crowd: " + str(len(crowd)) + " users (seed " + str(config.POPULATION_SEED) + "), "
          + str(len(config.DRIBBLE_FLOW_FRACTIONS)) + " dribble slices each")
    print()

    # Score each design and time how long it takes.
    rows = []
    all_scores = []
    for design_index in range(len(design_names)):
        profile = design_profiles[design_index]
        start_time_s = time.perf_counter()
        scores = evaluate.evaluate_design(profile[0], profile[1], crowd)
        elapsed_s = time.perf_counter() - start_time_s
        all_scores.append(scores)

        number_caught = len(scores["angles_deg"])
        row = {
            "design": design_names[design_index],
            "splash_fraction": round(scores["splash_fraction"], 4),
            "miss_fraction": round(scores["miss_fraction"], 4),
            "streams": scores["number_of_streams"],
            "caught": number_caught,
            "caught_at_or_below_30deg": count_splash_free(scores["angles_deg"]),
            "seconds": round(elapsed_s, 1),
            "ms_per_stream": round(1000.0 * elapsed_s / scores["number_of_streams"], 2),
        }
        rows.append(row)

    print("Scores (both 0 to 1, lower is better):")
    print(pd.DataFrame(rows).to_string(index=False))
    print()

    # One histogram per design, stacked, sharing the same angle axis.
    figure, all_axes = plt.subplots(len(design_names), 1, figsize=(7.0, 6.0), sharex=True)
    for design_index in range(len(design_names)):
        scores = all_scores[design_index]
        title = (design_names[design_index]
                 + ": splash_fraction " + str(round(scores["splash_fraction"], 3))
                 + ", miss_fraction " + str(round(scores["miss_fraction"], 3))
                 + " (" + str(len(scores["angles_deg"])) + " caught streams)")
        plot_angle_histogram(all_axes[design_index], scores["angles_deg"],
                             design_colours[design_index], title)
    all_axes[len(design_names) - 1].set_xlabel("impact angle (degrees)")
    figure.suptitle("Step 2: impact angles on a crowd of " + str(config.POPULATION_SIZE)
                    + " users\nplaceholder values in config.py - not final results")

    # Save the figure into the outputs folder (create the folder if needed).
    os.makedirs("outputs", exist_ok=True)
    output_path = os.path.join("outputs", "step2_scores.png")
    figure.savefig(output_path, dpi=150, bbox_inches="tight")
    print("Saved plot to " + output_path)


# Only run main() when this file is run directly (not when it is imported).
if __name__ == "__main__":
    main()
