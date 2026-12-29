# Fixed-Layout Builderment Flow Composition

This prototype fixes the physical layout and derives its exact arithmetic
network from the pinned Builderment reference implementation.

## Construction

For each tile p and commodity c, introduce a total inflow variable x[p,c].
For each directed tile link p→q, introduce a shared edge variable f[p,q,c].
For each drained output port, introduce a sink variable z[p,d,c].

Each tile contributes local constraints:

- Conservation: x[p,c] = source[p,c] + sum of incoming edge flows.
- Nonnegativity: all tile totals and edge/sink flows are nonnegative.
- Capacity: sum over commodities of x[p,c] is at most one belt.
- Routing: every connected outgoing link or sink receives its share of the
  tile's total flow.
- Splitter rule: for a splitter with k connected outputs, each output gets
  exactly 1/k of every commodity.
- No-stuck condition: a tile with no outgoing connection must carry zero flow.

Adjacent tile factors share the same edge-flow variables. Composing the local
polyhedra therefore produces the global steady-state flow equations. Internal
tile and link variables are then projected away, leaving only sink-flow
variables.

The implementation also checks the exact rational matrix I-A for
nonsingularity. A singular closed flow class is rejected, matching the
reference simulator's "no steady state" behavior.

## Validation

The tests construct a two-stage splitter network with four sinks. The first
splitter divides its input into two equal branches; one branch drains directly
and the other enters a second three-way splitter. The factorized relation
must reproduce the exact reference outputs 1/2, 1/6, 1/6, and 1/6.

Additional tests reject an incorrect output vector, a sinkless directed cycle,
and positive flow entering a dead-end tile.

## Limitations

- The layout is fixed; no grid placement or connection search is performed.
- The reference snapshot supplies link construction and splitter semantics.
- The global non-idle-piece condition is not encoded as a closed polyhedral
  inequality; exact reference checking remains necessary for complete layout
  validity.
- The method is exact but Fourier-Motzkin projection can grow exponentially.
- Tunnel reach is represented through the reference's already-resolved links;
  choosing tunnel pairs remains a discrete geometry problem.
- This prototype does not yet retain layout witnesses or support exhaustive
  enumeration of multiple physical layouts.
