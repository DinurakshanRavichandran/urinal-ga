"""
make_paper_figures.py - figures in the style of Thurairajah et al. 2025.

For four designs, the baseline bowl, the crowd Cornucopia and GA designs 1
and 2 (rows 1 and 2 of outputs/step5_verified.csv), it makes:
    1. outputs/fig_3d_renders.png - each 2D side profile extruded sideways
       (EXTRUDE_WIDTH_M wide) and drawn as a 3D surface, same view for all.
       This only shows the 2D profile; the simulation itself is 2D.
    2. outputs/fig_angle_maps.png - the same surfaces, coloured by the mean
       impact angle (weighted by volume) of the caught streams hitting each
       height band of the profile; green below 30 degrees, red above, grey
       where nothing hits.
    3. outputs/fig_angle_histograms.png - for each design, the share of the
       caught volume in 10 degree bands from 0 to 90 degrees, with a line at
       30 degrees and the percentage at or below 30 degrees.

Figures 2 and 3 use every dribble slice of the new 1000-user crowd
(config.VERIFY_CROWD_SIZE users, seed config.VERIFY_CROWD_SEED), as in Step 5.

Needs outputs/step5_verified.csv (from run_step5.py). About 3 minutes.
Run from the project folder with:
    python make_paper_figures.py
"""

import os

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib import cm
from matplotlib.colors import TwoSlopeNorm
import numpy as np
import pandas as pd

import config
from run_step1 import BAD_COLOUR
from run_step1 import GOOD_COLOUR
from run_step1 import splash_free_for_display
from run_step1 import warn_about_placeholders
from score_baselines import baseline_profiles
from src import chromosome
from src import evaluate
from src import population

VERIFIED_PATH = os.path.join("outputs", "step5_verified.csv")
RENDERS_PATH = os.path.join("outputs", "fig_3d_renders.png")
ANGLE_MAPS_PATH = os.path.join("outputs", "fig_angle_maps.png")
HISTOGRAMS_PATH = os.path.join("outputs", "fig_angle_histograms.png")

# Which verified GA designs to show.
DESIGN_ROWS = [1, 2]

# How wide to extrude each profile sideways, for the 3D drawing only.
# [NUMERICAL] our choice: about the width of a wall-hung urinal; it does not
# enter any calculation.
EXTRUDE_WIDTH_M = 0.40

# Height bands for the angle map, in metres. [NUMERICAL] our choice: small
# enough to show where on the wall streams land, large enough to hold
# several streams each.
HEIGHT_BAND_M = 0.02

# Angle bands for the histogram, in degrees.
ANGLE_BAND_DEG = 10.0
MAX_ANGLE_DEG = 90.0

# The same 3D view for every panel: elevation and azimuth, in degrees.
# [NUMERICAL] our choice: high enough to see the Cornucopia's sloping
# surface (at a lower elevation it is seen edge-on), from the user's side.
VIEW_ELEVATION_DEG = 35.0
VIEW_AZIMUTH_DEG = -55.0

# Colours: plain surface; no hits; the profile line on the side.
SURFACE_COLOUR = "#c9d6e3"
NO_HIT_COLOUR = "#bdbdbd"
EDGE_COLOUR = "#191919"


def figure_designs():
    """
    The four designs, in the order they are drawn.

    Inputs: none.
    Output: list of (name, profile_x_m, profile_z_m), in metres: the bowl,
            the crowd Cornucopia, then the GA designs in DESIGN_ROWS.
    """
    designs = []
    for name, profile_x_m, profile_z_m in baseline_profiles():
        designs.append((name, profile_x_m, profile_z_m))

    verified = pd.read_csv(VERIFIED_PATH)
    for row in DESIGN_ROWS:
        genes = []
        for gene_name in config.GENE_NAMES:
            genes.append(verified[gene_name][row])
        profile_x_m, profile_z_m = chromosome.decode_chromosome(genes)
        designs.append(("GA design " + str(row), profile_x_m, profile_z_m))
    return designs


def extruded_surface(profile_x_m, profile_z_m):
    """
    Grids for a 3D surface: the side profile repeated across the width.

    Inputs:
        profile_x_m, profile_z_m - the side profile, in metres.
    Outputs:
        x_grid, y_grid, z_grid - 2D numpy arrays (one row per profile point,
        one column per position across the width), in metres. x is the
        distance from the wall, y the position across the width (centred on
        0), z the height.
    """
    widths_m = np.linspace(-EXTRUDE_WIDTH_M / 2.0, EXTRUDE_WIDTH_M / 2.0, 5)
    number_of_points = len(profile_x_m)
    x_grid = np.zeros((number_of_points, len(widths_m)))
    y_grid = np.zeros((number_of_points, len(widths_m)))
    z_grid = np.zeros((number_of_points, len(widths_m)))
    for point in range(number_of_points):
        for column in range(len(widths_m)):
            x_grid[point, column] = profile_x_m[point]
            y_grid[point, column] = widths_m[column]
            z_grid[point, column] = profile_z_m[point]
    return x_grid, y_grid, z_grid


def setup_3d_axes(axes, title):
    """
    Same limits, view and labels on every 3D panel.

    Inputs:
        axes  - a matplotlib 3D axes.
        title - text above the panel.
    Output: none (changes the axes).
    """
    axes.set_xlim(0.0, 0.40)
    axes.set_ylim(-EXTRUDE_WIDTH_M / 2.0, EXTRUDE_WIDTH_M / 2.0)
    axes.set_zlim(0.0, 1.30)
    axes.set_box_aspect((0.40, EXTRUDE_WIDTH_M, 1.30))
    axes.set_xticks([0.0, 0.2, 0.4])
    axes.set_yticks([0.0, 0.2])
    axes.set_zticks([0.0, 0.4, 0.8, 1.2])
    axes.view_init(elev=VIEW_ELEVATION_DEG, azim=VIEW_AZIMUTH_DEG)
    axes.set_xlabel("from wall (m)", fontsize=8)
    axes.set_ylabel("width (m)", fontsize=8)
    axes.set_zlabel("height (m)", fontsize=8)
    axes.tick_params(labelsize=7)
    axes.set_title(title, fontsize=10)


def draw_profile_edges(axes, profile_x_m, profile_z_m):
    """
    Draw the profile as a dark line on both side edges of the extrusion.

    Inputs:
        axes - a matplotlib 3D axes.
        profile_x_m, profile_z_m - the side profile, in metres.
    Output: none (draws).
    """
    for edge_y_m in [-EXTRUDE_WIDTH_M / 2.0, EXTRUDE_WIDTH_M / 2.0]:
        edge_y = np.full(len(profile_x_m), edge_y_m)
        axes.plot(profile_x_m, edge_y, profile_z_m, color=EDGE_COLOUR, linewidth=1.5)


def band_mean_angles(profile_z_m, hit_heights_m, angles_deg, volumes):
    """
    Volume-weighted mean impact angle of the caught streams in each height band.

    Inputs:
        profile_z_m   - the profile heights, in metres (sets the band range).
        hit_heights_m - height of each caught stream's hit, in metres.
        angles_deg    - impact angle of each caught stream, in degrees.
        volumes       - volume of each caught stream (same order).
    Outputs:
        band_bottoms_m - numpy array, the bottom of each band, in metres.
        mean_angles    - numpy array, the mean angle in each band, in
                         degrees; nan where no stream hits the band.
    """
    lowest_m = np.min(profile_z_m)
    highest_m = np.max(profile_z_m)
    number_of_bands = int(np.ceil((highest_m - lowest_m) / HEIGHT_BAND_M)) + 1
    band_bottoms_m = lowest_m + HEIGHT_BAND_M * np.arange(number_of_bands)

    # Add up volume x angle, and volume, for each band.
    weighted_angle_sum = np.zeros(number_of_bands)
    volume_sum = np.zeros(number_of_bands)
    for stream_number in range(len(hit_heights_m)):
        band = int((hit_heights_m[stream_number] - lowest_m) / HEIGHT_BAND_M)
        band = min(max(band, 0), number_of_bands - 1)
        weighted_angle_sum[band] = weighted_angle_sum[band] + volumes[stream_number] * angles_deg[stream_number]
        volume_sum[band] = volume_sum[band] + volumes[stream_number]

    mean_angles = np.full(number_of_bands, np.nan)
    for band in range(number_of_bands):
        if volume_sum[band] > 0.0:
            mean_angles[band] = weighted_angle_sum[band] / volume_sum[band]
    return band_bottoms_m, mean_angles


def angle_band_shares(angles_deg, volumes):
    """
    Share of the caught volume in each 10 degree band, and at or below 30 degrees.

    An angle that counts as "at or below 30 degrees" for display
    (run_step1.splash_free_for_display, 0.1 degree tolerance) is put in the
    20 to 30 degree band, so the bars and the percentage agree.

    Inputs:
        angles_deg - impact angle of each caught stream, in degrees.
        volumes    - volume of each caught stream (same order).
    Outputs:
        shares             - numpy array, share of the caught volume in each
                             band (0 to 1), bands 0-10, 10-20, ..., 80-90.
        share_at_or_below  - share of the caught volume at or below 30 degrees.
    """
    number_of_bands = int(MAX_ANGLE_DEG / ANGLE_BAND_DEG)
    critical_band = int(config.CRITICAL_ANGLE_DEG / ANGLE_BAND_DEG) - 1
    band_volumes = np.zeros(number_of_bands)
    total_volume = 0.0
    volume_at_or_below = 0.0
    for stream_number in range(len(angles_deg)):
        angle_deg = angles_deg[stream_number]
        volume = volumes[stream_number]
        if splash_free_for_display(angle_deg):
            band = min(int(angle_deg / ANGLE_BAND_DEG), critical_band)
            volume_at_or_below = volume_at_or_below + volume
        else:
            band = min(int(angle_deg / ANGLE_BAND_DEG), number_of_bands - 1)
        band_volumes[band] = band_volumes[band] + volume
        total_volume = total_volume + volume

    shares = band_volumes / total_volume
    share_at_or_below = volume_at_or_below / total_volume
    return shares, share_at_or_below


def make_renders(designs):
    """
    Figure 1: the four extruded profiles, plain, same view. Saves RENDERS_PATH.

    Inputs:
        designs - list from figure_designs().
    Output: none (writes the file).
    """
    figure = plt.figure(figsize=(14.0, 6.0))
    for panel_number in range(len(designs)):
        name, profile_x_m, profile_z_m = designs[panel_number]
        axes = figure.add_subplot(1, len(designs), panel_number + 1, projection="3d")
        x_grid, y_grid, z_grid = extruded_surface(profile_x_m, profile_z_m)
        axes.plot_surface(x_grid, y_grid, z_grid, color=SURFACE_COLOUR, shade=True,
                          linewidth=0, antialiased=True)
        draw_profile_edges(axes, profile_x_m, profile_z_m)
        setup_3d_axes(axes, name)
    figure.suptitle("Side profiles extruded to " + str(int(EXTRUDE_WIDTH_M * 1000)) + " mm wide "
                    + "(visualisation only: the simulation itself is 2D)")
    figure.subplots_adjust(left=0.0, right=1.0, top=0.9, bottom=0.02, wspace=0.0)
    figure.savefig(RENDERS_PATH, dpi=150)
    plt.close(figure)
    print("Saved " + RENDERS_PATH)


def make_angle_maps(designs, all_scores):
    """
    Figure 2: the extruded surfaces coloured by mean impact angle per height band.

    Inputs:
        designs    - list from figure_designs().
        all_scores - list of evaluate_design() results, same order.
    Output: none (writes ANGLE_MAPS_PATH).
    """
    # Green below the critical angle, yellow at it, red above.
    colour_map = matplotlib.colormaps["RdYlGn_r"]
    norm = TwoSlopeNorm(vmin=0.0, vcenter=config.CRITICAL_ANGLE_DEG, vmax=MAX_ANGLE_DEG)
    no_hit_rgba = matplotlib.colors.to_rgba(NO_HIT_COLOUR)

    figure = plt.figure(figsize=(14.0, 6.8))
    for panel_number in range(len(designs)):
        name, profile_x_m, profile_z_m = designs[panel_number]
        scores = all_scores[panel_number]
        band_bottoms_m, mean_angles = band_mean_angles(profile_z_m, scores["hit_heights_m"],
                                                       scores["angles_deg"], scores["caught_volumes"])

        # One colour per surface patch, from the band its lower edge lies in.
        x_grid, y_grid, z_grid = extruded_surface(profile_x_m, profile_z_m)
        face_colours = np.zeros((x_grid.shape[0], x_grid.shape[1], 4))
        lowest_m = band_bottoms_m[0]
        for point in range(x_grid.shape[0]):
            band = int((z_grid[point, 0] - lowest_m) / HEIGHT_BAND_M)
            band = min(max(band, 0), len(mean_angles) - 1)
            for column in range(x_grid.shape[1]):
                if np.isnan(mean_angles[band]):
                    face_colours[point, column] = no_hit_rgba
                else:
                    face_colours[point, column] = colour_map(norm(mean_angles[band]))

        axes = figure.add_subplot(1, len(designs), panel_number + 1, projection="3d")
        axes.plot_surface(x_grid, y_grid, z_grid, facecolors=face_colours, shade=False,
                          linewidth=0, antialiased=False)
        draw_profile_edges(axes, profile_x_m, profile_z_m)
        setup_3d_axes(axes, name + "\nsplash " + str(round(scores["splash_fraction"], 3))
                      + ", miss " + str(round(scores["miss_fraction"], 3)))

    # One colour bar for all panels, with the critical angle marked.
    mappable = cm.ScalarMappable(norm=norm, cmap=colour_map)
    colour_bar_axes = figure.add_axes((0.25, 0.08, 0.5, 0.03))
    colour_bar = figure.colorbar(mappable, cax=colour_bar_axes, orientation="horizontal")
    colour_bar.set_ticks([0, 10, 20, 30, 45, 60, 75, 90])
    colour_bar.ax.axvline(config.CRITICAL_ANGLE_DEG, color=EDGE_COLOUR, linewidth=2.0)
    colour_bar.set_label("mean impact angle of the caught volume in each "
                         + str(int(HEIGHT_BAND_M * 1000)) + " mm height band (degrees); "
                         + "black line: critical angle " + str(int(config.CRITICAL_ANGLE_DEG))
                         + " deg; grey surface: no streams hit")
    figure.suptitle("Where streams hit, and how steeply: all slices of " + str(config.VERIFY_CROWD_SIZE)
                    + " new users (seed " + str(config.VERIFY_CROWD_SEED) + ")\n"
                    + "visualisation of the 2D profile, extruded; placeholder values - not final results")
    figure.subplots_adjust(left=0.0, right=1.0, top=0.86, bottom=0.17, wspace=0.0)
    figure.savefig(ANGLE_MAPS_PATH, dpi=150)
    plt.close(figure)
    print("Saved " + ANGLE_MAPS_PATH)


def make_histograms(designs, all_scores):
    """
    Figure 3: share of caught volume per 10 degree band, one panel per design.

    Inputs:
        designs    - list from figure_designs().
        all_scores - list of evaluate_design() results, same order.
    Output: none (writes HISTOGRAMS_PATH, prints the percentages).
    """
    band_lefts_deg = np.arange(0.0, MAX_ANGLE_DEG, ANGLE_BAND_DEG)
    figure, all_axes = plt.subplots(1, len(designs), figsize=(16.0, 4.4), sharey=True)
    for panel_number in range(len(designs)):
        name = designs[panel_number][0]
        scores = all_scores[panel_number]
        shares, share_at_or_below = angle_band_shares(scores["angles_deg"], scores["caught_volumes"])
        print(name + ": " + str(round(100.0 * share_at_or_below, 1))
              + "% of the caught volume at or below 30 deg")

        # Green bars up to the critical angle, red above.
        bar_colours = []
        for band_left_deg in band_lefts_deg:
            if band_left_deg < config.CRITICAL_ANGLE_DEG:
                bar_colours.append(GOOD_COLOUR)
            else:
                bar_colours.append(BAD_COLOUR)

        axes = all_axes[panel_number]
        axes.bar(band_lefts_deg + ANGLE_BAND_DEG / 2.0, 100.0 * shares, width=ANGLE_BAND_DEG * 0.9,
                 color=bar_colours)
        axes.axvline(config.CRITICAL_ANGLE_DEG, color=EDGE_COLOUR, linewidth=1.5, linestyle="--")
        axes.text(0.97, 0.95, str(round(100.0 * share_at_or_below, 1)) + "% at or below "
                  + str(int(config.CRITICAL_ANGLE_DEG)) + " deg",
                  transform=axes.transAxes, ha="right", va="top", fontsize=10)
        axes.set_xlim(0.0, MAX_ANGLE_DEG)
        axes.set_xticks(np.arange(0.0, MAX_ANGLE_DEG + 1.0, 10.0))
        axes.set_xlabel("impact angle (degrees)")
        axes.set_title(name, fontsize=11)
        axes.grid(True, axis="y", color="#e6e6e6")
        axes.set_axisbelow(True)
        for side in ["top", "right"]:
            axes.spines[side].set_visible(False)
    all_axes[0].set_ylabel("share of caught volume (%)")
    figure.suptitle("Impact angles of the caught volume: all slices of " + str(config.VERIFY_CROWD_SIZE)
                    + " new users; dashed line: critical angle " + str(int(config.CRITICAL_ANGLE_DEG))
                    + " deg; placeholder values - not final results")
    figure.tight_layout()
    figure.savefig(HISTOGRAMS_PATH, dpi=150)
    plt.close(figure)
    print("Saved " + HISTOGRAMS_PATH)


def main():
    """
    Score the four designs on the new crowd once, then draw all three figures.

    Inputs: none.  Outputs: none (writes three files, prints scores).
    """
    warn_about_placeholders()
    designs = figure_designs()
    make_renders(designs)

    # Score each design once on the new crowd; figures 2 and 3 share these.
    crowd = population.make_population(config.VERIFY_CROWD_SIZE, config.VERIFY_CROWD_SEED)
    all_scores = []
    for name, profile_x_m, profile_z_m in designs:
        scores = evaluate.evaluate_design(profile_x_m, profile_z_m, crowd)
        print(name + ": splash_fraction " + str(round(scores["splash_fraction"], 4))
              + ", miss_fraction " + str(round(scores["miss_fraction"], 4)))
        all_scores.append(scores)

    make_angle_maps(designs, all_scores)
    make_histograms(designs, all_scores)


if __name__ == "__main__":
    main()
