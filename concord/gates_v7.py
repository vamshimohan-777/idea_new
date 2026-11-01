"""v7 benchmark (proposal §22). usage: pipeline.py gates-v7

Does the reconciled index beat simple ways of combining the same ratings? Every score is built on the source
cohort and tested on the other cohort. A win needs a paired, school-clustered difference above 2 x SE."""
import json

import numpy as np

from concord import engine as E1
from concord import engine_v4 as V4
from concord import gates_v4 as G4
from concord import gates_v5 as G5
from concord import gates_v6 as G6
from concord.gates import auc, logit
from concord.gates_v2 import COHORTS, complete, load
from concord.paths import OUT

SEED = 20261109
N_BOOT = 1000
ANCHORS = ("teacher", "parent", "academic", "grade5_teacher")
SIMPLE = ("mean_both", "and_rule", "or_rule", "parent_only", "teacher_only")


def rule_scores(a):
    cp, ct = a["cp"], a["ct"]
    return {"concord": a["mean"], "mean_both": (cp + ct) / 2, "and_rule": np.minimum(cp, ct), "or_rule": np.maximum(cp, ct),
            "parent_only": cp, "teacher_only": ct}


def fit_logistic(m, frame, y):
    Z = m.normalise(frame)
    keep = ~np.isnan(y) & ~np.isnan(Z).any(axis=1)
    b, _ = logit(np.column_stack([np.ones(keep.sum()), Z[keep]]), y[keep])
    return b


def capture_top_decile(s, y):
    """Share of anchor-positive children among the top 10% of scores."""
    cut = np.nanpercentile(s, 90)
    pos = y == 1
    return float(((s >= cut) & pos).sum() / pos.sum()) if pos.sum() else float("nan")


def evaluation_set(name, df):
    return df[df.split.isin(["cal", "test"]) & complete(df, COHORTS[name]["scales"](2))].reset_index(drop=True)


def compare(score, base, y, cl, metric, rng, n_boot):
    def fn(i):
        s, b, t = score[i], base[i], y[i]
        k = ~np.isnan(t)
        if metric == "auc":
            return auc(s[k], t[k]) - auc(b[k], t[k]) if 0 < t[k].sum() < k.sum() else np.nan
        return capture_top_decile(s, t) - capture_top_decile(b, t)
    k = ~np.isnan(y)
    point = auc(score[k], y[k]) - auc(base[k], y[k]) if metric == "auc" else capture_top_decile(score, y) - capture_top_decile(base, y)
    se = G4.boot_summary(fn, cl, rng, n_boot)["se"]
    return {"diff": float(point), "se": se, "win": bool(se is not None and point > 2 * se), "loss": bool(se is not None and point < -2 * se)}


def direction(src, tgt, frames, models, n_boot, rng):
    m = models[src]
    sdf, tdf = frames[src], frames[tgt]
    ev = evaluation_set(tgt, tdf)
    cl = G4.schools(ev)[0]
    A = G5.anchors(tgt, ev, tdf[tdf.split == "train"], G4.models(tgt)[1])
    frame = G6.common_raw(tgt, ev)[0]
    a = V4.assess_v4(m, m.normalise(frame))
    scores = rule_scores(a)
    # supervised baseline: learns the anchor itself on the source cohort's training children, using the same ten scales
    tr = sdf[(sdf.split == "train") & complete(sdf, COHORTS[src]["scales"](2))].reset_index(drop=True)
    Atr = G5.anchors(src, tr, sdf[sdf.split == "train"], G4.models(src)[1])
    Ftr = G6.common_raw(src, tr)[0]
    Zt = m.normalise(frame)
    out = {"train": src, "test": tgt, "n": int(len(ev)), "anchors": {}}
    for k in ANCHORS:
        y = A[k]
        b = fit_logistic(m, Ftr, Atr[k])
        sc = dict(scores, logistic=np.column_stack([np.ones(len(Zt)), Zt]) @ b)
        known = ~np.isnan(y)
        row = {"base_rate": float(np.nanmean(y)), "n": int(known.sum()),
               "auc": {n: auc(s[known], y[known]) for n, s in sc.items()},
               "capture_top_decile": {n: capture_top_decile(s, y) for n, s in sc.items()}, "vs": {}}
        for n in SIMPLE + ("logistic",):
            row["vs"][n] = {"auc": compare(sc["concord"], sc[n], y, cl, "auc", rng, n_boot),
                            "capture": compare(sc["concord"], sc[n], y, cl, "capture", rng, n_boot)}
        # descriptive: the gate's referrals against the same number of top scores on the simple average
        ref = a["decision"] == "refer"
        if ref.sum():
            cut = np.sort(sc["mean_both"])[-int(ref.sum())]
            row["refer_precision_gate"], row["refer_precision_same_n_mean_both"] = G4.rate(ref, y), G4.rate(sc["mean_both"] >= cut, y)
        out["anchors"][k] = row
    count = lambda n, metric, key="win": sum(out["anchors"][k]["vs"][n][metric][key] for k in ANCHORS)
    out["wins_auc_vs"] = {n: count(n, "auc") for n in SIMPLE + ("logistic",)}
    out["losses_auc_vs"] = {n: count(n, "auc", "loss") for n in SIMPLE + ("logistic",)}
    out["wins_capture_vs"] = {n: count(n, "capture") for n in ("mean_both", "and_rule", "or_rule")}
    out["Y1"] = out["wins_auc_vs"]["mean_both"] >= 3
    out["Y2"] = out["losses_auc_vs"]["logistic"] <= 1
    out["Y3"] = all(out["wins_capture_vs"][n] >= 3 for n in ("mean_both", "and_rule", "or_rule"))
    return out


def main(frames=None, n_boot=N_BOOT, out=None):
    out = out or OUT / "v7"
    rng = np.random.default_rng(SEED)
    frames = frames or {n: load(COHORTS[n]) for n in ("ecls2011", "ecls1998")}
    models = {n: G6.fit_on(n, df) for n, df in frames.items()}
    res = {"tag": "real microdata", "directions": {f"{a}_to_{b}": direction(a, b, frames, models, n_boot, rng)
                                                   for a, b in (("ecls2011", "ecls1998"), ("ecls1998", "ecls2011"))}}
    E1.save_json(out / "results.json", res)
    summary = {k: {x: v[x] for x in ("Y1", "Y2", "Y3", "wins_auc_vs", "losses_auc_vs", "wins_capture_vs")} for k, v in res["directions"].items()}
    E1.save_json(out / "summary.json", summary)
    print(json.dumps(summary, indent=1))
    return res


if __name__ == "__main__":
    main()
