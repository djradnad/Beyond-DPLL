# Pinned Builderment Reference Snapshot

The following files are copied verbatim from the read-only repository
`djradnad/buildermentSim` at commit
`cdd3186402d96760c9c9531d7bcaaaacaefc3260` (2026-12-29):

| Snapshot | Source path | Source blob |
|---|---|---|
| `pieces.py` | `bmsolver/pieces.py` | `c840388359955af397d5684f48ca376c10cbe184` |
| `design.py` | `bmsolver/design.py` | `b3ae41900d63df9dd6a89817cc7b0e0bb4e6c058` |
| `check.py` | `bmsolver/check.py` | `fb1383fbad8576a05fb03559b904aa914cc945ba` |

They live under `src/beyonddpll/reference/builderment/` and are used as
read-only semantic references by tests. The original repository has not been
modified.

## Rules captured by this snapshot

- Belts accept from the back and both sides, and push in their facing
  direction.
- Splitters accept only from the back and push toward the front and both
  sides.
- A splitter shares its incoming flow equally among the outputs that are
  actually connected (including drained output ports).
- Underground entrances send flow to the first same-direction exit within
  the game's reach.
- Exact steady-state flow is solved with rational arithmetic, including
  feedback cycles.
- The independent checker rejects overfull tiles, stuck positive-flow
  pieces, and idle pieces, in addition to checking requested output flows.

These are reference facts for the supported belt/splitter/underground model.
The snapshot also includes storage-piece support in the source; the first
Beyond-DPLL local factor builder currently supports B/S/I/O only.

## Local factor builder

`builderment_factors.py` builds a conditional arithmetic relation for a
single piece, given its actual connected outgoing links. It models:
- exact equal splitter shares over connected outlets;
- exact pass-through for one-output pieces;
- zero flow when a piece has no outgoing connection and would otherwise be
  stuck;
- nonnegative commodity flows and a total tile capacity of one belt.

`builderment_piece_factor` enumerates the finite outlet masks as a discrete
index and attaches the corresponding exact rational relation.

The tests compare simple splitter layouts against the copied independent
`check.py` implementation. They are deliberately small micro-fixtures.
They do not yet encode full grid compatibility, first-exit tunnel routing,
multi-tile loops, machine footprints, or the complete Builderment search
problem.
