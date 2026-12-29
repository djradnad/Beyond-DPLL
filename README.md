# Beyond-DPLL

Research into alternative foundations for constraint solving, driven by spatial factory-design problems.

This project asks whether a solver can do better than the traditional pattern of repeatedly choosing a variable, propagating consequences, backtracking from conflicts, and learning clauses. The goal is not to assume that CDCL is obsolete; it is to investigate alternative representations and search architectures rigorously, with working implementations and reproducible evidence.

## Research driver: Builderment

Our first and most important design problem is the Builderment factory-layout domain. It combines several kinds of reasoning:

- **Spatial synthesis:** choose pieces, positions, orientations, and machine placements on a grid.
- **Topology and routing:** determine which ports connect, including nonlocal underground connections.
- **Exact flow:** satisfy conservation, splitter behavior, capacities, and steady-state circulation using exact rational arithmetic.
- **Physical realizability:** an algebraically valid flow is not enough; it must be carried by a realizable arrangement of pieces.
- **Mixed structure:** local geometry interacts with global connectivity, routing, and flow equations.

Builderment is the design driver, not merely a benchmark to add after a generic SAT solver exists. We will nevertheless test which ideas generalize to ordinary SAT and other structured constraint problems.

The existing `djradnad/buildermentSim` repository is a read-only research reference. This repository is the independent implementation workspace.

## Foundational research direction: Arithmetic Tensor Geometry

The primary research direction is a geometry-indexed mixed tensor/factor architecture: discrete indices describe physical and topological choices, while tensor entries carry exact rational relations over flows and other symbolic quantities. Composition joins shared geometric/port variables and arithmetic constraints; elimination removes internal discrete choices and rational variables while preserving exact unions of alternatives. Contraction order, boundary width, long-range routing, and polyhedral growth become central algorithmic concerns. This is a hypothesis under formalization, not a claim of an already completed tensor solver. See docs/ARITHMETIC_TENSOR_GEOMETRY.md.

Builderment semantics are authoritative. Splitter behavior and other piece rules must come from the Builderment model/reference implementation; other factory games are not substitutes.

## Initial research thesis

A promising direction is to search over **sets of possible boundary behaviors** of partial regions, rather than treating every partial layout as an unrelated assignment.

A region summary may need to capture, at minimum:

- exposed ports and their directions/types;
- unresolved routing obligations, including tunnel endpoints;
- connectivity relationships between exposed ports;
- exact flow totals and the algebraic relationships among open streams;
- deferred capacity constraints;
- machine/arm interface state and geometric obligations.

The key research question is whether such summaries can be made both:

1. **Sound and compositional:** replacing a partial region by its summary preserves exactly the completions relevant to the outside world.
2. **Compact:** equivalent or dominated summaries can be merged or discarded without losing solutions.

This is a hypothesis to test, not an established result.

## Research principles

1. Correctness before speed: every pruning, equivalence, and dominance rule needs a proof or a clearly stated restriction.
2. Separate finding from proving: finding one valid layout is different from proving unsatisfiability, optimality, or exhaustive coverage.
3. Exactness matters: use exact arithmetic for flow validation; do not let floating-point tolerances silently decide feasibility.
4. Compare fairly: record hardware, limits, instance definitions, solver versions, seeds, and whether a run found a solution or completed a proof.
5. Keep baselines: compare against the existing Builderment solvers and suitable established SAT/SMT/CP systems.
6. Negative results count: document failed ideas and the conditions under which they fail.
7. Preserve the reference repository: do not modify `buildermentSim` without separate explicit permission.

## Repository map

- `docs/RESEARCH_CHARTER.md` — scope, questions, and methodology.
- `docs/BUILDERMENT_MODEL.md` — domain semantics and modeling boundaries.
- `docs/INITIAL_HYPOTHESES.md` — falsifiable architectural hypotheses.
- `docs/ARITHMETIC_TENSOR_GEOMETRY.md` — candidate mathematical foundation and validation plan.
- `docs/BUILDERMENT_BASELINE.md` — read-only survey of the existing solver portfolio and historical race data.
- `docs/SPATIAL_ARITHMETIC_FACTORS.md` — executable mixed discrete/arithmetic factor prototype.
- `docs/CONTRACTION_ORDERING.md` — min-fill planning and variable-elimination experiments.
- `docs/BUILDERMENT_CONFIGURATION_PRUNING.md` — research plan for safely reducing partial configurations and deriving size-feasibility lower bounds.
- `docs/PROOF_CARRYING_PRUNING.md` — exact-size impossibility certificates and implication-based proof propagation.
- `experiments/README.md` — benchmark and experiment protocol.
- `src/beyonddpll/interfaces.py` — finite boundary-relation algebra and region-state catalog.
- `src/beyonddpll/affine.py` — exact rational affine relations for composing and projecting flow equations.
- `src/beyonddpll/polyhedral.py` — exact rational inequalities with Fourier-Motzkin projection.
- `src/beyonddpll/hybrid.py` — exact finite unions of polyhedra with conservative containment pruning.
- `src/beyonddpll/geometry.py` — finite geometry-indexed factors with exact arithmetic leaves.
- `src/beyonddpll/contraction.py` — weighted min-fill ordering and exact discrete bucket elimination.
- `src/beyonddpll/pruning.py` — proof-carrying, size-specific configuration pruning.
- `tests/test_interfaces.py` — finite relation algebra tests.
- `tests/test_affine.py` — exact affine composition and elimination tests.
- `tests/test_polyhedral.py` — inequality projection and capacity-aware flow composition tests.
- `tests/test_hybrid.py` and `tests/test_geometry.py` — nonconvex union, strict containment, and mixed-factor algebra tests.
- `tests/test_contraction.py` — contraction-order equivalence and peak-table-size tests.
- `tests/test_pruning.py` — implication closure, size scoping, and witness/proof consistency tests.

## Current status

**Stage 2 — exact boundary algebra; tensor architecture under formalization.** The repository contains finite behavioral relations, exact rational affine equations, exact rational polyhedra, finite unions of polyhedra with strict-Fourier-Motzkin containment checks, geometry-indexed mixed factors, a min-fill discrete contraction prototype, and an abstract proof ledger for configuration pruning, including supplied per-dimension minimum-size bounds. These are algebraic building blocks, not yet a Builderment solver. The proof ledger records caller-supplied claims; it does not discover Builderment-specific impossibility rules or verify their mathematical evidence. Explicit factor tables and Fourier-Motzkin can still grow exponentially; provenance needed for distinct-layout enumeration is not yet retained. The spatial/arithmetic factor prototype has been merged, and contraction ordering remains an experimental branch.

## Naming

“Beyond-DPLL” is a working project name, not a claim that DPLL/CDCL has been surpassed.
