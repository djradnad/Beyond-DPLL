"""Exact finite unions of rational polyhedra.

A union is kept as a disjunction of convex rational polyhedra: discrete
alternatives are never replaced by their convex hull. Composition and
Fourier-Motzkin projection are exact over Q.

Redundancy pruning uses exact rational implication. To prove Q is contained
in P, each inequality of P is negated as a *strict* violation and conjoined
with Q. Strict Fourier-Motzkin elimination decides whether that violation is
feasible. A row budget makes this a safe incomplete procedure: if it grows
too large, containment is unproved and no branch is removed.
"""
from __future__ import annotations

from dataclasses import dataclass
from fractions import Fraction
from typing import Any, Iterable, Mapping, Sequence

from .polyhedral import PolyhedralRelation


StrictRow = tuple[tuple[Fraction, ...], Fraction, bool]


@dataclass(frozen=True)
class ReductionStats:
    input_branches: int
    inconsistent_removed: int
    duplicate_removed: int
    subsumed_removed: int
    output_branches: int
    containment_checks: int = 0
    containment_unknown: int = 0


def _normalize_strict(rows: Iterable[StrictRow]) -> tuple[StrictRow, ...] | None:
    """Normalize rows and detect constant contradictions; None means infeasible."""
    best: dict[tuple[Fraction, ...], tuple[Fraction, bool]] = {}
    for coeffs, rhs, strict in rows:
        if not any(coeffs):
            if rhs < 0 or (rhs == 0 and strict):
                return None
            continue
        scale = abs(next(value for value in coeffs if value))
        c = tuple(value / scale for value in coeffs)
        b = rhs / scale
        prior = best.get(c)
        if prior is None or b < prior[0] or (b == prior[0] and strict and not prior[1]):
            best[c] = (b, strict)
    return tuple(sorted(
        ((c, b, strict) for c, (b, strict) in best.items()),
        key=repr,
    ))


def _strict_system_infeasible(
    variables: Sequence[str], rows: Iterable[StrictRow], *, row_limit: int
) -> bool | None:
    """Exact FM feasibility for <= and < rows; None means budget exceeded."""
    current = list(variables)
    normalized = _normalize_strict(rows)
    if normalized is None:
        return True
    active = list(normalized)
    if len(active) > row_limit:
        return None

    while current:
        column = 0
        positive: list[StrictRow] = []
        negative: list[StrictRow] = []
        zero: list[StrictRow] = []
        for row in active:
            coefficient = row[0][column]
            if coefficient > 0:
                positive.append(row)
            elif coefficient < 0:
                negative.append(row)
            else:
                zero.append(row)

        projected: list[StrictRow] = [
            (row[0][1:], row[1], row[2]) for row in zero
        ]
        if positive and negative:
            if len(projected) + len(positive) * len(negative) > row_limit * 4:
                return None
            for upper in positive:
                for lower in negative:
                    up_scale = -lower[0][column]
                    low_scale = upper[0][column]
                    coeffs = tuple(
                        up_scale * upper[0][i] + low_scale * lower[0][i]
                        for i in range(1, len(current))
                    )
                    rhs = up_scale * upper[1] + low_scale * lower[1]
                    projected.append((coeffs, rhs, upper[2] or lower[2]))

        current.pop(0)
        normalized = _normalize_strict(projected)
        if normalized is None:
            return True
        active = list(normalized)
        if len(active) > row_limit:
            return None

    return False


def _contains(broad: PolyhedralRelation, narrow: PolyhedralRelation,
              *, row_limit: int) -> bool | None:
    """Whether narrow is a subset of broad; None means not proven in budget."""
    if broad.inconsistent:
        return narrow.inconsistent
    if narrow.inconsistent:
        return True
    if broad.variables != narrow.variables:
        return False

    n = len(broad.variables)
    base: list[StrictRow] = [
        (tuple(row[:n]), row[n], False) for row in narrow._rows
    ]
    for row in broad._rows:
        # Violation of a*x <= b is -a*x < -b.
        violation = (tuple(-value for value in row[:n]), -row[n], True)
        infeasible = _strict_system_infeasible(
            broad.variables, base + [violation], row_limit=row_limit
        )
        if infeasible is not True:
            return False if infeasible is False else None
    return True


class HybridRelation:
    """A finite exact union of rational polyhedral relations on one schema."""

    def __init__(self, variables: Sequence[str],
                 branches: Iterable[PolyhedralRelation] = (),
                 *, containment_row_limit: int = 4096):
        names = tuple(variables)
        if len(set(names)) != len(names):
            raise ValueError("variable names must be unique")
        if any(not isinstance(v, str) or not v for v in names):
            raise ValueError("variable names must be non-empty strings")
        if containment_row_limit < 1:
            raise ValueError("containment_row_limit must be positive")
        raw = tuple(branches)
        for branch in raw:
            if not isinstance(branch, PolyhedralRelation):
                raise TypeError("branches must be PolyhedralRelation instances")
            if branch.variables != names:
                raise ValueError("every branch must use the union's exact variable schema")
        self.variables = names
        self.containment_row_limit = containment_row_limit
        self.branches, self.reduction = self._reduce(names, raw, containment_row_limit)

    @staticmethod
    def _reduce(names: tuple[str, ...], raw: Sequence[PolyhedralRelation],
                row_limit: int
                ) -> tuple[tuple[PolyhedralRelation, ...], ReductionStats]:
        inconsistent = sum(branch.inconsistent for branch in raw)
        live = [branch for branch in raw if not branch.inconsistent]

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

        # A is redundant if another branch B contains it: A subset B.
        keep: list[PolyhedralRelation] = []
        checks = unknown = subsumed = 0
        for i, candidate in enumerate(candidates):
            dominated = False
            for j, other in enumerate(candidates):
                if i == j:
                    continue
                checks += 1
                result = _contains(other, candidate, row_limit=row_limit)
                if result is None:
                    unknown += 1
                elif result:
                    reverse = _contains(candidate, other, row_limit=row_limit)
                    checks += 1
                    if reverse is None:
                        unknown += 1
                    if reverse is True:
                        # Equivalent but differently represented regions:
                        # retain exactly one deterministic representative.
                        if repr(other.signature) < repr(candidate.signature):
                            dominated = True
                            break
                    else:
                        # Strict containment, or only one direction proved.
                        dominated = True
                        break
            if dominated:
                subsumed += 1
            else:
                keep.append(candidate)

        keep.sort(key=lambda b: repr(b.signature))
        return tuple(keep), ReductionStats(
            len(raw), inconsistent, duplicate_removed, subsumed, len(keep),
            checks, unknown
        )

    @property
    def signature(self) -> tuple[Any, ...]:
        return (self.variables, tuple(branch.signature for branch in self.branches))

    @classmethod
    def singleton(cls, relation: PolyhedralRelation) -> "HybridRelation":
        return cls(relation.variables, (relation,))

    def union(self, other: "HybridRelation") -> "HybridRelation":
        self._check_schema(other)
        return HybridRelation(
            self.variables, self.branches + other.branches,
            containment_row_limit=min(self.containment_row_limit, other.containment_row_limit),
        )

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
        return HybridRelation(
            names, products,
            containment_row_limit=min(self.containment_row_limit, other.containment_row_limit),
        )

    def project(self, variables: Sequence[str]) -> "HybridRelation":
        """Existentially project every branch, then union and reduce exactly."""
        keep = tuple(variables)
        if len(set(keep)) != len(keep) or any(v not in self.variables for v in keep):
            raise ValueError("projection must name unique variables in the relation")
        return HybridRelation(
            keep, (branch.project(keep) for branch in self.branches),
            containment_row_limit=self.containment_row_limit,
        )

    def accepts(self, assignment: Mapping[str, Any]) -> bool:
        return any(branch.accepts(assignment) for branch in self.branches)

    def _check_schema(self, other: "HybridRelation") -> None:
        if not isinstance(other, HybridRelation):
            raise TypeError("expected HybridRelation")
