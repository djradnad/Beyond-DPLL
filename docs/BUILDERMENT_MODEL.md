# Builderment Problem Model (Working Specification)

This document records the domain features that a new solver must account for. It is a working specification, not yet a complete formal semantics. Exact rules must be checked against the read-only reference implementation and small hand-verifiable examples before they are treated as authoritative.

## 1. A candidate design has several coupled layers

### Geometry and placement
- A finite board or region is partitioned into cells.
- A cell may be empty or occupied by a piece/module.
- Pieces have types and orientations; some occupy multiple cells.
- Placement legality can depend on footprints, walls, blocked cells, clearances, and other pieces.

### Ports, connections, and routing
- Pieces expose directional inputs and outputs.
- A connection is determined by compatible ports and the physical routing rules.
- Some connections are local; underground connections can link nonadjacent cells within a reach/range rule.
- Routing is therefore not equivalent to ordinary adjacency on the grid.
- A partial design may have unresolved routing obligations whose eventual partner lies outside the current region.

### Flow and behavior
- Items/commodities move through the induced network.
- Flow must obey conservation and piece-specific behavior.
- Splitters impose sharing behavior across connected outputs.
- Links and pieces may impose capacity constraints.
- Cycles require careful steady-state semantics; trapped circulation must not be confused with flow that reaches a required output.
- The reference implementation uses exact rational flow calculations in important paths. A new implementation should preserve exactness where the model requires it.

### Higher-level modules
- Machines may occupy multiple cells, have rotations, and expose recipe-dependent ports.
- Robot arms introduce reach, pickup/drop, capacity/tier, and placement constraints.
- These features are less mature than the balancer-focused portion of the current simulator, so they should be treated as explicit extension points rather than assumed solved.

## 2. Feasibility is conjunctive

A valid design must satisfy all relevant layers simultaneously:

1. legal geometry and placements;
2. legal port compatibility and routing;
3. exact flow/behavior constraints;
4. capacities and resource restrictions;
5. requested boundary conditions and design goals.

A network that satisfies abstract flow equations but cannot be embedded in the physical grid is not a valid layout. Conversely, a visually connected layout is not necessarily behaviorally feasible.

## 3. A region interface is more than a set of open edges

A candidate compositional state may need to describe:

- exposed port identity, type, direction, and orientation;
- whether a port is an input, output, or unresolved endpoint;
- tunnel/long-range routing obligations, including range and pairing constraints;
- connectivity partitions among exposed ports;
- exact item-flow values or symbolic flow variables;
- linear relationships among streams (for example, splitter-induced shares);
- accumulated and deferred capacity inequalities;
- machine/arm interface requirements and geometric footprints;
- resource counts or global constraints that cannot be reconstructed locally.

This list is intentionally conservative. The research task is to determine which fields are necessary, which can be derived, and which can be compressed.

## 4. Exact flow representation

Floating-point approximations can be useful for heuristics, but they must not be the final authority for exact feasibility.

Candidate representations to investigate include:
- normalized rational numbers;
- linear subspaces or affine spaces over rationals;
- systems of linear equations with deferred inequalities;
- canonical sparse matrix or basis representations;
- symbolic transfer relations between boundary streams.

The representation must handle singular systems, nonnegative-flow conditions, capacity limits, and cycles according to the actual domain semantics. A mathematically solvable linear system is not automatically a physically valid flow.

## 5. Search and proof obligations

The solver must distinguish these outcomes:

- **SAT / feasible:** a concrete design is found and passes independent verification.
- **UNSAT / infeasible:** the solver has exhausted the modeled search space or produced a valid proof/certificate.
- **Unknown / interrupted:** a resource limit, unsupported feature, arithmetic limit, or incomplete search prevented a conclusion.

A timeout is never an UNSAT result. A list of found layouts is never, by itself, evidence that all layouts have been found.

## 6. Open semantic questions

Before scaling, resolve and test:
- exact port compatibility and direction rules for every supported piece;
- splitter flow semantics when outputs are absent, blocked, or connected in different combinations;
- tunnel pairing, reach, direction, and interference rules;
- capacity units and how they compose;
- treatment of cycles and trapped flow;
- machine recipe and multi-cell geometry semantics;
- arm pickup/drop and occupancy semantics;
- symmetry: which transformations preserve the complete problem, including ports and objectives.

Each rule should have a small executable test fixture.


## 7. Tensor/factor representation requirements

A candidate Arithmetic Tensor Geometry model may index local factors by discrete geometric and topological choices, with each entry carrying exact rational flow constraints. The global model is formed by composing factors on shared variables and eliminating internal indices/variables. Eliminating a discrete index can produce a union of arithmetic regions; this union must remain explicit or be represented by an exact equivalent. A convex hull is only a relaxation and cannot be used as an exact replacement.

The factor semantics must be derived from Builderment itself. In particular, do not infer splitter rules from Shapez, Satisfactory, or Factorio. Each piece's behavior needs an executable micro-fixture checked against the reference implementation before it is encoded as a factor.
