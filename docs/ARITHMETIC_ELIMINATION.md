# Arithmetic Elimination Ordering

Exact Fourier-Motzkin projection can generate one inequality for every pair
of an eliminated variable's positive and negative bounds. A poor elimination
order can therefore create a large intermediate system even when the original
network constraints are sparse.

The polyhedral projector now uses a min-product heuristic by default. For
each candidate variable x, it counts rows with positive and negative
coefficients and estimates the immediate pair-generation cost as:

`cost(x) = positive_rows(x) × negative_rows(x)`

It eliminates the variable with the smallest estimated cost, breaking ties
deterministically by incidence count and current column order. Variables with
only one-sided bounds are attractive because eliminating them creates no
pairwise rows.

Normalization also removes dominated parallel inequalities. After scaling
each row by a positive factor so its first nonzero coefficient has unit
magnitude, rows with identical coefficient vectors are equivalent except
for their right-hand sides. Only the smallest right-hand side is retained.

The old input-order elimination remains available as
`project(..., strategy="input")` for differential testing.

## Why this is relevant

This is the arithmetic analogue of min-fill ordering in discrete variable
elimination and tensor-network contraction. The objective is not merely to
reduce the original number of constraints, but to minimize intermediate
representation growth.

The projector can optionally report initial/peak row counts, the number of
positive-negative row pairs generated, and the actual elimination order.
The multi-commodity flow relaxation exposes these metrics, and the integrated
search accumulates peak rows and generated pairs. The heuristic is not
guaranteed to find the globally optimal order; its quality must be measured
on actual Builderment flow systems.

## Validation

Tests verify exact equivalence between input-order and min-product projection,
correct removal of dominated inequalities, and rejection of unknown
strategies. The multi-input/two-output Builderment search fixture serves as a
realistic regression for the arithmetic relaxation.
