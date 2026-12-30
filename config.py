"""
config.py - every constant used by the project, in one place.

Each constant has a comment saying where it comes from:
  [PAPER]     Thurairajah et al. 2025, "Splash-free urinals for global
              sustainability and accessibility", PNAS Nexus,
              doi 10.1093/pnasnexus/pgaf087
  [SOURCE]    another published source, cited next to the value
  [CHOICE]    a choice made for this project (e.g. sensitivity cases),
              explained next to the value
  [PHYSICS]   a standard physical constant or unit conversion
  [NUMERICAL] a setting for the computer simulation, not a physical fact
  [TODO]      a PLACEHOLDER. The number is NOT from a source. It is only
              there so the code can run. It must be replaced with a
              sourced value before any results are reported.

Coordinate system used everywhere (2D side view):
  x = horizontal distance from the wall the urinal hangs on, in metres.
      x = 0 is the wall; x grows towards the user.
  z = height above the floor, in metres. z = 0 is the floor.
"""

# ---------------------------------------------------------------------------
# Physical constants
# ---------------------------------------------------------------------------

# Acceleration due to gravity. [PHYSICS] standard gravity, 9.81 m/s^2.
GRAVITY_M_PER_S2 = 9.81

# ---------------------------------------------------------------------------
# Splash criterion
# ---------------------------------------------------------------------------

# Splash nearly stops when the stream meets the surface at this angle or less.
# [PAPER] critical impinging angle of 30 degrees.
CRITICAL_ANGLE_DEG = 30.0

# Tolerance used ONLY when labelling a hit "splash-free" in printed tables and
# plots: a hit counts if angle <= CRITICAL_ANGLE_DEG + this tolerance, in degrees.
# [NUMERICAL] covers the small error of the Euler steps used to trace the
# Cornucopia (its angles come out at about 30.006 to 30.009 degrees, not
# exactly 30). The simulator itself still uses the strict 30 degree limit.
SPLASH_FREE_TOLERANCE_DEG = 0.1

# Relative splash Q*/Q*90 at the critical angle (splash compared with a
# head-on, 90 degree hit).
# [PAPER] "at theta = 30 deg, the splash is reduced by about 95% from
# maximum splash", so Q*/Q*90 is about 0.05 at 30 degrees.
# Used only by the PLACEHOLDER curve in src/splash_model.py.
SPLASH_RELATIVE_AT_CRITICAL = 0.05

# Which splash curve the scores use (src/splash_model.py, D30).
# [PAPER] "paper_centre": the centre of the "Theoretical - Medium Height
# Medium Flow" band of Fig. 2 (Thurairajah et al. 2025), digitised by hand
# into docs/fig2_digitised.csv. Not Eq. 7: coded as printed it gives
# negative values and 1/pi at 90 degrees.
# Other choices: "paper_lower", "paper_upper" (the band's edges, for the
# sensitivity analysis) and "placeholder" (the old PLACEHOLDER curve, D6,
# used for every result before tag v1-placeholder-splash).
SPLASH_CURVE = "paper_centre"

# ---------------------------------------------------------------------------
# Users
# ---------------------------------------------------------------------------

# Inseam heights of the user population, in centimetres.
# [PAPER] 5th, 50th and 95th percentile inseam heights.
INSEAM_HEIGHT_5TH_CM = 79.6
INSEAM_HEIGHT_50TH_CM = 86.6
INSEAM_HEIGHT_95TH_CM = 93.3

# The same three heights as a list, with a label for each, so scripts
# can loop over them.
INSEAM_HEIGHTS_CM = [INSEAM_HEIGHT_5TH_CM, INSEAM_HEIGHT_50TH_CM, INSEAM_HEIGHT_95TH_CM]
INSEAM_LABELS = ["5th", "50th", "95th"]

# Urine flow rates, in litres per minute.
# [PAPER] flow rates 0.4, 0.7 and 1.9 L/min.
FLOW_RATES_L_PER_MIN = [0.4, 0.7, 1.9]

# Aim angle of the stream as it leaves the body, in degrees above horizontal
# (pointing towards the wall). 0 means the stream leaves horizontally.
# [PAPER] the paper models the stream as parabolas z = k*r^2 that leave
# the urethra horizontally, so the angle is 0.
AIM_ANGLE_DEG = 0.0

# Paper used inseam height as the user height cases (Thurairajah et al. 2025).
# So the stream leaves the body at a height equal to the inseam height.

# Physiological range of outlet (urethral orifice) diameters, in millimetres.
# [SOURCE] Wheeler et al. 2012, PLoS ONE, doi 10.1371/journal.pone.0047133:
# they tested orifice circumferences of 6 to 33 mm to reflect the
# physiological range. Diameter = circumference / pi, so about 2 to 10.5 mm.
# (Wheeler et al. is the paper's ref. 22, the basis of its test nozzle.)
OUTLET_DIAMETER_RANGE_MM = (2.0, 10.5)

# Outlet diameters used as sensitivity cases, in millimetres.
# Each is used to turn the flow rate into an exit speed:
#   speed = flow rate / outlet area.
# Results are run for every value in the list, to show how sensitive they are.
# [CHOICE] sensitivity cases chosen by the student, inside the sourced range
# above. No single "true" diameter is used, because it varies between people.
URETHRA_OUTLET_DIAMETERS_MM = [3.0, 5.0, 7.0]

# Step 1 only: horizontal distance from the WALL to the stream's exit point of
# the fixed users, in centimetres. It is also the distance from the wall of the
# Cornucopia's design source point (the point its curve is traced from), so in
# Step 1 every stream starts exactly at that design point, as in the paper.
# (The crowd in Step 2 onwards stands a distance from the urinal's FRONT
# instead: see STANDING_DISTANCE_RANGE_CM.)
# [TODO] PLACEHOLDER - NOT a sourced value. Find a sourced value
# (e.g. from the paper or from standing-position studies).
DESIGN_SOURCE_DISTANCE_CM = 40.0

# ---------------------------------------------------------------------------
# Simulated crowd of users (Step 2, src/population.py)
# ---------------------------------------------------------------------------
# Each user in the crowd gets random values drawn from the distributions below.

# Inseam height: normal distribution, in centimetres.
# Mean: [PAPER] the 50th percentile, 86.6 cm.
# Standard deviation: fitted to the paper's 5th and 95th percentiles. In a
# normal distribution the 5th and 95th percentiles sit 1.645 standard
# deviations below and above the mean, so they are 2 * 1.645 apart:
#   sd = (93.3 - 79.6) / (2 * 1.645) = 13.7 / 3.29 = 4.16 cm
# [CHOICE] assuming a normal shape is our choice. The paper's percentiles are
# not exactly symmetric (79.6 and 93.3 have midpoint 86.45, not 86.6), so the
# normal shape is a close, not perfect, fit.
NORMAL_Z_AT_95TH_PERCENTILE = 1.645
INSEAM_HEIGHT_MEAN_CM = INSEAM_HEIGHT_50TH_CM
INSEAM_HEIGHT_SD_CM = ((INSEAM_HEIGHT_95TH_CM - INSEAM_HEIGHT_5TH_CM)
                       / (2.0 * NORMAL_Z_AT_95TH_PERCENTILE))

# Standing distance: uniform between these two values, in centimetres.
# It is measured from the FRONT of the urinal (the point of the profile that
# sticks out furthest from the wall, normally the lip) to the stream's exit
# point, not from the wall. Real users stand relative to the urinal's front
# edge, so a deeper urinal does not bring them closer to its lip.
# [CHOICE] measuring from the front (see docs/DECISIONS.md, D18).
# [TODO] PLACEHOLDER - NOT a sourced range: no published source was found.
# 10 to 30 cm in front of the urinal's front edge. How much the results
# depend on it is to be tested (a sensitivity run with other ranges).
STANDING_DISTANCE_RANGE_CM = (10.0, 30.0)

# Peak flow rate: uniform between these two values, in litres per minute.
# [TODO] PLACEHOLDER distribution. The two ends are the paper's medium and
# high tested flow rates (0.7 and 1.9 L/min); the paper's low rate (0.4) is
# left out because the dribble slices already cover low flow. A uniform
# spread is NOT sourced. Replace with a sourced peak-flow distribution.
# [CHOICE] narrowed from 0.4 to 1.9 (see docs/DECISIONS.md, D23).
PEAK_FLOW_RANGE_L_PER_MIN = (0.7, 1.9)

# Outlet diameter: uniform between these two values, in millimetres.
# [TODO] PLACEHOLDER distribution, inside the sourced range
# OUTLET_DIAMETER_RANGE_MM (Wheeler et al. 2012). The uniform spread is NOT
# sourced.
# [CHOICE] narrowed from 3 to 7 mm (see docs/DECISIONS.md, D23): drawing
# low flow and a wide outlet independently made unrealistically slow jets.
POPULATION_OUTLET_DIAMETER_RANGE_MM = (3.0, 5.0)

# Sensitivity case for later (not used by any script yet): the old, wider
# crowd ranges, to test how much the narrowing changes the GA's answer.
SENSITIVITY_WIDE_PEAK_FLOW_RANGE_L_PER_MIN = (0.4, 1.9)
SENSITIVITY_WIDE_OUTLET_DIAMETER_RANGE_MM = (3.0, 7.0)

# Aim error: normal distribution with mean 0, in degrees. It is added to the
# angle the user aims at (see "Aiming" below); a positive error points the
# stream upwards.
# [TODO] PLACEHOLDER - NOT a sourced value. Find a source for how much users'
# aim varies in the vertical plane.
AIM_ERROR_SD_DEG = 5.0

# Aiming (src/aiming.py). Each crowd user aims: for each design, they launch
# their PEAK-flow stream at the angle that passes exactly through a target
# point inside the urinal (worked out with the projectile formula), then their
# aim error is added. Step 1 does not aim: it keeps the paper's horizontal
# launch (AIM_ANGLE_DEG).
#
# Where the target is: this fraction of the way along the urinal's inner
# surface, measured from the lip to where the surface meets the wall.
# [TODO] PLACEHOLDER - NOT sourced. 0.5 = the middle of the inner wall.
AIM_TARGET_FRACTION = 0.5

# Allowed launch angles, in degrees above horizontal (negative = downwards).
# The formula's angle is clipped to this range.
# [CHOICE] wide enough for a fast stream aimed down at a close target, and for
# a slow stream aimed up to reach as far as it can.
AIM_MIN_DEG = -60.0
AIM_MAX_DEG = 60.0

# Angle used when the target is out of reach (the stream is too slow to get
# there at any angle), in degrees. [PHYSICS] 45 degrees gives the longest
# throw on level ground; the stream is then left to miss naturally.
AIM_OUT_OF_REACH_DEG = 45.0

# The old search (aiming.aim_by_search), kept ONLY to test the formula.
# Gap between two angles tried, in degrees. [NUMERICAL]
AIM_SEARCH_STEP_DEG = 1.0

# Time step of the search's streams, in seconds. [NUMERICAL] 10 times
# TIME_STEP_S: over 0.005 s a straight piece is within about 0.03 mm of the
# curve (g * t^2 / 8), so the landing point barely changes.
AIM_SEARCH_TIME_STEP_S = 0.005

# Number of users in the crowd, and the seed of the random number generator.
# [NUMERICAL] The SAME seed is used for every design, so every design is
# judged by exactly the same crowd (see src/population.py).
POPULATION_SIZE = 1000
POPULATION_SEED = 42

# ---------------------------------------------------------------------------
# Flow over time: the "dribble" (Step 2, src/evaluate.py)
# ---------------------------------------------------------------------------
# A void does not keep its peak flow: it rises, holds, then falls off to a
# weak dribble. We split each void into a few slices. Each slice is one
# simulated stream at a fraction of the user's peak flow, and carries a share
# of the void's volume.

# Flow of each slice, as a fraction of the user's peak flow rate.
# [TODO] PLACEHOLDER - NOT sourced. Replace with a sourced flow-time curve
# (e.g. from uroflowmetry studies).
DRIBBLE_FLOW_FRACTIONS = [1.0, 0.75, 0.5, 0.25, 0.1]

# Share of the void's volume carried by each slice. Must add up to 1.
# [TODO] PLACEHOLDER - NOT sourced. Equal shares are used only because they
# assume nothing about how long each slice lasts. (If every slice lasted the
# same time, the faster slices would carry more of the volume.)
DRIBBLE_VOLUME_SHARES = [0.2, 0.2, 0.2, 0.2, 0.2]

# ---------------------------------------------------------------------------
# Urinal geometry
# ---------------------------------------------------------------------------

# Range of heights of the urinal lip (front rim) above the floor, in millimetres.
# [PAPER] lip height range 140 to 430 mm.
LIP_HEIGHT_MIN_MM = 140.0
LIP_HEIGHT_MAX_MM = 430.0

# Lip height of the "commercial" baseline bowl, in millimetres.
# [TODO] PLACEHOLDER - uses the paper's upper limit (430 mm) only as a
# stand-in. Replace with the lip height of a real commercial urinal.
BASELINE_LIP_HEIGHT_MM = LIP_HEIGHT_MAX_MM

# How far the lip of the baseline bowl sticks out from the wall, in millimetres.
# [TODO] PLACEHOLDER - NOT a sourced value. Measure or source a real urinal.
BASELINE_BOWL_DEPTH_MM = 350.0

# Height of the top of the baseline bowl above its lip, in millimetres.
# [TODO] PLACEHOLDER - NOT a sourced value. Measure or source a real urinal.
BASELINE_BOWL_HEIGHT_MM = 600.0

# Number of control points that describe a urinal profile. These numbers
# will later be the GA chromosome.
# [NUMERICAL] a design choice: more points = more freedom, slower search.
NUM_CONTROL_POINTS = 6

# Number of points used to draw the smooth curve through the control points.
# [NUMERICAL] dense enough that each little straight piece is about 1 cm or
# shorter, so impact angles are measured on a smooth curve, not at corners.
PROFILE_SAMPLES = 200

# ---------------------------------------------------------------------------
# GA chromosome (Step 3, src/chromosome.py)
# ---------------------------------------------------------------------------
# A design is a list of 7 real numbers ("genes"). Each gene has a lower and
# an upper bound. src/chromosome.py explains what each gene does to the shape.

# Gene 0: lip height above the floor, in mm.
# [PAPER] the accessibility range 140 to 430 mm (same as LIP_HEIGHT_*_MM).
LIP_HEIGHT_RANGE_MM = (LIP_HEIGHT_MIN_MM, LIP_HEIGHT_MAX_MM)

# Gene 1: how far the lip sticks out from the wall, in mm.
# [TODO] PLACEHOLDER range - NOT sourced. The upper end equals the practical
# size cap MAX_PROTRUSION_MM (300 mm), so no sampled design is wasted by
# sticking out too far (see docs/DECISIONS.md, D20). It must stay at or below
# that cap.
LIP_PROJECTION_RANGE_MM = (100.0, 300.0)

# Gene 2: height of the top of the urinal, where it meets the wall, in mm
# above the floor.
# [TODO] PLACEHOLDER range - NOT sourced. Chosen so the top is always above
# the lip, and reaches above most users' stream heights (about 0.74 to 0.99 m).
TOP_HEIGHT_RANGE_MM = (700.0, 1300.0)

# Genes 3 to 6: distance of the inner wall from the back wall at 4 evenly
# spaced heights between the lip and the top, as a FRACTION of the lip
# projection (0 = on the back wall, 1 = as far out as the lip).
# [CHOICE] fractions keep every offset tied to the lip, whatever its size.
WALL_OFFSET_FRACTION_RANGE = (0.0, 1.0)

# Names and bounds of all 7 genes, in chromosome order.
GENE_NAMES = ["lip_height_mm", "lip_projection_mm", "top_height_mm",
              "wall_offset_1", "wall_offset_2", "wall_offset_3", "wall_offset_4"]
GENE_LOWER_BOUNDS = [LIP_HEIGHT_RANGE_MM[0], LIP_PROJECTION_RANGE_MM[0], TOP_HEIGHT_RANGE_MM[0],
                     WALL_OFFSET_FRACTION_RANGE[0], WALL_OFFSET_FRACTION_RANGE[0],
                     WALL_OFFSET_FRACTION_RANGE[0], WALL_OFFSET_FRACTION_RANGE[0]]
GENE_UPPER_BOUNDS = [LIP_HEIGHT_RANGE_MM[1], LIP_PROJECTION_RANGE_MM[1], TOP_HEIGHT_RANGE_MM[1],
                     WALL_OFFSET_FRACTION_RANGE[1], WALL_OFFSET_FRACTION_RANGE[1],
                     WALL_OFFSET_FRACTION_RANGE[1], WALL_OFFSET_FRACTION_RANGE[1]]

# ---------------------------------------------------------------------------
# Constraints on a design (Step 3, src/constraints.py)
# ---------------------------------------------------------------------------

# Largest distance any part of the urinal may stick out from the wall, in mm.
# [TODO] PLACEHOLDER - NOT sourced. A limit on how far the urinal reaches into
# the room. (Users now stand a distance from the urinal's front, so this limit
# is no longer needed to keep them out of the urinal.) Find a source, e.g. a
# building guide on how far fittings may project.
MAX_PROTRUSION_MM = 300.0

# Smallest slope (angle above horizontal) any part of the surface may have,
# so liquid runs down to the drain instead of sitting in a flat patch, in degrees.
# [TODO] PLACEHOLDER - NOT sourced. Find a drainage slope from a plumbing
# standard or a urinal design guide.
MIN_DRAIN_SLOPE_DEG = 5.0

# ---------------------------------------------------------------------------
# Training dataset for the ML helper (Step 3, make_dataset.py)
# ---------------------------------------------------------------------------

# Number of random valid designs to score. [NUMERICAL] a starting size.
# Changing it changes EVERY design, because the Latin hypercube slices depend
# on how many designs are made. make_dataset.py notices this and stops.
DATASET_SIZE = 2000

# Size of the crowd each design is scored on. Same seed as Step 2
# (POPULATION_SEED), so it is the first 300 users of the Step 2 crowd.
# [NUMERICAL] smaller than 1000 to save time; check_crowd_size.py checks
# whether 300 is enough.
DATASET_CROWD_SIZE = 300

# Seed for the random designs. [NUMERICAL] fixed, so a stopped run can be
# restarted and makes exactly the same designs again.
DATASET_DESIGN_SEED = 1

# check_crowd_size.py: how many random designs to compare, and their seed.
# [NUMERICAL]
CROWD_CHECK_DESIGNS = 20
CROWD_CHECK_SEED = 7

# ---------------------------------------------------------------------------
# ML surrogate (Step 4, src/surrogate.py and run_step4.py)
# ---------------------------------------------------------------------------

# The scores the surrogate learns to predict, one random forest each.
SURROGATE_SCORE_NAMES = ["splash_fraction", "miss_fraction"]

# Trees in each random forest. [NUMERICAL] a starting size: more trees give a
# smoother average but take longer; to be checked once the full dataset exists.
SURROGATE_NUMBER_OF_TREES = 300

# Cross-validation: number of folds, and the seed for the split and forests.
# [NUMERICAL] 5 folds is a common choice: each forest trains on 80% of rows.
SURROGATE_FOLDS = 5
SURROGATE_SEED = 0

# The surrogate gate (run_step5.py): the GA only runs if the cross-validated
# R^2 is at least this for EVERY score. [NUMERICAL] our choice: below 0.7 the
# forest explains less than 70% of the differences between designs, too
# little to trust its ranking of designs.
SURROGATE_MIN_R2 = 0.7

# ---------------------------------------------------------------------------
# Genetic algorithm: NSGA-II (Step 5, src/ga.py and run_step5.py)
# ---------------------------------------------------------------------------

# Designs in each generation, and how many generations. [NUMERICAL] common
# starting sizes for 7 genes and 2 objectives; the surrogate is fast, so
# 100 x 200 = 20,000 predictions take seconds. To be checked: the front
# should stop moving well before the last generation.
GA_POPULATION_SIZE = 100
GA_GENERATIONS = 200

# Independent GA runs, one per seed, to see whether the front depends on luck.
GA_SEEDS = [1, 2, 3, 4, 5]

# SBX crossover (simulated binary crossover): the chance that two parents are
# crossed, and its distribution index (larger = children closer to their
# parents). [NUMERICAL] the usual values for NSGA-II (Deb et al. 2002; also
# pymoo's defaults).
GA_CROSSOVER_PROBABILITY = 0.9
GA_CROSSOVER_ETA = 15.0

# Polynomial mutation: its distribution index (larger = smaller changes),
# and the chance that each gene is mutated (1 / number of genes, so about
# one gene per child). [NUMERICAL] the usual values for NSGA-II.
GA_MUTATION_ETA = 20.0
GA_MUTATION_PROBABILITY_PER_GENE = 1.0 / len(GENE_NAMES)

# How many designs to pick from the final Pareto front, spread along it, and
# check with the real simulator. [NUMERICAL] our choice: about 10 designs at
# about 25 s each on 1000 users.
GA_DESIGNS_TO_VERIFY = 10

# Verification crowd: NEW users, not the ones the dataset was scored on, to
# check the results hold for people the surrogate never saw. [NUMERICAL] a
# seed different from POPULATION_SEED (42); 1000 users as in Step 2.
VERIFY_CROWD_SIZE = 1000
VERIFY_CROWD_SEED = 2027

# ---------------------------------------------------------------------------
# Cornucopia profile (second baseline, from the paper)
# ---------------------------------------------------------------------------
# The paper's Cornucopia wall meets every stream parabola z = k*r^2 at the
# critical angle (its Eqs. 1 and 4). The paper gives the shape without units
# (scaled by inseam height) and does not state where the curve starts, so
# the start point below is a placeholder.

# Height of the design source point (where the streams start), in cm.
# [PAPER] the median inseam height (86.6 cm), the paper's main test height.
# Using it as the single design point is this project's choice.
CORNUCOPIA_DESIGN_HEIGHT_CM = INSEAM_HEIGHT_50TH_CM

# The design source point stands DESIGN_SOURCE_DISTANCE_CM from the wall (a TODO above).

# Start of the curve (its lip), measured from the design source point:
# horizontal distance towards the wall, and drop below the source, in cm.
# [TODO] PLACEHOLDERS - NOT from the paper. They set where the curve starts,
# and so how large and how high the Cornucopia is.
# NOTE: with these values the lip is at 86.6 - 6.0 = 80.6 cm, above the 5th
# percentile source height (79.6 cm). So in run_step1.py every 5th percentile
# stream misses the Cornucopia. That miss comes from this PLACEHOLDER start
# point, not from the paper's design.
CORNUCOPIA_START_DISTANCE_CM = 5.0
CORNUCOPIA_START_DROP_CM = 6.0

# The Cornucopia used with the CROWD (Step 2 onwards) is traced again, for the
# median user standing at the median standing distance. The Step 1 version
# above stays as it is, so the Step 1 check against the paper is unchanged.
#
# Distance of its design source point in front of the lip, in cm.
# [CHOICE] the median of the crowd's standing distance: the middle of the
# uniform range (10 + 30) / 2 = 20 cm. The source height is the median inseam
# height, CORNUCOPIA_DESIGN_HEIGHT_CM, as in Step 1.
CORNUCOPIA_CROWD_START_DISTANCE_CM = (STANDING_DISTANCE_RANGE_CM[0]
                                      + STANDING_DISTANCE_RANGE_CM[1]) / 2.0

# Drop of its lip below the source point, in cm.
# [CHOICE] scaled with the start distance, 6 x 20 / 5 = 24 cm, so the curve
# starts at the same angle from the source as the Step 1 version and keeps its
# shape. (Keeping a 6 cm drop would put the lip at 80.6 cm, and only streams
# faster than about 1.8 m/s would clear it.) It inherits the Step 1 TODO.
CORNUCOPIA_CROWD_START_DROP_CM = (CORNUCOPIA_START_DROP_CM * CORNUCOPIA_CROWD_START_DISTANCE_CM
                                  / CORNUCOPIA_START_DISTANCE_CM)

# How far both Cornucopias' lips stick out from the wall, in cm.
# [CHOICE] the same as the Step 1 version: 40 - 5 = 35 cm. So the crowd
# version differs only in where its design point is.
CORNUCOPIA_LIP_DISTANCE_CM = DESIGN_SOURCE_DISTANCE_CM - CORNUCOPIA_START_DISTANCE_CM

# Size of each small horizontal Euler step when tracing the curve, in mm.
# [NUMERICAL] small enough that the traced curve is smooth.
CORNUCOPIA_STEP_MM = 0.5

# ---------------------------------------------------------------------------
# Simulation settings
# ---------------------------------------------------------------------------

# Time between two points of the stream trajectory, in seconds.
# [NUMERICAL] small enough that the line between two points is almost straight.
TIME_STEP_S = 0.0005

# Longest time we follow the stream, in seconds.
# [NUMERICAL] much longer than any stream takes to fall about 1 m to the floor.
MAX_TIME_S = 2.0

# Height of the wall drawn above the urinal, in metres.
# [NUMERICAL] only closes off the simulated space; not a property of a room.
WALL_TOP_HEIGHT_M = 2.5

# How far the floor extends from the wall, in metres.
# [NUMERICAL] only closes off the simulated space; not a property of a room.
FLOOR_LENGTH_M = 5.0

# ---------------------------------------------------------------------------
# Unit conversions [PHYSICS]
# ---------------------------------------------------------------------------

CM_TO_M = 0.01
MM_TO_M = 0.001
LITRES_TO_M3 = 0.001
MINUTES_TO_S = 60.0

# ---------------------------------------------------------------------------
# List of placeholders, so scripts can warn about them when they run.
# ---------------------------------------------------------------------------

TODO_VALUES = [
    "DESIGN_SOURCE_DISTANCE_CM",
    "STANDING_DISTANCE_RANGE_CM",
    "PEAK_FLOW_RANGE_L_PER_MIN",
    "POPULATION_OUTLET_DIAMETER_RANGE_MM",
    "AIM_ERROR_SD_DEG",
    "DRIBBLE_FLOW_FRACTIONS",
    "DRIBBLE_VOLUME_SHARES",
    "LIP_PROJECTION_RANGE_MM",
    "TOP_HEIGHT_RANGE_MM",
    "MAX_PROTRUSION_MM",
    "MIN_DRAIN_SLOPE_DEG",
    "AIM_TARGET_FRACTION",
    "BASELINE_LIP_HEIGHT_MM",
    "BASELINE_BOWL_DEPTH_MM",
    "BASELINE_BOWL_HEIGHT_MM",
    "CORNUCOPIA_START_DISTANCE_CM",
    "CORNUCOPIA_START_DROP_CM",
]
