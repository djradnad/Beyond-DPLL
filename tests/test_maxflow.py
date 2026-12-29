import unittest
from fractions import Fraction

from beyonddpll.maxflow import topology_maxflow
from beyonddpll.reference.builderment.design import Design, flows
from beyonddpll.topology import IncrementalTopology


class TopologyMaxFlowTests(unittest.TestCase):
    def test_simple_surface_path_carries_one_belt(self):
        topology = IncrementalTopology(
            2, 1, {(0, 0): {"B3"}, (1, 0): {"B3"}}
        )
        result = topology_maxflow(topology, {(0, 0): 1}, {(1, 0): 1})
        self.assertEqual(result.value, Fraction(1))
        self.assertEqual(result.required, Fraction(1))
        self.assertTrue(result.feasible)

    def test_shared_tile_capacity_proves_aggregate_shortfall(self):
        topology = IncrementalTopology(3, 1, {
            (0, 0): {"B3"},
            (1, 0): {"B0"},
            (2, 0): {"B1"},
        })
        result = topology_maxflow(
            topology,
            {(0, 0): 1, (2, 0): 1},
            {(1, 0): 2},
        )
        self.assertEqual(result.value, Fraction(1))
        self.assertEqual(result.required, Fraction(2))
        self.assertFalse(result.feasible)

    def test_splitter_relaxation_is_intentionally_weaker_than_game_rule(self):
        layout = {
            (0, 1): "B3",
            (1, 1): "S3",
            (2, 1): "B3",
            (1, 0): "B0",
        }
        domains = {(x, y): {layout.get((x, y))} for y in range(2) for x in range(3)}
        topology = IncrementalTopology(3, 2, domains)
        design = Design(layout)
        source = {(0, 1): [Fraction(1)]}
        east_sink = ((2, 1), 3)
        north_sink = ((1, 0), 0)
        _inflow, drained = flows(design, source, {east_sink, north_sink})
        self.assertEqual(drained[east_sink][0], Fraction(1, 2))

        relaxed = topology_maxflow(
            topology, {(0, 1): 1}, {(2, 1): 1}
        )
        self.assertTrue(relaxed.feasible)
        self.assertEqual(relaxed.value, Fraction(1))

    def test_underground_first_exit_is_included(self):
        topology = IncrementalTopology(3, 1, {
            (0, 0): {"I3"},
            (1, 0): {None},
            (2, 0): {"O3"},
        })
        self.assertEqual(
            set(topology.possible_underground_links()),
            {((0, 0), (2, 0), 3)},
        )
        result = topology_maxflow(topology, {(0, 0): 1}, {(2, 0): 1})
        self.assertTrue(result.feasible)
        self.assertEqual(result.value, Fraction(1))
        self.assertEqual(result.underground_links, 1)

    def test_exact_rational_supply_is_preserved(self):
        topology = IncrementalTopology(
            2, 1, {(0, 0): {"B3"}, (1, 0): {"B3"}}
        )
        result = topology_maxflow(
            topology,
            {(0, 0): Fraction(1, 2)},
            {(1, 0): Fraction(3, 4)},
        )
        self.assertEqual(result.value, Fraction(1, 2))
        self.assertFalse(result.feasible)

    def test_float_capacity_is_rejected(self):
        topology = IncrementalTopology(1, 1, {(0, 0): {"B3"}})
        with self.assertRaises(TypeError):
            topology_maxflow(topology, {(0, 0): 0.5}, {}, tile_capacity=1)


if __name__ == "__main__":
    unittest.main()
