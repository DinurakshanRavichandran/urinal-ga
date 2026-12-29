"""
check_aiming.py - does the projectile formula aim like the angle search?

Takes 150 users: the first 30 users of the crowd (seed 42) on 5 profiles (the
baseline bowl, the crowd Cornucopia and 3 random valid designs). For each
user it works out the formula's angle (aiming.aim_by_formula) and sorts him
into one of three groups:
    out of reach - the formula has no answer (the stream is too slow);
    blocked      - in reach, but the formula's peak stream is not caught by
                   the urinal (something is in the way);
    clear        - in reach and caught.
For the clear users (the only ones the hybrid aim, aiming.choose_aim_angle_deg,
aims by the formula) it checks:
    - the landing gate: how many formula-aimed peak streams land within
      LANDING_TOLERANCE_M of the target (PASS if at least REQUIRED_SHARE do);
    - for information: how many agree with the 1 degree search
      (aiming.aim_by_search) within 1 degree.

Run from the project folder with:
    python check_aiming.py
"""

import math
import time

import config
from src import aiming
from src import chromosome
from src import geometry
from src import population
from src import sampling
from src import simulator
from src import stream
from src import users

# Users per profile; how close to the target a formula-aimed stream must
# land, in metres; and the share of clear users that must land that close.
USERS_PER_PROFILE = 30
LANDING_TOLERANCE_M = 0.02
REQUIRED_SHARE = 0.95


def check_profiles():
    """
    The 5 profiles used by the check.

    Inputs: none.
    Output: list of (name, profile_x_m, profile_z_m), profiles in metres.
    """
    control_offsets_m, lip_height_m, top_height_m = geometry.baseline_bowl_offsets()
    bowl_x_m, bowl_z_m = geometry.build_profile(control_offsets_m, lip_height_m, top_height_m)
    cornucopia_x_m, cornucopia_z_m = geometry.cornucopia_profile_crowd()
    profiles = [("bowl", bowl_x_m, bowl_z_m), ("cornucopia", cornucopia_x_m, cornucopia_z_m)]

    designs, number_checked = sampling.make_valid_designs(3, config.DATASET_DESIGN_SEED)
    for design_number in range(len(designs)):
        profile_x_m, profile_z_m = chromosome.decode_chromosome(designs[design_number])
        profiles.append(("design " + str(design_number), profile_x_m, profile_z_m))
    return profiles


def main():
    """
    Count the groups and the agreement, and print them with a pass/fail line.

    Inputs: none.  Outputs: none (prints the counts).
    """
    start_s = time.time()
    crowd = population.make_population(USERS_PER_PROFILE, config.POPULATION_SEED)

    number_out_of_reach = 0
    number_blocked = 0
    number_clear = 0
    number_on_target = 0
    number_agree = 0
    largest_difference_deg = 0.0
    for name, profile_x_m, profile_z_m in check_profiles():
        surfaces = simulator.build_surfaces(profile_x_m, profile_z_m)
        target_x_m, target_z_m = aiming.aim_target_point(profile_x_m, profile_z_m)
        front_cm = simulator.urinal_front_m(profile_x_m) / config.CM_TO_M

        for user in crowd:
            distance_from_wall_cm = front_cm + user["standing_distance_cm"]
            formula_deg, in_reach = aiming.aim_by_formula(user["inseam_height_cm"],
                                                          distance_from_wall_cm,
                                                          user["flow_rate_l_per_min"],
                                                          user["outlet_diameter_mm"],
                                                          target_x_m, target_z_m)
            if not in_reach:
                number_out_of_reach = number_out_of_reach + 1
                continue

            # Is the formula's peak stream caught? If not, its path is blocked.
            aimed_user = users.make_user(user["inseam_height_cm"], distance_from_wall_cm,
                                         user["flow_rate_l_per_min"], formula_deg)
            stream_x_m, stream_z_m = stream.stream_trajectory(aimed_user, user["outlet_diameter_mm"])
            result = simulator.simulate(stream_x_m, stream_z_m, profile_x_m, profile_z_m)
            if result["result"] != "caught":
                number_blocked = number_blocked + 1
                continue

            # Clear: does the stream land near the target? Then compare with the search.
            number_clear = number_clear + 1
            landing_error_m = math.hypot(result["hit_x_m"] - target_x_m, result["hit_z_m"] - target_z_m)
            if landing_error_m <= LANDING_TOLERANCE_M:
                number_on_target = number_on_target + 1
            search_deg = aiming.aim_by_search(user["inseam_height_cm"], distance_from_wall_cm,
                                              user["flow_rate_l_per_min"], user["outlet_diameter_mm"],
                                              surfaces, target_x_m, target_z_m)
            difference_deg = abs(search_deg - formula_deg)
            if difference_deg <= 1.0:
                number_agree = number_agree + 1
            if difference_deg > largest_difference_deg:
                largest_difference_deg = difference_deg

    total = number_out_of_reach + number_blocked + number_clear
    print("Users checked:            " + str(total))
    print("  out of reach:           " + str(number_out_of_reach))
    print("  in reach, blocked:      " + str(number_blocked))
    print("  in reach, clear:        " + str(number_clear))
    share_on_target = 0.0
    share_agree = 0.0
    if number_clear > 0:
        share_on_target = number_on_target / number_clear
        share_agree = number_agree / number_clear
    print("Landing gate: clear users whose formula stream lands within "
          + str(round(100.0 * LANDING_TOLERANCE_M)) + " cm of the target: " + str(number_on_target)
          + " of " + str(number_clear) + " (" + str(round(100.0 * share_on_target, 1)) + "%)")
    if share_on_target >= REQUIRED_SHARE:
        print("PASS: at least " + str(round(100.0 * REQUIRED_SHARE)) + "% land on the target")
    else:
        print("FAIL: fewer than " + str(round(100.0 * REQUIRED_SHARE)) + "% land on the target")
    print("For information: formula and search agree within 1 deg for " + str(number_agree)
          + " of " + str(number_clear) + " (" + str(round(100.0 * share_agree, 1)) + "%);"
          + " largest difference " + str(round(largest_difference_deg, 2)) + " deg")
    print("Time: " + str(round(time.time() - start_s, 1)) + " s")


if __name__ == "__main__":
    main()
