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


def fixed(**values):
    variables = tuple(values)
    equations = [({name: 1}, value) for name, value in values.items()]
    return HybridRelation.singleton(
        PolyhedralRelation.from_equations(variables, equations)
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

    def test_domain_cardinality_is_union_across_factors(self):
        left = SpatialArithmeticFactor(
            ("a", "d"), ("f",),
            [
                ({"a": 0, "d": 0}, UNIVERSAL),
                ({"a": 0, "d": 1}, UNIVERSAL),
            ],
        )
        extra_d = SpatialArithmeticFactor(
            ("d",), ("f",), [({"d": 2}, UNIVERSAL)]
        )
        right = SpatialArithmeticFactor(
            ("b", "c"), ("f",),
            [
                ({"b": 0, "c": 0}, UNIVERSAL),
                ({"b": 0, "c": 1}, UNIVERSAL),
            ],
        )
        plan = min_fill_order([left, extra_d, right], variables=("a", "b"))
        self.assertEqual(plan.order[0], "b")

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

    def test_all_elimination_orders_preserve_mixed_relation(self):
        factors = [
            SpatialArithmeticFactor(
                ("a", "b"), ("f",),
                [
                    ({"a": 0, "b": 0}, fixed(f=0)),
                    ({"a": 1, "b": 1}, fixed(f=1)),
                ],
            ),
            SpatialArithmeticFactor(
                ("b", "c"), ("f", "g"),
                [
                    ({"b": 0, "c": 0}, fixed(f=0, g=2)),
                    ({"b": 1, "c": 1}, fixed(f=1, g=3)),
                ],
            ),
            SpatialArithmeticFactor(
                ("c",), ("g",),
                [
                    ({"c": 0}, fixed(g=2)),
                    ({"c": 1}, fixed(g=3)),
                ],
            ),
        ]
        signatures = {
            contract_discrete(factors, order).factor.signature
            for order in itertools.permutations(("a", "b", "c"))
        }
        self.assertEqual(len(signatures), 1)

    def test_arithmetic_only_factors_survive_discrete_contraction(self):
        spatial = SpatialArithmeticFactor(
            ("tile",), ("f",),
            [({"tile": "belt"}, fixed(f=2))],
        )
        global_bound = SpatialArithmeticFactor(
            (), ("f",),
            [({}, HybridRelation.singleton(
                PolyhedralRelation(("f",), [({"f": 1}, 3), ({"f": -1}, -1)])
            ))],
        )
        result = contract_discrete([spatial, global_bound])
        relation = result.factor.relation_for({})
        self.assertTrue(relation.accepts({"f": 2}))
        self.assertFalse(relation.accepts({"f": 0}))
        self.assertFalse(relation.accepts({"f": 4}))

    def test_contraction_preserves_arithmetic_relation(self):
        f0 = fixed(f=0)
        f2 = fixed(f=2)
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

    def test_min_fill_order_is_deterministic_and_covers_requested_variables(self):
        a = SpatialArithmeticFactor(
            ("a", "b"), ("flow",),
            [({"a": 0, "b": 0}, fixed(flow=0))],
        )
        b = SpatialArithmeticFactor(
            ("b", "c"), ("flow",),
            [({"b": 0, "c": 0}, fixed(flow=0))],
        )
        first = min_fill_order([a, b], variables=("b", "a"))
        second = min_fill_order([a, b], variables=("b", "a"))
        self.assertEqual(first, second)
        self.assertEqual(set(first.order), {"a", "b"})
        self.assertEqual(len(first.order), 2)

    def test_unknown_elimination_variable_is_rejected(self):
        factor = SpatialArithmeticFactor(("tile",), ("f",), [])
        with self.assertRaises(ValueError):
            min_fill_order([factor], variables=("missing",))

    def test_bucket_elimination_matches_expected_exact_join(self):
        tile = SpatialArithmeticFactor(
            ("tile",), ("f",),
            [
                ({"tile": "A"}, fixed(f=0)),
                ({"tile": "B"}, fixed(f=1)),
            ],
        )
        route_and_tile = SpatialArithmeticFactor(
            ("tile", "route"), ("f", "g"),
            [
                ({"tile": "A", "route": "north"}, fixed(f=0, g=2)),
                ({"tile": "B", "route": "south"}, fixed(f=1, g=3)),
            ],
        )
        route = SpatialArithmeticFactor(
            ("route",), ("g",),
            [
                ({"route": "north"}, fixed(g=2)),
                ({"route": "south"}, fixed(g=4)),
            ],
        )
        result = contract_discrete([tile, route_and_tile, route])
        self.assertEqual(result.factor.discrete, ())
        relation = result.factor.relation_for({})
        self.assertIsNotNone(relation)
        self.assertTrue(relation.accepts({"f": 0, "g": 2}))
        self.assertFalse(relation.accepts({"f": 1, "g": 3}))
        self.assertFalse(relation.accepts({"f": 0, "g": 4}))
        self.assertEqual(set(result.order), {"tile", "route"})

    def test_empty_bucket_result_stays_empty(self):
        left = SpatialArithmeticFactor(
            ("choice",), ("f",), [({"choice": "a"}, fixed(f=0))]
        )
        right = SpatialArithmeticFactor(
            ("choice",), ("f",), [({"choice": "b"}, fixed(f=0))]
        )
        result = contract_discrete([left, right])
        self.assertEqual(result.factor.entry_count, 0)

    def test_partial_elimination_retains_uneliminated_indices(self):
        factor = SpatialArithmeticFactor(
            ("a", "b"), ("f",),
            [
                ({"a": 0, "b": 0}, fixed(f=0)),
                ({"a": 1, "b": 1}, fixed(f=1)),
            ],
        )
        result = contract_discrete([factor], order=("a",))
        self.assertEqual(result.factor.discrete, ("b",))
        self.assertEqual(result.factor.entry_count, 2)


if __name__ == "__main__":
    unittest.main()
