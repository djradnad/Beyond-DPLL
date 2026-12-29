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

## Underground first-exit semantics

For an entrance candidate I_d at p and an exit candidate O_d at q, the
connection is possible when every intermediate tile has at least one
remaining choice other than O_d. It is forced when the entrance and exit are
fixed and no intermediate domain contains O_d. This matches the reference's
first same-direction exit rule and permits multiple entrances to share an
exit.

## Incremental update

When a tile domain shrinks, only its four outgoing directed surface edges,
the four reverse-oriented edges from its neighbors, and underground
candidates whose entrance-to-exit segment contains that cell are recomputed.
The segment-to-candidate reverse index is built once. Slow full-recomputation
methods are retained as differential oracles.

## Tests

- Compare possible/forced distinctions on ambiguous domains.
- Apply 100 deterministic random domain restrictions on an 8×6 grid and
  compare every cached edge against full recomputation after each update.
- Verify singleton-domain surface and underground links against the pinned Builderment `Design.links`.
- Verify ambiguous first-exit candidates become forced when intermediate domains exclude an earlier exit.
- Assert that the incremental cache performs substantially fewer edge
  recomputations than rescanning the entire grid after every update.

## Current limitations

- Surface and first-exit underground candidates are cached; external ports and machine connectors are not.
- No external input/output port edges or machine connectors.
- The cache does not yet maintain reachability, max-flow, or LP rows itself.
- It is a reusable topology primitive, not yet integrated into an end-to-end
  search engine.
