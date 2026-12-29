# Max-Flow Relaxation over Cached Builderment Topology

This prototype reuses the incrementally maintained possible-link graph to
perform an aggregate single-commodity max-flow check.

## Construction

Each tile is split into an in-node and an out-node with an arc of capacity
one belt. Every possible surface or first-exit underground link becomes an
arc from the source tile's out-node to the target tile's in-node. External
input supplies connect to tile in-nodes; output demands connect from tile
out-nodes to the sink.

All capacities and augmentations use exact rational arithmetic.

## Why this is a relaxation

The graph intentionally ignores several Builderment restrictions:

- possible links are treated as simultaneously available, even if they
  depend on mutually exclusive tile choices;
- a splitter may distribute arbitrarily among its possible outputs instead
  of equally among the outputs that are actually connected;
- commodities are aggregated into one fungible flow.

These choices enlarge the feasible set. Therefore:
- if max-flow is below the required output total, the layout-domain state is
  safely impossible;
- if max-flow meets demand, no exact feasibility conclusion follows.

This mirrors the role of the current solver's max-flow propagator: a cheap,
sound necessary condition, not a complete Builderment flow solver.

## Tests

The tests cover a simple path, a shared one-belt bottleneck, underground
connectivity, exact fractional supply, and a splitter fixture where the
relaxation deliberately accepts a flow that the exact game rule would split
equally. That last test verifies that the relaxation is weak in the intended
direction rather than accidentally enforcing an incorrect splitter model.
