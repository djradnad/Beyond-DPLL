import unittest

from beyonddpll.geometry import SpatialArithmeticFactor
from beyonddpll.hybrid import HybridRelation
from beyonddpll.polyhedral import PolyhedralRelation


def eq_x(value):
    return HybridRelation.singleton(
        PolyhedralRelation.from_equations(("f",), [({"f": 1}, value)])
    )


class SpatialArithmeticFactorTests(unittest.TestCase):
    def test_discrete_elimination_preserves_arithmetic_union(self):
        factor = SpatialArithmeticFactor(
            ("tile",), ("f",),
            [
                ({"tile": "straight"}, eq_x(0)),
                ({"tile": "loop"}, eq_x(2)),
            ],
        )
        reduced = factor.eliminate_discrete("tile")
        self.assertEqual(reduced.discrete, ())
        relation = reduced.relation_for({})
        self.assertIsNotNone(relation)
        self.assertTrue(relation.accepts({"f": 0}))
        self.assertTrue(relation.accepts({"f": 2}))
        self.assertFalse(relation.accepts({"f": 1}))

    def test_composition_joins_discrete_indices_and_flow(self):
        left = SpatialArithmeticFactor(
            ("tile",), ("f",),
            [({"tile": "a"}, eq_x(0)), ({"tile": "b"}, eq_x(2))],
        )
        right = SpatialArithmeticFactor(
            ("tile",), ("f",),
            [
                ({"tile": "a"}, eq_x(0)),
                ({"tile": "b"}, eq_x(2)),
            ],
        )
        joined = left.compose(right)
        self.assertEqual(joined.entry_count, 2)
        self.assertTrue(joined.relation_for({"tile": "a"}).accepts({"f": 0}))
        self.assertTrue(joined.relation_for({"tile": "b"}).accepts({"f": 2}))

    def test_composition_rejects_mismatched_discrete_assignments(self):
        left = SpatialArithmeticFactor(
            ("a",), ("f",), [({"a": 0}, eq_x(0))]
        )
        right = SpatialArithmeticFactor(
            ("a",), ("f",), [({"a": 1}, eq_x(0))]
        )
        self.assertEqual(left.compose(right).entry_count, 0)

    def test_arithmetic_projection_is_per_discrete_entry(self):
        relation = HybridRelation.singleton(
            PolyhedralRelation.from_equations(
                ("f", "internal"),
                [({"f": 1, "internal": 1}, 3)],
            )
        )
        factor = SpatialArithmeticFactor(
            ("shape",), ("f", "internal"),
            [({"shape": "line"}, relation)],
        )
        projected = factor.eliminate_arithmetic(("f",))
        self.assertTrue(
            projected.relation_for({"shape": "line"}).accepts({"f": 0})
        )

    def test_duplicate_discrete_rows_union_their_arithmetic(self):
        factor = SpatialArithmeticFactor(
            ("shape",), ("f",),
            [({"shape": "same"}, eq_x(0)), ({"shape": "same"}, eq_x(2))],
        )
        self.assertEqual(factor.entry_count, 1)
        rel = factor.relation_for({"shape": "same"})
        self.assertTrue(rel.accepts({"f": 0}))
        self.assertTrue(rel.accepts({"f": 2}))

    def test_schema_and_lookup_are_validated(self):
        with self.assertRaises(ValueError):
            SpatialArithmeticFactor(
                ("shape",), ("f",),
                [({"other": "x"}, eq_x(0))],
            )
        factor = SpatialArithmeticFactor(("shape",), ("f",), [])
        with self.assertRaises(ValueError):
            factor.relation_for({})


if __name__ == "__main__":
    unittest.main()
