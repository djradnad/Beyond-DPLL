# Initial Architectural Hypotheses

These are research hypotheses, not claims of novelty or established results. Each must be tested against counterexamples and relevant prior art.

## H1 — Behavioral frontier states

**Claim to test:** For a fixed sweep order, a partial region can be replaced by a finite interface summary that preserves all possible completions outside that region.

**Candidate summary:** boundary ports, connectivity partition, open long-range routing obligations, exact flow relations, deferred capacity constraints, and global resources not yet discharged.

**Experiment:** enumerate every partial layout for tiny boards. Group layouts by candidate summary. For each group, compare the sets of possible completions on a collection of surrounding contexts. Any mismatch disproves the proposed summary as sufficient.

**Failure mode:** hidden information about internal routing, cycles, or global constraints affects future completions but is absent from the summary.

## H2 — Exact behavioral equivalence enables state merging

**Claim to test:** Distinct internal layouts with identical externally observable behavior can share one search state without losing feasible completions.

**Experiment:** construct canonical forms for small exact interface relations; compare canonicalization against exhaustive completion sets.

**Failure mode:** the canonical form omits an objective-relevant feature, resource count, or future routing interaction.

## H3 — Safe dominance can prune frontier states

**Claim to test:** Some states are strictly no better than another state with the same relevant interface obligations and can be discarded.

**Experiment:** begin with deliberately narrow dominance rules (for example, same topology and flow relation, but weaker remaining capacity/resource bounds). Exhaustively test every proposed rule on tiny instances before enabling it in larger search.

**Failure mode:** a locally weaker-looking state enables a future composition that the dominating state cannot realize.

## H4 — Hybrid decomposition beats a single fixed search order

**Claim to test:** A controller that selects among frontier expansion, graph separators, and specialized constraint propagation can reduce work on heterogeneous instances.

**Experiment:** measure each strategy independently, then compare a deterministic portfolio/controller using the same total resource budget.

**Failure mode:** strategy switching overhead, inaccurate structural estimates, or incompatible state representations erase the benefit.

## H5 — Algebraic flow reasoning should be integrated before layout completion

**Claim to test:** Exact symbolic flow constraints can reject or merge partial structures earlier than a final-layout verifier, without committing to arbitrary rational values.

**Experiment:** compare (a) layout-first then exact verification, (b) incremental exact propagation, and (c) symbolic boundary-relation composition.

**Failure mode:** symbolic relations grow too quickly, or the cost of exact elimination exceeds the pruning benefit.

## H6 — Bidirectional composition can generalize beyond a single meet-in-the-middle implementation

**Claim to test:** Search from multiple regions or boundaries can be joined through canonical interface relations, with less duplication than one-directional expansion.

**Experiment:** compare one-ended and two-ended expansion on identical small and medium instances; record state counts, join costs, memory, and proof completion.

**Failure mode:** join compatibility is expensive or interface summaries are too large.

## H7 — Geometry and behavior should be separate but coupled models

**Claim to test:** A solver can maintain a geometric placement layer and a behavioral network layer, linking them through explicit interfaces rather than flattening everything into one monolithic assignment.

**Experiment:** build independent geometry and flow checks, then incremental coupling constraints. Measure which layer discovers contradictions first and how often cross-layer propagation helps.

**Failure mode:** too much information crosses the interface, or decoupling delays essential deductions.

## Required discipline

For every hypothesis, report:
- model assumptions and supported piece types;
- correctness argument or known incompleteness;
- instance generator and exact input;
- hardware, build, version, seed, and resource limit;
- SAT/UNSAT/unknown status;
- states/nodes explored, memory, runtime, and verifier result;
- counterexamples and failed variants.


## H8 — Geometry-indexed arithmetic tensor contraction

**Claim to test:** A mixed representation with discrete geometric/topological tensor indices and exact rational-relation entries can compose Builderment regions while preserving their complete completion behavior. Eliminating internal discrete indices must retain a union of alternatives; eliminating internal arithmetic variables must be exact over the rationals.

**Experiment:** On tiny fully specified instances, compare direct enumeration with factor/tensor contraction and require identical sets of externally observable completions. Explicitly test non-convex unions, cycles, tunnels, and Builderment splitter semantics.

**Failure mode:** factor entries omit cross-region obligations; relation unions or polyhedral projections grow too quickly; contraction orders create large intermediate states; or the proposed tensor formalism is no more compact than established factor-graph/CP/SMT representations.

## H9 — Geometry-aware contraction order reduces intermediate complexity

**Claim to test:** An elimination controller that accounts for spatial geometry, long-range routing edges, discrete branching, and arithmetic facet growth can outperform generic min-fill or fixed sweeps on Builderment instances.

**Experiment:** Compare fixed spatial sweeps, graph separators, min-fill, and cost-aware orders on identical instances. Measure peak live boundary width, number of discrete alternatives, polyhedral facets, memory, runtime, and proof completion.

**Failure mode:** estimating contraction cost is itself expensive or inaccurate, or geometry-aware ordering does not reduce peak intermediate size.
