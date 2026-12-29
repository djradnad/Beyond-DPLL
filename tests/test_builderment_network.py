import unittest
from fractions import Fraction

from beyonddpll.builderment_network import fixed_layout_flow_relation
from beyonddpll.reference.builderment.design import Design, flows


class BuildermentNetworkFactorTests(unittest.TestCase):
    def test_two_stage_splitter_network_matches_exact_reference(self):
        design = Design({
            (1, 1): "S3",
            (1, 0): "B0",
            (2, 1): "S3",
            (3, 1): "B3",
            (2, 0): "B0",
            (2, 2): "B2",
        })
        sources = {(1, 1): [Fraction(1)]}
        sinks = [
            ((1, 0), 0),
            ((3, 1), 3),
            ((2, 0), 0),
            ((2, 2), 2),
        ]
        expected_inflow, expected_drained = flows(design, sources, set(sinks))
        relation, names = fixed_layout_flow_relation(design, sources, sinks, ncom=1)

        assignment = {}
        for sink in sinks:
            assignment[names[sink][0]] = expected_drained[sink][0]
        self.assertTrue(relation.accepts(assignment))

        expected = {
            ((1, 0), 0): Fraction(1, 2),
            ((3, 1), 3): Fraction(1, 6),
            ((2, 0), 0): Fraction(1, 6),
            ((2, 2), 2): Fraction(1, 6),
        }
        self.assertEqual(
            {sink: expected_drained[sink][0] for sink in sinks}, expected
        )
        self.assertEqual(
            {sink: assignment[names[sink][0]] for sink in sinks}, expected
        )

    def test_wrong_sink_flow_is_rejected(self):
        design = Design({
            (1, 1): "S3",
            (2, 1): "B3",
            (1, 0): "B0",
        })
        sources = {(1, 1): [Fraction(1)]}
        sinks = [((2, 1), 3), ((1, 0), 0)]
        relation, names = fixed_layout_flow_relation(design, sources, sinks, ncom=1)
        self.assertFalse(relation.accepts({
            names[sinks[0]][0]: Fraction(1, 3),
            names[sinks[1]][0]: Fraction(2, 3),
        }))

    def test_sinkless_cycle_is_rejected_as_singular(self):
        cycle = Design({
            (0, 0): "B3",
            (1, 0): "B2",
            (1, 1): "B1",
            (0, 1): "B0",
        })
        with self.assertRaises(ValueError):
            flows(cycle, {(0, 0): [Fraction(1)]}, set())
        with self.assertRaises(ValueError):
            fixed_layout_flow_relation(
                cycle, {(0, 0): [Fraction(1)]}, [], ncom=1
            )

    def test_positive_flow_into_dead_end_is_infeasible(self):
        dead_end = Design({(0, 0): "B3"})
        relation, names = fixed_layout_flow_relation(
            dead_end, {(0, 0): [Fraction(1)]}, [], ncom=1
        )
        self.assertTrue(relation.inconsistent)
        self.assertEqual(names, {})

    def test_no_source_positive_cycle_still_rejected_as_singular(self):
        cycle = Design({
            (0, 0): "B3",
            (1, 0): "B2",
            (1, 1): "B1",
            (0, 1): "B0",
        })
        with self.assertRaises(ValueError):
            fixed_layout_flow_relation(cycle, {}, [], ncom=1)


if __name__ == "__main__":
    unittest.main()
