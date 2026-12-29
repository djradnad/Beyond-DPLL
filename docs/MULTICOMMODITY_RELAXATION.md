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
exact Fourier-Motzkin elimination. If the projection is empty, the topology
state is impossible.

## Why this is still a relaxation

It treats every individually possible link as simultaneously available,
allows arbitrary splitting among outgoing links, ignores conditional
correlations between tile choices, and does not enforce non-idle pieces.
It is therefore an optimistic superset of the actual Builderment flow set.
An infeasibility proof is safe; feasibility is inconclusive.

## What it adds beyond aggregate max-flow

A single-commodity max-flow can exchange commodities. For example, two
disconnected paths may each carry one unit, while the required commodities
are crossed between the two sinks. Aggregate max-flow sees two units of
capacity and passes. The multi-commodity equations preserve commodity
identity and prove the state impossible.

The tests include this crossed-demand example, shared capacity across
commodities, exact rational flows, and disconnected topology.

## Cost and next step

Fourier-Motzkin can grow exponentially. This is intended as a stronger,
more expensive propagator after cheap topology and max-flow checks. The next
optimization is incremental row construction/caching keyed by the topology
signature, and eventually conditional rows for forced splitter behavior.
