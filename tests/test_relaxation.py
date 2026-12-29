import unittest
from fractions import Fraction

from beyonddpll.maxflow import topology_maxflow
from beyonddpll.relaxation import topology_flow_relaxation
from beyonddpll.reference.builderment.design import Design, flows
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


    def test_forced_splitter_outputs_are_equal(self):
        layout = {
            (0, 1): "B3",
            (1, 1): "S3",
            (2, 1): "B3",
            (1, 0): "B0",
        }
        domains = {
            (x, y): {layout.get((x, y))}
            for y in range(2) for x in range(3)
        }
        topology = IncrementalTopology(3, 2, domains)
        result = topology_flow_relaxation(
            topology,
            {(0, 1): [1]},
            {(2, 1): [1]},
            ncom=1,
        )
        # The north branch is a connected output but has no drain. With the
        # splitter fixed, equal-share reasoning forces positive flow there.
        self.assertFalse(result.feasible)

        _inflow, drained = flows(
            Design(layout),
            {(0, 1): [Fraction(1)]},
            {((2, 1), 3), ((1, 0), 0)},
        )
        self.assertEqual(drained[((2, 1), 3)][0], Fraction(1, 2))
        self.assertEqual(drained[((1, 0), 0)][0], Fraction(1, 2))

    def test_forced_splitter_with_both_outputs_drained_is_feasible(self):
        layout = {
            (0, 1): "B3",
            (1, 1): "S3",
            (2, 1): "B3",
            (1, 0): "B0",
        }
        topology = IncrementalTopology(3, 2, {
            (x, y): {layout.get((x, y))}
            for y in range(2) for x in range(3)
        })
        result = topology_flow_relaxation(
            topology,
            {(0, 1): [1]},
            {(2, 1): [Fraction(1, 2)], (1, 0): [Fraction(1, 2)]},
            ncom=1,
        )
        self.assertTrue(result.feasible)


    def test_min_product_and_input_order_match_on_multicommodity_grid(self):
        layout = {
            (0, 1): "B3",
            (1, 1): "B3",
            (2, 1): "S3",
            (3, 1): "B3",
            (1, 0): "B2",
            (2, 0): "B0",
        }
        topology = IncrementalTopology(4, 2, {
            (x, y): {layout.get((x, y))}
            for y in range(2) for x in range(4)
        })
        sources = {
            (0, 1): [Fraction(1, 2), 0],
            (1, 0): [0, Fraction(1, 2)],
        }
        sinks = {
            (3, 1): [Fraction(1, 4), Fraction(1, 4)],
            (2, 0): [Fraction(1, 4), Fraction(1, 4)],
        }
        result = topology_flow_relaxation(topology, sources, sinks, ncom=2)
        input_stats, min_stats, fill_stats = {}, {}, {}
        input_projection = result.relation.project((), strategy="input", stats=input_stats)
        min_projection = result.relation.project((), strategy="min-product", stats=min_stats)
        fill_projection = result.relation.project((), strategy="min-fill", stats=fill_stats)
        self.assertEqual(input_projection.signature, min_projection.signature)
        self.assertEqual(input_projection.signature, fill_projection.signature)
        self.assertEqual(input_projection.inconsistent, result.projected.inconsistent)
        print("arithmetic projection metrics:", input_stats, min_stats, fill_stats)

    def test_float_flows_are_rejected(self):
        topology = IncrementalTopology(1, 1, {(0, 0): {"B3"}})
        with self.assertRaises(TypeError):
            topology_flow_relaxation(
                topology, {(0, 0): [0.5]}, {}, ncom=1
            )


if __name__ == "__main__":
    unittest.main()
