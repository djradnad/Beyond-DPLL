# Arithmetic Tensor Geometry: Research Specification

**Status:** foundational research hypothesis; not yet a settled formalism or implemented solver.

## 1. Why this belongs at the center

Beyond-DPLL is driven first by Builderment. Its difficulty is not just Boolean choice: physical geometry determines legal ports and routes; those determine a network; the network carries exact rational flows; and global flow behavior can constrain which geometries are viable. Machines, arms, tunnels, capacities, and cycles introduce further interactions.

The central research opportunity is to represent these interacting structures in one compositional mathematical framework rather than treating geometry, discrete search, and arithmetic as mostly separate stages.

The phrase Arithmetic Tensor Geometry is retained as the name of this research direction. This document proposes a concrete formalization to test; it does not presume that this proposal exhausts or replaces the user's intended meaning of the term.

## 2. Candidate mathematical object: geometry-indexed mixed factors

A local factor is indexed by a finite collection of discrete variables describing local structure, such as cell occupancy, piece identity, orientation, footprint choices, port presence/type/direction, local connection decisions, routing choices, and machine/arm configuration.

For each assignment to those discrete indices, the factor carries an exact arithmetic relation over rational flow variables and other symbolic quantities required by the domain.

A useful first prototype is therefore a tensor of relations:

- tensor indices encode discrete geometric/topological choices;
- each tensor entry is a relation over rational-valued flow variables;
- a relation may be a finite union of rational polyhedra, not merely one convex polyhedron, because discrete alternatives and projection can produce non-convex unions.

This is a candidate representation. It must be compared with ordinary factor graphs, decision diagrams with arithmetic leaves, and hybrid CP/SMT encodings.

## 3. Candidate operations

### Factor composition / tensor product

Combine local factors by joining assignments on shared discrete indices and conjoining their arithmetic relations. Shared port or stream names must denote exactly the same semantic quantity.

### Discrete-index contraction

Eliminate an internal discrete choice by taking the union of the resulting alternatives. Do not silently replace a union of polyhedra with its convex hull: that can introduce impossible intermediate behaviors and make pruning unsound.

### Arithmetic-variable elimination

Existentially eliminate internal rational variables from the joined relation. Fourier-Motzkin elimination is an exact small-instance baseline for linear rational inequalities, but its output can grow rapidly. Alternative exact polyhedral algorithms and sparse elimination orders should be evaluated.

### Boundary extraction

Retain only variables and obligations through which the unprocessed geometry can interact with the processed region: exposed ports, routing endpoints, connectivity state, flow variables, capacities, machine/arm obligations, and global resources.

### Canonicalization and equivalence

Canonicalize only when the representation proves equality of the complete future-facing behavior. A hash or local geometric resemblance is not a proof of equivalence.

## 4. Why tensor contraction order matters

Different elimination orders create different intermediate objects. This connects the research to tensor-network contraction, variable elimination, graph separators, treewidth, and frontier dynamic programming.

The research question is not simply whether tensor notation is expressive. It is whether geometry-aware contraction orders can keep intermediate relation unions and polyhedral descriptions compact while preserving exact behavior.

Candidate heuristics include minimizing live boundary variables; accounting for long-range tunnel edges before choosing a separator; estimating discrete alternatives and polyhedral facets created by elimination; delaying elimination of variables participating in cycles or high-connectivity regions; and adapting between spatial sweeps, graph separators, and bidirectional construction.

All heuristics must be benchmarked against exhaustive small cases and fixed resource budgets.

## 5. Builderment-specific semantics are non-negotiable

The mathematical factors must be derived from Builderment's actual rules. Do not substitute splitter behavior from Shapez, Satisfactory, or Factorio.

In particular, splitter behavior must be specified from the Builderment reference implementation and verified with small fixtures. The same applies to belt connections, underground routing, machine ports, arms, capacities, and cycles.

An algebraically feasible assignment is not a valid design unless its discrete geometry and routing are physically realizable.

## 6. Correctness obligations

For every factor and operation, specify its exact input/output semantics; whether it preserves the full set of completions or only a relaxation; how discrete alternatives are represented; how rational equalities and inequalities remain exact; what information remains on the boundary; and how a result can be independently verified.

A convex relaxation may guide search, but it must never be confused with an exact feasibility result. A timeout or resource cutoff yields UNKNOWN, not UNSAT.

## 7. Initial experiments

### E1 — Tiny factor contraction

Create hand-verifiable Builderment micro-instances using explicitly specified piece rules. Compare direct exhaustive enumeration with tensor/factor contraction and confirm identical completion sets.

### E2 — Mixed discrete/rational relation

Represent discrete piece/connection alternatives whose flow behavior is a union of rational polyhedra. Verify that discrete elimination preserves the union rather than taking an unsafe convex hull.

### E3 — Geometry-aware elimination order

Compare row/column sweeps, graph-separator orders, min-fill, and a geometry-plus-polyhedral-cost heuristic. Record peak live boundary size, number of alternatives, inequality count, memory, and runtime.

### E4 — Cycles and long-range routing

Test whether the boundary state remains sufficient when a cycle or tunnel crosses the decomposition boundary. Search for counterexamples exhaustively on tiny boards.

### E5 — Bidirectional contraction

Build partial factor networks from multiple fronts and join them on compatible canonical boundary relations. Compare with one-directional contraction and the existing woabj approach.

## 8. Relationship to current prototype

The current finite-interface, affine, and polyhedral modules are useful primitives, but they are not yet an Arithmetic Tensor Geometry implementation.

The next architecture should avoid treating one convex polyhedron as the complete state for a region. It needs a representation for discrete-indexed alternatives and exact arithmetic relations, together with explicit geometric and routing semantics.

## 9. Success criteria

A successful foundational architecture should preserve Builderment's exact physical and flow semantics; represent arbitrary rational flow values without enumerating fractions; compose geometry and arithmetic before a complete layout is fixed; preserve non-convex discrete alternatives exactly; support sound equivalence, dominance, and bidirectional joins; provide independently checkable feasible and exhaustive results; and demonstrate measurable benefits against existing Builderment solvers and relevant SMT/CP/tensor-network baselines.

Generality beyond Builderment is a valuable secondary outcome, not a reason to dilute the primary model.
