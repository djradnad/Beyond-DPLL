"""Surface-only Builderment factor graph over discrete links and rational flows.

This is an executable candidate spatial/arithmetic tensor representation. It
uses the pinned B/S piece rules, exact local flow relations, and the existing
finite-factor contraction engine. It intentionally omits tunnels, machines,
and the strict non-idle condition; an exact reference check remains required.
"""
from __future__ import annotations

from dataclasses import dataclass
from fractions import Fraction
from itertools import product
from typing import Iterable, Mapping, Sequence

from .builderment_factors import piece_flow_relation
from .contraction import ContractionResult, contract_discrete
from .geometry import SpatialArithmeticFactor
from .hybrid import HybridRelation
from .polyhedral import PolyhedralRelation
from .reference.builderment.pieces import accepts, push_dirs


@dataclass(frozen=True)
class SurfaceFactorGraphResult:
    feasible: bool
    factors: tuple[SpatialArithmeticFactor, ...]
    contraction: ContractionResult
    relation: HybridRelation


def _cell_name(cell: tuple[int, int]) -> str:
    return f"x{cell[0]}_y{cell[1]}"


def _edge_id(source: tuple[int, int], direction: int, target: tuple[int, int]) -> str:
    return (
        f"edge_{source[0]}_{source[1]}_d{direction}_"
        f"{target[0]}_{target[1]}"
    )


def _flow_name(edge: str, commodity: int) -> str:
    return f"flow_{edge}_c{commodity}"


def _tile_factor(
    cell: tuple[int, int],
    domain: Iterable[str | None],
    incoming: Sequence[tuple[str, int]],
    outgoing: Sequence[tuple[str, int]],
    ncom: int,
    edge_domains: Mapping[str, tuple[int, ...]],
    *,
    containment_row_limit: int,
) -> SpatialArithmeticFactor:
    domain_values = tuple(domain)
    piece_var = f"piece_{_cell_name(cell)}"
    edge_ids = tuple(sorted({edge for edge, _d in incoming + tuple(outgoing)}))
    discrete = (piece_var,) + edge_ids
    in_vars = tuple(f"in_{_cell_name(cell)}_c{c}" for c in range(ncom))
    edge_flows = {
        edge: tuple(_flow_name(edge, c) for c in range(ncom))
        for edge in edge_ids
    }
    deadout_vars = {
        f"deadout_{_cell_name(cell)}_d{d}_c{c}"
        for d in range(4) for c in range(ncom)
    }
    arithmetic = tuple(sorted(
        set(in_vars)
        | {name for flows in edge_flows.values() for name in flows}
        | deadout_vars
    ))
    entries = []

    for piece in sorted(domain_values, key=lambda value: (value is None, "" if value is None else value)):
        if piece is not None and (
            len(piece) != 2 or piece[0] not in "BS" or piece[1] not in "0123"
        ):
            raise ValueError("surface factor graph currently supports only B/S pieces and empty cells")

        bit_domains = []
        for edge, direction in incoming:
            supports = piece is not None and accepts(piece, direction)
            bit_domains.append(tuple(
                bit for bit in edge_domains[edge]
                if bit == 0 or supports
            ))
        for edge, direction in outgoing:
            supports = piece is not None and direction in push_dirs(piece)
            bit_domains.append(tuple(
                bit for bit in edge_domains[edge]
                if bit == 0 or supports
            ))

        for bits in product(*bit_domains):
            assignment = {piece_var: piece}
            incoming_bits = {}
            outgoing_bits = {}
            offset = 0
            for edge, _direction in incoming:
                incoming_bits[edge] = bits[offset]
                assignment[edge] = bits[offset]
                offset += 1
            for edge, _direction in outgoing:
                outgoing_bits[edge] = bits[offset]
                assignment[edge] = bits[offset]
                offset += 1

            variables = set(arithmetic)
            equations = []
            inequalities = []

            if piece is None:
                for name in variables:
                    equations.append(({name: 1}, 0))
            else:
                connected_outputs = tuple(
                    f"d{direction}"
                    for edge, direction in outgoing
                    if outgoing_bits[edge] == 1
                )
                local = piece_flow_relation(piece, connected_outputs, ncom)
                output_edge_by_direction = {
                    direction: edge for edge, direction in outgoing
                }
                rename: dict[str, str] = {}
                for name in local.variables:
                    if name.startswith("in_"):
                        commodity = int(name.split("_")[1])
                        rename[name] = in_vars[commodity]
                    elif name.startswith("out_d"):
                        _out, label, commodity_text = name.split("_")
                        direction = int(label[1:])
                        commodity = int(commodity_text)
                        edge = output_edge_by_direction.get(direction)
                        rename[name] = (
                            edge_flows[edge][commodity]
                            if edge is not None
                            else f"deadout_{_cell_name(cell)}_d{direction}_c{commodity}"
                        )

                for row in local._rows:
                    coefficients = {
                        rename[local.variables[i]]: row[i]
                        for i in range(len(local.variables))
                        if row[i]
                    }
                    inequalities.append((coefficients, row[-1]))

                for c in range(ncom):
                    row = {in_vars[c]: 1}
                    for edge, _direction in incoming:
                        flow = edge_flows[edge][c]
                        row[flow] = row.get(flow, 0) - 1
                        inequalities.append(({flow: -1}, 0))
                        if incoming_bits[edge] == 0:
                            equations.append(({flow: 1}, 0))
                    equations.append((row, 0))

                used_local_variables = set(rename.values())
                for name in deadout_vars - used_local_variables:
                    equations.append(({name: 1}, 0))
                for edge, _direction in outgoing:
                    if outgoing_bits[edge] == 0:
                        for flow in edge_flows[edge]:
                            equations.append(({flow: 1}, 0))
                    else:
                        for flow in edge_flows[edge]:
                            inequalities.append(({flow: -1}, 0))

            relation = PolyhedralRelation.from_equations(
                arithmetic, equations, inequalities
            )
            hybrid = HybridRelation(
                arithmetic, (relation,),
                containment_row_limit=containment_row_limit,
            )
            entries.append((assignment, hybrid))

    return SpatialArithmeticFactor(discrete, arithmetic, entries)


def _port_factor(
    edge: str,
    amounts: Sequence[Fraction],
    *,
    containment_row_limit: int,
) -> SpatialArithmeticFactor:
    variables = tuple(_flow_name(edge, c) for c in range(len(amounts)))
    equations = [
        ({variables[c]: 1}, amounts[c])
        for c in range(len(amounts))
    ]
    relation = PolyhedralRelation.from_equations(variables, equations, ())
    hybrid = HybridRelation(
        variables, (relation,), containment_row_limit=containment_row_limit
    )
    return SpatialArithmeticFactor(
        (edge,), variables, (({edge: 1}, hybrid),)
    )


def build_surface_factor_graph(
    width: int,
    height: int,
    domains: Mapping[tuple[int, int], Iterable[str | None]],
    input_ports: Sequence[tuple[tuple[int, int], int]],
    output_ports: Sequence[tuple[tuple[int, int], int]],
    *,
    rates: Sequence[object] | None = None,
    containment_row_limit: int = 128,
) -> tuple[SpatialArithmeticFactor, ...]:
    """Build local tile and external-port factors for a surface-only grid."""
    if (
        isinstance(width, bool) or isinstance(height, bool)
        or not isinstance(width, int) or not isinstance(height, int)
        or width < 1 or height < 1
    ):
        raise ValueError("grid dimensions must be positive integers")
    cells = {(x, y) for y in range(height) for x in range(width)}
    if set(domains) != cells:
        raise ValueError("domains must cover every grid cell exactly once")
    if not input_ports or not output_ports:
        raise ValueError("at least one input and output port are required")
    directions = ((0, -1), (-1, 0), (0, 1), (1, 0))
    for cell, direction in tuple(input_ports) + tuple(output_ports):
        if cell not in cells or direction not in range(4):
            raise ValueError("ports must reference grid cells and directions 0..3")
    for cell, direction in input_ports:
        dx, dy = directions[direction]
        external = (cell[0] - dx, cell[1] - dy)
        if external in cells:
            raise ValueError("input ports must face into the grid from its boundary")
    for cell, direction in output_ports:
        dx, dy = directions[direction]
        external = (cell[0] + dx, cell[1] + dy)
        if external in cells:
            raise ValueError("output ports must face out of the grid boundary")
    if containment_row_limit < 1:
        raise ValueError("containment_row_limit must be positive")

    ncom, nout = len(input_ports), len(output_ports)
    if rates is None:
        default = min(Fraction(1), Fraction(nout, ncom))
        rate_values = tuple(default for _ in input_ports)
    else:
        rate_inputs = tuple(rates)
        if any(isinstance(value, (bool, float)) for value in rate_inputs):
            raise TypeError("rates must be exact integers or rational values")
        rate_values = tuple(Fraction(value) for value in rate_inputs)
    if len(rate_values) != ncom or any(value <= 0 for value in rate_values):
        raise ValueError("rates must contain one positive value per input")

    domain_values = {cell: tuple(values) for cell, values in domains.items()}
    incoming: dict[tuple[int, int], list[tuple[str, int]]] = {p: [] for p in cells}
    outgoing: dict[tuple[int, int], list[tuple[str, int]]] = {p: [] for p in cells}
    edge_domains: dict[str, tuple[int, ...]] = {}
    for x, y in sorted(cells):
        p = (x, y)
        for direction, (dx, dy) in enumerate(((0, -1), (-1, 0), (0, 1), (1, 0))):
            q = (x + dx, y + dy)
            if q not in cells:
                continue
            edge = _edge_id(p, direction, q)
            outgoing[p].append((edge, direction))
            incoming[q].append((edge, direction))
            source_values = [code for code in domain_values[p] if code is not None]
            target_values = [code for code in domain_values[q] if code is not None]
            possible = (
                any(direction in push_dirs(code) for code in source_values)
                and any(accepts(code, direction) for code in target_values)
            )
            forced = (
                bool(source_values) and len(source_values) == len(domain_values[p])
                and bool(target_values) and len(target_values) == len(domain_values[q])
                and all(direction in push_dirs(code) for code in source_values)
                and all(accepts(code, direction) for code in target_values)
            )
            edge_domains[edge] = (1,) if forced else ((0, 1) if possible else (0,))

    factors: list[SpatialArithmeticFactor] = []
    for i, ((cell, direction), rate) in enumerate(zip(input_ports, rate_values)):
        edge = f"portin_{i}_{_cell_name(cell)}_d{direction}"
        incoming[cell].append((edge, direction))
        edge_domains[edge] = (1,)
        amounts = [Fraction(0)] * ncom
        amounts[i] = rate
        factors.append(_port_factor(
            edge, amounts, containment_row_limit=containment_row_limit
        ))

    for i, (cell, direction) in enumerate(output_ports):
        edge = f"portout_{i}_{_cell_name(cell)}_d{direction}"
        outgoing[cell].append((edge, direction))
        edge_domains[edge] = (1,)
        amounts = [rate / nout for rate in rate_values]
        factors.append(_port_factor(
            edge, amounts, containment_row_limit=containment_row_limit
        ))

    # Port factors share their edge bits and flow variables with tile factors.
    tile_factors = []
    for cell in sorted(cells):
        tile_factors.append(_tile_factor(
            cell, domain_values[cell], tuple(incoming[cell]), tuple(outgoing[cell]),
            ncom, edge_domains, containment_row_limit=containment_row_limit,
        ))
    return tuple(tile_factors + factors)


def solve_surface_factor_graph(
    width: int,
    height: int,
    domains: Mapping[tuple[int, int], Iterable[str | None]],
    input_ports: Sequence[tuple[tuple[int, int], int]],
    output_ports: Sequence[tuple[tuple[int, int], int]],
    *,
    rates: Sequence[object] | None = None,
    containment_row_limit: int = 128,
) -> SurfaceFactorGraphResult:
    """Contract all discrete indices, then project all rational flows."""
    factors = build_surface_factor_graph(
        width, height, domains, input_ports, output_ports,
        rates=rates, containment_row_limit=containment_row_limit,
    )
    contraction = contract_discrete(factors)
    if contraction.factor.entry_count:
        arithmetic_free = contraction.factor.eliminate_arithmetic(())
        relation = arithmetic_free.relation_for({})
    else:
        relation = HybridRelation((), ())
    if relation is None:
        relation = HybridRelation((), ())
    return SurfaceFactorGraphResult(
        bool(relation.branches), factors, contraction, relation
    )
