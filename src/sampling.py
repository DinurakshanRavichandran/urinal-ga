"""
sampling.py - random valid designs that spread evenly over the gene ranges.

Used to make the training dataset for the ML helper: the model can only
learn about designs like the ones it has seen, so the designs should cover
the whole range of every gene.

Latin hypercube sampling (LHS), and why it beats plain random sampling:
    Plain random sampling picks each gene at random. By chance, values can
    bunch together and leave gaps; e.g. with 10 designs, no design might
    have a lip height in the bottom tenth of its range.

    LHS splits each gene's range into N equal slices ("strata"), where N is
    the number of designs, and puts exactly ONE design in each slice, at a
    random spot inside it. So every gene's range is covered evenly, with no
    gaps and no bunching, even for small N. The slices of different genes
    are then shuffled independently, so the genes are combined at random
    (otherwise design 1 would have the smallest value of every gene).
"""

import numpy as np

import config
from src import constraints


def latin_hypercube(number_of_samples, generator):
    """
    Latin hypercube sample of designs inside the gene bounds.

    Inputs:
        number_of_samples - how many designs to make (N).
        generator         - a numpy random generator (np.random.default_rng(seed)).

    Output:
        list of N designs; each design is a list of 7 genes, in the order of
        config.GENE_NAMES, each inside its bounds.
    """
    number_of_genes = len(config.GENE_NAMES)

    # Start with N empty designs, then fill in one gene at a time.
    designs = []
    for sample_index in range(number_of_samples):
        designs.append([0.0] * number_of_genes)

    for gene_index in range(number_of_genes):
        lower = config.GENE_LOWER_BOUNDS[gene_index]
        upper = config.GENE_UPPER_BOUNDS[gene_index]

        # A random shuffle of the slice numbers 0 .. N-1, so each design gets
        # a different slice of this gene, in a random order.
        slice_order = generator.permutation(number_of_samples)

        for sample_index in range(number_of_samples):
            # Slice k covers the fraction k/N to (k+1)/N of the range.
            # Pick a random spot inside it, then scale to the gene's bounds.
            slice_number = slice_order[sample_index]
            fraction = (slice_number + generator.uniform()) / number_of_samples
            designs[sample_index][gene_index] = lower + fraction * (upper - lower)

    return designs


def make_valid_designs(number_of_designs, seed):
    """
    Make a list of valid designs, spread evenly by Latin hypercube sampling.

    Designs that break any constraint are skipped. If too few are left,
    another Latin hypercube batch is made for the number still missing, and
    so on until there are enough.

    Inputs:
        number_of_designs - how many valid designs are wanted.
        seed              - whole number that fixes the random draws.
                            Same seed -> exactly the same designs.

    Outputs:
        designs          - list of number_of_designs valid designs (lists of 7 genes).
        number_checked   - how many designs were made in total, valid or not.
    """
    generator = np.random.default_rng(seed)
    designs = []
    number_checked = 0

    while len(designs) < number_of_designs:
        number_missing = number_of_designs - len(designs)
        batch = latin_hypercube(number_missing, generator)

        # Keep only the designs that break no rule.
        for design in batch:
            number_checked = number_checked + 1
            if len(constraints.check_constraints(design)) == 0:
                designs.append(design)

    return designs, number_checked
