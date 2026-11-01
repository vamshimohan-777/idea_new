"""v3 gates (proposal §16). usage: pipeline.py gates-v3 <ecls2011|ecls1998>

Runs every gate and records pass/fail with the gate's role for the cohort (§16.3).
Only a technical failure (e.g. a fit that cannot converge) stops the run."""
import json
import sys

import numpy as np
from scipy.stats import binom, norm

from concord import engine as E1
from concord import engine_v2 as V
from concord.engine import ABI_CONSTRUCTS, CONSTRUCTS, Calibrator
from concord.gates import auc, logit, ols
from concord.gates_v2 import COHORTS, D1_OUTCOME, birth_window, complete, load, stats
from concord.paths import OUT

ROLES = {"ecls2011": {"G2": "reported (v1 computed a different G2 on these children)", "G3": "confirmatory",
                      "G4": "confirmatory", "G5": "confirmatory"},
         "ecls1998": {"G2": "confirmed in run 2", "G3": "post hoc (criterion chosen after seeing it)",
                      "G4": "confirmatory", "G5": "confirmatory"}}


def year_codes_for(name):
    if name != "ecls1998":
        return {1: 2003, 2: 2005}
    return {}


def run(name):
    cfg = COHORTS[name]
    out = OUT / "v3" / name
    out.mkdir(parents=True, exist_ok=True)
    df = load(cfg)
    rng = np.random.default_rng(cfg["seed"])
    res, summary = {}, {}

    def record(g, result, passed):
        result["pass"] = bool(passed)
        result["role"] = ROLES[name].get(g, "")
        res[g] = result
        summary[g] = {"pass": bool(passed), "role": result["role"]}
        E1.save_json(out / f"{g}.json", result)
        print(f"\n== v3 {name} {g} [{result['role']}]: {'PASS' if passed else 'FAIL'} ==")
        print(json.dumps(result, indent=1, default=float))

    # ---- G1 ----
    counts = {w: int(complete(df, cfg["scales"](w)).sum()) for w in cfg["parent_waves"]}
    ws = max(counts, key=lambda w: (counts[w], -w))
    wp = next(w for w in cfg["teacher_waves"] if w > ws and complete(df, cfg["scales"](w), ("T",)).sum() > 0)
    S_star, S_plus = cfg["scales"](ws), cfg["scales"](wp)
    pt = complete(df, S_star)
    yc = year_codes_for(name)
    win = birth_window(df, cfg["entry_year"], yc)
    g1 = {"complete_parent_teacher_by_wave": counts, "w_star": ws, "w_plus": wp,
          "teacher_complete_w_plus_given_w_star": int(complete(df, S_plus, ("T",))[pt].sum()),
          "first_time_k_in_window_complete": int(((df.X1FIRKDG == 1).to_numpy() & win & pt.to_numpy()).sum())}
    record("G1", g1, counts[ws] >= 5000 and g1["teacher_complete_w_plus_given_w_star"] > 0)

    # ---- fit and calibrate ----
    train = df[df.split == "train"]
    m = V.fit_model_v2(f"{name}_w{ws}", S_star, train)
    mp = V.fit_model_v2(f"{name}_w{wp}", S_plus, train)
    E1.save_json(out / "model_w_star.json", m.to_json())
    E1.save_json(out / "model_w_plus.json", mp.to_json())
    fit = {"fit_w_star": m.fit_info, "fit_w_plus": mp.fit_info,
           "consensus_loadings": {sc[0]: float(l) for sc, l in zip(m.scales, m.lam)},
           "informant_loadings": {sc[0]: float(g) for sc, g in zip(m.scales, m.gam)},
           "uniqueness": {sc[0]: float(p) for sc, p in zip(m.scales, np.diag(m.Psi))},
           "Phi": m.Phi.round(3).tolist(), "tau": m.tau()}
    record("S3_fit", fit, m.fit_info["converged"] and mp.fit_info["converged"])
    if not (m.fit_info["converged"] and mp.fit_info["converged"]):
        sys.exit(f"technical failure: v2 fit did not converge for {name}")
    cal, test = df[(df.split == "cal") & pt], df[(df.split == "test") & pt]
    sc, st = stats(m, cal), stats(m, test)
    cstats = {"E": sc["E"], "shift2": sc["shift"] ** 2}
    cstats.update({f"d_{c}": sc["dstd"][:, k] ** 2 for k, c in enumerate(CONSTRUCTS)})
    calib = Calibrator(sc["groups"], cstats)
    E1.save_json(out / "calibrator.json", calib.to_json())

    # ---- G2-v2 ----
    tcols = [j for j, s in enumerate(m.scales) if s[1] == "T"]
    full_ref = st["p"] >= 0.5
    Zp = st["Z"].copy()
    Zp[:, tcols] = np.nan
    e2, i2, c2, _ = V.posterior(m, Zp)
    p2, _, _ = V.refer_prob(m, e2, i2, c2)
    dec = V.decisions(p2, V.settings_observed(m, Zp))
    conf = dec != "collect_more"
    xhat = e2 @ m.Lambda()[tcols].T
    g2 = {"n_test": int(len(test)), "n_full_refer": int(full_ref.sum()),
          "G2a_confident_ruleout_among_full_refer": float(np.mean(dec[full_ref] == "rule_out")),
          "G2b_agreement_among_confident": float(np.mean((dec[conf] == "refer") == full_ref[conf])),
          "confident_fraction_descriptive": float(np.mean(conf)),
          "parent_only_decisions": {k: int(v) for k, v in zip(*np.unique(dec, return_counts=True))},
          "D2_extension_corr": {m.scales[j][0]: float(np.corrcoef(xhat[:, i], st["Z"][:, j])[0, 1])
                                for i, j in enumerate(tcols)}}
    record("G2", g2, g2["G2a_confident_ruleout_among_full_refer"] <= 0.10
           and g2["G2b_agreement_among_confident"] >= 0.90)

    # ---- G3 corrected ----
    both = df[df.split.isin(["cal", "test"]) & pt]
    s3 = stats(m, both)
    sel = (both.X1FIRKDG == 1).to_numpy() & birth_window(both, cfg["entry_year"], yc)
    Rm = ((both.X_DOBMM_R.to_numpy() - 9) % 12)[sel]
    male = (both.X_CHSEX_R.to_numpy() == 1)[sel].astype(float)
    abi_k = [CONSTRUCTS.index(c) for c in ABI_CONSTRUCTS]
    zs = lambda v: (v - v.mean()) / v.std()
    ytp, ycn = zs(np.nanmean(s3["draw"][sel][:, abi_k], axis=1)), zs(s3["mean"][sel])
    X = np.column_stack([np.ones(len(Rm)), Rm, male])
    b_tp, se_tp = ols(X, ytp)
    b_c, _ = ols(X, ycn)
    diffs = []
    for _ in range(1000):
        i = rng.integers(0, len(Rm), len(Rm))
        diffs.append(ols(X[i], ytp[i])[0][1] - ols(X[i], ycn[i])[0][1])
    decomp = {"shift_slope": float(ols(X, zs(s3["shift"][sel]))[0][1])}
    for k, c in enumerate(CONSTRUCTS):
        decomp[f"construct_specific_slope_{c}"] = float(ols(X, zs(s3["dstd"][sel][:, k]))[0][1])
    p_one = float(norm.sf(b_tp[1] / se_tp[1]))
    g3 = {"n": int(sel.sum()), "beta_TP_per_month": float(b_tp[1]), "se_TP": float(se_tp[1]),
          "one_sided_p_TP": p_one, "youngest_minus_oldest_TP_sd": float(11 * b_tp[1]),
          "descriptive": {"beta_C_per_month": float(b_c[1]), "diff_TP_minus_C": float(b_tp[1] - b_c[1]),
                          "diff_CI95": [float(x) for x in np.percentile(diffs, [2.5, 97.5])],
                          "decomposition": decomp}}
    record("G3", g3, b_tp[1] > 0 and p_one < 0.01)

    # ---- G4 amended ----
    full_label = np.where(st["p"] >= 0.5, "refer", "rule_out")
    full_conf = (st["p"] >= V.P_REFER) | (st["p"] <= V.P_RULEOUT)
    full_conf_label = np.where(st["p"] >= V.P_REFER, "refer", "rule_out")
    runs, g4 = {}, {"n_test": int(len(test)), "full_data_confident_fraction": float(full_conf.mean())}
    for pol in ("concord", "parent_first", "teacher_first"):
        r = V.simulate_policy(m, st["Z"], pol)
        runs[pol] = r
        hit = r["confident"] & (r["final"] == full_conf_label) & (r["used"] <= 0.5 * r["n_avail"])
        g4[pol] = {"mean_queries": float(r["used"].mean()), "agreement": float((r["final"] == full_label).mean()),
                   "confident_fraction": float(r["confident"].mean()),
                   "G4a_fraction_among_full_confident": float(hit[full_conf].mean())}
    best = min(("parent_first", "teacher_first"), key=lambda k: g4[k]["mean_queries"])
    d = runs["concord"]["used"] - runs[best]["used"]
    boot = [d[rng.integers(0, len(d), len(d))].mean() for _ in range(1000)]
    lo, hi = np.percentile(boot, [2.5, 97.5])
    g4.update({"best_fixed_order": best, "mean_diff_concord_minus_best": float(d.mean()),
               "diff_CI95": [float(lo), float(hi)],
               "concord_order_all_available": [m.scales[j][0] for j in V.query_order(m, np.ones(m.J, bool), "concord")]})
    g4a = g4["concord"]["G4a_fraction_among_full_confident"] >= 0.85
    g4b = hi < 0 and g4["concord"]["agreement"] >= g4[best]["agreement"] - 0.01
    g4["G4a_pass"], g4["G4b_pass"] = bool(g4a), bool(g4b)
    record("G4", g4, g4a and g4b)

    # ---- G5 ----
    tplus = complete(df, S_plus, ("T",))
    s5df = df[df.split.isin(["cal", "test"]) & pt & tplus]
    s5 = stats(m, s5df)
    flag = calib.pvalue(s5["groups"], "E", s5["E"]) < 0.10
    e5, i5, c5, _ = V.posterior(mp, mp.normalise(s5df))
    p5, _, _ = V.refer_prob(mp, e5, i5, c5)
    flip = ((s5["p"] >= 0.5) != (p5 >= 0.5)).astype(float)
    dist = np.abs(s5["mean"] - m.tau()) / s5["sd"]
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
            groups.append({"group": key, "n": n, "flag_rate": rate, "interval99": [lb, ub],
                           "ok": bool(lb <= rate <= ub)})
    p_shift = calib.pvalue(st["groups"], "shift2", st["shift"] ** 2)
    fe, fs = pt_test < 0.10, p_shift < 0.10
    g5 = {"n": int(len(s5df)), "flip_rate": float(flip.mean()), "flag_rate": float(flag.mean()),
          "flip_rate_flagged": float(flip[flag].mean()), "flip_rate_unflagged": float(flip[~flag].mean()),
          "OR_flag_adjusted": orr, "OR_CI95": ci, "G5b_groups": groups,
          "G5a_pass": bool(orr >= 1.5 and ci[0] > 1), "G5b_pass": bool(all(g["ok"] for g in groups)),
          "D2_patterns_test": {"consistent": float(np.mean(~fe & ~fs)), "informant_wide_shift": float(np.mean(~fe & fs)),
                               "construct_specific": float(np.mean(fe & ~fs)), "both": float(np.mean(fe & fs))}}
    record("G5", g5, g5["G5a_pass"] and g5["G5b_pass"])

    # ---- D1 (descriptive) ----
    col, desc = D1_OUTCOME[name]
    sub = df[df.split.isin(["cal", "test"]) & pt]
    y = np.where(sub[col] == 1, 1.0, np.where(sub[col].isin([2, -1]), 0.0, np.nan))
    keep = ~np.isnan(y)
    Z = m.normalise(sub)
    d1 = {"outcome": f"{col}: {desc}", "n": int(keep.sum()), "n_positive": int(np.nansum(y))}
    for label, drop in (("parent_only", ("T", "D")), ("teacher_only", ("P", "D")), ("concord_all", ())):
        Zs = Z.copy()
        Zs[:, [j for j, s in enumerate(m.scales) if s[1] in drop]] = np.nan
        e, i_, c_, _ = V.posterior(m, Zs)
        _, mean, _ = V.refer_prob(m, e, i_, c_)
        s, yy = mean[keep], y[keep]
        boots = [auc(s[i], yy[i]) for i in (rng.integers(0, len(s), len(s)) for _ in range(1000))]
        d1[label] = {"auc": auc(s, yy), "ci95": [float(np.percentile(boots, 2.5)), float(np.percentile(boots, 97.5))]}
    record("D1", d1, True)
    E1.save_json(out / "summary.json", summary)
    print(f"\nv3 {name} summary: {json.dumps(summary)}")


def main():
    run(sys.argv[2] if len(sys.argv) > 2 else "ecls2011")


if __name__ == "__main__":
    main()
