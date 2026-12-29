# Builderment Baseline: Existing Solver Portfolio

This note records the initial read-only baseline inspection for Beyond-DPLL.
The source repository is `djradnad/buildermentSim`; no files there are modified
by this project.

## Existing approaches are a portfolio, not one solver

The source tree contains multiple approaches with overlapping objectives:

- `ownsolver/bmown.cpp`: custom finite-domain tile search with CDCL, domain
  propagation, reachability, flow bounds, max-flow and LP reasoning.
- `bmsolver/model.py` and `bmsolver/satnet.py`: CP-SAT and direct-CNF
  encodings of window-layout feasibility.
- `bmsolver/colreach.py`: finite boundary-state reachability across columns.
- `tools/longrun/woabj/woabj.cpp`: bidirectional structural search with
  open eastward streams, exact rational transfer calculations, capacity
  summaries, canonicalized subspaces and indexed joins.
- Other tools include layout improvement, composition, strip proofs and
  module/routing searches. They are alternative approaches in some cases,
  not necessarily stages in one integrated pipeline.

## Historical 108-case race

The checked-in record `ownsolver/tests/race_f557072_table.md` reports a
30-second timeout per run across 108 known-answer cases:

| Solver | FOUND | INFEASIBLE | UNKNOWN | PAR-2 seconds |
|---|---:|---:|---:|---:|
| custom `own` | 33 | 31 | 44 | 2775 |
| CP-SAT | 40 | 57 | 11 | 854 |
| Kissat | 40 | 58 | 10 | 1016 |

There were no reported status contradictions between the solvers in this
race. These figures are a historical baseline, not a fresh benchmark of the
current default branches or build configurations. The race includes multiple
problem families, and the overall result does not mean CP-SAT or Kissat is
better on every individual instance.

The table also includes instances where the custom solver was much slower,
including some UNSAT cases. This reinforces the need to measure search
reduction, not only propagation micro-optimizations.

## Architectural observations from source inspection

### 1. Different solvers expose different strengths

The race shows that the custom domain-specific propagators are not enough to
win broadly against the CP-SAT/CNF encodings. The bidirectional solver, in
contrast, uses a fundamentally different state abstraction: it summarizes
open streams and exact rational transfer behavior at a cut.

A new architecture should preserve the strengths of each as comparison
baselines rather than assume one is the foundation for all future work.

### 2. Arithmetic is already used to prune structural search

In `bmown.cpp`, possible links and flow variables are constructed from the
current tile domains. Flow upper bounds, interval bounds, max-flow and LP
reasoning can eliminate tile choices. The LP is a relaxation; its proposed
infeasibility is checked using exact arithmetic before pruning. This is a
valuable correctness pattern.

### 3. The bidirectional solver's state is richer than a Boolean frontier

The `woabj` state includes geometric boundary conditions, tunnel obligations,
open-stream transfer vectors, canonicalized subspaces, positive-support masks
and capacity vectors. It is therefore a good source of ideas for a joint
spatial/arithmetic interface, but its state schema must be studied carefully
before any field is discarded.

### 4. Avoid duplicate work across alternative solvers

The existing repository has multiple approaches that solve overlapping
subproblems. Beyond-DPLL should first identify common instance families,
shared semantics and proof outputs. It should not blindly combine all code
paths into one larger solver. An adaptive portfolio may remain useful even
if a unified state representation is developed.

## Immediate experiments

1. Preserve a machine-readable copy of the historical race summary and label
   it historical.
2. Build small exhaustive fixtures for interface composition and projection.
3. Compare exact branch enumeration against convex-hull relaxation on a
   deliberately disconnected arithmetic relation.
4. Add conservative redundancy pruning and count exactly how many branches it
   removes.
5. Only then connect actual Builderment piece factors, using the reference
   implementation and its exact verifier for semantics.

## Correctness boundary

The current disjunctive polyhedral prototype is generic mathematics. Its tests
do not assert actual Builderment splitter behavior. Builderment semantics
must be encoded from the reference implementation and validated independently.
