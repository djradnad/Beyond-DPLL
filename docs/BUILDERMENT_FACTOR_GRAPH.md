# Builderment Surface Spatial/Arithmetic Factor Graph

This is the first end-to-end use of the mixed factor representation on actual
Builderment piece rules. It is a candidate spatial/arithmetic tensor network,
not a claim that it fully formalizes the user's Arithmetic Tensor Geometry.

## Local tile factors

Each tile factor has:
- a discrete piece variable;
- one shared Boolean index for every incident directed surface link or
  external port;
- exact rational variables for aggregate inflow and each incident link flow.

For each allowed piece and connection-bit assignment, the factor is built
from the pinned Builderment piece-flow relation. Incoming link flows sum
to tile inflow. Outgoing flows obey the exact belt pass-through or splitter
equal-share rule. A link bit is shared by both endpoint tile factors, so a
connection is admitted only when both pieces support it.

External input/output factors fix their link bit to connected and fix the
commodity flow vector to the requested source or mixed-output demand.

## Contraction

The solver uses mixed bucket contraction and its min-fill planner to
eliminate piece and link indices. As soon as a rational flow variable is no
longer shared with any remaining factor, it is projected immediately; tile
local inflow and unused-output variables can be eliminated before the full
grid is combined. Discrete alternatives are unioned as exact hybrid-relation
branches; they are not convexified. The final factor decides whether any
modeled flow exists.

The contraction records peak factor entries, arithmetic leaf
branches, arithmetic-variable count, and polyhedral row count. This is the
first experiment where spatial choices and arithmetic relations are
contracted together rather than handled by separate search propagators.

## Correctness boundary

The model currently supports:
- surface belts and splitters (B and S);
- rectangular grids;
- multiple input/output ports;
- one commodity per input;
- the reference checker's equal-share mix-mode output demands;
- exact rational capacity and splitter-flow relations.

It intentionally does **not** model underground first-exit links, machines,
arms, or the strict non-idle condition. Consequently, feasible=true means
that the factor model admits a flow; it is a relaxation of full layout
validity. feasible=false is a sound prune for the modeled surface rules.
Every surviving complete layout still requires the independent exact
Builderment checker.

## Tests

- A two-tile belt line.
- An incompatible input orientation rejected by factor joining.
- A two-input/two-output splitter network accepted and checked by the
  independent reference.
- A fixed alternative route that cannot deliver the required commodity mix,
  rejected by arithmetic contraction.

The next step is to compare this factor contraction with the integrated DFS
on the same tiny instances, recording peak entries, arithmetic branches,
row counts, and runtime. Then add tunnel and machine obligations without
weakening the semantics.
