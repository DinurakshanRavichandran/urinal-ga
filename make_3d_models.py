"""
make_3d_models.py - realistic 3D render, STL models and profile CSVs.

For the crowd Cornucopia and GA designs 1 and 2 (rows 1 and 2 of
outputs/step5_verified.csv), it makes:
    1. outputs/fig_3d_realistic.png - each profile made into a closed solid
       with rounded front edges (src/mesh.py), lit with smooth shading, in
       front of a back wall and above a floor; the same view for all three.
    2. outputs/models/<name>.stl - the same solid as an STL file, in mm.
    3. outputs/models/<name>_profile.csv - the 2D profile, columns x_mm, z_mm.

This is a visualisation of the optimised 2D profile only. The width and the
rounded edges are display choices; the simulation itself is 2D.

Needs outputs/step5_verified.csv (from run_step5.py) and numpy-stl.
Takes about a minute. Run from the project folder with:
    python make_3d_models.py
"""

import os

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from mpl_toolkits.mplot3d.art3d import Poly3DCollection
import numpy as np

from make_paper_figures import figure_designs
from src import mesh

FIGURE_PATH = os.path.join("outputs", "fig_3d_realistic.png")
MODELS_FOLDER = os.path.join("outputs", "models")

# Which of the figure_designs() entries to show: the Cornucopia, then GA
# designs 1 and 2 (the baseline bowl is left out).
DESIGNS_TO_SHOW = ["Cornucopia", "GA design 1", "GA design 2"]

# File names for each design (no extension).
FILE_NAMES = {"Cornucopia": "cornucopia",
              "GA design 1": "ga_design_1",
              "GA design 2": "ga_design_2"}

# The solid's shape. [NUMERICAL] our choices for display only; they do not
# enter any calculation. The width matches fig_3d_renders.png (about a
# wall-hung urinal); the corner radius gives clearly rounded sides; the
# plate thickness is for surfaces that face upwards (the Cornucopia).
SOLID_WIDTH_M = 0.40
CORNER_RADIUS_M = 0.05
PLATE_THICKNESS_M = 0.03
POINTS_PER_PART = 8

# The same view for every panel, in degrees (as in make_paper_figures.py).
VIEW_ELEVATION_DEG = 35.0
VIEW_AZIMUTH_DEG = -55.0

# Light: a direction (from the surface towards the light), and how much of
# the brightness is ambient, diffuse and a soft highlight.
LIGHT_DIRECTION = np.array([0.60, -0.40, 0.90])
AMBIENT = 0.42
DIFFUSE = 0.55
HIGHLIGHT = 0.20
HIGHLIGHT_SHARPNESS = 40.0

# Colours: glazed ceramic, back wall, floor.
CERAMIC_COLOUR = np.array([0.96, 0.96, 0.94])
WALL_COLOUR = "#d5dbe2"
FLOOR_COLOUR = "#bfb8ae"

# Scene limits, in metres: depth from the wall, width, height.
SCENE_DEPTH_M = 0.45
SCENE_HALF_WIDTH_M = 0.35
SCENE_HEIGHT_M = 1.30


def view_direction():
    """
    Unit vector from the scene towards the viewer, for the fixed view.

    Inputs: none.
    Output: numpy array (3,).
    """
    elevation_rad = np.radians(VIEW_ELEVATION_DEG)
    azimuth_rad = np.radians(VIEW_AZIMUTH_DEG)
    return np.array([np.cos(elevation_rad) * np.cos(azimuth_rad),
                     np.cos(elevation_rad) * np.sin(azimuth_rad),
                     np.sin(elevation_rad)])


def shaded_colours(normals):
    """
    A colour for each triangle: ambient + diffuse light + a soft highlight.

    Inputs:
        normals - numpy array (triangles, 3) of unit outward normals.
    Output: numpy array (triangles, 3) of RGB values, 0 to 1.
    """
    light = LIGHT_DIRECTION / np.linalg.norm(LIGHT_DIRECTION)
    viewer = view_direction()
    halfway = (light + viewer) / np.linalg.norm(light + viewer)

    colours = np.zeros((len(normals), 3))
    for triangle in range(len(normals)):
        diffuse = max(0.0, float(np.dot(normals[triangle], light)))
        highlight = max(0.0, float(np.dot(normals[triangle], halfway))) ** HIGHLIGHT_SHARPNESS
        brightness = AMBIENT + DIFFUSE * diffuse
        colour = CERAMIC_COLOUR * brightness + HIGHLIGHT * highlight
        colours[triangle] = np.clip(colour, 0.0, 1.0)
    return colours


def visible_triangles(vertices_m, faces):
    """
    The triangles facing the viewer, with their shaded colours.

    Triangles facing away are hidden behind the solid anyway; leaving them
    out keeps the drawing order right and the file small.

    Inputs:
        vertices_m - numpy array (vertices, 3), in metres.
        faces      - numpy array (triangles, 3) of vertex numbers.
    Outputs:
        polygons - list of (3, 3) numpy arrays, the corners of each triangle.
        colours  - numpy array (kept triangles, 3) of RGB values.
    """
    normals, areas_m2 = mesh.face_normals(vertices_m, faces)
    viewer = view_direction()
    kept_faces = []
    kept_normals = []
    for triangle in range(len(faces)):
        if areas_m2[triangle] > 0.0 and np.dot(normals[triangle], viewer) > 0.0:
            kept_faces.append(faces[triangle])
            kept_normals.append(normals[triangle])

    polygons = []
    for face in kept_faces:
        polygons.append(vertices_m[face])
    colours = shaded_colours(np.array(kept_normals))
    return polygons, colours


def draw_room(axes):
    """
    Draw the back wall (x = 0) and the floor (z = 0) behind the solid.

    Inputs:
        axes - a matplotlib 3D axes.
    Output: none (draws).
    """
    wall = [[0.0, -SCENE_HALF_WIDTH_M, 0.0], [0.0, SCENE_HALF_WIDTH_M, 0.0],
            [0.0, SCENE_HALF_WIDTH_M, SCENE_HEIGHT_M], [0.0, -SCENE_HALF_WIDTH_M, SCENE_HEIGHT_M]]
    floor = [[0.0, -SCENE_HALF_WIDTH_M, 0.0], [SCENE_DEPTH_M, -SCENE_HALF_WIDTH_M, 0.0],
             [SCENE_DEPTH_M, SCENE_HALF_WIDTH_M, 0.0], [0.0, SCENE_HALF_WIDTH_M, 0.0]]
    axes.add_collection3d(Poly3DCollection([wall], facecolors=WALL_COLOUR, edgecolors="none", zorder=1))
    axes.add_collection3d(Poly3DCollection([floor], facecolors=FLOOR_COLOUR, edgecolors="none", zorder=1))


def setup_scene(axes, title):
    """
    Same limits, equal scale and view on every panel; no axes drawn.

    Inputs:
        axes  - a matplotlib 3D axes.
        title - text above the panel.
    Output: none (changes the axes).
    """
    axes.set_xlim(0.0, SCENE_DEPTH_M)
    axes.set_ylim(-SCENE_HALF_WIDTH_M, SCENE_HALF_WIDTH_M)
    axes.set_zlim(0.0, SCENE_HEIGHT_M)
    axes.set_box_aspect((SCENE_DEPTH_M, 2.0 * SCENE_HALF_WIDTH_M, SCENE_HEIGHT_M), zoom=0.9)
    axes.view_init(elev=VIEW_ELEVATION_DEG, azim=VIEW_AZIMUTH_DEG)
    axes.set_axis_off()
    axes.set_title(title, fontsize=12)


def size_note(profile_x_m, profile_z_m):
    """
    A short line of sizes for under a panel, in mm.

    Inputs:
        profile_x_m, profile_z_m - the side profile, in metres.
    Output: a string.
    """
    return ("depth " + str(int(round(np.max(profile_x_m) * 1000.0))) + " mm, "
            + "heights " + str(int(round(np.min(profile_z_m) * 1000.0))) + " to "
            + str(int(round(np.max(profile_z_m) * 1000.0))) + " mm")


def main():
    """
    Build each solid, save its STL and profile CSV, then draw the figure.

    Inputs: none.  Outputs: none (writes files, prints a line per design).
    """
    os.makedirs(MODELS_FOLDER, exist_ok=True)

    # Keep only the designs to show, in the order listed.
    chosen = []
    for wanted_name in DESIGNS_TO_SHOW:
        for name, profile_x_m, profile_z_m in figure_designs():
            if name == wanted_name:
                chosen.append((name, profile_x_m, profile_z_m))

    figure = plt.figure(figsize=(12.0, 7.0))
    for panel_number in range(len(chosen)):
        name, profile_x_m, profile_z_m = chosen[panel_number]
        vertices_m, faces = mesh.profile_solid(profile_x_m, profile_z_m, SOLID_WIDTH_M,
                                               CORNER_RADIUS_M, POINTS_PER_PART,
                                               PLATE_THICKNESS_M)

        # Save the model and the profile.
        stl_path = os.path.join(MODELS_FOLDER, FILE_NAMES[name] + ".stl")
        csv_path = os.path.join(MODELS_FOLDER, FILE_NAMES[name] + "_profile.csv")
        mesh.save_stl(vertices_m, faces, stl_path)
        mesh.save_profile_csv(profile_x_m, profile_z_m, csv_path)
        print(name + ": " + str(len(faces)) + " triangles, volume "
              + str(round(mesh.signed_volume_m3(vertices_m, faces) * 1000.0, 2)) + " L; saved "
              + stl_path + " and " + csv_path)

        # Draw the room first, then the solid on top of it.
        axes = figure.add_subplot(1, len(chosen), panel_number + 1, projection="3d",
                                  computed_zorder=False)
        draw_room(axes)
        polygons, colours = visible_triangles(vertices_m, faces)
        axes.add_collection3d(Poly3DCollection(polygons, facecolors=colours, edgecolors=colours,
                                               linewidths=0.2, zorder=2))
        setup_scene(axes, name)
        axes.text2D(0.5, -0.02, size_note(profile_x_m, profile_z_m), transform=axes.transAxes,
                    ha="center", fontsize=9, color="#444444")

    figure.suptitle("Visualisation of the optimised 2D profile (Cornucopia for comparison)\n"
                    + "made solid " + str(int(SOLID_WIDTH_M * 1000.0)) + " mm wide with rounded edges "
                    + "for display only; the simulation itself is 2D", fontsize=11)
    figure.subplots_adjust(left=0.0, right=1.0, top=0.95, bottom=0.03, wspace=0.0)
    figure.savefig(FIGURE_PATH, dpi=200)
    plt.close(figure)
    print("Saved " + FIGURE_PATH)


if __name__ == "__main__":
    main()
