"""
population.py - a simulated crowd of users.

One urinal shape must work for many different people, not just the paper's
three heights. So we draw a crowd of users at random: each user gets an
inseam height, standing distance (from the urinal's front), peak flow rate,
outlet diameter and aim error from the distributions in config.py.

Why a fixed seed matters:
    A computer's random numbers come from a "seed". The same seed always
    gives exactly the same numbers. We use the same seed for every design,
    so every design is judged by exactly the same crowd. Then, if one design
    scores better than another, it is because of its shape, not because it
    happened to get an easier crowd. This makes the comparison fair, and it
    means a run can be repeated and gives the same answer.
"""

import numpy as np

import config


def make_population(number_of_users, seed):
    """
    Draw a crowd of random users.

    Inputs:
        number_of_users - how many users to make (e.g. config.POPULATION_SIZE).
        seed            - whole number that fixes the random draws
                          (e.g. config.POPULATION_SEED). Same seed -> same crowd.

    Output:
        list of user dictionaries, each with:
            "inseam_height_cm"     - inseam height (the stream's exit height), in cm
            "standing_distance_cm" - distance from the FRONT of the urinal to
                                     the stream's exit point, in cm
            "flow_rate_l_per_min"  - the user's PEAK flow rate, in L/min
            "aim_angle_deg"        - aim, in degrees above horizontal
                                     (AIM_ANGLE_DEG plus the aim error)
            "outlet_diameter_mm"   - the user's outlet diameter, in mm
            "aim_error_deg"        - the user's aim error, in degrees
                                     (already added into "aim_angle_deg")
        A crowd user has no exit point yet: where they stand from the wall
        depends on how far the urinal sticks out, so evaluate.py places them
        in front of each design.
    """
    # A random number generator that starts from the given seed.
    generator = np.random.default_rng(seed)

    # Read the distribution settings from config.py.
    standing_min_cm = config.STANDING_DISTANCE_RANGE_CM[0]
    standing_max_cm = config.STANDING_DISTANCE_RANGE_CM[1]
    flow_min_l_per_min = config.PEAK_FLOW_RANGE_L_PER_MIN[0]
    flow_max_l_per_min = config.PEAK_FLOW_RANGE_L_PER_MIN[1]
    diameter_min_mm = config.POPULATION_OUTLET_DIAMETER_RANGE_MM[0]
    diameter_max_mm = config.POPULATION_OUTLET_DIAMETER_RANGE_MM[1]

    # Make the users one at a time. The values are always drawn in the same
    # order, so the same seed always gives the same crowd.
    population = []
    for user_number in range(number_of_users):
        inseam_height_cm = generator.normal(config.INSEAM_HEIGHT_MEAN_CM,
                                            config.INSEAM_HEIGHT_SD_CM)
        standing_distance_cm = generator.uniform(standing_min_cm, standing_max_cm)
        peak_flow_l_per_min = generator.uniform(flow_min_l_per_min, flow_max_l_per_min)
        outlet_diameter_mm = generator.uniform(diameter_min_mm, diameter_max_mm)
        aim_error_deg = generator.normal(0.0, config.AIM_ERROR_SD_DEG)

        # The aim is the paper's horizontal aim plus this user's error.
        aim_angle_deg = config.AIM_ANGLE_DEG + aim_error_deg

        user = {
            "inseam_height_cm": inseam_height_cm,
            "standing_distance_cm": standing_distance_cm,
            "flow_rate_l_per_min": peak_flow_l_per_min,
            "aim_angle_deg": aim_angle_deg,
            "outlet_diameter_mm": outlet_diameter_mm,
            "aim_error_deg": aim_error_deg,
        }
        population.append(user)

    return population
