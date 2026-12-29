import unittest
from fractions import Fraction

from beyonddpll.builderment_factors import builderment_piece_factor, piece_flow_relation
from beyonddpll.hybrid import HybridRelation
from beyonddpll.polyhedral import PolyhedralRelation
from beyonddpll.reference.builderment.check import check
from beyonddpll.reference.builderment.design import Design


class BuildermentFactorTests(unittest.TestCase):
    def test_three_way_splitter_matches_pinned_exact_reference(self):
        design = Design({
            (1, 1): "S3",
            (2, 1): "B3",
            (1, 0): "B0",
            (1, 2): "B2",
        })
        inputs = [((1, 1), 3)]
        outputs = [((2, 1), 3), ((1, 0), 0), ((1, 2), 2)]
        report = check(design, inputs, outputs, rates=[Fraction(1)], mix=True)
        self.assertTrue(report["ok"], report)

        relation = piece_flow_relation("S3", ("d3", "d0", "d2"), ncom=1)
        assignment = {
            "in_0": 1,
            "out_d3_0": Fraction(1, 3),
            "out_d0_0": Fraction(1, 3),
            "out_d2_0": Fraction(1, 3),
        }
        self.assertTrue(relation.accepts(assignment))

    def test_two_connected_splitter_outputs_share_equally(self):
        design = Design({
            (1, 1): "S3",
            (2, 1): "B3",
            (1, 0): "B0",
        })
        inputs = [((1, 1), 3)]
        outputs = [((2, 1), 3), ((1, 0), 0)]
        report = check(design, inputs, outputs, rates=[Fraction(1)], mix=True)
        self.assertTrue(report["ok"], report)

        relation = piece_flow_relation("S3", ("d3", "d0"), ncom=1)
        self.assertTrue(relation.accepts({
            "in_0": 1,
            "out_d3_0": Fraction(1, 2),
            "out_d0_0": Fraction(1, 2),
            "out_d2_0": 0,
        }))
        self.assertFalse(relation.accepts({
            "in_0": 1,
            "out_d3_0": Fraction(1, 3),
            "out_d0_0": Fraction(1, 3),
            "out_d2_0": 0,
        }))

    def test_multiple_commodities_share_the_same_split_ratio(self):
        relation = piece_flow_relation("S3", ("d3", "d0", "d2"), ncom=2)
        self.assertTrue(relation.accepts({
            "in_0": Fraction(1, 2),
            "in_1": Fraction(1, 2),
            "out_d3_0": Fraction(1, 6),
            "out_d0_0": Fraction(1, 6),
            "out_d2_0": Fraction(1, 6),
            "out_d3_1": Fraction(1, 6),
            "out_d0_1": Fraction(1, 6),
            "out_d2_1": Fraction(1, 6),
        }))

    def test_tile_capacity_is_total_across_commodities(self):
        relation = piece_flow_relation("B3", ("d3",), ncom=2)
        self.assertFalse(relation.accepts({
            "in_0": Fraction(3, 4),
            "in_1": Fraction(3, 4),
            "out_d3_0": Fraction(3, 4),
            "out_d3_1": Fraction(3, 4),
        }))

    def test_no_output_means_no_valid_positive_flow(self):
        relation = piece_flow_relation("S3", (), ncom=1)
        self.assertTrue(relation.accepts({
            "in_0": 0, "out_d3_0": 0, "out_d0_0": 0, "out_d2_0": 0
        }))
        self.assertFalse(relation.accepts({
            "in_0": 1, "out_d3_0": 0, "out_d0_0": 0, "out_d2_0": 0
        }))

    def test_piece_factor_enumerates_every_connection_mask(self):
        factor = builderment_piece_factor("S3", ncom=1)
        self.assertEqual(factor.entry_count, 8)
        all_three = factor.relation_for({"outlet_mask": 7})
        self.assertTrue(all_three.accepts({
            "in_0": 1,
            "out_d3_0": Fraction(1, 3),
            "out_d0_0": Fraction(1, 3),
            "out_d2_0": Fraction(1, 3),
        }))
        no_outputs = factor.relation_for({"outlet_mask": 0})
        self.assertFalse(no_outputs.accepts({
            "in_0": 1, "out_d3_0": 0, "out_d0_0": 0, "out_d2_0": 0
        }))

    def test_invalid_piece_connections_are_rejected(self):
        with self.assertRaises(ValueError):
            piece_flow_relation("B3", ("d0",), ncom=1)
        with self.assertRaises(ValueError):
            piece_flow_relation("S3", ("d3", "d3"), ncom=1)


if __name__ == "__main__":
    unittest.main()
