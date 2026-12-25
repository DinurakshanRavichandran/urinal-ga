"""
make_dataset.py - Step 3: the training dataset for the ML helper.

It makes config.DATASET_SIZE random valid designs (Latin hypercube, seed
config.DATASET_DESIGN_SEED), scores each with evaluate_design() on a fixed
crowd of config.DATASET_CROWD_SIZE users (seed config.POPULATION_SEED), and
saves one row per design to outputs/dataset.csv:
    design_id, the 7 genes, splash_fraction, miss_fraction, seconds

Stopping and restarting:
    Each row is added to the file as soon as its design is scored. If the run
    is stopped (e.g. Ctrl+C), running the script again makes exactly the same
    designs (same seed), skips the ones already in the file, and carries on.
    Before carrying on it checks that the saved genes match the designs it
    has just made; if they do not (e.g. config.py was changed), it stops, so
    two different datasets are never mixed in one file.

Run from the project folder with:
    python make_dataset.py          (score every design)
    python make_dataset.py 50       (only designs 0 to 49, e.g. for a first check)
"""

import os
import sys
import time

import pandas as pd

import config
from run_step1 import warn_about_placeholders
from src import chromosome
from src import evaluate
from src import population
from src import sampling

OUTPUT_PATH = os.path.join("outputs", "dataset.csv")
COLUMN_NAMES = (["design_id"] + config.GENE_NAMES
                + ["splash_fraction", "miss_fraction", "seconds"])

# Largest difference allowed between a saved gene and the regenerated one.
# [NUMERICAL] genes are saved with full precision, so they should match exactly;
# this only allows for the last digit of rounding.
GENE_MATCH_TOLERANCE = 1e-9

# How often to print progress, in designs.
PROGRESS_EVERY = 50


def read_saved_rows(path):
    """
    Read the designs already saved by an earlier run.

    Input:
        path - path of the CSV file.
    Output:
        a pandas DataFrame of the saved rows (empty if the file does not exist).
    """
    if not os.path.exists(path):
        return pd.DataFrame(columns=COLUMN_NAMES)
    # "round_trip" reads every number back exactly as it was written. The
    # default reader can be wrong in the last digit (about 1e-17).
    return pd.read_csv(path, float_precision="round_trip")


def check_saved_rows_match(saved_rows, designs):
    """
    Stop the program if the saved genes do not match the regenerated designs.

    Inputs:
        saved_rows - DataFrame from read_saved_rows().
        designs    - list of designs from sampling.make_valid_designs().
    Output: none. Raises SystemExit with a message if anything does not match.
    """
    for row_index in range(len(saved_rows)):
        design_id = int(saved_rows["design_id"][row_index])
        if design_id >= len(designs):
            raise SystemExit("Saved design " + str(design_id) + " does not exist in this run. "
                             "Was DATASET_SIZE changed? Move or delete " + OUTPUT_PATH + ".")
        for gene_index in range(len(config.GENE_NAMES)):
            saved_value = saved_rows[config.GENE_NAMES[gene_index]][row_index]
            new_value = designs[design_id][gene_index]
            if abs(saved_value - new_value) > GENE_MATCH_TOLERANCE:
                raise SystemExit("Saved design " + str(design_id) + " has different genes from "
                                 "this run. Was config.py changed? Move or delete "
                                 + OUTPUT_PATH + " to start again.")


def append_row(path, values):
    """
    Add one row to the end of the CSV file, and close the file straight away
    so the row is safely on disk even if the program is stopped next.

    Inputs:
        path   - path of the CSV file.
        values - list of numbers, in the order of COLUMN_NAMES.
    Output: none (writes to the file).
    """
    text_values = []
    for value in values:
        # str(float(...)) writes every digit needed to read the number back exactly.
        text_values.append(str(float(value)))
    text_values[0] = str(int(values[0]))  # the design id is a whole number
    with open(path, "a") as csv_file:
        csv_file.write(",".join(text_values) + "\n")


def main(number_to_score):
    """
    Score designs 0 to number_to_score - 1, skipping any already saved.

    Input:
        number_to_score - how many designs (from the start of the list) to
                          have in the file when this run ends.
    Output: none (appends rows to outputs/dataset.csv and prints progress).
    """
    warn_about_placeholders()

    # The same designs and the same crowd every time (fixed seeds).
    print("Making " + str(config.DATASET_SIZE) + " valid designs (seed "
          + str(config.DATASET_DESIGN_SEED) + ")...")
    designs, number_checked = sampling.make_valid_designs(config.DATASET_SIZE,
                                                          config.DATASET_DESIGN_SEED)
    print("    " + str(number_checked) + " checked, " + str(number_checked - len(designs))
          + " rejected by the constraints")
    crowd = population.make_population(config.DATASET_CROWD_SIZE, config.POPULATION_SEED)
    print("Crowd: " + str(len(crowd)) + " users (seed " + str(config.POPULATION_SEED) + ")")

    # Find what an earlier run already saved, and check it matches.
    os.makedirs("outputs", exist_ok=True)
    saved_rows = read_saved_rows(OUTPUT_PATH)
    check_saved_rows_match(saved_rows, designs)
    saved_ids = set()
    for row_index in range(len(saved_rows)):
        saved_ids.add(int(saved_rows["design_id"][row_index]))
    print(str(len(saved_ids)) + " designs already saved in " + OUTPUT_PATH)

    # Start a new file with a header line if there is none yet.
    if not os.path.exists(OUTPUT_PATH):
        with open(OUTPUT_PATH, "w") as csv_file:
            csv_file.write(",".join(COLUMN_NAMES) + "\n")

    # Score every design that is not saved yet.
    number_scored = 0
    block_start_time_s = time.perf_counter()
    for design_id in range(number_to_score):
        if design_id in saved_ids:
            continue

        genes = designs[design_id]
        start_time_s = time.perf_counter()
        profile_x_m, profile_z_m = chromosome.decode_chromosome(genes)
        scores = evaluate.evaluate_design(profile_x_m, profile_z_m, crowd)
        elapsed_s = time.perf_counter() - start_time_s

        append_row(OUTPUT_PATH, [design_id] + genes
                   + [scores["splash_fraction"], scores["miss_fraction"], elapsed_s])
        number_scored = number_scored + 1

        # Progress report every PROGRESS_EVERY designs scored in this run.
        if number_scored % PROGRESS_EVERY == 0:
            block_time_s = time.perf_counter() - block_start_time_s
            seconds_per_design = block_time_s / PROGRESS_EVERY
            number_left = number_to_score - (len(saved_ids) + number_scored)
            print("    " + str(len(saved_ids) + number_scored) + " of " + str(number_to_score)
                  + " saved; " + str(round(seconds_per_design, 2)) + " s per design; about "
                  + str(round(number_left * seconds_per_design / 60.0, 1)) + " min left")
            block_start_time_s = time.perf_counter()

    print("Done: scored " + str(number_scored) + " designs in this run; "
          + OUTPUT_PATH + " now holds " + str(len(saved_ids) + number_scored) + " designs.")


# Only run main() when this file is run directly (not when it is imported).
if __name__ == "__main__":
    # Optional number on the command line: score only the first N designs.
    number_to_score = config.DATASET_SIZE
    if len(sys.argv) > 1:
        number_to_score = int(sys.argv[1])
        if number_to_score > config.DATASET_SIZE:
            number_to_score = config.DATASET_SIZE
    main(number_to_score)
