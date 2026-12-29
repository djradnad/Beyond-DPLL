import unittest

from beyonddpll.topology import IncrementalTopology


class ReversibleTopologyTrailTests(unittest.TestCase):
    def assert_matches_fresh(self, topology):
        fresh = IncrementalTopology(topology.width, topology.height, topology.domains)
        self.assertEqual(topology.possible_links(), fresh.possible_links())
        self.assertEqual(topology.forced_links(), fresh.forced_links())
        self.assertEqual(
            topology.possible_underground_links(),
            fresh.possible_underground_links(),
        )
        self.assertEqual(
            topology.forced_underground_links(),
            fresh.forced_underground_links(),
        )

    def test_restore_reverses_surface_and_underground_updates(self):
        topology = IncrementalTopology(5, 1, {
            (0, 0): {"I3"},
            (1, 0): {"B1", "O3"},
            (2, 0): {"B3"},
            (3, 0): {"O3"},
            (4, 0): {None},
        })
        before = topology.mark()
        topology.narrow((1, 0), {"B1"})
        self.assertFalse(topology.status((1, 0), 3).possible)
        self.assertTrue(topology.underground_status((0, 0), 3, 3).forced)
        self.assert_matches_fresh(topology)
        topology.restore(before)
        self.assertEqual(topology.domains[(1, 0)], frozenset({"B1", "O3"}))
        self.assert_matches_fresh(topology)

    def test_nested_marks_restore_only_later_changes(self):
        topology = IncrementalTopology(3, 1, {
            (0, 0): {"B3", "B1"},
            (1, 0): {"B3", "B1"},
            (2, 0): {"B3", "B1"},
        })
        outer = topology.mark()
        topology.narrow((0, 0), {"B3"})
        middle = topology.mark()
        topology.narrow((1, 0), {"B3"})
        topology.narrow((2, 0), {"B3"})
        topology.restore(middle)
        self.assertEqual(topology.domains[(0, 0)], frozenset({"B3"}))
        self.assertEqual(topology.domains[(1, 0)], frozenset({"B3", "B1"}))
        self.assertEqual(topology.domains[(2, 0)], frozenset({"B3", "B1"}))
        self.assert_matches_fresh(topology)
        topology.restore(outer)
        for cell in topology.domains:
            self.assertEqual(topology.domains[cell], frozenset({"B3", "B1"}))
        self.assert_matches_fresh(topology)

    def test_random_trials_restore_exactly(self):
        topology = IncrementalTopology(6, 4, {
            (x, y): {"B0", "B1", "B2", "B3", "S0", "S1", "S2", "S3", "I0", "I1", "I2", "I3", "O0", "O1", "O2", "O3", None}
            for y in range(4) for x in range(6)
        })
        for cell in sorted(topology.domains):
            mark = topology.mark()
            code = sorted(topology.domains[cell], key=lambda v: "" if v is None else v)[0]
            topology.narrow(cell, {code})
            self.assert_matches_fresh(topology)
            topology.restore(mark)
            self.assert_matches_fresh(topology)

    def test_commit_discards_undo_history(self):
        topology = IncrementalTopology(1, 1, {(0, 0): {"B3", "B1"}})
        mark = topology.mark()
        topology.narrow((0, 0), {"B3"})
        topology.commit()
        with self.assertRaises(ValueError):
            topology.restore(mark)
        self.assertEqual(topology.domains[(0, 0)], frozenset({"B3"}))

    def test_invalid_marks_are_rejected(self):
        topology = IncrementalTopology(1, 1, {(0, 0): {"B3"}})
        with self.assertRaises(ValueError):
            topology.restore(1)
        with self.assertRaises(ValueError):
            topology.restore(-1)


if __name__ == "__main__":
    unittest.main()
