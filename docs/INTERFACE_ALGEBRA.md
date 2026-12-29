# Boundary Relation Algebra (Prototype)

## Finite relations

An InterfaceRelation is a finite relation over named boundary ports. Each row is one externally observable behavior that a partial region can realize. It supports canonical signatures, existential projection, natural-join composition, and opt-in superset dominance.

## Exact affine flow relations

The affine module adds a second representation: a system of linear equations over the rationals. It canonicalizes systems using exact reduced row-echelon form (RREF), composes regions by conjoining equations over shared variable names, and projects away internal variables by existential elimination.

A tiny fixture composes a straight belt (outflow equals inflow) with an equal splitter (two equal outputs whose sum equals the input). This is a proof-of-mechanics for exact algebraic interface composition, not the complete Builderment flow model.

The affine representation captures equalities only. It does not yet encode non-negativity, capacities, item types, port direction, routing, or geometry. A solution of the equations alone is therefore not a physically valid layout.

## Soundness conditions

A boundary summary is sufficient only if it includes every quantity through which the unprocessed world can interact with the processed region. For Builderment this may include port direction/type, tunnel obligations, connectivity partitions, exact flow relations, capacities, and global resources. Omitting a future-relevant field can make two apparently identical summaries have different completions.

Composition is sound only when shared names denote the same semantic boundary quantity and all cross-region constraints are represented by the join. Projection is existential: forgotten variables may take any rational values consistent with the retained equations.

## Dominance

For equal finite-relation schemas, relation A dominates relation B when B's behavior set is a subset of A's. In pure feasibility search, and only when the interface is complete, A can replace B: every outside context compatible with a behavior of B is also compatible with A.

This rule is not automatically valid for optimization, enumeration of distinct internal layouts, or models with omitted costs/resources. Dominance remains opt-in.

## Current limitations

- Explicit finite relations can grow exponentially.
- Affine equations do not capture inequalities or discrete geometric legality.
- No complete Builderment adapter or end-to-end solver exists yet.
- No performance or novelty claim is made.

The next task is to verify candidate interface sufficiency against exhaustive tiny region/context pairs, then add exact non-negativity and capacity constraints without weakening correctness.
