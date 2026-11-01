"""v4 gates on real microdata (proposal §19.3). usage: pipeline.py gates-v4 [ecls2011|ecls1998]

Parameters are the frozen v3 fits, never refitted for a decision. Inference resamples schools, not children.
Every gate is run and reported; a failure is a finding, not a reason to stop (§16.2)."""
import json
import sys

import numpy as np
import pandas as pd
from scipy.stats import norm

from concord import engine as E1
from concord import engine_v2 as V
from concord import engine_v4 as V4
from concord.engine import ABI_CONSTRUCTS, CONSTRUCTS, race5
from concord.gates import ols
from concord.gates_v2 import COHORTS, birth_window, complete, load, stats
from concord.paths import OUT

SEED = 20261105
N_BOOT = 1000
SCHOOL_COLS = ("S2_ID", "S1_ID")
WEIGHT_COLS = ("W2P0", "C2PW0")
YEAR_CODES = {"ecls2011": {1: 2003, 2: 2005}, "ecls1998": {}}
MED = {"ecls2011": "P4MEDHD", "ecls1998": "P6TKRTLN"}
WAVE_2, WAVE_1, WAVE_4 = 2, 1, 4


def models(name):
    j = lambda *p: V.Model2.from_json(json.loads(OUT.joinpath(*p).read_text()))
    return j("v3", name, "model_w_star.json"), j("v3", name, "model_w_plus.json"), j("v31", name, "model_w1.json")


def schools(df):
    for c in SCHOOL_COLS:
        if c in df:
            s = df[c].astype(str).str.strip()
            bad = s.isin(["", "nan", "None"]) | s.str.startswith("-")
            return s.where(~bad, "child:" + df["CHILDID"].astype(str)).to_numpy(), c
    return ("child:" + df["CHILDID"].astype(str)).to_numpy(), None


def boot_indices(cluster, rng, n_boot=N_BOOT):
    keys, inv = np.unique(cluster, return_inverse=True)
    members = [np.where(inv.ravel() == k)[0] for k in range(len(keys))]
    for _ in range(n_boot):
        yield np.concatenate([members[k] for k in rng.integers(0, len(keys), len(keys))])


def boot_summary(fn, cluster, rng, n_boot=N_BOOT):
    vals = np.array([fn(i) for i in boot_indices(cluster, rng, n_boot)], dtype=float)
    vals = vals[~np.isnan(vals)]
    if not len(vals):
        return {"se": None, "ci95": [None, None]}
    return {"se": float(vals.std()), "ci95": [float(x) for x in np.percentile(vals, [2.5, 97.5])]}


def rate(mask, y):
    return float(np.nanmean(y[mask])) if mask.sum() else float("nan")


def risk_ratio(a, b, y):
    def fn(i):
        ra, rb = np.nanmean(y[i][a[i]]) if a[i].any() else np.nan, np.nanmean(y[i][b[i]]) if b[i].any() else np.nan
        return ra / rb if rb and rb > 0 else np.nan
    return fn


def next_year_teacher_high(mp, sub):
    """The anchor: a later teacher, a year on, rates the child in their own top decile. It feeds no v4 decision."""
    Zp = mp.normalise(sub)
    keep = [j for j, s in enumerate(mp.scales) if s[1] == "T"]
    Zt = np.full_like(Zp, np.nan)
    Zt[:, keep] = Zp[:, keep]
    _, ct = V4.setting_composites(mp, Zt)
    y = np.where(np.isnan(ct), np.nan, (ct >= V4.Z_HIGH).astype(float))
    for a, b in (("T2_ID", "T4_ID"),):
        if a in sub and b in sub:
            ia, ib = sub[a].astype(str).str.strip(), sub[b].astype(str).str.strip()
            known = ~(ia.isin(["", "nan", "None"]) | ia.str.startswith("-"))  # 2011 suppresses teacher IDs as -2
            same = ((ia == ib) & known).to_numpy()
            y = np.where(same, np.nan, y)  # the same teacher two years running is not an independent report
    return y


def med_outcome(name, sub):
    col = MED[name]
    if col not in sub:
        return np.full(len(sub), np.nan)
    return np.where(sub[col] == 1, 1.0, np.where(sub[col].isin([2, -1]), 0.0, np.nan))


def run(name, df, out, n_boot=N_BOOT):
    out.mkdir(parents=True, exist_ok=True)
    rng = np.random.default_rng(SEED + (0 if name == "ecls2011" else 1))
    cfg = COHORTS[name]
    m, mp, m1 = models(name)
    S2, S4, S1 = cfg["scales"](WAVE_2), cfg["scales"](WAVE_4), cfg["scales"](WAVE_1)
    pt = complete(df, S2)
    res = {"cohort": name, "tag": "real microdata", "n_children": int(len(df))}
    ev = df[df.split.isin(["cal", "test"]) & pt].reset_index(drop=True)
    cl, school_col = schools(ev)
    res["cluster_column"] = school_col
    Z = m.normalise(ev)
    y_t, y_med = next_year_teacher_high(mp, ev), med_outcome(name, ev)
    a4 = V4.assess_v4(m, Z)
    d2 = V.decisions(a4["p"], V.settings_observed(m, Z))
    d4 = a4["decision"].copy()
    d4[d4 == "collect_more"] = "indeterminate"
    tcols = [j for j, s in enumerate(m.scales) if s[1] == "T"]
    Zpo = Z.copy()
    Zpo[:, tcols] = np.nan
    po = V4.assess_v4(m, Zpo)["decision"]
    ppo, _, _ = V.refer_prob(m, *_post3(m, Zpo))
    po_v2 = V.decisions(ppo, V.settings_observed(m, Zpo))

    # ---- V1: are rule-outs safe against an outcome the model did not produce? ----
    base = float(np.nanmean(y_t))
    v1 = {"anchor": "later teacher, top decile; same-teacher pairs excluded", "base_rate": base, "groups": {}}
    everyone = np.ones(len(ev), bool)
    for label, mask in (("v2_parent_only_rule_out", po_v2 == "rule_out"), ("v4_parent_only_rule_out", po == "rule_out"),
                        ("v2_full_rule_out", d2 == "rule_out"), ("v4_full_rule_out", d4 == "rule_out")):
        v1["groups"][label] = {"n": int(mask.sum()), "share": float(mask.mean()), "event_rate": rate(mask, y_t),
                               "med_rate": rate(mask, y_med), "n_with_anchor": int((mask & ~np.isnan(y_t)).sum()),
                               "risk_ratio_vs_all": rate(mask, y_t) / base if base else None,
                               "rr_boot": boot_summary(risk_ratio(mask, everyone, y_t), cl, rng, n_boot)}
    upper = v1["groups"]["v4_parent_only_rule_out"]["rr_boot"]["ci95"][1]
    v1["pass"] = bool(upper is not None and upper < 0.75)
    res["V1"] = v1

    # ---- V2: does the new gate move the right children? ----
    disc_ro = (d2 == "rule_out") & (d4 == "review")
    kept_ro = (d2 == "rule_out") & (d4 == "rule_out")
    disc_ref = (d2 == "refer") & (d4 == "review")
    kept_ref = (d2 == "refer") & (d4 == "refer")
    a = boot_summary(risk_ratio(disc_ro, kept_ro, y_t), cl, rng, n_boot)
    b = boot_summary(risk_ratio(disc_ref, kept_ref, y_t), cl, rng, n_boot)
    v2 = {"v2_rule_out_moved_to_review": {"n": int(disc_ro.sum()), "event_rate": rate(disc_ro, y_t)},
          "v2_rule_out_kept": {"n": int(kept_ro.sum()), "event_rate": rate(kept_ro, y_t)},
          "rr_moved_vs_kept_rule_out": rate(disc_ro, y_t) / rate(kept_ro, y_t) if rate(kept_ro, y_t) else None,
          "rr_moved_vs_kept_rule_out_boot": a,
          "v2_refer_moved_to_review": {"n": int(disc_ref.sum()), "event_rate": rate(disc_ref, y_t)},
          "v2_refer_kept": {"n": int(kept_ref.sum()), "event_rate": rate(kept_ref, y_t)},
          "rr_moved_vs_kept_refer": rate(disc_ref, y_t) / rate(kept_ref, y_t) if rate(kept_ref, y_t) else None,
          "rr_moved_vs_kept_refer_boot": b,
          "shares_v2": {k: float(np.mean(d2 == k)) for k in np.unique(d2)},
          "shares_v4": {k: float(np.mean(d4 == k)) for k in np.unique(d4)}}
    v2["pass_rule_out_arm"] = bool(a["ci95"][0] is not None and a["ci95"][0] > 1)
    v2["pass_refer_arm"] = bool(b["ci95"][1] is not None and b["ci95"][1] < 1)
    v2["pass"] = v2["pass_rule_out_arm"] and v2["pass_refer_arm"]
    res["V2"] = v2

    # ---- V3: controller. The better block is chosen on calibration and tested on test. ----
    cal, tst = ev.split.to_numpy() == "cal", ev.split.to_numpy() == "test"
    block = {k: V4.simulate_v4(m, Z[cal], k)["used"].mean() for k in ("parent_first", "teacher_first")}
    best = min(block, key=block.get)
    Zt = Z[tst]
    runs = {k: V4.simulate_v4(m, Zt, k) for k in ("concord", best)}
    runs["voi"] = V4.simulate_v4(m, Zt, "voi")
    runs["voi_switch_2"] = V4.simulate_v4(m, Zt, "voi", switch_cost=2.0)
    yt, clt = y_t[tst], cl[tst]
    v3 = {"better_block_from_calibration": best, "policies": {}, "comparisons": {}}
    for k, r in runs.items():
        v3["policies"][k] = {"mean_queries": float(r["used"].mean()), "mean_contacts": float(r["rounds"].mean()),
                             "share_rule_out": float(np.mean(r["final"] == "rule_out")),
                             "event_rate_in_rule_outs": rate(r["final"] == "rule_out", yt)}
    for k in ("concord", "voi", "voi_switch_2"):
        dq, dc = (runs[k]["used"] - runs[best]["used"]).astype(float), (runs[k]["rounds"] - runs[best]["rounds"]).astype(float)
        fq = lambda i, d=dq: d[i].mean()
        fc = lambda i, d=dc: d[i].mean()
        sq, sc = boot_summary(fq, clt, rng, n_boot), boot_summary(fc, clt, rng, n_boot)
        win = bool(dq.mean() < 0 and abs(dq.mean()) > 2 * sq["se"]) if sq["se"] is not None else False
        delta_miss = v3["policies"][k]["event_rate_in_rule_outs"] - v3["policies"][best]["event_rate_in_rule_outs"]
        v3["comparisons"][k] = {"queries_diff": float(dq.mean()), "queries_se": sq["se"], "queries_win_beyond_2se": win,
                                "contacts_diff": float(dc.mean()), "contacts_se": sc["se"], "event_rate_in_rule_outs_diff": delta_miss,
                                "adopt": bool(win and dc.mean() <= 0.5 and delta_miss <= 0.01)}
    v3["pass"] = v3["comparisons"]["voi_switch_2"]["adopt"]
    res["V3"] = v3

    # ---- V5: relative age under school-clustered inference, with both looks corrected ----
    v5 = {"alpha_each_look": 0.005, "looks": {}}
    for label, mm, scs in (("spring_K", m, S2), ("fall_K", m1, S1)):
        both = df[df.split.isin(["cal", "test"]) & complete(df, scs)].reset_index(drop=True)
        s = stats(mm, both)
        sel = (both.X1FIRKDG == 1).to_numpy() & birth_window(both, cfg["entry_year"], YEAR_CODES[name])
        R = ((both.X_DOBMM_R.to_numpy() - 9) % 12)[sel]
        male = (both.X_CHSEX_R.to_numpy() == 1)[sel].astype(float)
        abi = [CONSTRUCTS.index(c) for c in ABI_CONSTRUCTS]
        y = np.nanmean(s["draw"][sel][:, abi], axis=1)
        y = (y - y.mean()) / y.std()
        X = np.column_stack([np.ones(len(R)), R, male])
        b_, se_ = ols(X, y)
        c5 = schools(both)[0][sel]
        bs = boot_summary(lambda i, X=X, y=y: ols(X[i], y[i])[0][1], c5, rng, n_boot)
        z = float(b_[1] / bs["se"]) if bs["se"] else float("nan")
        v5["looks"][label] = {"n": int(sel.sum()), "beta": float(b_[1]), "se_iid": float(se_[1]), "se_cluster": bs["se"],
                              "one_sided_p_cluster": float(norm.sf(z))}
    v5["pass"] = bool(min(x["one_sided_p_cluster"] for x in v5["looks"].values()) < v5["alpha_each_look"])
    res["V5"] = v5

    # ---- V6: decisions by subgroup; the conformal flag is equalised by construction, so it cannot show this ----
    race = ev["X_RACETH_R"].map(race5).to_numpy()
    sex = ev["X_CHSEX_R"].map({1: "M", 2: "F"}).fillna("U").to_numpy()
    gaps = np.nanmean(stats(m, ev)["draw"][:, [CONSTRUCTS.index(c) for c in ABI_CONSTRUCTS]], axis=1)
    groups = {}
    for key in sorted({f"{s}|{r}" for s, r in zip(sex, race)}):
        mk = np.array([f"{s}|{r}" == key for s, r in zip(sex, race)])
        if mk.sum() < 200:
            continue
        groups[key] = {"n": int(mk.sum()), "refer": float(np.mean(d4[mk] == "refer")), "rule_out": float(np.mean(d4[mk] == "rule_out")),
                       "review": float(np.mean(d4[mk] == "review")), "indeterminate": float(np.mean(d4[mk] == "indeterminate")),
                       "teacher_minus_parent_mean": float(np.nanmean(gaps[mk])),
                       "anchor_rate": rate(mk, y_t), "anchor_rate_in_rule_outs": rate(mk & (d4 == "rule_out"), y_t)}
    refer_rates = [g["refer"] for g in groups.values() if g["refer"] > 0]
    miss = [g["anchor_rate_in_rule_outs"] for g in groups.values() if g["anchor_rate_in_rule_outs"] == g["anchor_rate_in_rule_outs"]]
    v6 = {"groups": groups, "refer_rate_ratio_max_min": max(refer_rates) / min(refer_rates) if refer_rates else None,
          "anchor_in_rule_outs_range": [min(miss), max(miss)] if miss else None}
    v6["pass"] = bool(v6["refer_rate_ratio_max_min"] is not None and v6["refer_rate_ratio_max_min"] <= 2.0
                      and miss and max(miss) - min(miss) <= 0.05)
    res["V6"] = v6

    # ---- V7 (descriptive): who is lost to complete-case analysis, and does weighting move the shares? ----
    w = next((c for c in WEIGHT_COLS if c in ev), None)
    v7 = {"complete_case_share": float(pt.mean()), "weight_column": w}
    if w:
        wt = pd.to_numeric(ev[w], errors="coerce").fillna(0).to_numpy(float)
        v7["weighted_vs_unweighted"] = {k: {"unweighted": float(np.mean(d4 == k)),
                                            "weighted": float(wt[d4 == k].sum() / wt.sum()) if wt.sum() else None}
                                        for k in np.unique(d4)}
    allr = df["X_RACETH_R"].map(race5)
    v7["complete_case_share_by_race"] = {k: float(pt[allr == k].mean()) for k in sorted(allr.unique())}
    res["V7"] = v7

    # ---- V8 (descriptive): the loadings by group, and the 1998 style factor with its sign constrained ----
    train = df[df.split == "train"]
    v8 = {}
    t_race, t_sex = train["X_RACETH_R"].map(race5), train["X_CHSEX_R"]
    fits = {"M": train[t_sex == 1], "F": train[t_sex == 2], "WHITE": train[t_race == "WHITE"],
            "BLACK": train[t_race == "BLACK"], "HISP": train[t_race == "HISP"]}
    for k, sub in fits.items():
        if complete(sub, S2).sum() >= 500:
            fg = V.fit_model_v2(f"{name}_{k}", S2, sub)
            v8[k] = {"max_abs_lambda_diff": float(np.abs(fg.lam - m.lam).max()), "max_abs_gamma_diff": float(np.abs(fg.gam - m.gam).max()),
                     "n": fg.fit_info["n_complete"]}
    fc = V.fit_model_v2(f"{name}_nonneg", S2, train, style_lower=0.0)
    v8["nonneg_style"] = {"fit": {k: fc.fit_info[k] for k in ("cfi", "rmsea", "srmr")},
                          "tau": fc.tau(), "gam": fc.gam.tolist(), "lam": fc.lam.tolist()}
    res["V8"] = v8
    E1.save_json(out / "results.json", res)
    print(json.dumps({k: res[k].get("pass") for k in ("V1", "V2", "V3", "V5", "V6")}))
    return res, Z, ev


def _post3(m, Z):
    e, i, c, _ = V.posterior(m, Z)
    return e, i, c


def cross_engine(df_a, df_b, n_boot=N_BOOT):
    """V4: score each cohort's real children with both engines, on the scales they share."""
    a, b = models("ecls2011")[0], models("ecls1998")[0]
    pairs = V4.common_scale_map(a, b)
    out = {"tag": "real microdata"}
    for label, df, own, other, flip in (("2011_children", df_a, a, b, False), ("1998_children", df_b, b, a, True)):
        sub = df[df.split.isin(["cal", "test"]) & complete(df, COHORTS["ecls2011" if own is a else "ecls1998"]["scales"](WAVE_2))]
        Zo = own.normalise(sub)
        Zown, Zoth = np.full((len(sub), own.J), np.nan), np.full((len(sub), other.J), np.nan)
        for ia, ib, _ in pairs:
            io, ix = (ib, ia) if flip else (ia, ib)
            Zown[:, io], Zoth[:, ix] = Zo[:, io], Zo[:, io]
        pa, pb = V.refer_prob(own, *_post3(own, Zown))[0], V.refer_prob(other, *_post3(other, Zoth))[0]
        da, db = V.decisions(pa, V.settings_observed(own, Zown)), V.decisions(pb, V.settings_observed(other, Zoth))
        va, vb = V4.assess_v4(own, Zown)["decision"], V4.assess_v4(other, Zoth)["decision"]
        either = (da == "refer") | (db == "refer")
        out[label] = {"n": int(len(sub)), "corr_p": float(np.corrcoef(pa, pb)[0, 1]), "same_decision_v2": float(np.mean(da == db)),
                      "same_decision_v4": float(np.mean(va == vb)),
                      "referred_by_both_over_either_v2": float(((da == "refer") & (db == "refer")).sum() / either.sum()) if either.sum() else None}
    out["pass"] = bool(all(out[k]["same_decision_v4"] >= 0.85 for k in ("2011_children", "1998_children")))
    return out


def main():
    names = sys.argv[2:] or list(COHORTS)
    loaded = {}
    summary = {}
    for name in names:
        df = load(COHORTS[name])
        loaded[name] = df
        res, _, _ = run(name, df, OUT / "v4" / name)
        summary[name] = {k: res[k].get("pass") for k in ("V1", "V2", "V3", "V5", "V6")}
    if {"ecls2011", "ecls1998"} <= set(loaded):
        v4 = cross_engine(loaded["ecls2011"], loaded["ecls1998"])
        E1.save_json(OUT / "v4" / "V4_cross_engine.json", v4)
        summary["V4"] = v4["pass"]
    E1.save_json(OUT / "v4" / "summary.json", summary)
    print(json.dumps(summary, indent=1))


if __name__ == "__main__":
    main()
