"""
run_step1.py - Step 1: test the simulator on the baseline (commercial) bowl.

For each outlet diameter in config.URETHRA_OUTLET_DIAMETERS_MM, and for each
of the paper's 3 inseam heights and 3 flow rates (9 users), it:
    1. builds the user and their stream,
    2. finds where the stream first lands,
    3. prints a table of caught/missed and the impinging angle.
Running several outlet diameters shows how sensitive the results are to
that (still unsourced) value.

Run from the project folder with:
    python run_step1.py
"""

import config
import pandas as pd

from src import geometry
from src import simulator
from src import stream
from src import users


def warn_about_placeholders():
    """
    Print a warning listing every config value that is still a TODO placeholder.

    Inputs: none (reads config.TODO_VALUES).  Output: none (prints text).
    """
    print("WARNING: these config.py values are PLACEHOLDERS, not sourced numbers:")
    for name in config.TODO_VALUES:
        value = getattr(config, name)
        print("    " + name + " = " + str(value))
    print("Results below depend on them and are NOT final.")
    print()


def run_all_users(profile_x_m, profile_z_m, outlet_diameter_mm):
    """
    Simulate all 9 users (3 heights x 3 flow rates) on one urinal profile.

    Inputs:
        profile_x_m, profile_z_m - the urinal profile, in metres.
        outlet_diameter_mm       - stream outlet diameter, in mm.

    Outputs:
        rows    - list of dictionaries, one per user, for the results table.
        streams - list of dictionaries, one per user, holding the stream
                  points and the simulator result (used for plotting).
    """
    rows = []
    streams = []
    for height_index in range(len(config.INSEAM_HEIGHTS_CM)):
        for flow_index in range(len(config.FLOW_RATES_L_PER_MIN)):
            inseam_height_cm = config.INSEAM_HEIGHTS_CM[height_index]
            flow_rate_l_per_min = config.FLOW_RATES_L_PER_MIN[flow_index]

            # Make the user, their stream, and find where it lands.
            user = users.make_user(inseam_height_cm, config.STANDING_DISTANCE_CM,
                                   flow_rate_l_per_min, config.AIM_ANGLE_DEG)
            stream_x_m, stream_z_m = stream.stream_trajectory(user, outlet_diameter_mm)
            result = simulator.simulate(stream_x_m, stream_z_m, profile_x_m, profile_z_m)

            # The paper's parabola z = k*r^2 has k = g / (2 * speed^2), in 1/m.
            speed_m_per_s = stream.exit_speed_m_per_s(flow_rate_l_per_min, outlet_diameter_mm)
            k_per_m = config.GRAVITY_M_PER_S2 / (2.0 * speed_m_per_s * speed_m_per_s)

            # Text for the angle columns ("-" when the stream missed).
            angle_text = "-"
            splash_text = "-"
            if result["angle_deg"] is not None:
                angle_text = round(result["angle_deg"], 1)
                if result["splash_free"]:
                    splash_text = "yes"
                else:
                    splash_text = "no"

            # One row of the results table.
            row = {
                "inseam": config.INSEAM_LABELS[height_index],
                "height_cm": inseam_height_cm,
                "flow_L_per_min": flow_rate_l_per_min,
                "speed_m_per_s": round(speed_m_per_s, 2),
                "k_per_m": round(k_per_m, 1),
                "result": result["result"],
                "hit_surface": result["hit_surface"],
                "angle_deg": angle_text,
                "splash_free": splash_text,
            }
            rows.append(row)

            # Keep the stream and result so they can be plotted later.
            streams.append({"x_m": stream_x_m, "z_m": stream_z_m, "result": result})
    return rows, streams


def main():
    """
    Run all users on the baseline bowl for every outlet diameter, and print tables.

    Inputs: none.  Outputs: none (prints tables).
    """
    warn_about_placeholders()

    # Build the baseline bowl profile from its control offsets.
    control_offsets_m, lip_height_m, top_height_m = geometry.baseline_bowl_offsets()
    bowl_x_m, bowl_z_m = geometry.build_profile(control_offsets_m, lip_height_m, top_height_m)

    # One table for each outlet diameter.
    for outlet_diameter_mm in config.URETHRA_OUTLET_DIAMETERS_MM:
        rows, streams = run_all_users(bowl_x_m, bowl_z_m, outlet_diameter_mm)
        print("Baseline bowl, outlet diameter " + str(outlet_diameter_mm)
              + " mm (critical angle = " + str(config.CRITICAL_ANGLE_DEG) + " deg):")
        print(pd.DataFrame(rows).to_string(index=False))
        print()


# Only run main() when this file is run directly (not when it is imported).
if __name__ == "__main__":
    main()
