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

A more specific read-only inspection of `tools/longrun/woabj/woabj.cpp`
and `tools/longrun/woabj/collect.py` separates two experiments that must not
be conflated:

- **W17 (width 17):** the collector expects all 512 parts of
  `--fshard k/512 --fshardlayer 6` (with a documented re-split to 4096 where
  needed). The six forward-layer counts are 6, 62, 531, 4,830, 51,440, and
  594,415. This is the documented full 512-part coverage experiment.
- **W18 (width 18):** the collector separately defines one control command:
  `mitm 3 3 18 4 6 --mirror --batch 2000000 --fshard 405/512 --fshardlayer 6 --time 18000 --recheck 1000 --maxhits 50`.
  It expects a W18 result header and the same forward-layer count check. This
  is a single shard (405 of 512), not evidence that all 512 W18 shards were
  completed.

The W18 hit artifact `tools/longrun/woabj/woabk_hits_W18_p405.txt` contains
two candidate grids from that 405/512 shard. The collector requires each
candidate to pass exact checking before calling the control a pass; the
standalone hit file alone does not establish that verdict. The source comment
for `--fshard` says the union over all shard indices covers every layout,
while states reachable from multiple parts are joined in each part. Thus the
shards partition forward-layer source states, not disjoint semantic flow
families, and downstream reachability/join work may overlap. The
`--batch` option separately chunks the final forward layer for indexed
joining; it is a memory/work scheduling control.

The previously discussed 602,418 six-column partial-configuration count is
not identified by these source artifacts as either the W17 count or the W18
count. The committed W17 collector expects 594,415 at forward layer 6. The
difference must remain unresolved until the exact run command/log and the
definition of "merged six-column configuration" are matched. The user's
recollection that the 1/512 observation came from the newer W18 balancer
solve is plausible and now the leading hypothesis, but the available
repository artifacts document only the W18 405/512 control—not a full W18
512-shard campaign.

A storage/logistic-building change may have altered the generated
configurations or model constraints. The inspected W18 hit grids use the
woabk tile alphabet `B0..B3`, `S0..S3`, `I1/O1`, and `I3/O3`; the
available files do not yet establish how the newly added storage building
was represented in the corresponding solve. Do not attribute the W18
configuration counts to a storage-specific effect until its encoding and
the exact solve artifacts are located.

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
