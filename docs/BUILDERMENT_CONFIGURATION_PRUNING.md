# Builderment Configuration and Size Pruning

## Why this is a separate optimization target

A large search can spend substantial work generating flow-compatible partial
configurations, grouping them into batches or piles, and only later attempting
physical realization. These are different objects and should be measured
separately:

- **Flow configuration:** an exact arithmetic assignment or relation among
  streams.
- **Partial configuration:** a flow/topology state with a particular exposed
  boundary and unresolved obligations.
- **Pile or shard:** a workload partition used to schedule or batch partial
  configurations. It is not automatically a semantic equivalence class.
- **Realized layout:** a concrete Builderment arrangement satisfying the
  actual piece, routing, and flow rules.

Reducing the number of piles is not necessarily the same as reducing the
underlying search. The primary target is the number and complexity of distinct
partial configurations that survive sound pruning. Piles should then be formed
from that reduced set.

## Initial workload observation

A previously discussed run produced 602,418 merged six-column partial
configurations distributed across 512 piles (about 1,177 per pile on average).
The piles were described as mixed collections rather than separate flow
families, and only 2 of the 512 had been searched at that point. Treat these
as historical workload observations, not a current benchmark.

This distinction matters: a pile should not be treated as a semantic
configuration class unless its construction proves that property.

A more specific read-only inspection of `tools/longrun/woabj/woabj.cpp` and
`tools/longrun/woabj/collect.py` found a W17 experiment with 512 parts:
`--fshard k/512 --fshardlayer 6`. The expansion loop assigns source states
from that forward layer by their index modulo 512. The source comment says
the union of shards covers every layout and that states reachable from several
parts are joined in each part. Thus these 512 parts are not 512 disjoint flow
families; they are a workload partition over forward-layer source states, with
possible overlap in downstream reachable states and join work. The same
implementation's `--batch` option breaks the last forward layer into bounded
batches for indexed joining; it is also a memory/work scheduling control.

The W17 collector records expected forward-layer counts of
6, 62, 531, 4,830, 51,440, and 594,415. That last count differs from the
historical 602,418 six-column count above. I therefore have not assumed they
refer to the same exact run. Matching the original command and logs is a
necessary next step before attributing the 602,418 count to this W17 sharding
scheme.

## Candidate pruning layers

The intended architecture is a sequence of increasingly expensive necessary
tests. A configuration rejected by any sound layer is impossible to realize;
a configuration that passes is only a candidate, not a proven layout.

1. **Arithmetic feasibility.** Check exact rational conservation, capacities,
   machine-rate relations, and any other purely algebraic conditions. Preserve
   disjunctions exactly; do not convexify disconnected alternatives.
2. **Topology and interface feasibility.** Check whether required positive
   streams can be supported by available ports, connectivity, and unresolved
   routing/tunnel obligations. The exact rules must come from BuildermentSim.
3. **Geometric lower bounds.** Derive necessary bounds for a requested width,
   height, or area from piece footprints, port placement, boundary crossings,
   routing distance, and other proven geometric requirements.
4. **Boundary-state compatibility.** Compare the partial configuration's
   complete future-facing interface against what the remaining region can
   supply. This is where exact factor composition and elimination may help.
5. **Concrete realization.** Invoke the existing realization/search procedure
   only for candidates that survive the cheaper necessary tests.

Passing a relaxation never proves realizability. Failing a sound necessary
condition does prove non-realizability for the modeled size and semantics.

## Size-feasibility envelopes

For each canonical partial configuration, investigate a lower-bound function
or Pareto set over dimensions, for example minimum feasible height as a
function of width, or nondominated (width, height) lower-bound pairs.

The bounds should be derived from independently checkable obligations:
- minimum cells consumed by mandatory machine or special-piece footprints;
- minimum number and placement of boundary ports needed by positive-flow
  connections;
- cut-capacity requirements across each relevant geometric separator;
- minimum routing span implied by endpoint separation and obstacles;
- compatibility constraints between tunnel endpoints and other occupied
  cells;
- row/column occupancy and orientation restrictions, once confirmed from the
  reference implementation.

Do not assume that these bounds are additive. Overlapping footprints and
shared routing may satisfy several obligations with the same cells. Any
combined bound needs a proof that it does not double-count shared resources.

## Safe equivalence and dominance

Two partial configurations may be merged only when their future behavior is
identical under every allowed continuation, or when a proven simulation/
dominance relation establishes that one covers the other's continuations.

A candidate canonical boundary signature should retain every item that can
affect the outside:
- exposed ports, direction, type, and location;
- connectivity among exposed ports;
- open exact-rational stream relations, not just one sampled flow vector;
- remaining capacity and machine-rate obligations;
- unresolved tunnel endpoints and their matching constraints;
- machine/arm geometry and other outstanding placement obligations;
- the dimensions and coordinate frame relevant to future placement.

For existential feasibility, internal geometric witnesses may sometimes be
forgotten after proving they have no effect beyond the retained interface.
For enumerating distinct layouts, counting them, or optimizing a layout-
dependent objective, provenance and multiplicity must be retained separately.
A semantic merge must not silently erase those witnesses.

## Experimental proof protocol

1. Select small Builderment instances and dimensions where exhaustive
   realization is tractable.
2. Generate the unpruned partial configurations and record counts at every
   stage, including before and after canonicalization and pile formation.
3. Apply one proposed pruning rule at a time and record exactly which states
   it removes and why.
4. For every removed state in the small test corpus, compare against exhaustive
   realization or a stronger independent checker. Any realizable removed
   state falsifies the rule.
5. For size bounds, enumerate small dimensions and compare predicted
   impossible/minimum-size regions with actual realization outcomes.
6. Measure both total configurations and expensive realization attempts;
   also record branch counts, exact arithmetic complexity, and peak memory.
7. Preserve witnesses/counterexamples and rerun them as regression tests.

The first useful deliverable is a count ledger that distinguishes raw flow
configurations, merged partial states, canonical boundary states, rejected
states by reason, realization attempts, and concrete layouts. Without that
ledger, a lower pile count could merely reflect a different batching policy.

## Current status

This is a research plan, not a claim that any Builderment configuration has
already been proven redundant or impossible at a given size. The exact
Builderment piece and routing semantics must be read from the reference
implementation and validated on micro-fixtures before a pruning rule is
implemented.
