"""v8 gates (proposal §23). usage: pipeline.py gates-v8

v7 showed a simple parent-teacher average beats the reconciled index. Two questions remain. Does how much the
informants disagree carry signal beyond their average? Does the evidence gate add value on a simple score?
Everything is built on one cohort and tested on the other. A win or loss is a paired difference beyond 2 x SE."""
import json

import numpy as np

from concord import engine as E1
from concord import engine_v4 as V4
from concord import gates_v4 as G4
from concord import gates_v5 as G5
from concord import gates_v6 as G6
from concord import gates_v7 as G7
from concord.gates import logit
from concord.gates_v2 import COHORTS, complete, load
from concord.paths import OUT

SEED = 20261110
N_BOOT = 1000
ANCHORS = G7.ANCHORS
RULE_OUT_PCT, REFER_PCT = 50, 95   # simple tiers, set on the source cohort's training children


def composites(m, frame):
    return V4.setting_composites(m, m.normalise(frame))


def simple_tiers(cp, ct, lo, hi, evidence):
    """The same logic as gate_v4, with the average's percentile standing in for the referral probability."""
    avg = (cp + ct) / 2
    dec = np.full(len(avg), "indeterminate", dtype=object)
    if not evidence:
        dec[avg >= hi] = "refer"
        dec[avg <= lo] = "rule_out"
        return dec
    both = (cp >= V4.Z_ELEVATED) & (ct >= V4.Z_ELEVATED)
    high = (cp >= V4.Z_HIGH) | (ct >= V4.Z_HIGH)
    other_low = np.minimum(cp, ct) < V4.Z_ELEVATED
    dec[((avg >= hi) & ~both) | (high & other_low)] = "review"
    dec[(avg >= hi) & both] = "refer"
    dec[(avg <= lo) & ~high] = "rule_out"
    return dec


def fit_scores(cp, ct, y):
    """Logistic coefficients on [1, average] and on [1, average, |gap|]."""
    keep = ~np.isnan(y) & ~np.isnan(cp) & ~np.isnan(ct)
    avg, gap = ((cp + ct) / 2)[keep], np.abs(cp - ct)[keep]
    n = keep.sum()
    b1 = logit(np.column_stack([np.ones(n), avg]), y[keep])[0]
    b2 = logit(np.column_stack([np.ones(n), avg, gap]), y[keep])[0]
    return b1, b2


def positive_share_in(mask, y):
    pos = y == 1
    return (mask & pos).sum() / pos.sum() if pos.sum() else np.nan


def direction(src, tgt, frames, models, n_boot, rng):
    m = models[src]
    sdf, tdf = frames[src], frames[tgt]
    ev = G7.evaluation_set(tgt, tdf)
    cl = G4.schools(ev)[0]
    A = G5.anchors(tgt, ev, tdf[tdf.split == "train"], G4.models(tgt)[1])
    frame = G6.common_raw(tgt, ev)[0]
    cp, ct = composites(m, frame)
    tr = sdf[(sdf.split == "train") & complete(sdf, COHORTS[src]["scales"](2))].reset_index(drop=True)
    Atr = G5.anchors(src, tr, sdf[sdf.split == "train"], G4.models(src)[1])
    cps, cts = composites(m, G6.common_raw(src, tr)[0])
    avg_s = (cps + cts) / 2
    lo, hi = float(np.nanpercentile(avg_s, RULE_OUT_PCT)), float(np.nanpercentile(avg_s, REFER_PCT))
    plain, gated = simple_tiers(cp, ct, lo, hi, False), simple_tiers(cp, ct, lo, hi, True)
    model_gate = V4.assess_v4(m, m.normalise(frame))["decision"]
    out = {"train": src, "test": tgt, "n": int(len(ev)), "cuts": {"rule_out": lo, "refer": hi},
           "shares_plain": {k: float(np.mean(plain == k)) for k in np.unique(plain)},
           "shares_gated": {k: float(np.mean(gated == k)) for k in np.unique(gated)},
           "share_rule_out_model_gate": float(np.mean(model_gate == "rule_out")), "share_refer_model_gate": float(np.mean(model_gate == "refer")), "anchors": {}}
    avg, gap = (cp + ct) / 2, np.abs(cp - ct)
    moved_ro, kept_ro = (plain == "rule_out") & (gated == "review"), (plain == "rule_out") & (gated == "rule_out")
    moved_ref, kept_ref = (plain == "refer") & (gated == "review"), (plain == "refer") & (gated == "refer")
    for k in ANCHORS:
        y = A[k]
        b1, b2 = fit_scores(cps, cts, Atr[k])
        s1 = b1[0] + b1[1] * avg
        s2 = b2[0] + b2[1] * avg + b2[2] * gap
        z = {"gap_coefficient_on_source": float(b2[2]), "signal": G7.compare(s2, s1, y, cl, "auc", rng, n_boot)}
        known = ~np.isnan(y)
        z["auc_average"], z["auc_average_plus_gap"] = G7.auc(s1[known], y[known]), G7.auc(s2[known], y[known])
        arm_ro = G4.boot_summary(G4.risk_ratio(moved_ro, kept_ro, y), cl, rng, n_boot)
        arm_ref = G4.boot_summary(G4.risk_ratio(moved_ref, kept_ref, y), cl, rng, n_boot)
        z.update({"moved_from_rule_out": {"n_with_anchor": int((moved_ro & known).sum()), "rate": G4.rate(moved_ro, y)}, "kept_rule_out_rate": G4.rate(kept_ro, y),
                  "arm_rule_out_boot": arm_ro, "arm_rule_out_win": bool(arm_ro["ci95"][0] is not None and arm_ro["ci95"][0] > 1),
                  "moved_from_refer": {"n_with_anchor": int((moved_ref & known).sum()), "rate": G4.rate(moved_ref, y)},
                  "kept_refer": {"n_with_anchor": int((kept_ref & known).sum()), "rate": G4.rate(kept_ref, y)},
                  "arm_refer_boot": arm_ref, "arm_refer_win": bool(arm_ref["ci95"][1] is not None and arm_ref["ci95"][1] < 1)})
        sg, mg = gated == "rule_out", model_gate == "rule_out"
        point = positive_share_in(sg, y) - positive_share_in(mg, y)
        se = G4.boot_summary(lambda i, sg=sg, mg=mg, y=y: positive_share_in(sg[i], y[i]) - positive_share_in(mg[i], y[i]), cl, rng, n_boot)["se"]
        z["later_high_in_rule_outs"] = {"simple_gate": float(positive_share_in(sg, y)), "model_gate": float(positive_share_in(mg, y)), "plain_tiers": float(positive_share_in(plain == "rule_out", y)),
                                        "diff_simple_minus_model": float(point), "se": se, "simple_worse": bool(se is not None and point > 2 * se)}
        z["refer_precision"] = {"simple_gate": G4.rate(gated == "refer", y), "plain_tiers": G4.rate(plain == "refer", y), "model_gate": G4.rate(model_gate == "refer", y)}
        out["anchors"][k] = z
    a = out["anchors"]
    out["Z1_wins"] = sum(a[k]["signal"]["win"] for k in ANCHORS)
    out["Z2_rule_out_wins"] = sum(a[k]["arm_rule_out_win"] for k in ANCHORS)
    out["Z2_refer_wins"] = sum(a[k]["arm_refer_win"] for k in ANCHORS)
    out["Z3_worse"] = sum(a[k]["later_high_in_rule_outs"]["simple_worse"] for k in ANCHORS)
    out["Z1"], out["Z2"], out["Z3"] = out["Z1_wins"] >= 3, out["Z2_rule_out_wins"] >= 3 and out["Z2_refer_wins"] >= 3, out["Z3_worse"] <= 1
    return out


def main(frames=None, n_boot=N_BOOT, out=None):
    out = out or OUT / "v8"
    rng = np.random.default_rng(SEED)
    frames = frames or {n: load(COHORTS[n]) for n in ("ecls2011", "ecls1998")}
    models = {n: G6.fit_on(n, df) for n, df in frames.items()}
    res = {"tag": "real microdata", "directions": {f"{a}_to_{b}": direction(a, b, frames, models, n_boot, rng)
                                                   for a, b in (("ecls2011", "ecls1998"), ("ecls1998", "ecls2011"))}}
    E1.save_json(out / "results.json", res)
    keys = ("Z1", "Z2", "Z3", "Z1_wins", "Z2_rule_out_wins", "Z2_refer_wins", "Z3_worse")
    summary = {k: {x: v[x] for x in keys} for k, v in res["directions"].items()}
    E1.save_json(out / "summary.json", summary)
    print(json.dumps(summary, indent=1))
    return res


if __name__ == "__main__":
    main()
