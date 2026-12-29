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

## Reversible implementation

Candidate values are now tested by marking the topology trail, narrowing the
cell to one value, checking reachability against the incrementally updated
surface/tunnel graph, and restoring the mark. Only edges incident to the
temporary domain change are recomputed; no full topology rebuild is needed.
The result reports the number of temporary restrictions and edge
recomputations so this can be compared against a future full search.

## Tests

The tests remove wrong belt orientations at source, middle, and sink cells,
preserve tunnel entrance choices that support a first-exit path, and reject
states with no supported nonempty choice. The exhaustive 2×2 differential
test verifies that no piece selected by a reference-valid layout is removed.
