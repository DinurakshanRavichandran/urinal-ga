"""
check_crowd_size.py - is a crowd of 300 users big enough?

The dataset (make_dataset.py) scores each design on DATASET_CROWD_SIZE (300)
users to save time, instead of the POPULATION_SIZE (1000) used in Step 2.
This script scores CROWD_CHECK_DESIGNS (20) random valid designs on both
crowds and prints how much the scores differ.

Both crowds use the same seed, so the 300-user crowd is exactly the first 300
users of the 1000-user crowd. The difference therefore shows only the effect
of using fewer users.

What to look for:
    - the differences should be small compared with how much the scores vary
      from one design to another (otherwise 300 users cannot tell designs apart);
    - the designs should come out in nearly the same order on both crowds
      (Spearman rank correlation close to 1), because the GA and the ML
      helper mostly need to know which design is better.

Run from the project folder with:
    python check_crowd_size.py
"""

import time

import numpy as np
import pandas as pd
from scipy import stats

import config
from src import chromosome
from src import evaluate
from src import population
from src import sampling


def main():
    """
    Score the same random designs on 300 and on 1000 users and compare.

    Inputs: none.  Outputs: none (prints a table and a summary).
    """
    designs, number_checked = sampling.make_valid_designs(config.CROWD_CHECK_DESIGNS,
                                                          config.CROWD_CHECK_SEED)
    small_crowd = population.make_population(config.DATASET_CROWD_SIZE, config.POPULATION_SEED)
    large_crowd = population.make_population(config.POPULATION_SIZE, config.POPULATION_SEED)
    small_text = str(config.DATASET_CROWD_SIZE)
    large_text = str(config.POPULATION_SIZE)
    print("Comparing " + str(len(designs)) + " random valid designs (seed "
          + str(config.CROWD_CHECK_SEED) + ") on " + small_text + " and " + large_text + " users")
    print()

    # Score every design on both crowds.
    rows = []
    small_splash = []
    large_splash = []
    small_miss = []
    large_miss = []
    start_time_s = time.perf_counter()
    for design_index in range(len(designs)):
        profile_x_m, profile_z_m = chromosome.decode_chromosome(designs[design_index])
        small_scores = evaluate.evaluate_design(profile_x_m, profile_z_m, small_crowd)
        large_scores = evaluate.evaluate_design(profile_x_m, profile_z_m, large_crowd)

        small_splash.append(small_scores["splash_fraction"])
        large_splash.append(large_scores["splash_fraction"])
        small_miss.append(small_scores["miss_fraction"])
        large_miss.append(large_scores["miss_fraction"])
        rows.append({
            "design": design_index,
            "splash_" + small_text: round(small_scores["splash_fraction"], 4),
            "splash_" + large_text: round(large_scores["splash_fraction"], 4),
            "splash_diff": round(small_scores["splash_fraction"] - large_scores["splash_fraction"], 4),
            "miss_" + small_text: round(small_scores["miss_fraction"], 4),
            "miss_" + large_text: round(large_scores["miss_fraction"], 4),
            "miss_diff": round(small_scores["miss_fraction"] - large_scores["miss_fraction"], 4),
        })
    elapsed_s = time.perf_counter() - start_time_s

    print(pd.DataFrame(rows).to_string(index=False))
    print()

    # Summary for each score: size of the differences, compared with how
    # much the score varies between designs, and whether the order is kept.
    score_names = ["splash_fraction", "miss_fraction"]
    small_lists = [small_splash, small_miss]
    large_lists = [large_splash, large_miss]
    for score_index in range(len(score_names)):
        small_values = np.array(small_lists[score_index])
        large_values = np.array(large_lists[score_index])
        differences = np.abs(small_values - large_values)
        spread_between_designs = np.std(large_values)
        rank_correlation, p_value = stats.spearmanr(small_values, large_values)

        print(score_names[score_index] + ":")
        print("    mean |difference|               = " + str(round(np.mean(differences), 4)))
        print("    max  |difference|               = " + str(round(np.max(differences), 4)))
        print("    spread between designs (sd)     = " + str(round(spread_between_designs, 4)))
        print("    max difference / spread         = "
              + str(round(np.max(differences) / spread_between_designs, 3)))
        print("    Spearman rank correlation       = " + str(round(rank_correlation, 4)))
    print()
    print("Time: " + str(round(elapsed_s, 1)) + " s for " + str(len(designs)) + " designs on both crowds")


# Only run main() when this file is run directly (not when it is imported).
if __name__ == "__main__":
    main()
