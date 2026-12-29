import itertools
import unittest
from fractions import Fraction

from beyonddpll.builderment_network import fixed_layout_flow_relation
from beyonddpll.reference.builderment.check import check
from beyonddpll.reference.builderment.design import Design
from beyonddpll.reference.builderment.pieces import accepts, push_dirs


class TinyBuildermentExhaustiveTests(unittest.TestCase):
    def test_all_two_by_two_belt_splitter_layouts_agree_on_validity(self):
        width = height = 2
        cells = [(x, y) for y in range(height) for x in range(width)]
        domain = [None] + [kind + str(d) for kind in "BS" for d in range(4)]
        inputs = [((1, 0), 1)]
        outputs = [((0, 0), 1)]
        sources = {(1, 0): [Fraction(1)]}
        sinks = [(outputs[0][0], outputs[0][1])]

        input_options = [code for code in domain if code is not None and accepts(code, 1)]
        output_options = [code for code in domain if code is not None and 1 in push_dirs(code)]

        tested = valid = factor_agreements = 0
        for in_code, out_code, q0, q1 in itertools.product(
            input_options, output_options, domain, domain
        ):
            layout = {
                cells[0]: out_code,
                cells[1]: in_code,
            }
            if q0 is not None:
                layout[cells[2]] = q0
            if q1 is not None:
                layout[cells[3]] = q1
            design = Design(layout)
            report = check(design, inputs, outputs, rates=[Fraction(1)], mix=True)
            tested += 1
            if not report["ok"]:
                continue
            valid += 1
            relation, names = fixed_layout_flow_relation(
                design, sources, sinks, ncom=1
            )
            actual = report["shares"][0][0]
            self.assertTrue(
                relation.accepts({names[sinks[0]][0]: actual}),
                msg=f"factor disagreed with reference on {design.tiles!r}",
            )
            factor_agreements += 1

        self.assertGreater(tested, 0)
        self.assertGreater(valid, 0)
        self.assertEqual(factor_agreements, valid)


if __name__ == "__main__":
    unittest.main()
