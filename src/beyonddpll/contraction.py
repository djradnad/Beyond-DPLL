"""Discrete variable elimination and a weighted min-fill contraction planner."""
from __future__ import annotations

from collections import Counter
from dataclasses import dataclass
from math import prod
from typing import Iterable, Sequence

from .geometry import SpatialArithmeticFactor


@dataclass(frozen=True)
class ContractionPlan:
    order: tuple[str, ...]
    estimated_fill_edges: int
    estimated_bucket_product: int


@dataclass(frozen=True)
class ContractionResult:
    factor: SpatialArithmeticFactor
    order: tuple[str, ...]
    peak_entries: int
    peak_leaf_branches: int
    peak_arithmetic_variables: int = 0
    peak_polyhedral_rows: int = 0


def _complexity(factor: SpatialArithmeticFactor) -> int:
    leaves = sum(len(relation.branches) for _, relation in factor._entries.values())
    return max(1, factor.entry_count) * max(1, leaves)


def min_fill_order(
    factors: Sequence[SpatialArithmeticFactor],
    variables: Iterable[str] | None = None,
) -> ContractionPlan:
    """Choose a deterministic min-fill order over discrete variables.

    The primal graph includes both discrete and arithmetic variables: two
    discrete choices that meet through a shared flow variable are therefore
    not treated as independent. Discrete-domain cardinalities and current
    factor table sizes break ties. This is a heuristic cost model, not a
    complexity guarantee.
    """
    candidates = set(variables) if variables is not None else {
        v for factor in factors for v in factor.discrete
    }
    known = {v for factor in factors for v in factor.discrete}
    if not candidates <= known:
        raise ValueError(f"unknown discrete variables: {sorted(candidates - known)}")

    graph: dict[tuple[str, str], set[tuple[str, str]]] = {}
    domain_sizes: dict[str, int] = {}
    for factor in factors:
        scope = [("d", v) for v in factor.discrete] + [
            ("a", v) for v in factor.arithmetic
        ]
        for node in scope:
            graph.setdefault(node, set())
        for i, left in enumerate(scope):
            for right in scope[i + 1:]:
                graph[left].add(right)
                graph[right].add(left)
        for i, variable in enumerate(factor.discrete):
            values = {_value for _value in (
                assignment[i] for assignment in factor.assignments
            )}
            domain_sizes[variable] = max(domain_sizes.get(variable, 1), len(values), 1)

    remaining = {("d", v) for v in candidates}
    order: list[str] = []
    total_fill = 0
    bucket_product = 1

    while remaining:
        scored = []
        for node in remaining:
            neighbors = graph[node]
            ordered_neighbors = sorted(neighbors)
            fill = sum(
                1 for i, left in enumerate(ordered_neighbors)
                for right in ordered_neighbors[i + 1:]
                if right not in graph[left]
            )
            weighted = prod(
                domain_sizes.get(name, 1) if kind == "d" else 1
                for kind, name in ordered_neighbors
            )
            bucket = prod(
                max(1, _complexity(factor))
                for factor in factors
                if name_in_factor(node[1], factor)
            )
            scored.append(((fill, weighted, bucket, len(neighbors), node[1]), node, fill, bucket))
        _, chosen, fill, bucket = min(scored, key=lambda item: item[0])
        total_fill += fill
        bucket_product = max(bucket_product, bucket)

        neighbors = list(graph[chosen])
        for i, left in enumerate(neighbors):
            for right in neighbors[i + 1:]:
                graph[left].add(right)
                graph[right].add(left)
        for neighbor in neighbors:
            graph[neighbor].discard(chosen)
        graph.pop(chosen)
        remaining.remove(chosen)
        order.append(chosen[1])

    return ContractionPlan(tuple(order), total_fill, bucket_product)


def name_in_factor(variable: str, factor: SpatialArithmeticFactor) -> bool:
    return variable in factor.discrete


def contract_discrete(
    factors: Sequence[SpatialArithmeticFactor],
    order: Sequence[str] | None = None,
) -> ContractionResult:
    """Exact bucket elimination of discrete indices; arithmetic variables remain."""
    work = list(factors)
    if not work:
        raise ValueError("at least one factor is required")
    selected = tuple(order) if order is not None else min_fill_order(work).order
    present = {v for factor in work for v in factor.discrete}
    if len(set(selected)) != len(selected) or not set(selected) <= present:
        raise ValueError("elimination order must contain unique present discrete variables")

    peak_entries = max((factor.entry_count for factor in work), default=0)
    peak_leaves = max((
        sum(len(relation.branches) for _, relation in factor._entries.values())
        for factor in work
    ), default=0)

    for variable in selected:
        bucket = [factor for factor in work if variable in factor.discrete]
        if not bucket:
            continue
        work = [factor for factor in work if variable not in factor.discrete]
        bucket.sort(key=_complexity)
        combined = bucket[0]
        for factor in bucket[1:]:
            combined = combined.compose(factor)
            peak_entries = max(peak_entries, combined.entry_count)
            peak_leaves = max(
                peak_leaves,
                sum(len(relation.branches) for _, relation in combined._entries.values()),
            )
            if combined.entry_count == 0:
                break
        reduced = combined.eliminate_discrete(variable)
        peak_entries = max(peak_entries, reduced.entry_count)
        peak_leaves = max(
            peak_leaves,
            sum(len(relation.branches) for _, relation in reduced._entries.values()),
        )
        work.append(reduced)

    work.sort(key=_complexity)
    combined = work[0]
    for factor in work[1:]:
        combined = combined.compose(factor)
        peak_entries = max(peak_entries, combined.entry_count)
        peak_leaves = max(
            peak_leaves,
            sum(len(relation.branches) for _, relation in combined._entries.values()),
        )
    return ContractionResult(combined, selected, peak_entries, peak_leaves)



def contract_mixed(
    factors: Sequence[SpatialArithmeticFactor],
    order: Sequence[str] | None = None,
) -> ContractionResult:
    """Eliminate discrete indices and arithmetic variables at their last use.

    After each discrete bucket is joined and its index eliminated, any
    arithmetic variable absent from all remaining factors is existentially
    projected immediately. Arithmetic variables that occur in only one
    initial factor are projected before discrete contraction. This is exact
    variable elimination over the mixed spatial/arithmetic factor graph.
    """
    work = list(factors)
    if not work:
        raise ValueError("at least one factor is required")
    selected = tuple(order) if order is not None else min_fill_order(work).order
    present = {v for factor in work for v in factor.discrete}
    if len(set(selected)) != len(selected) or not set(selected) <= present:
        raise ValueError("elimination order must contain unique present discrete variables")

    peak_entries = max((factor.entry_count for factor in work), default=0)
    peak_leaves = max((
        sum(len(relation.branches) for _, relation in factor._entries.values())
        for factor in work
    ), default=0)
    peak_arithmetic = max((len(factor.arithmetic) for factor in work), default=0)
    peak_rows = max((
        len(branch._rows)
        for factor in work
        for _, relation in factor._entries.values()
        for branch in relation.branches
    ), default=0)

    def record(factor: SpatialArithmeticFactor):
        nonlocal peak_entries, peak_leaves, peak_arithmetic, peak_rows
        peak_entries = max(peak_entries, factor.entry_count)
        peak_leaves = max(
            peak_leaves,
            sum(len(relation.branches) for _, relation in factor._entries.values()),
        )
        peak_arithmetic = max(peak_arithmetic, len(factor.arithmetic))
        peak_rows = max((
            peak_rows,
            *(
                len(branch._rows)
                for _, relation in factor._entries.values()
                for branch in relation.branches
            ),
        ))

    # Variables local to one factor can be eliminated immediately.
    counts = Counter(
        variable for factor in work for variable in factor.arithmetic
    )
    reduced_work = []
    for factor in work:
        keep = [v for v in factor.arithmetic if counts[v] > 1]
        reduced = factor.eliminate_arithmetic(keep)
        record(reduced)
        reduced_work.append(reduced)
    work = reduced_work

    for variable in selected:
        bucket = [factor for factor in work if variable in factor.discrete]
        if not bucket:
            continue
        work = [factor for factor in work if variable not in factor.discrete]
        bucket.sort(key=_complexity)
        combined = bucket[0]
        for factor in bucket[1:]:
            combined = combined.compose(factor)
            record(combined)
            if combined.entry_count == 0:
                break
        reduced = combined.eliminate_discrete(variable)
        record(reduced)

        future_arithmetic = {
            name for factor in work for name in factor.arithmetic
        }
        keep = [name for name in reduced.arithmetic if name in future_arithmetic]
        reduced = reduced.eliminate_arithmetic(keep)
        record(reduced)
        work.append(reduced)

    work.sort(key=_complexity)
    combined = work[0]
    for index, factor in enumerate(work[1:]):
        combined = combined.compose(factor)
        record(combined)
        future_arithmetic = {
            name for remaining in work[index + 2:]
            for name in remaining.arithmetic
        }
        keep = [name for name in combined.arithmetic if name in future_arithmetic]
        combined = combined.eliminate_arithmetic(keep)
        record(combined)

    combined = combined.eliminate_arithmetic(())
    record(combined)
    return ContractionResult(
        combined,
        selected,
        peak_entries,
        peak_leaves,
        peak_arithmetic,
        peak_rows,
    )
