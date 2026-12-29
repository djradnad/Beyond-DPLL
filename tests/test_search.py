import itertools
import unittest
from fractions import Fraction

from beyonddpll.reference.builderment.check import check
from beyonddpll.reference.builderment.design import Design
from beyonddpll.reference.builderment.design import Design
from beyonddpll.reference.builderment.pieces import accepts, push_dirs
from beyonddpll.search import BuildermentSearch, TinyBuildermentSearch


class IntegratedTinySearchTests(unittest.TestCase):
    def setUp(self):
        self.width = self.height = 2
        self.cells = [(x, y) for y in range(2) for x in range(2)]
        self.domain = [None] + [kind + str(d) for kind in "BS" for d in range(4)]
        self.input_port = ((1, 0), 1)
        self.output_port = ((0, 0), 1)
        self.domains = {
            p: set(self.domain)
            for p in self.cells
        }

    def naive_solutions(self):
        input_options = [
            code for code in self.domain
            if code is not None and accepts(code, self.input_port[1])
        ]
        output_options = [
            code for code in self.domain
            if code is not None and self.output_port[1] in push_dirs(code)
        ]
        solutions = set()
        for in_code, out_code, q0, q1 in itertools.product(
            input_options, output_options, self.domain, self.domain
        ):
            layout = {
                self.cells[0]: out_code,
                self.cells[1]: in_code,
            }
            if q0 is not None:
                layout[self.cells[2]] = q0
            if q1 is not None:
                layout[self.cells[3]] = q1
            report = check(
                Design(layout),
                [self.input_port],
                [self.output_port],
                rates=[Fraction(1)],
                mix=True,
            )
            if report["ok"]:
                solutions.add(tuple(sorted(layout.items())))
        return solutions

    def test_integrated_search_matches_naive_exhaustive_solution_set(self):
        expected = self.naive_solutions()
        solver = TinyBuildermentSearch(
            self.width,
            self.height,
            self.domains,
            self.input_port,
            self.output_port,
            rate=Fraction(1),
        )
        result = solver.solve()
        self.assertGreater(len(expected), 0)
        self.assertEqual(set(result.solutions), expected)
        self.assertGreater(result.stats.nodes, 0)
        self.assertGreater(result.stats.maxflow_calls, 0)
        self.assertGreater(result.stats.lp_calls, 0)
        print("tiny-search benchmark:", result.stats, "solutions:", len(result.solutions), "naive candidates:", 648)
        self.assertLess(result.stats.nodes, 648)
        self.assertLess(result.stats.exact_checks, 648)
        self.assertEqual(
            {p: frozenset(d) for p, d in self.domains.items()},
            solver.topology.domains,
        )

    def test_solution_limit_stops_after_one_solution(self):
        solver = TinyBuildermentSearch(
            self.width, self.height, self.domains,
            self.input_port, self.output_port,
        )
        result = solver.solve(solution_limit=1)
        self.assertEqual(len(result.solutions), 1)

    def test_incompatible_port_domains_are_pruned(self):
        domains = {
            (0, 0): {"B0"},
            (1, 0): {"B0"},
            (0, 1): {None},
            (1, 1): {None},
        }
        solver = TinyBuildermentSearch(
            2, 2, domains, self.input_port, self.output_port
        )
        result = solver.solve()
        self.assertEqual(result.solutions, ())
        self.assertGreater(result.stats.port_failures, 0)


    def test_two_inputs_two_outputs_uses_commodity_lp_to_prune_wrong_route(self):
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
        inputs = [((0, 1), 3), ((1, 0), 2)]
        outputs = [((3, 1), 3), ((2, 0), 0)]
        rates = [Fraction(1, 2), Fraction(1, 2)]

        expected = set()
        for code in domains[(1, 0)]:
            layout = {
                cell: next(iter(domain))
                for cell, domain in domains.items()
                if cell != (1, 0) and next(iter(domain)) is not None
            }
            layout[(1, 0)] = code
            report = check(
                Design(layout), inputs, outputs, rates=rates, mix=True
            )
            if report["ok"]:
                expected.add(tuple(sorted(layout.items())))

        solver = BuildermentSearch(
            4, 2, domains, inputs, outputs, rates=rates
        )
        result = solver.solve()
        self.assertEqual(set(result.solutions), expected)
        self.assertEqual(len(expected), 1)
        print("multiport-search benchmark:", result.stats, "solutions:", len(result.solutions))
        self.assertGreaterEqual(result.stats.lp_failures, 1)
        self.assertGreaterEqual(result.stats.maxflow_calls, 1)

    def test_float_rate_is_rejected(self):
        with self.assertRaises(TypeError):
            TinyBuildermentSearch(
                self.width, self.height, self.domains,
                self.input_port, self.output_port, rate=0.5,
            )


if __name__ == "__main__":
    unittest.main()
