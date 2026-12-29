# Reversible Topology Domain Trail

The topology cache now supports reversible domain changes.

- `mark()` returns a checkpoint into the domain-change trail.
- `narrow(cell, values)` records the previous domain and incrementally updates
  incident surface edges and every first-exit tunnel candidate whose segment
  includes that cell.
- `restore(mark)` restores all domains changed after the checkpoint and
  repairs only the affected cached edges.
- `commit()` discards undo history while retaining the current domains and
  cache.

Nested marks are supported. Restoring an outer mark also undoes all nested
changes.

## Why this matters

The first piece-choice support prototype rebuilt the entire topology for
every candidate piece value. Reversible trials make those tests local:
temporarily force one value, inspect reachability, then undo it. This is also
the primitive needed for a backtracking search engine to avoid reconstructing
the topology after every decision.

## Tests

- Restore both surface and underground link changes.
- Restore nested marks independently.
- Run randomized cell restrictions and compare the restored cache against a
  freshly rebuilt topology.
- Validate invalid marks.

The trail currently records domain changes only. It does not yet trail
arithmetic rows, flow bounds, reachability summaries, or learned clauses.
Those will need coordinated checkpoints if the full solver is to backtrack
without rebuilding all propagator state.
