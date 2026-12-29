# Exact Multi-Commodity Flow Relaxation

This prototype adds a stronger necessary condition than aggregate max-flow.
It uses the same cached possible-link graph but keeps each commodity's
conservation equations separate.

For every possible directed surface or underground link e and commodity c,
introduce a nonnegative rational flow f[e,c]. For each tile p and commodity c:

`source[p,c] + sum(incoming f[e,c]) = sink[p,c] + sum(outgoing f[e,c])`

The shared tile capacity is:

`sum_c(source[p,c] + sum(incoming f[e,c])) <= 1`

The complete rational linear system is projected to zero variables using
exact Fourier-Motzkin elimination with a min-product variable ordering and
dominated-row removal. If the projection is empty, the topology
state is impossible.

## Why this is still a relaxation

It treats every individually possible link as simultaneously available,
ignores conditional correlations between tile choices, and does not enforce
non-idle pieces. For a splitter whose tile choice is fixed and which has at
least one forced internal output, it now enforces equal flow on all forced
outputs and bounds every optional output by that common share. This is a
sound relaxation of the rule that each connected output receives the same
share. It still does not encode the complete discrete subset of connected
outputs or count external sink ports in the splitter denominator.
It is therefore an optimistic superset of the actual Builderment flow set.
An infeasibility proof is safe; feasibility is inconclusive.

## What it adds beyond aggregate max-flow

A single-commodity max-flow can exchange commodities. For example, two
disconnected paths may each carry one unit, while the required commodities
are crossed between the two sinks. Aggregate max-flow sees two units of
capacity and passes. The multi-commodity equations preserve commodity
identity and prove the state impossible.

The tests include this crossed-demand example, shared capacity across
commodities, exact rational flows, disconnected topology, and a fixed
splitter whose undrained branch is detected by forced-output equality.

## Cost and next step

Fourier-Motzkin can still grow exponentially. Min-product ordering reduces
avoidable intermediate growth but is only a heuristic. This is intended as a
stronger, more expensive propagator after cheap topology and max-flow checks.
Next optimizations include measuring peak row counts, incremental row
construction/caching keyed by topology signature, and exact conditional rows
for the full splitter output subset, including external ports.
