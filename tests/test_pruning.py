import unittest

from beyonddpll.pruning import (
    ConfigurationPruner,
    ImpossibilityCertificate,
    ImplicationProof,
    SizePoint,
)


SMALL = SizePoint.from_mapping({"width": 4, "height": 2})
LARGE = SizePoint.from_mapping({"width": 6, "height": 2})


def impossible(configuration, size, rule="lower-bound"):
    return ImpossibilityCertificate(
        configuration=configuration,
        size=size,
        rule_id=rule,
        explanation=f"{configuration} cannot fit at {size.dimensions}",
        evidence="fixture-proof-001",
    )


def implies(source, target, *sizes):
    return ImplicationProof(
        source=source,
        target=target,
        sizes=frozenset(sizes),
        rule_id=f"{source}-requires-{target}",
        explanation=f"Realizing {source} requires realizing {target}.",
        evidence="fixture-implication-001",
    )


class ConfigurationPrunerTests(unittest.TestCase):
    def setUp(self):
        self.pruner = ConfigurationPruner()
        for name in ("A", "B", "C"):
            self.pruner.add_configuration(name, (SMALL, LARGE))

    def test_impossibility_propagates_backwards_through_chain(self):
        self.pruner.add_implication(implies("A", "B", SMALL, LARGE))
        self.pruner.add_implication(implies("B", "C", SMALL, LARGE))
        self.pruner.mark_impossible(impossible("C", SMALL))

        cert_a = self.pruner.impossibility_certificate("A", SMALL)
        cert_b = self.pruner.impossibility_certificate("B", SMALL)
        self.assertIsNotNone(cert_a)
        self.assertIsNotNone(cert_b)
        self.assertTrue(cert_a.is_derived)
        self.assertTrue(cert_b.is_derived)
        self.assertEqual(cert_a.derived_from.configuration, "B")
        self.assertIsNone(self.pruner.impossibility_certificate("A", LARGE))

    def test_proof_is_scoped_to_exact_size_not_monotonicity(self):
        self.pruner.mark_impossible(impossible("A", SMALL))
        self.assertEqual(self.pruner.remaining_sizes("A"), frozenset((LARGE,)))

    def test_implication_is_scoped_to_its_declared_sizes(self):
        self.pruner.add_implication(implies("A", "B", SMALL))
        self.pruner.mark_impossible(impossible("B", SMALL))
        self.assertIsNotNone(self.pruner.impossibility_certificate("A", SMALL))
        self.assertIsNone(self.pruner.impossibility_certificate("A", LARGE))

    def test_equivalence_can_be_encoded_as_two_implications(self):
        self.pruner.add_implication(implies("A", "B", SMALL))
        self.pruner.add_implication(implies("B", "A", SMALL))
        self.pruner.mark_impossible(impossible("A", SMALL))
        self.assertIsNotNone(self.pruner.impossibility_certificate("B", SMALL))

    def test_unknown_candidates_are_not_pruned(self):
        self.assertEqual(self.pruner.remaining_sizes("A"), frozenset((SMALL, LARGE)))

    def test_witness_blocks_direct_impossibility(self):
        self.pruner.register_witness("A", SMALL, "layout-17")
        with self.assertRaises(ValueError):
            self.pruner.mark_impossible(impossible("A", SMALL))

    def test_witness_blocks_implication_based_impossibility(self):
        self.pruner.add_implication(implies("A", "B", SMALL))
        self.pruner.register_witness("A", SMALL, "layout-18")
        with self.assertRaises(ValueError):
            self.pruner.mark_impossible(impossible("B", SMALL))
        self.assertIsNone(self.pruner.impossibility_certificate("B", SMALL))
        self.assertIsNone(self.pruner.impossibility_certificate("A", SMALL))

    def test_new_implication_cannot_conflict_with_existing_witness(self):
        self.pruner.mark_impossible(impossible("B", SMALL))
        self.pruner.register_witness("A", SMALL, "layout-21")
        with self.assertRaises(ValueError):
            self.pruner.add_implication(implies("A", "B", SMALL))
        self.assertEqual(self.pruner.implications, ())

    def test_impossibility_blocks_later_witness(self):
        self.pruner.mark_impossible(impossible("A", SMALL))
        with self.assertRaises(ValueError):
            self.pruner.register_witness("A", SMALL, "layout-19")

    def test_implication_requires_shared_candidate_sizes(self):
        self.pruner.add_configuration("D", (SMALL,))
        self.pruner.add_configuration("E", (LARGE,))
        with self.assertRaises(ValueError):
            self.pruner.add_implication(implies("D", "E", SMALL))

    def test_adding_implication_propagates_existing_impossibility(self):
        self.pruner.mark_impossible(impossible("B", SMALL))
        self.pruner.add_implication(implies("A", "B", SMALL))
        self.assertIsNotNone(self.pruner.impossibility_certificate("A", SMALL))

    def test_counts_separate_candidates_proofs_and_witnesses(self):
        self.pruner.register_witness("A", SMALL, "layout-20")
        self.pruner.mark_impossible(impossible("B", SMALL))
        self.assertEqual(self.pruner.counts, {
            "configurations": 3,
            "configuration_size_candidates": 6,
            "proven_impossible": 1,
            "witnessed": 1,
            "remaining": 4,
            "implications": 0,
        })

    def test_size_point_rejects_invalid_dimensions(self):
        with self.assertRaises(ValueError):
            SizePoint.from_mapping({"width": 0})
        with self.assertRaises(ValueError):
            SizePoint((("width", 4), ("width", 5)))


if __name__ == "__main__":
    unittest.main()
