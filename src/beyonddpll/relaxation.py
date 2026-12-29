"""Exact rational multi-commodity flow relaxation over possible topology links."""
from __future__ import annotations

from dataclasses import dataclass
from fractions import Fraction
from typing import Mapping, Sequence

from .polyhedral import PolyhedralRelation
from .topology import IncrementalTopology


@dataclass(frozen=True)
class FlowRelaxationResult:
    feasible: bool
    relation: PolyhedralRelation
    projected: PolyhedralRelation
    variables: int
    links: int
    projection_stats: dict[str, object]


def _q(value) -> Fraction:
    if isinstance(value, (bool, float)):
        raise TypeError("flow values must be exact integers or rational values")
    return Fraction(value)


def topology_flow_relaxation(
    topology: IncrementalTopology,
    sources: Mapping[tuple[int, int], Sequence[object]],
    sinks: Mapping[tuple[int, int], Sequence[object]],
    ncom: int,
    *,
    tile_capacity=1,
) -> FlowRelaxationResult:
    """Build and exactly test a necessary multi-commodity flow condition.

    All currently possible surface and first-exit underground links are
    treated as simultaneously available. Flow may be routed arbitrarily
    across them. For a fixed splitter with at least one forced internal
    output, equalities among forced outputs and upper bounds on optional
    outputs capture part of the equal-share rule. Other splitter subset
    choices and correlations between tile choices remain relaxed. This
    enlarges the feasible set, so infeasibility
    is a sound prune while feasibility is only inconclusive.

    Conservation is enforced separately for every commodity, while tile
    capacity is shared across all commodities. Fourier-Motzkin projection
    eliminates every edge-flow variable to decide feasibility over Q.
    """
    if isinstance(ncom, bool) or not isinstance(ncom, int) or ncom < 1:
        raise ValueError("ncom must be a positive integer")
    capacity = _q(tile_capacity)
    if capacity <= 0:
        raise ValueError("tile_capacity must be positive")

    source_values: dict[tuple[int, int], tuple[Fraction, ...]] = {}
    sink_values: dict[tuple[int, int], tuple[Fraction, ...]] = {}
    for mapping, destination in ((sources, source_values), (sinks, sink_values)):
        for p, vector in mapping.items():
            if p not in topology.domains:
                raise ValueError(f"flow port references a cell outside the grid: {p}")
            if len(vector) != ncom:
                raise ValueError("every flow vector must have ncom components")
            qvector = tuple(_q(value) for value in vector)
            if any(value < 0 for value in qvector):
                raise ValueError("flow values must be nonnegative")
            destination[p] = qvector

    surface = topology.possible_links()
    underground = topology.possible_underground_links()
    forced_surface = set(topology.forced_links())
    forced_underground = set(topology.forced_underground_links())
    edges = [
        (p, q, f"s{i}", (p, q, direction) in forced_surface)
        for i, (p, q, direction) in enumerate(surface)
    ] + [
        (p, q, f"u{i}", (p, q, direction) in forced_underground)
        for i, (p, q, direction) in enumerate(underground)
    ]

    variables: list[str] = []
    incoming = {
        p: [[] for _ in range(ncom)]
        for p in topology.domains
    }
    outgoing = {
        p: [[] for _ in range(ncom)]
        for p in topology.domains
    }
    forced_outgoing = {
        p: [[] for _ in range(ncom)]
        for p in topology.domains
    }
    optional_outgoing = {
        p: [[] for _ in range(ncom)]
        for p in topology.domains
    }
    inequalities = []
    for _p, _qcell, edge_id, is_forced in edges:
        for c in range(ncom):
            name = f"flow_{edge_id}_c{c}"
            variables.append(name)
            inequalities.append(({name: -1}, 0))
            outgoing[_p][c].append(name)
            incoming[_qcell][c].append(name)
            (forced_outgoing if is_forced else optional_outgoing)[_p][c].append(name)

    equations = []
    for p in sorted(topology.domains):
        source = source_values.get(p, (Fraction(0),) * ncom)
        sink = sink_values.get(p, (Fraction(0),) * ncom)
        for c in range(ncom):
            row: dict[str, Fraction] = {}
            for name in incoming[p][c]:
                row[name] = row.get(name, Fraction(0)) + 1
            for name in outgoing[p][c]:
                row[name] = row.get(name, Fraction(0)) - 1
            equations.append((row, sink[c] - source[c]))

        capacity_row: dict[str, Fraction] = {}
        for c in range(ncom):
            for name in incoming[p][c]:
                capacity_row[name] = capacity_row.get(name, Fraction(0)) + 1
        source_total = sum(source, Fraction(0))
        inequalities.append((capacity_row, capacity - source_total))

    # A fixed splitter divides every commodity equally among all connected
    # outputs. Forced outputs therefore carry equal flow. An optional output
    # carries either zero or that same share, so its flow cannot exceed a
    # forced output's flow. These are sound convex relaxations even when the
    # optional connection set is not yet decided.
    for p, domain in topology.domains.items():
        if len(domain) != 1:
            continue
        code = next(iter(domain))
        if code is None or not code.startswith("S"):
            continue
        for c in range(ncom):
            fixed = forced_outgoing[p][c]
            if not fixed:
                continue
            reference = fixed[0]
            for other in fixed[1:]:
                equations.append(({other: 1, reference: -1}, 0))
            for optional in optional_outgoing[p][c]:
                inequalities.append(({optional: 1, reference: -1}, 0))

    relation = PolyhedralRelation.from_equations(
        tuple(variables), equations, inequalities
    )
    projection_stats: dict[str, object] = {}
    projected = relation.project((), stats=projection_stats)
    return FlowRelaxationResult(
        not projected.inconsistent,
        relation,
        projected,
        len(variables),
        len(edges),
        projection_stats,
    )
