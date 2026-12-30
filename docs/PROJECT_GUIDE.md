# Project guide: urinal-ga

A learning guide for the CM4607 viva. It explains what every part of the
project does, why it is there, and how to check it by hand.

Rule: whenever code is added or changed, this guide is updated in the same
commit (process log, file guide and function guide).

The reasons behind each design choice, with alternatives and evidence, are in
`docs/DECISIONS.md`.

---

## 1. The big picture

### The problem

Urinals splash. Thurairajah et al. 2025 (PNAS Nexus, doi 10.1093/pnasnexus/pgaf087)
found that splash nearly stops when the stream meets the surface at **30 degrees
or less**. A head-on hit (90 degrees) splashes the most.

So a good urinal is one whose surface meets every user's stream at a shallow
angle. This project builds a tool to test urinal shapes, and later to search
for good shapes with a genetic algorithm (GA) helped by a machine-learning (ML)
model.

### The pipeline

```
user data  ->  stream  ->  urinal profile  ->  simulator  ->  splash / miss  ->  crowd scores  ->  (later) GA and ML
```

1. **User data** (`src/users.py`). Who is using the urinal: their height, how
   far in front of the urinal they stand, their flow rate and their aim.
2. **Stream** (`src/stream.py`). The path of the urine stream, worked out as a
   thrown object under gravity (projectile motion).
3. **Urinal profile** (`src/geometry.py`). The shape of the urinal seen from the
   side. It is built from a short list of numbers, which will later be the GA's
   "genes".
4. **Simulator** (`src/simulator.py`). Finds the first thing the stream hits.
   If it hits the urinal, it is "caught" and we measure the impact angle.
   Otherwise it is "missed".
5. **Splash** (`src/splash_model.py`). Turns the impact angle into a splash amount,
   relative to a head-on hit.
6. **Crowd and scores** (`src/population.py`, `src/evaluate.py`). A random
   crowd of users, each with a flow that falls to a dribble, gives two scores
   for one design: `splash_fraction` and `miss_fraction`.
7. **Later: GA** (`src/ga.py`). Tries many shapes and keeps the best ones.
8. **Later: ML surrogate** (`src/surrogate.py`). A fast model that predicts the
   simulator's answer, so the GA can test more shapes quickly.

### Everything is 2D, seen from the side

- `x` = horizontal distance from the wall, in metres. The wall is `x = 0`.
  The user stands at positive `x`. In the crowd (Step 2 onwards), each user
  stands their standing distance in front of the urinal's front edge, so
  their distance from the wall depends on the design.
- `z` = height above the floor, in metres. The floor is `z = 0`.

---

## 2. Process log

### Step 0: Project set-up (2026-12-22)

- **What we did:** we created the folder structure, `requirements.txt`,
  `.gitignore` and a `config.py` holding every constant. Each constant is
  labelled with where it comes from: `[PAPER]`, `[PHYSICS]`, `[NUMERICAL]` or
  `[TODO]`.
- **Why:** one place for all numbers makes it easy to see which ones are
  sourced and which are guesses. A placeholder can then never hide inside the
  code.
- **Output:** no results yet.
- **Uncertain:** several physical numbers were not available, so they are
  `[TODO]` placeholders (see section 5).

### Step 1: First simulator (2026-12-22)

- **What we did:** we wrote the user, stream, geometry and simulator modules,
  plus a test file. `run_step1.py` runs the paper's 3 inseam heights × 3 flow
  rates (9 users) on a simple "commercial" bowl.
- **Why:** before searching for good shapes, we need a reliable way to score
  one shape.
- **Output:** all 9 streams were caught, at angles of about 60 to 76 degrees,
  well above the 30 degree target. This matches the paper's message:
  ordinary bowls are hit too steeply.
- **Uncertain:** the profile was only 6 straight lines, so some angles were
  measured at corners. All results depended on placeholder values.

### Step 1b: Validation against the paper (2026-12-22)

- **What we did:**
  1. Profiles are now **smooth curves** (cubic splines) through the control
     points, sampled at 200 points. This means angles are no longer measured
     at corners.
  2. The simulator now closes every urinal with a **front face** from the lip
     down to the floor. This lets it handle shapes that slope down towards the
     wall, not only shapes that rise towards it.
  3. We added the paper's **Cornucopia** profile. It is traced step by step so
     that every stream from one design point meets it at exactly 30 degrees.
  4. We added a **placeholder splash model**: 1.0 for a head-on hit and 0.05 at
     30 degrees (the paper says splash falls by about 95% at 30 degrees).
  5. The outlet diameter is now a list **[3, 5, 7] mm**, run one value at a
     time, to show how sensitive the results are.
  6. `run_step1.py` now prints a table per outlet diameter and per urinal. It
     also saves `outputs/step1_compare.png`, with the bowl and the Cornucopia
     side by side and streams coloured green (30 degrees or less), red (above
     30 degrees) or grey (missed).
  7. We read the paper's online page to check how it builds the Cornucopia
     (see section 5 for what it does and does not say).
- **Why:** a simulator is only useful if it reproduces a known result. The
  Cornucopia is designed to give 30 degrees, so the simulator must report
  30 degrees for it.
- **Output:**
  - **Bowl:** every caught stream hits at 58.9 to 89.1 degrees. Not one is
    30 degrees or less. Relative splash is 0.51 to 1.0.
  - **Cornucopia:** every stream from the design height (50th percentile) that
    lands on it hits at 30.0 degrees. The test confirms 29.98 and 29.99
    degrees. Relative splash is 0.05.
  - The 95th percentile user (not the design height) hits at 36.9 to 41.5
    degrees. So the Cornucopia is best for the height it was designed for.
  - The 5th percentile user always misses the Cornucopia. Their stream starts
    at 79.6 cm, below the placeholder lip at 80.6 cm.
  - Changing the outlet from 3 to 7 mm changes the stream's parabola constant
    k by about 30 times. This completely changes which streams are caught.
- **Uncertain:**
  - Some Cornucopia rows show "30.0" but "splash_free = no". The true value is
    about 30.006 to 30.009 degrees, just over 30, because the Euler steps used
    to trace the curve are not perfectly exact. (Resolved in Step 1d with a
    display tolerance.)
  - The Cornucopia's start point is a placeholder, so its size and position
    are not the paper's.
  - The paper writes the angle as "±30 degrees" and does not say which sign the
    Cornucopia uses. We chose minus (explained in section 4).
  - In the commit history, one commit (`ea0dec9`) had a failing test. The
    next commit (`a5ad4fa`) fixed it.

### Step 1c: This guide (2026-12-22)

- **What we did:** we wrote this `docs/PROJECT_GUIDE.md`.
- **Why:** so every part can be understood and defended in the viva.
- **Output:** no code changed.

### Step 1d: Step 1 validation, fixes before Step 2 (2026-12-22)

- **What the tables showed:** this summarises Step 1b with the fixes below.
  - **Baseline bowl:** every caught stream hits at 58.9 to 89.1 degrees, for
    all 3 outlet sizes. No hit is splash-free. Relative splash is 0.51 to 1.0.
    One stream misses (5th percentile, 0.4 L/min, 7 mm): it is too slow, so it
    falls short of the lip.
  - **Cornucopia, design height (50th percentile):** every stream that lands
    on it hits at 30.0 degrees and is now labelled splash-free. That is 5
    streams across the 3 outlet sizes. Relative splash is 0.05. The other
    50th percentile streams either fall short of the lip (too slow) or fly
    over the top onto the wall (too fast).
  - **Cornucopia, 95th percentile:** 36.9 to 41.5 degrees. Better than the
    bowl, but not splash-free, because this user is not at the design height.
  - **Cornucopia, 5th percentile:** always misses.
- **Decisions:**
  1. **Display tolerance of 0.1 degrees.** In printed tables and plots, a hit
     is labelled splash-free if its angle is at most 30.1 degrees
     (`SPLASH_FREE_TOLERANCE_DEG`). It covers the Euler step error, because
     the Cornucopia angles come out at about 30.006 to 30.009 degrees. It is
     for display only: the simulator's own `splash_free` result is still
     strict (at most 30.0). The GA will use the strict value later.
  2. **Outlet diameter now has a source.** Wheeler et al. 2012 (PLoS ONE,
     doi 10.1371/journal.pone.0047133) tested orifice circumferences of 6 to
     33 mm, to reflect the physiological range. Diameter = circumference ÷ π,
     so that is about 2 to 10.5 mm (`OUTLET_DIAMETER_RANGE_MM`). Wheeler et al.
     is also the paper's ref. 22, the basis of its test nozzle. We keep
     [3, 5, 7] mm as sensitivity cases. They are a choice, but they now sit
     inside a sourced range. A new test checks that they do.
  3. **The 5th percentile misses are a placeholder effect.** `config.py` now
     says that these misses come from the placeholder Cornucopia start point
     (lip at 80.6 cm, above the 79.6 cm source), not from the paper.
- **Still a placeholder:**
  - Standing distance (40 cm).
  - The baseline bowl's lip height, depth and height (430, 350 and 600 mm).
  - The Cornucopia start point (5 cm out, 6 cm down).
  - The splash curve, which waits for the paper's Eq. 7.
  - The numerical step sizes, which have not yet been checked by halving them.

### Step 2a: A faster simulator (2026-12-23)

- **What we did:** we added `first_crossing()` to `src/simulator.py`. Before
  checking a stream piece against a surface exactly, it checks whether a box
  drawn around the piece overlaps a box drawn around the surface. If the boxes
  do not overlap, the two cannot cross, so the exact check is skipped. numpy
  does the box test for every pair at once.
- **Why:** Step 2 runs 1000 users × 5 flow slices = 5000 streams per design.
  The old simulator took about 0.11 s per stream on the bowl and 0.38 s on the
  Cornucopia. That is about 9 and 32 minutes per design.
- **Output:** about 3 ms per stream, roughly 100 times faster. On 576 test
  streams (3 profiles, many heights, distances, flows, outlets and aims) the
  new and old versions gave exactly the same result: the same surface, hit
  point and angle. A new test compares it with a brute-force search.
- **Uncertain:** nothing new. The answers are unchanged; only the speed is.

### Step 2b: A simulated crowd of users (2026-12-23)

- **What we did:** we added `src/population.py`. `make_population()` draws a
  crowd of random users. Each user gets:
  - an inseam height (normal: mean 86.6 cm, standard deviation 4.16 cm);
  - a standing distance (uniform, 30 to 50 cm, placeholder; 10 to 30 cm from
    the urinal's front edge since Step 3j);
  - a peak flow rate (uniform, 0.4 to 1.9 L/min, placeholder; 0.7 to 1.9
    since Step 3r);
  - an outlet diameter (uniform, 3 to 7 mm; 3 to 5 mm since Step 3r);
  - an aim error (normal: mean 0, standard deviation 5 degrees, placeholder).

  We also added the "dribble" settings to `config.py` (used in Step 2c), and
  a new test file, `tests/test_step2.py`.
- **Why:** a urinal must work for many different people, not just three test
  heights. A fixed random seed means every design meets exactly the same
  crowd, so the comparison between designs is fair and repeatable.
- **Output:** with seed 42 and 1000 users, the crowd's inseam heights have a
  mean of 86.5 cm and a standard deviation of 4.22 cm (target 86.6 and 4.16).
  They range from 73.8 to 98.7 cm.
- **Uncertain:** the standing distance range, the flow distribution, the aim
  error and the dribble slices are all placeholders. The normal shape for
  inseam height is our choice. The paper's percentiles are not perfectly
  symmetric: the midpoint of 79.6 and 93.3 is 86.45, not 86.6.

### Step 2c: Scoring one design on the crowd (2026-12-23)

- **What we did:** we added `src/evaluate.py`. `evaluate_design()` splits
  each user's void into 5 "dribble" slices. The flow falls from 100% of the
  user's peak to 75%, 50%, 25% and 10%, and each slice carries 20% of the
  volume. Each slice is simulated as one stream. The function returns two
  scores:
  - `splash_fraction`: the volume-weighted relative splash;
  - `miss_fraction`: the share of the volume that is not caught.

  Both are between 0 and 1, and lower is better. It also returns the list
  of impact angles for plots. Three new tests check the scores.
- **Why:** the GA needs one or two numbers per design. A weak dribble falls
  short much more easily than the peak flow, so a good shape must catch the
  slow streams too.
- **Output:** see Step 2d.
- **Uncertain:** the dribble fractions and shares are placeholders. We assume
  every user voids the same volume, and that the outlet stays the same size
  as the flow falls (so the speed falls in proportion to the flow).

### Step 2d: Both baselines on the crowd (2026-12-23)

- **What we did:** we wrote `run_step2.py`. It scores the bowl and the
  Cornucopia on the same crowd of 1000 users (seed 42). With 5 slices per
  user, that is 5000 streams per design. It prints the scores and the time
  taken, and saves `outputs/step2_scores.png`: a histogram of impact angles
  for each design, with a line at 30 degrees.
- **Why:** to see what a single score for a whole crowd looks like before a
  GA tries to lower it, and to measure how long one score takes.
- **Output** (measured with standing distance from the **wall**; see Step 3f
  for the scores with standing distance from the urinal's front):

  | Design | splash_fraction | miss_fraction | caught streams | caught at ≤ 30° | time |
  |---|---|---|---|---|---|
  | Baseline bowl | 0.575 | 0.245 | 3776 of 5000 | 0 | 9.7 s (1.9 ms per stream) |
  | Cornucopia | 0.076 | 0.554 | 2231 of 5000 | 393 | 31.2 s (6.2 ms per stream) |

  - **Bowl:** it catches most streams, but every hit is between about 44 and
    90 degrees. The middle 80% of hits lie between 58 and 79 degrees. Its misses come mostly from the weak dribble:
    at 10% of peak flow, 58% of streams fall short onto the floor or the
    front face.
  - **Cornucopia:** hits are spread from about 3 to 57 degrees, and 393 are at
    30 degrees or less. That is far better than the bowl. But it misses more
    than half of the volume: many streams hit the front face below its high,
    small placeholder lip (80.6 cm), and the fastest overshoot onto the wall
    above.
  - The Cornucopia's low splash score is partly because it misses so much: a
    miss adds no splash. **This is why both scores must be kept.** A design
    must be judged on splash and misses together.
  - The Cornucopia takes about 3 times longer than the bowl, because its
    traced profile has 700 pieces against the bowl's 200.
- **Uncertain:**
  - Every number in the table depends on the placeholders listed in
    section 5, especially the Cornucopia's start point and the dribble slices.
  - One design takes 10 to 30 seconds to score. A GA that tests thousands of
    designs would take many hours. This is the reason for the ML surrogate.

### Step 3a: The chromosome (2026-12-25)

- **What we did:** we added `src/chromosome.py`. A design is now a list of 7
  real numbers (a real-coded GA chromosome): lip height, lip projection, top
  height, and 4 wall offsets. `decode_chromosome()` turns the 7 numbers into a
  smooth profile using the existing spline code. Each gene's range is in
  `config.py` (see "The chromosome" in section 5). We also added the
  constraint and dataset settings to `config.py`, used in Steps 3b to 3d, and
  a new test file, `tests/test_step3.py`. We started `docs/DECISIONS.md`.
- **Why:** the GA needs a fixed-length list of numbers to cross over and
  mutate. Real numbers suit lengths and heights better than bits.
- **Output:** the example design [300, 250, 900, 0.8, 0.6, 0.4, 0.2] decodes to
  200 points, from the lip at (0.25 m, 0.30 m) to the wall at 0.90 m.
- **Uncertain:** the lip projection and top height ranges are placeholders.

### Step 3b: Constraints (2026-12-25)

- **What we did:** we added `src/constraints.py`. `check_constraints(genes)`
  returns a list of broken rules (an empty list means the design is valid):
  1. every gene inside its bounds, including the lip height (140 to 430 mm);
  2. no part sticks out more than 300 mm from the wall (placeholder);
  3. the profile does not cross itself;
  4. the surface drains towards the lip end: no upward pockets, and no patch
     flatter than 5 degrees (placeholder).

  It only reports. Whether the GA will give invalid designs a penalty or
  repair them is not decided yet (see "Penalty or repair?" below).
- **Why:** a GA explores freely and will find shapes that cannot be built or
  used. The rules keep the search to real, usable urinals.
- **Output:** of 500 designs drawn at random inside the gene bounds, 379 (76%)
  were valid. All 121 invalid ones stuck out too far: the smooth curve can
  bulge past the lip. Checking one design takes about 15 ms.
- **Uncertain:**
  - A decoded design can never cross itself or have an upward pocket,
    because its height always rises from the lip to the top. Those two checks
    are safety nets, tested on hand-made profiles.
  - With the 5 degree placeholder, the flat-patch rule never fired in 500
    designs. It will only matter if the placeholder is replaced by a larger,
    sourced slope.
  - We assume the drain sits at the lip end, the lowest point of the profile.

#### Penalty or repair?

Two common ways for a GA to handle an invalid design:

- **Penalty:** keep the design, but add a large number to its score for each
  broken rule (often scaled by how badly it is broken).
  - For: simple; the GA can pass through invalid regions to reach good valid
    ones; the design is never changed behind the GA's back.
  - Against: the penalty size must be tuned. Too small, and the GA settles on
    invalid designs; too large, and it cannot use useful invalid stepping
    stones. Invalid designs still cost a full simulation unless they are
    skipped.
- **Repair:** change the design until it is valid (e.g. clip genes back to
  their bounds, or shrink the lip projection until the curve is within
  300 mm), then score the repaired design.
  - For: every scored design is valid; no penalty size to tune.
  - Against: each rule needs its own repair method; repairs can pile many
    designs onto the boundary and reduce variety; the genes the GA keeps may
    no longer match the shape that was scored (unless the repaired genes are
    written back).

This choice is open: see `docs/DECISIONS.md`, D12.

### Step 3c: Spreading designs evenly (2026-12-25)

- **What we did:** we added `src/sampling.py`. `latin_hypercube()` makes
  designs that cover each gene's range evenly. `make_valid_designs()` keeps
  only valid designs and makes more until it has enough.
- **Why:** the ML helper will learn from these designs. It can only predict
  well for designs like the ones it has seen, so they must cover the whole
  design space, without gaps.
- **Output:** 2000 valid designs (seed 1) needed 2604 tries: 604 (23%) were
  rejected. This takes about 60 seconds.
- **Uncertain:** throwing away invalid designs removes some of the even
  coverage. In a check of 600 designs, every rejected one had a lip
  projection of 252 mm or more (mean 318 mm, against 196 mm for valid ones).
  The other genes were spread about the same in both groups. So the valid
  set has fewer designs with a large lip projection.

### Step 3d: The training dataset (2026-12-25)

- **What we did:** we wrote `make_dataset.py`. It makes 2000 valid designs
  (seed 1), scores each on a fixed crowd of 300 users (seed 42), and adds one
  row per design to `outputs/dataset.csv`: `design_id`, the 7 genes,
  `splash_fraction`, `miss_fraction` and `seconds`. Each row is written as
  soon as the design is scored, so a stopped run can carry on where it left off.
- **Why:** the ML helper needs examples to learn from: designs and their
  true scores. Writing each row straight away means hours of work are not
  lost if the computer stops.
- **Output (first 50 designs only):**
  - about 5.5 s per design on average (median 4.1 s), so all 2000 designs
    would take about 3 hours;
  - `splash_fraction` from 0.05 to 0.48 (mean 0.21);
  - `miss_fraction` from 0.35 to 0.83 (mean 0.58). Every one of these random
    designs misses more than the baseline bowl (0.24 in Step 2).
- **Checks we ran:**
  - Running again skipped all 50 saved designs.
  - A run stopped partway through (after 53 designs) left no broken line, and
    the next run scored only the 2 missing designs.
  - Changing one saved gene made the next run stop with a clear message.
  - Re-scoring a saved design gave exactly the same scores.
  - After these checks the file was put back to exactly the first 50 designs.
- **Uncertain:**
  - One design took 45.6 s once but 11 s when timed again. The `seconds`
    column is wall-clock time, so it also depends on what else the computer
    is doing.
  - Changing `DATASET_SIZE` changes every design, because the Latin hypercube
    slices depend on how many designs are made. The script notices and stops.

### Step 3e: Is a crowd of 300 users enough? (2026-12-25)

- **What we did:** we wrote `check_crowd_size.py`. It scores 20 random valid
  designs (seed 7) on 300 users and on 1000 users, and compares the scores.
  Both crowds use seed 42, so the 300 users are exactly the first 300 of the
  1000.
- **Why:** 300 users make the dataset about 3 times faster than 1000. That is
  only worth it if the scores barely change.
- **Output:**

  | Score | mean difference | largest difference | spread between designs (sd) | rank correlation |
  |---|---|---|---|---|
  | `splash_fraction` | 0.0045 | 0.0112 | 0.120 | 1.000 |
  | `miss_fraction` | 0.0035 | 0.0109 | 0.106 | 0.9985 |

  - The largest difference is about a tenth of how much scores vary from one
    design to another.
  - The 20 designs come out in the same order on both crowds (splash), or
    almost the same order (misses).
  - So 300 users are enough to tell these designs apart. The check took 705 s.
- **Uncertain:** designs whose scores are within about 0.01 of each other may
  swap order. Late in a GA run, when designs become very similar, this could
  matter. It is worth checking again then.

### Step 3f: Users stand in front of the urinal, not from the wall (2026-12-29)

- **What we did:**
  - The crowd's standing distance is now measured from the **front** of the
    urinal: the point of the profile that sticks out furthest from the wall
    (the lip, for our designs). Before, it was measured from the wall.
  - New function `simulator.urinal_front_m()` finds the front edge.
    `evaluate_design()` places each user at front + standing distance from
    the wall.
  - `make_population()` now makes users without an exit point, because where
    they stand from the wall depends on the design. The random draws are in
    the same order, so the crowd's values are unchanged.
  - `make_user()` takes the distance from the **wall** (its argument is
    renamed `distance_from_wall_cm`).
  - Step 1's fixed placeholder `STANDING_DISTANCE_CM` is renamed
    `DESIGN_SOURCE_DISTANCE_CM`. Step 1 still measures from the wall, because
    its streams must start at the Cornucopia's design source point, the point
    the curve is traced from.
  - Two new tests in `tests/test_step2.py`.
- **Why:** real users stand relative to the urinal's front edge. Measured from
  the wall, a deeper urinal brought users closer to its lip. Both baselines
  stick out 350 mm, so every user with a standing distance under 35 cm
  started their stream above the urinal itself.
- **Output:**
  - Step 1's output is unchanged: only the name of the renamed placeholder
    differs, line by line.
  - `run_step2.py` (1000 users):

    | Design | standing distance from | splash_fraction | miss_fraction | caught streams |
    |---|---|---|---|---|
    | Baseline bowl | wall (Step 2d) | 0.575 | 0.245 | 3776 of 5000 |
    | Baseline bowl | front (now) | 0.106 | 0.889 | 554 of 5000 |
    | Cornucopia | wall (Step 2d) | 0.076 | 0.554 | 2231 of 5000 |
    | Cornucopia | front (now) | 0.0000 | 0.996 | 19 of 5000 |

  - Users now stand 65 to 85 cm from the wall in front of both baselines,
    instead of 30 to 50 cm. Their streams travel 30 to 50 cm before they reach
    the lip, and most fall to the floor first. On 300 users, every bowl stream
    at 25% or 10% of peak flow landed on the floor, and only 93 of 300 were
    caught even at peak flow.
  - The bowl's splash score fell only because it now misses most of the
    volume (a miss adds no splash).
  - The Cornucopia was traced for a source point 5 cm in front of its lip
    (`CORNUCOPIA_START_DISTANCE_CM`). The crowd now stands 30 to 50 cm in
    front, far from that point, so almost everything falls short.
  - The numbers in Steps 2d, 3d and 3e were measured with the old rule.
- **Uncertain:**
  - The 30 to 50 cm range was a spread around a placeholder distance from the
    **wall**. Measured from the front, it may be far too large. The scores now
    depend strongly on it, so a sourced standing distance matters more than
    before.
  - For a fair comparison, the Cornucopia's design point should probably sit
    where the crowd stands. That is **to be decided**.

### Step 3g: The inner wall can never stick out past the lip (2026-12-29)

- **What we did:** `decode_chromosome()` now pulls back any point of the curve
  that is further from the wall than the lip, to the lip's distance. The wall
  offsets were already fractions of at most 1, so no control point was past
  the lip; but the smooth spline could still bulge out between its points
  (up to about 367 mm for a 350 mm lip). One new test.
- **Why:** the rule "no part sticks out past the lip" is now built into the
  encoding. Every chromosome decodes to a profile whose furthest point is the
  lip, so the protrusion rule only needs to look at the lip projection gene,
  and no design is rejected for a bulge.
- **Output:**
  - 2000 valid designs (seed 1) now need 2501 tries: 501 (20.0%) rejected,
    against 604 (23%) before.
  - In a separate check of 1000 Latin hypercube designs (seed 5), 201 were
    rejected: 200 for sticking out (every one has a lip projection gene above
    300 mm, the 20% of its 100 to 350 mm range above the limit) and 5 for
    drainage (4 of them also stuck out). No decoded profile went past its lip.
  - The drainage rule **does** fire for a few designs: short pieces flatter
    than 5 degrees just above the lip or just below the top. Step 3b's "never
    fired" was measured on 500 plain random designs and was too strong. The
    same 5 designs fail with or without this change.
- **Uncertain:**
  - Where the curve is pulled back, that short part of the surface becomes
    vertical, with a small corner at each end, instead of smooth.
  - The protrusion limit (300 mm) now just cuts off the top of the lip
    projection range (100 to 350 mm). Either the gene range or the limit
    should change, so that no designs are wasted; that is **to be decided**.

### Step 3h: First 50 designs and the crowd check again, with the new rules (2026-12-29)

- **What we did:** we deleted `outputs/dataset.csv`, scored the first 50
  designs again (`python make_dataset.py 50`), scored both baselines on the
  same 300-user crowd, and ran `check_crowd_size.py` again. No code changed.
- **Why:** Steps 3f and 3g change every score, so the old numbers no longer
  describe the dataset the full run would make.
- **Output:**
  - Baselines on 300 users: bowl splash 0.114, miss 0.881; Cornucopia splash
    0.0001, miss 0.995 (with standing distance from the wall, Step 3d's rule:
    bowl 0.581 and 0.240, Cornucopia 0.074 and 0.562).
  - The first 50 designs have the same genes as before. Their scores:

    | | standing from the wall (Step 3d) | from the front (now) |
    |---|---|---|
    | `splash_fraction` | 0.052 to 0.478 (mean 0.21) | 0.036 to 0.152 (mean 0.085) |
    | `miss_fraction` | 0.349 to 0.830 (mean 0.58) | 0.826 to 0.893 (mean 0.85) |
    | time per design | 5.5 s (median 4.1 s) | 3.1 s (median 3.1 s) |

  - 48 of the 50 designs miss less than the bowl (0.881), but only just: the
    best misses 0.826. 39 have both a lower miss and a lower splash than the bowl.
  - The miss fraction follows the lip height almost exactly (correlation
    0.986): a low lip catches more of the streams that fall short. The other
    genes hardly matter.
  - Misses are faster to simulate, so the full run would take about 1.7 hours.
  - Crowd check (20 designs, 300 against 1000 users):

    | Score | largest difference | spread between designs (sd) | ratio | rank correlation |
    |---|---|---|---|---|
    | `splash_fraction` | 0.0048 | 0.0245 | 0.19 | 0.997 |
    | `miss_fraction` | 0.0085 | 0.0183 | 0.46 | 0.9992 |

    The 300-user crowd misses about 0.005 less than the 1000 users on every
    design, so the order of the designs is kept. But the designs now differ
    much less, so the margin is far smaller than in Step 3e (ratio 0.10).
    The check took 219 s.
- **Uncertain:**
  - With almost every stream missing, the dataset would teach the ML helper
    little about shape: the scores barely vary, and mostly with one gene.
    This comes from the placeholder standing distance (30 to 50 cm from the
    front), not from the designs.
  - 300 users still rank designs correctly, but this should be checked again
    once the standing distance is sourced.

### Step 3i: Lip projection gene limited to the 300 mm size cap (2026-12-29)

- **What we did:** the upper bound of `lip_projection_mm` is now 300 mm
  (it was 350 mm), the same as `MAX_PROTRUSION_MM`, which stays as the
  practical size cap. A new test checks the bound can never exceed the cap.
- **Why:** since Step 3g the furthest point of a decoded design is always its
  lip, so the cap only rejected lip projections from 300 to 350 mm: one design
  in five was made and then thrown away.
- **Output:** 2000 valid designs (seed 1) now need 2001 tries: 1 rejected,
  for drainage. In 1000 other designs (seed 5), 1 was rejected, also for
  drainage. The designs themselves are new, because the gene range changed.
- **Uncertain:** the 300 mm cap itself is still a placeholder.

### Step 3j: Standing distance 10 to 30 cm from the front edge (2026-12-29)

- **What we did:** `STANDING_DISTANCE_RANGE_CM` is now 10 to 30 cm (uniform),
  measured from the urinal's front edge. It was 30 to 50 cm.
- **Why:** 30 to 50 cm was first chosen as a distance from the **wall**.
  Measured from the front edge (Step 3f), it made almost every stream fall
  short. No published source for standing distance was found, so this is
  still a placeholder.
- **Output:** see Step 3m, after the other changes made before the full run.
  The crowd is drawn in the same order, so every other value of every user
  is unchanged; only the standing distances move.
- **Uncertain:** the range is not sourced. How much the results depend on it
  is **to be tested** with a sensitivity run.

### Step 3k: A Cornucopia traced for the crowd (2026-12-29)

- **What we did:**
  - The tracing code is now `trace_cornucopia()`, which takes the design
    source point and the lip's position as inputs.
  - `cornucopia_profile_step1()` is the old Cornucopia, unchanged, used only
    by Step 1 and its tests.
  - `cornucopia_profile_crowd()` is traced for the median user (86.6 cm)
    standing at the median standing distance, 20 cm in front of the lip. Its
    lip drop is scaled with that distance (6 × 20 / 5 = 24 cm) so the curve
    keeps the Step 1 shape, and its lip is 35 cm from the wall, like the Step 1
    version. `run_step2.py`, the crowd tests and the scripts use it.
  - One new test: streams from its own design point hit it at 30 degrees.
- **Why:** the Step 1 Cornucopia was traced for a user 5 cm in front of its
  lip, but the crowd stands 10 to 30 cm in front. A fair baseline should be
  designed for where the crowd stands.
- **Output:**
  - Step 1's output is unchanged (only the placeholder list it prints differs).
  - The crowd Cornucopia's lip is at 62.6 cm, and it meets the wall at
    39.9 cm (the Step 1 version: 80.6 cm and 63.3 cm).
  - It catches horizontal streams from its design point only when k is between
    about 1.5 and 6 per metre. At the lip, k = 0.24 / 0.20² = 6.0; at the wall
    end, k = (0.866 − 0.399) / 0.55² = 1.54. The Step 1 version catches
    k from about 1.5 to 24. Standing further back narrows the window.
- **Uncertain:**
  - Scaling the lip drop is our choice. Keeping 6 cm instead would put the lip
    at 80.6 cm, and only streams faster than about 1.8 m/s would clear it.
  - Its lip sticks out 35 cm, more than the 30 cm cap on our designs.
  - The paper's 30 degree guarantee is for streams that leave horizontally.
    Once users aim (Step 3l), the crowd's streams no longer do.

### Step 3l: Crowd users aim at the urinal (2026-12-30)

- **What we did:**
  - New file `src/aiming.py`. For each design, each crowd user picks the launch
    angle that lands his **peak-flow** stream closest to a target point inside
    the urinal. The target is halfway along the inner surface from the lip
    (`AIM_TARGET_FRACTION` = 0.5, a placeholder: "the middle of the inner wall").
  - The search is a simple loop over angles from −60 to +60 degrees in 1 degree
    steps. Its streams use a 10 times coarser time step (0.005 s) to save time.
  - The user's random aim error is added to the best angle.
  - Every dribble slice leaves at that **same** angle, at its own lower speed,
    because a man cannot re-aim the dribble (`evaluate.slice_users()`).
  - `make_population()` no longer gives an aim angle, only the aim error.
    `evaluate_design()` also returns every user's launch angle.
  - Step 1 is unchanged: it keeps the paper's horizontal launch.
  - New test file `tests/test_aiming.py` (4 tests).
- **Why:** with a horizontal launch, many users never reached the urinal at
  all, which no real user would accept. Aiming at the peak is what a user can
  do; the dribble shows what happens when he cannot correct it.
- **Output:** (300 users, before Step 3m's measurements)
  - The coarse search picked the same angle as the normal time step for
    148 of 150 users (5 designs × 30 users); the other 2 differed by 1 step.
  - On the example design (straight slope), 78% of peak-flow streams are
    caught, but only 38%, 8% and 0% of the 50%, 25% and 10% slices. The peak
    streams that still land on the floor belong to users too slow to reach the
    urinal at any angle (the slowest leave at about 0.17 m/s).
  - The best angles ranged from −48 to +59 degrees (median about +8).
  - Scoring became much slower: 22 to 37 s per design (100 s for the
    Cornucopia), because each user now tries 121 angles. Step 3l-b makes this
    faster without changing any answer.
- **Uncertain:**
  - The target point is a placeholder. Aiming at the middle of the inner wall
    is a simple guess at how men aim.
  - Users aim perfectly apart from their random error: they know exactly
    where their peak flow will land.
  - The aim range (−60 to +60 degrees) is our choice.

### Step 3l-b: A faster aim search, with the same answers (2026-12-30)

- **What we did:**
  - New function `simulator.surface_boxes()`. A design's surfaces never
    change, so the aim search works out their boxes once per user instead of
    once per angle, and passes them to `first_crossing()`.
  - `stream_trajectory()` now works out every time step at once with numpy
    arrays, instead of a Python loop. It uses the same sums in the same order,
    so it gives exactly the same numbers.
  - One new test: the stream stops at its first point below the floor.
- **Why:** the profile showed that about half of `first_crossing()`'s time
  was spent rebuilding the same boxes, and much of the rest in the stream loop.
- **Output:** on 4 designs × 60 users, every score, impact angle, aim angle
  and stream point is **identical** to before (compared exactly), and the time
  fell from 23.9 s to 10.8 s.
- **Uncertain:** nothing new; the per-design time is in Step 3m.

### Step 3m: First 50 designs and both baselines, with all the new rules (2026-12-30)

- **What we did:** we deleted `outputs/dataset.csv` and scored the first 50
  designs again (`python make_dataset.py 50`), then scored the bowl and the
  crowd Cornucopia on the same 300 users, and ran `run_step2.py` (1000 users).
  This includes every change since Step 3h: lip projection up to 300 mm,
  standing distance 10 to 30 cm from the front edge, the crowd Cornucopia, and
  aiming. No code changed.
- **Why:** to see the dataset the full run would make, before starting it.
- **Output:**
  - Baselines on 300 users:

    | Design | splash_fraction | miss_fraction | caught streams | caught at ≤ 30° | median impact angle | median aim |
    |---|---|---|---|---|---|---|
    | Baseline bowl | 0.296 | 0.665 | 502 of 1500 | 0 | 80.2° | +11.8° |
    | Crowd Cornucopia | 0.013 | 0.809 | 286 of 1500 | 128 | 31.6° | +5.5° |

  - On 1000 users (`run_step2.py`): bowl 0.2927 and 0.6670; Cornucopia 0.0135
    and 0.8056.
  - The first 50 designs (the gene range changed in Step 3i, so these are
    different designs from Step 3h):

    | | Step 3h | now |
    |---|---|---|
    | `splash_fraction` | 0.036 to 0.152 (mean 0.085) | 0.036 to 0.331 (mean 0.175, sd 0.085) |
    | `miss_fraction` | 0.826 to 0.893 (mean 0.85) | 0.587 to 0.735 (mean 0.637, sd 0.032) |
    | time per design | 3.1 s | 15.5 s (median 13.1 s, 8.4 to 26.6 s) |

  - **41 of the 50 designs miss less than the bowl** (0.665); 45 splash less,
    and 36 do both. The best misses 0.587.
  - Correlation of `miss_fraction` with lip height: **0.75** (it was 0.986 in
    Step 3h). Top height (−0.48) and the wall offsets now matter too, so the
    dataset says more about shape. `splash_fraction` follows lip projection
    (0.48), top height (−0.45) and the first wall offset (−0.46).
  - The full run would take about 2000 × 15.5 s ≈ **8.6 hours**, mostly for
    the aim search (121 angles per user per design).
  - The crowd Cornucopia catches more since users aim (286 against 8 streams
    before aiming, Step 3h), and 128 of its catches are at 30 degrees or
    less, but it still misses 81%: most aimed streams are not horizontal, so
    its 30 degree design no longer applies to them.
- **Uncertain:**
  - Every miss fraction is still above 0.58: the dribble cannot be re-aimed,
    and the slowest users cannot reach any design (Step 3l).
  - `check_crowd_size.py` has not been run with aiming; its expected numbers
    in section 6 are from Step 3h.

### Step 3n: Aiming with the projectile formula instead of a search (2026-12-30)

- **What we did:**
  - New function `aiming.aim_by_formula()`. It works out, in one step, the
    launch angle that sends the peak-flow stream exactly through the target:
    tan θ = (v² − √(v⁴ − g(g x² + 2 y v²))) / (g x), with the minus sign (the
    flatter shot).
  - If the number under the square root is negative, the target is out of
    reach: the user aims at 45 degrees and the stream misses naturally.
    The angle is clipped to −60 to +60 degrees.
  - The old loop is kept as `aim_by_search()`, for testing only.
  - `evaluate_design()` uses the formula, and also counts the users who are
    out of reach.
  - 3 new tests: a hand check, an out-of-reach case, and the formula against
    the search on 150 users.
- **Why:** the search tried 121 angles per user, which made one design take
  about 15 s. The formula needs one calculation.
- **Output (150 users: the first 30 of the crowd on the bowl, the crowd
  Cornucopia and 3 random designs, in `test_formula_agrees_with_search`):**
  - **93 of 150 are out of reach.** Their peak stream is too slow to reach
    the middle of the inner wall at any angle. Here the formula and the
    search differ by design: the formula aims at 45 degrees, while the search
    kept the angle landing closest to the target.
  - 21 are in reach, but the flat shot hits the surface before the target,
    e.g. where the inner wall bulges out in front of it, or the lip. The
    search then finds another angle; the formula does not look.
  - 36 have a clear path. For all of them the search agrees with the formula
    within 1 degree, or with the other exact answer, the high lob (in a check
    on other designs, 7 of 43 such users had the search pick the lob, landing
    within 2 mm of the target either way).
  - So the two methods agree only where the formula's assumptions hold. **The
    test asserts that, not that all 150 agree.**
- **Uncertain:**
  - 45 degrees gives the longest throw on **level** ground. For a target
    below the outlet the longest throw towards it is at a lower angle
    (45 degrees plus half the target's angle above horizontal, which is
    negative). This matters because more than half the users are out of reach.
  - The formula ignores what lies in front of the target; the search does not.

### Step 3o: Hybrid aiming, and a check of the formula against the search (2026-12-30)

- **What we did:**
  - New function `aiming.choose_aim_angle_deg()`: the formula first; the
    search (`aim_by_search()`) only for a user who is out of reach, or whose
    formula peak stream is not caught by the urinal (its path is blocked).
    `evaluate_design()` uses it, and counts both kinds of fallback.
  - New script `check_aiming.py`: on the 150 users of the formula test, it
    counts the out-of-reach, blocked and clear users, and how many clear
    users' formula angles agree with the search within 1 degree.
  - One new test: a user aimed by the formula has his peak stream caught;
    every other user gets exactly the search's angle.
- **Why:** the formula is fast but has no answer for users who are out of
  reach, and does not see what is in the way. The search handles both, so
  it is used only there.
- **Output (`python check_aiming.py`):**
  - 150 users: **93 out of reach, 0 blocked, 57 clear** (in reach and caught).
  - Clear users whose formula and search agree within 1 degree: **34 of 57
    (59.6%)**. The largest difference is 62 degrees.
  - Why they differ: 21 of the 57 streams are caught, but **short of the
    target** (e.g. by a bulge of the inner wall in front of it). The search
    then aims elsewhere to land nearer the target; only 3 of the 21 agree.
    Of the 36 that land on the target, 31 agree, and for the other 5 the
    search chose the high lob, which also lands on the target.
- **Uncertain:** "blocked" here means "not caught". A stream caught short of
  the target counts as clear, although the formula did not hit the target.
- **Later the same night:** the 1 degree agreement gate was replaced by a
  **landing gate** (at least 95% of clear users' formula streams land within
  2 cm of the target). `check_aiming.py` now reports it: **36 of 57 (63.2%),
  FAIL**. All 21 failures are on one profile ("design 1" of the check), whose
  inner wall bulges out to 19.4 cm just above the target (17.1 cm from the
  wall, 53.9 cm high). The streams are caught 4 to 8 cm above the target, on
  the overhang. Every formula stream's free path passes within 1 mm of the
  target, so the formula, its units, its start point and the sign of y are
  right: the cause is the **target definition**, which can put the target
  where the user cannot see it. Even the search lands only 3.4 to 4.3 cm
  from it there. See `docs/OVERNIGHT_REPORT.md`.

### Step 3p: Overnight checks with the hybrid aim; full run not started (2026-12-30)

- **What we did:** with the hybrid aim, we scored the first 50 designs again
  (after deleting `outputs/dataset.csv`), both baselines on the same 300
  users, and ran `check_crowd_size.py` and `check_aiming.py`. Then we applied
  the gates set for the overnight run. No code changed. Full details:
  `docs/OVERNIGHT_REPORT.md`.
- **Why:** the full 2000-design run should only start if the aiming works,
  300 users are enough, the designs are worth learning from, and the run is
  fast enough.
- **Output:**
  - First 50 designs: `splash_fraction` 0.037 to 0.328, `miss_fraction`
    0.587 to 0.727; 41 of 50 miss less than the bowl (0.665); miss against lip
    height, correlation 0.787; **7.79 s per design** (formula only: 3.65 s;
    search for everyone: 15.5 s). The full run would take about 4.3 hours.
  - Bowl: splash 0.296, miss 0.665. Crowd Cornucopia: 0.012 and 0.807.
  - Crowd size, 300 against 1000 users: rank correlation 0.9985 (splash) and
    0.9902 (miss); largest difference 0.0052 and 0.0057. The check took 781 s.
  - Gates: tests PASS; landing gate **FAIL** (36 of 57, 63.2%, needed 95%);
    crowd PASS; at least 10 designs better than the bowl PASS (41); time PASS.
  - **The full run was not started.**
- **Uncertain:** see the suggestions in `docs/OVERNIGHT_REPORT.md`: a target
  the user can see; what "blocked" should mean; 62% of users out of reach.

### Step 3q: The landing gate is retired (2026-12-30)

- **What we did:** `check_aiming.py` no longer prints PASS or FAIL. It now
  prints the out-of-reach share and, for every in-reach user, how close the
  formula's peak stream passes to the target in free flight (ignoring the
  urinal). The landing and agreement counts stay, for information.
- **Why:** the formula is right (every free path passes within 1 mm of the
  target). A stream caught by a bulge before the target is what would really
  happen, not a mistake, so it should not stop the run.
- **Output:** 150 users, 93 out of reach (**62.0%**), 0 blocked, 57 clear;
  largest free-flight distance **0.81 mm**; 36 of 57 land within 2 cm, 34 of
  57 agree with the search.
- **Later:** with the narrower crowd (Step 3r), 2 users on "design 1" had
  their angle clipped to −60 degrees (the target is steeply below them), and
  passed 10 and 15 mm from the target. That is the clip rule, not the
  formula, so `check_aiming.py` now counts clipped users apart and leaves
  them out of the free-flight check.

### Step 3r: Narrower crowd ranges for flow and outlet size (2026-12-30)

- **What we did:** in `config.py`, the crowd's peak flow is now uniform from
  **0.7 to 1.9 L/min** (was 0.4 to 1.9) and its outlet diameter from **3 to
  5 mm** (was 3 to 7). The old ranges are kept under the names
  `SENSITIVITY_WIDE_PEAK_FLOW_RANGE_L_PER_MIN` and
  `SENSITIVITY_WIDE_OUTLET_DIAMETER_RANGE_MM`, for a sensitivity run later.
  One new test: the crowd's flows lie between the paper's lowest and highest
  rates. The outlet test also checks the wide case.
- **Why:** drawing low flow and a wide outlet separately made jets far too
  slow (0.17 m/s), so 62% of users could not reach the middle of the wall.
  Low flow is still covered by the dribble slices (down to 10% of peak).
- **Output (`python check_aiming.py`):** 150 users, **34 out of reach
  (22.7%)**, 0 blocked, 116 clear; 2 clipped to −60 degrees; free flight
  0.98 mm; 88 of 116 land within 2 cm of the target; 88 of 116 agree with the
  search.
- **First 50 designs again** (`python make_dataset.py 50`, after deleting
  `outputs/dataset.csv`): `splash_fraction` 0.060 to 0.516 (mean 0.271);
  `miss_fraction` 0.377 to 0.585 (mean 0.433, sd 0.040); miss against lip
  height, correlation 0.509; **7.9 s per design** (median 7.0 s, 3.4 to
  28.9 s). Faster streams reach the urinal more often, so far less is missed
  (before: 0.587 to 0.727). The baselines were not scored again.
- **Full run started:** out of reach is below 30% and all 49 tests pass, so
  `outputs/dataset.csv` was deleted and `python make_dataset.py` started for
  all 2000 designs (about 4.4 hours at 7.9 s per design).
- **Uncertain:** both ranges are still placeholders. Hand check of the
  slowest new jet: 0.7 L/min = 1.167e-5 m³/s through 5 mm (area 1.963e-5 m²)
  gives 0.59 m/s, against 0.17 m/s before.

### Step 4a: The surrogate code, a random forest (2026-12-30)

- **What we did:**
  - `src/surrogate.py`: reads `outputs/dataset.csv`, cross-validates a
    random forest for each score (5 folds), trains the final forests, and
    plots predicted against true.
  - `run_step4.py`: runs the cross-validation on the rows saved so far and
    prints R² and the mean absolute error for each score, next to the error
    of always guessing the average.
  - `tests/test_surrogate.py`: 5 checks on made-up data with a known answer.
  - Settings in `config.py` (`SURROGATE_*`); scikit-learn in
    `requirements.txt`.
- **Why:** the GA will need thousands of scores; the simulator takes about
  8 s per design, a forest a fraction of a millisecond. A random forest suits
  a small table of numbers and needs no scaling (D24).
- **Output:** the code was tried while the 50-design check of Step 3r was
  still going, on its first 25 rows. The numbers mean little with so few rows (each forest trains
  on 20 designs): splash R² 0.27, mean absolute error 0.088 (guessing the
  average: 0.125); miss R² −0.18, error 0.023 (guessing: 0.028). To be
  **retrained on the full 2000 rows**.
- **Uncertain:** whether 2000 rows are enough, and whether 300 trees is
  right, is to be checked on the full dataset.

### Step 5a: A faster self-crossing check (2026-12-30)

- **What we did:** in `constraints.profile_crosses_itself()`, the quick
  height test is now done with numpy arrays for all later pieces at once,
  instead of one pair at a time in Python. The exact test and the order of
  the pairs are unchanged.
- **Why:** the GA will check the constraints of about 100,000 designs (100
  designs × 200 generations × 5 seeds). At 30 ms each, mostly spent in this
  function, that would take about 50 minutes.
- **Output:** on 1000 random designs (genes drawn from 80% of the lower
  bound to 120% of the upper bound, so some break the rules),
  `check_constraints()` gives exactly the same list as before for all 1000;
  on 300 random zig-zag profiles, the same True/False for all 300. Time
  64.8 s → 6.7 s (about 7 ms per design). The Step 3 tests pass.

### Step 5b: Both baselines on the narrower crowd (2026-12-30)

- **What we did:** new script `score_baselines.py` scores the baseline bowl
  and the crowd Cornucopia on the dataset's crowd (300 users, seed 42, with
  the Step 3r ranges). It was run while the full dataset run was going.
  `run_step5.py` reuses its two functions on the verification crowd.
- **Why:** the dataset's designs must be compared with baselines scored on
  the same users and the same rules.
- **Output:**

  | Design | splash_fraction | miss_fraction | time |
  |---|---|---|---|
  | Baseline bowl | 0.4737 | 0.4460 | 23.2 s |
  | Crowd Cornucopia | 0.0163 | 0.6513 | 26.9 s |

  (Old ranges: bowl 0.296 and 0.665; Cornucopia 0.012 and 0.807.) Of the
  first 50 designs, 38 miss less than the bowl, 48 splash less, and 36 do
  both. None splashes less than the Cornucopia, and so none beats it on both.
- **Uncertain:** the times are longer than usual because the full run was
  using the computer at the same time.

### Step 5c: The genetic algorithm code, NSGA-II on the surrogate (2026-12-30)

- **What we did:**
  - `src/ga.py`: NSGA-II from pymoo. The genes and bounds are the
    chromosome's. The two objectives are the surrogate's predicted
    `splash_fraction` and `miss_fraction`. Invalid designs are handled by
    constrained domination: each design's constraint value is how many rules
    it breaks (D12). SBX crossover, polynomial mutation, binary tournament on
    validity, rank, then crowding distance (D26). Also: join the fronts of
    several runs, and pick designs spread along a front.
  - `run_step5.py`: the surrogate gate (R² at least 0.7 for both scores,
    D27); NSGA-II for 5 seeds; the joined front; about 10 designs checked
    with the real simulator on a new 1000-user crowd (seed 2027, D28);
    predicted against real scores; which designs beat each baseline on both
    scores; `outputs/step5_pareto.png` and `outputs/step5_verified.csv`.
    It refuses to run until `outputs/dataset.csv` holds all 2000 designs.
  - `tests/test_ga.py`: 8 checks.
  - GA settings in `config.py` (`GA_*`, `VERIFY_*`, `SURROGATE_MIN_R2`);
    pymoo in `requirements.txt`.
- **Why:** the GA finds the trade-off between splash and miss; the surrogate
  makes it fast; the check on new users makes sure the answer is real.
- **Output:** not run on the real dataset yet (as asked). A smoke test on a
  made-up dataset of 300 designs (2 seeds, 20 designs × 10 generations, 3
  designs checked on 30 users) ran end to end in 33 s. One full-size GA run
  (100 × 200) took 126 s, so `run_step5.py` should take about 10 minutes
  for the GA plus about 5 minutes for the checks.
- **Uncertain:** whether 200 generations are enough; whether the front holds
  up on new users.

### Step 3s: The full dataset (2026-12-30)

- **What we did:** `python make_dataset.py` scored all 2000 designs on the
  300-user crowd, with the Step 3r ranges.
- **Output:** 2000 rows, no missing values. `splash_fraction` 0.013 to 0.544
  (mean 0.264); `miss_fraction` 0.369 to 0.651 (mean 0.437). 5.1 s per
  design on average (2.5 to 42 s), 2.8 hours in all. 1307 of 2000 beat the
  bowl (0.4737, 0.4460) on both scores.

### Step 4b: The surrogate retrained on all 2000 designs (2026-12-30)

- **What we did:** `python run_step4.py` on the full dataset.
- **Output:**

  | Score | R² (sd over 5 folds) | mean absolute error | guessing the average |
  |---|---|---|---|
  | `splash_fraction` | **0.862** (0.012) | 0.0395 | 0.1144 |
  | `miss_fraction` | **0.893** (0.016) | 0.0086 | 0.0304 |

  Both pass the 0.7 gate. The error is about a third of guessing the
  average for both scores. Took 30 s.
- **Uncertain:** the plot shows the forest pulls extreme values towards the
  middle: it predicts too much splash for the lowest-splash designs, and too
  little miss for the highest-miss ones. Random forests do this because
  they average training rows. It matters because the GA searches exactly
  those corners (see Step 5d).

### Step 5d: NSGA-II on the real surrogate, checked on 1000 new users (2026-12-30)

- **What we did:** `python run_step5.py`: the gate passed; 5 NSGA-II runs
  (100 designs × 200 generations); the fronts joined; 10 designs picked
  along the joined front and scored with the real simulator on 1000 new
  users (seed 2027), with both baselines on the same users.
- **Output:**
  - Each seed's front had 100 designs (the whole population); the joined
    front 194. GA time 67 to 106 s per seed; 925 s in all.
  - Baselines on the new crowd: bowl splash 0.4736, miss 0.4466; Cornucopia
    0.0170, 0.6334 (on the 300-user crowd: 0.4737, 0.4460 and 0.0163,
    0.6513).

  | # | predicted splash | real splash | predicted miss | real miss | beats bowl on both | beats Cornucopia on both |
  |---|---|---|---|---|---|---|
  | 0 | 0.0193 | 0.0097 | 0.4455 | 0.4636 | no | yes |
  | 1 | 0.0217 | 0.0104 | 0.4300 | 0.4318 | yes | yes |
  | 2 | 0.0233 | 0.0123 | 0.4181 | 0.4212 | yes | yes |
  | 3 | 0.0301 | 0.0201 | 0.4015 | 0.4092 | yes | no |
  | 4 | 0.0437 | 0.0327 | 0.3889 | 0.3858 | yes | no |
  | 5 | 0.0675 | 0.0470 | 0.3785 | 0.3690 | yes | no |
  | 6 | 0.1056 | 0.0829 | 0.3741 | 0.3634 | yes | no |
  | 7 | 0.1476 | 0.1172 | 0.3716 | 0.3676 | yes | no |
  | 8 | 0.1887 | 0.1757 | 0.3713 | 0.3658 | yes | no |
  | 9 | 0.2323 | 0.2246 | 0.3712 | 0.3666 | yes | no |

  - Mean |predicted − real|: splash 0.0147, miss 0.0068, smaller than the
    cross-validated errors (0.0395, 0.0086). So the front holds up on new
    users.
  - **9 of 10 beat the bowl on both scores; 3 of 10 beat the Cornucopia on
    both** (designs 1 and 2 splash less than it and miss far less; design 0
    misses more than the bowl).
  - Real splash is lower than predicted for all 10, as Step 4b expected:
    the surrogate is cautious in the low-splash corner.
  - All 10 break no rules. Their genes: lip height 141 to 163 mm (near the
    lowest allowed, 140 mm); top height 970 to 1297 mm (mostly near the
    highest, 1300 mm). The low-splash end has a short lip projection (109 to
    128 mm); the low-miss end a longer one (187 to 233 mm).
- **Uncertain:**
  - Several genes sit at their bounds, so the bounds (placeholders, apart
    from the paper's lip height range) shape the answer.
  - Each run's front filled the whole population, so a larger population
    would show the front in more detail.
  - All results rest on the placeholder splash curve and crowd ranges.

### Step 5e: Final figures (2026-12-30)

- **What we did:**
  - `ga.run_nsga2_with_history()`: the same NSGA-II run, recording the best
    predicted splash and miss among the valid designs of each generation.
    One new test.
  - `make_final_figures.py` makes two figures:
    - `outputs/final_profiles.png`: GA designs 1 and 2, the bowl and the
      crowd Cornucopia, each with the aimed peak streams of 20 new users
      (seed 2027), coloured as in Step 1;
    - `outputs/ga_convergence.png`: seed 1, best predicted splash and miss
      per generation, in two panels (their scales differ).
- **Output:**
  - Peak streams of 20 users: GA design 1: 17 at or below 30 degrees, 3
    above, 0 missed; GA design 2: 15, 5, 0; bowl: 0, 20, 0; Cornucopia: 13,
    5, 2 missed. The GA designs are tall, nearly upright walls leaning back
    to the wall at the top, with a very low lip (about 160 mm): the streams
    meet the upper wall at a glancing angle, and the low lip catches what
    falls.
  - Convergence (seed 1): best predicted splash 0.0404 → 0.0194, within
    0.001 of its final value from generation 62; best predicted miss 0.3788
    → 0.3712, from generation 12. So 200 generations are enough.
- **Uncertain:** only peak streams are drawn; the dribble slices, which
  carry 80% of the volume, are in the scores but not in the figure.

### Step 5f: Results summary for the report (2026-12-30)

- **What we did:** wrote `docs/RESULTS_SUMMARY.md`. It has the method in
  brief, the surrogate table, the baselines on both crowds, the verified
  designs, the genes of designs 1 and 2, the key findings, the limitations
  and the file name of every figure. No code changed.
- **Why:** one place with every result the report needs.

### Step 5g: Paper-style figures (2026-12-30)

- **What we did:**
  - `evaluate_design()` now also returns each caught stream's hit height
    (`hit_heights_m`) and volume (`caught_volumes`), next to its angle. The
    scores do not change.
  - New script `make_paper_figures.py`, for the bowl, the crowd Cornucopia
    and GA designs 1 and 2:
    - `outputs/fig_3d_renders.png`: each side profile extruded 400 mm wide
      and drawn in 3D, same view for all (a visualisation only: the
      simulation is 2D);
    - `outputs/fig_angle_maps.png`: the same surfaces coloured by the mean
      impact angle (weighted by volume) of the caught streams in each 20 mm
      height band; green below 30 degrees, red above, grey where nothing
      hits;
    - `outputs/fig_angle_histograms.png`: the share of caught volume in
      10 degree bands, with a line at 30 degrees and the percentage at or
      below 30 degrees.
  - Figures 2 and 3 use every slice of the 1000 new users of Step 5.
- **Why:** figures in the style of Thurairajah et al. 2025, for the report.
- **Output:**
  - The four designs' scores came out exactly as in Step 5 (bowl 0.4736
    and 0.4466; Cornucopia 0.0170, 0.6334; design 1 0.0104, 0.4318; design
    2 0.0123, 0.4212), so the figures use the same simulation.
  - Caught volume at or below 30 degrees: bowl **0.0%**, Cornucopia
    **62.0%**, GA design 1 **92.8%**, GA design 2 **91.2%**.
  - On the GA designs, streams hit between about 0.17 and 0.8 m high;
    nothing hits the top part of the wall.
- **Uncertain:** the colour bar is stretched below 30 degrees (half the bar
  for 0 to 30, half for 30 to 90), so the change from green to red sits at
  the critical angle; read angles off the bar, not by eye.
- **Also:** `docs/RESULTS_SUMMARY.md` now lists the three figures, the
  caption note "visualisation of the 2D profile, extruded; the simulation
  itself is 2D", and the 30 degree shares as finding 7.

### Step 5h: Diagrams, Step 2 again, and the submission zip (2026-12-30)

- **What we did:**
  - Ran `python run_step2.py` again, so `outputs/step2_scores.png` uses the
    current crowd ranges (Step 3r). 1000 users, seed 42: bowl splash
    0.4704, miss 0.4508; Cornucopia 0.0163, 0.6506 (on the first 300 of
    these users: 0.4737, 0.4460 and 0.0163, 0.6513).
  - New script `make_diagrams.py`, drawn with matplotlib boxes and arrows at
    300 dpi, 8 inches wide (readable at A4 text width):
    - `outputs/diagram_holistic.png`: problem → AI solution (simulate an
      uncertain crowd, learn a fast surrogate, optimise with NSGA-II) →
      output;
    - `outputs/diagram_modular.png`: one box per module with the main
      inputs and outputs on the arrows; the dataset → surrogate ↔ NSGA-II
      loop in its own region; ML modules orange, EC modules blue.
  - README: a full "How to run" section (install, tests, every script and
    what it makes).
  - Made `submission/urinal-ga-code.zip` by hand for hand-in. `submission/`
    is in `.gitignore`.
- **Why:** the report needs the overview diagrams, and the hand-in needs
  everything in one file.
- **Check:** look at both diagrams: no text crosses a box edge or another
  label.

### Step 5i: Realistic 3D render, STL models and profile CSVs (2026-12-30)

- **What we did:**
  - New module `src/mesh.py`. It turns a 2D side profile into a closed 3D
    solid: at every profile point one cross-section, 400 mm wide, built
    along the profile's back normal (away from the user). The front corners
    of each section are rounded (radius 50 mm). The section reaches back to
    the wall where the back normal points at it; where it does not (a
    surface that faces upwards, like the Cornucopia's slope), the solid is a
    30 mm plate under the surface. Sections are at least 1 mm deep, so the
    solid never shrinks to a line where it meets the wall.
  - New script `make_3d_models.py`, for the crowd Cornucopia and GA designs
    1 and 2:
    - `outputs/fig_3d_realistic.png`: the solids with smooth shading (an
      even light, a diffuse light and a soft highlight on each triangle), a
      back wall and a floor, the same view for all three; labelled
      "visualisation of the optimised 2D profile";
    - `outputs/models/<name>.stl`: each solid as an STL file in mm
      (numpy-stl, added to `requirements.txt`);
    - `outputs/models/<name>_profile.csv`: each 2D profile, columns `x_mm`
      and `z_mm`.
  - New tests `tests/test_mesh.py` (6 checks).
- **Why:** a picture that looks like a real urinal for the report, and files
  that others can open, print or re-use.
- **First try, and the fix:** the first version filled the space from the
  wall to the profile at each height. For the Cornucopia that put the
  material **above** its slope, on the side the streams come from. Building
  each section along the back normal puts it under the slope.
- **Output:** Cornucopia 4.87 L (a 30 mm plate), GA design 1 28.9 L, GA
  design 2 32.61 L. All three STL files are watertight: once points at the
  same place are merged, every edge is shared by exactly two triangles,
  wound in opposite directions.
- **Uncertain:** the width, the corner radius and the plate thickness are
  display choices; they enter no score (D29).

---

### Stage A: The paper's splash curve, and a rescore (2026-12-30)

- **What we did:**
  - Backed up the placeholder version first: tag `v1-placeholder-splash`,
    branch `backup/placeholder-splash`, and zips and outputs outside the
    repository.
  - Added `CLAUDE.md` (working rules) and `docs/fig2_digitised.csv` (the
    Fig. 2 band, digitised by hand by the project owner).
  - `src/splash_model.py`: the paper's curve from Fig. 2 (centre and both
    band edges, straight lines between digitised points, 0 below 13
    degrees, 1 at 90 degrees); the old curve kept as
    `placeholder_splash()`. `config.SPLASH_CURVE = "paper_centre"` makes
    the scores use the paper's centre.
  - New script `rescore_paper_splash.py`: draws
    `outputs/splash_curve_check.png` and rescores both baselines, the 10
    verified GA designs and 10 random designs on the 1000-user crowd (seed
    2027); saves `outputs/stageA_rescore.csv`.
  - New tests `tests/test_splash_model.py` (6 checks); the placeholder test
    in `tests/test_simulator.py` now calls `placeholder_splash()`.
  - New `docs/CREDIBILITY_PLAN.md`: the assumptions table and the Stage A
    results.
- **Why:** the placeholder curve had only two sourced points (D6). Eq. 7
  as printed cannot be used (D30), so the curve is read off Fig. 2.
- **Output:** designs 1 and 2 still beat both baselines on both scores.
  Splash rises by 1.02 to 1.52 times; miss does not change (the curve does
  not move the streams); the order of designs hardly changes (rank
  correlation 0.999). 3 GA designs are beaten on both scores by a random
  design (`docs/CREDIBILITY_PLAN.md`).
- **Check:** the old curve gives back the stored Step 5 scores to 1e-15.
- **Uncertain:** the curve was read off a figure by hand; at 30 degrees it
  gives 0.081, not the 0.05 that `config.py` quotes from the paper's text.
  The dataset, surrogate, GA designs and figures are still from the
  placeholder curve until Stage B.

### Final submission zip: pinned versions and splash curve note (2026-12-31)

- **What we did:** pinned the exact package versions in `requirements.txt`
  (numpy 2.4.6, matplotlib 3.11.2, pandas 3.1.2, scipy 1.17.1, scikit-learn
  1.9.1, pymoo 0.6.2.1, numpy-stl 4.1.4) and added a README section saying
  which splash curve each output uses; no code changed.
- **Why:** these are the versions a clean install pulled when all 70 tests
  passed (Python 3.11.8); unpinned, a later install could get different
  versions (D32). Most outputs still use the placeholder curve, and a
  reader needs to know which numbers are final.
- **Check:** rebuilt `submission/urinal-ga-final.zip` from HEAD, installed
  it into a fresh venv and ran all tests and a small GA design 2 score.

---

## 3. File guide

| File | What it contributes | Used by |
|---|---|---|
| `config.py` | Every constant in one place, each with its source. Also `TODO_VALUES`, the list of placeholders. | every file in `src/`, `run_step1.py`, the tests |
| `src/__init__.py` | Makes `src` a Python package, so we can write `from src import stream`. | Python's import system |
| `src/users.py` | Creates one user as a dictionary, in metres. | `run_step1.py`, the tests |
| `src/stream.py` | Exit speed from the flow rate, and the stream's path. | `run_step1.py`, the tests |
| `src/population.py` | Draws a random crowd of users from the distributions in `config.py`, with a fixed seed. | `run_step2.py`, the tests |
| `src/geometry.py` | Builds urinal profiles: a smooth curve through control points, the baseline bowl and the Cornucopia. | `run_step1.py`, the tests; later `ga.py` |
| `src/simulator.py` | Finds the first surface the stream hits; returns caught or missed, plus the angle. Also finds the urinal's front edge, which users stand in front of. | `run_step1.py`, the tests; later `ga.py` |
| `src/splash_model.py` | Turns an impact angle into relative splash: the paper's Fig. 2 curve (centre or band edges, digitised) or the old placeholder, chosen by `config.SPLASH_CURVE`. | `run_step1.py`, `src/evaluate.py`, the tests |
| `src/evaluate.py` | Scores one design on a crowd: splits each void into dribble slices, simulates each, and returns `splash_fraction` and `miss_fraction`. | `run_step2.py`, the tests; later `ga.py` |
| `src/chromosome.py` | The GA chromosome: 7 genes, and `decode_chromosome()` which turns them into a smooth profile. | the tests; later the sampling, the dataset and `ga.py` |
| `src/constraints.py` | Lists the rules a design breaks: gene bounds, protrusion, self-crossing, drainage. | `src/sampling.py`, the tests; later `ga.py` |
| `src/sampling.py` | Latin hypercube sampling of designs, keeping only valid ones. | `make_dataset.py`, `check_crowd_size.py`, the tests |
| `src/ga.py` | The genetic algorithm: NSGA-II (pymoo) on the surrogate, with constrained domination for invalid designs; joins fronts and picks designs spread along one. | `run_step5.py`, the tests |
| `src/surrogate.py` | The ML surrogate: a random forest per score, predicting `splash_fraction` and `miss_fraction` from the 7 genes; cross-validation and a predicted-against-true plot. | `run_step4.py`, the tests; later `ga.py` |
| `tests/__init__.py` | Makes `tests` a package, so `python -m tests.test_simulator` works. | Python's import system |
| `tests/test_simulator.py` | 11 simple checks with known answers, including one that the fast hit search matches a brute-force search. | you, before trusting results |
| `tests/test_step2.py` | 12 checks for the crowd and the scores: same seed gives the same crowd and the same scores, values follow `config.py`, the crowd ranges lie inside their sources, scores lie between 0 and 1, a design that catches nothing misses everything, users stand in front of the urinal's front edge. | you, before trusting results |
| `src/aiming.py` | How crowd users aim: the target point, landing points, and the search for the best launch angle. | `src/evaluate.py`, the tests |
| `tests/test_aiming.py` | 8 checks of the aiming: the target point, a stream landing near it, the coarse search, the formula by hand, out of reach, the formula against the search, the hybrid, one angle for all slices. | you, before trusting results |
| `tests/test_surrogate.py` | 5 checks of the surrogate on made-up data with a known answer, so they do not need the dataset. | you, before trusting results |
| `tests/test_ga.py` | 9 checks of the GA on a tiny made-up problem (every final design valid, same seed same front), the front helpers and the surrogate gate. | you, before trusting results |
| `tests/test_step3.py` | 13 checks for the chromosome (including that no decoded wall sticks out past its lip), the constraints and the sampling. | you, before trusting results |
| `run_step1.py` | Runs 9 users × 2 urinals × 3 outlet sizes, prints tables and saves the plot. | you; `run_step2.py` reuses two of its functions |
| `run_step2.py` | Scores the bowl and the Cornucopia on a crowd of 1000 users, prints the scores and the time per design, and saves the angle histograms. | you |
| `check_crowd_size.py` | Scores 20 random designs on 300 and on 1000 users and prints how much the scores differ. | you, to justify the 300-user crowd |
| `check_aiming.py` | Checks the aiming formula on 150 users (free-flight distance to the target), counts out-of-reach and blocked users, and compares with the angle search for information. | you, to judge the hybrid aim |
| `run_step4.py` | Cross-validates the surrogate on the rows of `outputs/dataset.csv` saved so far; prints R² and mean absolute error per score; saves `outputs/step4_predicted_vs_true.png`. | you |
| `run_step5.py` | Runs NSGA-II on the surrogate for 5 seeds and checks about 10 front designs with the real simulator on 1000 new users; saves `outputs/step5_pareto.png` and `outputs/step5_verified.csv`. Needs the full dataset. | you |
| `make_paper_figures.py` | Draws paper-style figures for the bowl, the Cornucopia and GA designs 1 and 2: 3D extrusions, angle maps on the surfaces, and angle histograms. | you, for the report |
| `src/mesh.py` | Turns a 2D profile into a closed 3D solid with rounded front edges; saves it as STL, and the profile as CSV. Display only. | `make_3d_models.py`, the tests |
| `rescore_paper_splash.py` | Stage A: draws the paper's splash curve against the placeholder and rescores the baselines, the 10 GA designs and 10 random designs with both curves on 1000 users. | you |
| `tests/test_splash_model.py` | 6 checks of the paper's splash curve against the digitised file, by hand. | you, before trusting results |
| `docs/fig2_digitised.csv` | The Fig. 2 band, digitised by hand: angle, lower edge, upper edge, centre. | `src/splash_model.py` |
| `docs/CREDIBILITY_PLAN.md` | The three-stage credibility plan, the assumptions table and the Stage A results. | you, for the report |
| `CLAUDE.md` | Working rules for this project. | Claude Code |
| `make_3d_models.py` | Draws `outputs/fig_3d_realistic.png` and saves the STL models and profile CSVs in `outputs/models/` for the Cornucopia and GA designs 1 and 2. | you, for the report |
| `tests/test_mesh.py` | 6 checks of the 3D solid: closed and consistently wound, volumes by hand, back on the wall, a slope becomes a plate below it, the front follows the profile, STL and CSV files. | you, before trusting results |
| `make_diagrams.py` | Draws the holistic and modular overview diagrams (`outputs/diagram_holistic.png`, `outputs/diagram_modular.png`). | you, for the report |
| `make_final_figures.py` | Draws the final figures: GA designs and baselines with streams (`outputs/final_profiles.png`) and GA convergence (`outputs/ga_convergence.png`). | you, for the report |
| `score_baselines.py` | Scores the baseline bowl and the crowd Cornucopia on the dataset's 300-user crowd. | you; `run_step5.py` reuses its functions |
| `make_dataset.py` | Scores 2000 random valid designs on 300 users and saves them to `outputs/dataset.csv`, one row at a time; can be stopped and restarted. | you; later the ML helper reads its output |
| `requirements.txt` | The packages needed, pinned to the versions tested with Python 3.11.8 (D32): numpy, matplotlib, pandas, scipy, scikit-learn (for the surrogate only), pymoo (for the GA only) and numpy-stl (for the STL files only). | `pip install -r requirements.txt` |
| `.gitignore` | Stops git storing caches, virtual environments, `outputs/` and personal Claude Code settings. | git |
| `.claude/settings.json` | Shared Claude Code settings for this project (turns off attribution lines in commits). | Claude Code |
| `README.md` | Short project summary and how to run it. | readers of the repository |
| `docs/PROJECT_GUIDE.md` | This guide. | you |
| `docs/DECISIONS.md` | One entry per design choice: option chosen, alternatives, reason, evidence (or "to be tested"). | you, in the viva |
| `docs/RESULTS_SUMMARY.md` | The final results for the report: surrogate accuracy, verified GA designs, baselines, key findings, limitations, and the file name of every figure. | you, for the report |
| `docs/OVERNIGHT_REPORT.md` | The overnight checks of 2026-12-30: gates, aiming diagnosis, first 50 designs, baselines, crowd check, and why the full run did not start. | you, before deciding on the full run |

---

## 4. Function guide

Notation: `g = 9.81 m/s²`. Angles in degrees unless the name says `_rad`.

### `src/users.py`

#### `make_user(inseam_height_cm, distance_from_wall_cm, flow_rate_l_per_min, aim_angle_deg)`
- **Does:** stores one user in a dictionary. It adds the stream's start point
  in metres: `exit_x_m` (distance from the wall) and `exit_z_m` (height).
- **Inputs:** inseam height (cm), distance from the **wall** to the stream's
  start (cm), flow rate (L/min), aim angle (degrees above horizontal, towards
  the wall; 180 = away from the wall). For a crowd user, `evaluate_design()`
  works out this distance as the urinal's front plus the standing distance.
- **Output:** a dictionary.
- **Why:** every later function needs the user's data in the same SI units.
- **Physics/maths:** only a unit change, 1 cm = 0.01 m. The paper used inseam
  height as the user height cases, so the stream starts at inseam height.
- **Check by hand:** 86.6 cm and 40 cm give `exit_z_m = 0.866` and `exit_x_m = 0.40`.

### `src/stream.py`

#### `exit_speed_m_per_s(flow_rate_l_per_min, outlet_diameter_mm)`
- **Does:** works out how fast the stream leaves the body.
- **Inputs:** flow rate (L/min), outlet diameter (mm).
- **Output:** speed (m/s).
- **Why:** the speed decides how far the stream travels before it falls.
- **Physics/maths:** volume flow = speed × area, so speed = flow / area.
  Area of a circle = π × radius².
- **Check by hand:** 0.7 L/min, 5 mm outlet.
  - Flow = 0.7 / 1000 / 60 = 1.1667 × 10⁻⁵ m³/s.
  - Radius = 0.0025 m, so area = π × 0.0025² = 1.9635 × 10⁻⁵ m².
  - Speed = 1.1667 × 10⁻⁵ / 1.9635 × 10⁻⁵ = **0.594 m/s**.

#### `stream_trajectory(user, outlet_diameter_mm, time_step_s)`
- **Does:** lists points along the stream every 0.0005 s, until just below
  the floor.
- **Inputs:** a user dictionary; outlet diameter (mm); the time step (s),
  normally `TIME_STEP_S` (the default). The aim search passes the coarser
  `AIM_SEARCH_TIME_STEP_S`.
- **Outputs:** two numpy arrays, `x_m` and `z_m` (metres).
- **Why:** the simulator needs the stream as a chain of short straight pieces.
- **Physics/maths:** projectile motion with no air resistance, worked out for
  every time step at once with numpy, then cut after the first point below
  the floor:
  - `x = x0 − v·cos(aim)·t` (minus because moving towards the wall makes x smaller)
  - `z = z0 + v·sin(aim)·t − ½·g·t²`

  With aim = 0 this is the paper's parabola `drop = k·r²` with `k = g / (2v²)`.
- **Check by hand:** user at 0.40 m and 0.866 m, speed 0.594 m/s, aim 0.
  At t = 0.1 s:
  - x = 0.40 − 0.594 × 0.1 = **0.3406 m**
  - z = 0.866 − 0.5 × 9.81 × 0.01 = **0.8170 m**

  For the same speed, k = 9.81 / (2 × 0.594²) = **13.9 per metre**.

### `src/population.py`

#### `make_population(number_of_users, seed)`
- **Does:** makes a list of random users. Each is a dictionary with
  `inseam_height_cm`, `standing_distance_cm` (from the urinal's **front**),
  the **peak** flow rate in `flow_rate_l_per_min`, `outlet_diameter_mm` and
  `aim_error_deg`. A crowd user has no exit point or aim angle yet: where
  they stand from the wall and where they aim depend on the design, so
  `evaluate_design()` places them and aims for them.
- **Inputs:** how many users; a seed (a whole number).
- **Output:** a list of user dictionaries.
- **Why:** one shape must suit a whole crowd. The seed makes the crowd the
  same every time, so two designs are always judged by the same people. A
  better score then comes from a better shape, not an easier crowd.
- **Maths:**
  - Inseam height ~ Normal(86.6, 4.16) cm. In a normal distribution the 5th
    and 95th percentiles are 1.645 standard deviations either side of the
    mean, so sd = (93.3 − 79.6) / (2 × 1.645) = 13.7 / 3.29 = **4.16 cm**.
  - Standing distance, peak flow and outlet diameter: uniform between the two
    ends of their ranges in `config.py`.
  - Aim error ~ Normal(0, 5) degrees. It is added to the angle the user aims
    at for each design (see `src/aiming.py`).
    Positive means upwards.
  - The values are drawn in the same order for every user, so the same seed
    always gives the same numbers.
- **Check by hand:** a normal distribution with mean 86.6 and sd 4.16 should
  put about 90% of users between 79.8 and 93.4 cm (86.6 ± 1.645 × 4.16). With 1000
  users the sample mean is 86.5 cm and the sample sd 4.22 cm.

### `src/geometry.py`

#### `control_points(control_offsets_m, lip_height_m, top_height_m)`
- **Does:** places the control points before smoothing. The N offsets sit at
  evenly spaced heights, starting at the lip. One extra point is placed on the
  wall at the top.
- **Inputs:** list of N offsets from the wall (m), lip height (m), top height (m).
- **Outputs:** arrays `x_m`, `z_m` with N + 1 points (m).
- **Why:** this is how a short list of numbers (the future GA chromosome)
  becomes a shape.
- **Maths:** height step = (top − lip) / N; point i is at height lip + i × step.
- **Check by hand:** offsets [0.3, 0.2, 0.1], lip 0.4, top 1.0. Step = 0.6 / 3 = 0.2.
  Points: (0.3, 0.4), (0.2, 0.6), (0.1, 0.8), (0.0, 1.0).

#### `build_profile(control_offsets_m, lip_height_m, top_height_m)`
- **Does:** draws a smooth curve through the control points and samples it at
  200 heights.
- **Inputs:** same as `control_points`.
- **Outputs:** arrays `x_m`, `z_m` with 200 points (m). Point 0 is the lip;
  the last point is on the wall.
- **Why:** a smooth curve has no corners, so the measured impact angle is the
  true angle of the surface.
- **Maths:** a cubic spline is a chain of cubic curves. It passes through
  every point, and its slope and curvature change smoothly at each joint. We
  fit "distance from wall as a function of height". Any value below 0 is set
  to 0, so the surface never goes behind the wall.
- **Check by hand:** for the points above (a straight line), the spline is that
  straight line. At height 0.5 m it gives **0.25 m**, halfway between 0.3 and 0.2.

#### `baseline_bowl_offsets()`
- **Does:** gives the 6 control offsets, lip height and top height of a simple
  "commercial" bowl.
- **Inputs:** none (reads the `BASELINE_*` values in `config.py`).
- **Outputs:** list of 6 offsets (m), lip height 0.43 m, top height 1.03 m.
- **Why:** a baseline to compare against; it acts like an ordinary bowl.
- **Maths:** a quarter ellipse. With parameter t: `up fraction = 1 − cos t` and
  `offset = depth × (1 − sin t)`. It is flat at the lip (t = 0) and vertical at
  the wall (t = 90 degrees).
- **Check by hand:** point 1 (depth 0.35 m, bowl height 0.6 m, 6 points).
  - Up fraction = 1/6, so cos t = 5/6 = 0.8333.
  - sin t = √(1 − 0.6944) = 0.5528.
  - Offset = 0.35 × (1 − 0.5528) = **0.1565 m**.

#### `trace_cornucopia(source_height_m, source_distance_m, start_distance_m, start_drop_m)`
- **Does:** traces the paper's Cornucopia wall, so that every horizontal
  stream from the design point meets it at 30 degrees.
- **Inputs:** the design source point's height and distance from the wall;
  the lip's horizontal distance from the source and its drop below it (all m).
- **Outputs:** arrays `x_m`, `z_m` (m), from the lip to the wall.
- **Why:** it is the paper's answer to the problem, so the simulator must
  reproduce its 30 degrees. That is our validation.
- **Physics/maths:**
  - Put the origin at the design source point, with r horizontal and z measured
    downwards.
  - Through a point (r, z) passes the parabola with k = z / r². Its slope is
    2z/r, so the stream direction is atan(2z/r).
  - The wall direction must be 30 degrees away from this: atan(2z/r) − 30 degrees.
  - We use **minus** so the wall is shallower than the stream. The stream then
    arrives from above, from the open side. With plus, it would arrive from
    underneath, through the solid.
  - **Euler steps:** move r by 0.5 mm and z by slope × 0.5 mm, then repeat until
    the curve reaches the wall.
- **Check by hand:** the first step from r = 0.05 m, z = 0.06 m.
  - 2z/r = 2.4, and atan(2.4) = 67.38 degrees.
  - 67.38 − 30 = 37.38 degrees, and tan(37.38) = 0.7640.
  - New z = 0.06 + 0.7640 × 0.0005 = **0.060382 m**, at r = 0.0505 m.

#### `cornucopia_profile_step1()`
- **Does:** the Step 1 Cornucopia: `trace_cornucopia` for a source at 86.6 cm,
  40 cm from the wall, with the lip 5 cm from it and 6 cm below it.
- **Inputs:** none (reads `config.py`). **Outputs:** 701 points, from the lip
  (0.35, 0.806) to the wall (0, 0.633).
- **Why:** the check against the paper in Step 1 needs this exact shape.

#### `cornucopia_profile_crowd()`
- **Does:** the crowd's Cornucopia: `trace_cornucopia` for the median user,
  20 cm in front of the lip, with the lip 24 cm below the source and 35 cm
  from the wall. So the source is 35 + 20 = 55 cm from the wall.
- **Inputs:** none (reads `config.py`). **Outputs:** 702 points, from the lip
  (0.35, 0.626) to the wall (0, 0.399).
- **Why:** a baseline designed for where the crowd stands.
- **Check by hand:** the start angle is the same as Step 1's: 2 × 0.24 / 0.20
  = 2.4, as 2 × 0.06 / 0.05 = 2.4. So the first step is the Step 1 step, 4
  times larger in r and z.

### `src/simulator.py`

#### `make_surface(x1_m, z1_m, x2_m, z2_m, kind)`
- **Does:** stores one straight surface (two end points plus a label).
- **Output:** a dictionary.
- **Why:** every surface the stream can hit is handled the same way.
- **Check by hand:** `make_surface(0, 0, 0, 2, "urinal")` is a 2 m vertical
  line on the wall.

#### `build_surfaces(profile_x_m, profile_z_m)`
- **Does:** turns a profile into the list of surfaces:
  - one surface per profile piece ("urinal", which means caught);
  - the front face from the lip to the floor (missed);
  - the wall below and above where the profile ends (missed);
  - the floor (missed).
- **Output:** list of surface dictionaries.
- **Why:** it closes the scene, so every stream must hit something.
- **Maths:** the wall below stops at the lower of the lip and the profile's
  end. This means it never lies on top of the profile itself.
- **Check by hand:** a profile of 200 points gives 199 urinal pieces + 4 others = 203 surfaces.

#### `segment_intersection(ax_m, az_m, bx_m, bz_m, surface)`
- **Does:** checks whether the stream piece A→B crosses a surface C→D.
- **Output:** s, the fraction along A→B where they cross (0 to 1), or `None`.
- **Why:** this is how we find the hit point.
- **Maths:**
  - Write the stream piece as `A + s·r` and the surface as `C + u·d`.
  - Setting them equal and solving gives
    `s = (q × d) / (r × d)` and `u = (q × r) / (r × d)`, where `q = C − A` and
    `×` is the 2D cross product `a_x·b_z − a_z·b_x`.
  - They cross only if both s and u are between 0 and 1.
- **Check by hand:** A = (1, 1), B = (−1, 1), surface (0, 0) to (0, 2).
  - r = (−2, 0), d = (0, 2), q = (−1, −1).
  - r × d = (−2)(2) − (0)(0) = −4.
  - q × d = (−1)(2) − (−1)(0) = −2, so s = −2 / −4 = **0.5**.
  - q × r = (−1)(0) − (−1)(−2) = −2, so u = **0.5**.
  - They meet at (0, 1).

#### `impinging_angle_deg(stream_dx_m, stream_dz_m, surface)`
- **Does:** gives the angle between the stream and the surface.
- **Output:** degrees, from 0 (sliding along the surface) to 90 (head-on).
- **Why:** this is the number the paper's 30 degree rule is about.
- **Maths:**
  - cos(angle) = |a·b| / (|a| |b|), using the dot product of the two directions.
  - The absolute value gives the angle between two lines (0 to 90), not
    between two arrows.
- **Check by hand:**
  - Stream (−1, −1) on a vertical wall (0, 1): dot = −1, lengths √2 and 1.
    cos = 0.7071, so the angle is **45 degrees**.
  - A horizontal stream (−1, 0) on the same wall: dot = 0, so the angle is **90 degrees**.

#### `surface_boxes(surfaces)`
- **Does:** works out the box (smallest and largest x and z) around every surface.
- **Input:** the surfaces. **Outputs:** 4 numpy arrays (m), one value per surface.
- **Why:** a design's surfaces never change, so the aim search works out
  the boxes once and reuses them for every angle.
- **Check by hand:** the floor from (0, 0) to (5, 0) has the box x 0 to 5, z 0 to 0.

#### `first_crossing(stream_x_m, stream_z_m, surfaces, boxes)`
- **Does:** finds the first stream piece that crosses a surface, where along
  the piece it crosses (s), and which surface.
- **Outputs:** `best_index`, `best_s`, `best_surface` (all `None` if nothing is crossed).
- **Why:** speed. Testing every piece against every surface is about half a
  million exact tests per stream. Most pairs are far apart.
- **Maths:**
  - Box test: a piece and a surface can only cross if their boxes overlap in x
    **and** in z. For boxes [a_min, a_max] and [b_min, b_max] that means
    a_min ≤ b_max and a_max ≥ b_min.
  - numpy builds a True/False table: one row per stream piece, one column per
    surface. `np.nonzero` lists the True cells row by row, so in stream order.
  - Only those pairs get the exact `segment_intersection` test. The first piece
    with a crossing wins; on that piece, the smallest s wins. This is the same
    rule as before, so the answer is the same.
  - A tiny margin (10⁻⁹ m) is added to every box so rounding can never throw
    away a pair that really touches.
- **Check by hand:** a stream piece from (0.30, 0.80) to (0.29, 0.79) has the
  box x 0.29 to 0.30, z 0.79 to 0.80. The floor's box is x 0 to 5, z 0 to 0.
  0.79 ≤ 0 is false, so the floor is skipped for this piece.

#### `urinal_front_m(profile_x_m)`
- **Does:** finds how far the front of the urinal is from the wall: the
  largest distance from the wall of any profile point.
- **Input:** the profile's distances from the wall (array, m).
- **Output:** the front edge's distance from the wall (m).
- **Why:** users stand a distance in front of this edge, as real users stand
  relative to the urinal in front of them.
- **Maths:** the largest value in the array, found with a simple loop.
- **Check by hand:** test `test_urinal_front_is_the_furthest_point`. For
  x = 0.25, 0.30, 0.10, 0 the front is **0.30 m**, not the lip's 0.25 m.

#### `simulate(stream_x_m, stream_z_m, profile_x_m, profile_z_m)`
- **Does:** finds the first surface the stream crosses (using
  `first_crossing`), then reports caught or missed.
- **Output:** a dictionary with:
  - `result` ("caught" or "missed");
  - `angle_deg` (only if caught);
  - `splash_free` (strictly angle ≤ 30, with no tolerance);
  - `hit_surface`;
  - `hit_x_m` and `hit_z_m`;
  - `hit_index` (the last stream point before the hit, used for plotting).
- **Why:** this is the core of the project. It scores a shape for one user.
- **Maths:** if one piece crosses two surfaces (near a corner), the smaller s
  wins, because the stream reaches it first.
- **Check by hand:** test `test_flat_wall_head_on_gives_about_90_degrees`. A
  very fast horizontal stream on a flat wall gives just under 90 degrees.

### `src/splash_model.py`

#### `relative_splash(angle_deg)` and `splash_by_curve(angle_deg, curve_name)`
- **Does:** gives splash relative to a head-on hit, Q*/Q*90, from the curve
  named in `config.SPLASH_CURVE` (since Stage A: `"paper_centre"`).
  `splash_by_curve()` does the same for any named curve: `"paper_centre"`,
  `"paper_lower"`, `"paper_upper"` or `"placeholder"`.
- **Why:** turns "how steep" into "how much splash", ready for the GA's score.

#### `load_fig2_table(path)`, `fig2_table()`, `interpolate_fig2(angle_deg, column)`
- **Does:** reads `docs/fig2_digitised.csv` once (empty band edges at 90
  degrees take the centre value, 1) and interpolates one column in a
  straight line between digitised angles; 0 below 13 degrees, 1 at 90
  degrees and above.

#### `paper_splash_centre(angle_deg)`, `paper_splash_lower(angle_deg)`, `paper_splash_upper(angle_deg)`
- **Does:** the centre and the two edges of the digitised Fig. 2 band (D30).
- **Check by hand:** at 30 degrees the centre lies 3/4 of the way from 27
  degrees (0.0398) to 31 degrees (0.0945): 0.0398 + 0.75 × 0.0547 =
  **0.0808**. At 45 degrees it is the file's value, **0.2892**.

#### `placeholder_splash(angle_deg)`
- **Does:** the old **PLACEHOLDER** curve (D6), kept so old results can be
  reproduced.
- **Maths:** `sin(angle)^p`, with p chosen so the value at 30 degrees is 0.05:
  p = ln 0.05 / ln 0.5 = **4.32**. The value at 90 degrees is always 1.
- **Check by hand:** at 60 degrees, sin = 0.8660, and 0.8660^4.32 = **0.537**.
  At 45 degrees it gives **0.224**.

### `src/aiming.py`

#### `aim_target_point(profile_x_m, profile_z_m)`
- **Does:** finds the point the users aim at: `AIM_TARGET_FRACTION` (0.5) of
  the way along the inner surface, measured along the surface from the lip.
- **Inputs:** the profile (arrays, m). **Outputs:** the target's x and z (m).
- **Why:** "the middle of the inner wall" must be a definite point for every
  shape, including the Cornucopia, whose surface falls from the lip.
- **Maths:** add up the lengths of all pieces, √(Δx² + Δz²). Walk from the lip
  until half that length is reached, then go the right fraction along the
  piece where it falls.
- **Check by hand:** test `test_target_is_middle_of_straight_slope`. The
  straight slope from (0.25, 0.30) to (0, 0.90) has its middle at
  **(0.125, 0.60)**.

#### `landing_point(user, outlet_diameter_mm, surfaces, time_step_s, boxes)`
- **Does:** finds where a stream first lands on anything (urinal, wall,
  floor or front face).
- **Inputs:** a user; outlet diameter (mm); the design's surfaces; time step
  (s); the surfaces' boxes (or None to work them out).
- **Outputs:** the landing point's x and z (m), or None, None if nothing is hit.
- **Why:** the aim search compares landing points with the target.
- **Maths:** `first_crossing()` gives the piece and the fraction s along it;
  the landing point is start + s × (end − start).

#### `aim_by_formula(inseam_height_cm, distance_from_wall_cm, peak_flow_l_per_min, outlet_diameter_mm, target_x_m, target_z_m)`
- **Does:** works out the launch angle that sends the peak-flow stream exactly
  through the target, with the projectile formula. This is what
  `evaluate_design()` uses.
- **Inputs:** the user's height (cm), place from the wall (cm), peak flow
  (L/min) and outlet (mm); the target (m).
- **Outputs:** the angle (degrees above horizontal, before aim error); True
  if the target is in reach, False if not.
- **Why:** one calculation instead of 121 simulated streams.
- **Physics/maths:**
  - A stream at speed v and angle θ follows y = x tan θ − g x² / (2 v² cos² θ),
    with x the distance travelled towards the wall and y the height gained.
  - Putting in the target (x, y) and using 1 / cos² θ = 1 + tan² θ gives a
    quadratic in tan θ, with the answers
    tan θ = (v² ∓ √(v⁴ − g(g x² + 2 y v²))) / (g x).
  - We use the **minus** sign: the flatter shot. Plus is a high lob.
  - Here x = (distance from the wall − target's x), always positive, and
    y = target height − outlet height, negative when the target is below.
  - Negative under the root: no angle reaches the target. We use 45 degrees
    and let the stream miss. Then clip to −60 to +60 degrees.
- **Check by hand:** test `test_formula_hits_target_by_hand`. v = 2 m/s,
  x = 0.30 m, y = −0.20 m:
  - v² = 4, v⁴ = 16; g x² = 9.81 × 0.09 = 0.8829; 2 y v² = −1.6.
  - Under the root: 16 − 9.81 × (0.8829 − 1.6) = 16 + 7.035 = 23.035;
    √23.035 = 4.7995.
  - tan θ = (4 − 4.7995) / (9.81 × 0.30) = −0.7995 / 2.943 = −0.2717, so
    θ = **−15.20 degrees** (slightly downwards). The simulated stream then
    passes within 1 mm of the target.

#### `aim_by_search(inseam_height_cm, distance_from_wall_cm, peak_flow_l_per_min, outlet_diameter_mm, surfaces, target_x_m, target_z_m, time_step_s)`
- **Does:** tries every launch angle from −60 to +60 degrees in 1 degree
  steps and returns the one whose peak-flow stream lands closest to the
  target. Used as the hybrid's fallback, and to check the formula.
- **Inputs:** the user's height, place, peak flow and outlet; the design's
  surfaces; the target; the search's time step (default 0.005 s).
- **Output:** the best angle (degrees above horizontal), before aim error.
- **Why:** a real user points the stream at the urinal.
- **Maths:** distance to the target = √((x − x_t)² + (z − z_t)²). A tie keeps
  the lower angle. With a 0.005 s step a straight piece is within
  g·t²/8 = 9.81 × 0.005² / 8 = **0.03 mm** of the true curve, so the landing
  point barely changes.
- **Check by hand:** test `test_aimed_stream_lands_near_target`: a 4.5 m/s
  stream from 20 cm in front of the lip lands within 2 cm of the target. Test
  `test_coarse_search_finds_same_angle_as_fine` checks the coarse step.

#### `choose_aim_angle_deg(inseam_height_cm, distance_from_wall_cm, peak_flow_l_per_min, outlet_diameter_mm, profile_x_m, profile_z_m, surfaces, target_x_m, target_z_m)`
- **Does:** the hybrid aim. Formula first; if the user is out of reach, or the
  formula's peak stream (with no aim error) is not caught, the search instead.
- **Inputs:** the user's height, place, peak flow and outlet; the profile and
  its surfaces; the target.
- **Outputs:** the angle (degrees, before aim error); the method used:
  `"formula"`, `"search: out of reach"` or `"search: blocked"`.
- **Why:** the formula is one calculation; the search (121 streams) is only
  paid for the users the formula cannot handle.
- **Check:** test `test_hybrid_uses_search_only_where_formula_fails`: on the
  bowl, every formula user's peak stream is caught, and every other user's
  angle equals the search's.

### `src/evaluate.py`

#### `slice_users(user, distance_from_wall_cm, aim_angle_deg)`
- **Does:** turns one crowd user into their dribble slices: one user per
  slice, all at the same place and the **same** angle, each with its own
  share of the peak flow.
- **Inputs:** a crowd user; where they stand from the wall (cm); their
  launch angle (degrees). **Output:** a list of (slice user, volume) pairs.
- **Why:** a man cannot re-aim the dribble, so only its speed falls.
- **Check by hand:** test `test_dribble_slices_share_one_angle`: peak 1.0 L/min
  at 12 degrees gives 1.0, 0.75, 0.5, 0.25 and 0.1 L/min, all at 12 degrees.

#### `evaluate_design(profile_x_m, profile_z_m, population)`
- **Does:** scores one urinal profile on a whole crowd.
- **Inputs:** the profile (two arrays, m); a list of users from `make_population`.
- **Output:** a dictionary with `splash_fraction`, `miss_fraction`,
  `angles_deg` (every caught stream's angle), `hit_heights_m` and
  `caught_volumes` (each caught stream's hit height and volume, in the same
  order; for the paper-style figures), `aim_angles_deg` (every user's
  launch angle) and `number_of_streams`.
- **Why:** this is the score the GA will try to lower.
- **Maths:** first find the urinal's front with `urinal_front_m()`, and the
  target with `aim_target_point()`. Each user stands at front + standing
  distance from the wall, and aims at best angle + aim error
  (`choose_aim_angle_deg()`: formula, or search as a fallback). Then, for
  each user and each dribble slice i
  (`slice_users()`, all at that one angle):
  - slice flow = peak flow × fraction_i; slice volume v_i = share_i (each user
    voids 1 unit);
  - simulate the stream; if caught, add v_i × relative_splash(angle) to the
    splash total; if missed, add v_i to the missed total;
  - `splash_fraction` = splash total ÷ total volume;
  - `miss_fraction` = missed total ÷ total volume.

  We divide the splash by the **total** volume, not only the caught volume.
  A missed stream adds 0 splash, because it is already counted as a miss.
  Dividing by the caught volume would let a design improve its splash score
  just by missing the difficult streams.
- **Check by hand:** 1 user, 5 slices of 0.2. Say slices 1 and 2 are caught at
  30 degrees (splash 0.05), slice 3 at 60 degrees (0.537), and slices 4 and 5
  fall short.
  - splash = 0.2 × 0.05 + 0.2 × 0.05 + 0.2 × 0.537 = **0.127**
  - miss = 0.2 + 0.2 = **0.4**

### `src/chromosome.py`

#### `gene_value(genes, gene_name)`
- **Does:** reads one gene by its name, e.g. `"top_height_mm"`.
- **Inputs:** the list of 7 genes; a name from `config.GENE_NAMES`.
- **Output:** that gene's value.
- **Why:** `genes[2]` is easy to get wrong; a name is clear.
- **Check by hand:** for [300, 250, 900, 0.8, 0.6, 0.4, 0.2], `"top_height_mm"`
  is position 2, so the answer is **900**.

#### `decode_chromosome(genes)`
- **Does:** turns 7 genes into a smooth profile (200 points, metres).
- **Input:** the list of 7 genes. **Outputs:** arrays `profile_x_m`, `profile_z_m`.
- **Why:** the GA works on numbers; the simulator needs a shape. This is the
  link between them.
- **Maths:**
  - Convert mm to m.
  - Control offsets = [P, f1·P, f2·P, f3·P, f4·P], where P is the lip
    projection and f1 to f4 are the wall-offset fractions.
  - `build_profile` places them at evenly spaced heights from the lip, with
    step = (top − lip) / 5, adds the top point on the wall, and fits the spline.
  - Any point of the curve further than P from the wall is set to P, so the
    inner wall never sticks out past the lip (the spline can bulge between
    its points even though every fraction is at most 1).
- **Check by hand:** genes [300, 250, 900, 0.8, 0.6, 0.4, 0.2].
  - P = 0.25 m; offsets = 0.25, 0.20, 0.15, 0.10, 0.05 m.
  - Step = (0.90 − 0.30) / 5 = 0.12 m, so the heights are 0.30, 0.42, 0.54,
    0.66, 0.78 m, then the top point (0, 0.90).
  - These lie on a straight line, so the profile is a straight slope from
    (0.25, 0.30) to (0, 0.90). Nothing is past P, so nothing is pulled back.
  - Genes [140, 350, 700, 1, 1, 1, 1]: the spline alone bulges to about
    0.367 m, so those points are set to **0.350 m**.

### `src/constraints.py`

#### `profile_crosses_itself(profile_x_m, profile_z_m)`
- **Does:** checks whether any two pieces of a profile cross, ignoring
  neighbours (which always share an end point).
- **Output:** True or False.
- **Why:** a shape that crosses itself cannot be built.
- **Maths:** for each pair of non-neighbouring pieces: if their height ranges
  do not overlap, skip; otherwise use `segment_intersection` (section on
  `simulator.py`). The height test is done with numpy for all later pieces
  at once (since Step 5a), which is 10 times faster with the same answers.
- **Check by hand:** the pieces (0.30, 0.40)→(0.10, 0.60) and
  (0.10, 0.40)→(0.30, 0.60) form an X and cross at (0.20, 0.50), so the answer
  is **True**.

#### `count_drainage_problems(profile_x_m, profile_z_m)`
- **Does:** walks up the profile from the lip and counts pieces that do not
  rise, and rising pieces flatter than `MIN_DRAIN_SLOPE_DEG`.
- **Outputs:** `number_not_rising`, `number_too_flat`.
- **Why:** liquid must run down to the drain at the lip end, not sit in a
  pocket or a flat patch.
- **Maths:** slope above horizontal = atan(rise / |run|). Rise ≤ 0 means a
  pocket; slope < 5 degrees means too flat.
- **Check by hand:** a piece from (0.25, 0.36) to (0.00, 0.37): rise 0.01 m,
  run 0.25 m, atan(0.04) = **2.3 degrees**, so it is too flat.

#### `check_constraints(genes)`
- **Does:** checks all four rules and returns one message per broken rule.
- **Input:** the 7 genes. **Output:** a list of text messages (empty = valid).
- **Why:** reporting every problem, not just the first, helps later when
  choosing between a penalty (which can count the problems) and a repair.
- **Maths:** protrusion is the largest x anywhere on the decoded profile.
  `decode_chromosome()` never lets the curve go past the lip, so for a decoded
  design this equals the lip projection. Measuring the whole curve keeps the
  rule right if the way profiles are built ever changes.
- **Check by hand:**
  - [300, 250, 900, 0.8, 0.6, 0.4, 0.2] is a straight slope, so it passes: **[]**.
  - Changing the lip to 500 mm gives one message:
    `lip_height_mm = 500.0 is outside 140.0 to 430.0`.

### `src/sampling.py`

#### `latin_hypercube(number_of_samples, generator)`
- **Does:** makes N designs. For each gene, the range is cut into N equal
  slices, and each design gets one slice, at a random spot inside it.
- **Inputs:** N; a numpy random generator. **Output:** list of N designs (7 genes each).
- **Why:** plain random sampling can bunch values together and leave gaps.
  LHS guarantees exactly one design in every slice of every gene.
- **Maths:**
  - For gene g, shuffle the slice numbers 0 to N−1 (`generator.permutation`).
  - Design k gets slice s = order[k], at fraction (s + u) / N of the range,
    where u is random between 0 and 1.
  - Value = lower + fraction × (upper − lower).
  - Each gene is shuffled separately, so genes are combined at random.
- **Check by hand:** N = 4, lip height 140 to 430 mm (range 290). If design 0
  gets slice 2 and u = 0.5, the fraction is 2.5 / 4 = 0.625, so the lip height
  is 140 + 0.625 × 290 = **321.25 mm**. Across the 4 designs the slices are
  0, 1, 2, 3 in some order: one lip height in each of 140–212.5,
  212.5–285, 285–357.5 and 357.5–430 mm.

#### `make_valid_designs(number_of_designs, seed)`
- **Does:** repeats: make a Latin hypercube batch of the number still
  missing, and keep the valid designs, until there are enough.
- **Inputs:** how many; a seed. **Outputs:** the designs; how many were checked.
- **Why:** the dataset should contain only designs that could really be built.
- **Check:** with seed 1, 2000 valid designs need 2001 checks (1 rejected).

### `run_step1.py`

#### `warn_about_placeholders()`
- **Does:** prints every value in `config.TODO_VALUES`, plus a note that the
  splash model is a placeholder.
- **Why:** so no one mistakes placeholder results for final results.
- **Check:** the first lines of the script's output list 6 values.

#### `splash_free_for_display(angle_deg)`
- **Does:** decides whether a hit is labelled "splash-free" in tables and plots.
- **Input:** impact angle (degrees). **Output:** True or False.
- **Why:** the Cornucopia's angles come out at about 30.006 degrees because
  of the Euler steps. Without a tolerance, a design that is exactly 30
  degrees in theory would be labelled "no".
- **Maths:** True if angle ≤ 30 + 0.1 = 30.1 degrees. It is for display only;
  the simulator keeps the strict limit.
- **Check by hand:** 30.006 gives True; 30.2 gives False; 36.9 gives False.

#### `run_all_users(profile_x_m, profile_z_m, outlet_diameter_mm)`
- **Does:** runs 3 heights × 3 flow rates on one profile and one outlet size.
- **Outputs:** `rows` (one dictionary per user, for the pandas table) and
  `streams` (points plus result, for the plot).
- **Why:** the same 9 users are run on every urinal, so the comparison is fair.
- **Maths:** also reports k = g / (2v²), the paper's parabola constant.
- **Check:** 9 rows per table. For 5 mm and 0.7 L/min, speed is 0.59 and k is 13.9.

#### `plot_streams(axes, profile_x_m, profile_z_m, streams, title)`
- **Does:** draws one urinal and its 9 streams, each stopping where it lands.
  - Green solid line and circle: caught at 30 degrees or less.
  - Red dashed line and circle: caught above 30 degrees.
  - Grey dotted line and cross: missed.
- **Why:** to see at a glance where streams land. The line style repeats the
  colour, so the plot can be read without colour too.

#### `main()`
- **Does:** builds both profiles. For each outlet size, it prints two tables
  and draws a row of two panels. It then saves `outputs/step1_compare.png`.

### `run_step2.py`

It reuses `warn_about_placeholders()` and `splash_free_for_display()` from
`run_step1.py`, so both scripts warn and label in the same way.

#### `count_splash_free(angles_deg)`
- **Does:** counts how many caught streams hit at or below 30 degrees (with
  the 0.1 degree display tolerance).
- **Input:** list of angles (degrees). **Output:** a whole number.
- **Check by hand:** [25, 30.006, 31, 70] gives **2**.

#### `plot_angle_histogram(axes, angles_deg, colour, title)`
- **Does:** draws a histogram of impact angles in 2 degree bins from 0 to 90,
  with a dashed line at 30 degrees.
- **Why:** shows the whole spread of angles for a design, not just the
  average. Bars left of the line are splash-free hits.

#### `main()`
- **Does:** makes one crowd (1000 users, seed 42) and scores both designs on
  it, timing each with `time.perf_counter()`. It prints a table and saves
  `outputs/step2_scores.png` (one panel per design, sharing the angle axis).
- **Why:** the same crowd for both designs makes the comparison fair.

### `src/surrogate.py`

#### `load_dataset(path)`
- **Does:** reads the dataset file; skips a row with missing values (a row
  `make_dataset.py` is still writing).
- **Inputs:** `path`. **Outputs:** `genes` (one row per design, 7 columns, in
  `GENE_NAMES` order) and `scores` (score name → one value per design).
- **Check:** `test_load_dataset_skips_unfinished_row`: a file with one full
  row and one short row gives 1 design.

#### `make_forest(seed)`
- **Does:** an untrained random forest with `SURROGATE_NUMBER_OF_TREES` trees.
- **Inputs:** `seed`. **Output:** the forest.

#### `cross_validate_score(genes, values, number_of_folds, seed)`
- **Does:** splits the designs into `number_of_folds` groups (shuffled with
  `seed`). For each group: trains a forest on the others, predicts this
  group, and works out R² and the mean absolute error.
- **Inputs:** genes, one score's values, folds, seed. **Output:** R² per
  fold, error per fold, and each design's prediction by a forest that did
  not see it.
- **Check:** `test_forest_learns_a_simple_rule`: a score equal to the first
  gene scaled to 0..1 gives R² above 0.95. By hand: R² = 1 − (sum of squared
  errors) / (sum of squared differences from the mean); guessing the mean
  everywhere gives 0.

#### `train_surrogate(genes, scores, seed)` and `predict_scores(forests, genes)`
- **Does:** trains one forest per score on all rows; predicts both scores for
  new designs (for the GA, later).
- **Check:** `test_trained_surrogate_predicts_both_scores`.

#### `plot_predicted_vs_true(scores, predicted, path)`
- **Does:** one panel per score: each design's cross-validated prediction
  against its true score, with the diagonal "perfect prediction" line.
- **Check:** look at the plot: points close to the line are good
  predictions.

### `src/ga.py`

#### `count_broken_rules(genes)`
- **Does:** for each design (row), counts the messages from
  `check_constraints()`. This is the constraint value pymoo uses: 0 means
  valid, above 0 invalid.
- **Inputs:** a table of genes. **Output:** one column of counts.
- **Check:** `test_count_broken_rules`: the middle of every gene range gives
  the same count as `check_constraints()`; every gene 50% past its upper
  bound breaks at least 7 rules (one per gene).

#### `SurrogateProblem` (a class, because pymoo needs one)
- **Does:** tells pymoo the number of genes, their bounds, 2 objectives and
  1 constraint. Its `_evaluate()` gets a whole population, predicts both
  scores with the forests, and counts the broken rules.

#### `make_nsga2(population_size)`
- **Does:** builds NSGA-II with SBX crossover (probability 0.9, eta 15),
  polynomial mutation (each gene with chance 1/7, eta 20), binary tournament
  selection, and duplicate designs removed. Sets the tournament to compare
  valid designs by rank, then crowding distance.
- **Maths, in words:** SBX makes two children spread around their parents
  like a one-point crossover of binary strings would; eta sets how close they
  stay (15: fairly close). Polynomial mutation moves a gene by a random
  amount, usually small (eta 20), never outside its bounds.

#### `run_nsga2(forests, seed, population_size, generations)`
- **Does:** one NSGA-II run; returns the final front's genes and predicted
  scores, only valid designs (empty if none).
- **Check:** `test_nsga2_runs_on_tiny_problem`,
  `test_every_final_design_passes_the_constraints`,
  `test_same_seed_gives_same_front`.

#### `run_nsga2_with_history(forests, seed, population_size, generations)`
- **Does:** the same run as `run_nsga2()`, but pymoo calls a small inner
  function after every generation, which records the lowest predicted splash
  and the lowest predicted miss among the valid designs.
- **Output:** a list with one [splash, miss] pair per generation.
- **Check:** `test_history_has_one_entry_per_generation`: one pair per
  generation, and neither value ever rises (NSGA-II always keeps the two
  ends of the front).

#### `merge_fronts(all_genes, all_objectives)`
- **Does:** joins several runs' fronts and keeps only designs that no other
  design beats on both scores; sorted by splash.
- **Check by hand:** of (0.1, 0.9), (0.5, 0.5), (0.9, 0.1) and (0.6, 0.6), the
  last is beaten by (0.5, 0.5) on both, so 3 remain
  (`test_merge_fronts_keeps_only_unbeaten_designs`).

#### `pick_spread_designs(front_objectives, number_to_pick)`
- **Does:** scales both scores to 0..1 over the front, measures the length
  along the front point to point, puts targets at equal steps along it, and
  picks the nearest design to each. Both ends are always picked.
- **Check by hand:** 11 points evenly spaced on a straight front, pick 3 →
  rows 0, 5 and 10 (`test_pick_spread_designs`).

### `run_step5.py`

#### `check_surrogate_gate(r2_by_score)`
- **Does:** passes only if every score's cross-validated R² is at least
  `SURROGATE_MIN_R2` (0.7); otherwise gives one message per failing score.
- **Check:** `test_surrogate_gate`: 0.85 and 0.70 pass; 0.85 and 0.69 fail
  with one message.

#### `beats_on_both(design_scores, baseline_scores)`
- **Does:** True if the design has lower splash **and** lower miss.

#### `plot_pareto(...)`
- **Does:** each seed's front (light grey), the joined front (blue line), the
  picked designs predicted (hollow blue) and real (orange) joined by a thin
  line, and both baselines (black squares, labelled).
- **Check:** look at the plot: short orange lines mean the surrogate was
  right on new users.

#### `run_pipeline(...)` and `main()`
- **Does:** `run_pipeline()` does the gate, the GA runs, the joined front, the
  checks on the new crowd, the printed table and the files; its sizes are
  inputs so it can be smoke-tested small. `main()` calls it with the
  `config.py` settings, and only if the dataset holds all 2000 designs.

### `tests/test_ga.py`

| Test | Input | Expected |
|---|---|---|
| `test_nsga2_runs_on_tiny_problem` | forests trained on 150 made-up designs: splash = first gene scaled to 0..1, miss = 1 − splash; 20 designs × 10 generations | at least 2 front designs; each objective reaches below 0.3 |
| `test_every_final_design_passes_the_constraints` | the same, seed 2 | every front design breaks no rules |
| `test_same_seed_gives_same_front` | two runs, seed 3 | identical genes |
| `test_history_has_one_entry_per_generation` | tiny run, 10 generations | 10 pairs; neither value rises |
| `test_count_broken_rules` | the middle of every range; every gene 50% too big | as `check_constraints()`; at least 7 |
| `test_merge_fronts_keeps_only_unbeaten_designs` | 4 points, one beaten | 3 kept, sorted by splash |
| `test_pick_spread_designs` | 11 evenly spaced points, pick 3; 4 points, pick 10 | rows 0, 5, 10; all 4 |
| `test_surrogate_gate` | R² 0.85 and 0.70; 0.85 and 0.69 | pass; fail with 1 message |
| `test_verification_crowd_is_new` | the two crowd seeds | different |

### `run_step4.py`

#### `main()`
- **Does:** loads the saved rows, cross-validates each score, prints the mean
  R² (and its spread over the folds) and the mean absolute error next to the
  error of always guessing the average, and saves the plot. Stops with a
  message if there are fewer than 10 rows.
- **Check:** the mean absolute error should be well below "guessing the
  average"; if not, the forest has learned nothing yet.

### `tests/test_surrogate.py`

| Test | Input | Expected |
|---|---|---|
| `test_forest_learns_a_simple_rule` | 200 made-up designs; score = first gene scaled to 0..1 | R² above 0.95, error below 0.05 |
| `test_every_design_gets_one_unseen_prediction` | the same | 5 R² values, 200 predictions, all above 0 |
| `test_same_seed_gives_same_predictions` | cross-validate twice, seed 0 | identical predictions |
| `test_trained_surrogate_predicts_both_scores` | train on both scores, predict 10 designs | 10 predictions each, within 0.05 |
| `test_load_dataset_skips_unfinished_row` | a file with 1 full and 1 short row | 1 design read |

### `tests/test_simulator.py`

Each test is a plain function using `assert`. Running the file calls each one
and prints PASS or FAIL.

| Test | What it checks | Known answer |
|---|---|---|
| `test_exit_speed_matches_hand_calculation` | speed = flow / area | 1e-5 / (π × 0.001²) |
| `test_flat_wall_head_on_gives_about_90_degrees` | fast stream on a flat wall | > 85 degrees |
| `test_45_degree_slope_gives_about_45_degrees` | fast stream on a 45 degree slope | 45 ± 2 degrees |
| `test_stream_aimed_away_misses` | aimed away from the wall | missed, lands on floor |
| `test_stream_below_lip_misses` | starts below the lip | missed |
| `test_cornucopia_hit_at_30_degrees_from_design_point` | 2 speeds from the design point | 30 ± 2 degrees |
| `test_stream_stops_just_below_the_floor` | 86.6 cm, 0.7 L/min, 5 mm, horizontal | last point below the floor, the one before it not; z at t = 0.1 s is 0.81695 m |
| `test_crowd_cornucopia_hit_at_30_degrees_from_its_design_point` | the crowd Cornucopia; 1.4 and 1.9 L/min, 5 mm, horizontal, from 55 cm | caught at 30 ± 2 degrees |
| `test_placeholder_splash_model_anchor_points` | splash curve ends | 1 at 90 degrees, 0.05 at 30 degrees |
| `test_fast_first_crossing_matches_brute_force` | fast hit search on 5 users × 2 urinals | exactly the same as checking every pair |
| `test_outlet_sensitivity_cases_inside_sourced_range` | each of [3, 5, 7] mm | inside 2 to 10.5 mm |

### `tests/test_step2.py`

| Test | What it checks | Known answer |
|---|---|---|
| `test_same_seed_gives_same_crowd` | two crowds with seed 7 | identical, user by user |
| `test_different_seed_gives_different_crowd` | seeds 7 and 8 | first user differs |
| `test_crowd_values_follow_config` | 1000 users with the project seed | every value inside its range; inseam mean and sd within 0.5 cm of 86.6 and 4.16 |
| `test_inseam_spread_matches_hand_calculation` | the sd in `config.py` | (93.3 − 79.6) / 3.29 = 4.164 |
| `test_population_outlet_range_inside_sourced_range` | 3 to 5 mm, and the wide case 3 to 7 mm | inside 2 to 10.5 mm |
| `test_crowd_flow_range_inside_paper_flow_rates` | 0.7 to 1.9 L/min | inside the paper's 0.4 to 1.9 L/min |
| `test_dribble_settings_are_consistent` | dribble lists | same length; shares add up to 1 |
| `test_scores_are_between_0_and_1` | 40 users on the bowl and the Cornucopia | both scores between 0 and 1; 200 streams each |
| `test_same_seed_gives_same_scores` | the bowl scored twice on crowds with seed 3 | identical scores and angles |
| `test_design_that_catches_nothing_misses_everything` | a urinal with its lip at 2 m | miss 1, splash 0, no angles |
| `test_urinal_front_is_the_furthest_point` | x = 0.25, 0.30, 0.10, 0 | front 0.30 m |
| `test_users_stand_in_front_of_the_urinal` | the bowl, then the same bowl 10 cm further from the wall, 40 users | same scores, because the users move with the front (and so does their target) |

### `tests/test_aiming.py`

| Test | What it checks | Known answer |
|---|---|---|
| `test_target_is_middle_of_straight_slope` | the slope from (0.25, 0.30) to (0, 0.90) | target (0.125, 0.60) |
| `test_aimed_stream_lands_near_target` | 86.6 cm, 20 cm in front of the lip, 1.9 L/min through 3 mm | caught, within 2 cm of the target |
| `test_coarse_search_finds_same_angle_as_fine` | 3 users, search with 0.005 s and with 0.0005 s | the same angle |
| `test_formula_hits_target_by_hand` | 2 m/s, target 0.30 m ahead, 0.20 m below | −15.20 degrees, in reach; the stream passes within 1 mm of the target |
| `test_out_of_reach_uses_45_degrees` | 0.4 L/min through 7 mm (0.17 m/s), target 0.30 m away | out of reach, 45 degrees |
| `test_formula_agrees_with_search` | 150 users (30 on each of 5 profiles) | where the flat shot lands on the target, the search agrees with it or with the lob within 1 degree; prints 93 out of reach, 21 blocked, 36 clear |
| `test_hybrid_uses_search_only_where_formula_fails` | 30 users on the bowl | formula users' peak streams are caught; every other angle equals the search's |
| `test_dribble_slices_share_one_angle` | peak 1.0 L/min at 12 degrees | 5 slices, all at 12 degrees, flows 1.0 × each fraction |

### `tests/test_step3.py`

| Test | What it checks | Known answer |
|---|---|---|
| `test_chromosome_has_one_bound_per_gene` | names and bounds in `config.py` | 7 genes, lower < upper for each |
| `test_decode_gives_profile_of_expected_length` | decoding the example design | 200 points; lip at (0.25, 0.30); ends on the wall at 0.90 m |
| `test_valid_design_passes_constraints` | the example design | no violations |
| `test_too_high_lip_fails` | lip at 500 mm | one violation, about `lip_height_mm` |
| `test_design_sticking_out_too_far_fails` | [140, 350, 700, 1, 1, 1, 1] | two violations: lip projection outside its bounds, and sticks out 350 mm |
| `test_lip_projection_bound_within_size_cap` | the bounds in `config.py` | upper bound 300 ≤ cap 300 |
| `test_inner_wall_never_sticks_out_past_lip` | the same genes; then 200 Latin hypercube designs (seed 11) | furthest point exactly 350 mm (the spline alone reaches about 367 mm); no profile further out than its lip |
| `test_profile_that_crosses_itself_is_found` | a hand-made X-shaped profile; the example design | True; False |
| `test_drainage_problems_are_found` | a hand-made profile with a pocket and a flat piece | 1 not rising, 1 too flat; the example design has none |
| `test_latin_hypercube_values_inside_bounds` | 50 LHS designs | every gene inside its bounds |
| `test_latin_hypercube_puts_one_design_in_each_slice` | 20 LHS designs | each of the 20 slices of every gene holds exactly 1 design |
| `test_same_seed_gives_same_designs` | 15 valid designs with seed 3, twice | identical designs and number checked |
| `test_sampled_designs_are_valid` | 15 valid designs | every one passes `check_constraints` |

### `make_dataset.py`

#### `read_saved_rows(path)`
- **Does:** reads the rows an earlier run saved (an empty table if there is no file).
- **Why:** to know which designs to skip.
- **Maths:** reads with `float_precision="round_trip"`, so every number comes
  back exactly as written. The default reader can be wrong in the last digit
  (about 10⁻¹⁷).

#### `check_saved_rows_match(saved_rows, designs)`
- **Does:** compares each saved design's genes with the regenerated design of
  the same id, and stops the program if any differ by more than 10⁻⁹.
- **Why:** if `config.py` changed between runs, the same id would mean a
  different design, and the file would silently mix two datasets.
- **Check:** changing one saved lip height by 1 mm makes the next run stop with
  "Saved design 3 has different genes from this run".

#### `append_row(path, values)`
- **Does:** adds one line to the CSV file and closes it straight away.
- **Why:** closing the file puts the row safely on disk, so stopping the
  program loses at most the design being scored.
- **Maths:** `str(float(x))` writes the shortest text that reads back as
  exactly the same number.

#### `main(number_to_score)`
- **Does:** makes the designs and the crowd, skips saved designs, scores the
  rest up to `number_to_score`, and prints progress every 50 designs.
- **Check:** `python make_dataset.py 50` run twice: the second run says
  "50 designs already saved" and scores 0.

### `make_final_figures.py`

#### `peak_streams(profile_x_m, profile_z_m, crowd)`
- **Does:** for each user, stands, aims and adds the aim error exactly as
  `evaluate_design()` does, then simulates the peak-flow stream only.
- **Output:** stream dictionaries for `run_step1.plot_streams()`.

#### `count_results(streams)`
- **Does:** counts streams caught at or below 30 degrees, caught above, and
  missed.

#### `make_profiles_figure()` and `make_convergence_figure()`
- **Does:** draw and save `outputs/final_profiles.png` and
  `outputs/ga_convergence.png`. The second trains the forests on the full
  dataset and runs GA seed 1 with a record per generation (about 1.5
  minutes); it prints from which generation each best value is within 0.001
  of its end value.
- **Check:** look at both figures: the convergence lines should flatten
  well before generation 200.

### `make_diagrams.py`

#### `draw_box()`, `draw_tag()`, `draw_arrow()`, `draw_region()`, `new_canvas()`
- **Does:** small drawing helpers: a rounded box with a bold title and body
  text; a small "ML" or "EC" label; an arrow with an optional label on a
  white background; a dashed background region with a label; a blank figure
  whose units are the drawing's own (equal scales, so boxes keep their
  shape).

#### `make_holistic_diagram()` and `make_modular_diagram()`
- **Does:** place the boxes and arrows by hand (positions in canvas units)
  and save each diagram at 300 dpi.
- **Check:** look at both diagrams after any change of text: a longer label
  can cross a box edge.

### `make_paper_figures.py`

#### `figure_designs()`
- **Does:** gives the four designs as (name, x, z): the bowl, the crowd
  Cornucopia, and rows 1 and 2 of `outputs/step5_verified.csv` decoded.

#### `extruded_surface(profile_x_m, profile_z_m)`
- **Does:** repeats the side profile at 5 positions across a 400 mm width,
  giving the three grids a 3D surface plot needs.
- **Check:** every row of the x and z grids is one profile point repeated;
  the y grid runs from −0.2 to 0.2 m.

#### `setup_3d_axes(axes, title)` and `draw_profile_edges(axes, ...)`
- **Does:** the same limits, view (elevation 35, azimuth −55 degrees),
  ticks and labels on every panel; the profile drawn as a dark line on both
  side edges.

#### `band_mean_angles(profile_z_m, hit_heights_m, angles_deg, volumes)`
- **Does:** splits the profile's height into 20 mm bands and, for each band,
  works out the mean impact angle of the caught streams that hit there,
  weighted by volume: sum(volume × angle) / sum(volume). Bands with no hits
  get "nan" (drawn grey).
- **Check by hand:** two streams in one band, 20 degrees with volume 0.2 and
  40 degrees with volume 0.6: (0.2 × 20 + 0.6 × 40) / 0.8 = 35 degrees.

#### `angle_band_shares(angles_deg, volumes)`
- **Does:** the share of the caught volume in each 10 degree band from 0 to
  90, and the share at or below 30 degrees. An angle that counts as "at or
  below 30" for display (0.1 degree tolerance) goes in the 20 to 30 band, so
  the bars and the percentage agree.
- **Check:** the shares add up to 1; the green bars add up to the printed
  percentage.

#### `make_renders()`, `make_angle_maps()`, `make_histograms()`, `main()`
- **Does:** draw and save the three figures. `main()` scores the four designs
  once on the 1000 new users and passes the results to both angle figures.
- **Check:** the printed scores must match the Step 5 table.

### `src/mesh.py`

#### `rounded_section(depth_m, half_width_m, corner_radius_m, points_per_part)`
- **Does:** the outline of one cross-section in its own flat frame: a
  rectangle from the back (0) to the front (depth) and across the width,
  with the two front corners rounded. 5 parts (left side, left corner,
  front, right corner, right side) of `points_per_part` points, plus the
  back right corner. The radius shrinks if the section is shallower.
- **Check by hand:** depth 0.1, half width 0.2, radius 0.05, 2 points per
  part: the first point is (0, −0.2), the third is the corner start
  (0.05, −0.2), the fifth is the front (0.1, −0.15), the last (0, 0.2).

#### `back_normals(profile_x_m, profile_z_m)`
- **Does:** the profile's direction turned by 90 degrees, at every point,
  turned the way that points away from the user (whose streams come from
  the front and above).
- **Check by hand:** a vertical profile going up gives (−1, 0), towards the
  wall. A slope going down towards the wall, like the Cornucopia, gives a
  normal pointing down, under the slope.

#### `profile_solid(profile_x_m, profile_z_m, width_m, corner_radius_m, points_per_part, plate_thickness_m)`
- **Does:** places one rounded section at every profile point, along the
  back normal. Depth: the distance to the wall along the normal if it points
  within 60 degrees of straight at the wall, otherwise the plate thickness;
  never less than 1 mm. Joins neighbouring sections with two triangles per
  gap, closes the ends with fans of triangles, and flips every triangle if
  the volume comes out negative, so all normals point outwards.
- **Check by hand:** a vertical profile 0.1 m from the wall, 0.8 m tall,
  0.4 m wide, corner radius 0.05 m: volume (0.1 × 0.4 − 2 × (0.05² −
  π × 0.05² / 4)) × 0.8 = 0.03114 m³.

#### `signed_volume_m3(vertices_m, faces)`
- **Does:** adds up the signed volumes of the small cones from the origin to
  each triangle. Positive when the normals point outwards.
- **Check:** a unit cube with outward normals gives 1.

#### `face_normals(vertices_m, faces)`
- **Does:** unit normal and area of each triangle (zero normal for a
  triangle with no area).

#### `save_stl(vertices_m, faces, path)` and `save_profile_csv(profile_x_m, profile_z_m, path)`
- **Does:** writes the solid as a binary STL in mm, leaving out triangles
  with no area; writes the profile as `x_mm,z_mm` rows.
- **Check:** open the CSV: the first GA design 1 row is about 109.3, 158.3
  (the lip).

### `make_3d_models.py`

#### `view_direction()`, `shaded_colours(normals)`, `visible_triangles(vertices_m, faces)`
- **Does:** the direction to the viewer for the fixed view (elevation 35,
  azimuth −55 degrees); a colour per triangle from an even light (0.42), a
  diffuse light (0.55 × the cosine to the light) and a soft highlight; only
  the triangles facing the viewer are drawn, so the drawing order stays
  right.

#### `draw_room(axes)`, `setup_scene(axes, title)`, `size_note(...)`, `main()`
- **Does:** the back wall and floor; the same limits, equal scale and view
  on every panel with no axes; a line of sizes under each panel. `main()`
  builds each solid, saves its STL and CSV, and draws the figure.
- **Check:** the printed volumes: Cornucopia 4.87 L, GA design 1 28.9 L,
  GA design 2 32.61 L.

### `tests/test_mesh.py`

| Test | Input | Expected |
|---|---|---|
| `test_solid_is_closed_and_consistently_wound` | a vertical profile, a slope, a profile that meets the wall | every edge used once each way |
| `test_straight_profile_volume` | vertical profile, 200 points per part | volume within 0.1% of the hand value |
| `test_straight_profile_reaches_the_wall` | vertical profile 0.1 m out | x runs from 0 to 0.1 |
| `test_slope_is_a_plate_below_the_surface` | slope from (0.35, 0.6) to (0, 0.4) | volume of a 30 mm plate within 2%; no point above the slope |
| `test_front_follows_the_profile` | the slope | every profile point is a vertex |
| `test_stl_and_csv_files` | a profile that meets the wall | STL watertight after merging points, top at 1000 mm; CSV gives the profile back in mm |

### `score_baselines.py`

#### `baseline_profiles()`
- **Does:** gives the two baselines as (name, x, z): the baseline bowl and the
  Cornucopia traced for the crowd.

#### `score_baselines(crowd)`
- **Does:** scores both baselines on a crowd with the real simulator.
- **Inputs:** a crowd from `make_population()`. **Output:** one dictionary per
  baseline with its name, both scores and the time in seconds.

#### `main()`
- **Does:** scores both on the dataset's crowd (300 users, seed 42) and
  prints the scores.
- **Check:** bowl 0.4737 and 0.4460; Cornucopia 0.0163 and 0.6513.

### `check_aiming.py`

#### `check_profiles()`
- **Does:** gives the 5 profiles of the check: the bowl, the crowd
  Cornucopia and 3 random valid designs (seed 1).
- **Inputs:** none. **Output:** a list of (name, x, z), in metres.

#### `main()`
- **Does:** for the first 30 crowd users on each profile, sorts each user
  into out of reach, blocked (formula stream not caught) or clear. Prints
  the out-of-reach share, and the largest distance between an in-reach
  formula stream (in free flight) and the target: the check of the formula.
  Users whose angle was clipped to −60 or +60 degrees are counted apart and
  left out of that check, because a clipped angle cannot hit the target.
  For information only, it prints how many clear users land within 2 cm of
  the target and how many agree with the search within 1 degree. There is
  no pass/fail line (the landing gate was retired, D22).
- **Check:** with the old crowd ranges it prints 93, 0 and 57 (62.0% out of
  reach), free flight 0.81 mm, landing 36 of 57, agreement 34 of 57. By hand:
  the free-flight distance should be about the stream's point spacing or
  less (about 1 mm at 2 m/s and 0.0005 s steps).

### `check_crowd_size.py`

#### `main()`
- **Does:** scores the same 20 designs on both crowds, prints one row per
  design, then for each score: the mean and largest difference, the spread
  between designs, their ratio, and the Spearman rank correlation.
- **Why:** to show, with numbers, that the smaller crowd is good enough.
- **Maths:**
  - Spread between designs = standard deviation of the 1000-user scores.
    If the differences are much smaller than this, the small crowd can still
    tell designs apart.
  - Spearman rank correlation: put the designs in order by each crowd's
    score, and correlate the two orders. 1 means exactly the same order.
- **Check by hand:** design 11 has splash 0.0834 on 300 users and 0.0786 on
  1000 users: a difference of **0.0048**, the largest of the 20. 0.0048 ÷ 0.0245
  = **0.196** (the script prints 0.194, from the unrounded numbers).

`src/ga.py` and `src/surrogate.py` have no functions yet.

---

## 5. Assumptions and TODO values

### The chromosome (GA genes)

A design is 7 real numbers. Their order is `config.GENE_NAMES`.

| # | Gene | What it changes in the shape | Range | Source |
|---|---|---|---|---|
| 0 | `lip_height_mm` | height of the front rim above the floor; raises or lowers the bottom of the urinal | 140 to 430 mm | paper (accessibility range) |
| 1 | `lip_projection_mm` | how far the front rim sticks out from the wall; the depth of the urinal, and the scale for genes 3 to 6 | 100 to 300 mm | **TODO** placeholder; the top end is the 300 mm size cap |
| 2 | `top_height_mm` | height where the urinal meets the wall; a taller top catches fast streams | 700 to 1300 mm | **TODO** placeholder |
| 3 to 6 | `wall_offset_1` to `wall_offset_4` | distance of the inner wall from the back wall at 4 evenly spaced heights between the lip and the top, as a fraction of the lip projection; sets the curve of the surface | 0 to 1 | our choice (by definition of a fraction) |

### Values from the paper (sourced)

| Value | Used for | Source |
|---|---|---|
| Critical angle 30 degrees | caught "splash-free" if angle ≤ 30 | paper |
| Inseam heights 79.6 / 86.6 / 93.3 cm | stream start heights (5th / 50th / 95th percentile) | paper; the paper used inseam height as the user height cases |
| Flow rates 0.4 / 0.7 / 1.9 L/min | stream speed | paper |
| Lip height range 140 to 430 mm | limit for urinal lips | paper (430 mm is the accessibility limit) |
| Stream leaves horizontally (aim 0) | stream direction | paper's model z = k r² |
| Splash about 0.05 at 30 degrees | placeholder splash curve | paper: "reduced by about 95%" at 30 degrees |
| Cornucopia design height = 86.6 cm | Cornucopia source point | paper's median height; using it as the single design point is our choice |

### Values from other sources, and our choices

| Value | Used for | Source or reason |
|---|---|---|
| `OUTLET_DIAMETER_RANGE_MM` = (2.0, 10.5) | the physiological range of outlet sizes | Wheeler et al. 2012, PLoS ONE, doi 10.1371/journal.pone.0047133: orifice circumferences 6 to 33 mm, ÷ π |
| `URETHRA_OUTLET_DIAMETERS_MM` = [3, 5, 7] | sensitivity cases, run one at a time | our choice, inside the sourced range (checked by a test) |
| `SPLASH_FREE_TOLERANCE_DEG` = 0.1 | labelling hits splash-free in tables and plots only | numerical: covers the Euler step error (about 0.01 degrees) with a margin |
| `INSEAM_HEIGHT_MEAN_CM` = 86.6, `INSEAM_HEIGHT_SD_CM` = 4.16 | the crowd's inseam heights | paper's percentiles; the normal shape is our choice; sd = (93.3 − 79.6) / (2 × 1.645) |
| `SENSITIVITY_WIDE_PEAK_FLOW_RANGE_L_PER_MIN` = (0.4, 1.9), `SENSITIVITY_WIDE_OUTLET_DIAMETER_RANGE_MM` = (3.0, 7.0) | the old crowd ranges, kept as a sensitivity case (not used yet) | our choice (D23) |
| `POPULATION_SIZE` = 1000, `POPULATION_SEED` = 42 | size of the crowd, and its fixed seed | numerical choice; any fixed seed works, it only has to be the same for every design |
| `DATASET_SIZE` = 2000 | number of random designs scored for the ML training data | numerical: a starting size |
| `DATASET_CROWD_SIZE` = 300 | crowd size for the dataset (the first 300 users of the seed-42 crowd) | numerical, to save time; checked by `check_crowd_size.py` |
| `DATASET_DESIGN_SEED` = 1, `CROWD_CHECK_SEED` = 7, `CROWD_CHECK_DESIGNS` = 20 | seeds and size for random designs | numerical choice |
| `CORNUCOPIA_CROWD_START_DISTANCE_CM` = 20 | the crowd Cornucopia's design point, in front of its lip | our choice: the median of the standing distance range (10 + 30) / 2 |
| `CORNUCOPIA_CROWD_START_DROP_CM` = 24 | the crowd Cornucopia's lip drop below its source | our choice: 6 × 20 / 5, so the curve keeps the Step 1 shape; inherits the Step 1 TODO |
| `CORNUCOPIA_LIP_DISTANCE_CM` = 35 | how far both Cornucopias' lips stick out | our choice: the Step 1 value, 40 − 5 |
| `AIM_MIN_DEG` = −60, `AIM_MAX_DEG` = 60 | the launch angles a user may choose; the formula's angle is clipped to them | our choice: wide enough for fast streams aimed down and slow streams aimed up |
| `AIM_OUT_OF_REACH_DEG` = 45 | the angle used when the target is out of reach | physics: the longest throw on level ground (not exactly the longest towards a lower target) |
| `AIM_SEARCH_STEP_DEG` = 1 | gap between angles tried | numerical: small next to the 5 degree aim error |
| `AIM_SEARCH_TIME_STEP_S` = 0.005 | time step of the aim search's streams only | numerical: 10 times faster; a straight piece stays within 0.03 mm of the curve; checked by a test |
| `SURROGATE_SCORE_NAMES` | the two scores the surrogate predicts | our choice: one random forest each (D24) |
| `SURROGATE_NUMBER_OF_TREES` = 300 | trees per random forest | numerical: a starting size, to be checked on the full dataset |
| `SURROGATE_FOLDS` = 5, `SURROGATE_SEED` = 0 | cross-validation folds, and the seed of the split and forests | numerical: a common choice; any fixed seed works |
| `SURROGATE_MIN_R2` = 0.7 | the surrogate gate in `run_step5.py` | our choice (D27) |
| `GA_POPULATION_SIZE` = 100, `GA_GENERATIONS` = 200, `GA_SEEDS` = 1 to 5 | NSGA-II size, length and repeats | numerical: common starting values; whether the front settles is to be tested |
| `GA_CROSSOVER_PROBABILITY` = 0.9, `GA_CROSSOVER_ETA` = 15 | SBX crossover | the usual NSGA-II values (Deb et al. 2002; pymoo's defaults) |
| `GA_MUTATION_ETA` = 20, `GA_MUTATION_PROBABILITY_PER_GENE` = 1/7 | polynomial mutation | the usual values: about one gene changed per child |
| `GA_DESIGNS_TO_VERIFY` = 10 | designs from the front checked with the simulator | our choice: about 4 minutes on 1000 users |
| `VERIFY_CROWD_SIZE` = 1000, `VERIFY_CROWD_SEED` = 2027 | the new crowd for the check | numerical: a seed different from 42, so all users are new (D28) |

### Values NOT sourced yet (TODO placeholders)

| Value | Placeholder | Why this number | Source |
|---|---|---|---|
| `DESIGN_SOURCE_DISTANCE_CM` | 40 | only so the code runs; Step 1's users and the Cornucopia's design point, measured from the wall | not sourced yet (the paper does not state it) |
| `STANDING_DISTANCE_RANGE_CM` | 10 to 30 (uniform), from the urinal's front edge | 30 to 50 cm from the front made almost every stream fall short (Step 3f); no published source found | not sourced yet; sensitivity to be tested |
| `PEAK_FLOW_RANGE_L_PER_MIN` | 0.7 to 1.9 (uniform) | the paper's medium and high flow rates; low flow is covered by the dribble slices; 0.4 to 1.9 made jets too slow (D23) | not sourced yet |
| `POPULATION_OUTLET_DIAMETER_RANGE_MM` | 3 to 5 (uniform) | inside Wheeler et al. 2012 (checked by a test); 3 to 7 made jets too slow (D23); the uniform spread is not sourced | not sourced yet |
| `AIM_ERROR_SD_DEG` | 5 | only so the code runs | not sourced yet |
| `DRIBBLE_FLOW_FRACTIONS` | 1.0, 0.75, 0.5, 0.25, 0.1 of peak | an example of flow falling to a dribble | not sourced yet (needs a flow-time curve) |
| `DRIBBLE_VOLUME_SHARES` | 0.2 each | equal shares assume nothing about how long each slice lasts | not sourced yet |
| `LIP_PROJECTION_RANGE_MM` | 100 to 300 | the top end equals the size cap `MAX_PROTRUSION_MM`, so no design is wasted | not sourced yet |
| `TOP_HEIGHT_RANGE_MM` | 700 to 1300 | always above the lip, and above most stream start heights (0.74 to 0.99 m) | not sourced yet |
| `MAX_PROTRUSION_MM` | 300 | the practical size cap: how far the urinal may reach into the room | not sourced yet |
| `AIM_TARGET_FRACTION` | 0.5 | "the middle of the inner wall": halfway along the surface from the lip | not sourced yet (how men aim) |
| `MIN_DRAIN_SLOPE_DEG` | 5 | only so the code runs | not sourced yet (a plumbing standard or urinal design guide) |
| `BASELINE_LIP_HEIGHT_MM` | 430 | the paper's upper limit, as a stand-in | not sourced yet for a real bowl |
| `BASELINE_BOWL_DEPTH_MM` | 350 | only so the code runs | not sourced yet |
| `BASELINE_BOWL_HEIGHT_MM` | 600 | only so the code runs | not sourced yet |
| `CORNUCOPIA_START_DISTANCE_CM` | 5 | gives a curve that fits within 40 cm | not sourced yet (the paper does not state it) |
| `CORNUCOPIA_START_DROP_CM` | 6 | same reason; it puts the lip at 80.6 cm, so the 5th percentile (79.6 cm) always misses. That is a placeholder effect, not the paper's design | not sourced yet |
| `splash_model.relative_splash` | Fig. 2 band centre, digitised by hand (since Stage A; was sin^4.32) | the paper's Fig. 2, read off by hand (D30) | band edges tested in Stage C |

### Modelling assumptions

- **2D side view only.** Sideways aim is ignored. The paper also works with a
  2D projection.
- **No air resistance; the stream stays one piece.** In reality it breaks into
  drops (the paper mentions drops of 4.4 to 7.2 mm).
- **Exit speed = flow / outlet area.** This assumes a round outlet with even
  speed across it.
- **The stream starts at inseam height.** In Step 1 it leaves horizontally,
  as in the paper. In the crowd (since Step 3l) each user aims his peak flow
  at the middle of the inner wall, plus his aim error, and cannot re-aim the
  dribble: every slice leaves at the same angle.
- **Every user voids the same volume.** So each dribble slice's volume share
  acts directly as its weight in the scores.
- **The outlet keeps its size as the flow falls.** So a dribble slice at 10%
  of the peak flow leaves at 10% of the peak speed.
- **Users stand relative to the urinal's front edge.** Each crowd user's
  standing distance is measured from the profile's furthest point from the
  wall, so a deeper urinal moves the users back with it.
- **The drain is at the lip end.** Liquid on the surface runs down to the
  lowest point of the profile, its lip end, where a drain or trough is
  assumed to sit.
- **Cornucopia sign: minus 30 degrees.** The paper writes ±. We chose minus so
  the stream reaches the open side. Still to confirm.
- **Smooth profile = cubic spline of distance as a function of height.** This
  cannot describe a shape that folds back over itself. The Cornucopia is
  traced directly instead.
- **Numerical settings:** time step 0.0005 s, Euler step 0.5 mm, 200 profile
  samples. They were chosen to be small. They have not yet been checked by
  halving them and comparing results (TODO). The Euler step's error is known
  to be small: the Cornucopia angles are within 0.01 degrees of 30.

---

## 6. How to run and check everything

From the project folder:

```
pip install -r requirements.txt
python -m tests.test_simulator
python run_step1.py
```

**Correct test output:** eleven `PASS` lines, then `11 of 11 tests passed`. Any
`FAIL` means something is broken; the script then exits with code 1.

The Step 2 tests run the same way:

```
python -m tests.test_step2
```

**Correct output:** twelve `PASS` lines, then `12 of 12 tests passed` (about 5 seconds).

The Step 3 tests:

```
python -m tests.test_step3
```

**Correct output:** thirteen `PASS` lines, then `13 of 13 tests passed`.

The aiming tests:

```
python -m tests.test_aiming
```

**Correct output:** eight `PASS` lines (the formula test also prints
`150 users: 34 out of reach, 28 blocked before the target, 88 clear`), then
`8 of 8 tests passed`.

The Step 4 tests (a few seconds):

```
python -m tests.test_surrogate
```

**Correct output:** five `PASS` lines, then `5 of 5 tests passed`.

The Step 5 tests (about a minute):

```
python -m tests.test_ga
```

**Correct output:** nine `PASS` lines, then `9 of 9 tests passed`.

The 3D model tests (seconds):

```
python -m tests.test_mesh
```

**Correct output:** six `PASS` lines, then `6 of 6 tests passed`.

The splash curve tests (seconds):

```
python -m tests.test_splash_model
```

**Correct output:** six `PASS` lines, then `6 of 6 tests passed`.

Stage A, the paper's splash curve and the rescore (after `run_step5.py`;
about 8 minutes):

```
python rescore_paper_splash.py
```

**Correct output:** a PRE-RUN CHECK list; two `CHECK ... OK` lines; the
table, in which GA designs 1 and 2 beat both baselines under both curves;
"Saved outputs\stageA_rescore.csv".

Make the training dataset. For a first check, score only the first 50 designs
(about 7 minutes, including about 1 minute to make the designs):

```
python make_dataset.py 50
```

The full run, `python make_dataset.py`, takes about 4.3 hours (measured in Step 3p). It can be stopped
with Ctrl+C at any time and started again with the same command; it carries
on from where it stopped.

Check the aiming formula against the search (a few seconds):

```
python check_aiming.py
```

**Correct output:** 150 users: 34 out of reach (22.7%), 0 blocked, 116
clear; 2 angles clipped; free flight 0.98 mm; for information, 88 of 116
land within 2 cm and 88 of 116 agree with the search. No PASS or FAIL line.

Cross-validate the surrogate on the rows saved so far (it can run while
`make_dataset.py` is still going; about 10 s):

```
python run_step4.py
```

**Correct output:** the number of rows, then for each score its R² and mean
absolute error; it saves `outputs/step4_predicted_vs_true.png`.

Score both baselines on the dataset's crowd (about a minute):

```
python score_baselines.py
```

**Correct output:** bowl 0.4737 and 0.4460; Cornucopia 0.0163 and 0.6513.

Optimise and check (only after the full dataset; about 15 minutes):

```
python run_step5.py
```

**Correct output:** both R² values and "Surrogate gate passed" (or "SURROGATE
GATE FAILED" with the reason, and nothing more); the front size for each
seed; the baselines and a table of predicted against real scores on 1000
new users; how many designs beat each baseline on both scores. It saves
`outputs/step5_pareto.png` and `outputs/step5_verified.csv`. With an
unfinished dataset it only says how many designs it holds.

Draw the overview diagrams (seconds):

```
python make_diagrams.py
```

**Correct output:** two "Saved" lines.

Make the realistic render, STL models and profile CSVs (after
`run_step5.py`; seconds):

```
python make_3d_models.py
```

**Correct output:** one line per design (Cornucopia 4.87 L, GA design 1
28.9 L, GA design 2 32.61 L) and "Saved outputs\fig_3d_realistic.png".

Draw the paper-style figures (after `run_step5.py`; about 3 minutes):

```
python make_paper_figures.py
```

**Correct output:** three "Saved" lines; the four designs' scores as in the
Step 5 table; caught volume at or below 30 degrees: bowl 0.0%, Cornucopia
62.0%, GA design 1 92.8%, GA design 2 91.2%.

Draw the final figures (after `run_step5.py`; about 2 minutes):

```
python make_final_figures.py
```

**Correct output:** two "Saved" lines, and for seed 1: splash 0.0404 →
0.0194 (within 0.001 from generation 62), miss 0.3788 → 0.3712 (from
generation 12).

Check the crowd size (about 13 minutes):

```
python check_crowd_size.py
```

**Correct output:** a 20-row table, then for `splash_fraction` a largest
difference of 0.0052 and a rank correlation of 0.9985, and for
`miss_fraction` 0.0057 and 0.9902. The numbers must be the same on every run
(fixed seeds); only the time changes.

**Correct output:** the placeholder warning, then
`2001 checked, 1 rejected by the constraints`, `Crowd: 300 users (seed 42)`,
the number already saved, a progress line every 50 designs, and
`Done: ...`.

Then run Step 2 (about 2.5 minutes):

```
python run_step2.py
```

**Correct `run_step2.py` output:**
1. A warning listing 15 placeholder values and the placeholder splash model.
2. `Crowd: 1000 users (seed 42), 5 dribble slices each`.
3. A table with 2 rows. With the current placeholders: the bowl has
   splash_fraction 0.2927 and miss_fraction 0.6670, with 1665 streams caught;
   the Cornucopia has 0.0135 and 0.8056, with 972 caught. The `seconds` column
   depends on the computer.
4. `Saved plot to outputs\step2_scores.png`.

The scores must be exactly the same on every run, because the seed is fixed.
Only the times change. In the plot, the bowl's bars all sit right of the
30 degree line; the Cornucopia has 972 hits, 414 of them at 30 degrees or less.

**Correct `run_step1.py` output:**
1. A warning listing 15 placeholder values and the placeholder splash model.
2. Six tables (bowl and Cornucopia, for 3, 5 and 7 mm), each with 9 rows.
3. Bowl tables: every caught angle well above 30 (about 59 to 89 degrees),
   and `splash_free` is "no" on every caught row.
4. Cornucopia tables: rows for the 50th percentile that are caught show 30.0,
   with `splash_free` "yes" and `rel_splash` 0.05 (5 such rows in total).
5. `Saved plot to outputs\step1_compare.png`.

In the plot, the left column (bowl) has only red and grey streams. The right
column (Cornucopia) has a green stream wherever a 50th percentile stream lands.

---

## 7. Likely viva questions

### Big picture
- **Q: What is the project trying to do?**
  A: Find urinal shapes that meet the stream at 30 degrees or less, so there
  is very little splash. A simulator scores a shape; later a GA searches for
  shapes and an ML model speeds this up.
- **Q: Why 30 degrees?**
  A: The paper measured that splash nearly stops at or below 30 degrees.
- **Q: Why 2D?**
  A: The stream mostly moves in one vertical plane, and the paper also uses a
  2D projection. It keeps the problem simple and fast enough for a GA.

### Users and stream
- **Q: Why inseam height?**
  A: The paper used inseam height as the user height cases. The stream starts
  at about crotch height.
- **Q: How do you get the speed?**
  A: Speed = volume flow ÷ outlet area. For example, 0.7 L/min through 5 mm
  gives 0.594 m/s.
- **Q: How does your stream relate to the paper's z = k r²?**
  A: A horizontal projectile drops ½ g t², and t = r / v. So the drop is
  (g / 2v²) r², which means k = g / (2v²).
- **Q: What does the simulation ignore?**
  A: Air drag, the stream breaking into drops, and sideways aim.
- **Q: How do users aim?**
  A: For each design, each user launches his peak flow at the angle that
  passes exactly through the middle of the inner wall, from the projectile
  formula (the flatter of its two answers). If the stream is too slow to get
  there, or that stream is not caught, he uses a search over angles instead
  and keeps the one landing closest to the target. His random aim error is
  added. The dribble leaves at the same
  angle but slower, because a man cannot re-aim it, so the dribble falls short.
- **Q: Why does Step 1 not aim?**
  A: Step 1 checks the simulator against the paper, which uses horizontal
  streams. Keeping that check unchanged shows the simulator still matches.

### Geometry
- **Q: Why control points?**
  A: A short list of numbers fully describes a shape. That list is the GA's
  chromosome.
- **Q: Why a spline?**
  A: Straight segments make corners, and the angle at a corner is not
  meaningful. A spline is smooth and still passes through every control point.
- **Q: How is the Cornucopia built?**
  A: At every point, we work out which parabola passes through it (k = z/r²)
  and that parabola's direction (atan 2z/r). We then point the wall 30
  degrees shallower, and take a small Euler step. Repeating this traces the
  wall.
- **Q: Why minus 30 rather than plus?**
  A: With minus, the wall is shallower than the stream, so the stream lands on
  it from the open side. With plus, the stream would have to come through the
  solid. The paper writes ± and we still need to confirm its choice.
- **Q: What is an Euler step and what is its error?**
  A: Follow the current slope for a short distance. The error shrinks as the
  step gets smaller. With 0.5 mm steps, the angle error is under 0.01 degrees.

### Simulator
- **Q: How do you find the hit?**
  A: The stream is a chain of short straight pieces. For each piece, in order,
  we solve the line-crossing equations against every surface. The first
  crossing wins.
- **Q: How is the angle measured?**
  A: From the dot product of the stream direction and the surface direction.
  We take the absolute value, so the answer is between 0 and 90.
- **Q: What counts as a miss?**
  A: Hitting the front face, the floor, or the wall above or below the urinal.
- **Q: How did you make the simulator faster without changing its answers?**
  A: A cheap box test skips pairs of pieces that are too far apart to cross.
  Only the few remaining pairs get the exact test, using the same rule as
  before. On 576 streams the old and new versions gave identical results, and
  a test checks this against a brute-force search. It is about 100 times faster.

### Results
- **Q: What did Step 1 show?**
  A: The bowl is always hit at about 59 to 89 degrees, so it always splashes.
  The Cornucopia gives 30.0 degrees for its design height, so the simulator
  reproduces the paper's design rule.
- **Q: Why is there a 0.1 degree tolerance?**
  A: The Cornucopia's angles come out at about 30.006 degrees, a tiny Euler-step
  error. Without a tolerance, a design that is exactly 30 degrees in theory
  would be labelled "not splash-free". The tolerance is only for labels in
  tables and plots. The simulator still uses a strict 30 degrees.
- **Q: Isn't a tolerance cheating?**
  A: No. It is ten times larger than the measured error (0.01 degrees), but
  much smaller than any real difference between designs. The bowl's best angle
  is 58.9 degrees. The GA will use the strict value.
- **Q: How sensitive are the results?**
  A: Very sensitive to the outlet diameter. Going from 3 to 7 mm changes k by
  about 30 times, and changes which streams are caught.
- **Q: Where does the outlet diameter come from?**
  A: Wheeler et al. 2012 (PLoS ONE) tested orifice circumferences of 6 to 33 mm
  to reflect the physiological range. That is about 2 to 10.5 mm in diameter.
  We run 3, 5 and 7 mm as sensitivity cases inside that range, because the
  true value varies from person to person.
- **Q: Why does the 5th percentile user miss the Cornucopia?**
  A: Their stream starts below the placeholder lip, so it cannot get in. This
  is caused by our placeholder start point, not by the paper's design.

### The crowd and the scores (Step 2)
- **Q: Why a random crowd and not just the paper's 3 heights?**
  A: A real urinal is used by many different people. The crowd mixes heights,
  standing distances, flows, outlet sizes and aim, so a shape cannot be tuned
  to a single user.
- **Q: How did you get the inseam standard deviation?**
  A: In a normal distribution, the 5th and 95th percentiles are 1.645
  standard deviations from the mean. So sd = (93.3 − 79.6) / (2 × 1.645) = 4.16 cm.
- **Q: Why a fixed seed?**
  A: So every design meets exactly the same crowd. A better score then comes
  from a better shape, not from an easier crowd. It also makes every run
  repeatable, which a test checks.
- **Q: Why split each void into dribble slices?**
  A: Flow is not constant: it falls off to a dribble at the end. The weak
  dribble is slow and falls short easily. A design that only catches the peak
  flow would still wet the floor.
- **Q: Why divide splash by the total volume, not the caught volume?**
  A: Otherwise a design could lower its splash score by missing the hard
  streams. A missed stream counts as a miss instead.
- **Q: Why is standing distance measured from the front of the urinal?**
  A: Real users stand relative to the urinal's front edge, not the wall
  behind it. Measured from the wall, a deeper urinal would bring users closer
  to its lip, and could even put them inside it, which would make deep
  designs look better for the wrong reason.
- **Q: The Cornucopia has much lower splash than the bowl. Is it better?**
  A: Not simply. In Step 2d it missed 55% of the volume against the bowl's
  24%, and a miss adds no splash. That is why we keep both scores, and the GA must weigh
  them together. With placeholder values, neither result is final.
- **Q: How long does one design take to score?**
  A: About 7.8 s on 300 users with the hybrid aim (formula first, search
  only where it fails). With the search for every user it was 15.5 s. A GA
  testing thousands of designs would still take many hours, which is why we
  plan an ML surrogate.

### Chromosome and constraints (Step 3)
- **Q: Why a real-coded GA and not binary?**
  A: The genes are lengths and heights, which are naturally real numbers.
  Real-coded crossover and mutation work on them directly, with no decoding
  of bit strings and no loss of precision.
- **Q: Why are the wall offsets fractions?**
  A: A fraction of the lip projection keeps the inner wall between the back
  wall and the lip, whatever the lip size. With offsets in mm, many random
  designs would have the wall sticking out past the lip.
- **Q: Can a design cross itself?**
  A: Not with our decoding: the profile is sampled at rising heights, so it
  can never fold back. We still check it, as a safety net, and the check is
  tested on a hand-made crossing profile.
- **Q: Can the inner wall stick out past the lip?**
  A: No. A spline can bulge past its control points, so `decode_chromosome()`
  pulls any point further out than the lip back to the lip's distance. The
  rule is built into the encoding, so no design has to be rejected for it.
  Before this, every invalid random design was rejected for a bulge.
- **Q: What is a Latin hypercube, and why use it?**
  A: Each gene's range is cut into N equal slices, and each of the N designs
  gets exactly one slice. So every part of every range is covered, which plain
  random sampling does not guarantee. Good coverage helps the ML helper
  predict well everywhere.
- **Q: Does throwing away invalid designs spoil the Latin hypercube?**
  A: No longer. The lip projection gene now stops at the 300 mm size cap, so
  only about 1 design in 2000 is rejected (for drainage). Every gene's range
  stays evenly covered.
- **Q: Why write each dataset row as soon as it is scored?**
  A: The full run takes about 4 hours. If it stops, every finished design is
  already on disk. The same seed makes the same designs again, so the next
  run skips the saved ones. A check stops the run if the saved genes no
  longer match, e.g. after a change to `config.py`.
- **Q: Why score the dataset on 300 users instead of 1000?**
  A: It is about 3 times faster. We checked 20 designs on both crowds: the
  designs come out in almost the same order (rank correlation 0.997 for
  splash, 0.9992 for misses). With the current placeholders the designs
  differ little, so the largest difference (0.0085 for misses) is almost half
  the spread between designs; we will check again once the standing
  distance is sourced.
- **Q: Penalty or repair?**
  A: Not decided yet. A penalty is simple but needs tuning; a repair keeps
  every scored design valid but needs a method per rule and can reduce
  variety. We will compare them when building the GA.

### Testing and honesty
- **Q: How do you know the simulator is right?**
  A: Tests with known answers: 90 degrees on a flat wall, 45 degrees on a 45
  degree slope, misses when aimed away, 30 degrees on the Cornucopia, and an
  exit speed checked by hand.
- **Q: Which numbers are not yet sourced?**
  A: Standing distance, bowl size, Cornucopia start point and the splash
  curve. They are marked TODO in `config.py` and printed on every run. The
  outlet diameter now has a sourced range (Wheeler et al. 2012).

### Later steps
- **Q: What will the GA optimise?**
  A: The control offsets. The aim is that all users' streams are caught, at
  angles of 30 degrees or less (low relative splash).
- **Q: Why an ML surrogate?**
  A: The GA runs the simulator thousands of times. A trained model can predict
  the result much faster, and the real simulator then checks the best designs.
