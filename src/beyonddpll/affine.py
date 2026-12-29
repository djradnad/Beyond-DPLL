"""Exact rational affine relations for flow-aware region interfaces.

This module models equations only. Non-negativity, capacities, integrality,
and other inequalities must be represented by a richer future abstraction.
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


class AffineRelation:
    """A canonical affine solution set over named rational-valued variables.

    Equations are supplied as (coefficient_mapping, rhs), meaning
    sum(coeff[var] * var) == rhs. RREF over the rationals provides a
    canonical representation independent of equation order and scaling.
    """

    def __init__(self, variables: Sequence[str],
                 equations: Iterable[tuple[Mapping[str, Any], Any]] = ()):
        names = tuple(variables)
        if len(set(names)) != len(names):
            raise ValueError("variable names must be unique")
        if any(not isinstance(v, str) or not v for v in names):
            raise ValueError("variable names must be non-empty strings")
        self.variables = names
        self._rows, self.inconsistent = self._rref(names, equations)

    @staticmethod
    def _rref(names: tuple[str, ...],
              equations: Iterable[tuple[Mapping[str, Any], Any]]
              ) -> tuple[tuple[tuple[Fraction, ...], ...], bool]:
        matrix: list[list[Fraction]] = []
        index = {name: i for i, name in enumerate(names)}
        for coefficients, rhs in equations:
            row = [Fraction(0) for _ in names] + [_q(rhs)]
            for name, coefficient in coefficients.items():
                if name not in index:
                    raise ValueError(f"equation refers to unknown variable {name!r}")
                row[index[name]] = _q(coefficient)
            matrix.append(row)

        pivot_row = 0
        for col in range(len(names)):
            pivot = next((r for r in range(pivot_row, len(matrix))
                          if matrix[r][col] != 0), None)
            if pivot is None:
                continue
            matrix[pivot_row], matrix[pivot] = matrix[pivot], matrix[pivot_row]
            scale = matrix[pivot_row][col]
            matrix[pivot_row] = [x / scale for x in matrix[pivot_row]]
            for r in range(len(matrix)):
                if r == pivot_row:
                    continue
                factor = matrix[r][col]
                if factor:
                    matrix[r] = [a - factor * b
                                 for a, b in zip(matrix[r], matrix[pivot_row])]
            pivot_row += 1
            if pivot_row == len(matrix):
                break

        for row in matrix:
            if all(x == 0 for x in row[:-1]) and row[-1] != 0:
                return (), True
        nonzero = [tuple(row) for row in matrix
                   if any(x != 0 for x in row[:-1])]
        nonzero.sort(key=lambda row: next(i for i, x in enumerate(row[:-1]) if x != 0))
        return tuple(nonzero), False

    @property
    def signature(self) -> tuple[Any, ...]:
        def enc(x: Fraction) -> tuple[int, int]:
            return (x.numerator, x.denominator)
        return (self.variables, self.inconsistent,
                tuple(tuple(enc(x) for x in row) for row in self._rows))

    def project(self, variables: Sequence[str]) -> "AffineRelation":
        """Existentially eliminate every variable not retained."""
        keep = tuple(variables)
        if len(set(keep)) != len(keep) or any(v not in self.variables for v in keep):
            raise ValueError("projection must name unique variables in the relation")
        if self.inconsistent:
            return AffineRelation(keep, [({}, 1)])
        removed = set(self.variables) - set(keep)
        equations = []
        for row in self._rows:
            coeffs = {v: row[self.variables.index(v)] for v in keep
                      if row[self.variables.index(v)] != 0}
            if any(row[self.variables.index(v)] != 0 for v in removed):
                continue
            equations.append((coeffs, row[-1]))
        return AffineRelation(keep, equations)

    def compose(self, other: "AffineRelation") -> "AffineRelation":
        """Conjoin two relations, identifying variables with equal names."""
        names = self.variables + tuple(v for v in other.variables if v not in self.variables)
        if self.inconsistent or other.inconsistent:
            return AffineRelation(names, [({}, 1)])
        equations = []
        for relation in (self, other):
            for row in relation._rows:
                coeffs = {v: row[relation.variables.index(v)]
                          for v in relation.variables
                          if row[relation.variables.index(v)] != 0}
                equations.append((coeffs, row[-1]))
        return AffineRelation(names, equations)

    def accepts(self, assignment: Mapping[str, Any]) -> bool:
        """Check a complete assignment against the represented equations."""
        if self.inconsistent or any(v not in assignment for v in self.variables):
            return False
        values = {v: _q(assignment[v]) for v in self.variables}
        return all(sum(row[i] * values[v] for i, v in enumerate(self.variables)) == row[-1]
                   for row in self._rows)

    def __repr__(self) -> str:
        if self.inconsistent:
            return f"AffineRelation({self.variables!r}, INCONSISTENT)"
        return f"AffineRelation({self.variables!r}, {len(self._rows)} independent equations)"
