import unittest
from fractions import Fraction

from beyonddpll.builderment_factor_graph import build_surface_factor_graph, solve_surface_factor_graph
from beyonddpll.contraction import contract_discrete
from beyonddpll.reference.builderment.check import check
from beyonddpll.reference.builderment.design import Design


class BuildermentSurfaceFactorGraphTests(unittest.TestCase):
    def test_two_tile_belt_line(self):
        result = solve_surface_factor_graph(
            2, 1,
            {(0, 0): {"B3"}, (1, 0): {"B3"}},
            [((0, 0), 3)],
            [((1, 0), 3)],
            rates=[1],
        )
        self.assertTrue(result.feasible)
        self.assertGreater(result.contraction.peak_entries, 0)
        baseline = contract_discrete(result.factors)
        baseline_projected = baseline.factor.eliminate_arithmetic(())
        baseline_relation = baseline_projected.relation_for({})
        self.assertEqual(bool(baseline_relation.branches), result.feasible)
        self.assertLessEqual(
            result.contraction.peak_arithmetic_variables,
            len(baseline.factor.arithmetic),
        )
        print(
            "mixed factor contraction:",
            result.contraction.peak_entries,
            result.contraction.peak_leaf_branches,
            result.contraction.peak_arithmetic_variables,
            result.contraction.peak_polyhedral_rows,
            "discrete-only final arithmetic vars:",
            len(baseline.factor.arithmetic),
        )

    def test_incompatible_input_piece_is_rejected_by_factor_join(self):
        result = solve_surface_factor_graph(
            2, 1,
            {(0, 0): {"B1"}, (1, 0): {"B3"}},
            [((0, 0), 3)],
            [((1, 0), 3)],
            rates=[1],
        )
        self.assertFalse(result.feasible)

    def test_two_input_two_output_splitter_matches_reference(self):
        layout = {
            (0, 1): "B3",
            (1, 0): "B2",
            (1, 1): "B3",
            (2, 1): "S3",
            (3, 1): "B3",
            (2, 0): "B0",
        }
        domains = {
            (x, y): {layout.get((x, y))}
            for y in range(2) for x in range(4)
        }
        inputs = [((0, 1), 3), ((1, 0), 2)]
        outputs = [((3, 1), 3), ((2, 0), 0)]
        rates = [Fraction(1, 2), Fraction(1, 2)]
        report = check(Design(layout), inputs, outputs, rates=rates, mix=True)
        self.assertTrue(report["ok"])

        result = solve_surface_factor_graph(
            4, 2, domains, inputs, outputs, rates=rates
        )
        self.assertTrue(result.feasible)
        print(
            "multiport surface factor graph:",
            result.contraction.peak_entries,
            result.contraction.peak_leaf_branches,
            result.contraction.peak_arithmetic_variables,
            result.contraction.peak_polyhedral_rows,
        )


    def test_factor_contraction_selects_valid_piece_alternative(self):
        domains = {
            (0, 0): {None},
            (1, 0): {"B2", "B3"},
            (2, 0): {"B0"},
            (3, 0): {None},
            (0, 1): {"B3"},
            (1, 1): {"B3"},
            (2, 1): {"S3"},
            (3, 1): {"B3"},
        }
        result = solve_surface_factor_graph(
            4, 2,
            domains,
            [((0, 1), 3), ((1, 0), 2)],
            [((3, 1), 3), ((2, 0), 0)],
            rates=[Fraction(1, 2), Fraction(1, 2)],
        )
        self.assertTrue(result.feasible)
        self.assertEqual(len(result.relation.branches), 1)
        print(
            "choice-contraction metrics:",
            result.contraction.peak_entries,
            result.contraction.peak_leaf_branches,
            result.contraction.peak_arithmetic_variables,
            result.contraction.peak_polyhedral_rows,
        )

    def test_commodity_mismatch_is_rejected_after_fixing_wrong_route(self):
        layout = {
            (0, 1): "B3",
            (1, 0): "B3",
            (1, 1): "B3",
            (2, 1): "S3",
            (3, 1): "B3",
            (2, 0): "B0",
        }
        domains = {
            (x, y): {layout.get((x, y))}
            for y in range(2) for x in range(4)
        }
        result = solve_surface_factor_graph(
            4, 2,
            domains,
            [((0, 1), 3), ((1, 0), 2)],
            [((3, 1), 3), ((2, 0), 0)],
            rates=[Fraction(1, 2), Fraction(1, 2)],
        )
        self.assertFalse(result.feasible)


if __name__ == "__main__":
    unittest.main()
