import unittest
from fractions import Fraction

from beyonddpll.affine import AffineRelation


class AffineRelationTests(unittest.TestCase):
    def test_rref_canonicalizes_equation_order_and_scaling(self):
        a = AffineRelation(("x", "y"), [
            ({"x": 1, "y": -1}, 0),
            ({"x": 2, "y": 2}, 6),
        ])
        b = AffineRelation(("x", "y"), [
            ({"x": 1, "y": 1}, 3),
            ({"x": -7, "y": 7}, 0),
        ])
        self.assertEqual(a.signature, b.signature)

    def test_projection_eliminates_internal_variable(self):
        relation = AffineRelation(("internal", "north", "south"), [
            ({"internal": 1, "north": 1}, 0),
            ({"internal": 1, "south": 1}, 0),
        ])
        projected = relation.project(("north", "south"))
        self.assertTrue(projected.accepts({"north": 4, "south": 4}))
        self.assertFalse(projected.accepts({"north": 4, "south": 5}))

    def test_belt_composed_with_equal_splitter(self):
        belt = AffineRelation(("west", "seam"), [
            ({"seam": 1, "west": -1}, 0)
        ])
        splitter = AffineRelation(("seam", "top", "bottom"), [
            ({"top": 1, "bottom": -1}, 0),
            ({"seam": 1, "top": -1, "bottom": -1}, 0),
        ])
        composed = belt.compose(splitter).project(("west", "top", "bottom"))
        self.assertTrue(composed.accepts({
            "west": 10, "top": Fraction(5), "bottom": Fraction(5)
        }))
        self.assertFalse(composed.accepts({"west": 10, "top": 4, "bottom": 6}))

    def test_inconsistent_system_stays_inconsistent_after_projection(self):
        relation = AffineRelation(("x", "y"), [
            ({"x": 1, "y": 1}, 0),
            ({"x": 1, "y": 1}, 1),
        ])
        self.assertTrue(relation.inconsistent)
        self.assertTrue(relation.project(("y",)).inconsistent)

    def test_cycle_can_retain_free_circulation(self):
        cycle = AffineRelation(("a", "b"), [
            ({"a": 1, "b": -1}, 0),
            ({"b": 1, "a": -1}, 0),
        ])
        self.assertFalse(cycle.inconsistent)
        self.assertTrue(cycle.accepts({"a": 7, "b": 7}))
        self.assertTrue(cycle.accepts({"a": 0, "b": 0}))

    def test_float_coefficients_are_rejected(self):
        with self.assertRaises(TypeError):
            AffineRelation(("x",), [({"x": 0.5}, 1)])


if __name__ == "__main__":
    unittest.main()
