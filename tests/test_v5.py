"""v5 tests on synthetic frames. These check that the code runs; none of their numbers is a result."""
import sys
import tempfile
import unittest
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from test_v4 import synth_frame  # noqa: E402
from concord import gates_v5 as G5  # noqa: E402


def extend(df, name, rng):
    n = len(df)
    for c in G5.ACADEMIC[name]:
        df[c] = rng.normal(60, 15, n)
    for base, later in [G5.DISABILITY[name]] + ([G5.IEP[name]] if name in G5.IEP else []):
        for c in base + later:
            df[c] = rng.choice([1.0, 2.0, -9.0], n, p=[0.1, 0.8, 0.1])
    for c, _ in G5.GRADE5[name]:
        df[c] = rng.normal(3, 0.6, n)
    return df


class Helpers(unittest.TestCase):
    def test_baseline_flag_excludes_and_any_later_yes_counts(self):
        import pandas as pd
        df = pd.DataFrame({"b": [1, 2, 2, 2], "x": [2, 1, 2, -9], "y": [2, 2, -9, -9]})
        y = G5.later_flag(df, ("b",), ("x", "y"))
        self.assertTrue(np.isnan(y[0]))
        self.assertEqual(y[1], 1.0)
        self.assertEqual(y[2], 0.0)
        self.assertTrue(np.isnan(y[3]))

    def test_academic_low_means_bottom_decile(self):
        import pandas as pd
        tr = pd.DataFrame({"r": np.arange(1.0, 101), "m": np.arange(1.0, 101)})
        ev = pd.DataFrame({"r": [1.0, 99.0, -9.0], "m": [1.0, 99.0, 50.0]})
        comp, tcomp = G5.composite(ev, (("r", -1), ("m", -1)), tr)
        y = G5.extreme_on_train(tcomp, comp)
        self.assertEqual(y[0], 1.0)
        self.assertEqual(y[1], 0.0)
        self.assertTrue(np.isnan(y[2]))


class RunsEndToEnd(unittest.TestCase):
    def test_gates_run_on_synthetic_frames(self):
        rng = np.random.default_rng(5)
        frames = {n: extend(synth_frame(n, 5000, rng), n, rng) for n in ("ecls2011", "ecls1998")}
        with tempfile.TemporaryDirectory() as td:
            G5.OUT = Path(td)
            res, w4 = G5.main(frames=frames, n_boot=10, out=Path(td))
            for n in frames:
                self.assertIn("parent", res[n]["anchors"])
                self.assertIn("pass", res[n]["W3"])
            self.assertIn("transport_pass", w4)
            self.assertIn("iep", res["ecls1998"]["anchors"])
            self.assertIn("direct_executive_function", res["ecls2011"]["anchors"])
            self.assertTrue((Path(td) / "summary.json").exists())


class BenchmarkRuns(unittest.TestCase):
    def test_capture_counts_positives_in_top_decile(self):
        from concord import gates_v7 as G7
        s = np.arange(100.0)
        y = np.zeros(100)
        y[[95, 96, 10, 11]] = 1
        self.assertEqual(G7.capture_top_decile(s, y), 0.5)

    def test_v7_runs_on_synthetic_frames(self):
        from concord import gates_v7 as G7
        rng = np.random.default_rng(7)
        frames = {n: extend(synth_frame(n, 5000, rng), n, rng) for n in ("ecls2011", "ecls1998")}
        with tempfile.TemporaryDirectory() as td:
            res = G7.main(frames=frames, n_boot=10, out=Path(td))
            for d in res["directions"].values():
                self.assertIn("logistic", d["wins_auc_vs"])
                self.assertIn("Y1", d)


class SimpleGate(unittest.TestCase):
    def test_tier_rules(self):
        from concord import gates_v8 as G8
        cp = np.array([2.0, 2.0, -1.0, 2.0, -2.0, 0.2])
        ct = np.array([2.0, -0.5, -1.0, -2.0, 2.0, 0.2])
        d = G8.simple_tiers(cp, ct, 0.0, 1.0, True)
        self.assertEqual(d[0], "refer")          # both elevated, high average
        self.assertEqual(d[1], "review")         # one high, other not elevated
        self.assertEqual(d[2], "rule_out")       # low average, neither high
        self.assertEqual(d[3], "review")         # low average must not override a high setting
        self.assertEqual(d[4], "review")
        self.assertEqual(d[5], "indeterminate")
        p = G8.simple_tiers(cp, ct, 0.0, 1.0, False)
        self.assertEqual(p[3], "rule_out")       # the plain tiers do override it

    def test_v8_runs_on_synthetic_frames(self):
        from concord import gates_v8 as G8
        rng = np.random.default_rng(8)
        frames = {n: extend(synth_frame(n, 5000, rng), n, rng) for n in ("ecls2011", "ecls1998")}
        with tempfile.TemporaryDirectory() as td:
            res = G8.main(frames=frames, n_boot=10, out=Path(td))
            for d in res["directions"].values():
                self.assertIn("Z1", d)


class CrossCohortRuns(unittest.TestCase):
    def test_v6_runs_and_trains_only_on_the_source(self):
        from concord import gates_v6 as G6
        rng = np.random.default_rng(6)
        frames = {n: extend(synth_frame(n, 5000, rng), n, rng) for n in ("ecls2011", "ecls1998")}
        with tempfile.TemporaryDirectory() as td:
            G6.OUT = Path(td)
            res = G6.main(frames=frames, n_boot=10, out=Path(td))
            self.assertEqual(set(res["directions"]), {"ecls2011_to_ecls1998", "ecls1998_to_ecls2011"})
            for d in res["directions"].values():
                self.assertNotEqual(d["train"], d["test"])
                self.assertIn("X1", d)
        before = frames["ecls1998"].copy()
        a = G6.fit_on("ecls2011", frames["ecls2011"])
        frames["ecls1998"].iloc[:, 1:5] = np.nan
        b = G6.fit_on("ecls2011", frames["ecls2011"])
        np.testing.assert_array_equal(a.lam, b.lam)  # target-cohort data cannot reach the fit
        frames["ecls1998"] = before


if __name__ == "__main__":
    unittest.main()
