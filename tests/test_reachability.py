import unittest

from beyonddpll.reachability import propagate_active_tiles
from beyonddpll.topology import IncrementalTopology


class ReachabilityPropagationTests(unittest.TestCase):
    def test_dead_optional_tile_is_forced_empty(self):
        topology = IncrementalTopology(3, 2, {
            (0, 0): {"B3"},
            (1, 0): {"B3"},
            (2, 0): {"B3"},
            (0, 1): {"B1", None},
            (1, 1): {None},
            (2, 1): {None},
        })
        result = propagate_active_tiles(topology, {(0, 0)}, {(2, 0)})
        self.assertTrue(result.feasible)
        self.assertEqual(topology.domains[(0, 1)], frozenset({None}))
        self.assertIn((0, 1), result.removed_cells)

    def test_dead_required_piece_makes_state_infeasible(self):
        topology = IncrementalTopology(3, 2, {
            (0, 0): {"B3"},
            (1, 0): {"B3"},
            (2, 0): {"B3"},
            (0, 1): {"B1"},
            (1, 1): {None},
            (2, 1): {None},
        })
        result = propagate_active_tiles(topology, {(0, 0)}, {(2, 0)})
        self.assertFalse(result.feasible)
        self.assertIn("no empty-tile option", result.reason)

    def test_missing_source_to_sink_path_is_infeasible(self):
        topology = IncrementalTopology(
            2, 1, {(0, 0): {"B1"}, (1, 0): {"B1"}}
        )
        result = propagate_active_tiles(topology, {(0, 0)}, {(1, 0)})
        self.assertFalse(result.feasible)

    def test_underground_link_supports_reachability(self):
        topology = IncrementalTopology(3, 1, {
            (0, 0): {"I3"},
            (1, 0): {None},
            (2, 0): {"O3"},
        })
        result = propagate_active_tiles(topology, {(0, 0)}, {(2, 0)})
        self.assertTrue(result.feasible)
        self.assertEqual(result.active_cells, frozenset({(0, 0), (2, 0)}))
        self.assertEqual(topology.domains[(1, 0)], frozenset({None}))

    def test_cycle_without_source_or_sink_path_is_removed(self):
        topology = IncrementalTopology(3, 3, {
            (0, 0): {"B3"},
            (1, 0): {"B3"},
            (2, 0): {"B3"},
            (0, 1): {"B3", None},
            (1, 1): {"B2", None},
            (2, 1): {None},
            (0, 2): {"B0", None},
            (1, 2): {"B1", None},
            (2, 2): {None},
        })
        result = propagate_active_tiles(topology, {(0, 0)}, {(2, 0)})
        self.assertTrue(result.feasible)
        for cell in ((0, 1), (1, 1), (0, 2), (1, 2)):
            self.assertEqual(topology.domains[cell], frozenset({None}))
        self.assertEqual(topology.domains[(1, 0)], frozenset({"B3"}))

    def test_all_required_sources_and_sinks_must_be_connected(self):
        topology = IncrementalTopology(3, 1, {
            (0, 0): {"B3"},
            (1, 0): {"B3"},
            (2, 0): {"B3"},
        })
        result = propagate_active_tiles(
            topology, {(0, 0), (2, 0)}, {(1, 0)}
        )
        self.assertFalse(result.feasible)


if __name__ == "__main__":
    unittest.main()
