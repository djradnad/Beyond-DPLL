"""Exact rational polyhedral relations with Fourier-Motzkin projection.

Inequalities use the convention sum(a[var] * var) <= rhs. Projection is
existential over rational variables. Fourier-Motzkin is exact but may create
exponentially many inequalities; this module is a small-instance research
prototype, not a scalable LP implementation.
"""
from __future__ import annotations

from fractions import Fraction
from typing import Any, Iterable, Mapping, Sequence


def _q(value: Any) -> Fraction:
    if isinstance(value, bool) or isinstance(value, float):
        raise TypeError("use integers, Fraction, or rational strings; floats are not exact inputs")
    try:
        return Fraction(value)
    except (TypeError, ValueError, ZeroDivisionError) as exc:
        raise ValueError(f"invalid rational coefficient: {value!r}") from exc


def _enc(value: Fraction) -> tuple[int, int]:
    return (value.numerator, value.denominator)


class PolyhedralRelation:
    """A conjunction of rational linear inequalities over named variables."""

    def __init__(self, variables: Sequence[str],
                 inequalities: Iterable[tuple[Mapping[str, Any], Any]] = ()):
        names = tuple(variables)
        if len(set(names)) != len(names):
            raise ValueError("variable names must be unique")
        if any(not isinstance(v, str) or not v for v in names):
            raise ValueError("variable names must be non-empty strings")
        index = {name: i for i, name in enumerate(names)}
        rows = []
        for coefficients, rhs in inequalities:
            row = [Fraction(0) for _ in names] + [_q(rhs)]
            for name, coefficient in coefficients.items():
                if name not in index:
                    raise ValueError(f"inequality refers to unknown variable {name!r}")
                row[index[name]] = _q(coefficient)
            rows.append(tuple(row))
        self.variables = names
        self._rows, self.inconsistent = self._normalize(names, rows)

    @staticmethod
    def _normalize(variables: Sequence[str], rows: Iterable[Sequence[Fraction]]
                   ) -> tuple[tuple[tuple[Fraction, ...], ...], bool]:
        # Positive scalar multiples have the same left-hand side after
        # normalization. For identical normalized coefficients, keep only
        # the smallest right-hand side; all larger bounds are redundant.
        strongest = {}
        for raw in rows:
            row = tuple(raw)
            coeffs, rhs = row[:-1], row[-1]
            if all(value == 0 for value in coeffs):
                if rhs < 0:
                    return (), True
                continue
            first = next(value for value in coeffs if value != 0)
            scale = abs(first)  # positive scaling preserves <=
            normalized = tuple(value / scale for value in row)
            key = tuple(_enc(value) for value in normalized[:-1])
            previous = strongest.get(key)
            if previous is None or normalized[-1] < previous[-1]:
                strongest[key] = normalized
        ordered = sorted(strongest.values(), key=lambda row: tuple(row))
        return tuple(ordered), False

    @classmethod
    def from_equations(cls, variables: Sequence[str],
                       equations: Iterable[tuple[Mapping[str, Any], Any]],
                       inequalities: Iterable[tuple[Mapping[str, Any], Any]] = ()
                       ) -> "PolyhedralRelation":
        """Build a relation from equalities plus <= inequalities."""
        rows = list(inequalities)
        for coefficients, rhs in equations:
            coeffs = {name: _q(value) for name, value in coefficients.items()}
            bound = _q(rhs)
            rows.append((coeffs, bound))
            rows.append(({name: -value for name, value in coeffs.items()}, -bound))
        return cls(variables, rows)

    @property
    def signature(self) -> tuple[Any, ...]:
        return (self.variables, self.inconsistent,
                tuple(tuple(_enc(value) for value in row) for row in self._rows))

    def compose(self, other: "PolyhedralRelation") -> "PolyhedralRelation":
        """Conjoin two regions, identifying same-named boundary variables."""
        names = self.variables + tuple(v for v in other.variables if v not in self.variables)
        if self.inconsistent or other.inconsistent:
            return PolyhedralRelation(names, [({}, -1)])
        inequalities = []
        for relation in (self, other):
            for row in relation._rows:
                coeffs = {v: row[relation.variables.index(v)]
                          for v in relation.variables
                          if row[relation.variables.index(v)] != 0}
                inequalities.append((coeffs, row[-1]))
        return PolyhedralRelation(names, inequalities)

    def project(
        self,
        variables: Sequence[str],
        *,
        strategy: str = "min-product",
        stats: dict[str, Any] | None = None,
    ) -> "PolyhedralRelation":
        """Existentially eliminate variables using exact Fourier-Motzkin.

        The default min-product strategy chooses the next variable with the
        smallest number of positive rows times negative rows, estimating the
        number of generated pairwise combinations. The optional min-fill
        strategy minimizes primal-graph fill edges, as in graphical-model
        elimination. Input order remains available for differential tests.
        """
        keep = tuple(variables)
        if len(set(keep)) != len(keep) or any(v not in self.variables for v in keep):
            raise ValueError("projection must name unique variables in the relation")
        metrics = {
            "initial_rows": len(self._rows),
            "peak_rows": len(self._rows),
            "generated_pairs": 0,
            "elimination_order": [],
        }
        if self.inconsistent:
            if stats is not None:
                stats.update(metrics)
            return PolyhedralRelation(keep, [({}, -1)])
        if strategy not in {"min-product", "min-fill", "input"}:
            raise ValueError("strategy must be 'min-product', 'min-fill', or 'input'")

        current = list(self.variables)
        rows = list(self._rows)
        remaining = set(self.variables) - set(keep)
        input_order = [v for v in self.variables if v in remaining]
        while remaining:
            if strategy == "input":
                variable = next(v for v in input_order if v in remaining)
            elif strategy == "min-product":
                scores = []
                for index, name in enumerate(current):
                    if name not in remaining:
                        continue
                    positive_count = sum(row[index] > 0 for row in rows)
                    negative_count = sum(row[index] < 0 for row in rows)
                    scores.append((
                        positive_count * negative_count,
                        positive_count + negative_count,
                        index,
                        name,
                    ))
                variable = min(scores)[-1]
            else:
                row_supports = [
                    {i for i, coefficient in enumerate(row[:-1]) if coefficient}
                    for row in rows
                ]
                adjacency = [set() for _ in current]
                for support in row_supports:
                    for index in support:
                        adjacency[index].update(support - {index})
                scores = []
                for index, name in enumerate(current):
                    if name not in remaining:
                        continue
                    neighbors = adjacency[index]
                    fill = sum(
                        1
                        for left in neighbors
                        for right in neighbors
                        if left < right and right not in adjacency[left]
                    )
                    positive_count = sum(row[index] > 0 for row in rows)
                    negative_count = sum(row[index] < 0 for row in rows)
                    scores.append((
                        fill,
                        positive_count * negative_count,
                        len(neighbors),
                        index,
                        name,
                    ))
                variable = min(scores)[-1]
            column = current.index(variable)
            positive, negative, zero = [], [], []
            for row in rows:
                coefficient = row[column]
                if coefficient > 0:
                    positive.append(row)
                elif coefficient < 0:
                    negative.append(row)
                else:
                    zero.append(row)

            projected = [tuple(row[i] for i in range(len(row)) if i != column)
                         for row in zero]
            metrics["generated_pairs"] += len(positive) * len(negative)
            for upper in positive:
                for lower in negative:
                    upper_scale = -lower[column]
                    lower_scale = upper[column]
                    combined = tuple(
                        upper_scale * upper[i] + lower_scale * lower[i]
                        for i in range(len(upper)) if i != column
                    )
                    projected.append(combined)

            current.pop(column)
            remaining.remove(variable)
            metrics["elimination_order"].append(variable)
            rows, bad = self._normalize(current, projected)
            metrics["peak_rows"] = max(metrics["peak_rows"], len(rows))
            if bad:
                if stats is not None:
                    stats.update(metrics)
                return PolyhedralRelation(keep, [({}, -1)])

        if stats is not None:
            stats.update(metrics)
        if tuple(current) != keep:
            inequalities = []
            for row in rows:
                coeffs = {v: row[current.index(v)] for v in current
                          if row[current.index(v)] != 0}
                inequalities.append((coeffs, row[-1]))
            return PolyhedralRelation(keep, inequalities)
        result = object.__new__(PolyhedralRelation)
        result.variables = keep
        result._rows = tuple(rows)
        result.inconsistent = False
        return result

    def accepts(self, assignment: Mapping[str, Any]) -> bool:
        """Check whether a complete rational assignment satisfies all rows."""
        if self.inconsistent or any(v not in assignment for v in self.variables):
            return False
        values = {v: _q(assignment[v]) for v in self.variables}
        return all(
            sum(row[i] * values[v] for i, v in enumerate(self.variables)) <= row[-1]
            for row in self._rows
        )

    def __repr__(self) -> str:
        if self.inconsistent:
            return f"PolyhedralRelation({self.variables!r}, INCONSISTENT)"
        return f"PolyhedralRelation({self.variables!r}, {len(self._rows)} inequalities)"
