"""Exact single-commodity max-flow relaxation over cached Builderment topology."""
from __future__ import annotations

from dataclasses import dataclass
from fractions import Fraction
from typing import Mapping

from .topology import IncrementalTopology


@dataclass(frozen=True)
class MaxFlowResult:
    value: Fraction
    required: Fraction
    feasible: bool
    surface_links: int
    underground_links: int


def _q(value) -> Fraction:
    if isinstance(value, (bool, float)):
        raise TypeError("flow capacities must be exact integers or rational values")
    return Fraction(value)


def topology_maxflow(
    topology: IncrementalTopology,
    source_supply: Mapping[tuple[int, int], object],
    sink_demand: Mapping[tuple[int, int], object],
    *,
    tile_capacity=1,
) -> MaxFlowResult:
    """Check a necessary aggregate-capacity condition using the cached graph.

    Tile in/out splitting enforces the one-belt capacity. Surface and
    underground possible links are treated as independent arbitrary-capacity
    arcs. Splitter equal-share rules and mutually exclusive topology choices
    are intentionally relaxed, so this test can prove infeasibility but
    cannot prove exact Builderment feasibility.
    """
    cap = _q(tile_capacity)
    if cap <= 0:
        raise ValueError("tile_capacity must be positive")
    for mapping in (source_supply, sink_demand):
        for p, value in mapping.items():
            if p not in topology.domains:
                raise ValueError(f"flow port references a cell outside the grid: {p}")
            if _q(value) < 0:
                raise ValueError("source and sink amounts must be nonnegative")

    supplies = {p: _q(v) for p, v in source_supply.items() if _q(v) > 0}
    demands = {p: _q(v) for p, v in sink_demand.items() if _q(v) > 0}
    required = sum(demands.values(), Fraction(0))
    total_supply = sum(supplies.values(), Fraction(0))
    surface = topology.possible_links()
    underground = topology.possible_underground_links()

    if total_supply < required:
        return MaxFlowResult(total_supply, required, False, len(surface), len(underground))
    if required == 0:
        return MaxFlowResult(Fraction(0), Fraction(0), True, len(surface), len(underground))

    graph: dict[object, dict[object, Fraction]] = {}

    def add_edge(u, v, capacity: Fraction):
        graph.setdefault(u, {})
        graph.setdefault(v, {})
        graph[u][v] = graph[u].get(v, Fraction(0)) + capacity
        graph[v].setdefault(u, Fraction(0))

    source_node, sink_node = ("super-source",), ("super-sink",)
    for p in topology.domains:
        pin, pout = ("in", p), ("out", p)
        add_edge(pin, pout, cap)
    infinite = total_supply + required + 1
    for p, q, _direction in surface + underground:
        add_edge(("out", p), ("in", q), infinite)
    for p, amount in supplies.items():
        add_edge(source_node, ("in", p), amount)
    for p, amount in demands.items():
        add_edge(("out", p), sink_node, amount)

    flow = Fraction(0)
    while True:
        parent: dict[object, object | None] = {source_node: None}
        queue = [source_node]
        for u in queue:
            if sink_node in parent:
                break
            for v, residual in graph[u].items():
                if residual > 0 and v not in parent:
                    parent[v] = u
                    queue.append(v)
                    if v == sink_node:
                        break
        if sink_node not in parent:
            break

        bottleneck = infinite
        v = sink_node
        while parent[v] is not None:
            u = parent[v]
            bottleneck = min(bottleneck, graph[u][v])
            v = u
        v = sink_node
        while parent[v] is not None:
            u = parent[v]
            graph[u][v] -= bottleneck
            graph[v][u] += bottleneck
            v = u
        flow += bottleneck

    return MaxFlowResult(flow, required, flow >= required, len(surface), len(underground))
