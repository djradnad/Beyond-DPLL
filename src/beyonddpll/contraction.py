"""Discrete variable elimination and a weighted min-fill contraction planner."""
from __future__ import annotations

import json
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
    not treated as independent. Discrete-domain cardinalities and original
    bucket factor table/leaf estimates break ties. This is a heuristic cost model, not a
    complexity guarantee.
    """
    candidates = set(variables) if variables is not None else {
        v for factor in factors for v in factor.discrete
    }
    known = {v for factor in factors for v in factor.discrete}
    if not candidates <= known:
        raise ValueError(f"unknown discrete variables: {sorted(candidates - known)}")

    graph: dict[tuple[str, str], set[tuple[str, str]]] = {}
    domain_values: dict[str, set[str]] = {}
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
            values = domain_values.setdefault(variable, set())
            values.update(
                _json_value_key(assignment[i]) for assignment in factor.assignments
            )
    domain_sizes = {name: max(1, len(values)) for name, values in domain_values.items()}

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


def _json_value_key(value: object) -> str:
    """Stable key for the scalar discrete values accepted by spatial factors."""
    return json.dumps(value, sort_keys=True, separators=(",", ":"), ensure_ascii=False)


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
