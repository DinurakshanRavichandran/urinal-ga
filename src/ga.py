"""
ga.py - the genetic algorithm (Step 5): NSGA-II on the surrogate.

NSGA-II (Deb et al. 2002) searches for the designs that best trade off two
objectives, both to be made as small as possible:
    1. predicted splash_fraction,
    2. predicted miss_fraction,
both predicted by the random forest surrogate (src/surrogate.py), not by the
slow simulator. The answer is not one design but a Pareto front: designs
where neither score can be lowered without raising the other.

One generation of NSGA-II, in words:
    1. Selection: pick parents by binary tournament. Two random designs
       meet; a valid design beats an invalid one; between two invalid
       designs, the one breaking fewer rules wins; between two valid ones,
       the better front rank wins, and on a tie, the larger crowding
       distance (the design in the emptier part of the front).
    2. Crossover (SBX) mixes two parents' genes; polynomial mutation then
       nudges some genes. Both keep genes inside their bounds.
    3. Survival: parents and children together are sorted into fronts
       (rank 1 = not beaten by anyone, rank 2 = beaten only by rank 1, ...)
       and the best population-size designs are kept, using crowding
       distance to break ties inside the last front that fits.

Invalid designs are handled by "constrained domination" (D12): each design's
constraint value is the number of rules it breaks (constraints.py); 0 means
valid. pymoo then always prefers a valid design to an invalid one.

The genes and their bounds are those of the chromosome (config.GENE_NAMES,
config.GENE_LOWER_BOUNDS, config.GENE_UPPER_BOUNDS, used by chromosome.py).
"""

import math

import numpy as np
from pymoo.algorithms.moo.nsga2 import NSGA2
from pymoo.algorithms.moo.nsga2 import binary_tournament
from pymoo.core.problem import Problem
from pymoo.operators.crossover.sbx import SBX
from pymoo.operators.mutation.pm import PM
from pymoo.operators.selection.tournament import TournamentSelection
from pymoo.optimize import minimize
from pymoo.util.nds.non_dominated_sorting import NonDominatedSorting

import config
from src import constraints
from src import surrogate


def count_broken_rules(genes):
    """
    The constraint value of each design: how many rules it breaks.

    Inputs:
        genes - numpy array, one row per design (config.GENE_NAMES order).
    Output:
        numpy array, one row per design, one column: the number of messages
        from constraints.check_constraints(). 0 means valid; pymoo treats
        any value above 0 as invalid.
    """
    number_of_designs = genes.shape[0]
    broken_rules = np.zeros((number_of_designs, 1))
    for design_number in range(number_of_designs):
        design_genes = list(genes[design_number])
        broken_rules[design_number, 0] = len(constraints.check_constraints(design_genes))
    return broken_rules


class SurrogateProblem(Problem):
    """
    The design problem in the form pymoo needs (pymoo asks for a class).

    pymoo calls _evaluate() with a whole population at once. It returns:
        F - the two objectives per design: predicted splash_fraction and
            predicted miss_fraction (in config.SURROGATE_SCORE_NAMES order);
        G - the constraint value per design (count_broken_rules()).
    """

    def __init__(self, forests):
        """
        Inputs:
            forests - dictionary: score name -> trained forest, from
                      surrogate.train_surrogate().
        """
        super().__init__(n_var=len(config.GENE_NAMES),
                         n_obj=len(config.SURROGATE_SCORE_NAMES),
                         n_ieq_constr=1,
                         xl=np.array(config.GENE_LOWER_BOUNDS),
                         xu=np.array(config.GENE_UPPER_BOUNDS))
        self.forests = forests

    def _evaluate(self, genes, out, *args, **kwargs):
        """Predict both scores and count the broken rules for every design."""
        predictions = surrogate.predict_scores(self.forests, genes)
        objectives = np.zeros((genes.shape[0], len(config.SURROGATE_SCORE_NAMES)))
        for score_index in range(len(config.SURROGATE_SCORE_NAMES)):
            objectives[:, score_index] = predictions[config.SURROGATE_SCORE_NAMES[score_index]]
        out["F"] = objectives
        out["G"] = count_broken_rules(genes)


def make_nsga2(population_size):
    """
    NSGA-II with the project's operators and settings.

    Inputs:
        population_size - designs per generation, e.g. config.GA_POPULATION_SIZE.
    Output:
        a pymoo NSGA2 algorithm: binary tournament selection (validity, then
        rank, then crowding distance), SBX crossover and polynomial mutation,
        with the settings in config.py.
    """
    algorithm = NSGA2(
        pop_size=population_size,
        selection=TournamentSelection(func_comp=binary_tournament),
        crossover=SBX(prob=config.GA_CROSSOVER_PROBABILITY, eta=config.GA_CROSSOVER_ETA),
        mutation=PM(prob=1.0, prob_var=config.GA_MUTATION_PROBABILITY_PER_GENE,
                    eta=config.GA_MUTATION_ETA),
        eliminate_duplicates=True,
    )
    # Compare two valid designs by front rank, then crowding distance (the
    # textbook NSGA-II tournament). pymoo's default compares by domination.
    algorithm.tournament_type = "comp_by_rank_and_crowding"
    return algorithm


def run_nsga2(forests, seed, population_size, generations):
    """
    Run NSGA-II once on the surrogate.

    Inputs:
        forests         - trained forests, from surrogate.train_surrogate().
        seed            - integer, so a run can be repeated exactly.
        population_size - designs per generation.
        generations     - number of generations.
    Outputs:
        front_genes      - numpy array, one row per design of the final
                           Pareto front (only valid designs); empty (0 rows)
                           if no valid design was found.
        front_objectives - numpy array, the predicted scores of those
                           designs, columns in config.SURROGATE_SCORE_NAMES
                           order.
    """
    problem = SurrogateProblem(forests)
    algorithm = make_nsga2(population_size)
    result = minimize(problem, algorithm, ("n_gen", generations), seed=seed, verbose=False)

    # pymoo gives None when no valid design was found.
    if result.X is None:
        empty_genes = np.zeros((0, len(config.GENE_NAMES)))
        empty_objectives = np.zeros((0, len(config.SURROGATE_SCORE_NAMES)))
        return empty_genes, empty_objectives

    # With one design on the front pymoo returns flat arrays: make them tables.
    front_genes = np.atleast_2d(result.X)
    front_objectives = np.atleast_2d(result.F)
    return front_genes, front_objectives


def merge_fronts(all_genes, all_objectives):
    """
    Join the fronts of several runs and keep only the designs no other beats.

    Inputs:
        all_genes      - list of numpy arrays of genes, one per run.
        all_objectives - list of numpy arrays of objectives, one per run.
    Outputs:
        merged_genes, merged_objectives - the non-dominated designs of all
        runs together, sorted by the first objective (splash), lowest first.
    """
    joined_genes = np.vstack(all_genes)
    joined_objectives = np.vstack(all_objectives)

    # Keep the first front (designs that no other design beats on both scores).
    keep_rows = NonDominatedSorting().do(joined_objectives, only_non_dominated_front=True)
    merged_genes = joined_genes[keep_rows]
    merged_objectives = joined_objectives[keep_rows]

    # Sort along the front by the first objective.
    order = np.argsort(merged_objectives[:, 0])
    return merged_genes[order], merged_objectives[order]


def pick_spread_designs(front_objectives, number_to_pick):
    """
    Pick designs spread evenly along a front.

    The front is sorted by the first objective. Its length is measured
    point to point, with both objectives first scaled to 0..1 (so neither
    dominates the distance). Targets are placed at equal steps along that
    length, from one end to the other, and the design nearest each target
    is picked.

    Inputs:
        front_objectives - numpy array, one row per front design, sorted by
                           the first objective (as merge_fronts() returns).
        number_to_pick   - how many designs to pick, e.g. 10.
    Output:
        list of row numbers into front_objectives, no repeats, in order
        along the front. Both ends are always included. If the front has
        fewer designs than number_to_pick, all of them.
    """
    number_on_front = front_objectives.shape[0]
    if number_on_front <= number_to_pick:
        return list(range(number_on_front))

    # Scale each objective to 0..1 over the front.
    scaled = np.zeros(front_objectives.shape)
    for column in range(front_objectives.shape[1]):
        low = np.min(front_objectives[:, column])
        high = np.max(front_objectives[:, column])
        if high > low:
            scaled[:, column] = (front_objectives[:, column] - low) / (high - low)

    # Distance along the front from the first design to each design.
    distance_along = [0.0]
    for row in range(1, number_on_front):
        step = math.hypot(scaled[row, 0] - scaled[row - 1, 0], scaled[row, 1] - scaled[row - 1, 1])
        distance_along.append(distance_along[row - 1] + step)
    total_length = distance_along[number_on_front - 1]

    # For each equally spaced target, the nearest design not picked yet.
    picked_rows = []
    for pick_number in range(number_to_pick):
        target = total_length * pick_number / (number_to_pick - 1)
        best_row = -1
        best_gap = math.inf
        for row in range(number_on_front):
            gap = abs(distance_along[row] - target)
            if row not in picked_rows and gap < best_gap:
                best_row = row
                best_gap = gap
        picked_rows.append(best_row)

    picked_rows.sort()
    return picked_rows


def run_nsga2_with_history(forests, seed, population_size, generations):
    """
    Run NSGA-II once, recording the best predicted score of each generation.

    Same run as run_nsga2() (same seed gives the same front), but after every
    generation it records, among the valid designs in the population, the
    lowest predicted value of each objective. Used for the convergence plot.

    Inputs:
        forests, seed, population_size, generations - as run_nsga2().
    Output:
        list of lists, one per generation: [best predicted splash_fraction,
        best predicted miss_fraction]. A generation with no valid design
        records [nan, nan].
    """
    history = []

    # pymoo calls this function once per generation, with the algorithm.
    def record_generation(algorithm):
        objectives = algorithm.pop.get("F")
        violations = algorithm.pop.get("CV")
        best = [math.nan, math.nan]
        for row in range(objectives.shape[0]):
            if violations[row, 0] <= 0.0:
                for column in range(2):
                    if math.isnan(best[column]) or objectives[row, column] < best[column]:
                        best[column] = objectives[row, column]
        history.append(best)

    problem = SurrogateProblem(forests)
    algorithm = make_nsga2(population_size)
    minimize(problem, algorithm, ("n_gen", generations), seed=seed, verbose=False,
             callback=record_generation)
    return history
