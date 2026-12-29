# Boundary Relation Algebra (Prototype)

## Representation

An InterfaceRelation is a finite relation over named boundary ports. Each row is one externally observable behavior that a partial region can realize. The module provides canonical signatures for exact duplicate detection, existential projection, natural-join composition, and an opt-in superset dominance test.

The module does not define Builderment piece semantics. A domain adapter must construct the relation correctly.

## Soundness conditions

The relation is a sufficient summary only if it includes every quantity through which the unprocessed world can interact with the processed region. For Builderment this may include port direction/type, tunnel obligations, connectivity partitions, exact flow relations, capacities, and global resources. Omitting any future-relevant field can make two apparently identical summaries have different completions.

Composition is sound only when shared names denote the same semantic boundary quantity and all cross-region constraints are represented by the join.

Projection is existential: forgotten columns are removed while retaining every remaining behavior that has at least one witness.

## Dominance

For equal schemas, relation A dominates relation B when B's behavior set is a subset of A's. In pure feasibility search, and only when the interface is complete, A can replace B: every outside context compatible with a behavior of B is also compatible with A.

This rule is not automatically valid for optimization, enumeration of distinct internal layouts, or models with omitted costs/resources. Therefore RegionCatalog disables dominance by default.

## Current limitations

- Relations are explicit finite row sets and can grow exponentially.
- Values are JSON-like hashable scalars; exact rational values should be encoded canonically by a future domain adapter.
- No geometry, routing, or flow semantics are implemented here yet.
- No claim is made that this representation is compact enough for real Builderment instances.

The immediate task is to build tiny region fixtures and verify that the proposed interface preserves completion sets under all tested contexts.
