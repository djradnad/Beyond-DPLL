"""Incrementally maintained Builderment surface and underground topology."""
from __future__ import annotations

from dataclasses import dataclass
from typing import Iterable, Mapping

from .reference.builderment.pieces import UG_REACH, accepts, push_dirs, step


@dataclass(frozen=True)
class LinkStatus:
    possible: bool
    forced: bool


@dataclass(frozen=True)
class LinkChange:
    source: tuple[int, int]
    direction: int
    before: LinkStatus
    after: LinkStatus


@dataclass(frozen=True)
class UndergroundLinkChange:
    entrance: tuple[int, int]
    direction: int
    distance: int
    before: LinkStatus
    after: LinkStatus


class IncrementalTopology:
    """Cache possible/forced directed surface links under monotone domain shrinkage.

    A directed edge p --d--> q is possible if at least one piece in p's
    current domain pushes in d and at least one piece in q's domain accepts
    flow moving in d. It is forced if every remaining piece choice at both
    endpoints supports that link.

    Underground candidates use the game's first same-direction exit within
    UG_REACH. A candidate remains possible when every intermediate tile has
    at least one choice that is not that matching exit; it is forced only
    when the entrance and exit are fixed and no intermediate domain contains
    an earlier matching exit. External ports are separate.
    """

    def __init__(
        self,
        width: int,
        height: int,
        domains: Mapping[tuple[int, int], Iterable[str | None]],
    ):
        if width < 1 or height < 1:
            raise ValueError("grid dimensions must be positive")
        cells = {(x, y) for y in range(height) for x in range(width)}
        if set(domains) != cells:
            raise ValueError("domains must be provided for every grid cell exactly once")
        self.width, self.height = width, height
        self.domains = {p: frozenset(values) for p, values in domains.items()}
        for domain in self.domains.values():
            self._validate_domain(domain)
        self._status: dict[tuple[tuple[int, int], int], LinkStatus] = {}
        self._ug_status: dict[tuple[tuple[int, int], int, int], LinkStatus] = {}
        self._ug_impact: dict[tuple[int, int], set[tuple[tuple[int, int], int, int]]] = {
            p: set() for p in cells
        }
        self.recomputations = 0
        self.underground_recomputations = 0
        self._trail: list[tuple[tuple[int, int], frozenset[str | None]]] = []
        for p in sorted(cells):
            for direction in range(4):
                self._recompute(p, direction)
                for distance in range(1, UG_REACH + 1):
                    q = step(p, direction, distance)
                    if q not in cells:
                        break
                    key = (p, direction, distance)
                    self._ug_status[key] = self._calculate_underground(key)
                    self.underground_recomputations += 1
                    for offset in range(distance + 1):
                        self._ug_impact[step(p, direction, offset)].add(key)

    @staticmethod
    def _validate_domain(domain: frozenset[str | None]) -> None:
        if not domain:
            raise ValueError("tile domains cannot be empty")
        for code in domain:
            if code is not None and (
                not isinstance(code, str) or len(code) != 2
                or code[0] not in "BSIO" or code[1] not in "0123"
            ):
                raise ValueError(f"invalid Builderment piece code {code!r}")

    def fork(self) -> "IncrementalTopology":
        """Rebuild an independent cache from the current domains."""
        return IncrementalTopology(self.width, self.height, self.domains)

    def mark(self) -> int:
        """Return a reversible-state checkpoint."""
        return len(self._trail)

    def restore(self, mark: int):
        """Restore all domain changes made after mark and repair incident caches."""
        if isinstance(mark, bool) or not isinstance(mark, int) or not 0 <= mark <= len(self._trail):
            raise ValueError("invalid topology trail mark")
        changed_cells = set()
        while len(self._trail) > mark:
            cell, old_domain = self._trail.pop()
            self.domains[cell] = old_domain
            changed_cells.add(cell)
        affected_surface = set()
        affected_underground = set()
        for cell in changed_cells:
            affected_surface.update((cell, d) for d in range(4))
            for direction in range(4):
                q = self._neighbor(cell, direction)
                if q is not None:
                    affected_surface.add((q, (direction + 2) % 4))
            affected_underground.update(self._ug_impact[cell])
        changes = []
        for p, direction in sorted(affected_surface):
            change = self._recompute(p, direction)
            if change is not None:
                changes.append(change)
        for key in sorted(affected_underground):
            change = self._recompute_underground(key)
            if change is not None:
                changes.append(change)
        return tuple(changes)

    def commit(self):
        """Discard undo history while keeping the current domains and caches."""
        self._trail.clear()

    def _neighbor(self, p: tuple[int, int], direction: int):
        q = step(p, direction)
        return q if q in self.domains else None

    def _calculate(self, p: tuple[int, int], direction: int) -> LinkStatus:
        q = self._neighbor(p, direction)
        if q is None:
            return LinkStatus(False, False)
        source_domain = self.domains[p]
        target_domain = self.domains[q]
        source_pushes = [code is not None and direction in push_dirs(code)
                         for code in source_domain]
        target_accepts = [code is not None and accepts(code, direction)
                          for code in target_domain]
        possible = any(source_pushes) and any(target_accepts)
        forced = all(source_pushes) and all(target_accepts)
        return LinkStatus(possible, forced)

    def _calculate_underground(
        self, key: tuple[tuple[int, int], int, int]
    ) -> LinkStatus:
        entrance, direction, distance = key
        target = step(entrance, direction, distance)
        entrance_code = "I" + str(direction)
        exit_code = "O" + str(direction)
        if entrance_code not in self.domains[entrance] or exit_code not in self.domains[target]:
            return LinkStatus(False, False)
        intermediate = [
            step(entrance, direction, offset)
            for offset in range(1, distance)
        ]
        # A candidate exit is possible if each intermediate domain has at
        # least one nonmatching choice; it is forced if none can be an earlier
        # matching exit.
        possible = all(self.domains[p] != frozenset({exit_code}) for p in intermediate)
        forced = (
            self.domains[entrance] == frozenset({entrance_code})
            and self.domains[target] == frozenset({exit_code})
            and all(exit_code not in self.domains[p] for p in intermediate)
        )
        return LinkStatus(possible, forced)

    def _recompute_underground(
        self, key: tuple[tuple[int, int], int, int]
    ) -> UndergroundLinkChange | None:
        before = self._ug_status[key]
        after = self._calculate_underground(key)
        self._ug_status[key] = after
        self.underground_recomputations += 1
        if before == after:
            return None
        entrance, direction, distance = key
        return UndergroundLinkChange(entrance, direction, distance, before, after)

    def _recompute(self, p: tuple[int, int], direction: int) -> LinkChange | None:
        key = (p, direction)
        before = self._status.get(key, LinkStatus(False, False))
        after = self._calculate(p, direction)
        self._status[key] = after
        self.recomputations += 1
        return None if before == after else LinkChange(p, direction, before, after)

    def narrow(
        self,
        cell: tuple[int, int],
        allowed: Iterable[str | None],
    ) -> tuple[LinkChange | UndergroundLinkChange, ...]:
        """Shrink one tile domain and update only incident surface/tunnel edges."""
        if cell not in self.domains:
            raise KeyError(cell)
        new_domain = frozenset(allowed)
        old_domain = self.domains[cell]
        self._validate_domain(new_domain)
        if not new_domain <= old_domain:
            raise ValueError("domains may only shrink")
        if new_domain == old_domain:
            return ()
        self._trail.append((cell, old_domain))
        self.domains[cell] = new_domain

        affected = {(cell, d) for d in range(4)}
        for direction in range(4):
            q = self._neighbor(cell, direction)
            if q is not None:
                affected.add((q, (direction + 2) % 4))
        changes: list[LinkChange | UndergroundLinkChange] = []
        for p, direction in sorted(affected):
            change = self._recompute(p, direction)
            if change is not None:
                changes.append(change)
        for key in sorted(self._ug_impact[cell]):
            change = self._recompute_underground(key)
            if change is not None:
                changes.append(change)
        return tuple(changes)

    def status(self, source: tuple[int, int], direction: int) -> LinkStatus:
        return self._status[(source, direction)]

    def possible_links(self) -> tuple[tuple[tuple[int, int], tuple[int, int], int], ...]:
        return tuple(
            (p, self._neighbor(p, d), d)
            for (p, d), status in sorted(self._status.items())
            if status.possible and self._neighbor(p, d) is not None
        )

    def forced_links(self) -> tuple[tuple[tuple[int, int], tuple[int, int], int], ...]:
        return tuple(
            (p, self._neighbor(p, d), d)
            for (p, d), status in sorted(self._status.items())
            if status.forced and self._neighbor(p, d) is not None
        )

    def underground_status(
        self, entrance: tuple[int, int], direction: int, distance: int
    ) -> LinkStatus:
        return self._ug_status[(entrance, direction, distance)]

    def possible_underground_links(self):
        return tuple(
            (entrance, step(entrance, direction, distance), direction)
            for (entrance, direction, distance), status in sorted(self._ug_status.items())
            if status.possible
        )

    def forced_underground_links(self):
        return tuple(
            (entrance, step(entrance, direction, distance), direction)
            for (entrance, direction, distance), status in sorted(self._ug_status.items())
            if status.forced
        )

    def recompute_all_underground(self):
        return {
            key: self._calculate_underground(key)
            for key in self._ug_status
        }

    def recompute_all(self) -> dict[tuple[tuple[int, int], int], LinkStatus]:
        """Slow reference implementation for differential tests."""
        return {
            (p, d): self._calculate(p, d)
            for p in sorted(self.domains)
            for d in range(4)
        }

    @property
    def underground_candidate_count(self) -> int:
        return len(self._ug_status)

    @property
    def edge_count(self) -> int:
        return sum(status.possible for status in self._status.values())
