"""
run_step1.py - Step 1: test the simulator on the baseline (commercial) bowl.

For each of the paper's 3 inseam heights and 3 flow rates (9 users) it:
    1. builds the user and their stream,
    2. finds where the stream first lands,
    3. prints a table of caught/missed and the impinging angle,
    4. saves one plot of all streams and the bowl to outputs/step1.png.

Run from the project folder with:
    python run_step1.py
"""

import os

import matplotlib
matplotlib.use("Agg")  # draw to a file only; no window needed
import matplotlib.pyplot as plt
import pandas as pd

import config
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


def main():
    """
    Run all 9 user cases on the baseline bowl, print a table and save a plot.

    Inputs: none.  Outputs: none (prints a table, writes outputs/step1.png).
    """
    warn_about_placeholders()

    # Build the baseline bowl profile from its control offsets.
    control_offsets_m, lip_height_m, top_height_m = geometry.baseline_bowl_offsets()
    profile_x_m, profile_z_m = geometry.build_profile(control_offsets_m, lip_height_m, top_height_m)

    # Set up the figure before the loop, so each stream can be drawn as it is simulated.
    figure, axes = plt.subplots(figsize=(8, 7))

    # One colour per flow rate (fixed order) and one line style per height,
    # so every one of the 9 streams can be told apart.
    flow_colours = ["#257de0", "#f47230", "#00b894"]
    height_line_styles = ["-", "--", ":"]

    # Run every combination of height and flow rate, and keep one row of
    # results per combination.
    rows = []
    for height_index in range(len(config.INSEAM_HEIGHTS_CM)):
        for flow_index in range(len(config.FLOW_RATES_L_PER_MIN)):
            inseam_height_cm = config.INSEAM_HEIGHTS_CM[height_index]
            flow_rate_l_per_min = config.FLOW_RATES_L_PER_MIN[flow_index]

            # Make the user, their stream, and find where it lands.
            user = users.make_user(inseam_height_cm, config.STANDING_DISTANCE_CM,
                                   flow_rate_l_per_min, config.AIM_ANGLE_DEG)
            stream_x_m, stream_z_m = stream.stream_trajectory(user)
            result = simulator.simulate(stream_x_m, stream_z_m, profile_x_m, profile_z_m)

            # Store the results for the table. Round the angle for readability.
            angle_text = "-"
            splash_text = "-"
            if result["angle_deg"] is not None:
                angle_text = round(result["angle_deg"], 1)
                if result["splash_free"]:
                    splash_text = "yes"
                else:
                    splash_text = "no"
            row = {
                "inseam": config.INSEAM_LABELS[height_index],
                "height_cm": inseam_height_cm,
                "flow_L_per_min": flow_rate_l_per_min,
                "exit_speed_m_per_s": round(stream.exit_speed_m_per_s(
                    flow_rate_l_per_min, config.URETHRA_OUTLET_DIAMETER_MM), 2),
                "result": result["result"],
                "hit_surface": result["hit_surface"],
                "angle_deg": angle_text,
                "splash_free": splash_text,
            }
            rows.append(row)

            # Draw the stream only up to the point where it hits something.
            last_index = result["hit_index"]
            drawn_x_m = list(stream_x_m[0:last_index + 1])
            drawn_z_m = list(stream_z_m[0:last_index + 1])
            if result["hit_x_m"] is not None:
                drawn_x_m.append(result["hit_x_m"])
                drawn_z_m.append(result["hit_z_m"])
            label = config.INSEAM_LABELS[height_index] + " pct, " + str(flow_rate_l_per_min) + " L/min"
            axes.plot(drawn_x_m, drawn_z_m, color=flow_colours[flow_index],
                      linestyle=height_line_styles[height_index], linewidth=2, label=label)

            # Mark the landing point: filled circle if caught, cross if missed.
            if result["hit_x_m"] is not None:
                if result["result"] == "caught":
                    marker = "o"
                else:
                    marker = "x"
                axes.plot(result["hit_x_m"], result["hit_z_m"], marker=marker, markersize=8,
                          color=flow_colours[flow_index], markeredgecolor="white")

    # Print the results as a table using pandas.
    table = pd.DataFrame(rows)
    print("Step 1 results on the baseline bowl (critical angle = "
          + str(config.CRITICAL_ANGLE_DEG) + " deg):")
    print(table.to_string(index=False))

    # Draw the urinal profile, the wall and the floor.
    axes.plot(profile_x_m, profile_z_m, color="#191919", linewidth=3, label="baseline bowl")
    axes.plot([0.0, 0.0], [0.0, config.WALL_TOP_HEIGHT_M], color="#666666", linewidth=2)
    axes.plot([0.0, config.FLOOR_LENGTH_M], [0.0, 0.0], color="#666666", linewidth=2)

    # Labels, limits and legend.
    axes.set_xlim(-0.05, config.STANDING_DISTANCE_CM * config.CM_TO_M + 0.15)
    axes.set_ylim(-0.02, top_height_m + 0.1)
    axes.set_aspect("equal")
    axes.set_xlabel("distance from wall (m)")
    axes.set_ylabel("height above floor (m)")
    axes.set_title("Step 1: streams on the baseline bowl (o = caught, x = missed)\n"
                   "placeholder values in config.py - not final results")
    axes.grid(True, color="#e6e6e6")
    # Put the legend outside the plot, on the right, so it hides no streams.
    axes.legend(fontsize=8, loc="upper left", bbox_to_anchor=(1.02, 1.0))

    # Save the figure into the outputs folder (create the folder if needed).
    os.makedirs("outputs", exist_ok=True)
    output_path = os.path.join("outputs", "step1.png")
    figure.savefig(output_path, dpi=150, bbox_inches="tight")
    print()
    print("Saved plot to " + output_path)


# Only run main() when this file is run directly (not when it is imported).
if __name__ == "__main__":
    main()
