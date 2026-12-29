# Geometry-Indexed Spatial/Arithmetic Factors

## Status

This is an executable candidate representation, not a claim that the user's
full Arithmetic Tensor Geometry has been formalized. The implementation is
deliberately small and finite so its semantics can be tested exhaustively.

## Representation

A `SpatialArithmeticFactor` has two schemas:

- finite **discrete indices**, representing local geometric or topological
  choices;
- **arithmetic variables**, representing rational boundary-flow quantities.

Each discrete assignment maps to a `HybridRelation`: an exact finite union
of rational polyhedra over the arithmetic schema.

This gives a mixed object

`F : D_1 × ... × D_k → P(Q^n)`

where each value is a finite union of rational polyhedral regions.

## Operations

- **Composition:** natural-join matching discrete indices and conjoin
  arithmetic relations on shared flow variables.
- **Discrete elimination:** existentially remove a finite geometric index;
  entries with the same remaining assignment are combined by exact union.
- **Arithmetic elimination:** project internal rational variables from every
  entry using exact Fourier-Motzkin elimination.
- **Canonicalization:** sort discrete keys and reuse the hybrid relation
  signatures.
- **Redundancy pruning:** the arithmetic leaf representation removes exact
  duplicates and proves some polyhedral containments. Its containment test
  uses strict rational Fourier-Motzkin elimination; a row-budget overflow
  returns "not proven" and does not prune.

## Why the disjunction is essential

If one geometric choice permits `f = 0` and another permits `f = 2`, the
exact union is `{0, 2}`, not the interval `[0, 2]`. Convexifying these
alternatives would introduce `f = 1`, a behavior that neither alternative
allows. Therefore discrete elimination must preserve a union or an exactly
equivalent nonconvex representation.

## Current limitations

- Discrete domains are represented by values observed in entries, not by a
  symbolic domain object.
- The factor is an explicit table; entry count can grow exponentially.
- Composition currently forms the compatible entry cross-product.
- Arithmetic leaves are unions of convex polyhedra; Fourier-Motzkin may
  generate exponentially many inequalities.
- General geometric equivalence, routing obligations, tunnel pairing,
  connectivity partitions, and Builderment piece semantics are not yet
  encoded.
- No tensor contraction planner or Euclidean/Arithmetic Tensor Geometry
  complexity bound is implemented yet.

## Tests

The unit tests verify that composition joins shared discrete variables,
discrete elimination preserves disconnected arithmetic alternatives,
arithmetic projection acts independently on each entry, and duplicate
discrete entries union their leaves. These are algebraic semantics tests,
not claims about actual Builderment splitter rules.
