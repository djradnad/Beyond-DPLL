# Incremental Builderment Surface Topology

The historical custom-solver profile shows repeated construction of the
possible-link graph by flow lower bounds, upper bounds, max-flow, and LP
propagation. This module tests a shared incremental cache for the surface
part of that graph.

## Edge semantics

For each directed adjacent pair p --d--> q:

- possible: at least one remaining piece at p pushes in d and at least one
  remaining piece at q accepts flow moving in d;
- forced: every remaining piece choice at p pushes in d and every remaining
  choice at q accepts in d;
- impossible: no compatible source/target pair remains.

These predicates use the pinned Builderment `push_dirs` and `accepts`
functions, not generic belt-game assumptions.

## Incremental update

When a tile domain shrinks, only its four outgoing directed edges and the
four reverse-oriented edges from its neighbors can change. The cache
recomputes those incident edges and returns the status changes. A slow
full-recomputation method is retained as a differential oracle.

## Tests

- Compare possible/forced distinctions on ambiguous domains.
- Apply 100 deterministic random domain restrictions on an 8×6 grid and
  compare every cached edge against full recomputation after each update.
- Verify singleton-domain links against the pinned Builderment `Design.links`.
- Assert that the incremental cache performs substantially fewer edge
  recomputations than rescanning the entire grid after every update.

## Current limitations

- Surface links only; underground first-exit pairing is not yet cached.
- No external input/output port edges or machine connectors.
- The cache does not yet maintain reachability, max-flow, or LP rows itself.
- It is a reusable topology primitive, not yet integrated into an end-to-end
  search engine.
