import unittest
from fractions import Fraction

from beyonddpll.maxflow import topology_maxflow
from beyonddpll.relaxation import topology_flow_relaxation
from beyonddpll.topology import IncrementalTopology


class MultiCommodityRelaxationTests(unittest.TestCase):
    def test_separate_commodity_conservation_is_stronger_than_aggregate_maxflow(self):
        topology = IncrementalTopology(2, 2, {
            (0, 0): {"B3"},
            (1, 0): {"B3"},
            (0, 1): {"B3"},
            (1, 1): {"B3"},
        })
        sources = {
            (0, 0): [1, 0],
            (0, 1): [0, 1],
        }
        crossed_sinks = {
            (1, 0): [0, 1],
            (1, 1): [1, 0],
        }

        aggregate = topology_maxflow(
            topology,
            {(0, 0): 1, (0, 1): 1},
            {(1, 0): 1, (1, 1): 1},
        )
        self.assertTrue(aggregate.feasible)

        exact_commodity_relaxation = topology_flow_relaxation(
            topology, sources, crossed_sinks, ncom=2
        )
        self.assertFalse(exact_commodity_relaxation.feasible)

        matching_sinks = {
            (1, 0): [1, 0],
            (1, 1): [0, 1],
        }
        matching = topology_flow_relaxation(
            topology, sources, matching_sinks, ncom=2
        )
        self.assertTrue(matching.feasible)

    def test_tile_capacity_is_shared_across_commodities(self):
        topology = IncrementalTopology(
            2, 1, {(0, 0): {"B3"}, (1, 0): {"B3"}}
        )
        result = topology_flow_relaxation(
            topology,
            {(0, 0): [Fraction(3, 4), Fraction(3, 4)]},
            {(1, 0): [Fraction(3, 4), Fraction(3, 4)]},
            ncom=2,
        )
        self.assertFalse(result.feasible)

    def test_exact_rational_multicommodity_flow_is_accepted(self):
        topology = IncrementalTopology(
            2, 1, {(0, 0): {"B3"}, (1, 0): {"B3"}}
        )
        result = topology_flow_relaxation(
            topology,
            {(0, 0): [Fraction(1, 2), Fraction(1, 2)]},
            {(1, 0): [Fraction(1, 2), Fraction(1, 2)]},
            ncom=2,
        )
        self.assertTrue(result.feasible)
        self.assertEqual(result.variables, 2)
        self.assertEqual(result.links, 1)

    def test_no_possible_path_is_infeasible(self):
        topology = IncrementalTopology(
            2, 1, {(0, 0): {"B1"}, (1, 0): {"B1"}}
        )
        result = topology_flow_relaxation(
            topology, {(0, 0): [1]}, {(1, 0): [1]}, ncom=1
        )
        self.assertFalse(result.feasible)

    def test_float_flows_are_rejected(self):
        topology = IncrementalTopology(1, 1, {(0, 0): {"B3"}})
        with self.assertRaises(TypeError):
            topology_flow_relaxation(
                topology, {(0, 0): [0.5]}, {}, ncom=1
            )


if __name__ == "__main__":
    unittest.main()
