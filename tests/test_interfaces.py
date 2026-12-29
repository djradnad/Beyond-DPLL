import unittest
from beyonddpll.interfaces import InterfaceRelation, RegionCatalog, RegionState


class InterfaceRelationTests(unittest.TestCase):
    def test_signature_is_order_independent_over_rows(self):
        a = InterfaceRelation(("north", "south"), [(0, 1), (1, 0), (0, 1)])
        b = InterfaceRelation(("north", "south"), [(1, 0), (0, 1)])
        self.assertEqual(a.signature, b.signature)

    def test_compose_natural_join(self):
        left = InterfaceRelation(("west", "seam"), [("in", 0), ("in", 1)])
        right = InterfaceRelation(("seam", "east"), [(0, "out-a"), (1, "out-b"), (2, "unused")])
        joined = left.compose(right)
        self.assertEqual(joined.ports, ("west", "seam", "east"))
        self.assertEqual(joined.rows, frozenset({("in", 0, "out-a"), ("in", 1, "out-b")}))

    def test_projection_is_existential(self):
        relation = InterfaceRelation(("input", "internal", "output"), [
            (0, "a", 1), (0, "b", 1), (1, "c", 0)
        ])
        self.assertEqual(relation.project(("input", "output")).rows,
                         frozenset({(0, 1), (1, 0)}))

    def test_empty_relation_composes_to_empty(self):
        left = InterfaceRelation(("x",), [])
        right = InterfaceRelation(("x", "y"), [(0, 1)])
        self.assertEqual(left.compose(right).rows, frozenset())

    def test_shared_port_values_are_type_sensitive(self):
        left = InterfaceRelation(("seam",), [(True,)])
        right = InterfaceRelation(("seam", "out"), [(1, "wrong-type")])
        self.assertEqual(left.compose(right).rows, frozenset())

    def test_ambiguous_equal_types_in_one_column_are_rejected(self):
        with self.assertRaises(ValueError):
            InterfaceRelation(("seam",), [(True,), (1,)])

    def test_superset_dominance(self):
        broad = InterfaceRelation(("port",), [(0,), (1,)])
        narrow = InterfaceRelation(("port",), [(1,)])
        self.assertTrue(broad.dominates(narrow))
        self.assertFalse(narrow.dominates(broad))

    def test_catalog_dedup_and_opt_in_dominance(self):
        relation = InterfaceRelation(("p",), [(0,), (1,)])
        catalog = RegionCatalog()
        self.assertTrue(catalog.add(RegionState(relation, "first")))
        self.assertFalse(catalog.add(RegionState(relation, "duplicate")))
        self.assertEqual(catalog.exact_duplicates, 1)
        pruned = RegionCatalog(use_dominance=True)
        self.assertTrue(pruned.add(RegionState(relation, "broad")))
        self.assertFalse(pruned.add(RegionState(InterfaceRelation(("p",), [(0,)]), "narrow")))
        self.assertEqual(pruned.dominated, 1)


if __name__ == "__main__":
    unittest.main()
