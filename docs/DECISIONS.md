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
