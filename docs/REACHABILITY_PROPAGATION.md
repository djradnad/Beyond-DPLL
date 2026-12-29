# Source-to-Sink Reachability Propagation

This propagator uses the union of possible surface and underground links.

For a set of required source cells S and sink cells T, compute:
- F: cells reachable forward from S;
- B: cells that can reach T (reverse reachability);
- A = F ∩ B: cells lying on at least one possible source-to-sink route.

Builderment's exact checker rejects every placed tile with zero inflow. A
placed tile outside A cannot carry positive flow on any source-to-sink route.
Because the topology graph is an over-approximation, absence from A is a
sound proof that the tile cannot be part of a valid layout.

If a cell outside A has an empty-tile option, its domain is reduced to empty.
If it has no empty option, the state is infeasible. The procedure repeats
because removing a tile can remove links and expose additional dead cells.

## Tunnel handling

The reachability graph includes possible first-exit underground links from
the incremental topology cache. This allows an underground path to preserve
a tile that would look disconnected in the surface-only graph.

## Tests

Tests cover dead optional tiles, dead required tiles, disconnected required
ports, underground-supported paths, and a disconnected directed cycle.
The 2×2 exhaustive differential test also checks that no layout accepted by
the pinned exact Builderment checker is rejected by this reachability rule.

## Limitations

- Source and sink ports are supplied as cells; port-direction compatibility
  is a separate constraint.
- The rule is cell-level. It does not yet remove individual piece choices
  from an otherwise active cell.
- It relies on the reference rule that every placed piece must be non-idle.
- It is a necessary-condition propagator, not a complete flow proof.
