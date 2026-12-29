"""Proof-carrying, size-specific pruning of abstract configurations.

This module does not infer Builderment semantics. Callers may discard a
configuration only after supplying an explicit impossibility proof or an
explicit same-size realizability implication.
"""
from __future__ import annotations

from collections import deque
from dataclasses import dataclass
from typing import Iterable, Mapping


@dataclass(frozen=True, order=True)
class SizePoint:
    """One exact size assignment, such as width=6 and height=3."""

    dimensions: tuple[tuple[str, int], ...]

    def __post_init__(self) -> None:
        names = [name for name, _ in self.dimensions]
        if not self.dimensions:
            raise ValueError("a size point needs at least one dimension")
        if any(not name for name in names):
            raise ValueError("dimension names must be non-empty")
        if len(names) != len(set(names)):
            raise ValueError("dimension names must be unique")
        if tuple(sorted(self.dimensions)) != self.dimensions:
            raise ValueError("dimensions must be sorted by name")
        if any(not isinstance(value, int) or isinstance(value, bool) or value <= 0
               for _, value in self.dimensions):
            raise ValueError("dimension values must be positive integers")

    @classmethod
    def from_mapping(cls, dimensions: Mapping[str, int]) -> "SizePoint":
        return cls(tuple(sorted(dimensions.items())))


@dataclass(frozen=True)
class ImplicationProof:
    """A proof that realizable(source, size) implies realizable(target, size)."""

    source: str
    target: str
    sizes: frozenset[SizePoint]
    rule_id: str
    explanation: str
    evidence: str = ""


@dataclass(frozen=True)
class MinimumDimensionProof:
    """A necessary lower bound on one dimension of a configuration."""

    configuration: str
    dimension: str
    minimum: int
    rule_id: str
    explanation: str
    evidence: str = ""


@dataclass(frozen=True)
class ImpossibilityCertificate:
    """A direct impossibility proof or a derivation from another certificate."""

    configuration: str
    size: SizePoint
    rule_id: str
    explanation: str
    evidence: str = ""
    derived_from: "ImpossibilityCertificate | None" = None
    implication: ImplicationProof | None = None

    @property
    def is_derived(self) -> bool:
        return self.derived_from is not None


class ConfigurationPruner:
    """Track candidates, witnesses, and proof-backed size-specific pruning.

    Unknown configurations remain candidates. Implications are directional:
    if A => B and B is impossible at size s, A is impossible at s. No
    monotonicity between different sizes is assumed.
    """

    def __init__(self) -> None:
        self._candidates: dict[str, frozenset[SizePoint]] = {}
        self._implications: list[ImplicationProof] = []
        self._impossible: dict[tuple[str, SizePoint], ImpossibilityCertificate] = {}
        self._witnesses: dict[tuple[str, SizePoint], str] = {}

    def add_configuration(
        self, configuration: str, sizes: Iterable[SizePoint]
    ) -> None:
        if not configuration:
            raise ValueError("configuration id must be non-empty")
        if configuration in self._candidates:
            raise ValueError(f"configuration already registered: {configuration}")
        size_set = frozenset(sizes)
        if not size_set:
            raise ValueError("a configuration must have at least one candidate size")
        self._candidates[configuration] = size_set

    def add_implication(self, proof: ImplicationProof) -> None:
        if not proof.source or not proof.target or proof.source == proof.target:
            raise ValueError("implication needs two distinct configuration ids")
        if not proof.rule_id.strip() or not proof.explanation.strip():
            raise ValueError("implication proof needs a rule id and explanation")
        if not proof.sizes:
            raise ValueError("implication must apply to at least one exact size")
        if proof.source not in self._candidates or proof.target not in self._candidates:
            raise ValueError("both configurations must be registered first")
        for size in proof.sizes:
            if size not in self._candidates[proof.source]:
                raise ValueError(f"source {proof.source} is not a candidate at {size}")
            if size not in self._candidates[proof.target]:
                raise ValueError(f"target {proof.target} is not a candidate at {size}")

        proposed = self._implications + [proof]
        updated = self._propagate(self._impossible, proposed, self._witnesses)
        self._implications = proposed
        self._impossible = updated

    def apply_minimum_dimension_bound(
        self, proof: MinimumDimensionProof
    ) -> tuple[SizePoint, ...]:
        """Reject every registered size below a supplied necessary dimension bound.

        The caller supplies the mathematical proof that every realization of
        this configuration needs the stated minimum. This method applies that
        proof only to this configuration and commits all deductions atomically.
        """
        if proof.configuration not in self._candidates:
            raise ValueError("configuration must be registered first")
        if not proof.dimension or not proof.rule_id.strip() or not proof.explanation.strip():
            raise ValueError("dimension bound needs a dimension, rule id, and explanation")
        if not isinstance(proof.minimum, int) or isinstance(proof.minimum, bool) or proof.minimum <= 0:
            raise ValueError("minimum dimension must be a positive integer")

        sizes = self._candidates[proof.configuration]
        if any(proof.dimension not in dict(size.dimensions) for size in sizes):
            raise ValueError(f"dimension {proof.dimension!r} is missing from a candidate size")
        excluded = tuple(sorted(
            size for size in sizes
            if dict(size.dimensions)[proof.dimension] < proof.minimum
        ))
        initial = dict(self._impossible)
        for size in excluded:
            key = (proof.configuration, size)
            if key in self._witnesses:
                raise ValueError("dimension bound contradicts a registered realization witness")
            if key not in initial:
                initial[key] = ImpossibilityCertificate(
                    configuration=proof.configuration,
                    size=size,
                    rule_id=proof.rule_id,
                    explanation=(
                        f"{proof.dimension}={dict(size.dimensions)[proof.dimension]} "
                        f"is below the proven minimum {proof.minimum}: {proof.explanation}"
                    ),
                    evidence=proof.evidence,
                )
        updated = self._propagate(initial, self._implications, self._witnesses)
        self._impossible = updated
        return excluded

    def mark_impossible(self, certificate: ImpossibilityCertificate) -> None:
        key = (certificate.configuration, certificate.size)
        if certificate.configuration not in self._candidates:
            raise ValueError("configuration must be registered first")
        if certificate.size not in self._candidates[certificate.configuration]:
            raise ValueError("cannot prove impossible outside the candidate size set")
        if certificate.derived_from is not None or certificate.implication is not None:
            raise ValueError("submit a direct certificate; implications are propagated")
        if not certificate.rule_id.strip() or not certificate.explanation.strip():
            raise ValueError("impossibility certificate needs a rule id and explanation")
        if key in self._witnesses:
            raise ValueError("cannot mark a witnessed configuration impossible")
        if key in self._impossible:
            raise ValueError("configuration-size pair is already proven impossible")

        initial = dict(self._impossible)
        initial[key] = certificate
        self._impossible = self._propagate(initial, self._implications, self._witnesses)

    def register_witness(
        self, configuration: str, size: SizePoint, witness_id: str
    ) -> None:
        if configuration not in self._candidates:
            raise ValueError("configuration must be registered first")
        if size not in self._candidates[configuration]:
            raise ValueError("witness size is outside the candidate size set")
        if not witness_id.strip():
            raise ValueError("witness id must be non-empty")
        key = (configuration, size)
        if key in self._impossible:
            raise ValueError("cannot register a witness for a proven-impossible pair")
        for proof in self._implications:
            if (
                proof.source == configuration
                and size in proof.sizes
                and (proof.target, size) in self._impossible
            ):
                raise ValueError(
                    "witness contradicts an implication to a proven-impossible configuration"
                )
        if key in self._witnesses:
            raise ValueError("a witness is already registered for this pair")
        self._witnesses[key] = witness_id

    def candidate_sizes(self, configuration: str) -> frozenset[SizePoint]:
        return self._candidates[configuration]

    def remaining_sizes(self, configuration: str) -> frozenset[SizePoint]:
        return frozenset(
            size for size in self._candidates[configuration]
            if (configuration, size) not in self._impossible
        )

    def impossibility_certificate(
        self, configuration: str, size: SizePoint
    ) -> ImpossibilityCertificate | None:
        return self._impossible.get((configuration, size))

    def witness(self, configuration: str, size: SizePoint) -> str | None:
        return self._witnesses.get((configuration, size))

    @property
    def implications(self) -> tuple[ImplicationProof, ...]:
        return tuple(self._implications)

    @property
    def counts(self) -> dict[str, int]:
        total = sum(len(sizes) for sizes in self._candidates.values())
        return {
            "configurations": len(self._candidates),
            "configuration_size_candidates": total,
            "proven_impossible": len(self._impossible),
            "witnessed": len(self._witnesses),
            "remaining": total - len(self._impossible) - len(self._witnesses),
            "implications": len(self._implications),
        }

    @staticmethod
    def _propagate(
        known: dict[tuple[str, SizePoint], ImpossibilityCertificate],
        implications: list[ImplicationProof],
        witnesses: dict[tuple[str, SizePoint], str],
    ) -> dict[tuple[str, SizePoint], ImpossibilityCertificate]:
        result = dict(known)
        queue = deque(known.values())
        while queue:
            target_certificate = queue.popleft()
            for proof in implications:
                if proof.target != target_certificate.configuration:
                    continue
                if target_certificate.size not in proof.sizes:
                    continue
                source_key = (proof.source, target_certificate.size)
                if source_key in result:
                    continue
                if source_key in witnesses:
                    raise ValueError(
                        "implication-derived impossibility contradicts a registered witness"
                    )
                derived = ImpossibilityCertificate(
                    configuration=proof.source,
                    size=target_certificate.size,
                    rule_id=proof.rule_id,
                    explanation=(
                        f"{proof.source} implies {proof.target} at this exact size; "
                        f"{proof.target} is impossible: {target_certificate.explanation}"
                    ),
                    evidence=proof.evidence,
                    derived_from=target_certificate,
                    implication=proof,
                )
                result[source_key] = derived
                queue.append(derived)
        return result
