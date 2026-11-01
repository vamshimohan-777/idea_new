"""v5 gates on real microdata (proposal §20). usage: pipeline.py gates-v5

v4's anchor was a teacher rating, so it could not separate need from rater bias, and its two engines disagreed.
v5 tests the same gate against outcomes that do not come from a teacher, adds a four-year horizon, and tests one
pooled reference model in place of two. Every gate is run and reported."""
import json

import numpy as np
import pandas as pd

from concord import engine as E1
from concord import engine_v2 as V
from concord import engine_v4 as V4
from concord import gates_v4 as G4
from concord.engine import ABI_CONSTRUCTS, CONSTRUCTS, K, fit_normaliser, apply_normaliser, race5
from concord.gates_v2 import COHORTS, complete, load
from concord.paths import OUT

SEED = 20261107
N_BOOT = 1000
ACADEMIC = {"ecls2011": ("X4RSCALK5", "X4MSCALK5"), "ecls1998": ("C4R4RSCL", "C4R4MSCL")}
DISABILITY = {"ecls2011": (("X2DISABL",), ("X4DISABL", "X6DISABL", "X7DISABL", "X8DISABL", "X9DISABL")),
              "ecls1998": (("P1DISABL",), ("P4DISABL", "P5DISABL", "P6DISABL", "P7DISABL"))}
GRADE5 = {"ecls2011": (("X9TCHAPP", -1), ("X9TCHCON", -1), ("X9TCHEXT", 1)),
          "ecls1998": (("T6LEARN", -1), ("T6CONTRO", -1), ("T6EXTERN", 1))}
IEP = {"ecls1998": (("U2RIEP",), ("U4RIEP", "U5RIEP", "U6RIEP"))}
PRIMARY = ("parent", "academic")


def nonneg(s):
    return pd.to_numeric(s, errors="coerce").where(lambda x: x >= 0).to_numpy(float)


def extreme_on_train(train_vals, vals, top=True):
    """1 if in the training set's top (or bottom) decile of this measure, 0 if not, NaN if missing."""
    cut = np.nanpercentile(train_vals, 90 if top else 10)
    hit = vals >= cut if top else vals <= cut
    return np.where(np.isnan(vals), np.nan, hit.astype(float))


def composite(df, cols, train):
    """Mean rank-normal score of the columns, oriented so higher means more difficulty. All must be present."""
    parts, tparts = [], []
    for c, sign in cols:
        nm = fit_normaliser(sign * nonneg(train[c]))
        parts.append(apply_normaliser(nm, sign * nonneg(df[c])))
        tparts.append(apply_normaliser(nm, sign * nonneg(train[c])))
    return np.mean(parts, axis=0), np.mean(tparts, axis=0)


def later_flag(df, baseline, later):
    """1 if any later wave says yes, 0 if at least one says no and none yes. Children already flagged are excluded."""
    yes = np.column_stack([pd.to_numeric(df[c], errors="coerce") == 1 for c in later]).any(axis=1)
    no = np.column_stack([pd.to_numeric(df[c], errors="coerce") == 2 for c in later]).any(axis=1)
    y = np.where(yes, 1.0, np.where(no, 0.0, np.nan))
    base = np.column_stack([pd.to_numeric(df[c], errors="coerce") == 1 for c in baseline]).any(axis=1)
    return np.where(base, np.nan, y)


def anchors(name, ev, train, mp):
    Zp = mp.normalise(ev)
    keep = [j for j, s in enumerate(mp.scales) if s[1] == "P"]
    Zk = np.full_like(Zp, np.nan)
    Zk[:, keep] = Zp[:, keep]
    cp, _ = V4.setting_composites(mp, Zk)
    out = {"parent": np.where(np.isnan(cp), np.nan, (cp >= V4.Z_HIGH).astype(float)),
           "teacher": G4.next_year_teacher_high(mp, ev)}
    a, b = ACADEMIC[name]
    comp, tcomp = composite(ev, ((a, -1), (b, -1)), train)
    out["academic"] = extreme_on_train(tcomp, comp)
    out["disability"] = later_flag(ev, *DISABILITY[name])
    g5, tg5 = composite(ev, GRADE5[name], train)
    out["grade5_teacher"] = extreme_on_train(tg5, g5)
    if name in IEP:
        out["iep"] = later_flag(ev, *IEP[name])
    if name == "ecls2011":
        ef, tef = composite(ev, (("X4DCCSTOT", -1), ("X4NRWABL", -1)), train)
        out["direct_executive_function"] = extreme_on_train(tef, ef)
    return out


def group_keys(ev):
    return np.array([f"{s}|{r}" for s, r in zip(ev["X_CHSEX_R"].map({1: "M", 2: "F"}).fillna("U"), ev["X_RACETH_R"].map(race5))])


def state_table(d, y):
    pos = (y == 1)
    return {s: {"n": int((d == s).sum()), "n_with_anchor": int(((d == s) & ~np.isnan(y)).sum()), "anchor_rate": G4.rate(d == s, y),
                "share_of_positive": float(((d == s) & pos).sum() / pos.sum()) if pos.sum() else None} for s in sorted(set(d))}


def run_cohort(name, df, n_boot, rng):
    cfg = COHORTS[name]
    m, mp, _ = G4.models(name)
    pt = complete(df, cfg["scales"](2))
    ev = df[df.split.isin(["cal", "test"]) & pt].reset_index(drop=True)
    train = df[df.split == "train"]
    cl = G4.schools(ev)[0]
    Z = m.normalise(ev)
    a4 = V4.assess_v4(m, Z)
    d4 = a4["decision"].copy()
    d4[d4 == "collect_more"] = "indeterminate"
    d2 = V.decisions(a4["p"], V.settings_observed(m, Z))
    A = anchors(name, ev, train, mp)
    everyone = np.ones(len(ev), bool)
    res = {"cohort": name, "tag": "real microdata", "n": int(len(ev)), "anchors": {}}

    # ---- W1 and W2, on every anchor; only the primary anchors decide ----
    for k, y in A.items():
        ro, disc_ro, kept_ro = d4 == "rule_out", (d2 == "rule_out") & (d4 == "review"), (d2 == "rule_out") & (d4 == "rule_out")
        disc_ref, kept_ref = (d2 == "refer") & (d4 == "review"), (d2 == "refer") & (d4 == "refer")
        rr = G4.boot_summary(G4.risk_ratio(ro, everyone, y), cl, rng, n_boot)
        arm_ro = G4.boot_summary(G4.risk_ratio(disc_ro, kept_ro, y), cl, rng, n_boot)
        arm_ref = G4.boot_summary(G4.risk_ratio(disc_ref, kept_ref, y), cl, rng, n_boot)
        base = float(np.nanmean(y))
        res["anchors"][k] = {
            "base_rate": base, "n_with_anchor": int((~np.isnan(y)).sum()), "states": state_table(d4, y),
            "rule_out_rr": G4.rate(ro, y) / base, "rule_out_rr_boot": rr, "W1_pass": bool(rr["ci95"][1] is not None and rr["ci95"][1] < 0.75),
            "moved_from_rule_out": {"n_with_anchor": int((disc_ro & ~np.isnan(y)).sum()), "rate": G4.rate(disc_ro, y)},
            "kept_rule_out_rate": G4.rate(kept_ro, y), "arm_rule_out_boot": arm_ro,
            "moved_from_refer": {"n_with_anchor": int((disc_ref & ~np.isnan(y)).sum()), "rate": G4.rate(disc_ref, y)},
            "kept_refer": {"n_with_anchor": int((kept_ref & ~np.isnan(y)).sum()), "rate": G4.rate(kept_ref, y)}, "arm_refer_boot": arm_ref,
            "W2_pass_rule_out_arm": bool(arm_ro["ci95"][0] is not None and arm_ro["ci95"][0] > 1),
            "W2_pass_refer_arm": bool(arm_ref["ci95"][1] is not None and arm_ref["ci95"][1] < 1)}

    # ---- W3: does the subgroup gap in rule-outs survive when the outcome is not a teacher's? ----
    keys = group_keys(ev)
    w3 = {"groups": {}}
    groups = [g for g in sorted(set(keys)) if (keys == g).sum() >= 200]
    for g in groups:
        mk = keys == g
        w3["groups"][g] = {"n": int(mk.sum()), "rule_out_share": float(np.mean(d4[mk] == "rule_out")), "anchors": {}}
        for k, y in A.items():
            ro = mk & (d4 == "rule_out")
            w3["groups"][g]["anchors"][k] = {"n_rule_outs_with_anchor": int((ro & ~np.isnan(y)).sum()), "events": int((ro & (y == 1)).sum()),
                                             "rate_in_rule_outs": G4.rate(ro, y), "group_base_rate": G4.rate(mk, y)}
    w3["ranges"] = {}
    for k in A:
        r = [w3["groups"][g]["anchors"][k]["rate_in_rule_outs"] for g in groups]
        r = [x for x in r if x == x]
        w3["ranges"][k] = [min(r), max(r)] if r else None
    w3["pass"] = all(w3["ranges"][k] is not None and w3["ranges"][k][1] - w3["ranges"][k][0] <= 0.05 for k in PRIMARY)
    res["W3"] = w3
    res["W1_primary_pass"] = all(res["anchors"][k]["W1_pass"] for k in PRIMARY)
    res["W1_grade5_pass"] = res["anchors"]["grade5_teacher"]["W1_pass"]
    res["W2_primary_pass"] = all(res["anchors"][k]["W2_pass_rule_out_arm"] and res["anchors"][k]["W2_pass_refer_arm"] for k in PRIMARY)
    return res, A, ev


COMMON = [("P", c) for c in CONSTRUCTS] + [("T", c) for c in CONSTRUCTS]


def common_frame(name, df):
    """Each cohort's primary parent and teacher scales as rank-normal scores on its own training reference."""
    m = G4.models(name)[0]
    Z = m.normalise(df)
    idx = {(s[1], s[2]): j for j, s in enumerate(m.scales) if s[4] == "primary" and s[1] in "PT"}
    return pd.DataFrame({f"{i}_{c}": Z[:, idx[(i, c)]] for i, c in COMMON}, index=df.index)


def common_scales():
    return [(f"{i}_{c}", i, c, 1, "primary") for i, c in COMMON]


def fit_common(label, frames):
    return V.fit_model_v2(label, common_scales(), pd.concat(frames, ignore_index=True), style_lower=0.0)


def dominance(m):
    L, P0, w = m.Lambda(), np.linalg.inv(m.prior_cov()), m.abi_weights()
    prior = float(w @ m.prior_cov() @ w)
    inf = np.array([s[1] for s in m.scales])
    return {f"only_{s}": float(1 - V.abi_var(m, P0, L, w, inf == s) / prior) for s in "PT"}


def single_reference(frames, cohort_results, rngs):
    """W4: one pooled model, compared with each cohort's own engine read on the same ten scales."""
    train = {n: common_frame(n, df[df.split == "train"]) for n, df in frames.items()}
    pooled = fit_common("pooled", list(train.values()))
    only = {n: fit_common(f"only_{n}", [train[n]]) for n in frames}
    out = {"fit": pooled.fit_info, "dominance": dominance(pooled), "lam": pooled.lam.tolist(), "gam": pooled.gam.tolist(), "tau": pooled.tau(), "cohorts": {}}
    E1.save_json(OUT / "v5" / "model_pooled.json", pooled.to_json())
    ok = 0.30 <= out["dominance"]["only_P"] <= 0.70 and 0.30 <= out["dominance"]["only_T"] <= 0.70
    out["balance_pass"] = bool(ok)
    anchor_ok, agree_ok = True, True
    for n, (A, ev) in cohort_results.items():
        own = G4.models(n)[0]
        cf = common_frame(n, ev)
        Zc = cf[[s[0] for s in common_scales()]].to_numpy(float)
        Zo = np.full((len(ev), own.J), np.nan)
        for j, s in enumerate(own.scales):
            if s[4] == "primary" and s[1] in "PT":
                Zo[:, j] = cf[f"{s[1]}_{s[2]}"].to_numpy(float)
        norm_free = lambda mm: _decide(mm, Zc)
        dp, do = norm_free(pooled), _state(V4.assess_v4(own, Zo)["decision"])
        other = next(k for k in only if k != n)
        da, db = norm_free(only[n]), norm_free(only[other])
        row = {"same_decision_trained_on_this_vs_other_cohort": float(np.mean(da == db)), "same_decision_pooled_vs_own": float(np.mean(dp == do)),
               "shares_pooled": {k: float(np.mean(dp == k)) for k in np.unique(dp)}, "shares_own": {k: float(np.mean(do == k)) for k in np.unique(do)}, "anchors": {}}
        for k in ("teacher", "parent"):
            y = A[k]
            pos = y == 1
            tab = {lab: {"share_of_positive_in_rule_outs": float(((d == "rule_out") & pos).sum() / pos.sum()), "refer_precision": G4.rate(d == "refer", y),
                         "n_refer_with_anchor": int(((d == "refer") & ~np.isnan(y)).sum())} for lab, d in (("pooled", dp), ("own", do))}
            tab["pass"] = bool(tab["pooled"]["share_of_positive_in_rule_outs"] <= tab["own"]["share_of_positive_in_rule_outs"] + 0.02
                               and tab["pooled"]["refer_precision"] >= tab["own"]["refer_precision"] - 0.05)
            anchor_ok &= tab["pass"]
            row["anchors"][k] = tab
        agree_ok &= row["same_decision_trained_on_this_vs_other_cohort"] >= 0.85
        out["cohorts"][n] = row
    out["anchor_pass"], out["transport_pass"] = bool(anchor_ok), bool(agree_ok)
    out["pass"] = bool(ok and anchor_ok and agree_ok)
    return out


def _state(d):
    d = d.copy()
    d[d == "collect_more"] = "indeterminate"
    return d


def _decide(mm, Zc):
    # the common frame is already rank-normal, so the fitted model's posterior is applied to it directly
    return _state(V4.assess_v4(mm, Zc)["decision"])


def main(frames=None, n_boot=N_BOOT, out=None):
    out = out or OUT / "v5"
    rng = np.random.default_rng(SEED)
    frames = frames or {n: load(COHORTS[n]) for n in ("ecls2011", "ecls1998")}
    results, kept = {}, {}
    for n, df in frames.items():
        results[n], A, ev = run_cohort(n, df, n_boot, rng)
        kept[n] = (A, ev)
        E1.save_json(out / n / "results.json", results[n])
    w4 = single_reference(frames, kept, rng)
    E1.save_json(out / "W4_single_reference.json", w4)
    summary = {n: {"W1_primary": results[n]["W1_primary_pass"], "W1_grade5": results[n]["W1_grade5_pass"], "W2_primary": results[n]["W2_primary_pass"],
                   "W3": results[n]["W3"]["pass"]} for n in results}
    summary["W4"] = {"balance": w4["balance_pass"], "anchor": w4["anchor_pass"], "transport": w4["transport_pass"], "pass": w4["pass"]}
    E1.save_json(out / "summary.json", summary)
    print(json.dumps(summary, indent=1))
    return results, w4


if __name__ == "__main__":
    main()
