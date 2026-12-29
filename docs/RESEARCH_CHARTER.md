# Research Charter

## Mission

Investigate whether a fundamentally different solving architecture can handle structured, spatial, mixed-domain constraint problems more effectively than a conventional DPLL/CDCL-centered approach.

The primary target is the Builderment factory-layout problem. The longer-term ambition is to discover reusable ideas for other structured synthesis and constraint-solving domains. Builderment-first is an explicit project priority; general-purpose SAT is a secondary research outcome.

We are not committing in advance to a single winning architecture. The project should maintain competing hypotheses, implement small prototypes, and let correctness arguments and experiments determine which directions survive.

## What success means

Success is not just finding a clever layout or winning one benchmark. We want evidence across several dimensions:

- **Correctness:** every returned solution passes an independent exact verifier.
- **Completeness where claimed:** an exhaustive result accounts for every legal possibility under a precisely stated model and bound.
- **Proof capability:** unsatisfiable and optimality claims have a checkable basis, not merely a timeout or an empty output.
- **Performance:** improvements are measured on fixed instances and compared with meaningful baselines.
- **Generality:** identify which architectural ideas depend on Builderment and which transfer to other domains.

## Problem classes

### Primary: spatial factory synthesis

A candidate design includes discrete physical choices (pieces, positions, orientations, machine configurations) and induced routing/flow behavior. Feasibility depends on both geometry and global behavior.

### Secondary: general constraint solving

Where practical, encode standard SAT/SMT/CP instances or generated structured problems to test whether the architecture has value outside the original domain. General-purpose SAT is an aspiration to investigate, not a requirement imposed on every early prototype.

## Architectural questions

1. Can partial regions be represented by summaries of their externally observable behavior?
2. What information must a summary retain to make composition sound?
3. Can summaries be canonicalized so different internal layouts with identical external behavior become one state?
4. Can a safe dominance relation remove summaries that can never lead to a better or additional relevant completion?
5. Can a solver combine frontier dynamic programming, graph decomposition, exact algebra, and constraint propagation adaptively?
6. Can search be organized around unresolved interactions or regions rather than individual Boolean decisions?
7. How should the architecture handle long-range links, cycles, machines, arms, and eventually limited 3D geometry?
8. What certificates can independently verify a solution, an infeasibility result, or exhaustive coverage?

## Method

For each proposed idea:

1. State the mathematical model and assumptions.
2. State a falsifiable hypothesis and predicted failure modes.
3. Build the smallest prototype that can test it.
4. Verify results independently.
5. Compare with a baseline on the same instances and resource limits.
6. Preserve raw measurements and record failures.
7. Promote an idea only when both its correctness story and empirical evidence justify it.

## Non-goals for the first milestone

- Rewriting every existing solver.
- Claiming a universal replacement for CDCL.
- Optimizing large instances before small-instance semantics are verified.
- Treating floating-point feasibility as proof of exact rational feasibility.
- Modifying the existing `buildermentSim` repository.

## Scope and repository boundary

This repository is the writable implementation workspace. The existing `djradnad/buildermentSim` repository is a read-only source of domain knowledge, test instances, and comparison baselines unless the owner separately authorizes a specific change.


## Implementation checkpoint — 2026-12-29

The first code component is a finite boundary-relation algebra in
`src/beyonddpll/interfaces.py`. It supports exact relation signatures,
existential projection, natural-join composition, and opt-in superset
dominance. See `docs/INTERFACE_ALGEBRA.md`.

This is an infrastructure prototype, not yet an end-to-end solver and not a
claim of novelty. Explicit finite relations may grow exponentially. The next
milestone is to validate interface sufficiency against exhaustive tiny
Builderment-like regions before adding symbolic flow relations or more
aggressive compression.


## Implementation checkpoint — 2026-12-29 (continued)

Two independent mathematical building blocks now exist:

- Finite boundary relations with canonical signatures, natural-join composition,
  existential projection, and opt-in superset dominance.
- Exact rational affine relations with RREF canonicalization, composition, and
  existential elimination of internal flow variables.

The affine tests include a straight-belt/equal-splitter composition and a
cycle with free circulation. These validate the algebraic mechanics only;
non-negativity, capacities, routing, and physical geometry are still outside
the affine model. Unit tests and a CI workflow have been committed, but no
GitHub Actions run is currently visible, so remote CI success is not claimed.


## Implementation checkpoint — 2026-12-29 (polyhedral interfaces)

The exact polyhedral relation prototype has been merged to main through PR #1.
It represents rational linear inequalities, composes regions by identifying
shared boundary variables, and projects internal variables with
Fourier-Motzkin elimination. The accompanying fixture checks a straight belt
joined to an equal splitter with nonnegative flows and output capacities.

The projection is mathematically exact over the rationals, but its inequality
count can grow exponentially. This is suitable for tiny correctness fixtures
and research experiments, not yet a scalable flow engine. The next milestone
is to connect the algebraic relations to discrete port/routing states and to
test whether a proposed boundary signature really preserves every completion.


## Foundational research direction — Arithmetic Tensor Geometry

Arithmetic Tensor Geometry is a central research direction for the architecture, not a decorative analogy. Its precise formalization remains an open research task. The current candidate model uses geometry-indexed discrete factors whose entries carry exact rational relations, with composition, discrete-index elimination, arithmetic projection, and boundary extraction. See docs/ARITHMETIC_TENSOR_GEOMETRY.md.

The proposed model must preserve unions of polyhedra when discrete alternatives are eliminated; replacing them by convex hulls is not generally exact. Tensor/factor contraction order, geometric separators, long-range routing, and boundary width become first-class algorithmic concerns. This document is a falsifiable proposal, not a claim that the mathematical framework is already complete.
