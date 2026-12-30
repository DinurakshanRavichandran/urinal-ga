# urinal-ga

CM4607 coursework: designing a splash-free urinal profile with a genetic
algorithm (GA) helped by a machine-learning (ML) surrogate model.

## Project goal

This project extends Thurairajah et al. 2025, *"Splash-free urinals for global
sustainability and accessibility"*, PNAS Nexus, doi
[10.1093/pnasnexus/pgaf087](https://doi.org/10.1093/pnasnexus/pgaf087).

The paper found that splashing nearly stops when the urine stream meets the
urinal surface at an angle of **30 degrees or less**. It models the stream in
side view as parabolas `z = k*r^2` that leave the urethra horizontally.

The plan:

1. **Step 1 (done):** a 2D side-view simulator. Given a user and a urinal
   profile, it finds where the stream lands. It reports "caught" or "missed",
   and the impinging angle when caught. It is checked against two baselines:
   a commercial bowl and the paper's Cornucopia, whose wall is traced so
   streams from its design point hit at 30 degrees.
2. **Step 2 (done):** score one design on a simulated crowd of 1000 users
   (fixed random seed), each with a falling "dribble" flow. Two scores, both
   0 to 1 and lower is better: `splash_fraction` (volume-weighted relative
   splash) and `miss_fraction` (share of volume not caught).
3. **Step 3 (done):** a 7-gene real-coded chromosome, design constraints,
   Latin hypercube sampling of valid designs, and a dataset of 2000 scored
   designs.
4. **Step 4 (done):** a random forest surrogate that predicts both scores
   from the genes (cross-validated R² 0.86 and 0.89).
5. **Step 5 (done):** NSGA-II on the surrogate, with the best designs checked
   by the real simulator on 1000 new users. Results:
   `docs/RESULTS_SUMMARY.md`.

## How to run

Run every command from the project folder (the folder this README is in).

**1. Install** (tested with Python 3.11.8; `requirements.txt` pins the
package versions that passed the clean-install test):

```
python -m venv venv
venv\Scripts\activate          (Windows)   or   source venv/bin/activate   (Mac/Linux)
pip install -r requirements.txt
```

**2. Run the tests** (each prints one PASS line per test, then "N of N
tests passed"; all six take about 3 minutes):

```
python -m tests.test_simulator
python -m tests.test_step2
python -m tests.test_step3
python -m tests.test_aiming
python -m tests.test_surrogate
python -m tests.test_ga
python -m tests.test_mesh
python -m tests.test_splash_model
```

**3. Run each step**, in order. Everything a script makes goes in
`outputs/`.

| Command | What it does and makes | Time |
|---|---|---|
| `python run_step1.py` | Step 1: 3 heights x 3 flows on the bowl and the Cornucopia; prints tables; `outputs/step1_compare.png` | under 1 min |
| `python run_step2.py` | Step 2: both baselines on 1000 users; prints the scores; `outputs/step2_scores.png` | about 2 min |
| `python check_aiming.py` | Checks the aiming formula on 150 users; prints the counts | seconds |
| `python check_crowd_size.py` | Checks that 300 users rank designs like 1000; prints the differences | about 13 min |
| `python make_dataset.py` | Step 3: scores 2000 designs on 300 users; `outputs/dataset.csv` (restartable; `python make_dataset.py 50` does the first 50 only) | about 3 hours |
| `python score_baselines.py` | Both baselines on the dataset's 300 users; prints the scores | about 1 min |
| `python run_step4.py` | Step 4: cross-validates the surrogate; prints R² and errors; `outputs/step4_predicted_vs_true.png` | about 30 s |
| `python run_step5.py` | Step 5: surrogate gate, NSGA-II for 5 seeds, check of 10 designs on 1000 new users; `outputs/step5_pareto.png`, `outputs/step5_verified.csv` | about 15 min |
| `python make_final_figures.py` | `outputs/final_profiles.png` (designs with streams), `outputs/ga_convergence.png` | about 2 min |
| `python make_paper_figures.py` | `outputs/fig_3d_renders.png`, `outputs/fig_angle_maps.png`, `outputs/fig_angle_histograms.png` | about 3 min |
| `python rescore_paper_splash.py` | Stage A: `outputs/splash_curve_check.png` (paper splash curve against the placeholder) and `outputs/stageA_rescore.csv` (old against new scores on 1000 users) | about 8 min |
| `python make_3d_models.py` | `outputs/fig_3d_realistic.png` (realistic render), STL models and profile CSVs in `outputs/models/` | seconds |
| `python make_diagrams.py` | `outputs/diagram_holistic.png`, `outputs/diagram_modular.png` | seconds |

`run_step4.py` needs `outputs/dataset.csv`. `run_step5.py` needs the full
dataset (2000 rows). The two figure scripts need `outputs/step5_verified.csv`
from `run_step5.py`, and so does `make_3d_models.py`. The submission zip already holds `outputs/dataset.csv`
and `outputs/step5_verified.csv`, so the 3-hour dataset run and the
15-minute Step 5 run can be skipped before making the figures.

## Which splash curve each output uses

- `outputs/stageA_rescore.csv` and `outputs/splash_curve_check.png`: the
  paper's Fig. 2 curve. These are the final results.
- `outputs/dataset.csv`, the scores in `outputs/step5_verified.csv`, and the
  other figures that show scores: the preliminary (placeholder) curve used
  during the search (see `docs/DECISIONS.md` D6 and D30). The final scores of
  those designs are in `outputs/stageA_rescore.csv`.

## Folder guide

| Path | What it is |
|---|---|
| `config.py` | Every constant in one place, each labelled with its source: `[PAPER]`, `[PHYSICS]`, `[NUMERICAL]` or `[TODO]` placeholder |
| `src/users.py` | Creates one user (inseam height, distance from the wall, flow rate, aim angle) |
| `src/stream.py` | Exit speed (flow rate / outlet area) and the stream's projectile path |
| `src/geometry.py` | Builds a smooth (cubic spline) urinal side profile from control offsets (the future GA chromosome); the baseline "commercial" bowl; the Cornucopia traced at 30 degrees |
| `src/simulator.py` | Finds the first surface the stream crosses; returns caught/missed and the impinging angle |
| `src/population.py` | Draws a random crowd of users with a fixed seed |
| `src/evaluate.py` | Scores one design on a crowd: `splash_fraction` and `miss_fraction` |
| `src/chromosome.py` | The 7-gene chromosome and its decoding into a profile |
| `src/constraints.py` | Lists the rules a design breaks (bounds, protrusion, self-crossing, drainage) |
| `src/sampling.py` | Latin hypercube sampling of valid designs |
| `src/aiming.py` | How crowd users aim their peak flow at the middle of the urinal |
| `src/splash_model.py` | Relative splash Q*/Q*90 from the impact angle: Fig. 2 of the paper, digitised (`docs/fig2_digitised.csv`); the old placeholder kept |
| `src/ga.py` | The genetic algorithm: NSGA-II (pymoo) on the surrogate |
| `src/surrogate.py` | The ML surrogate: a random forest per score, predicting `splash_fraction` and `miss_fraction` from the genes |
| `tests/test_simulator.py` | Simple checks of the simulator |
| `tests/test_step2.py` | Checks of the crowd and the scores |
| `run_step1.py` | Runs the paper's 3 heights x 3 flow rates on the bowl and the Cornucopia, for each outlet diameter |
| `run_step2.py` | Scores the bowl and the Cornucopia on the crowd and plots their impact angles |
| `tests/test_step3.py` | Checks of the chromosome, constraints and sampling |
| `tests/test_aiming.py` | Checks of the aiming |
| `tests/test_surrogate.py` | Checks of the surrogate on made-up data |
| `tests/test_ga.py` | Checks of the GA on a tiny made-up problem |
| `run_step5.py` | NSGA-II on the surrogate, then checks the best designs with the simulator on 1000 new users (after the full dataset) |
| `run_step4.py` | Cross-validates the surrogate on the saved dataset rows and plots predicted against true |
| `make_dataset.py` | Scores random valid designs and saves them to `outputs/dataset.csv` (restartable) |
| `make_paper_figures.py` | Draws paper-style figures: 3D extrusions, angle maps and angle histograms |
| `src/mesh.py` | Turns a 2D profile into a closed 3D solid with rounded edges; saves STL and profile CSV |
| `rescore_paper_splash.py` | Stage A: plots the paper's splash curve and rescores designs with old and new curves |
| `tests/test_splash_model.py` | Checks of the splash curves |
| `docs/CREDIBILITY_PLAN.md` | Credibility plan, assumptions table, Stage A results |
| `make_3d_models.py` | Realistic 3D render, STL models and profile CSVs of the Cornucopia and GA designs 1 and 2 |
| `tests/test_mesh.py` | Checks of the 3D solid and the STL and CSV files |
| `make_diagrams.py` | Draws the holistic and modular overview diagrams for the report |
| `make_final_figures.py` | Draws the final profile and GA convergence figures |
| `score_baselines.py` | Scores the bowl and the Cornucopia on the dataset's crowd |
| `check_crowd_size.py` | Checks that 300 users give nearly the same scores as 1000 |
| `check_aiming.py` | Checks the aiming formula on 150 users and counts users out of reach |
| `docs/PROJECT_GUIDE.md` | Learning guide: pipeline, process log, every file and function explained, assumptions, viva questions |
| `docs/DECISIONS.md` | Every design choice: option chosen, alternatives, reason, evidence |
| `docs/RESULTS_SUMMARY.md` | Final results for the report: surrogate accuracy, verified GA designs, baselines, findings, limitations, figures |
| `docs/OVERNIGHT_REPORT.md` | Overnight checks before the full dataset run, and why it did not start |
| `outputs/` | Generated plots (not stored in git) |

## Coordinate system

Side view, in metres. `x` is the horizontal distance from the wall
(`x = 0` is the wall, and the user stands at positive `x`). `z` is the height
above the floor.

## Placeholder values

Some values in `config.py` are **not** yet from a source. They are marked
`[TODO]` and listed in `config.TODO_VALUES`. The splash curve in
`src/splash_model.py` is also a placeholder. `run_step1.py` and `run_step2.py` print all of
these every time it runs. Results stay provisional until they are replaced.
