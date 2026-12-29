"""Piece-value filtering using forced-choice source-to-sink reachability."""
from __future__ import annotations

from dataclasses import dataclass
from typing import Iterable

from .reachability import _adjacency, _walk, propagate_active_tiles
from .topology import IncrementalTopology


@dataclass(frozen=True)
class PieceSupportResult:
    feasible: bool
    checked_choices: int
    topology_forks: int
    removed_choices: tuple[tuple[tuple[int, int], str], ...]
    iterations: int
    reason: str | None = None


def _choice_has_route(
    topology: IncrementalTopology,
    cell: tuple[int, int],
    sources: set[tuple[int, int]],
    sinks: set[tuple[int, int]],
) -> bool:
    forward_graph, reverse_graph = _adjacency(topology)
    forward = _walk(sources, forward_graph)
    backward = _walk(sinks, reverse_graph)
    if not sources <= backward or not sinks <= forward:
        return False
    return cell in (forward & backward)


def propagate_piece_choices(
    topology: IncrementalTopology,
    sources: Iterable[tuple[int, int]],
    sinks: Iterable[tuple[int, int]],
) -> PieceSupportResult:
    """Remove piece values that cannot participate in any possible route.

    For each nonempty tile value, temporarily force that value in an
    independent topology snapshot. If the cell then lies on no possible
    source-to-sink path, that piece value cannot be used in any valid layout
    and is removed. The possible-link graph is an over-approximation, so
    absence of a path is a sound proof.

    This is stronger than cell-level reachability, but currently expensive:
    it rebuilds a topology snapshot for each tested value. It is intended as
    a prototype for a reversible trail-based implementation.
    """
    source_set, sink_set = set(sources), set(sinks)
    if not source_set or not sink_set:
        raise ValueError("at least one source and one sink cell are required")
    if not source_set <= set(topology.domains) or not sink_set <= set(topology.domains):
        raise ValueError("source and sink cells must lie inside the topology grid")

    checked = forks = iterations = 0
    removed: list[tuple[tuple[int, int], str]] = []
    while True:
        base = propagate_active_tiles(topology, source_set, sink_set)
        if not base.feasible:
            return PieceSupportResult(
                False, checked, forks, tuple(removed), iterations + base.iterations,
                base.reason,
            )
        iterations += 1
        changed = False
        for cell in sorted(topology.domains):
            domain = topology.domains[cell]
            unsupported = []
            for code in sorted((v for v in domain if v is not None)):
                checked += 1
                trial = topology.fork()
                forks += 1
                trial.narrow(cell, {code})
                if not _choice_has_route(trial, cell, source_set, sink_set):
                    unsupported.append(code)
            if not unsupported:
                continue
            new_domain = domain - set(unsupported)
            if not new_domain:
                return PieceSupportResult(
                    False, checked, forks, tuple(removed), iterations,
                    f"all piece choices at {cell} lack source-to-sink support",
                )
            topology.narrow(cell, new_domain)
            removed.extend((cell, code) for code in unsupported)
            changed = True
        if not changed:
            return PieceSupportResult(
                True, checked, forks, tuple(removed), iterations
            )
