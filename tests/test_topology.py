import random
import unittest

from beyonddpll.reference.builderment.design import Design
from beyonddpll.topology import IncrementalTopology


PIECES = [None] + [kind + str(direction) for kind in "BSIO" for direction in range(4)]


class IncrementalTopologyTests(unittest.TestCase):
    def assert_matches_rebuild(self, cache):
        expected = cache.recompute_all()
        for p in cache.domains:
            for direction in range(4):
                self.assertEqual(cache.status(p, direction), expected[(p, direction)])

    def test_possible_and_forced_are_distinct(self):
        domains = {
            (0, 0): {"B1", "B3"},
            (1, 0): {"B3"},
        }
        cache = IncrementalTopology(2, 1, domains)
        status = cache.status((0, 0), 3)
        self.assertTrue(status.possible)
        self.assertFalse(status.forced)

        cache.narrow((0, 0), {"B3"})
        status = cache.status((0, 0), 3)
        self.assertTrue(status.possible)
        self.assertTrue(status.forced)

    def test_incremental_updates_match_full_recomputation(self):
        rng = random.Random(20261229)
        width, height = 8, 6
        domains = {
            (x, y): set(PIECES)
            for y in range(height)
            for x in range(width)
        }
        cache = IncrementalTopology(width, height, domains)
        self.assert_matches_rebuild(cache)
        for _ in range(100):
            cell = (rng.randrange(width), rng.randrange(height))
            current = cache.domains[cell]
            if len(current) <= 1:
                continue
            ordered = list(current)
            rng.shuffle(ordered)
            keep_count = max(1, len(ordered) // 2)
            cache.narrow(cell, ordered[:keep_count])
            self.assert_matches_rebuild(cache)

        full_scan_cost = 4 * width * height * 101
        self.assertLess(cache.recomputations, full_scan_cost)

    def test_singleton_domains_match_reference_design_links(self):
        layout = {
            (0, 0): "B3",
            (1, 0): "S2",
            (2, 0): "B1",
            (0, 1): "S0",
            (1, 1): "B2",
            (2, 1): "O1",
        }
        domains = {p: {code} for p, code in layout.items()}
        cache = IncrementalTopology(3, 2, domains)
        expected = {
            (p, q, direction)
            for p, q, kind in Design(layout).links()
            if kind == "push"
            for direction in range(4)
            if (p[0] + ((0, -1, 0, 1)[direction]),
                p[1] + ((-1, 0, 1, 0)[direction])) == q
        }
        actual = set(cache.possible_links())
        self.assertEqual(actual, expected)
        self.assertEqual(set(cache.forced_links()), expected)

    def test_domain_expansion_and_empty_domains_are_rejected(self):
        cache = IncrementalTopology(1, 1, {(0, 0): {"B3"}})
        with self.assertRaises(ValueError):
            cache.narrow((0, 0), {"B3", "B2"})
        with self.assertRaises(ValueError):
            cache.narrow((0, 0), set())

    def test_invalid_piece_codes_are_rejected(self):
        with self.assertRaises(ValueError):
            IncrementalTopology(1, 1, {(0, 0): {"X9"}})


if __name__ == "__main__":
    unittest.main()
