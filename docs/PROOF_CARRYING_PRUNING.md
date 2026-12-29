# Proof-Carrying, Size-Specific Configuration Pruning

## Purpose

The first pruning implementation is deliberately conservative. Registering a
configuration makes it a candidate at each declared size. Unknown means
"still possible"; it never means "probably redundant". A candidate is removed
only by an explicit impossibility certificate or by propagating one through
an explicitly supplied realizability implication.

This is an abstract proof ledger. It does not yet parse Builderment flow
configurations, infer geometric lower bounds, or inspect BuildermentSim. Those
integrations require verified semantics and independent test fixtures.

## Logical contract

Write R(C,s) for "configuration C has a valid realization at exact size s".

An implication record asserts:

    R(A,s) => R(B,s)

If B is proven impossible at s, then A is impossible at s:

    not R(B,s) => not R(A,s)

Implications are directional. Equivalence requires two separately justified
implications. Each implication names the exact sizes for which its proof
applies. The implementation never infers width/height monotonicity or transfers
a proof to a different size.

A direct impossibility certificate names a rule, explanation, and evidence
reference. Derived certificates retain both the implication and the
certificate they depend on, making the deduction chain inspectable.

A `MinimumDimensionProof` supplies a necessary lower bound for one dimension
of one configuration. The ledger applies it to that configuration's declared
candidate sizes and rejects each size below the bound. The update is atomic:
a conflict with any registered witness leaves the ledger unchanged. This is
currently a per-dimension bound, not a coupled width/height Pareto envelope.

## Witness consistency

A concrete realization witness and an impossibility certificate for the same
configuration-size pair are contradictory. The ledger rejects either
operation if the other has already been recorded. It also rejects a proof
propagation that would contradict an existing witness. This is a consistency
check on supplied claims, not a verifier of the mathematical proof itself.

## What is not implemented yet

- No automatic implication discovery from similar-looking configurations.
- No automatic geometric or arithmetic lower-bound derivation; callers must supply and justify each bound.
- No assumption that a configuration feasible at one size is feasible at a
  larger size.
- No claim that two configurations are interchangeable for layout counting,
  enumeration, or optimization.
- No Builderment-specific pruning until exact reference semantics and
  exhaustive small-instance differential tests are available.

## Next experimental steps

1. Connect this ledger to canonical flow/partial-configuration identifiers
   without treating scheduling piles as semantic classes.
2. Add independently checkable arithmetic and geometry proof objects.
3. Build tiny Builderment fixtures from the authoritative reference rules.
4. Compare each proposed rejection against exhaustive realization at every
   tested size; preserve every counterexample as a regression test.
5. Add proof statistics to the configuration-count ledger: raw candidates,
   direct impossibilities, implication-derived impossibilities, witnesses,
   and unresolved candidates.
