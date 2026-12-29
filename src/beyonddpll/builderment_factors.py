"""Local arithmetic factors derived from the pinned Builderment reference rules."""
from __future__ import annotations

from fractions import Fraction
from typing import Sequence

from .geometry import SpatialArithmeticFactor
from .hybrid import HybridRelation
from .polyhedral import PolyhedralRelation
from .reference.builderment.pieces import push_dirs


def _output_labels(piece_code: str) -> tuple[str, ...]:
    kind, orientation = piece_code[0], int(piece_code[1])
    if kind == "I":
        return ("tunnel",)
    return tuple(f"d{direction}" for direction in push_dirs(piece_code))


def piece_flow_relation(
    piece_code: str,
    connected_outputs: Sequence[str],
    ncom: int = 1,
) -> PolyhedralRelation:
    """Exact local flow relation for one Builderment belt/splitter/tunnel tile.

    in_c is aggregate inflow of commodity c. out_LABEL_c is the flow sent
    through one connected outgoing link, including a sink port. Geometry and
    port compatibility decide which links are connected; this function
    models the reference flow rule conditional on that connection set.

    The tile's total inflow is capped at one belt. Splitters divide equally
    among connected outputs. Belts and tunnel pieces pass their entire inflow
    through their single outgoing connection. A tile with no outgoing
    connection must carry zero flow to satisfy the no-stuck-piece condition.
    """
    if len(piece_code) != 2 or piece_code[0] not in "BSIO" or piece_code[1] not in "0123":
        raise ValueError(f"unsupported Builderment piece code {piece_code!r}")
    if isinstance(ncom, bool) or not isinstance(ncom, int) or ncom < 1:
        raise ValueError("ncom must be a positive integer")
    labels = _output_labels(piece_code)
    connected = tuple(connected_outputs)
    if len(set(connected)) != len(connected):
        raise ValueError("connected output labels must be unique")
    if any(label not in labels for label in connected):
        raise ValueError("connected output is not physically exposed by this piece")
    if piece_code[0] != "S" and len(connected) > 1:
        raise ValueError("this Builderment piece has at most one outgoing connection")

    variables = tuple(
        [f"in_{c}" for c in range(ncom)] +
        [f"out_{label}_{c}" for label in labels for c in range(ncom)]
    )
    equations = []
    inequalities = []
    k = len(connected)
    for c in range(ncom):
        incoming = f"in_{c}"
        inequalities.append(({incoming: -1}, 0))
        if not connected:
            equations.append(({incoming: 1}, 0))
        for label in labels:
            outgoing = f"out_{label}_{c}"
            inequalities.append(({outgoing: -1}, 0))
            if label not in connected:
                equations.append(({outgoing: 1}, 0))
            elif piece_code[0] == "S":
                equations.append(({outgoing: 1, incoming: -Fraction(1, k)}, 0))
            else:
                equations.append(({outgoing: 1, incoming: -1}, 0))
    inequalities.append(({f"in_{c}": 1 for c in range(ncom)}, 1))
    return PolyhedralRelation.from_equations(variables, equations, inequalities)


def builderment_piece_factor(piece_code: str, ncom: int = 1) -> SpatialArithmeticFactor:
    """Enumerate the exact arithmetic behavior for every possible outlet mask.

    The finite discrete index outlet_mask describes which physically exposed
    outputs are connected. It is an interface choice, not a complete grid
    geometry model.
    """
    labels = _output_labels(piece_code)
    variables = tuple(
        [f"in_{c}" for c in range(ncom)] +
        [f"out_{label}_{c}" for label in labels for c in range(ncom)]
    )
    entries = []
    for mask in range(1 << len(labels)):
        connected = tuple(label for i, label in enumerate(labels) if mask & (1 << i))
        relation = piece_flow_relation(piece_code, connected, ncom)
        entries.append(({"outlet_mask": mask}, HybridRelation.singleton(relation)))
    return SpatialArithmeticFactor(("outlet_mask",), variables, entries)
