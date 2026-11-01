"""v4 tests: python -m unittest discover -s tests

Synthetic children drawn from the fitted models exercise the code paths here. These tests say the code runs
and obeys its rules; none of their numbers is a result, and none is reported as one."""
import json
import re
import sys
import tempfile
import unittest
from pathlib import Path

import numpy as np
import pandas as pd
from scipy.stats import norm

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from concord import engine_v2 as V  # noqa: E402
from concord import engine_v4 as V4  # noqa: E402
from concord import gates_v4 as G4  # noqa: E402
from concord.gates_v2 import COHORTS  # noqa: E402

OUT = ROOT / "outputs"


def load(name):
    return V.Model2.from_json(json.loads((OUT / "v3" / name / "model_w_star.json").read_text()))


def jload(*p):
    return json.loads(OUT.joinpath(*p).read_text())


def z_case(m, teacher, parent):
    z = np.full((1, m.J), np.nan)
    for j, s in enumerate(m.scales):
        if s[1] == "T":
            z[0, j] = teacher
        elif s[1] == "P":
            z[0, j] = parent
    return z


class GateRules(unittest.TestCase):
    def setUp(self):
        self.models = [load("ecls2011"), load("ecls1998")]
        self.rng = np.random.default_rng(1)

    def test_refer_requires_concern_in_both_settings(self):
        for m in self.models:
            Z, _ = V4.draw_model_world(m, 5000, self.rng)
            Z[:, [j for j, s in enumerate(m.scales) if s[1] == "D"]] = np.nan
            a = V4.assess_v4(m, Z)
            ref = a["decision"] == "refer"
            self.assertTrue(ref.any())
            self.assertTrue((a["cp"][ref] >= V4.Z_ELEVATED).all() and (a["ct"][ref] >= V4.Z_ELEVATED).all())
            self.assertTrue((a["p"][ref] >= V.P_REFER).all())

    def test_rule_out_never_overrides_a_high_setting(self):
        for m in self.models:
            Z, _ = V4.draw_model_world(m, 5000, self.rng)
            a = V4.assess_v4(m, Z)
            ro = a["decision"] == "rule_out"
            self.assertTrue(ro.any())
            self.assertFalse((np.nan_to_num(a["cp"][ro], nan=-9) >= V4.Z_HIGH).any())
            self.assertFalse((np.nan_to_num(a["ct"][ro], nan=-9) >= V4.Z_HIGH).any())

    def test_one_scale_cannot_rule_out(self):
        for m in self.models:
            for j in range(m.J):
                z = np.full((1, m.J), np.nan)
                z[0, j] = -3.0
                self.assertNotEqual(V4.assess_v4(m, z)["decision"][0], "rule_out", m.scales[j][0])

    def test_device_tasks_alone_cannot_rule_out(self):
        m = self.models[0]
        z = np.full((1, m.J), np.nan)
        for j, s in enumerate(m.scales):
            if s[1] == "D":
                z[0, j] = -3.0
        self.assertNotEqual(V4.assess_v4(m, z)["decision"][0], "rule_out")

    def test_named_discordant_cases_go_to_review(self):
        m1998, m2011 = self.models[1], self.models[0]
        self.assertEqual(V.decisions(*self._p(m1998, z_case(m1998, 2.33, -1)))[0], "rule_out")
        self.assertEqual(V4.assess_v4(m1998, z_case(m1998, 2.33, -1))["decision"][0], "review")
        self.assertEqual(V.decisions(*self._p(m1998, z_case(m1998, -1, 2)))[0], "refer")
        self.assertEqual(V4.assess_v4(m1998, z_case(m1998, -1, 2))["decision"][0], "review")
        self.assertEqual(V.decisions(*self._p(m2011, z_case(m2011, -1, 2.33)))[0], "rule_out")
        self.assertEqual(V4.assess_v4(m2011, z_case(m2011, -1, 2.33))["decision"][0], "review")

    def test_concordant_high_still_refers(self):
        m = self.models[1]
        self.assertEqual(V4.assess_v4(m, z_case(m, 2, 2))["decision"][0], "refer")

    def test_composite_has_unit_reference_variance(self):
        for m in self.models:
            Z, _ = V4.draw_model_world(m, 200000, self.rng)
            cp, ct = V4.setting_composites(m, Z)
            self.assertAlmostEqual(cp.std(), 1, delta=0.01)
            self.assertAlmostEqual(ct.std(), 1, delta=0.01)

    @staticmethod
    def _p(m, z):
        e, i, c, _ = V.posterior(m, z)
        p, _, _ = V.refer_prob(m, e, i, c)
        return p, V.settings_observed(m, z)


class Controller(unittest.TestCase):
    def setUp(self):
        self.rng = np.random.default_rng(2)

    def test_v2_gate_replay_matches_the_frozen_simulator(self):
        for name in ("ecls2011", "ecls1998"):
            m = load(name)
            Z, _ = V4.draw_model_world(m, 1500, self.rng)
            for pol in ("concord", "parent_first", "teacher_first"):
                old, new = V.simulate_policy(m, Z, pol), V4.simulate_v4(m, Z, pol, gate="v2")
                np.testing.assert_array_equal(old["used"], new["used"])
                np.testing.assert_array_equal(old["confident"], new["confident"])
                conf = old["confident"]
                np.testing.assert_array_equal(old["final"][conf], new["final"][conf])

    def test_static_order_ignores_the_answers(self):
        m = load("ecls1998")
        order = V.query_order(m, np.ones(m.J, bool), "concord")
        self.assertEqual(order, V.query_order(m, np.ones(m.J, bool), "concord"))
        self.assertNotIn("Z", V.query_order.__code__.co_varnames)

    def test_voi_order_depends_on_the_answers(self):
        m = load("ecls2011")
        Z, _ = V4.draw_model_world(m, 600, self.rng)
        r = V4.simulate_v4(m, Z, "voi")
        self.assertGreater(len(np.unique(r["used"])), 3)
        low, high = Z.copy(), Z.copy()
        pj = [j for j, s in enumerate(m.scales) if s[1] == "P"]
        ra = V4.simulate_v4(m, np.where(np.isin(np.arange(m.J), pj), low - 2, low), "voi")
        rb = V4.simulate_v4(m, np.where(np.isin(np.arange(m.J), pj), high + 2, high), "voi")
        self.assertFalse((ra["used"] == rb["used"]).all())

    def test_every_child_gets_a_terminal_state_within_budget(self):
        m = load("ecls2011")
        Z, _ = V4.draw_model_world(m, 800, self.rng)
        Z[self.rng.random(Z.shape) < 0.2] = np.nan
        for pol in ("voi", "concord"):
            r = V4.simulate_v4(m, Z, pol, switch_cost=2.0)
            self.assertTrue(set(np.unique(r["final"].astype(str))) <= {"refer", "rule_out", "review", "indeterminate"})
            self.assertTrue((r["used"] <= r["n_avail"]).all())

    def test_switch_cost_reduces_contacts(self):
        m = load("ecls2011")
        Z, _ = V4.draw_model_world(m, 3000, self.rng)
        self.assertLess(V4.simulate_v4(m, Z, "voi", switch_cost=2.0)["rounds"].mean(), V4.simulate_v4(m, Z, "voi")["rounds"].mean())


def synth_frame(name, n, rng):
    """A frame with the columns of the real parquet, drawn from the fitted models. Pipeline check only."""
    cfg = COHORTS[name]
    m2, m4, m1 = G4.models(name)
    df = pd.DataFrame({"CHILDID": [f"C{i}" for i in range(n)]})
    for mm in (m2, m4, m1):
        Z, _ = V4.draw_model_world(mm, n, rng)
        for j, s in enumerate(mm.scales):
            nm = mm.normalisers[s[0]]
            df[s[0]] = s[3] * np.interp(norm.cdf(Z[:, j]), nm["F"], nm["u"])
    df["split"] = rng.choice(["train", "cal", "test"], n, p=[0.6, 0.2, 0.2])
    df["X_CHSEX_R"] = rng.integers(1, 3, n).astype(float)
    df["X_RACETH_R"] = rng.choice([1, 2, 3, 5, 7], n).astype(float)
    df["X_DOBMM_R"] = rng.integers(1, 13, n).astype(float)
    df["X_DOBYY_R"] = (rng.integers(1, 3, n).astype(float) if name == "ecls2011" else np.where(df["X_DOBMM_R"] >= 9, 1992.0, 1993.0))
    df["X1AGEENT"] = rng.uniform(58, 70, n)
    df["X1FIRKDG"] = 1.0
    df[G4.MED[name]] = rng.choice([1.0, 2.0, -1.0], n, p=[0.03, 0.47, 0.5])
    df["S2_ID"] = rng.integers(0, 200, n).astype(str)
    df["T2_ID"] = rng.integers(0, 400, n).astype(str)
    df["T4_ID"] = rng.integers(400, 800, n).astype(str)
    df[G4.WEIGHT_COLS[0]] = rng.uniform(50, 500, n)
    assert set(s[0] for s in cfg["scales"](2)) <= set(df.columns)
    return df


class RealDataGatesRun(unittest.TestCase):
    def test_gates_run_end_to_end_on_a_synthetic_frame(self):
        rng = np.random.default_rng(3)
        frames = {n: synth_frame(n, 6000, rng) for n in ("ecls2011", "ecls1998")}
        with tempfile.TemporaryDirectory() as td:
            for n, df in frames.items():
                res, _, _ = G4.run(n, df, Path(td) / n, n_boot=20)
                for k in ("V1", "V2", "V3", "V5", "V6", "V7", "V8"):
                    self.assertIn(k, res)
                self.assertEqual(res["cluster_column"], "S2_ID")
                self.assertTrue((Path(td) / n / "results.json").exists())
            ce = G4.cross_engine(frames["ecls2011"], frames["ecls1998"])
            self.assertIn("same_decision_v4", ce["2011_children"])

    def test_suppressed_teacher_ids_are_not_the_same_teacher(self):
        _, mp, _ = G4.models("ecls2011")
        df = synth_frame("ecls2011", 50, np.random.default_rng(4))
        df["T2_ID"], df["T4_ID"] = "-2", "-2"
        self.assertFalse(np.isnan(G4.next_year_teacher_high(mp, df)).all())
        df["T2_ID"], df["T4_ID"] = "0001T01", "0001T01"
        self.assertTrue(np.isnan(G4.next_year_teacher_high(mp, df)).all())

    def test_cluster_bootstrap_resamples_whole_schools(self):
        cl = np.array(["a", "a", "b", "b", "b", "c"])
        for i in G4.boot_indices(cl, np.random.default_rng(0), 50):
            counts = np.bincount(i, minlength=6)
            self.assertEqual(counts[0], counts[1])
            self.assertEqual(counts[2], counts[3])
            self.assertEqual(counts[3], counts[4])


class DocumentedNumbers(unittest.TestCase):
    """Numbers in the manuscript must match the committed gate outputs."""

    def setUp(self):
        self.ms = (ROOT / "drafts" / "manuscript_concord.md").read_text(encoding="utf-8")

    def assert_in(self, text):
        self.assertIn(text, self.ms)

    def test_controller_table(self):
        a, b = jload("v3", "ecls2011", "G4.json"), jload("v3", "ecls1998", "G4.json")
        self.assert_in(f"| Concord: mean queries | **{a['concord']['mean_queries']:.2f}** | **{b['concord']['mean_queries']:.2f}** |")
        self.assert_in(f"| Teacher-first | {a['teacher_first']['mean_queries']:.2f} | {b['teacher_first']['mean_queries']:.2f} |")
        self.assert_in(f"| Parent-first | {a['parent_first']['mean_queries']:.2f} | {b['parent_first']['mean_queries']:.2f} |")

    def test_relative_age_table(self):
        for name, wave_row, g in (("ecls2011", "2011, spring K", jload("v3", "ecls2011", "G3.json")),
                                  ("ecls1998", "1998, spring K", jload("v3", "ecls1998", "G3.json"))):
            self.assertRegex(self.ms, re.escape(f"| {wave_row} | {g['n']:,} | +{g['beta_TP_per_month']:.4f} |"))

    def test_medication_table(self):
        d = jload("v3", "ecls2011", "D1.json")
        self.assert_in(f"{d['n_positive']:.0f} of {d['n']:,} children")
        self.assert_in(f"| Concord | {d['concord_all']['auc']:.3f} ")

    def test_superseded_claims_are_gone(self):
        for phrase in ("The best fixed order cannot be known in advance", "regardless of which informant happens to be more informative"):
            self.assertNotIn(phrase, self.ms)


class FrozenFilesUntouched(unittest.TestCase):
    def test_hashes(self):
        import hashlib
        for f in sorted((OUT / "frozen").glob("plan_freeze*.json")):
            rec = json.loads(f.read_text(encoding="utf-8-sig"))
            data = (ROOT / rec["frozen_file"]).read_bytes()
            self.assertEqual(hashlib.sha256(data).hexdigest().upper(), rec["sha256"].upper(), rec["frozen_file"])


if __name__ == "__main__":
    unittest.main()
