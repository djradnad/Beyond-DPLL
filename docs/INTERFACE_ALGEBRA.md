# Boundary Relation Algebra (Prototype)

## Finite relations

An InterfaceRelation is a finite relation over named boundary ports. Each row is one externally observable behavior that a partial region can realize. It supports canonical signatures, existential projection, natural-join composition, and opt-in superset dominance.

## Exact affine flow relations

The affine module models linear equalities over the rationals. It canonicalizes systems using exact reduced row-echelon form (RREF), composes regions by conjoining equations over shared variable names, and projects away internal variables by existential elimination.

A tiny fixture composes a straight belt (outflow equals inflow) with an equal splitter (two equal outputs whose sum equals the input). This validates exact algebraic interface composition, not the complete Builderment flow model.

## Exact polyhedral relations

The polyhedral module extends the same idea to rational linear inequalities of the form A x <= b. Equalities can be included as paired inequalities. It composes region constraints and existentially eliminates internal variables using exact Fourier-Motzkin elimination.

The test fixture composes a straight belt with an equal splitter, nonnegative flow constraints, and per-output capacity limits, then projects away the internal seam flow. This demonstrates that conservation, equal splitting, non-negativity, and simple capacities can coexist in one exact boundary relation.

Fourier-Motzkin elimination can generate quadratically more inequalities at each elimination step and may grow exponentially over many variables. The prototype normalizes positive scalar multiples and removes exact duplicates, but does not perform general redundancy elimination.

## Soundness conditions

A boundary summary is sufficient only if it includes every quantity through which the unprocessed world can interact with the processed region. For Builderment this may include port direction/type, tunnel obligations, connectivity partitions, exact flow relations, capacities, and global resources. Omitting a future-relevant field can make two apparently identical summaries have different completions.

Composition is sound only when shared names denote the same semantic boundary quantity and all cross-region constraints are represented by the join. Projection is existential over rational values consistent with the equations and inequalities.

## Dominance

For equal finite-relation schemas, relation A dominates relation B when B's behavior set is a subset of A's. In pure feasibility search, and only when the interface is complete, A can replace B: every outside context compatible with a behavior of B is also compatible with A.

This rule is not automatically valid for optimization, enumeration of distinct internal layouts, or models with omitted costs/resources. Dominance remains opt-in.

## Current limitations

- Explicit finite relations can grow exponentially.
- Polyhedral projection can cause severe inequality growth.
- Linear constraints do not capture discrete geometry, routing, item-specific machine behavior, or connectivity partitions.
- No complete Builderment adapter or end-to-end solver exists yet.
- No performance or novelty claim is made.

The next task is to validate candidate interface sufficiency against exhaustive tiny region/context pairs, then connect these exact algebraic summaries to discrete placement and routing states.
