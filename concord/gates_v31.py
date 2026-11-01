"""v3.1 replications at fall kindergarten (proposal §17.2). usage: pipeline.py gates-v31

G3-R: corrected G3 at wave 1. G5-R: wave-1 certificate vs wave-1 -> wave-4 decision flips."""
import json

import numpy as np
from scipy.stats import binom, norm

from concord import engine as E1
from concord import engine_v2 as V
from concord.engine import ABI_CONSTRUCTS, CONSTRUCTS, Calibrator
from concord.gates import logit, ols
from concord.gates_v2 import COHORTS, birth_window, complete, load, stats
from concord.paths import OUT

YEAR_CODES = {"ecls2011": {1: 2003, 2: 2005}, "ecls1998": {}}
ROLE = {"ecls2011": {"G3R": "replication of a confirmatory failure", "G5R": "replication of a confirmatory failure"},
        "ecls1998": {"G3R": "first confirmatory test of the corrected criterion", "G5R": "additional confirmation"}}


def run(name):
    cfg = COHORTS[name]
    out = OUT / "v31" / name
    out.mkdir(parents=True, exist_ok=True)
    df = load(cfg)
    rng = np.random.default_rng(cfg["seed"] + 31)
    S1, S4 = cfg["scales"](1), cfg["scales"](4)
    pt1, t4 = complete(df, S1), complete(df, S4, ("T",))
    m1 = V.fit_model_v2(f"{name}_w1", S1, df[df.split == "train"])
    m4 = V.Model2.from_json(json.loads((OUT / "v3" / name / "model_w_plus.json").read_text()))
    if m4.label != f"{name}_w4":
        raise SystemExit(f"expected the wave-4 model, found {m4.label}")
    E1.save_json(out / "model_w1.json", m1.to_json())
    cal, test = df[(df.split == "cal") & pt1], df[(df.split == "test") & pt1]
    sc, st = stats(m1, cal), stats(m1, test)
    calib = Calibrator(sc["groups"], {"E": sc["E"], "shift2": sc["shift"] ** 2})
    results = {"fit_w1": m1.fit_info}

    # ---- G3-R ----
    both = df[df.split.isin(["cal", "test"]) & pt1]
    s3 = stats(m1, both)
    sel = (both.X1FIRKDG == 1).to_numpy() & birth_window(both, cfg["entry_year"], YEAR_CODES[name])
    Rm = ((both.X_DOBMM_R.to_numpy() - 9) % 12)[sel]
    male = (both.X_CHSEX_R.to_numpy() == 1)[sel].astype(float)
    abi_k = [CONSTRUCTS.index(c) for c in ABI_CONSTRUCTS]
    zs = lambda v: (v - v.mean()) / v.std()
    X = np.column_stack([np.ones(len(Rm)), Rm, male])
    b_tp, se_tp = ols(X, zs(np.nanmean(s3["draw"][sel][:, abi_k], axis=1)))
    b_c, _ = ols(X, zs(s3["mean"][sel]))
    p_one = float(norm.sf(b_tp[1] / se_tp[1]))
    g3 = {"n": int(sel.sum()), "beta_TP_per_month": float(b_tp[1]), "se_TP": float(se_tp[1]), "one_sided_p_TP": p_one,
          "youngest_minus_oldest_TP_sd": float(11 * b_tp[1]), "descriptive_beta_C_per_month": float(b_c[1]),
          "role": ROLE[name]["G3R"], "pass": bool(b_tp[1] > 0 and p_one < 0.01)}
    results["G3R"] = g3

    # ---- G5-R ----
    s5df = df[df.split.isin(["cal", "test"]) & pt1 & t4]
    s5 = stats(m1, s5df)
    flag = calib.pvalue(s5["groups"], "E", s5["E"]) < 0.10
    e4, i4, c4, _ = V.posterior(m4, m4.normalise(s5df))
    p4, _, _ = V.refer_prob(m4, e4, i4, c4)
    flip = ((s5["p"] >= 0.5) != (p4 >= 0.5)).astype(float)
    dist = np.abs(s5["mean"] - m1.tau()) / s5["sd"]
    b, se = logit(np.column_stack([np.ones(len(flip)), flag.astype(float), dist]), flip)
    orr = float(np.exp(b[1]))
    ci = [float(np.exp(b[1] - 1.96 * se[1])), float(np.exp(b[1] + 1.96 * se[1]))]
    pt_test = calib.pvalue(st["groups"], "E", st["E"])
    gmap = calib.map(st["groups"])
    groups = []
    for key in np.unique(gmap):
        mk = gmap == key
        n = int(mk.sum())
        if n >= 200:
            rate = float(np.mean(pt_test[mk] < 0.10))
            lb, ub = binom.ppf(0.005, n, 0.1) / n, binom.ppf(0.995, n, 0.1) / n
            groups.append({"group": key, "n": n, "flag_rate": rate, "interval99": [lb, ub], "ok": bool(lb <= rate <= ub)})
    g5 = {"n": int(len(s5df)), "flip_rate": float(flip.mean()), "flip_rate_flagged": float(flip[flag].mean()),
          "flip_rate_unflagged": float(flip[~flag].mean()), "OR_flag_adjusted": orr, "OR_CI95": ci,
          "G5b_groups": groups, "role": ROLE[name]["G5R"],
          "pass": bool(orr >= 1.5 and ci[0] > 1 and all(g["ok"] for g in groups))}
    results["G5R"] = g5
    E1.save_json(out / "results.json", results)
    print(f"\n== v3.1 {name} ==")
    print(json.dumps(results, indent=1, default=float))


def main():
    for name in ("ecls2011", "ecls1998"):
        run(name)


if __name__ == "__main__":
    main()
