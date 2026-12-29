# Piece-Choice Reachability Support

Cell-level reachability can force a dead cell empty, but it leaves many
unsupported orientations in active cells. This prototype tests each remaining
piece value separately.

For a candidate piece value at cell p:
1. Rebuild an isolated topology snapshot with the current domains.
2. Force p to that one piece value.
3. Recompute possible surface and first-exit underground links.
4. Check whether p still lies on a possible source-to-sink path and whether
   all required source and sink cells remain connected.

If not, that piece value is removed. The test is sound because every placed
Builderment piece must carry positive flow; any positive-flow piece must lie
on some source-to-sink route. The possible-link graph over-approximates
compatible layouts, so failure even in that graph proves lack of support.

## Current cost

The prototype rebuilds the topology for every tested piece value. This is
intentionally conservative and simple, but expensive. It is a test oracle
for a later reversible-trail implementation that can temporarily force a
domain value, update only affected surface/tunnel edges, and restore the
previous state.

## Tests

The tests remove wrong belt orientations at source, middle, and sink cells,
preserve tunnel entrance choices that support a first-exit path, and reject
states with no supported nonempty choice. The exhaustive 2×2 differential
test verifies that no piece selected by a reference-valid layout is removed.
