# Existing Builderment Solver: Profiling Findings

## Data source and scope

The measurements below are from
`buildermentSim/ownsolver/tests/race_own_f557072.jsonl` and
`race_f557072_table.md`, tied to the historical solver race. They are not a
fresh run of the current branch and should be treated as a baseline snapshot.

The race contains 108 cases with a 30-second per-case timeout. The custom
solver was FOUND on 33, proved INFEASIBLE on 31, and returned UNKNOWN on 44.
Its PAR-2 was 2775 seconds, versus 854 for CP-SAT and 1016 for Kissat.

## Aggregate work counters

The JSONL records expose the custom solver's main counters. Summed over all
108 cases:

| Counter | Total |
|---|---:|
| Search nodes | 4,595,471 |
| LP checks | 4,344,756 |
| LP exact-certificate prunes | 598,178 |
| LP warm-feasible returns | 2,726,163 |
| Interval-bound propagation calls | 5,775,398 |
| Interval-bound contradictions | 1,105,571 |
| Zero-flow structural filters | 374,841 |

The LP warm counter is about 62.7% of LP calls. These calls still require
constructing the candidate LP rows and checking the previous solution; they
avoid running the simplex only after the current LP has already been rebuilt.
The exact-certificate prune counter is about 13.8% of LP calls.

The bound propagator is invoked about 1.26 times per search node across this
race. LP checks occur about 0.95 times per node. This is substantial repeated
reasoning, not a rare expensive fallback.

By status:

| Status | Cases | Nodes | LP checks | Bound calls |
|---|---:|---:|---:|---:|
| FOUND | 33 | 409,292 | 393,665 | 540,535 |
| INFEASIBLE | 31 | 534,275 | 461,998 | 638,350 |
| UNKNOWN | 44 | 3,651,904 | 3,489,093 | 4,596,513 |

Most of the total work is concentrated in timeout/UNKNOWN cases, as expected.

## Code-level explanation

In `bmown.cpp`, `lp_check` rebuilds a substantial part of the relaxation on
each invocation:

1. It scans tile domains to reconstruct possible surface links.
2. It scans possible underground entrances/exits and channel cells.
3. It numbers per-commodity flow variables.
4. It reconstructs conservation, capacity, and forced-splitter rows.
5. Only after this work does it test whether the previous LP solution is
   still feasible and can be reused.

The source also runs `flow_lb`, `flow_ub`, and `flow_relax` at propagation
fixpoints. The latter rebuilds possible links and runs max-flow checks for
the aggregate and, for multiple commodities, individual commodities.
`bounds_prop` repeatedly scans the LP rows to tighten integer interval
bounds and can run up to 200 passes per invocation.

This identifies a concrete source of repeated work: the same evolving
possible-link graph and related flow structure are rediscovered by multiple
propagators. They share some information, but do not all consume one
incrementally maintained arithmetic/network object.

## Hard-case shape matters

The race includes both high-node and high-cost-per-node cases.

Examples:
- `mix3:2 5x4`: 338,720 nodes, 277,200 LP checks, 372,390 bound calls,
  30-second timeout.
- `2:2 8x2`: 322,166 nodes, 264,053 LP checks, 373,688 bound calls,
  24.3 seconds to prove infeasible.
- `3:3 8x4`: 71,136 nodes, 72,114 LP checks, 89,953 bound calls,
  30-second timeout.

So we need two separate optimizations:
- reduce the number of search states/conflicts by stronger equivalence,
  dominance, and decomposition;
- reduce the cost of each state by reusing structural and arithmetic work.

The first alone may not fix high per-node costs; the second alone will not
solve the huge UNKNOWN families.

## Experiments this motivates

1. Maintain a canonical possible-link/tunnel graph incrementally as tile
   domains shrink; make reachability, max-flow, LP, and bounds consume it.
2. Build a root/superset flow model once and update variable bounds and
   enforcement conditions, rather than rebuilding all LP rows at each node.
3. Cache exact arithmetic substructures by boundary signature and reuse them
   across equivalent partial layouts.
4. Measure LP row count, variable count, presolve reductions, simplex calls,
   certificate success, warm reuse, and wall time separately.
5. Compare conflict count and unique semantic states before/after each
   optimization; do not treat a faster LP alone as proof of better search.

## Research implication

This profile supports the joint spatial/arithmetic approach. The biggest
opportunity is not simply replacing CDCL: the current solver already uses
CDCL by default. It is to reduce the repeated reconstruction of related
network and flow information, and to merge partial states that have the same
future-relevant boundary behavior.
