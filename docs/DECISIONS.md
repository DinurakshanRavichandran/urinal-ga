# Design decisions: urinal-ga

One entry per design choice. Each entry gives the option chosen, the
alternatives considered, the reason, and the evidence that supports it (or
"to be tested" if no experiment has checked it yet).

Rule: whenever a choice is made, add or update its entry here, in the same
commit as the code that makes it.

The process log in `docs/PROJECT_GUIDE.md` says *when* things were done; this
file says *why* each choice was made.

---

## D1. Model the stream as a projectile in 2D side view

- **Chosen:** the stream leaves the body horizontally at inseam height and
  follows projectile motion (no air drag), in a 2D side view.
- **Alternatives:** a 3D model with sideways aim; drag on the stream; a stream
  that breaks into drops.
- **Reason:** it is the paper's own model (parabolas z = k r² leaving
  horizontally), so our results can be compared with the paper. 2D is fast
  enough for a GA.
- **Evidence:** the hand-checked exit speed and trajectory in the guide; the
  Cornucopia test (D3) reproduces the paper's 30 degrees with this model.

## D2. Describe a profile as a smooth spline through control offsets

- **Chosen:** a cubic spline of "distance from the wall as a function of
  height" through a few control points, sampled at 200 points.
- **Alternatives:** straight lines between the control points; a Bézier curve;
  a free-form chain of many points.
- **Reason:** a few numbers describe the shape (a short GA chromosome), and a
  smooth curve has no corners where an impact angle would be meaningless.
  Because height always increases along the curve, it can never fold back
  over itself.
- **Evidence:** Step 1 first used straight lines, and some angles were
  measured at corners. With the spline, the flat-wall (about 90 degrees) and
  45-degree slope (45 ± 2 degrees) tests pass.

## D3. Cornucopia wall angle uses minus 30 degrees

- **Chosen:** wall slope = tan(atan(2z/r) − 30°).
- **Alternatives:** plus 30°. The paper writes ± and does not say which.
- **Reason:** with minus, the wall is shallower than the stream, so the stream
  lands on it from the open side. With plus, it would arrive through the solid.
- **Evidence:** streams from the design point hit at 30.0 degrees (test
  `test_cornucopia_hit_at_30_degrees_from_design_point`). The paper's own
  sign is **to be confirmed**.

## D4. Outlet diameter: sensitivity cases inside a sourced range

- **Chosen:** run 3, 5 and 7 mm in Step 1; draw uniformly from 3 to 7 mm in
  the Step 2 crowd. Both lie inside 2 to 10.5 mm (Wheeler et al. 2012).
  (Since D23 the crowd draws from 3 to 5 mm; 3 to 7 mm is kept as a
  sensitivity case.)
- **Alternatives:** one fixed diameter; the full 2 to 10.5 mm range.
- **Reason:** the diameter varies between people and changes the stream a lot,
  so no single value is honest. 3 to 7 mm keeps away from the extremes.
- **Evidence:** Step 1 showed k changes about 30 times from 3 to 7 mm. Whether
  the narrower 3 to 7 mm range changes the GA's answer is **to be tested**.

## D5. Display tolerance of 0.1 degrees for "splash-free" labels

- **Chosen:** in tables and plots only, a hit counts as splash-free up to
  30.1 degrees. The simulator itself stays strict.
- **Alternatives:** no tolerance; a smaller Euler step for the Cornucopia.
- **Reason:** the Cornucopia's Euler-traced angles come out at 30.006 to 30.009
  degrees, so a design that is exactly 30 in theory was labelled "no".
- **Evidence:** the measured error is about 0.01 degrees, ten times smaller
  than the tolerance. The bowl's best angle is 58.9 degrees, far from the limit.

## D6. Placeholder splash curve sin(angle)^4.32

- **Chosen:** relative splash = sin(angle)^p, with p set so it is 0.05 at 30°.
- **Alternatives:** a step (1 above 30°, 0 below); the paper's Eq. 7.
- **Reason:** it matches the two facts we have (1 at 90°, about 0.05 at 30°)
  and is smooth, so small shape changes give small score changes.
- **Evidence:** none for its shape between those points. **To be replaced** by
  the paper's Eq. 7.
- **Superseded (2026-12-30):** by D30. The curve is kept as
  `"placeholder"` for old results.

## D7. Box test before the exact crossing test

- **Chosen:** skip stream-piece/surface pairs whose bounding boxes do not
  overlap; test only the rest exactly.
- **Alternatives:** test every pair; fewer stream points (a bigger time step).
- **Reason:** speed without changing any answer. A bigger time step would
  change the answers.
- **Evidence:** identical results on 576 streams; about 100 times faster;
  test `test_fast_first_crossing_matches_brute_force`.

## D8. A random crowd with a fixed seed

- **Chosen:** score every design on the same random crowd (seed 42).
  Inseam height is normal (mean 86.6 cm, sd 4.16 cm, fitted to the paper's
  percentiles); the other values use placeholder ranges.
- **Alternatives:** only the paper's 3 heights; a new random crowd for each
  design.
- **Reason:** a shape must suit many people. The same crowd for every design
  makes comparisons fair and runs repeatable. A new crowd per design would add
  noise that the GA could mistake for a better shape.
- **Evidence:** tests show the same seed gives the same crowd and the same
  scores. The crowd's mean and sd are 86.5 and 4.22 cm.

## D9. Split each void into dribble slices

- **Chosen:** 5 slices at 100, 75, 50, 25 and 10% of peak flow, each carrying
  20% of the volume (placeholders).
- **Alternatives:** peak flow only; a continuous flow-time curve.
- **Reason:** the weak end of a void falls short easily; a shape tested only at
  peak flow would look better than it is.
- **Evidence:** in Step 2, 58% of the bowl's 10%-flow slices missed, against
  4% at peak flow. The slice values themselves are **to be sourced**.

## D10. Two scores, splash divided by total volume

- **Chosen:** keep `splash_fraction` and `miss_fraction` separate.
  Splash is divided by the total volume, and a miss adds no splash.
- **Alternatives:** one combined score; splash divided by the caught volume.
- **Reason:** dividing by the caught volume would reward missing the hard
  streams. Keeping two scores leaves the trade-off visible.
- **Evidence:** Step 2: the Cornucopia had lower splash (0.076 vs 0.575) but
  missed far more (0.554 vs 0.245). How the GA combines the two is **to be
  decided** in the GA step.

## D11. A real-coded chromosome of 7 genes

- **Chosen:** 7 real numbers: lip height, lip projection, top height (all in
  mm), and 4 wall offsets given as fractions (0 to 1) of the lip projection.
  They are decoded into control points and a smooth spline (D2).
- **Alternatives:**
  - binary-coded genes (strings of bits);
  - wall offsets in mm instead of fractions;
  - more wall points (more freedom, slower search) or fewer (less freedom).
- **Reason:**
  - Real numbers suit continuous lengths, and real-coded crossover and
    mutation work on them directly (Week 3).
  - Fractions tie the inner wall to the lip: whatever the lip projection, an
    offset of 0.5 is always halfway out. In mm, many random offsets would stick
    out past the lip.
  - 4 wall points plus the lip give 5 control points, close to the 6 used for
    the baseline bowl, so the shapes have similar freedom.
- **Evidence:** decoding is checked by a test (200 points, lip and top in the
  right place). Whether 4 wall points give enough freedom is **to be tested**
  (e.g. compare GA results with 3, 4 and 6 wall points).

## D12. Invalid designs: constrained domination (settled in Step 5)

- **Chosen (2026-12-30):** neither penalty nor repair, but pymoo's
  **constrained domination** (Deb 2000; used by NSGA-II). Each design's
  constraint value is the number of rules it breaks
  (`ga.count_broken_rules()`; 0 = valid). In every comparison: a valid design
  always beats an invalid one; of two invalid designs, the one breaking
  fewer rules wins; two valid designs are compared on their scores (rank,
  then crowding distance).
- **Why this rather than a penalty:** a penalty adds a made-up number to the
  scores; too small and invalid designs win, too large and the GA cannot
  cross the invalid region between two valid ones. Constrained domination
  needs no such number, and invalid designs never compete on score with
  valid ones.
- **Why not repair:** we have no rule that turns an invalid design into
  the *nearest* valid one (e.g. shrinking the lip projection changes the
  shape the GA chose), and repairing changes genes behind the GA's back.
- **Why not the death penalty:** throwing designs away wastes evaluations
  and loses the information that a design is "nearly valid".
- **Limit:** counting rules ignores *how badly* each is broken (e.g. 1 mm or
  100 mm too far out). A measured amount per rule would guide the GA better
  towards validity; **to be tested** if many final designs sit on the edge.
- **Was (Step 3):** not yet chosen; `check_constraints()` only reported the
  broken rules.
- **Alternatives:**
  - **penalty:** score the design, then add a large number per broken rule,
    possibly scaled by how badly it is broken;
  - **repair:** change the design until it is valid (e.g. clip genes to their
    bounds, shrink the lip projection until the curve fits), then score it;
  - **death penalty:** throw invalid designs away and make new ones.
- **Reason for waiting:** the best choice depends on how often the GA's
  crossover and mutation make invalid designs, which we cannot know until the
  GA exists. Reporting a list of violations supports all three options.
- **Evidence:** 76% of designs drawn at random inside the bounds are valid
  (379 of 500), and every invalid one broke only the protrusion rule. Which
  option gives better GA results is **to be tested**.

## D13. Drainage rule: drain at the lip end, minimum slope

- **Chosen:** walking up from the lip, every piece must rise and be at least
  `MIN_DRAIN_SLOPE_DEG` (5 degrees, placeholder) steep.
- **Alternatives:** no drainage rule; a drain at the back wall; a rule on the
  surface's curvature.
- **Reason:** liquid must leave the surface. In our 2D profile the lip end is
  always the lowest point, so it is where the drain must be.
- **Evidence:** with 5 degrees the rule never fired on 500 plain random
  designs. On 1000 Latin hypercube designs (seed 5) it fired on 5 (0.5%):
  short pieces just flatter than 5 degrees, just above the lip or just below
  the top. 4 of the 5 also broke the protrusion rule. So for now it changes
  very little. A sourced minimum slope is **to be found**; its effect is
  **to be tested** once it is.

## D14. Maximum protrusion of 300 mm, measured on the whole curve

- **Chosen:** the furthest point of the decoded profile must be within
  `MAX_PROTRUSION_MM` = 300 mm (placeholder) of the wall.
- **Alternatives:** limit only the lip projection gene; no limit.
- **Reason:**
  - The spline can bulge past the lip, so only the whole curve tells the
    real protrusion.
  - 300 mm keeps every design in front of the closest user in the crowd
    (standing distance from 30 cm). Without it, users could "stand inside"
    a deep urinal, which would catch everything for the wrong reason.
- **Evidence:** all 121 invalid designs of 500 random ones bulged past
  300 mm. Note that the Step 1 baseline bowl (350 mm deep, a placeholder)
  would itself break this limit.
- **Update (D18):** standing distance is now measured from the urinal's
  front, so users can no longer stand inside a deep urinal. The second reason
  above no longer applies; the limit now only stops a design reaching too far
  into the room. Whether it is still needed is **to be decided**.
- **Update (D19):** the curve can no longer bulge past the lip, so the
  furthest point is always the lip, and this rule now just rejects lip
  projection genes above 300 mm (the top 20% of the 100 to 350 mm range).
  Lowering the gene's upper bound to 300 mm would give the same designs
  with none wasted. **Done in D20.**

## D15. Latin hypercube sampling, then reject invalid designs

- **Chosen:** a Latin hypercube over the gene bounds; designs that break a
  constraint are skipped, and new batches are made until there are enough.
- **Alternatives:**
  - plain random (uniform) sampling;
  - a regular grid (with 7 genes, even 5 values per gene is 78 125 designs);
  - quasi-random sequences (e.g. Sobol);
  - repairing invalid designs instead of skipping them.
- **Reason:** LHS covers every gene's range evenly for any number of designs,
  and is simple to write with basic numpy. Skipping keeps the dataset to
  designs the GA could really produce, without choosing a repair method yet
  (D12).
- **Evidence:** a test checks that 20 LHS designs fill each of the 20 slices
  of every gene exactly once. With seed 1, 2000 valid designs need 2604
  tries (23% rejected). In a check of 600 designs, every rejected one had a
  lip projection of 252 mm or more, so deep designs are under-represented;
  the other genes were not affected.
  - **After D19:** 2501 tries (501, 20.0%, rejected). In 1000 designs, every
    protrusion rejection had a lip projection above 300 mm, so designs from
    100 to 300 mm keep even coverage and deeper ones are simply cut off. Whether LHS gives a better ML model than plain random
  sampling for the same number of designs is **to be tested**.

## D16. A restartable dataset file, written one row at a time

- **Chosen:** append each design's row to `outputs/dataset.csv` as soon as it
  is scored. On restart, regenerate the same designs (fixed seed), check that
  the saved genes match, and skip the saved designs.
- **Alternatives:** keep all results in memory and save at the end; save in
  blocks of e.g. 50 designs; one file per design.
- **Reason:** the full run takes hours. Saving at the end could lose
  everything; one row at a time loses at most the design being scored, and
  one CSV is easy to read with pandas.
- **Evidence:** a run killed after 53 designs left no broken line, and the
  next run scored only the missing ones. A changed gene made the next run
  stop. Re-scoring saved designs gave exactly the same scores.

## D17. Score the dataset on 300 users, not 1000

- **Chosen:** `DATASET_CROWD_SIZE` = 300 (the first 300 users of the
  seed-42 crowd).
- **Alternatives:** the full 1000-user crowd from Step 2; fewer users
  (e.g. 100).
- **Reason:** about 3 times faster (about 3 hours for 2000 designs instead of
  about 10, measured with standing distance from the wall; about 1.7 hours
  after D18 and D19; about 9 hours with the angle search, D22; about 4.3
  hours with the hybrid aim), if the scores barely change.
- **Evidence:** `check_crowd_size.py`, 20 random valid designs (seed 7):
  - `splash_fraction`: largest difference 0.0112, against a spread between
    designs of 0.120; rank correlation 1.000;
  - `miss_fraction`: largest difference 0.0109, against a spread of 0.106;
    rank correlation 0.9985.

  Whether 300 is still enough to separate the very similar designs found late
  in a GA run is **to be tested**. Whether 100 would also be enough was not
  tested.
- **Checked again after D18 and D19** (standing distance from the front):
  - `splash_fraction`: largest difference 0.0048, spread 0.0245 (ratio
    0.19); rank correlation 0.997;
  - `miss_fraction`: largest difference 0.0085, spread 0.0183 (ratio 0.46);
    rank correlation 0.9992. The 300 users miss about 0.005 less on every
    design, so the order is kept.
- **Checked again with the hybrid aim (D22):**
  - `splash_fraction`: largest difference 0.0052, spread 0.0852 (ratio
    0.06); rank correlation 0.9985;
  - `miss_fraction`: largest difference 0.0057, spread 0.0275 (ratio 0.21);
    rank correlation 0.9902.

  300 users are still enough to rank these designs.

  300 is still enough to rank these designs, with a much smaller margin,
  because the designs now differ much less. To be checked again once the
  standing distance is sourced.

## D18. Measure standing distance from the urinal's front, not the wall

- **Chosen:** each crowd user stands `standing_distance_cm` in front of the
  urinal's front edge: the profile point furthest from the wall
  (`simulator.urinal_front_m()`). Their distance from the wall is front +
  standing distance, worked out for each design in `evaluate_design()`.
- **Alternatives:**
  - keep measuring from the wall;
  - measure from the lip point itself (the same for our designs, whose lip is
    their furthest point, but not for a profile that bulges past its lip).
- **Reason:** real users stand relative to the urinal's front edge. Measured
  from the wall, a deeper urinal brought users closer to its lip, and users at
  30 to 35 cm stood inside the 350 mm deep baselines.
- **Kept from the wall:** Step 1's fixed users (`DESIGN_SOURCE_DISTANCE_CM`,
  renamed from `STANDING_DISTANCE_CM`), because the paper's check needs their
  streams to start at the Cornucopia's design source point.
- **Evidence:**
  - Step 1's output is unchanged.
  - Test `test_users_stand_in_front_of_the_urinal`: moving the bowl 10 cm out
    from the wall gives the same scores.
  - On 1000 users, the bowl's miss fraction rose from 0.245 to 0.889, and the
    Cornucopia's from 0.554 to 0.996. Most streams now fall to the floor before
    reaching the lip.
- **Open:** the 30 to 50 cm range was set around a distance from the wall.
  Measured from the front it was much too far. **Update:** now 10 to 30 cm
  from the front edge (placeholder: no published source found). A sourced
  range is **to be found**, and the results' sensitivity to it is **to be
  tested**. The Cornucopia's design point (5 cm in front of its lip) no longer
  matches where the crowd stands; whether to re-trace it is **to be decided**.

## D19. Build "no bulge past the lip" into the encoding

- **Chosen:** in `decode_chromosome()`, after the spline is sampled, any point
  further from the wall than the lip (the lip projection gene) is set to the
  lip's distance. With wall offsets as fractions of at most 1 (D11), the inner
  wall can then never stick out past the lip.
- **Alternatives:**
  - keep rejecting designs whose curve bulges (as before): wastes designs and
    makes the protrusion rule depend on all 7 genes in a hard-to-predict way;
  - a shape-preserving curve (e.g. scipy's `PchipInterpolator`), which never
    overshoots its points: smooth everywhere, but it changes every decoded
    shape and is not the smooth-curve code the baseline bowl uses;
  - lower the upper bound of the wall offset fractions: does not guarantee
    anything, because the spline bulges because of the shape, not one value.
- **Reason:** the constraint is satisfied by construction, so no GA child or
  sampled design can break it. It uses the same idea as `build_profile()`,
  which already pulls points behind the wall back onto it.
- **Evidence:**
  - Test `test_inner_wall_never_sticks_out_past_lip`: [140, 350, 700, 1, 1, 1, 1]
    reaches exactly 350 mm (about 367 mm before), and 200 random designs never
    go past their lip.
  - Rejections fell from 23% to 20.0% (2501 tries for 2000 designs).
  - Cost: where points are pulled back, that short part of the surface is
    vertical, with a small corner at each end. Whether those corners change
    impact angles noticeably is **to be tested**.

## D20. Lip projection gene stops at the 300 mm size cap

- **Chosen:** `LIP_PROJECTION_RANGE_MM` = 100 to 300 mm. `MAX_PROTRUSION_MM`
  stays at 300 mm as the practical size cap, and the protrusion check stays
  as a safety net.
- **Alternatives:** keep 100 to 350 mm and reject the deep designs (as
  before); raise the cap to 350 mm; drop the cap.
- **Reason:** after D19 the furthest point of a decoded design is its lip, so
  the cap only threw away the 20% of designs with a lip projection above
  300 mm. Matching the bound to the cap gives the same valid designs with no
  waste, and a GA cannot produce a design over the cap by mutation either
  (as long as genes are kept inside their bounds).
- **Evidence:** 2000 valid designs need 2001 tries (1 rejected, for
  drainage), against 2501 before. Test `test_lip_projection_bound_within_size_cap`
  keeps the bound at or below the cap. The 300 mm cap itself is **to be
  sourced**.

## D21. Re-trace the Cornucopia for the crowd; keep the Step 1 version

- **Chosen:** two Cornucopias. `cornucopia_profile_step1()` is unchanged and
  used only for the Step 1 check against the paper. `cornucopia_profile_crowd()`
  is the crowd baseline: traced for the median user (86.6 cm) at the median
  standing distance, 20 cm in front of its lip. Its lip drop is scaled to
  24 cm (6 × 20 / 5) so the curve keeps the Step 1 shape, and its lip is 35 cm
  from the wall, as before.
- **Alternatives:**
  - one Cornucopia for both (the Step 1 one): designed for a user 5 cm from
    its lip, far from where the crowd stands;
  - keep the 6 cm lip drop: the lip would be at 80.6 cm, and only streams
    faster than about 1.8 m/s would clear it;
  - re-trace at the 30 cm size cap of our designs instead of 35 cm.
- **Reason:** a baseline should be designed for the people it is tested on,
  as the paper designed its Cornucopia for its users. Keeping the Step 1
  version keeps the Step 1 validation unchanged.
- **Evidence:** test `test_crowd_cornucopia_hit_at_30_degrees_from_its_design_point`
  (30 ± 2 degrees from its design point). Step 1's output is unchanged. From
  20 cm away it only catches horizontal streams with k from about 1.5 to 6 per
  metre (Step 1 version: 1.5 to 24). Its 30 degree property holds only for
  horizontal streams, so with aiming users (D22) it is no longer guaranteed;
  how close it stays is **to be tested** (see Step 3m in the guide).

## D22. Crowd users aim their peak flow at the middle of the inner wall

- **Chosen:** for each design, each crowd user launches his peak-flow stream
  at the angle that passes exactly through a target halfway along the inner
  surface (`AIM_TARGET_FRACTION` = 0.5, placeholder), from the projectile
  formula tan θ = (v² − √(v⁴ − g(g x² + 2 y v²))) / (g x), the flatter of its
  two answers. If the target is out of reach (negative under the root) he aims
  at 45 degrees and the stream misses naturally. The angle is clipped to −60
  to +60 degrees. His random aim error is added. All dribble slices leave at
  that same angle at their own lower speed. Step 1 keeps the paper's
  horizontal launch.
- **History:** first done with a 1 degree search over angles, keeping the one
  landing closest to the target (`aim_by_search()`). Replaced by the formula
  because the search made scoring about 5 times slower (15 s per design on
  300 users).
- **Now a hybrid** (`choose_aim_angle_deg()`): the formula first; the search
  only for a user who is out of reach, or whose formula peak stream (no aim
  error) is not caught. Why: the formula has no answer when the target is out
  of reach, and does not see what is in the way; the search handles both but
  is slow, so it is only paid for those users. Formula alone: 3.65 s per
  design (20 designs); search for everyone: 15.5 s.
- **Check (`check_aiming.py`, 150 users):** 93 out of reach, 0 blocked, 57
  clear (in reach and caught). Only 34 of the 57 (59.6%) agree with the
  search within 1 degree: 21 streams are caught short of the target (e.g. by
  a bulge in front of it) and the search aims elsewhere (3 of 21 agree); of
  the 36 that land on the target, 31 agree and 5 differ because the search
  chose the high lob. Whether "blocked" should mean "does not land on the
  target" rather than "not caught" is **to be decided**.
- **Landing gate** (replaced the agreement gate): 36 of 57 clear users'
  formula streams (63.2%) land within 2 cm of the target; 95% was required.
  All 21 failures are on one design whose inner wall overhangs the target;
  every free path passes within 1 mm of it. So the formula is right, and the
  **target definition** (halfway along the surface) is the problem: it can be
  hidden from the user. A visible target is **to be decided** (see
  `docs/OVERNIGHT_REPORT.md`).
- **Landing gate retired (2026-12-30, your decision).** The formula is
  verified: every in-reach formula stream passes within 1 mm of the target in
  free flight (largest 0.81 mm, 150 users), and the hand check gives
  −15.20 degrees. A stream caught by a bulging wall before it reaches the
  target is **real behaviour, not an error**: a real user aiming there would
  hit the bulge too, and the GA should see that cost. So landing on the
  target is no longer a pass/fail gate. `check_aiming.py` prints the
  free-flight distance as the check of the formula, the out-of-reach share,
  and the landing and agreement counts for information only. Users whose
  angle is clipped to −60 or +60 degrees are counted apart and left out of
  the free-flight check (a clipped angle cannot hit the target by design).
- **Alternatives:**
  - horizontal launch for everyone (the paper's model, used until now);
  - re-aim every dribble slice (a man cannot do this);
  - aim straight at the target (ignores that the stream falls);
  - the 1 degree search (the first version): it also handles a target hidden
    behind a bulge, but needs 121 streams per user;
  - the high lob (plus sign): an unnatural way to aim, and in the air longer,
    so more likely to hit something else first;
  - for out-of-reach users, the angle of longest throw towards the target
    (45 degrees plus half the target's angle above horizontal) instead of 45.
- **Reason:** real users point the stream at the urinal; with a horizontal
  launch, many slow streams never reached any design. The formula is exact
  for a stream in free flight, needs one calculation, and is easy to check by
  hand.
- **Search time step:** the search's streams use 0.005 s instead of 0.0005 s
  (10 times faster). A straight piece then stays within 0.03 mm of the curve.
  The same angle was found for 148 of 150 users on 5 designs; the other 2
  differed by 1 degree. Test `test_coarse_search_finds_same_angle_as_fine`.
- **Speed (no change to answers):** the surfaces' boxes are worked out once
  per user, and the stream is computed with numpy arrays instead of a loop.
  Scores, angles and stream points were checked to be exactly the same; the
  time fell by 2.2 times.
- **Formula against search** (test `test_formula_agrees_with_search`, 150
  users on 5 profiles): 93 out of reach (the methods differ by design), 21 in
  reach but blocked before the target (the formula does not look; the search
  finds another angle), 36 with a clear path, where the search agrees with
  the formula, or with the lob, within 1 degree. The hand check
  `test_formula_hits_target_by_hand` gives −15.20 degrees, and that stream
  passes within 1 mm of the target.
- **Open:** more than half the users are out of reach of the middle of the
  inner wall, so the out-of-reach rule (45 degrees) matters a lot; whether
  the longest-throw angle towards the target is better is **to be tested**.
- **Evidence:** test `test_aimed_stream_lands_near_target` (within 2 cm).
  On the example design, 78% of peak streams are caught against 38% to 0% of
  the weaker slices. The target point, and whether men aim like this, are
  **to be sourced**; how much the target fraction changes the GA's answer is
  **to be tested**.

## D23. Narrower crowd ranges: peak flow 0.7 to 1.9 L/min, outlet 3 to 5 mm

- **Chosen:** each crowd user's peak flow is uniform from 0.7 to 1.9 L/min
  (the paper's medium to high flow rates) and his outlet diameter uniform
  from 3 to 5 mm (inside Wheeler et al. 2012, 2 to 10.5 mm). Both remain
  placeholders (`[TODO]`). Before: 0.4 to 1.9 L/min and 3 to 7 mm.
- **Reason:** the two were drawn independently, so many users had a low flow
  through a wide outlet, which made unrealistically slow jets (0.4 L/min
  through 7 mm leaves at about 0.17 m/s). 62% of users (93 of 150) could not
  reach the middle of the inner wall at all. Low flow is still in the model:
  every void ends with dribble slices down to 10% of peak (D9), so leaving
  0.4 L/min out of the *peak* range does not remove slow streams.
- **Alternatives:** keep the wide ranges; draw flow and outlet together
  (correlated), which needs a source we do not have; move the target or the
  standing distance instead.
- **Kept for later:** the old ranges, as the named sensitivity case
  `SENSITIVITY_WIDE_PEAK_FLOW_RANGE_L_PER_MIN` and
  `SENSITIVITY_WIDE_OUTLET_DIAMETER_RANGE_MM` in `config.py` (not used by any
  script yet).
- **Evidence:** `check_aiming.py`, 150 users: out of reach fell from 93
  (62.0%) to **34 (22.7%)**. First 50 designs: `miss_fraction` 0.377 to
  0.585 (was 0.587 to 0.727), `splash_fraction` 0.060 to 0.516, 7.9 s per
  design. A real peak-flow and outlet-size distribution is
  **to be sourced**; how much the narrowing changes the GA's answer is **to
  be tested** with the sensitivity case.

## D24. The surrogate is a random forest, one per score

- **Chosen:** a random forest (scikit-learn `RandomForestRegressor`, 300
  trees, seed 0) predicts each score (`splash_fraction`, `miss_fraction`)
  from the 7 genes. One forest per score. Judged by 5-fold cross-validation:
  R² and mean absolute error per score, and a plot of predicted against true.
- **Alternatives:**
  - a Gaussian process (kriging): gives an uncertainty too, but needs the
    genes scaled and slows down as rows grow (2000 rows is fine, but tuning
    its kernel is fiddly);
  - a small neural network: needs scaling, tuning and more data;
  - linear or polynomial regression: simple, but cannot follow sharp changes
    (a stream just caught or just missed);
  - one forest predicting both scores at once: possible in scikit-learn, but
    two separate forests are easier to explain and check.
- **Reason:** a random forest works well on small tables of numbers, needs
  no scaling of the genes (mm next to fractions is fine), has few settings,
  and trains in seconds. It is a standard first choice to compare others
  against.
- **Library:** scikit-learn is added to `requirements.txt` for this (your
  decision); the rest of the project still uses only numpy, matplotlib,
  pandas and scipy.
- **Settings:** 300 trees is a starting size, and 5 folds a common choice;
  both are **to be checked** on the full dataset (e.g. R² against the number
  of trees and of rows).
- **Evidence:** `tests/test_surrogate.py` (a known rule is learned with
  R² above 0.95). On the full 2000 designs, 5-fold cross-validation: R²
  0.862 for splash (mean absolute error 0.0395, against 0.1144 for
  guessing the average) and 0.893 for miss (0.0086 against 0.0304).

## D25. The GA uses the pymoo library

- **Chosen:** pymoo (Blank and Deb 2020, IEEE Access) for NSGA-II, its SBX
  crossover, polynomial mutation, tournament selection and constrained
  domination. Added to `requirements.txt` (your decision).
- **Alternatives:** write NSGA-II by hand (non-dominated sorting, crowding
  distance, operators: several hundred lines, each a place for a bug);
  DEAP (more general, more set-up code); platypus (less used).
- **Reason:** pymoo is a widely used, tested implementation by the group of
  NSGA-II's author, so the GA itself is not a source of error and the
  project's own code stays small (`src/ga.py`). Its one requirement that
  breaks the coding style, a class for the problem, is kept to two short
  methods.
- **Evidence:** `tests/test_ga.py`: a tiny made-up problem gives a spread
  front, every final design passes the constraints, and the same seed gives
  the same front.

## D26. NSGA-II with SBX, polynomial mutation and binary tournament

- **Chosen:** NSGA-II (Deb et al. 2002) with two objectives, both minimised:
  predicted `splash_fraction` and predicted `miss_fraction`. SBX crossover
  (probability 0.9, eta 15), polynomial mutation (about one gene per child,
  eta 20), binary tournament selection on validity, then front rank, then
  crowding distance. 100 designs, 200 generations, 5 seeds. All in
  `config.py`.
- **Alternatives:**
  - one objective, e.g. a weighted sum of splash and miss: needs a weight
    we cannot justify, and finds one design instead of the trade-off;
  - NSGA-III or MOEA/D: built for 3 or more objectives; with 2, NSGA-II is
    the standard;
  - SPEA2: similar results, less common.
- **Reason:** splash and miss pull against each other (a design that catches
  more streams also catches more at steep angles), so the honest answer is
  the trade-off curve (Pareto front), which NSGA-II finds in one run. SBX
  and polynomial mutation are made for real-valued genes like ours and keep
  them inside their bounds. The settings are the usual published ones.
- **Tournament:** pymoo's default compares two valid designs by domination;
  it is set to rank then crowding distance, the textbook version you asked
  for.
- **Evidence:** on the real surrogate one run takes 67 to 106 s. Every
  seed's final front filled the whole population (100 designs), and the 5
  fronts lie almost on top of each other (`outputs/step5_pareto.png`), so
  the answer does not depend on the seed. Whether 200 generations are
  enough (the front stops moving), and whether a larger population helps,
  is **to be tested**.

## D27. A surrogate gate: R² at least 0.7 for both scores

- **Chosen:** `run_step5.py` cross-validates the surrogate first and refuses
  to run the GA if R² is below 0.7 for either score, printing why.
- **Reason:** the GA trusts the surrogate completely; if it ranks designs
  badly, the front is noise. At R² 0.7 the forest explains 70% of the
  differences between designs. 0.7 is our choice, not a sourced value.
- **Alternatives:** no gate (check only at the end); a gate on mean
  absolute error compared to the spread of the scores.
- **Evidence:** `test_surrogate_gate`. On the full 2000 designs the gate
  passed: R² 0.862 (splash) and 0.893 (miss).

## D28. Check the GA's designs on a new crowd of 1000 users

- **Chosen:** about 10 designs spread along the joined Pareto front of the 5
  seeds are scored with the real simulator on a **new** crowd: 1000 users,
  seed 2027 (the dataset used the first 300 users of seed 42). The baselines
  are scored on the same new crowd, so the comparison is fair.
- **Reason:** two different errors can make the GA's answer look better than
  it is:
  - the surrogate is wrong where the GA looks hardest (the GA seeks out the
    surrogate's mistakes), so its predictions must be checked with the
    simulator;
  - the designs may suit the particular 300 users they were scored on; new
    users show whether the result holds for people never seen.
  1000 users, not 300, so the check itself is precise (D17: 300 and 1000
  users rank designs alike, rank correlation above 0.99).
- **Alternatives:** check on the same 300 users (tests only the surrogate,
  not new users); check the whole front (slow: about 26 s per design).
- **Evidence (2026-12-30):** 10 designs on 1000 new users: mean
  |predicted − real| 0.0147 (splash) and 0.0068 (miss), smaller than the
  cross-validated errors, so the results hold for new users. 9 of 10 beat
  the bowl on both scores, 3 of 10 the Cornucopia. Baselines moved by at
  most 0.018 between the two crowds. Real splash was below predicted for
  all 10 (the forest is cautious at the extremes).

## D29. The realistic render: a solid built along the back normal

- **Chosen:** for `fig_3d_realistic.png` and the STL files, each 2D profile
  becomes a closed solid 400 mm wide. At each profile point a cross-section
  runs from the profile along its back normal (away from the user): to the
  wall where the normal points at it, otherwise as a 30 mm plate. The front
  corners are rounded (50 mm radius). Sections are at least 1 mm deep.
- **Reason:** the front of the solid is exactly the surface the simulation
  uses, the solid sits against the wall like a wall-hung urinal, and a
  surface that faces upwards (the Cornucopia) gets its material underneath,
  not on the side the streams come from. The 1 mm floor keeps the STL
  watertight where the profile meets the wall.
- **Alternatives:**
  - fill from the wall to the profile at each height: tried first; it puts
    the Cornucopia's material above its slope;
  - a thin shell of fixed thickness everywhere: closer to real ceramic, but
    the GA designs would float off the wall with open sides;
  - a flat extrusion (as in `fig_3d_renders.png`): not closed, so no STL.
- **Evidence (2026-12-30):** tests pass: closed and consistently wound;
  volumes match hand values (0.1% for a box with rounded corners, 2% for a
  plate). All three STL files are watertight once coincident points are
  merged. The width, radius and plate thickness are display choices and
  enter no score.

## D30. The splash curve comes from Fig. 2 of the paper, not Eq. 7

- **Chosen:** relative splash Q*/Q*90 is read off the centre of the
  "Theoretical - Medium Height Medium Flow" band of Fig. 2 of Thurairajah et
  al. 2025 (`config.SPLASH_CURVE = "paper_centre"`). The band was digitised
  by hand by the project owner into `docs/fig2_digitised.csv`: the two dashed
  edges were traced from the PDF image, the centre is their midpoint, and it
  was checked against an overlay of the figure. Angles near the paper's data
  markers were skipped. Between digitised angles the curve is a straight
  line; below the smallest angle (13 degrees) it is 0; at 90 degrees it is
  1 (Q*/Q*90 = 1 by definition). From 13 to 27 degrees the band is too
  narrow to separate its edges, so one value is used for all three columns.
  The band's edges are kept as `"paper_lower"` and `"paper_upper"` for the
  sensitivity analysis, and the old curve as `"placeholder"`.
- **Why not Eq. 7:** the project owner reports that Eq. 7, coded as printed,
  gives negative values and 1/pi at 90 degrees, so it cannot be used as it
  stands. (This repository has no code for Eq. 7; the check was done
  outside it.)
- **Alternatives:** keep the placeholder sin(angle)^4.32 (D6; only two
  points sourced); fit a smooth curve through the digitised points (adds a
  shape we have not read off the figure); use the band's lower or upper
  edge (kept for the sensitivity analysis).
- **Evidence (2026-12-30):** `outputs/splash_curve_check.png`. The paper
  curve lies above the placeholder from about 30 to 75 degrees (up to about
  0.1 higher near 50 degrees) and close to it below 27 degrees and above 80
  degrees. **Differences to note:** at 30 degrees the interpolated centre is
  0.081 (27 degrees: 0.0398, 31 degrees: 0.0945), a 92% fall from head-on,
  while `config.py` quotes the paper's text as "about 95%" (0.05). The upper
  edge goes above 1 from 77 to 85 degrees (up to 1.11). There is no
  digitised point between 27 and 31 degrees or between 35 and 41 degrees
  (skipped near the data markers), so the curve is a straight line there.
- **Effect on results:** see Stage A in `docs/CREDIBILITY_PLAN.md`. All
  results before tag `v1-placeholder-splash` used the placeholder.

## D31. "Best 10 random designs" for the Stage A rescore

- **Chosen:** the Pareto front of the 2000 random designs in
  `outputs/dataset.csv` (their stored scores: placeholder curve, 300 users),
  with 10 designs picked spread evenly along it by
  `ga.pick_spread_designs()`, the same way the 10 GA designs were picked.
- **Reason:** with two scores there is no single "best"; the front holds
  every random design that no other beats, and spreading the picks covers
  both ends (lowest splash, lowest miss), like the GA designs they are
  compared with.
- **Alternatives:** the 10 lowest splash scores (all at one end of the
  front); the 10 lowest sums of the two scores (mixes two different scales).
- **Evidence (2026-12-30):** the dataset's front holds only 11 designs; the
  10 picked are in `docs/CREDIBILITY_PLAN.md`. On 1000 new users with the
  paper's curve, 9 of 10 beat the bowl on both scores and 2 the Cornucopia,
  against 9 and 3 for the GA designs; 3 GA designs are beaten on both
  scores by a random design.

## D32. Pin the package versions in requirements.txt

- **Chosen:** exact versions (`==`): numpy 2.4.6, matplotlib 3.11.2,
  pandas 3.1.2, scipy 1.17.1, scikit-learn 1.9.1, pymoo 0.6.2.1,
  numpy-stl 4.1.4, with Python 3.11.8 stated in the README.
- **Reason:** a marker installing later should get the versions the tests
  passed on; unpinned, pip pulls the newest (for example a new pandas
  major version) and results or the code could change.
- **Alternatives:** no pins (the earlier choice); lower bounds only (`>=`),
  which still allow untested versions.
- **Evidence (2026-12-31):** a clean install of the final zip in a fresh
  venv got these versions and passed all 70 tests.
