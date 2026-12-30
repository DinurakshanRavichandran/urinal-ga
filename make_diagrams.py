"""
make_diagrams.py - the two overview diagrams for the report.

Drawn with plain matplotlib boxes and arrows (no extra packages), saved as
PNG at 300 dpi. Each is 8 inches wide, so it stays readable when printed at
A4 text width.
    outputs/diagram_holistic.png - problem -> AI solution -> output.
    outputs/diagram_modular.png  - one box per module, the main inputs and
                                   outputs on the arrows, the dataset ->
                                   surrogate -> NSGA-II loop, and which
                                   modules are machine learning (ML) and
                                   which are evolutionary computation (EC).

Run from the project folder with:
    python make_diagrams.py
"""

import os

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import FancyArrowPatch
from matplotlib.patches import FancyBboxPatch
from matplotlib.patches import Patch

HOLISTIC_PATH = os.path.join("outputs", "diagram_holistic.png")
MODULAR_PATH = os.path.join("outputs", "diagram_modular.png")
DPI = 300

# Colours: plain modules, ML modules (orange), EC modules (blue), data
# (grey), text and arrows (near-black), background regions (very light).
PLAIN_FACE = "#ffffff"
PLAIN_EDGE = "#666666"
ML_FACE = "#fde3d3"
ML_EDGE = "#f47230"
EC_FACE = "#d6e6f9"
EC_EDGE = "#257de0"
DATA_FACE = "#ececec"
DATA_EDGE = "#666666"
INK = "#191919"
REGION_FACE = "#f6f6f6"
REGION_EDGE = "#bdbdbd"

# Font sizes, in points, at 8 inches wide.
TITLE_SIZE = 10
BODY_SIZE = 8
ARROW_LABEL_SIZE = 7.5
TAG_SIZE = 7.5


def draw_box(axes, centre_x, centre_y, width, height, title, body, face, edge):
    """
    A rounded box with a bold title and smaller body text under it.

    Inputs:
        axes              - matplotlib axes (data units are the canvas units).
        centre_x, centre_y - the box centre.
        width, height     - the box size.
        title             - bold first line.
        body              - text under the title ("" for none); use "\\n"
                            for new lines.
        face, edge        - fill and border colours.
    Output: none (draws).
    """
    box = FancyBboxPatch((centre_x - width / 2.0, centre_y - height / 2.0), width, height,
                         boxstyle="round,pad=0.4,rounding_size=1.5", facecolor=face,
                         edgecolor=edge, linewidth=1.4)
    axes.add_patch(box)
    if body == "":
        axes.text(centre_x, centre_y, title, ha="center", va="center", fontsize=TITLE_SIZE,
                  fontweight="bold", color=INK)
    else:
        axes.text(centre_x, centre_y + height / 2.0 - 1.6, title, ha="center", va="top",
                  fontsize=TITLE_SIZE, fontweight="bold", color=INK)
        axes.text(centre_x, centre_y + height / 2.0 - 5.2, body, ha="center", va="top",
                  fontsize=BODY_SIZE, color=INK, linespacing=1.3)


def draw_tag(axes, x, y, text, face, edge):
    """
    A small label such as "ML" or "EC" at the top-right corner of a box.

    Inputs:
        axes - matplotlib axes.
        x, y - where the tag's centre goes.
        text - the tag text.
        face, edge - colours.
    Output: none (draws).
    """
    axes.text(x, y, text, ha="center", va="center", fontsize=TAG_SIZE, fontweight="bold",
              color=INK, bbox={"boxstyle": "round,pad=0.25", "facecolor": face, "edgecolor": edge,
                               "linewidth": 1.2})


def draw_arrow(axes, start, end, label, label_position, curve):
    """
    An arrow from start to end, with an optional label.

    Inputs:
        axes           - matplotlib axes.
        start, end     - (x, y) points.
        label          - text on the arrow ("" for none).
        label_position - (x, y) where the label's centre goes.
        curve          - bend of the arrow: 0 is straight; e.g. 0.3 bends it.
    Output: none (draws).
    """
    arrow = FancyArrowPatch(start, end, arrowstyle="-|>", mutation_scale=12, linewidth=1.3,
                            color=INK, connectionstyle="arc3,rad=" + str(curve),
                            shrinkA=0, shrinkB=0)
    axes.add_patch(arrow)
    if label != "":
        axes.text(label_position[0], label_position[1], label, ha="center", va="center",
                  fontsize=ARROW_LABEL_SIZE, color=INK, linespacing=1.25,
                  bbox={"boxstyle": "round,pad=0.2", "facecolor": "white", "edgecolor": "none"})


def draw_region(axes, left, bottom, width, height, label, label_left):
    """
    A light background region grouping several boxes, labelled at its top-left.

    Inputs:
        axes - matplotlib axes.
        left, bottom, width, height - the region, in canvas units.
        label - text at the top edge.
        label_left - where the label starts, in canvas units.
    Output: none (draws).
    """
    region = FancyBboxPatch((left, bottom), width, height, boxstyle="round,pad=0.5,rounding_size=2",
                            facecolor=REGION_FACE, edgecolor=REGION_EDGE, linewidth=1.0,
                            linestyle="--", zorder=0)
    axes.add_patch(region)
    axes.text(label_left, bottom + height - 1.0, label, ha="left", va="top", fontsize=BODY_SIZE,
              fontstyle="italic", color="#444444")


def new_canvas(width_in, canvas_left, canvas_right, canvas_bottom, canvas_top):
    """
    A blank figure whose data units cover the given ranges, with equal scales.

    Inputs:
        width_in                    - figure width, in inches (the height
                                      follows from the ranges).
        canvas_left, canvas_right   - horizontal drawing units.
        canvas_bottom, canvas_top   - vertical drawing units.
    Outputs:
        figure, axes.
    """
    height_in = width_in * (canvas_top - canvas_bottom) / (canvas_right - canvas_left)
    figure, axes = plt.subplots(figsize=(width_in, height_in))
    axes.set_xlim(canvas_left, canvas_right)
    axes.set_ylim(canvas_bottom, canvas_top)
    axes.set_aspect("equal")
    axes.axis("off")
    return figure, axes


def make_holistic_diagram():
    """
    Problem -> AI solution -> output, saved to HOLISTIC_PATH.

    Inputs: none.  Output: none (writes the file).
    """
    figure, axes = new_canvas(8.0, 0, 100, 0, 50)

    # Left: the problem.
    draw_box(axes, 12, 25, 21, 38, "Problem",
             "Urinals splash back:\nstreams hit the\nwall steeply\n(> 30 deg)\n\n"
             "Streams miss:\nweak flow and the\ndribble fall short\n\n"
             "Users vary: height,\nflow, outlet size,\nstance and aim",
             PLAIN_FACE, PLAIN_EDGE)

    # Middle: the AI solution, three steps inside one region.
    draw_region(axes, 28, 3, 44, 44, "AI solution", 29)
    draw_box(axes, 50, 36, 40, 8, "1. Simulate an uncertain crowd",
             "physics model: 300 users x 2000 designs", PLAIN_FACE, PLAIN_EDGE)
    draw_box(axes, 50, 23.5, 40, 8, "2. Learn a fast surrogate",
             "random forest predicts splash and miss", ML_FACE, ML_EDGE)
    draw_box(axes, 50, 11, 40, 8, "3. Optimise the shape",
             "NSGA-II on the surrogate (7 genes)", EC_FACE, EC_EDGE)
    draw_tag(axes, 69, 27.5, "ML", ML_FACE, ML_EDGE)
    draw_tag(axes, 69, 15, "EC", EC_FACE, EC_EDGE)
    draw_arrow(axes, (50, 31.6), (50, 27.9), "", (0, 0), 0)
    draw_arrow(axes, (50, 19.1), (50, 15.4), "", (0, 0), 0)

    # Right: the output.
    draw_box(axes, 88, 25, 21, 38, "Output",
             "Trade-off designs\n(Pareto front):\nless splash vs\nless miss\n\n"
             "Verified with the\nreal simulator on\n1000 new users\n\n"
             "Best: splash 0.010,\nmiss 0.43 (bowl:\n0.47 and 0.45)",
             PLAIN_FACE, PLAIN_EDGE)

    draw_arrow(axes, (23.2, 25), (27.4, 25), "", (0, 0), 0)
    draw_arrow(axes, (72.6, 25), (76.8, 25), "", (0, 0), 0)

    figure.savefig(HOLISTIC_PATH, dpi=DPI, bbox_inches="tight", facecolor="white")
    plt.close(figure)
    print("Saved " + HOLISTIC_PATH)


def make_modular_diagram():
    """
    One box per module, with inputs and outputs on the arrows. Saves MODULAR_PATH.

    Inputs: none.  Output: none (writes the file).
    """
    figure, axes = new_canvas(8.0, 0, 100, -4, 124)

    # Background regions: data generation (slow, physics) and the loop (fast).
    draw_region(axes, 1, 53, 98, 69, "Data generation with the physics simulator (2000 designs, about 3 hours)", 2)
    draw_region(axes, 1, 12, 98, 26, "Optimisation loop (surrogate only, about 2 minutes per run)", 32)

    # --- Data generation ---
    draw_box(axes, 20, 110, 34, 13, "Crowd generator",
             "inseam height (normal), peak flow,\noutlet size, standing distance,\n"
             "aim error, 5 dribble slices, seed",
             PLAIN_FACE, PLAIN_EDGE)
    draw_box(axes, 78, 110, 34, 13, "Latin hypercube sampler",
             "spreads designs evenly over\nthe 7 gene ranges; keeps only\nvalid designs (seed 1)",
             PLAIN_FACE, PLAIN_EDGE)
    draw_box(axes, 78, 88, 34, 13, "Chromosome decoder",
             "7 genes -> smooth spline\n-> 2D side profile",
             PLAIN_FACE, PLAIN_EDGE)
    draw_box(axes, 30, 88, 40, 13, "Simulator",
             "aiming -> projectile stream\n-> first hit -> impact angle",
             PLAIN_FACE, PLAIN_EDGE)
    draw_box(axes, 78, 64, 34, 11, "Splash model",
             "angle -> relative splash", PLAIN_FACE, PLAIN_EDGE)
    draw_box(axes, 30, 64, 40, 11, "Evaluator",
             "volume-weighted scores over\nall users and slices", PLAIN_FACE, PLAIN_EDGE)

    draw_arrow(axes, (20, 103.1), (24, 94.9), "users", (27, 99), 0)
    draw_arrow(axes, (78, 103.1), (78, 94.9), "2000 designs\n(7 genes each)", (88.5, 99), 0)
    draw_arrow(axes, (60.6, 88), (50.4, 88), "2D profile", (55.5, 91.8), 0)
    draw_arrow(axes, (30, 81.1), (30, 69.9), "caught / missed,\nangle per stream", (18, 75.5), 0)
    draw_arrow(axes, (50.4, 83), (60.6, 68), "impact angle", (59.5, 77.5), 0)
    draw_arrow(axes, (60.6, 62), (50.4, 62), "relative\nsplash", (55.5, 66), 0)

    # --- The dataset, between the two regions ---
    draw_box(axes, 25, 45.5, 30, 9, "dataset.csv",
             "2000 rows: genes, scores", DATA_FACE, DATA_EDGE)
    draw_arrow(axes, (30, 58.1), (30, 50.4), "splash_fraction,\nmiss_fraction", (45, 54.5), 0)

    # --- The loop ---
    draw_box(axes, 25, 24, 34, 10, "Surrogate",
             "random forest, 5-fold CV", ML_FACE, ML_EDGE)
    draw_box(axes, 75, 24, 38, 19, "NSGA-II (pymoo)",
             "SBX crossover,\npolynomial mutation,\ntournament selection,\n"
             "constrained domination\n(constraint check on\nthe decoded profile)",
             EC_FACE, EC_EDGE)
    draw_tag(axes, 9.5, 29, "ML", ML_FACE, ML_EDGE)
    draw_tag(axes, 93.5, 33.5, "EC", EC_FACE, EC_EDGE)
    draw_arrow(axes, (25, 40.6), (25, 29.4), "train", (29.5, 39.5), 0)
    draw_arrow(axes, (55.6, 27), (42.4, 27), "candidate genes\n(100 per gen.)", (49, 32), 0)
    draw_arrow(axes, (42.4, 21), (55.6, 21), "predicted\nsplash, miss", (49, 16.2), 0)

    # --- Verification and output ---
    draw_box(axes, 25, 2, 40, 10, "Verification",
             "real simulator, new 1000-user crowd\n(seed 2027)", PLAIN_FACE, PLAIN_EDGE)
    draw_box(axes, 80, 2, 30, 10, "Final designs",
             "trade-off designs,\nscores and figures", DATA_FACE, DATA_EDGE)
    draw_arrow(axes, (68, 14.1), (40, 7.4), "Pareto front\n(10 picked)", (60, 9.6), 0)
    draw_arrow(axes, (45.4, 2), (64.6, 2), "", (0, 0), 0)

    # Legend for the module types.
    legend_items = [Patch(facecolor=ML_FACE, edgecolor=ML_EDGE, label="ML: machine learning"),
                    Patch(facecolor=EC_FACE, edgecolor=EC_EDGE, label="EC: evolutionary computation"),
                    Patch(facecolor=PLAIN_FACE, edgecolor=PLAIN_EDGE, label="physics / sampling"),
                    Patch(facecolor=DATA_FACE, edgecolor=DATA_EDGE, label="data and results")]
    axes.legend(handles=legend_items, loc="upper center", bbox_to_anchor=(0.5, 0.0), ncol=4,
                fontsize=BODY_SIZE, frameon=False)

    figure.savefig(MODULAR_PATH, dpi=DPI, bbox_inches="tight", facecolor="white")
    plt.close(figure)
    print("Saved " + MODULAR_PATH)


def main():
    """
    Make both diagrams.

    Inputs: none.  Outputs: none (writes two files).
    """
    os.makedirs("outputs", exist_ok=True)
    make_holistic_diagram()
    make_modular_diagram()


if __name__ == "__main__":
    main()
