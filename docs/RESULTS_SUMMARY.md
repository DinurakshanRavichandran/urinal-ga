Results in this version use the placeholder splash curve; see tag v1-placeholder-splash.

# Results summary (2026-12-30)

Results of the urinal design pipeline: a genetic algorithm (NSGA-II) guided by
a machine-learning surrogate, extending Thurairajah et al. 2025, PNAS Nexus
(doi 10.1093/pnasnexus/pgaf087). **All numbers rest on placeholder values**
(see Limitations). They show that the method works; they are not final
design values.

## Method in brief

- **Design:** a 2D side profile with 7 genes: lip height, lip projection, top
  height and 4 wall offsets. A design must stay inside the gene bounds,
  stick out no more than 300 mm, not cross itself, and drain.
- **Scores (both 0 to 1, lower is better):**
  - `splash_fraction`: splash per unit of urine, weighted by volume, using a
    splash curve that rises with the impact angle (critical angle 30 degrees);
  - `miss_fraction`: the share of urine not caught.
- **Crowd:**
  - each user has their own inseam height, standing distance (10 to 30 cm in
    front of the urinal), peak flow (0.7 to 1.9 L/min), outlet size (3 to
    5 mm) and aim error;
  - each user aims their peak flow at the middle of the inner wall;
  - each void is split into 5 slices, falling from peak flow to a dribble.
- **Dataset:** 2000 valid designs (Latin hypercube), each scored with the
  simulator on 300 users. It took 2.8 hours in total, 5.1 s per design.
- **Surrogate:** one random forest per score (300 trees), predicting the
  score from the 7 genes.
- **GA:** NSGA-II (pymoo) on the surrogate's predictions:
  - 100 designs × 200 generations, run 5 times (5 seeds);
  - invalid designs handled by constrained domination.
- **Check on new users:** 10 designs spread along the joined Pareto front,
  plus both baselines, scored with the real simulator on **1000 new users**
  (seed 2027). None of these users is in the dataset's crowd.

## Surrogate accuracy

5-fold cross-validation on the 2000 designs:

| Score | R² (sd over folds) | Mean absolute error | Error of always guessing the average |
|---|---|---|---|
| `splash_fraction` | **0.862** (0.012) | 0.0395 | 0.1144 |
| `miss_fraction` | **0.893** (0.016) | 0.0086 | 0.0304 |

Both pass the gate set before the GA run (R² ≥ 0.7). The error is about a
third of the error of always guessing the average. Figure:
`outputs/step4_predicted_vs_true.png`.

## Baselines

| Design | Crowd | `splash_fraction` | `miss_fraction` |
|---|---|---|---|
| Baseline bowl | dataset crowd (300 users, seed 42) | 0.4737 | 0.4460 |
| Baseline bowl | new crowd (1000 users, seed 2027) | 0.4736 | 0.4466 |
| Cornucopia (traced for the crowd) | dataset crowd | 0.0163 | 0.6513 |
| Cornucopia (traced for the crowd) | new crowd | 0.0170 | 0.6334 |

Between the two crowds the baselines' scores change by at most 0.018.

## Verified GA designs (real simulator, 1000 new users)

| # | Predicted splash | Real splash | Predicted miss | Real miss | Beats bowl on both | Beats Cornucopia on both |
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

- Mean |predicted − real|: splash 0.0147, miss 0.0068.
- **9 of 10** beat the bowl on both scores; **3 of 10** beat the Cornucopia
  on both.
- All 10 designs pass every constraint.

Genes of the two designs that beat both baselines:

| Design | Lip height (mm) | Lip projection (mm) | Top height (mm) | Wall offsets 1 to 4 |
|---|---|---|---|---|
| 1 | 158.3 | 109.3 | 1076.4 | 0.806, 0.698, 0.967, 0.685 |
| 2 | 162.9 | 118.3 | 1115.6 | 0.803, 0.697, 0.970, 0.692 |

Figures: `outputs/step5_pareto.png` (the fronts, the verified points and
both baselines) and `outputs/final_profiles.png` (designs 1 and 2 next to
the baselines, with streams).

## Key findings

1. **The GA finds designs that beat both baselines on both scores.**
   - Design 2 splashes 0.012 against the Cornucopia's 0.017 and the bowl's
     0.474, and misses 0.421 against 0.633 and 0.447.
   - Design 1 does the same: splash 0.010, miss 0.432.
2. **Splash and miss trade off.**
   - Along the front, splash rises from 0.010 to 0.225 while miss falls
     from 0.464 to 0.366.
   - The end with the least miss misses only about 0.08 less than the bowl,
     but splashes about half as much.
   - No design is best at both, so the front is the answer, not one design.
3. **The GA designs share a shape.** They are tall, nearly upright walls with
   a very low lip (141 to 163 mm), leaning back to the wall at the top
   (`outputs/final_profiles.png`).
   - Peak streams meet the upper wall at a glancing angle: for designs 1
     and 2, 17 and 15 of 20 peak streams hit at 30 degrees or less, against
     0 of 20 for the bowl.
   - The low lip catches what falls.
4. **The surrogate's ranking holds for new users.**
   - On the 10 verified designs, the predictions were closer to the real
     scores than the cross-validated errors (0.015 against 0.040 for splash;
     0.007 against 0.009 for miss).
   - The verified designs score slightly better than the best of the 2000
     random designs: real splash 0.0097 against 0.0125, and real miss 0.363
     against 0.369. (The dataset's values come from the 300-user crowd, the
     verified ones from the 1000 new users.)
5. **The surrogate is cautious at the extremes.**
   - Real splash was lower than predicted for all 10 designs.
   - A random forest averages its training rows, so it pulls predictions
     towards the middle (`outputs/step4_predicted_vs_true.png`).
6. **The GA converges well within 200 generations** (seed 1,
   `outputs/ga_convergence.png`).
   - Best predicted splash fell from 0.040 to 0.019, and was within 0.001 of
     its final value from generation 62.
   - Best predicted miss fell from 0.379 to 0.371, settling from generation 12.
   - The 5 seeds' fronts lie almost on top of each other.
7. **Most of the caught volume lands at or below the critical angle on the
   GA designs** (all slices, 1000 new users;
   `outputs/fig_angle_histograms.png`):

   | Design | Caught volume at or below 30 degrees |
   |---|---|
   | Baseline bowl | 0.0% |
   | Cornucopia | 62.0% |
   | GA design 1 | 92.8% |
   | GA design 2 | 91.2% |

   - On the bowl, every caught stream hits at 50 degrees or more.
   - On the GA designs, streams hit from the lip (about 0.16 m) to about
     0.8 m high, mostly at 10 to 30 degrees; nothing hits the top of the
     wall (`outputs/fig_angle_maps.png`).
8. **Most of the remaining miss comes from the weak end of each void.**
   - Designs 1 and 2 catch all 20 drawn peak streams, yet miss about 0.42 of
     the volume.
   - The lost urine is in the dribble slices, which carry 80% of the volume
     and leave too slowly to reach the urinal.

## Limitations

- **Bounds are active.**
  - The lip height of every verified design sits near its lower bound,
    **140 mm** (141 to 163 mm). That bound is the paper's accessibility
    limit, so it is a real limit.
  - The top height sits near its upper bound, **1300 mm**, for 6 of the 10
    designs (up to 1297 mm). That bound is a placeholder.
  - So the bounds, not only the physics, shape the answer: with a higher top
    limit, taller designs would likely be chosen.
- **Placeholders (`[TODO]` in `config.py`).** Every result depends on these
  values, which are not yet sourced:
  - the splash curve: sin⁴·³²(angle), standing in for the paper's Eq. 7;
  - the standing distance range (10 to 30 cm from the front edge);
  - the peak-flow range (0.7 to 1.9 L/min) and the outlet-size range (3 to
    5 mm), both drawn uniformly and independently;
  - the aim error (sd 5 degrees) and the aim target (halfway along the
    inner wall);
  - the dribble flow fractions and volume shares;
  - the gene ranges for lip projection and top height, the 300 mm size cap,
    and the 5 degree minimum drain slope;
  - the baseline bowl's dimensions and the Cornucopia's design point.
- **The model:**
  - it is 2D (side view only);
  - each stream is an unbroken projectile path;
  - splash depends only on the impact angle.
- **The surrogate:** it pulls extreme values towards the middle, and the GA
  searches exactly those corners. The check on new users found the real
  scores better than predicted, but only 10 front designs were checked.
- **The GA:** every run's final front filled the whole population (100
  designs), so a larger population would show the trade-off in more detail.
- **The check on new users:** one new crowd (seed 2027) only.

## Figures

All in `outputs/`. This folder is not stored in git; the scripts recreate
the figures.

| File | Shows | Made by |
|---|---|---|
| `outputs/final_profiles.png` | GA designs 1 and 2, the bowl and the Cornucopia, with the peak streams of 20 new users (green: caught at 30 degrees or less; red: above; grey: missed) | `python make_final_figures.py` |
| `outputs/ga_convergence.png` | Best predicted splash and miss per generation, GA seed 1 | `python make_final_figures.py` |
| `outputs/fig_3d_renders.png` | The bowl, the Cornucopia and GA designs 1 and 2, each side profile extruded 400 mm wide and drawn in 3D, same view | `python make_paper_figures.py` |
| `outputs/fig_3d_realistic.png` | The Cornucopia and GA designs 1 and 2 as closed solids, 400 mm wide with rounded front edges, smoothly shaded in front of a back wall, same view | `python make_3d_models.py` |
| `outputs/fig_angle_maps.png` | The same four surfaces coloured by the mean impact angle (volume-weighted) of the caught streams in each 20 mm height band: green below 30 degrees, red above, grey where nothing hits. All slices, 1000 new users | `python make_paper_figures.py` |
| `outputs/fig_angle_histograms.png` | Share of the caught volume in 10 degree bands from 0 to 90 degrees, with a line at 30 degrees and the percentage at or below 30 degrees, for the four designs | `python make_paper_figures.py` |
| `outputs/diagram_holistic.png` | Holistic view: problem → AI solution (simulate an uncertain crowd, learn a fast surrogate, optimise with NSGA-II) → output | `python make_diagrams.py` |
| `outputs/diagram_modular.png` | Modular view: every module with its main inputs and outputs, the dataset → surrogate ↔ NSGA-II loop, ML and EC modules marked | `python make_diagrams.py` |
| `outputs/step2_scores.png` | Step 2: impact angle histograms of both baselines on 1000 users (seed 42) | `python run_step2.py` |
| `outputs/step5_pareto.png` | The 5 seeds' fronts, the joined front, the 10 verified designs (predicted and real) and both baselines | `python run_step5.py` |
| `outputs/step4_predicted_vs_true.png` | Surrogate: cross-validated prediction against the true score, for both scores | `python run_step4.py` |

**Caption note for `fig_3d_renders.png` and `fig_angle_maps.png`:**
"visualisation of the 2D profile, extruded; the simulation itself is 2D".
The extrusion width (400 mm) is for drawing only and enters no calculation.
In `fig_angle_maps.png` the colour bar is stretched below 30 degrees (half
the bar covers 0 to 30 degrees, half 30 to 90), so the change from green to
red falls at the critical angle.

**Caption note for `fig_3d_realistic.png`:** "visualisation of the
optimised 2D profile". The width (400 mm), the rounded edges (50 mm radius)
and the Cornucopia's 30 mm plate are for display only; the simulation itself
is 2D (D29).

**3D models and profiles** (`python make_3d_models.py`), in
`outputs/models/`: `cornucopia.stl`, `ga_design_1.stl`, `ga_design_2.stl`
(the same solids, in mm, watertight) and `cornucopia_profile.csv`,
`ga_design_1_profile.csv`, `ga_design_2_profile.csv` (the 2D profiles,
columns `x_mm`, `z_mm`).

The table of verified designs is saved as `outputs/step5_verified.csv`.
`outputs/step1_compare.png` comes from the Step 1 validation (the paper's
nine users, horizontal launch). `outputs/step2_scores.png` was made again
with the current crowd: bowl splash 0.4704, miss 0.4508; Cornucopia 0.0163,
0.6506 (1000 users, seed 42).
