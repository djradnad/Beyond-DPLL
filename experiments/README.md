# Experiment Protocol

## Purpose

Make performance and correctness claims reproducible. Finding a layout, proving infeasibility, proving optimality, and enumerating every layout are separate tasks and must be reported separately.

## Required instance record

Each benchmark instance should have:
- stable ID and source/generator;
- complete constraints and board dimensions;
- supported piece/module set;
- symmetry and equivalence rules;
- objective, if any;
- expected status when independently known;
- checksum of the serialized instance.

## Required run record

Record:
- solver name, version/commit, compiler and build flags;
- machine/CPU, memory, operating system;
- seed and deterministic settings;
- wall time and CPU time;
- peak memory;
- states/nodes expanded and pruned, where available;
- exact result status: SAT, UNSAT, OPTIMAL, ENUMERATION_COMPLETE, or UNKNOWN;
- whether an independent verifier accepted every returned solution;
- proof/certificate path or reason no proof was produced.

## Comparison rules

- Use the same instance and resource limits across solvers.
- Separate time-to-first-solution from time-to-proof and time-to-exhaustive-enumeration.
- Report timeouts as UNKNOWN, never UNSAT.
- Report all solutions only when the enumeration procedure has a defensible completeness argument.
- Include small instances where exhaustive ground truth is available.
- Do not compare a solver's SAT-finding time with another solver's full proof time as if they were the same task.

## First benchmark ladder

1. Hand-verifiable tiny layouts to validate semantics.
2. Exhaustively enumerable small grids to validate state equivalence and pruning.
3. Existing balancer instances with known feasible layouts.
4. Narrow-grid instances where frontier width is a controlled parameter.
5. Instances requiring underground/nonlocal routing.
6. Machine and robot-arm cases as their semantics become supported.
7. Standard SAT/SMT/CP instances to test transfer beyond Builderment.

## Baselines

Keep the existing Builderment implementations as read-only baselines. Add established external solvers only where the encoding preserves the same problem semantics and the comparison is meaningful.
