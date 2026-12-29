# Factor Contraction and Elimination Ordering

The mixed factor representation creates a second search problem: choosing the
order in which internal variables are eliminated. This is the same structural
issue that appears in variable elimination, junction trees, tensor networks,
and frontier dynamic programming.

## Prototype

`min_fill_order` builds a primal graph over both discrete and arithmetic
variables. A factor makes its full scope a clique. Shared arithmetic variables
therefore connect spatial choices even when those choices do not occur in the
same local factor.

The planner chooses a discrete variable by:
1. minimum missing edges among its current neighbors (min-fill);
2. estimated product of neighboring discrete-domain cardinalities;
3. estimated product of factor table/leaf sizes in its bucket;
4. degree and variable name as deterministic tie-breakers.

`contract_discrete` performs exact bucket elimination using the factor
composition and discrete projection operations. It records peak table entries
and arithmetic leaf branches.

## Initial test

A four-variable binary chain is contracted in two ways:
- min-fill removes an endpoint before the interior;
- a deliberately poor order removes the middle variables first.

Both produce the same final factor signature, while min-fill has a smaller
peak explicit table. This is a small controlled example, not yet a Builderment
benchmark.

## Limitations and next measurements

- Domain sizes are inferred from the union of explicit values across all factors
  containing each discrete variable; values absent from every table are unknown.
- Bucket-size tie-breakers use original input-factor entry/leaf counts. They do
  not predict the sizes of intermediate factors created during elimination.
- The arithmetic part of the score is a crude leaf-count estimate.
- The planner currently eliminates only discrete variables.
- It does not yet estimate Fourier-Motzkin facet growth, rational coefficient
  bit growth, tunnel-range obligations, or witness/provenance cost.
- A real comparison should record peak entries, peak polyhedral branches,
  inequality counts, coefficient bit lengths, and contraction time on the
  same factorization under several orders.

Min-fill is a heuristic, not a proof of optimal contraction order. The exact
result must be independent of the chosen order; tests enforce this on small
instances.
