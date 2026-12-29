"""Finite relational algebra for compositional region interfaces."""
from __future__ import annotations
import json
import math
from dataclasses import dataclass
from typing import Any, Iterable, Sequence


def _stable_value(value: Any) -> str:
    try:
        return json.dumps(value, sort_keys=True, separators=(",", ":"), ensure_ascii=False)
    except (TypeError, ValueError) as exc:
        raise TypeError(f"boundary values must be JSON-serializable scalars: {value!r}") from exc


@dataclass(frozen=True)
class InterfaceRelation:
    """A finite set of assignments over an ordered boundary schema."""
    ports: tuple[str, ...]
    rows: frozenset[tuple[Any, ...]]

    def __init__(self, ports: Sequence[str], rows: Iterable[Sequence[Any]]):
        names = tuple(ports)
        if len(set(names)) != len(names):
            raise ValueError("interface port names must be unique")
        if any(not isinstance(name, str) or not name for name in names):
            raise ValueError("interface port names must be non-empty strings")
        row_values = []
        for row in rows:
            values = tuple(row)
            if len(values) != len(names):
                raise ValueError("relation row has the wrong arity")
            for value in values:
                if not (value is None or isinstance(value, (str, bool, int, float))):
                    raise TypeError("boundary values must be JSON scalar values")
                if isinstance(value, float) and not math.isfinite(value):
                    raise ValueError("boundary floats must be finite")
                _stable_value(value)
            row_values.append(values)
        # Python considers True == 1 and 1 == 1.0. Reject such ambiguous
        # values within a column so the public frozenset remains lossless.
        for column in range(len(names)):
            seen: dict[str, Any] = {}
            for row in row_values:
                value = row[column]
                key = _stable_value(value)
                for prior in seen.values():
                    if prior == value and _stable_value(prior) != key:
                        raise ValueError("equal boundary values must have one canonical JSON representation")
                seen[key] = value
        object.__setattr__(self, "ports", names)
        object.__setattr__(self, "rows", frozenset(row_values))

    @property
    def signature(self) -> tuple[Any, ...]:
        """Canonical, schema-sensitive signature for exact state merging."""
        ordered = sorted(self.rows, key=lambda row: tuple(_stable_value(v) for v in row))
        return (self.ports, tuple(tuple(_stable_value(v) for v in row) for row in ordered))

    def project(self, ports: Sequence[str]) -> "InterfaceRelation":
        """Existentially forget columns not named in ports."""
        keep = tuple(ports)
        if len(set(keep)) != len(keep) or any(p not in self.ports for p in keep):
            raise ValueError("projection must name unique ports present in the relation")
        indices = tuple(self.ports.index(p) for p in keep)
        return InterfaceRelation(keep, (tuple(row[i] for i in indices) for row in self.rows))

    def compose(self, other: "InterfaceRelation") -> "InterfaceRelation":
        """Natural-join relations on identically named shared ports."""
        shared = tuple(p for p in self.ports if p in other.ports)
        other_only = tuple(p for p in other.ports if p not in self.ports)
        output_ports = self.ports + other_only
        left_idx = tuple(self.ports.index(p) for p in shared)
        right_idx = tuple(other.ports.index(p) for p in shared)
        extra_idx = tuple(other.ports.index(p) for p in other_only)
        right_by_key: dict[tuple[str, ...], list[tuple[Any, ...]]] = {}
        for row in other.rows:
            key = tuple(_stable_value(row[i]) for i in right_idx)
            right_by_key.setdefault(key, []).append(row)
        joined = set()
        for left in self.rows:
            key = tuple(_stable_value(left[i]) for i in left_idx)
            for right in right_by_key.get(key, ()):
                joined.add(left + tuple(right[i] for i in extra_idx))
        return InterfaceRelation(output_ports, joined)

    def dominates(self, other: "InterfaceRelation") -> bool:
        """Superset behavior safely subsumes a subset for pure feasibility.

        Requires identical complete future-facing interfaces and no omitted
        objective, cost, or resource that distinguishes internal realizations.
        """
        if self.ports != other.ports:
            return False
        mine = {tuple(_stable_value(v) for v in row) for row in self.rows}
        theirs = {tuple(_stable_value(v) for v in row) for row in other.rows}
        return theirs <= mine


@dataclass(frozen=True)
class RegionState:
    relation: InterfaceRelation
    witness: Any = None


class RegionCatalog:
    """Deduplicate summaries; dominance pruning is deliberately opt-in."""
    def __init__(self, *, use_dominance: bool = False):
        self.use_dominance = use_dominance
        self._states: list[RegionState] = []
        self.exact_duplicates = 0
        self.dominated = 0

    @property
    def states(self) -> tuple[RegionState, ...]:
        return tuple(self._states)

    def add(self, candidate: RegionState) -> bool:
        signature = candidate.relation.signature
        for existing in self._states:
            if existing.relation.signature == signature:
                self.exact_duplicates += 1
                return False
        if self.use_dominance:
            for existing in self._states:
                if existing.relation.dominates(candidate.relation):
                    self.dominated += 1
                    return False
            survivors = []
            for existing in self._states:
                if candidate.relation.dominates(existing.relation):
                    self.dominated += 1
                else:
                    survivors.append(existing)
            self._states = survivors
        self._states.append(candidate)
        return True
