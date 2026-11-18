import importlib.util
import os
import unittest

spec = importlib.util.spec_from_file_location(
    "ca", os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "lab", "tools", "claims-analyze.py"))
ca = importlib.util.module_from_spec(spec)
spec.loader.exec_module(ca)


class Stats(unittest.TestCase):
    def test_newcombe_published_example(self):
        # Newcombe (1998), Statistics in Medicine 17:873-890, example (a): 56/70 against 48/80,
        # method 10 interval 0.0524 to 0.3339.
        d, lo, hi = ca.newcombe(56, 70, 48, 80)
        self.assertAlmostEqual(d, 0.2, places=6)
        self.assertAlmostEqual(lo, 0.0524, places=4)
        self.assertAlmostEqual(hi, 0.3339, places=4)

    def test_kappa_two_by_two(self):
        # 20 yes/yes, 5 yes/no, 10 no/yes, 15 no/no: po 0.7, pe 0.5, kappa 0.4.
        pairs = [(1, 1)] * 20 + [(1, 0)] * 5 + [(0, 1)] * 10 + [(0, 0)] * 15
        self.assertAlmostEqual(ca.kappa(pairs, cats=[0, 1]), 0.4, places=10)

    def test_weighted_kappa_by_hand(self):
        # Two items, levels 0 and 1 swapped: po 2/3, pe 5/6 with linear weights over 4 levels, kappa -1.
        self.assertAlmostEqual(ca.kappa([(0, 1), (1, 0)], weighted=True), -1.0, places=10)
        self.assertAlmostEqual(ca.kappa([(0, 0), (3, 3), (2, 2)], weighted=True), 1.0, places=10)

    def test_weighted_counts_near_misses(self):
        pairs = [(0, 0), (1, 1), (2, 2), (3, 3), (2, 3), (1, 0)]
        self.assertGreater(ca.kappa(pairs, weighted=True), ca.kappa(pairs))


class EndToEnd(unittest.TestCase):
    def setUp(self):
        self.key = {"R1": {"group": "crashes"}, "R2": {"group": "crashes"}, "R3": {"group": "flagged, no crash"},
                    "R4": {"group": "flagged, no crash"}, "R5": {"group": "clean control"}, "R6": {"group": "clean control"}}
        n = ca.norm
        self.a = {"R1": n({"level": 3}), "R2": n({"level": 2}), "R3": n({"level": 0}),
                  "R4": n({"level": 1, "disclaims": "yes"}), "R5": n({"unreadable": "yes"}), "R6": n({"level": 0})}
        self.b = {"R1": n({"level": 2}), "R5": n({"unreadable": True}), "R6": n({"level": 0})}

    def test_runs_and_counts(self):
        out = ca.analyze(self.key, self.a, self.b, ["R1", "R5", "R6"])
        self.assertIn("Unreadable flag: same on 3 of 3", out)
        self.assertIn("exact agreement 1 of 2", out)
        self.assertIn("coder A's codes only", out)
        self.assertIn("| crashes | 2 | 0 |", out)
        self.assertIn("| clean control | 2 | 1 |", out)

    def test_settled_replaces_a(self):
        out = ca.analyze(self.key, self.a, self.b, ["R1", "R5", "R6"], settled={"R1": ca.norm({"level": 2})})
        self.assertIn("1 settled codes", out)
        self.assertIn("Crashing 2/2", out)

    def test_settled_outside_40_refused(self):
        with self.assertRaises(SystemExit):
            ca.analyze(self.key, self.a, self.b, ["R1"], settled={"R3": ca.norm({"level": 2})})

    def test_incomplete_refused(self):
        with self.assertRaises(SystemExit):
            ca.analyze(self.key, self.a, {"R1": ca.norm({"level": 1})}, ["R1", "R6"])

    def test_no_level_not_unreadable_refused(self):
        with self.assertRaises(ValueError):
            ca.norm({"level": None, "unreadable": "no"})


if __name__ == "__main__":
    unittest.main()
