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

## Validation and first benchmark

The 2×2 test independently enumerates all 648 port-compatible belt/splitter
assignments and checks them with the pinned reference verifier. The
integrated search returns exactly the same set of valid layouts.

The first CI benchmark on this instance reported:
- 58 search nodes and 57 branch decisions;
- 24 complete assignments sent to the exact checker;
- 8 exact rejections after the relaxations passed;
- 14 reachability failures;
- 25 piece-choice removals;
- 44 max-flow calls and 44 exact LP-relaxation calls;
- zero max-flow or LP failures and zero memo hits.

Thus the search reduced exact leaf checks from 648 naive candidates to 24
(96.3% fewer) and visited 58 nodes. In this particular tiny case, the
reachability propagators did the pruning; max-flow and LP were called but did
not reject a state. The eight exact rejections also show why the final exact
Builderment checker remains necessary: the relaxations do not encode the
splitter's exact equal-share behavior.

This is a correctness/performance microbenchmark only. It does not predict
scaling to the large Builderment instances.

This is a correctness milestone, not a performance claim. The next
experiments should compare nodes, propagator calls, prunes, and runtime
against the naive enumerator on progressively larger tiny instances.
