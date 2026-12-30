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
3. **Step 3 (in progress):** a 7-gene real-coded chromosome, design
   constraints, Latin hypercube sampling of valid designs, and a training
   dataset of scored designs for the ML helper.
4. **Step 4 (to do):** an ML surrogate that predicts the simulator's output,
   and a GA that searches urinal profiles for low scores across the crowd.

## How to run

You need Python 3 and the packages in `requirements.txt`.

```
python -m venv venv
venv\Scripts\activate          (Windows)   or   source venv/bin/activate   (Mac/Linux)
pip install -r requirements.txt
```

Run the tests:

```
python -m tests.test_simulator
python -m tests.test_step2
python -m tests.test_step3
python -m tests.test_aiming
```

Run Step 1. It prints one results table per outlet diameter and urinal,
and saves `outputs/step1_compare.png`:

```
python run_step1.py
```

Run Step 2. It scores the bowl and the Cornucopia on the crowd, prints the
scores and the time per design, and saves `outputs/step2_scores.png`
(about 2.5 minutes):

```
python run_step2.py
```

Make the training dataset (`python make_dataset.py 50` scores only the
first 50 designs; the full run takes about 4 hours and can be stopped and
restarted), and check that a 300-user crowd is enough:

```
python make_dataset.py
python check_crowd_size.py
python check_aiming.py
```

Cross-validate the surrogate on the dataset rows saved so far:

```
python run_step4.py
```

After the full dataset: score the baselines on the same crowd, then optimise
with NSGA-II and check the results on new users:

```
python score_baselines.py
python run_step5.py
python make_final_figures.py
python make_paper_figures.py
```

Run all commands from the project folder (the folder this README is in).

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
| `src/splash_model.py` | Relative splash Q*/Q*90 from the impact angle (PLACEHOLDER curve, to be replaced by the paper's Eq. 7) |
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
