"""Source-to-sink reachability propagation over possible Builderment links."""
from __future__ import annotations

from dataclasses import dataclass
from typing import Iterable

from .topology import IncrementalTopology


@dataclass(frozen=True)
class ReachabilityResult:
    feasible: bool
    active_cells: frozenset[tuple[int, int]]
    removed_cells: tuple[tuple[int, int], ...]
    iterations: int
    reason: str | None = None


def _adjacency(topology: IncrementalTopology):
    forward = {p: set() for p in topology.domains}
    reverse = {p: set() for p in topology.domains}
    for p, q, _direction in (
        topology.possible_links() + topology.possible_underground_links()
    ):
        forward[p].add(q)
        reverse[q].add(p)
    return forward, reverse


def _walk(starts: Iterable[tuple[int, int]], adjacency):
    seen = set(starts)
    queue = list(seen)
    for p in queue:
        for q in adjacency[p]:
            if q not in seen:
                seen.add(q)
                queue.append(q)
    return seen


def propagate_active_tiles(
    topology: IncrementalTopology,
    sources: Iterable[tuple[int, int]],
    sinks: Iterable[tuple[int, int]],
) -> ReachabilityResult:
    """Force tiles outside every possible source-to-sink path to be empty.

    The rule relies on Builderment's exact-check requirement that every
    placed piece must carry positive flow. A piece carrying positive flow
    must be reachable from a source and must have a directed path to a sink.
    The possible-link graph is an over-approximation, so absence of such a
    path is a sound reason to eliminate that piece choice.

    Cells with an empty-tile option are narrowed to {None}; if a dead cell
    has no empty option, the state is infeasible. Recompute after each wave
    because removing a tile can remove possible links and expose more dead
    cells.
    """
    source_set, sink_set = set(sources), set(sinks)
    if not source_set or not sink_set:
        raise ValueError("at least one source and one sink cell are required")
    if not source_set <= set(topology.domains) or not sink_set <= set(topology.domains):
        raise ValueError("source and sink cells must lie inside the topology grid")

    removed: list[tuple[int, int]] = []
    iterations = 0
    while True:
        iterations += 1
        forward, reverse = _adjacency(topology)
        reachable = _walk(source_set, forward)
        can_reach_sink = _walk(sink_set, reverse)
        if not (source_set & can_reach_sink):
            return ReachabilityResult(
                False, frozenset(reachable & can_reach_sink),
                tuple(removed), iterations,
                "no source can reach any sink through possible links",
            )
        if not (sink_set & reachable):
            return ReachabilityResult(
                False, frozenset(reachable & can_reach_sink),
                tuple(removed), iterations,
                "no sink is reachable from any source",
            )

        # Every specified source/sink is required to participate in a route.
        if not source_set <= can_reach_sink:
            return ReachabilityResult(
                False, frozenset(reachable & can_reach_sink),
                tuple(removed), iterations,
                "a required source cannot reach a sink",
            )
        if not sink_set <= reachable:
            return ReachabilityResult(
                False, frozenset(reachable & can_reach_sink),
                tuple(removed), iterations,
                "a required sink is unreachable from all sources",
            )

        active = reachable & can_reach_sink
        changed = False
        for cell in sorted(topology.domains):
            if cell in active:
                continue
            domain = topology.domains[cell]
            if None not in domain:
                return ReachabilityResult(
                    False, frozenset(active), tuple(removed), iterations,
                    f"dead cell {cell} has no empty-tile option",
                )
            if domain != frozenset({None}):
                topology.narrow(cell, {None})
                removed.append(cell)
                changed = True
        if not changed:
            return ReachabilityResult(
                True, frozenset(active), tuple(removed), iterations
            )
