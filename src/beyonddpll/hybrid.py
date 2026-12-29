"""Exact finite unions of rational polyhedra.

This is the first hybrid discrete/arithmetic relation prototype. A union is
kept as a disjunction of convex rational polyhedra: discrete alternatives are
never replaced by their convex hull. Operations are exact over Q, subject to
the exactness and growth limitations of PolyhedralRelation's
Fourier-Motzkin projection.

The subsumption pass is deliberately conservative. It proves containment
when the broader branch's normalized inequality set is a subset of the
narrower branch's set. It does not attempt general polyhedral implication.
"""
from __future__ import annotations

from dataclasses import dataclass
from typing import Any, Iterable, Mapping, Sequence

from .polyhedral import PolyhedralRelation


def _rowset(branch: PolyhedralRelation) -> frozenset[tuple[Any, ...]]:
    return frozenset(branch.signature[2])


@dataclass(frozen=True)
class ReductionStats:
    input_branches: int
    inconsistent_removed: int
    duplicate_removed: int
    subsumed_removed: int
    output_branches: int


class HybridRelation:
    """A finite exact union of rational polyhedral relations on one schema."""

    def __init__(self, variables: Sequence[str],
                 branches: Iterable[PolyhedralRelation] = ()):
        names = tuple(variables)
        if len(set(names)) != len(names):
            raise ValueError("variable names must be unique")
        if any(not isinstance(v, str) or not v for v in names):
            raise ValueError("variable names must be non-empty strings")
        raw = tuple(branches)
        for branch in raw:
            if not isinstance(branch, PolyhedralRelation):
                raise TypeError("branches must be PolyhedralRelation instances")
            if branch.variables != names:
                raise ValueError("every branch must use the union's exact variable schema")
        self.variables = names
        self.branches, self.reduction = self._reduce(names, raw)

    @staticmethod
    def _reduce(names: tuple[str, ...],
                raw: Sequence[PolyhedralRelation]
                ) -> tuple[tuple[PolyhedralRelation, ...], ReductionStats]:
        inconsistent = sum(branch.inconsistent for branch in raw)
        live = [branch for branch in raw if not branch.inconsistent]

        # A branch with no inequalities is the universal relation.
        universal = next((b for b in live if not b.signature[2]), None)
        if universal is not None:
            removed = len(live) - 1
            return (universal,), ReductionStats(
                len(raw), inconsistent, 0, removed, 1
            )

        unique: dict[tuple[Any, ...], PolyhedralRelation] = {}
        for branch in live:
            unique.setdefault(branch.signature, branch)
        duplicate_removed = len(live) - len(unique)
        candidates = list(unique.values())

        # Conservative exact containment proof: if A's constraints are a
        # subset of B's constraints, A is at least as broad as B.
        rowsets = [_rowset(branch) for branch in candidates]
        keep = []
        for i, branch in enumerate(candidates):
            if any(i != j and rowsets[j] <= rowsets[i]
                   for j in range(len(candidates))):
                continue
            keep.append(branch)
        subsumed_removed = len(candidates) - len(keep)
        keep.sort(key=lambda b: repr(b.signature))
        return tuple(keep), ReductionStats(
            len(raw), inconsistent, duplicate_removed,
            subsumed_removed, len(keep)
        )

    @property
    def signature(self) -> tuple[Any, ...]:
        return (self.variables, tuple(branch.signature for branch in self.branches))

    @classmethod
    def singleton(cls, relation: PolyhedralRelation) -> "HybridRelation":
        return cls(relation.variables, (relation,))

    def union(self, other: "HybridRelation") -> "HybridRelation":
        self._check_schema(other)
        return HybridRelation(self.variables, self.branches + other.branches)

    def compose(self, other: "HybridRelation") -> "HybridRelation":
        """Conjoin two unions, identifying equal-named variables."""
        names = self.variables + tuple(v for v in other.variables if v not in self.variables)
        if not self.branches or not other.branches:
            return HybridRelation(names, ())
        products = (
            left.compose(right)
            for left in self.branches
            for right in other.branches
        )
        return HybridRelation(names, products)

    def project(self, variables: Sequence[str]) -> "HybridRelation":
        """Existentially project every branch, then union and reduce exactly."""
        keep = tuple(variables)
        if len(set(keep)) != len(keep) or any(v not in self.variables for v in keep):
            raise ValueError("projection must name unique variables in the relation")
        return HybridRelation(
            keep, (branch.project(keep) for branch in self.branches)
        )

    def accepts(self, assignment: Mapping[str, Any]) -> bool:
        return any(branch.accepts(assignment) for branch in self.branches)

    def _check_schema(self, other: "HybridRelation") -> None:
        if not isinstance(other, HybridRelation):
            raise TypeError("expected HybridRelation")
