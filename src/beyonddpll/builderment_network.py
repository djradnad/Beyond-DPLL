"""Exact factorized flow relations for fixed Builderment layouts.

This module is a research bridge between the pinned reference simulator and
the generic polyhedral algebra. It assumes the discrete layout is fixed and
builds one local rational relation per tile, sharing variables along links.
"""
from __future__ import annotations

from fractions import Fraction
from typing import Mapping, Sequence

from .polyhedral import PolyhedralRelation
from .reference.builderment.design import Design
from .reference.builderment.pieces import push_dirs


def _tile_name(p: tuple[int, int]) -> str:
    return f"x{p[0]}_y{p[1]}"


def _link_name(p: tuple[int, int], q: tuple[int, int], commodity: int) -> str:
    return f"link_{_tile_name(p)}_{_tile_name(q)}_c{commodity}"


def _sink_name(p: tuple[int, int], direction: int, commodity: int) -> str:
    return f"sink_{_tile_name(p)}_d{direction}_c{commodity}"


def _invertible(matrix: list[list[Fraction]]) -> bool:
    """Exact rational nonsingularity test."""
    a = [row[:] for row in matrix]
    n = len(a)
    for col in range(n):
        pivot = next((r for r in range(col, n) if a[r][col]), None)
        if pivot is None:
            return False
        a[col], a[pivot] = a[pivot], a[col]
        scale = a[col][col]
        a[col] = [v / scale for v in a[col]]
        for r in range(n):
            if r == col or not a[r][col]:
                continue
            factor = a[r][col]
            a[r] = [x - factor * y for x, y in zip(a[r], a[col])]
    return True


def fixed_layout_flow_relation(
    design: Design,
    sources: Mapping[tuple[int, int], Sequence[object]],
    sinks: Sequence[tuple[tuple[int, int], int]],
    ncom: int,
) -> tuple[PolyhedralRelation, dict[tuple[tuple[int, int], int], tuple[str, ...]]]:
    """Compose exact local flow factors for a fixed layout.

    Returns a relation over the per-commodity sink-flow variables and a map
    from each sink port to those variable names. Raises ValueError for a
    singular steady-state network, matching the reference flow semantics.

    This prototype handles the fixed belt/splitter/underground graph. It does
    not choose tile placements, enforce the global non-idle-piece condition,
    or reconstruct layout witnesses.
    """
    if isinstance(ncom, bool) or not isinstance(ncom, int) or ncom < 1:
        raise ValueError("ncom must be a positive integer")
    tiles = design.tiles
    if not tiles:
        raise ValueError("design must contain at least one tile")
    for p, vector in sources.items():
        if p not in tiles or len(vector) != ncom:
            raise ValueError("every source must name a tile and ncom flow values")
        if any(isinstance(value, (bool, float)) for value in vector):
            raise TypeError("source flows must be exact integers or rational values")

    links = list(design.links())
    active_sinks = [
        (p, d) for p, d in sinks
        if p in tiles and d in push_dirs(tiles[p])
    ]
    if len(set(active_sinks)) != len(active_sinks):
        raise ValueError("sink ports must be unique")
    outgoing: dict[tuple[int, int], list[tuple[str, tuple[int, int] | int]]] = {
        p: [] for p in tiles
    }
    incoming: dict[tuple[int, int], list[tuple[int, int]]] = {p: [] for p in tiles}
    for p, q, _kind in links:
        outgoing[p].append(("link", q))
        incoming[q].append(p)
    for p, d in active_sinks:
        outgoing[p].append(("sink", d))

    # The steady-state matrix is I - A, with A[q,p] equal to the share of
    # tile p routed to q. A singular matrix is a closed flow class.
    ordered = sorted(tiles)
    index = {p: i for i, p in enumerate(ordered)}
    matrix = [[Fraction(int(i == j)) for j in range(len(ordered))]
              for i in range(len(ordered))]
    for p, q, _kind in links:
        k = len(outgoing[p])
        share = Fraction(1, k) if tiles[p][0] == "S" and k else (Fraction(1) if k else Fraction(0))
        matrix[index[q]][index[p]] -= share
    if not _invertible(matrix):
        raise ValueError("flow has no unique steady state (closed cycle without an exit)")

    local_relations: list[PolyhedralRelation] = []
    sink_variables: dict[tuple[tuple[int, int], int], tuple[str, ...]] = {}
    for p in ordered:
        total_vars = [f"total_{_tile_name(p)}_c{c}" for c in range(ncom)]
        incoming_names = [
            _link_name(q, p, c)
            for q in sorted(incoming[p])
            for c in range(ncom)
        ]
        outgoing_names: list[str] = []
        out_records: list[tuple[str, str, int]] = []
        for kind, target in outgoing[p]:
            for c in range(ncom):
                if kind == "link":
                    q = target
                    name = _link_name(p, q, c)
                    out_records.append((name, kind, c))
                else:
                    d = target
                    name = _sink_name(p, d, c)
                    out_records.append((name, kind, c))
                outgoing_names.append(name)
        variables = tuple(dict.fromkeys(total_vars + incoming_names + outgoing_names))
        equations = []
        inequalities = []
        k = len(outgoing[p])
        share = Fraction(1, k) if tiles[p][0] == "S" and k else (Fraction(1) if k else Fraction(0))
        source = sources.get(p, [0] * ncom)
        for c in range(ncom):
            total = total_vars[c]
            conservation = {total: 1}
            for q in sorted(incoming[p]):
                conservation[_link_name(q, p, c)] = -1
            equations.append((conservation, Fraction(source[c])))
            inequalities.append(({total: -1}, 0))
            if not k:
                equations.append(({total: 1}, 0))
            for name, _kind, commodity in out_records:
                if commodity != c:
                    continue
                equations.append(({name: 1, total: -share}, 0))
                inequalities.append(({name: -1}, 0))
        inequalities.append(({name: 1 for name in total_vars}, 1))
        local_relations.append(
            PolyhedralRelation.from_equations(variables, equations, inequalities)
        )

    # Compose the tile factors. Each link name is shared by exactly its source
    # and destination tile factors; sink variables remain on the outer boundary.
    local_relations.sort(key=lambda relation: (len(relation.variables), relation.variables))
    combined = local_relations[0]
    for relation in local_relations[1:]:
        combined = combined.compose(relation)

    retained = []
    for p, d in active_sinks:
        names = tuple(_sink_name(p, d, c) for c in range(ncom))
        sink_variables[(p, d)] = names
        retained.extend(names)
    projected = combined.project(tuple(retained))
    return projected, sink_variables
