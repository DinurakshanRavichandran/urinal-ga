# Credibility plan

Three stages to make the results credible. Each stage stops for a "go"
before the next starts.

- **Stage A (done, 2026-12-30):** switch to the paper's splash curve and
  rescore the existing designs, without rerunning anything else.
- **Stage B:** full rerun with the paper's centre curve: a new dataset
  (`outputs/dataset_paper.csv`, old one kept), surrogate, NSGA-II, a check
  on the 1000-user crowd, and every figure again with a `_paper` suffix.
- **Stage C:** sensitivity analysis on the Stage B designs and both
  baselines, changing one assumption at a time.

The last version on the placeholder splash curve is tag
`v1-placeholder-splash` (branch `backup/placeholder-splash`).

---

## Assumptions

Every value the results depend on. "No source" means a PLACEHOLDER chosen by
us; `config.TODO_VALUES` lists those in the code.

| Assumption | Current value | Source | Most credible choice | How Stage C tests it |
|---|---|---|---|---|
| Splash curve Q*/Q*90 | centre of the Fig. 2 "Theoretical - Medium Height Medium Flow" band, linear between digitised points, 0 below 13 deg, 1 at 90 deg (D30) | the paper's Fig. 2, digitised by hand (`docs/fig2_digitised.csv`); not Eq. 7, which as printed gives negative values and 1/pi at 90 deg | the band centre | rescore with the band's lower edge and upper edge |
| Standing distance in front of the urinal | 10 to 30 cm, uniform (D18) | no source | 10 to 30 cm until a standing-position study is found | 5 to 15 cm; 20 to 40 cm |
| Aim target | middle of the inner wall, `AIM_TARGET_FRACTION` = 0.5 (D22) | no source | the middle | the lower third; the upper third of the inner wall |
| Aim error | normal, SD 5 deg | no source | 5 deg | SD 2.5 deg; SD 10 deg |
| Dribble volume shares | 0.2 for each of 5 slices (D9) | no source | equal shares | weighted to the peak (0.4, 0.25, 0.15, 0.1, 0.1); weighted to the dribble (0.1, 0.1, 0.15, 0.25, 0.4) |
| Dribble flow fractions | 1.0, 0.75, 0.5, 0.25, 0.1 of peak (D9) | no source | as now | **not tested** in Stage C (a gap) |
| Peak flow range | 0.7 to 1.9 L/min, uniform (D23) | no source for the range itself (D23 explains the choice) | as now | the saved wide case: 0.4 to 1.9 L/min with outlet 3 to 7 mm |
| Outlet diameter range | 3 to 5 mm, uniform (D4, D23) | range lies inside 2 to 10.5 mm (Wheeler et al. 2012, as recorded in D4); the 3 to 5 mm choice has no source | as now | the saved wide case (with the wide flow range) |
| Top height bound (gene) | 700 to 1300 mm | no source | as now; GA designs sit near the 1300 mm bound | rerun NSGA-II only, with top height at most 1100 mm |
| Lip projection bound (gene) | 100 to 300 mm (D20) | no source | as now | not tested |
| Maximum protrusion | 300 mm (D14) | no source | as now | not tested |
| Minimum drain slope | 5 deg (D13) | no source | as now | not tested |
| Baseline bowl shape | lip 430 mm, depth 350 mm, height 600 mm | no source (430 mm is the paper's upper accessibility limit, used as a stand-in) | a measured commercial urinal | **not tested**; the main claim compares against this bowl (a gap) |
| Cornucopia trace for the crowd | start 5 cm out, 6 cm drop; traced for the crowd's mid standing distance (D21) | no source | as now | not tested |
| Step 1 design source distance | 40 cm | no source | as now | not tested (Step 1 and the Step 1 Cornucopia only) |
| Inseam heights | 5th, 50th, 95th percentiles 79.6, 86.6, 93.3 cm | the paper | as now | sourced or verified, no test |
| Lip height range | 140 to 430 mm | the paper (accessibility range) | as now | sourced or verified, no test |
| Crowd size for the dataset | 300 users (D17) | verified: 300 and 1000 users rank 20 designs alike (rank correlation above 0.99) | as now | sourced or verified, no test |
| Critical angle | 30 deg | the paper | as now | sourced or verified, no test |
| 2D side-view model | streams and urinal in one vertical plane; no sideways spread, no splash-back paths | our modelling choice (D1) | — | stated limitation |

---

## Stage A results (2026-12-30)

`python rescore_paper_splash.py` (about 8 minutes). Each design was simulated
once on the 1000-user verification crowd (seed 2027) and scored with both
curves. The splash curve does not change where streams go, so **miss scores
are identical** under both curves.

**Checks:** the old curve gave back the stored Step 5 scores (largest
difference 7e-16); `evaluate_design()` used the paper centre.

**Curve:** `outputs/splash_curve_check.png`. The paper centre lies above the
placeholder between about 30 and 75 degrees (up to about 0.1 higher near
50 degrees) and close to it elsewhere. At 30 degrees it gives 0.081 (a 92%
fall), not the 0.05 (95%) that `config.py` quotes from the paper's text.

**Old against new** (all on 1000 users, seed 2027; "beats" means lower on
both scores; the GA designs are rows 0 to 9 of `outputs/step5_verified.csv`,
the random designs are D31):

| Design | Splash, placeholder | Splash, paper centre | Miss | Beats bowl (old / new) | Beats Cornucopia (old / new) |
|---|---|---|---|---|---|
| Baseline bowl | 0.4736 | 0.4844 | 0.4466 | — | — |
| Cornucopia | 0.0170 | 0.0258 | 0.6334 | — | — |
| GA design 0 | 0.0097 | 0.0141 | 0.4636 | no / no | yes / yes |
| **GA design 1** | 0.0104 | 0.0154 | 0.4318 | **yes / yes** | **yes / yes** |
| **GA design 2** | 0.0123 | 0.0181 | 0.4212 | **yes / yes** | **yes / yes** |
| GA design 3 | 0.0201 | 0.0301 | 0.4092 | yes / yes | no / no |
| GA design 4 | 0.0327 | 0.0487 | 0.3858 | yes / yes | no / no |
| GA design 5 | 0.0470 | 0.0686 | 0.3690 | yes / yes | no / no |
| GA design 6 | 0.0829 | 0.1116 | 0.3634 | yes / yes | no / no |
| GA design 7 | 0.1172 | 0.1551 | 0.3676 | yes / yes | no / no |
| GA design 8 | 0.1757 | 0.2149 | 0.3658 | yes / yes | no / no |
| GA design 9 | 0.2246 | 0.2660 | 0.3666 | yes / yes | no / no |
| random design 525 | 0.0126 | 0.0180 | 0.5210 | no / no | yes / yes |
| random design 1000 | 0.0143 | 0.0212 | 0.4312 | yes / yes | yes / yes |
| random design 285 | 0.0199 | 0.0285 | 0.4170 | yes / yes | no / no |
| random design 1670 | 0.0262 | 0.0380 | 0.4084 | yes / yes | no / no |
| random design 1236 | 0.0291 | 0.0443 | 0.3844 | yes / yes | no / no |
| random design 1361 | 0.0416 | 0.0624 | 0.3768 | yes / yes | no / no |
| random design 388 | 0.0759 | 0.1082 | 0.3668 | yes / yes | no / no |
| random design 634 | 0.1058 | 0.1428 | 0.3662 | yes / yes | no / no |
| random design 580 | 0.1618 | 0.2014 | 0.3672 | yes / yes | no / no |
| random design 1194 | 0.2087 | 0.2404 | 0.3672 | yes / yes | no / no |

Full table, with the band-edge scores too: `outputs/stageA_rescore.csv`.

**Findings:**

1. **Designs 1 and 2 still beat both baselines on both scores** with the
   paper's curve. Every "beats" answer is the same under both curves.
2. Splash rises for every design, by 1.02 to 1.52 times; most for designs
   whose streams hit at 30 to 50 degrees, least for the bowl (most of its
   hits are steep, above 60 degrees, where the two curves are close). The order of the
   22 designs by splash hardly changes (rank correlation 0.999).
3. **To note before Stage B:** the GA designs are not clearly better than
   the best random designs. On the real simulator, GA designs 4, 7 and 9
   are each beaten on both scores by a random design (1236; 388 and 634;
   634), while GA designs 0, 1, 2 and 6 beat some random designs. The
   GA's gain over 2000 random designs shows mainly at the low-splash end.
   The dataset's own Pareto front holds only 11 designs.
4. The GA designs were optimised with the placeholder curve; Stage B
   reoptimises with the paper's curve.

**Not changed:** `outputs/dataset.csv`, `outputs/step5_verified.csv` and
every figure still hold placeholder results (Stage B remakes them).
`make_dataset.py` still writes to `outputs/dataset.csv`; it must not be run
before Stage B points it at `outputs/dataset_paper.csv`, or the file would
mix two curves.
