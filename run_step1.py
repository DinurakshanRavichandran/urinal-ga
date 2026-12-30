"""
run_step1.py - Step 1: test the simulator on two baselines from the paper:
the commercial bowl and the Cornucopia.

For each outlet diameter in config.URETHRA_OUTLET_DIAMETERS_MM, each urinal,
and each of the paper's 3 inseam heights and 3 flow rates (9 users), it:
    1. builds the user and their stream,
    2. finds where the stream first lands,
    3. prints a table of caught/missed, the impinging angle and the
       relative splash (placeholder splash model).
Running several outlet diameters shows how sensitive the results are to
that (still unsourced) value. It also saves outputs/step1_compare.png,
with the bowl and the Cornucopia side by side.

Run from the project folder with:
    python run_step1.py
"""

import os

import matplotlib
matplotlib.use("Agg")  # draw to a file only; no window needed
import matplotlib.pyplot as plt
from matplotlib.lines import Line2D
import pandas as pd

import config
from src import geometry
from src import simulator
from src import splash_model
from src import stream
from src import users

# Colours for the plot: green = caught at or below the critical angle,
# red = caught above it, grey = missed.
GOOD_COLOUR = "#008a17"
BAD_COLOUR = "#ec4647"
MISSED_COLOUR = "#9c9c9c"


def warn_about_placeholders():
    """
    Print a warning listing every config value that is still a TODO placeholder.

    Inputs: none (reads config.TODO_VALUES).  Output: none (prints text).
    """
    print("WARNING: these config.py values are PLACEHOLDERS, not sourced numbers:")
    for name in config.TODO_VALUES:
        value = getattr(config, name)
        print("    " + name + " = " + str(value))
    if config.SPLASH_CURVE == "placeholder":
        print("    splash curve: PLACEHOLDER sin(angle)^4.32 (config.SPLASH_CURVE = \"placeholder\")")
    else:
        print("    splash curve: " + config.SPLASH_CURVE + " of the hand-digitised Fig. 2 band "
              + "(docs/fig2_digitised.csv) - sourced, but read off a figure by hand")
    print("Results below depend on them and are NOT final.")
    print()


def splash_free_for_display(angle_deg):
    """
    Decide whether to LABEL a hit "splash-free" in tables and plots.

    It allows a small tolerance above the critical angle, because the
    Cornucopia is traced with Euler steps and its angles come out a tiny bit
    over 30 degrees (about 30.006). This is for display only: the simulator's
    own "splash_free" result still uses the strict limit.

    Input:
        angle_deg - impact angle, in degrees.
    Output:
        True if angle_deg <= CRITICAL_ANGLE_DEG + SPLASH_FREE_TOLERANCE_DEG, else False.
    """
    limit_deg = config.CRITICAL_ANGLE_DEG + config.SPLASH_FREE_TOLERANCE_DEG
    return angle_deg <= limit_deg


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
            user = users.make_user(inseam_height_cm, config.DESIGN_SOURCE_DISTANCE_CM,
                                   flow_rate_l_per_min, config.AIM_ANGLE_DEG)
            stream_x_m, stream_z_m = stream.stream_trajectory(user, outlet_diameter_mm)
            result = simulator.simulate(stream_x_m, stream_z_m, profile_x_m, profile_z_m)

            # The paper's parabola z = k*r^2 has k = g / (2 * speed^2), in 1/m.
            speed_m_per_s = stream.exit_speed_m_per_s(flow_rate_l_per_min, outlet_diameter_mm)
            k_per_m = config.GRAVITY_M_PER_S2 / (2.0 * speed_m_per_s * speed_m_per_s)

            # Text for the angle columns ("-" when the stream missed).
            angle_text = "-"
            splash_text = "-"
            relative_splash_text = "-"
            if result["angle_deg"] is not None:
                angle_text = round(result["angle_deg"], 1)
                relative_splash_text = round(splash_model.relative_splash(result["angle_deg"]), 3)
                if splash_free_for_display(result["angle_deg"]):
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
                "rel_splash": relative_splash_text,
            }
            rows.append(row)

            # Keep the stream and result so they can be plotted later.
            streams.append({"x_m": stream_x_m, "z_m": stream_z_m, "result": result})
    return rows, streams


def plot_streams(axes, profile_x_m, profile_z_m, streams, title):
    """
    Draw one urinal profile and its streams on one set of axes.

    Each stream is drawn only up to where it lands, and coloured by result:
    green solid line + circle   = caught at or below the critical angle
                                  (with the small display tolerance),
    red dashed line + circle    = caught above it,
    grey dotted line + cross    = missed.
    Line style and marker repeat the colour's meaning, so the plot can be
    read without colour too.

    Inputs:
        axes        - the matplotlib axes to draw on.
        profile_x_m, profile_z_m - the urinal profile, in metres.
        streams     - list of stream dictionaries from run_all_users().
        title       - text shown above the axes.
    Output: none (draws on the axes).
    """
    for one_stream in streams:
        result = one_stream["result"]

        # Choose colour, line style and marker from the result.
        if result["result"] == "missed":
            colour = MISSED_COLOUR
            line_style = ":"
            marker = "x"
        elif splash_free_for_display(result["angle_deg"]):
            colour = GOOD_COLOUR
            line_style = "-"
            marker = "o"
        else:
            colour = BAD_COLOUR
            line_style = "--"
            marker = "o"

        # Draw the stream up to the hit point.
        last_index = result["hit_index"]
        drawn_x_m = list(one_stream["x_m"][0:last_index + 1])
        drawn_z_m = list(one_stream["z_m"][0:last_index + 1])
        if result["hit_x_m"] is not None:
            drawn_x_m.append(result["hit_x_m"])
            drawn_z_m.append(result["hit_z_m"])
        axes.plot(drawn_x_m, drawn_z_m, color=colour, linestyle=line_style, linewidth=1.5)

        # Mark where it landed.
        if result["hit_x_m"] is not None:
            axes.plot(result["hit_x_m"], result["hit_z_m"], marker=marker,
                      markersize=7, color=colour, markeredgecolor=colour)

    # Draw the urinal, its front face, the wall and the floor.
    axes.plot(profile_x_m, profile_z_m, color="#191919", linewidth=3)
    axes.plot([profile_x_m[0], profile_x_m[0]], [profile_z_m[0], 0.0], color="#666666", linewidth=1)
    axes.plot([0.0, 0.0], [0.0, config.WALL_TOP_HEIGHT_M], color="#666666", linewidth=2)
    axes.plot([0.0, config.FLOOR_LENGTH_M], [0.0, 0.0], color="#666666", linewidth=2)

    # Same limits on every panel so they can be compared by eye.
    axes.set_xlim(-0.05, config.DESIGN_SOURCE_DISTANCE_CM * config.CM_TO_M + 0.1)
    axes.set_ylim(-0.02, 1.1)
    axes.set_aspect("equal")
    axes.set_title(title, fontsize=10)
    axes.grid(True, color="#e6e6e6")


def main():
    """
    Run all users on both baselines for every outlet diameter, print tables
    and save the side-by-side plot.

    Inputs: none.  Outputs: none (prints tables, writes outputs/step1_compare.png).
    """
    warn_about_placeholders()

    # Build the two baseline profiles: the commercial bowl (smooth curve
    # through control points) and the Cornucopia (traced at 30 degrees).
    control_offsets_m, lip_height_m, top_height_m = geometry.baseline_bowl_offsets()
    bowl_x_m, bowl_z_m = geometry.build_profile(control_offsets_m, lip_height_m, top_height_m)
    cornucopia_x_m, cornucopia_z_m = geometry.cornucopia_profile_step1()

    # One row of panels per outlet diameter: bowl on the left, Cornucopia on the right.
    number_of_diameters = len(config.URETHRA_OUTLET_DIAMETERS_MM)
    figure, all_axes = plt.subplots(number_of_diameters, 2, figsize=(6.5, 4.2 * number_of_diameters))

    for diameter_index in range(number_of_diameters):
        outlet_diameter_mm = config.URETHRA_OUTLET_DIAMETERS_MM[diameter_index]

        # Run both urinals and print a table for each.
        bowl_rows, bowl_streams = run_all_users(bowl_x_m, bowl_z_m, outlet_diameter_mm)
        cornucopia_rows, cornucopia_streams = run_all_users(cornucopia_x_m, cornucopia_z_m,
                                                            outlet_diameter_mm)
        print("Baseline bowl, outlet diameter " + str(outlet_diameter_mm)
              + " mm (critical angle = " + str(config.CRITICAL_ANGLE_DEG) + " deg):")
        print(pd.DataFrame(bowl_rows).to_string(index=False))
        print()
        print("Cornucopia, outlet diameter " + str(outlet_diameter_mm)
              + " mm (designed for the 50th percentile height):")
        print(pd.DataFrame(cornucopia_rows).to_string(index=False))
        print()

        # Draw this row of panels.
        diameter_text = "outlet " + str(outlet_diameter_mm) + " mm"
        plot_streams(all_axes[diameter_index][0], bowl_x_m, bowl_z_m, bowl_streams,
                     "Baseline bowl, " + diameter_text)
        plot_streams(all_axes[diameter_index][1], cornucopia_x_m, cornucopia_z_m,
                     cornucopia_streams, "Cornucopia, " + diameter_text)
        all_axes[diameter_index][0].set_ylabel("height above floor (m)")

    # Axis labels on the bottom row, and an overall title.
    all_axes[number_of_diameters - 1][0].set_xlabel("distance from wall (m)")
    all_axes[number_of_diameters - 1][1].set_xlabel("distance from wall (m)")
    # One legend for the whole figure, built from three sample lines.
    critical_text = str(int(config.CRITICAL_ANGLE_DEG)) + " deg"
    legend_lines = [
        Line2D([0], [0], color=GOOD_COLOUR, linestyle="-", marker="o", label="caught, angle <= " + critical_text),
        Line2D([0], [0], color=BAD_COLOUR, linestyle="--", marker="o", label="caught, angle > " + critical_text),
        Line2D([0], [0], color=MISSED_COLOUR, linestyle=":", marker="x", label="missed"),
    ]
    figure.legend(handles=legend_lines, loc="lower center", ncol=3, fontsize=8,
                  bbox_to_anchor=(0.5, 0.0))
    figure.suptitle("Step 1: 3 heights x 3 flow rates on each urinal\n"
                    "placeholder values in config.py - not final results")

    # Save the figure into the outputs folder (create the folder if needed).
    os.makedirs("outputs", exist_ok=True)
    output_path = os.path.join("outputs", "step1_compare.png")
    figure.savefig(output_path, dpi=150, bbox_inches="tight")
    print("Saved plot to " + output_path)


# Only run main() when this file is run directly (not when it is imported).
if __name__ == "__main__":
    main()
