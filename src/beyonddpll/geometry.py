"""Finite geometry-indexed factors with exact rational arithmetic leaves.

This is a candidate mixed spatial/arithmetic factor representation. Discrete
indices stand for finite geometric/topological choices; each entry carries
an exact union of rational polyhedra over boundary-flow variables. This is
not asserted to be the user's complete Arithmetic Tensor Geometry formalism.
"""
from __future__ import annotations

import json
from dataclasses import dataclass
from typing import Any, Iterable, Mapping, Sequence

from .hybrid import HybridRelation


def _value_key(value: Any) -> str:
    if value is not None and not isinstance(value, (str, bool, int, float)):
        raise TypeError("discrete indices must be JSON scalar values")
    if isinstance(value, float):
        import math
        if not math.isfinite(value):
            raise ValueError("discrete index floats must be finite")
    return json.dumps(value, sort_keys=True, separators=(",", ":"), ensure_ascii=False)


@dataclass(frozen=True)
class FactorStats:
    raw_entries: int
    merged_entries: int
    empty_entries_removed: int


class SpatialArithmeticFactor:
    """A finite table from discrete assignments to exact arithmetic relations."""

    def __init__(
        self,
        discrete: Sequence[str],
        arithmetic: Sequence[str],
        entries: Iterable[tuple[Mapping[str, Any], HybridRelation]] = (),
    ):
        dvars, avars = tuple(discrete), tuple(arithmetic)
        if len(set(dvars)) != len(dvars) or len(set(avars)) != len(avars):
            raise ValueError("factor variable names must be unique within each schema")
        if set(dvars) & set(avars):
            raise ValueError("discrete and arithmetic variable names must be disjoint")
        if any(not isinstance(v, str) or not v for v in dvars + avars):
            raise ValueError("factor variable names must be non-empty strings")

        raw = list(entries)
        merged: dict[tuple[str, ...], tuple[tuple[Any, ...], HybridRelation]] = {}
        empty_removed = 0
        for assignment, relation in raw:
            if set(assignment) != set(dvars):
                raise ValueError("each entry must assign every discrete variable exactly once")
            if not isinstance(relation, HybridRelation) or relation.variables != avars:
                raise ValueError("entry arithmetic relation must match the factor schema")
            values = tuple(assignment[v] for v in dvars)
            key = tuple(_value_key(value) for value in values)
            if not relation.branches:
                empty_removed += 1
                continue
            prior = merged.get(key)
            if prior is None:
                merged[key] = (values, relation)
            else:
                merged[key] = (values, prior[1].union(relation))

        self.discrete = dvars
        self.arithmetic = avars
        self._entries = merged
        self.stats = FactorStats(len(raw), len(merged), empty_removed)

    @property
    def assignments(self) -> tuple[tuple[Any, ...], ...]:
        return tuple(self._entries[k][0] for k in sorted(self._entries))

    @property
    def entry_count(self) -> int:
        return len(self._entries)

    @property
    def signature(self) -> tuple[Any, ...]:
        return (
            self.discrete,
            self.arithmetic,
            tuple(
                (key, self._entries[key][1].signature)
                for key in sorted(self._entries)
            ),
        )

    def relation_for(self, assignment: Mapping[str, Any]) -> HybridRelation | None:
        if set(assignment) != set(self.discrete):
            raise ValueError("lookup must assign every discrete variable exactly once")
        key = tuple(_value_key(assignment[v]) for v in self.discrete)
        entry = self._entries.get(key)
        return None if entry is None else entry[1]

    def compose(self, other: "SpatialArithmeticFactor") -> "SpatialArithmeticFactor":
        """Natural join discrete indices and conjoin their arithmetic leaves."""
        if not isinstance(other, SpatialArithmeticFactor):
            raise TypeError("expected SpatialArithmeticFactor")
        shared = tuple(v for v in self.discrete if v in other.discrete)
        other_only = tuple(v for v in other.discrete if v not in self.discrete)
        out_discrete = self.discrete + other_only
        out_arithmetic = self.arithmetic + tuple(
            v for v in other.arithmetic if v not in self.arithmetic
        )
        left_idx = tuple(self.discrete.index(v) for v in shared)
        right_idx = tuple(other.discrete.index(v) for v in shared)
        right_buckets: dict[tuple[str, ...], list[tuple[tuple[Any, ...], HybridRelation]]] = {}
        for key in sorted(other._entries):
            values, relation = other._entries[key]
            join_key = tuple(_value_key(values[i]) for i in right_idx)
            right_buckets.setdefault(join_key, []).append((values, relation))

        result = []
        for left_key in sorted(self._entries):
            left_values, left_relation = self._entries[left_key]
            join_key = tuple(_value_key(left_values[i]) for i in left_idx)
            for right_values, right_relation in right_buckets.get(join_key, ()):
                assignment = {v: left_values[i] for i, v in enumerate(self.discrete)}
                assignment.update({v: right_values[other.discrete.index(v)] for v in other_only})
                result.append((assignment, left_relation.compose(right_relation)))
        return SpatialArithmeticFactor(out_discrete, out_arithmetic, result)

    def eliminate_discrete(self, variable: str) -> "SpatialArithmeticFactor":
        """Existentially eliminate one finite index, unioning its arithmetic leaves."""
        if variable not in self.discrete:
            raise ValueError(f"unknown discrete variable {variable!r}")
        keep = tuple(v for v in self.discrete if v != variable)
        groups: dict[tuple[str, ...], tuple[tuple[Any, ...], HybridRelation]] = {}
        for key in sorted(self._entries):
            values, relation = self._entries[key]
            projected_values = tuple(values[self.discrete.index(v)] for v in keep)
            projected_key = tuple(_value_key(value) for value in projected_values)
            prior = groups.get(projected_key)
            if prior is None:
                groups[projected_key] = (projected_values, relation)
            else:
                groups[projected_key] = (projected_values, prior[1].union(relation))
        return SpatialArithmeticFactor(
            keep, self.arithmetic,
            (({v: values[i] for i, v in enumerate(keep)}, relation)
             for values, relation in groups.values())
        )

    def eliminate_arithmetic(self, keep: Sequence[str]) -> "SpatialArithmeticFactor":
        """Existentially project arithmetic variables independently in each entry."""
        retained = tuple(keep)
        if len(set(retained)) != len(retained) or any(v not in self.arithmetic for v in retained):
            raise ValueError("projection must name unique arithmetic variables in the factor")
        return SpatialArithmeticFactor(
            self.discrete, retained,
            (({v: values[i] for i, v in enumerate(self.discrete)}, relation.project(retained))
             for values, relation in self._entries.values())
        )
