import unittest
from fractions import Fraction

from beyonddpll.polyhedral import PolyhedralRelation


class PolyhedralRelationTests(unittest.TestCase):
    def test_fourier_motzkin_projects_lower_bound(self):
        # x >= 0 and x <= y imply y >= 0 after existentially eliminating x.
        relation = PolyhedralRelation(("x", "y"), [
            ({"x": -1}, 0),
            ({"x": 1, "y": -1}, 0),
        ])
        projected = relation.project(("y",))
        self.assertTrue(projected.accepts({"y": 0}))
        self.assertTrue(projected.accepts({"y": 9}))
        self.assertFalse(projected.accepts({"y": -1}))

    def test_one_sided_bounds_disappear_under_projection(self):
        relation = PolyhedralRelation(("x", "y"), [
            ({"x": 1, "y": -1}, 0),  # x <= y
        ])
        projected = relation.project(("y",))
        self.assertTrue(projected.accepts({"y": -100}))
        self.assertTrue(projected.accepts({"y": 100}))

    def test_exact_splitter_flow_with_nonnegative_capacity(self):
        left = PolyhedralRelation.from_equations(
            ("west", "seam"),
            [({"seam": 1, "west": -1}, 0)],
            [({"west": -1}, 0), ({"seam": -1}, 0)],
        )
        right = PolyhedralRelation.from_equations(
            ("seam", "top", "bottom"),
            [
                ({"top": 1, "bottom": -1}, 0),
                ({"seam": 1, "top": -1, "bottom": -1}, 0),
            ],
            [
                ({"top": -1}, 0), ({"bottom": -1}, 0),
                ({"top": 1}, 5), ({"bottom": 1}, 5),
            ],
        )
        joined = left.compose(right).project(("west", "top", "bottom"))
        self.assertTrue(joined.accepts({
            "west": 10, "top": Fraction(5), "bottom": Fraction(5)
        }))
        self.assertFalse(joined.accepts({"west": 10, "top": 4, "bottom": 6}))
        self.assertFalse(joined.accepts({"west": 10, "top": -1, "bottom": 11}))

    def test_projection_can_prove_zero_from_nonnegativity(self):
        relation = PolyhedralRelation.from_equations(
            ("x", "y"),
            [({"x": 1, "y": 1}, 0)],
            [({"x": -1}, 0), ({"y": -1}, 0)],
        )
        projected = relation.project(("y",))
        self.assertTrue(projected.accepts({"y": 0}))
        self.assertFalse(projected.accepts({"y": 1}))

    def test_infeasible_constant_inequality(self):
        relation = PolyhedralRelation((), [({}, -1)])
        self.assertTrue(relation.inconsistent)
        self.assertTrue(relation.project(()).inconsistent)


    def test_min_product_order_matches_input_order(self):
        relation = PolyhedralRelation.from_equations(
            ("a", "b", "c", "d"),
            [
                ({"a": 1, "b": -1}, 0),
                ({"b": 1, "c": -1}, 0),
                ({"c": 1, "d": -1}, 0),
                ({"a": 1, "d": 1}, 4),
            ],
            [
                ({"a": -1}, 0),
                ({"b": -1}, 0),
                ({"c": -1}, 0),
                ({"d": -1}, 0),
            ],
        )
        input_order = relation.project((), strategy="input")
        min_product = relation.project((), strategy="min-product")
        min_fill = relation.project((), strategy="min-fill")
        self.assertEqual(input_order.signature, min_product.signature)
        self.assertEqual(min_product.signature, min_fill.signature)
        self.assertEqual(min_fill.signature, relation.project(()).signature)

    def test_dominated_parallel_inequalities_keep_strongest_bound(self):
        relation = PolyhedralRelation(("x",), [
            ({"x": 1}, 2),
            ({"x": 2}, 3),
            ({"x": 1}, 1),
        ])
        self.assertEqual(len(relation._rows), 1)
        self.assertTrue(relation.accepts({"x": 1}))
        self.assertFalse(relation.accepts({"x": 2}))

    def test_unknown_projection_strategy_is_rejected(self):
        relation = PolyhedralRelation(("x",), [({"x": 1}, 1)])
        with self.assertRaises(ValueError):
            relation.project((), strategy="random")


    def test_projection_reports_intermediate_growth(self):
        relation = PolyhedralRelation.from_equations(
            ("a", "b", "c"),
            [
                ({"a": 1, "b": -1}, 0),
                ({"b": 1, "c": -1}, 0),
            ],
            [
                ({"a": -1}, 0),
                ({"b": -1}, 0),
                ({"c": -1}, 0),
            ],
        )
        metrics = {}
        projected = relation.project((), stats=metrics)
        self.assertFalse(projected.inconsistent)
        self.assertEqual(set(metrics["elimination_order"]), {"a", "b", "c"})
        self.assertEqual(metrics["initial_rows"], len(relation._rows))
        self.assertGreaterEqual(metrics["peak_rows"], metrics["initial_rows"])
        self.assertGreaterEqual(metrics["generated_pairs"], 0)

    def test_float_coefficients_are_rejected(self):
        with self.assertRaises(TypeError):
            PolyhedralRelation(("x",), [({"x": 0.5}, 1)])


if __name__ == "__main__":
    unittest.main()
