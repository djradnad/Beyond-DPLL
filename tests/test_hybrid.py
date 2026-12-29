import unittest

from beyonddpll.hybrid import HybridRelation
from beyonddpll.polyhedral import PolyhedralRelation


class HybridRelationTests(unittest.TestCase):
    def test_disjunction_does_not_fill_the_gap(self):
        left = PolyhedralRelation(("x",), [({"x": 1}, 0)])
        right = PolyhedralRelation(("x",), [({"x": -1}, -2)])
        relation = HybridRelation(("x",), (left, right))
        self.assertTrue(relation.accepts({"x": -3}))
        self.assertTrue(relation.accepts({"x": 4}))
        self.assertFalse(relation.accepts({"x": 1}))
        self.assertEqual(len(relation.branches), 2)

    def test_composition_distributes_over_disjunction(self):
        alternatives = HybridRelation(("x",), (
            PolyhedralRelation(("x",), [({"x": 1}, 0)]),
            PolyhedralRelation(("x",), [({"x": -1}, -2)]),
        ))
        middle = HybridRelation.singleton(
            PolyhedralRelation(("x", "y"), [({"y": 1, "x": -1}, 0)])
        )
        joined = alternatives.compose(middle)
        self.assertTrue(joined.accepts({"x": -1, "y": -1}))
        self.assertTrue(joined.accepts({"x": 3, "y": 3}))
        self.assertFalse(joined.accepts({"x": 1, "y": 1}))

    def test_projection_preserves_disconnected_alternatives(self):
        at_zero = PolyhedralRelation.from_equations(
            ("x", "internal"), [({"x": 1}, 0), ({"internal": 1}, 0)]
        )
        at_two = PolyhedralRelation.from_equations(
            ("x", "internal"), [({"x": 1}, 2), ({"internal": 1}, 0)]
        )
        projected = HybridRelation(("x", "internal"), (at_zero, at_two)).project(("x",))
        self.assertTrue(projected.accepts({"x": 0}))
        self.assertTrue(projected.accepts({"x": 2}))
        self.assertFalse(projected.accepts({"x": 1}))
        self.assertEqual(len(projected.branches), 2)

    def test_exact_duplicate_and_inconsistent_branch_reduction(self):
        a = PolyhedralRelation(("x",), [({"x": 1}, 1)])
        bad = PolyhedralRelation(("x",), [({}, -1)])
        relation = HybridRelation(("x",), (a, a, bad))
        self.assertEqual(len(relation.branches), 1)
        self.assertEqual(relation.reduction.duplicate_removed, 1)
        self.assertEqual(relation.reduction.inconsistent_removed, 1)

    def test_conservative_constraint_subset_subsumption(self):
        broad = PolyhedralRelation(("x", "y"), [({"x": 1}, 1)])
        narrow = PolyhedralRelation(("x", "y"), [
            ({"x": 1}, 1), ({"y": 1}, 2)
        ])
        relation = HybridRelation(("x", "y"), (broad, narrow))
        self.assertEqual(len(relation.branches), 1)
        self.assertEqual(relation.reduction.subsumed_removed, 1)
        self.assertTrue(relation.accepts({"x": 0, "y": 100}))
        self.assertFalse(relation.accepts({"x": 2, "y": 0}))

    def test_schema_mismatch_is_rejected(self):
        with self.assertRaises(ValueError):
            HybridRelation(("x",), (PolyhedralRelation(("y",), []),))


if __name__ == "__main__":
    unittest.main()
