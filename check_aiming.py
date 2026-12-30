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
It prints:
    - the share of users out of reach;
    - for every in-reach user whose angle was not clipped to the allowed
      range (AIM_MIN_DEG to AIM_MAX_DEG), how close the formula's peak
      stream passes to the target in free flight (ignoring the urinal). This
      checks the formula itself: it should be about 1 mm or less. Clipped
      users are counted separately: by design they cannot hit the target;
    - for information, for the clear users (the only ones the hybrid aim,
      aiming.choose_aim_angle_deg, aims by the formula): how many land within
      LANDING_TOLERANCE_M of the target, and how many agree with the 1 degree
      search (aiming.aim_by_search) within 1 degree. A stream caught by a
      bulging wall before the target is real behaviour, not an error, so
      this is no longer a pass/fail gate (docs/DECISIONS.md, D22).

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

# Users per profile, and how close to the target a stream must land to
# count as "on the target", in metres.
USERS_PER_PROFILE = 30
LANDING_TOLERANCE_M = 0.02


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
    Count the groups, the free-flight check and the agreement, and print them.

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
    largest_free_miss_m = 0.0
    number_clipped = 0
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

            # Free flight: how close does the formula's peak stream pass to the
            # target, ignoring the urinal? Closest stream point to the target.
            # An angle clipped to the allowed range cannot hit the target, so
            # it is counted, not measured.
            aimed_user = users.make_user(user["inseam_height_cm"], distance_from_wall_cm,
                                         user["flow_rate_l_per_min"], formula_deg)
            stream_x_m, stream_z_m = stream.stream_trajectory(aimed_user, user["outlet_diameter_mm"])
            if formula_deg <= config.AIM_MIN_DEG or formula_deg >= config.AIM_MAX_DEG:
                number_clipped = number_clipped + 1
            else:
                free_miss_m = math.inf
                for point_number in range(len(stream_x_m)):
                    distance_m = math.hypot(stream_x_m[point_number] - target_x_m,
                                            stream_z_m[point_number] - target_z_m)
                    if distance_m < free_miss_m:
                        free_miss_m = distance_m
                if free_miss_m > largest_free_miss_m:
                    largest_free_miss_m = free_miss_m

            # Is the formula's peak stream caught? If not, its path is blocked.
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
    print("Out-of-reach share:       " + str(round(100.0 * number_out_of_reach / total, 1)) + "%")
    print("In reach, angle clipped:  " + str(number_clipped) + " (to " + str(config.AIM_MIN_DEG)
          + " or " + str(config.AIM_MAX_DEG) + " deg; not in the free-flight check)")
    print("Free flight: largest distance between an unclipped formula stream and the target: "
          + str(round(1000.0 * largest_free_miss_m, 2)) + " mm")
    share_on_target = 0.0
    share_agree = 0.0
    if number_clear > 0:
        share_on_target = number_on_target / number_clear
        share_agree = number_agree / number_clear
    print("For information: clear users whose formula stream lands within "
          + str(round(100.0 * LANDING_TOLERANCE_M)) + " cm of the target: " + str(number_on_target)
          + " of " + str(number_clear) + " (" + str(round(100.0 * share_on_target, 1)) + "%)")
    print("For information: formula and search agree within 1 deg for " + str(number_agree)
          + " of " + str(number_clear) + " (" + str(round(100.0 * share_agree, 1)) + "%);"
          + " largest difference " + str(round(largest_difference_deg, 2)) + " deg")
    print("Time: " + str(round(time.time() - start_s, 1)) + " s")


if __name__ == "__main__":
    main()
