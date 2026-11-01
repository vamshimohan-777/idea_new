"""v6 cross-cohort validation (proposal §21). usage: pipeline.py gates-v6

Train on one cohort's training set, including its raw-score reference, then apply the model unchanged to the
other cohort's children. Open data only. Each direction is tested. Every gate is run and reported."""
import json

import numpy as np
import pandas as pd

from concord import engine as E1
from concord import engine_v2 as V
from concord import engine_v4 as V4
from concord import gates_v4 as G4
from concord import gates_v5 as G5
from concord.engine import CONSTRUCTS
from concord.gates_v2 import COHORTS, complete, load
from concord.paths import OUT

SEED = 20261108
N_BOOT = 1000
ANCHORS = ("teacher", "parent", "academic", "grade5_teacher")
COMMON = [(i, c) for i in "PT" for c in CONSTRUCTS]


def common_raw(name, df):
    """The ten shared primary scales under common names, as raw scores, with their orientation."""
    m = G4.models(name)[0]
    idx = {(s[1], s[2]): s for s in m.scales if s[4] == "primary" and s[1] in "PT"}
    frame = pd.DataFrame({f"{i}_{c}": df[idx[(i, c)][0]].to_numpy(float) for i, c in COMMON}, index=df.index)
    return frame, [(f"{i}_{c}", i, c, idx[(i, c)][3], "primary") for i, c in COMMON]


def fit_on(name, df):
    frame, scales = common_raw(name, df[df.split == "train"])
    return V.fit_model_v2(f"trained_on_{name}", scales, frame, style_lower=0.0)


def decide(m, frame):
    a = V4.assess_v4(m, m.normalise(frame))
    d = a["decision"].copy()
    d[d == "collect_more"] = "indeterminate"
    return d, a


def direction(src, tgt, frames, models, n_boot, rng):
    df = frames[tgt]
    ev = df[df.split.isin(["cal", "test"]) & complete(df, COHORTS[tgt]["scales"](2))].reset_index(drop=True)
    cl = G4.schools(ev)[0]
    A = G5.anchors(tgt, ev, df[df.split == "train"], G4.models(tgt)[1])
    frame, _ = common_raw(tgt, ev)
    d, a = decide(models[src], frame)
    own, _ = decide(models[tgt], frame)
    everyone = np.ones(len(ev), bool)
    out = {"train": src, "test": tgt, "n": int(len(ev)), "shares": {k: float(np.mean(d == k)) for k in np.unique(d)},
           "share_parent_high": float(np.nanmean(a["cp"] >= V4.Z_HIGH)), "share_teacher_high": float(np.nanmean(a["ct"] >= V4.Z_HIGH)),
           "same_decision_as_model_trained_on_target": float(np.mean(d == own)), "anchors": {}}
    for k, y in A.items():
        ro, ref = d == "rule_out", d == "refer"
        base = float(np.nanmean(y))
        rr = G4.boot_summary(G4.risk_ratio(ro, everyone, y), cl, rng, n_boot)
        prec = G4.boot_summary(lambda i, y=y, ref=ref: np.nanmean(y[i][ref[i]]) if (ref[i] & ~np.isnan(y[i])).any() else np.nan, cl, rng, n_boot)
        out["anchors"][k] = {"base_rate": base, "states": G5.state_table(d, y), "rule_out_rr": G4.rate(ro, y) / base, "rule_out_rr_boot": rr,
                             "refer_precision": G4.rate(ref, y), "refer_precision_boot": prec, "n_refer_with_anchor": int((ref & ~np.isnan(y)).sum()),
                             "X1_pass": bool(rr["ci95"][1] is not None and rr["ci95"][1] < 0.75),
                             "X2_pass": bool(prec["ci95"][0] is not None and prec["ci95"][0] > 2 * base)}
    out["X1"] = all(out["anchors"][k]["X1_pass"] for k in ANCHORS)
    out["X2"] = all(out["anchors"][k]["X2_pass"] for k in ("teacher", "parent"))
    out["X3"] = bool(0.07 <= out["share_parent_high"] <= 0.13 and 0.07 <= out["share_teacher_high"] <= 0.13)
    out["X4"] = bool(out["same_decision_as_model_trained_on_target"] >= 0.85)
    keys = G5.group_keys(ev)
    out["groups"] = {g: {"n": int((keys == g).sum()), "refer": float(np.mean(d[keys == g] == "refer")), "rule_out": float(np.mean(d[keys == g] == "rule_out")),
                         "parent_rate_in_rule_outs": G4.rate((keys == g) & (d == "rule_out"), A["parent"]),
                         "academic_rate_in_rule_outs": G4.rate((keys == g) & (d == "rule_out"), A["academic"])}
                     for g in sorted(set(keys)) if (keys == g).sum() >= 200}
    return out


def main(frames=None, n_boot=N_BOOT, out=None):
    out = out or OUT / "v6"
    rng = np.random.default_rng(SEED)
    frames = frames or {n: load(COHORTS[n]) for n in ("ecls2011", "ecls1998")}
    models = {n: fit_on(n, df) for n, df in frames.items()}
    res = {"tag": "real microdata", "fits": {n: {k: m.fit_info[k] for k in ("cfi", "rmsea", "srmr", "converged")} for n, m in models.items()},
           "directions": {f"{a}_to_{b}": direction(a, b, frames, models, n_boot, rng) for a, b in (("ecls2011", "ecls1998"), ("ecls1998", "ecls2011"))}}
    for n, m in models.items():
        E1.save_json(out / f"model_{n}.json", m.to_json())
    E1.save_json(out / "results.json", res)
    summary = {k: {x: v[x] for x in ("X1", "X2", "X3", "X4")} for k, v in res["directions"].items()}
    E1.save_json(out / "summary.json", summary)
    print(json.dumps(summary, indent=1))
    return res


if __name__ == "__main__":
    main()
