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
`project(..., strategy="input")` for differential testing. A second
experimental strategy, `project(..., strategy="min-fill")`, constructs the
primal constraint graph and chooses the variable that introduces the fewest
missing edges among its neighbors, breaking ties by the min-product estimate.
The default remains min-product until measured benchmarks show a consistent
advantage for another strategy.

## Why this is relevant

This is the arithmetic analogue of min-fill ordering in discrete variable
elimination and tensor-network contraction. The objective is not merely to
reduce the original number of constraints, but to minimize intermediate
representation growth.

The projector can optionally report initial/peak row counts, the number of
positive-negative row pairs generated, and the actual elimination order.
The multi-commodity flow relaxation exposes these metrics, and the integrated
search accumulates peak rows and generated pairs.

On the 4×2 two-input/two-output Builderment network, the exact same projected
relation was obtained under both strategies. Input order generated 92
positive-negative pairs; min-product generated 79 (14.1% fewer). Both started
with 34 rows and peaked at 34 rows. This is a small but direct measurement of
the ordering heuristic on a real Builderment-shaped flow model.

The first fixed-order multiport search caused the full CI suite to take 27.4
seconds. After adding min-product ordering and dominated-row removal, 101
tests completed in 0.984 seconds. That suite-level comparison is not an
isolated benchmark, and both optimizations changed together, so the full
runtime improvement cannot be attributed to variable ordering alone.

The heuristic is not guaranteed to find the globally optimal order; its
quality must continue to be measured on actual Builderment flow systems.

## Validation

Tests verify exact equivalence between input-order, min-product, and min-fill
projection, correct removal of dominated inequalities, and rejection of
unknown strategies. A Builderment-shaped two-commodity relation measured:
- input order: 92 generated pairs;
- min-product: 79 generated pairs;
- min-fill: 85 generated pairs.
All three started with 34 rows and peaked at 34 rows, and all produced the
same exact projection. Min-product remains the default because it was best
on this fixture; min-fill is retained as an alternative rather than promoted
from a single benchmark. The multi-input/two-output Builderment search fixture serves as a
realistic regression for the arithmetic relaxation.
