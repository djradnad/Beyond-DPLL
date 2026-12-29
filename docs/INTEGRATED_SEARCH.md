# Integrated Tiny-Grid Builderment Search

This is the first end-to-end search loop that composes the new propagators.

## Search loop

For a fixed grid and one input/output port pair, the solver:

1. Enforces exact port-direction compatibility on tile domains.
2. Runs source-to-sink cell reachability and per-piece forced-choice support.
3. Runs exact aggregate max-flow over the possible topology.
4. Runs exact rational multi-commodity flow relaxation.
5. Memoizes the propagated domain state.
6. Branches on a smallest remaining tile domain, preferring high-degree cells.
7. At complete assignments, calls the pinned independent Builderment checker.

Every propagator before the leaf is a necessary condition over an
over-approximation. It may fail to prune an impossible state, but it must not
remove a reference-valid layout. The exact checker remains the final
authority.

The topology's reversible trail is used around every branch, so backtracking
restores domain and link state without rebuilding the grid.

## Current scope

- Fixed small rectangular grid.
- One input port, one output port, one commodity.
- Belt and splitter tile domains in the current exhaustive test.
- Underground topology is supported by the propagators, but not yet covered
  by the end-to-end search differential fixture.
- No machine footprints, multiple input/output ports, multi-commodity exact
  leaf verification, objective optimization, or generalized learned clauses.

## Validation

The 2×2 test independently enumerates every port-compatible belt/splitter
layout and checks it with the pinned reference verifier. The integrated
search must return exactly the same set of valid layouts. It also checks
search-state restoration and early stopping after one solution.

This is a correctness milestone, not a performance claim. The next
experiments should compare nodes, propagator calls, prunes, and runtime
against the naive enumerator on progressively larger tiny instances.
