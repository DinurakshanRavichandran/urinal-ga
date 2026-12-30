"""
score_baselines.py - score the two baselines on the dataset's crowd.

Scores the baseline bowl and the crowd Cornucopia on the same crowd as
make_dataset.py (the first config.DATASET_CROWD_SIZE users, seed
config.POPULATION_SEED), so the designs in outputs/dataset.csv can be
compared with them. Prints splash_fraction, miss_fraction and the time.

run_step5.py reuses baseline_profiles() and score_baselines() on its own
verification crowd.

Run from the project folder with:
    python score_baselines.py
"""

import time

import config
from run_step1 import warn_about_placeholders
from src import evaluate
from src import geometry
from src import population


def baseline_profiles():
    """
    The two baselines, as profiles.

    Inputs: none.
    Output: list of (name, profile_x_m, profile_z_m), in metres: the baseline
            bowl, then the Cornucopia traced for the crowd.
    """
    control_offsets_m, lip_height_m, top_height_m = geometry.baseline_bowl_offsets()
    bowl_x_m, bowl_z_m = geometry.build_profile(control_offsets_m, lip_height_m, top_height_m)
    cornucopia_x_m, cornucopia_z_m = geometry.cornucopia_profile_crowd()
    return [("Baseline bowl", bowl_x_m, bowl_z_m),
            ("Cornucopia", cornucopia_x_m, cornucopia_z_m)]


def score_baselines(crowd):
    """
    Score both baselines on a crowd with the real simulator.

    Inputs:
        crowd - list of users from population.make_population().
    Output:
        list of dictionaries, one per baseline: "name", "splash_fraction",
        "miss_fraction" (fractions, 0 to 1, lower is better) and "seconds".
    """
    results = []
    for name, profile_x_m, profile_z_m in baseline_profiles():
        start_s = time.perf_counter()
        scores = evaluate.evaluate_design(profile_x_m, profile_z_m, crowd)
        results.append({"name": name,
                        "splash_fraction": scores["splash_fraction"],
                        "miss_fraction": scores["miss_fraction"],
                        "seconds": time.perf_counter() - start_s})
    return results


def main():
    """
    Score both baselines on the dataset's crowd and print the scores.

    Inputs: none.  Outputs: none (prints).
    """
    warn_about_placeholders()
    crowd = population.make_population(config.DATASET_CROWD_SIZE, config.POPULATION_SEED)
    print("Crowd: " + str(len(crowd)) + " users (seed " + str(config.POPULATION_SEED) + ")")
    for result in score_baselines(crowd):
        print(result["name"] + ": splash_fraction " + str(round(result["splash_fraction"], 4))
              + ", miss_fraction " + str(round(result["miss_fraction"], 4))
              + " (" + str(round(result["seconds"], 1)) + " s)")


if __name__ == "__main__":
    main()
