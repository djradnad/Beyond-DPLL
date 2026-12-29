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
- `docs/BUILDERMENT_REFERENCE.md` — pinned, read-only Builderment semantics snapshot and provenance.
- `docs/BUILDERMENT_FLOW_COMPOSITION.md` — exact fixed-layout flow factor composition and reference comparisons.
- `docs/BUILDERMENT_PROFILE_FINDINGS.md` — quantified historical work counters and code-level bottleneck hypotheses.
- `docs/INCREMENTAL_TOPOLOGY.md` — incremental surface and first-exit underground link cache.
- `docs/MAXFLOW_RELAXATION.md` — exact aggregate max-flow relaxation and safety boundary.
- `docs/MULTICOMMODITY_RELAXATION.md` — exact commodity-preserving LP relaxation.
- `docs/ARITHMETIC_ELIMINATION.md` — min-product exact Fourier-Motzkin ordering and row dominance.
- `docs/BUILDERMENT_FACTOR_GRAPH.md` — surface-only spatial/arithmetic factor contraction.
- `docs/REACHABILITY_PROPAGATION.md` — cell-level source-to-sink pruning.
- `docs/PIECE_CHOICE_SUPPORT.md` — per-piece forced-choice reachability filtering.
- `docs/REVERSIBLE_TOPOLOGY_TRAIL.md` — reversible domain checkpoints and incremental edge restoration.
- `docs/INTEGRATED_SEARCH.md` — first end-to-end tiny-grid Builderment search.
- `experiments/README.md` — benchmark and experiment protocol.
- `src/beyonddpll/interfaces.py` — finite boundary-relation algebra and region-state catalog.
- `src/beyonddpll/affine.py` — exact rational affine relations for composing and projecting flow equations.
- `src/beyonddpll/polyhedral.py` — exact rational inequalities with Fourier-Motzkin projection.
- `src/beyonddpll/hybrid.py` — exact finite unions of polyhedra with conservative containment pruning.
- `src/beyonddpll/geometry.py` — finite geometry-indexed factors with exact arithmetic leaves.
- `src/beyonddpll/contraction.py` — weighted min-fill ordering and exact discrete bucket elimination.
- `src/beyonddpll/builderment_factors.py` — exact local B/S/I/O flow factors derived from the pinned Builderment rules.
- `src/beyonddpll/builderment_network.py` — exact composition of local tile flow equations for a fixed layout.
- `src/beyonddpll/topology.py` — incrementally maintained possible/forced surface and underground links.
- `src/beyonddpll/maxflow.py` — exact max-flow relaxation over the cached topology.
- `src/beyonddpll/relaxation.py` — exact rational multi-commodity flow relaxation over possible links.
- `src/beyonddpll/reachability.py` — sound removal of cells outside all possible source-to-sink paths.
- `src/beyonddpll/piece_support.py` — remove piece values that cannot lie on any source-to-sink path.
- `src/beyonddpll/search.py` — integrated reversible DFS with reachability, max-flow, rational LP relaxation, memoization, and exact leaf checking.
- `src/beyonddpll/builderment_factor_graph.py` — local Builderment tile/link factors contracted over spatial choices and exact rational flows.
- `tests/test_interfaces.py` — finite relation algebra tests.
- `tests/test_affine.py` — exact affine composition and elimination tests.
- `tests/test_polyhedral.py` — inequality projection and capacity-aware flow composition tests.
- `tests/test_hybrid.py` and `tests/test_geometry.py` — nonconvex union, strict containment, and mixed-factor algebra tests.
- `tests/test_contraction.py` — contraction-order equivalence and peak-table-size tests.
- `tests/test_builderment_factors.py` — local factor checks against the copied exact Builderment verifier.
- `tests/test_builderment_network.py` — multi-tile rational composition, sink-flow equality, and singular-cycle tests.
- `tests/test_topology.py` — randomized differential tests against full topology recomputation.
- `tests/test_maxflow.py` — capacity, tunnel, rational-flow, and safe-relaxation tests.
- `tests/test_relaxation.py` — multi-commodity conservation, shared capacity, and crossed-demand tests.
- `tests/test_reachability.py` — dead-cell, cycle, and tunnel-supported reachability tests.
- `tests/test_piece_support.py` — per-value support filtering, reversible trial counts, and tunnel-choice tests.
- `tests/test_topology_trail.py` — nested mark/restore and cache differential tests.
- `tests/test_search.py` — end-to-end solution-set equality against naive exhaustive enumeration.
- `tests/test_builderment_factor_graph.py` — surface factor contraction, splitter shares, and multi-commodity tests.

## Current status

**Stage 2 — exact boundary algebra; tensor architecture under formalization.** The repository now contains finite behavioral relations, exact rational affine equations and polyhedra, disjunctive arithmetic relations, geometry-indexed mixed factors, and min-fill discrete contraction. It now also carries a pinned read-only snapshot of the Builderment piece rules and exact flow checker, with local splitter factors tested against that reference. The fixed-layout flow composer now combines per-tile conservation and capacity relations across shared links, checks steady-state nonsingularity, and projects to exact sink flows. Historical race counters also quantify repeated LP and interval-bound work. An incremental surface-and-underground topology cache now maintains possible and forced links under domain shrinkage, including first-exit tunnel semantics. An exact aggregate max-flow relaxation consumes that cache and safely rejects states whose optimistic capacity is insufficient. A stronger exact multi-commodity LP relaxation preserves commodity identity, captures equal-flow relationships among forced outputs of fixed splitters, and can prove contradictions that aggregate max-flow misses. Source-to-sink reachability forces cells outside every possible route to empty, and a slower forced-choice filter removes unsupported piece orientations. The latter now uses reversible topology checkpoints, so trial assignments update and restore only incident surface/tunnel edges. The integrated grid search now supports multiple input/output ports, treats each input as a distinct commodity, and uses exact multi-commodity flow relaxation with min-product arithmetic elimination before branching; an experimental min-fill ordering is also available for comparison. A separate surface-only factor graph now contracts piece and link choices together with exact rational tile-flow relations, projecting arithmetic variables as soon as they leave the active factor frontier. It matches naive exhaustive enumeration on the 2×2 fixture and exercises commodity-specific pruning on a 4×2 two-input/two-output fixture. It is still not a full Builderment solver: larger benchmark families, machine connectors, provenance for exhaustive layout enumeration, and generalized conflict learning remain to be built.

## Naming

“Beyond-DPLL” is a working project name, not a claim that DPLL/CDCL has been surpassed.
