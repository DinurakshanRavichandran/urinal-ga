"""
evaluate.py - score one urinal shape on a whole crowd of users.

Each user's void is split into "dribble" slices (config.py): the flow falls
from the user's peak to a weak dribble, and each slice carries a share of
the volume. Each slice is simulated as one stream.

Two scores come out, both between 0 and 1, and lower is better for both:
    splash_fraction - how much splash the design makes, relative to every
                      drop of urine hitting a surface head-on.
    miss_fraction   - share of all the urine that is not caught.

Assumption: every user voids the same total volume (1 unit), so each slice
carries its share of 1 unit. Volume shares therefore act as weights.

Where users stand: each user's standing distance is measured from the FRONT
of the urinal (its furthest point from the wall), so every user stands the
same distance in front of every design, however deep the design is.

How users aim (src/aiming.py): for each design, each user launches his
PEAK-flow stream at the angle that passes through a target inside the urinal
(projectile formula; a search over angles if he is out of reach or that
stream is not caught), and his aim error is added on top. Every dribble slice leaves at that SAME
angle, but at its own lower speed: a user cannot re-aim the dribble.
"""

import config
from src import aiming
from src import simulator
from src import splash_model
from src import stream
from src import users


def slice_users(user, distance_from_wall_cm, aim_angle_deg):
    """
    The dribble slices of one crowd user, each as a user of its own.

    Inputs:
        user                  - a crowd user dictionary from population.make_population().
        distance_from_wall_cm - where the user stands, from the wall, in cm.
        aim_angle_deg         - the user's launch angle (best aim plus aim error),
                                in degrees above horizontal.
    Output:
        list of (slice_user, volume) pairs, one per dribble slice: slice_user
        is a users.make_user() dictionary with the slice's flow rate (a
        fraction of the peak flow) and the SAME aim angle for every slice;
        volume is the slice's share of the void.
    """
    slices = []
    for slice_index in range(len(config.DRIBBLE_FLOW_FRACTIONS)):
        flow_fraction = config.DRIBBLE_FLOW_FRACTIONS[slice_index]
        volume = config.DRIBBLE_VOLUME_SHARES[slice_index]

        # Same height, place and angle; only the flow (and so the speed) falls.
        slice_flow_l_per_min = user["flow_rate_l_per_min"] * flow_fraction
        slice_user = users.make_user(user["inseam_height_cm"], distance_from_wall_cm,
                                     slice_flow_l_per_min, aim_angle_deg)
        slices.append((slice_user, volume))
    return slices


def evaluate_design(profile_x_m, profile_z_m, population):
    """
    Score one urinal profile on a crowd of users.

    Inputs:
        profile_x_m, profile_z_m - the urinal profile, in metres
                                   (from geometry.build_profile() or
                                   geometry.cornucopia_profile_crowd()).
        population               - list of user dictionaries from
                                   population.make_population(). Must not be empty.

    Output:
        a dictionary with:
            "splash_fraction"   - volume-weighted average relative splash
                                  (0 to 1). A caught stream adds
                                  volume * relative_splash(angle); a missed
                                  stream adds 0, because it is counted in
                                  miss_fraction instead.
            "miss_fraction"     - missed volume / total volume (0 to 1).
            "angles_deg"        - list of impact angles of every caught
                                  stream, in degrees (for plots).
            "hit_heights_m"     - list of the height where each caught stream
                                  hit, in metres, same order as angles_deg
                                  (for plots).
            "caught_volumes"    - list of the volume each caught stream
                                  carried, same order as angles_deg.
            "aim_angles_deg"    - list of every user's launch angle (best aim
                                  plus aim error), in degrees.
            "number_out_of_reach" - how many users' peak streams could not
                                  reach the target at any angle (they aim
                                  by the search).
            "number_blocked"    - how many users' formula streams were not
                                  caught (they aim by the search).
            "number_of_streams" - how many streams were simulated.
    """
    total_volume = 0.0
    missed_volume = 0.0
    splash_volume = 0.0
    angles_deg = []
    hit_heights_m = []
    caught_volumes = []
    aim_angles_deg = []
    number_out_of_reach = 0
    number_blocked = 0
    number_of_streams = 0

    # The front edge of this urinal, in cm from the wall. Every user stands
    # their standing distance in front of it.
    front_cm = simulator.urinal_front_m(profile_x_m) / config.CM_TO_M

    # What the users aim at, and the surfaces the aim search needs.
    target_x_m, target_z_m = aiming.aim_target_point(profile_x_m, profile_z_m)
    surfaces = simulator.build_surfaces(profile_x_m, profile_z_m)

    for user in population:
        distance_from_wall_cm = front_cm + user["standing_distance_cm"]

        # Aim the peak flow at the target, then add this user's aim error.
        best_angle_deg, method = aiming.choose_aim_angle_deg(user["inseam_height_cm"],
                                                             distance_from_wall_cm,
                                                             user["flow_rate_l_per_min"],
                                                             user["outlet_diameter_mm"],
                                                             profile_x_m, profile_z_m, surfaces,
                                                             target_x_m, target_z_m)
        if method == "search: out of reach":
            number_out_of_reach = number_out_of_reach + 1
        if method == "search: blocked":
            number_blocked = number_blocked + 1
        aim_angle_deg = best_angle_deg + user["aim_error_deg"]
        aim_angles_deg.append(aim_angle_deg)

        for slice_user, volume in slice_users(user, distance_from_wall_cm, aim_angle_deg):
            # Simulate this slice as one stream.
            stream_x_m, stream_z_m = stream.stream_trajectory(slice_user,
                                                              user["outlet_diameter_mm"])
            result = simulator.simulate(stream_x_m, stream_z_m, profile_x_m, profile_z_m)
            number_of_streams = number_of_streams + 1

            # Add this slice's volume to the totals.
            total_volume = total_volume + volume
            if result["result"] == "caught":
                splash_volume = splash_volume + volume * splash_model.relative_splash(result["angle_deg"])
                angles_deg.append(result["angle_deg"])
                hit_heights_m.append(result["hit_z_m"])
                caught_volumes.append(volume)
            else:
                missed_volume = missed_volume + volume

    # Divide by the TOTAL volume (not only the caught volume). Otherwise a
    # design could lower its splash score just by missing the hard streams.
    scores = {
        "splash_fraction": splash_volume / total_volume,
        "miss_fraction": missed_volume / total_volume,
        "angles_deg": angles_deg,
        "hit_heights_m": hit_heights_m,
        "caught_volumes": caught_volumes,
        "aim_angles_deg": aim_angles_deg,
        "number_out_of_reach": number_out_of_reach,
        "number_blocked": number_blocked,
        "number_of_streams": number_of_streams,
    }
    return scores
