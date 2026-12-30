"""
make_final_figures.py - the two final figures for the report.

1. outputs/final_profiles.png: side profiles of GA designs 1 and 2 (rows 1
   and 2 of outputs/step5_verified.csv) next to the baseline bowl and the
   crowd Cornucopia. On each, the PEAK-flow streams of the first
   FIGURE_USERS users of the verification crowd (seed config.VERIFY_CROWD_SEED),
   each aimed exactly as in evaluate.py (aim plus aim error). Colours as in
   Step 1: green = caught at or below 30 degrees, red = caught above,
   grey = missed. Dribble slices are not drawn, to keep the plot readable.
2. outputs/ga_convergence.png: for GA seed config.GA_SEEDS[0], the best
   predicted splash_fraction and the best predicted miss_fraction among the
   valid designs of each generation.

Needs outputs/dataset.csv (all designs) and outputs/step5_verified.csv
(from run_step5.py). Run from the project folder with:
    python make_final_figures.py
"""

import os

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.lines import Line2D
import pandas as pd

import config
from run_step1 import BAD_COLOUR
from run_step1 import GOOD_COLOUR
from run_step1 import MISSED_COLOUR
from run_step1 import plot_streams
from run_step1 import splash_free_for_display
from run_step1 import warn_about_placeholders
from score_baselines import baseline_profiles
from src import aiming
from src import chromosome
from src import ga
from src import population
from src import simulator
from src import stream
from src import surrogate
from src import users

DATASET_PATH = os.path.join("outputs", "dataset.csv")
VERIFIED_PATH = os.path.join("outputs", "step5_verified.csv")
PROFILES_PATH = os.path.join("outputs", "final_profiles.png")
CONVERGENCE_PATH = os.path.join("outputs", "ga_convergence.png")

# How many users' streams to draw on each profile, and which verified
# designs to show. [NUMERICAL] our choice: enough streams to see a pattern,
# few enough to see each one.
FIGURE_USERS = 20
DESIGN_ROWS = [1, 2]

# Convergence plot colours: the project's blue for splash, orange for miss.
SPLASH_COLOUR = "#257de0"
MISS_COLOUR = "#f47230"
GRID_COLOUR = "#e6e6e6"


def peak_streams(profile_x_m, profile_z_m, crowd):
    """
    Each user's aimed peak-flow stream on one profile, as evaluate.py makes it.

    Inputs:
        profile_x_m, profile_z_m - the urinal profile, in metres.
        crowd                    - list of users from population.make_population().
    Output:
        list of stream dictionaries for run_step1.plot_streams(): "x_m",
        "z_m" (the path, metres) and "result" (from simulator.simulate()).
    """
    front_cm = simulator.urinal_front_m(profile_x_m) / config.CM_TO_M
    target_x_m, target_z_m = aiming.aim_target_point(profile_x_m, profile_z_m)
    surfaces = simulator.build_surfaces(profile_x_m, profile_z_m)

    streams = []
    for user in crowd:
        # Stand, aim and add the aim error, exactly as evaluate_design() does.
        distance_from_wall_cm = front_cm + user["standing_distance_cm"]
        best_angle_deg, method = aiming.choose_aim_angle_deg(user["inseam_height_cm"],
                                                             distance_from_wall_cm,
                                                             user["flow_rate_l_per_min"],
                                                             user["outlet_diameter_mm"],
                                                             profile_x_m, profile_z_m, surfaces,
                                                             target_x_m, target_z_m)
        aim_angle_deg = best_angle_deg + user["aim_error_deg"]
        peak_user = users.make_user(user["inseam_height_cm"], distance_from_wall_cm,
                                    user["flow_rate_l_per_min"], aim_angle_deg)
        stream_x_m, stream_z_m = stream.stream_trajectory(peak_user, user["outlet_diameter_mm"])
        result = simulator.simulate(stream_x_m, stream_z_m, profile_x_m, profile_z_m)
        streams.append({"x_m": stream_x_m, "z_m": stream_z_m, "result": result})
    return streams


def count_results(streams):
    """
    Count caught-at-or-below-30, caught-above and missed streams.

    Inputs:
        streams - list of stream dictionaries from peak_streams().
    Outputs:
        number_good, number_bad, number_missed (integers).
    """
    number_good = 0
    number_bad = 0
    number_missed = 0
    for one_stream in streams:
        result = one_stream["result"]
        if result["result"] == "missed":
            number_missed = number_missed + 1
        elif splash_free_for_display(result["angle_deg"]):
            number_good = number_good + 1
        else:
            number_bad = number_bad + 1
    return number_good, number_bad, number_missed


def make_profiles_figure():
    """
    Draw the four profiles with their streams and save PROFILES_PATH.

    Inputs: none.  Outputs: none (writes the file).
    """
    verified = pd.read_csv(VERIFIED_PATH)
    crowd = population.make_population(FIGURE_USERS, config.VERIFY_CROWD_SEED)

    # The four designs: the two GA designs, then the two baselines.
    panels = []
    for row in DESIGN_ROWS:
        genes = []
        for gene_name in config.GENE_NAMES:
            genes.append(verified[gene_name][row])
        profile_x_m, profile_z_m = chromosome.decode_chromosome(genes)
        title = ("GA design " + str(row) + "\nsplash " + str(round(verified["real_splash_fraction"][row], 3))
                 + ", miss " + str(round(verified["real_miss_fraction"][row], 3)))
        panels.append((title, profile_x_m, profile_z_m))
    for name, profile_x_m, profile_z_m in baseline_profiles():
        panels.append((name + "\n(baseline)", profile_x_m, profile_z_m))

    figure, all_axes = plt.subplots(1, len(panels), figsize=(16.0, 7.2), sharey=True)
    for panel_number in range(len(panels)):
        title, profile_x_m, profile_z_m = panels[panel_number]
        streams = peak_streams(profile_x_m, profile_z_m, crowd)
        number_good, number_bad, number_missed = count_results(streams)
        title = (title + "\n" + str(number_good) + " at <= 30 deg, " + str(number_bad) + " at > 30 deg,\n"
                 + str(number_missed) + " missed (of " + str(FIGURE_USERS) + " peak streams)")
        axes = all_axes[panel_number]
        plot_streams(axes, profile_x_m, profile_z_m, streams, title)
        # Wider than Step 1: users stand 10 to 30 cm in front of the front edge.
        axes.set_xlim(-0.05, 0.75)
        axes.set_xlabel("distance from wall (m)")
    all_axes[0].set_ylabel("height above floor (m)")

    critical_text = str(int(config.CRITICAL_ANGLE_DEG)) + " deg"
    legend_lines = [
        Line2D([0], [0], color=GOOD_COLOUR, linestyle="-", marker="o", label="caught, angle <= " + critical_text),
        Line2D([0], [0], color=BAD_COLOUR, linestyle="--", marker="o", label="caught, angle > " + critical_text),
        Line2D([0], [0], color=MISSED_COLOUR, linestyle=":", marker="x", label="missed"),
    ]
    figure.legend(handles=legend_lines, loc="lower center", ncol=3, fontsize=9,
                  bbox_to_anchor=(0.5, 0.0), frameon=False)
    figure.suptitle("Two GA designs and the baselines: peak streams of " + str(FIGURE_USERS)
                    + " new users (seed " + str(config.VERIFY_CROWD_SEED) + ")\n"
                    + "GA designs' splash and miss: real scores on 1000 new users, all slices; "
                    + "placeholder values - not final results")
    figure.tight_layout(rect=(0.0, 0.06, 1.0, 0.94))
    figure.savefig(PROFILES_PATH, dpi=150)
    plt.close(figure)
    print("Saved " + PROFILES_PATH)


def make_convergence_figure():
    """
    Run one GA seed with a record per generation and save CONVERGENCE_PATH.

    Inputs: none.  Outputs: none (writes the file).
    Two panels, one per objective, because their scales differ.
    """
    genes, scores = surrogate.load_dataset(DATASET_PATH)
    forests = surrogate.train_surrogate(genes, scores, config.SURROGATE_SEED)
    seed = config.GA_SEEDS[0]
    history = ga.run_nsga2_with_history(forests, seed, config.GA_POPULATION_SIZE,
                                        config.GA_GENERATIONS)

    generations = []
    best_splash = []
    best_miss = []
    for generation in range(len(history)):
        generations.append(generation + 1)
        best_splash.append(history[generation][0])
        best_miss.append(history[generation][1])

    figure, all_axes = plt.subplots(1, 2, figsize=(11.0, 4.2))
    panels = [(all_axes[0], best_splash, SPLASH_COLOUR, "best predicted splash_fraction"),
              (all_axes[1], best_miss, MISS_COLOUR, "best predicted miss_fraction")]
    for axes, values, colour, label in panels:
        axes.plot(generations, values, color=colour, linewidth=2.0)
        axes.set_xlabel("generation")
        axes.set_ylabel(label)
        axes.annotate(str(round(values[len(values) - 1], 4)),
                      (generations[len(generations) - 1], values[len(values) - 1]),
                      textcoords="offset points", xytext=(-4, 6), ha="right", fontsize=9)
        axes.grid(True, color=GRID_COLOUR)
        axes.set_axisbelow(True)
        for side in ["top", "right"]:
            axes.spines[side].set_visible(False)
    figure.suptitle("NSGA-II convergence, seed " + str(seed) + " (" + str(config.GA_POPULATION_SIZE)
                    + " designs per generation; valid designs only; surrogate predictions)")
    figure.tight_layout()
    figure.savefig(CONVERGENCE_PATH, dpi=150)
    plt.close(figure)

    # Print where each objective stopped improving, for the summary.
    for name, values in [("splash", best_splash), ("miss", best_miss)]:
        final = values[len(values) - 1]
        first_within = len(values)
        for generation in range(len(values)):
            if abs(values[generation] - final) <= 0.001:
                first_within = generation + 1
                break
        print("Best predicted " + name + ": generation 1 " + str(round(values[0], 4)) + ", generation "
              + str(len(values)) + " " + str(round(final, 4)) + "; within 0.001 of the end from generation "
              + str(first_within))
    print("Saved " + CONVERGENCE_PATH)


def main():
    """
    Make both figures.

    Inputs: none.  Outputs: none (writes both files).
    """
    warn_about_placeholders()
    make_profiles_figure()
    make_convergence_figure()


if __name__ == "__main__":
    main()
