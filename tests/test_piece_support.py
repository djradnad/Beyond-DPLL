import unittest

from beyonddpll.piece_support import propagate_piece_choices
from beyonddpll.topology import IncrementalTopology


class PieceChoiceSupportTests(unittest.TestCase):
    def test_wrong_orientations_are_removed_from_a_path_cell(self):
        topology = IncrementalTopology(3, 1, {
            (0, 0): {"B3"},
            (1, 0): {"B3", "B1", None},
            (2, 0): {"B3"},
        })
        result = propagate_piece_choices(topology, {(0, 0)}, {(2, 0)})
        self.assertTrue(result.feasible)
        self.assertEqual(topology.domains[(1, 0)], frozenset({"B3", None}))
        self.assertIn(((1, 0), "B1"), result.removed_choices)
        self.assertGreater(result.checked_choices, 0)
        self.assertGreater(result.temporary_restrictions, 0)
        full_rebuild_cost = (
            4 * 3 + topology.underground_candidate_count
        ) * result.checked_choices
        self.assertLess(result.edge_recomputations, full_rebuild_cost)
        fresh = topology.fork()
        self.assertEqual(topology.possible_links(), fresh.possible_links())
        self.assertEqual(
            topology.possible_underground_links(),
            fresh.possible_underground_links(),
        )

    def test_source_piece_orientation_is_filtered(self):
        topology = IncrementalTopology(2, 1, {
            (0, 0): {"B3", "B1"},
            (1, 0): {"B3"},
        })
        result = propagate_piece_choices(topology, {(0, 0)}, {(1, 0)})
        self.assertTrue(result.feasible)
        self.assertEqual(topology.domains[(0, 0)], frozenset({"B3"}))
        self.assertIn(((0, 0), "B1"), result.removed_choices)

    def test_sink_piece_acceptance_is_filtered(self):
        topology = IncrementalTopology(2, 1, {
            (0, 0): {"B3"},
            (1, 0): {"B3", "B1"},
        })
        result = propagate_piece_choices(topology, {(0, 0)}, {(1, 0)})
        self.assertTrue(result.feasible)
        self.assertEqual(topology.domains[(1, 0)], frozenset({"B3"}))
        self.assertIn(((1, 0), "B1"), result.removed_choices)

    def test_empty_option_survives_when_piece_values_are_unsupported(self):
        topology = IncrementalTopology(3, 2, {
            (0, 0): {"B3"},
            (1, 0): {"B3"},
            (2, 0): {"B3"},
            (0, 1): {"B1", None},
            (1, 1): {None},
            (2, 1): {None},
        })
        result = propagate_piece_choices(topology, {(0, 0)}, {(2, 0)})
        self.assertTrue(result.feasible)
        self.assertEqual(topology.domains[(0, 1)], frozenset({None}))

    def test_no_supported_value_without_empty_option_is_infeasible(self):
        topology = IncrementalTopology(2, 1, {
            (0, 0): {"B1"},
            (1, 0): {"B3"},
        })
        result = propagate_piece_choices(topology, {(0, 0)}, {(1, 0)})
        self.assertFalse(result.feasible)

    def test_tunnel_piece_choices_are_supported(self):
        topology = IncrementalTopology(3, 1, {
            (0, 0): {"I3", "I1"},
            (1, 0): {None},
            (2, 0): {"O3"},
        })
        result = propagate_piece_choices(topology, {(0, 0)}, {(2, 0)})
        self.assertTrue(result.feasible)
        self.assertEqual(topology.domains[(0, 0)], frozenset({"I3"}))


if __name__ == "__main__":
    unittest.main()
