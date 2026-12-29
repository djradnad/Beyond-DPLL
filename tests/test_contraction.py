import itertools
import unittest

from beyonddpll.contraction import contract_discrete, min_fill_order
from beyonddpll.geometry import SpatialArithmeticFactor
from beyonddpll.hybrid import HybridRelation
from beyonddpll.polyhedral import PolyhedralRelation


UNIVERSAL = HybridRelation.singleton(PolyhedralRelation(("f",), []))


def binary_pair(left, right):
    return SpatialArithmeticFactor(
        (left, right), ("f",),
        [
            ({left: a, right: b}, UNIVERSAL)
            for a, b in itertools.product((0, 1), repeat=2)
        ],
    )


class ContractionTests(unittest.TestCase):
    def test_min_fill_uses_separator_structure(self):
        factors = [
            binary_pair("a", "b"),
            binary_pair("b", "c"),
            binary_pair("c", "d"),
        ]
        plan = min_fill_order(factors)
        self.assertEqual(set(plan.order), {"a", "b", "c", "d"})
        self.assertEqual(plan.order[0], "a")
        self.assertEqual(plan.estimated_fill_edges, 0)

    def test_min_fill_reduces_peak_table_size_on_chain(self):
        factors = [
            binary_pair("a", "b"),
            binary_pair("b", "c"),
            binary_pair("c", "d"),
        ]
        planned = contract_discrete(factors)
        middle_first = contract_discrete(factors, ("b", "c", "a", "d"))
        self.assertEqual(planned.factor.signature, middle_first.factor.signature)
        self.assertLess(planned.peak_entries, middle_first.peak_entries)
        self.assertEqual(planned.factor.discrete, ())
        self.assertEqual(planned.factor.entry_count, 1)

    def test_contraction_preserves_arithmetic_relation(self):
        f0 = HybridRelation.singleton(
            PolyhedralRelation.from_equations(("f",), [({"f": 1}, 0)])
        )
        f2 = HybridRelation.singleton(
            PolyhedralRelation.from_equations(("f",), [({"f": 1}, 2)])
        )
        left = SpatialArithmeticFactor(
            ("a", "b"), ("f",),
            [
                ({"a": 0, "b": 0}, f0),
                ({"a": 1, "b": 1}, f2),
            ],
        )
        right = SpatialArithmeticFactor(
            ("b",), ("f",),
            [({"b": 0}, f0), ({"b": 1}, f2)],
        )
        result = contract_discrete([left, right])
        relation = result.factor.relation_for({})
        self.assertTrue(relation.accepts({"f": 0}))
        self.assertTrue(relation.accepts({"f": 2}))
        self.assertFalse(relation.accepts({"f": 1}))

    def test_invalid_elimination_order_is_rejected(self):
        factors = [binary_pair("a", "b")]
        with self.assertRaises(ValueError):
            contract_discrete(factors, ("missing",))


if __name__ == "__main__":
    unittest.main()
