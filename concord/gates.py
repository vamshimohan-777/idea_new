"""S3-S4: fit the engine, calibrate certificates, then run gates G2 -> G5 in frozen order (§7).
Stops at the first failing gate and writes outputs/gates/STOP.md."""
import json
import sys

import numpy as np
from scipy.stats import binom, norm

from concord import engine as E
from concord.g1_data import birth_window, complete, load
from concord.paths import OUT

GATES = OUT / "gates"
SEED = 20261101


def ols(X, y):
    beta, *_ = np.linalg.lstsq(X, y, rcond=None)
    r = y - X @ beta
    cov = (r @ r / (len(y) - X.shape[1])) * np.linalg.inv(X.T @ X)
    return beta, np.sqrt(np.diag(cov))


def logit(X, y):
    b = np.zeros(X.shape[1])
    for _ in range(100):
        p = 1 / (1 + np.exp(-X @ b))
        H = X.T @ (X * (p * (1 - p))[:, None])
        step = np.linalg.solve(H, X.T @ (y - p))
        b += step
        if np.max(np.abs(step)) < 1e-10:
            break
    return b, np.sqrt(np.diag(np.linalg.inv(H)))


def auc(score, y):
    from scipy.stats import rankdata
    r = rankdata(score)
    n1 = y.sum()
    n0 = len(y) - n1
    return float((r[y == 1].sum() - n1 * (n1 + 1) / 2) / (n1 * n0))


def outcome_any(df, template, waves=(2, 4, 6, 7, 8, 9)):
    """1 if any wave reports 1 (yes); 0 if every reported wave is 2 (no) or -1 (not asked: not evaluated);
    NaN if no wave has a usable code (-2 suppressed, -7/-8/-9 missing)."""
    cols = [template.format(w=w) for w in waves if template.format(w=w) in df]
    M = np.column_stack([np.where(df[c] == 1, 1.0, np.where(df[c].isin([2, -1]), 0.0, np.nan)) for c in cols])
    with np.errstate(all="ignore"):
        return np.where(np.isnan(M).all(axis=1), np.nan, np.nanmax(np.where(np.isnan(M), -1, M), axis=1))


def descriptive_d1(df, m, pt, rng):
    """D1 (deviation 2026-11-01, see proposal §14): ADHD-specific diagnosis items are suppressed."""
    sub = df[df.split.isin(["cal", "test"]) & pt]
    med, rec = outcome_any(sub, "P{w}MEDHD"), outcome_any(sub, "P{w}RECDIA")
    use, y = ("P*MEDHD (ADHD prescription, any wave)", med) if np.nansum(med) > 0 else \
        ("P*RECDIA (diagnosis for attention/learning/behaviour issue, any wave)", rec)
    keep = ~np.isnan(y)
    Z = m.normalise(sub)
    res = {"outcome": use, "n": int(keep.sum()), "n_positive": int(np.nansum(y))}
    for label, drop in (("parent_only", ("T", "D")), ("teacher_only", ("P", "D")), ("concord_all", ())):
        Zs = Z.copy()
        Zs[:, [j for j, s in enumerate(m.scales) if s[1] in drop]] = np.nan
        eta, inv, covs, _ = E.posterior(m, Zs)
        _, mean, _ = E.refer_prob(m, eta, inv, covs)
        s, yy = mean[keep], y[keep]
        boots = []
        for _ in range(1000):
            i = rng.integers(0, len(s), len(s))
            boots.append(auc(s[i], yy[i]))
        res[label] = {"auc": auc(s, yy), "ci95": [float(np.percentile(boots, 2.5)), float(np.percentile(boots, 97.5))]}
    return res


def stats(model, sub):
    Z = model.normalise(sub)
    eta, inv, covs, _ = E.posterior(model, Z)
    p, mean, sd = E.refer_prob(model, eta, inv, covs)
    _, dstd = E.coboundaries(model, Z, eta, remove_offsets=True)
    draw, _ = E.coboundaries(model, Z, eta, remove_offsets=False)
    dcols = [j for j, s in enumerate(model.scales) if s[1] == "D"]
    has_d = ~np.isnan(Z[:, dcols]).all(axis=1)
    return {"Z": Z, "eta": eta, "inv": inv, "covs": covs, "p": p, "mean": mean, "sd": sd, "dstd": dstd,
            "draw": draw, "E": E.energy(dstd), "shift": E.shift_stat(eta, inv, covs),
            "groups": E.raw_group(sub, has_d)}


def gate(name, result, passed, why_fail=None, needed=None):
    result["pass"] = bool(passed)
    E.save_json(GATES / f"{name}.json", result)
    print(f"\n== {name}: {'PASS' if passed else 'FAIL'} ==")
    print(json.dumps(result, indent=1, default=float))
    if not passed:
        lines = [f"# Pipeline stopped at {name}", "", "## What happened", "", why_fail or "", "",
                 "## Numbers", "", "```json", json.dumps(result, indent=1, default=float), "```", "",
                 "## What is needed", "", needed or ""]
        (GATES / "STOP.md").write_text("\n".join(lines))
        sys.exit(2)


def main():
    GATES.mkdir(parents=True, exist_ok=True)
    g1 = json.loads((OUT / "g1" / "g1_data.json").read_text())
    ws, wp = g1["w_star"], g1["w_plus"]
    df = load()
    pt = complete(df, ws)
    train = df[df.split == "train"]

    # ---- S3: fit and calibrate ----
    m = E.fit_model(ws, train)
    mp = E.fit_model(wp, train)
    E.save_json(GATES / "model_w_star.json", m.to_json())
    E.save_json(GATES / "model_w_plus.json", mp.to_json())
    fit = {"w_star": ws, "w_plus": wp, "fit_w_star": m.fit_info, "fit_w_plus": mp.fit_info,
           "loadings": {s[0]: float(l) for s, l in zip(m.scales, m.lam)},
           "uniqueness": {s[0]: float(p) for s, p in zip(m.scales, m.psi)},
           "method_loadings": m.mu, "Phi": m.Phi.round(3).tolist(), "tau": m.tau()}
    E.save_json(GATES / "S3_fit.json", fit)
    print(json.dumps(fit, indent=1, default=float))
    for mm in (m, mp):
        if not mm.fit_info["converged"]:
            gate("S3_fit", fit, False, f"Maximum-likelihood fit for wave X{mm.wave} did not converge: "
                 f"{mm.fit_info['message']}", "Inspect starting values/bounds in engine.fit_model.")

    cal, test = df[(df.split == "cal") & pt], df[(df.split == "test") & pt]
    sc, st = stats(m, cal), stats(m, test)
    calib_stats = {"E": sc["E"], "shift2": sc["shift"] ** 2}
    calib_stats.update({f"d_{c}": sc["dstd"][:, k] ** 2 for k, c in enumerate(E.CONSTRUCTS)})
    calib = E.Calibrator(sc["groups"], calib_stats)
    E.save_json(GATES / "calibrator.json", calib.to_json())
    rng = np.random.default_rng(SEED)

    # ---- G2: missing teacher form ----
    tcols = [j for j, s in enumerate(m.scales) if s[1] == "T"]
    full_ref = st["p"] >= 0.5
    Zp = st["Z"].copy()
    Zp[:, tcols] = np.nan
    eta_p, inv_p, covs_p, _ = E.posterior(m, Zp)
    p_par, _, _ = E.refer_prob(m, eta_p, inv_p, covs_p)
    dec = E.decisions(p_par)
    conf = dec != "collect_more"
    xhat = eta_p @ m.Lambda()[tcols].T
    g2 = {"n_test": int(len(test)), "n_full_refer": int(full_ref.sum()),
          "G2a_confident_ruleout_among_full_refer": float(np.mean(dec[full_ref] == "rule_out")),
          "G2b_agreement_among_confident": float(np.mean((dec[conf] == "refer") == full_ref[conf])),
          "G2c_confident_fraction": float(np.mean(conf)),
          "parent_only_decisions": {k: int(v) for k, v in zip(*np.unique(dec, return_counts=True))},
          "D2_extension_corr": {m.scales[j][0]: float(np.corrcoef(xhat[:, i], st["Z"][:, j])[0, 1])
                                for i, j in enumerate(tcols)}}
    ok = (g2["G2a_confident_ruleout_among_full_refer"] <= 0.10 and g2["G2b_agreement_among_confident"] >= 0.90
          and g2["G2c_confident_fraction"] >= 0.50)
    gate("G2", g2, ok,
         "With the teacher form removed, at least one frozen G2 criterion failed "
         "(G2a <= 10% confident rule-outs among full-data referrals; G2b >= 90% agreement among confident "
         "decisions; G2c >= 50% confident).",
         "Do not ship parent-only rule-outs: require a teacher (second-setting) input before any rule-out, "
         "or revisit the frozen rule-out threshold (P <= 0.02) in a new pre-registered version.")

    # ---- G3: relative-age positive control ----
    both = df[df.split.isin(["cal", "test"]) & pt]
    s3 = stats(m, both)
    win, _ = birth_window(both)
    sel = (both.X1FIRKDG == 1).to_numpy() & win
    R = ((both.X_DOBMM_R.to_numpy() - 9) % 12)[sel]
    male = (both.X_CHSEX_R.to_numpy() == 1)[sel].astype(float)
    abi_k = [E.CONSTRUCTS.index(c) for c in E.ABI_CONSTRUCTS]
    zs = lambda v: (v - v.mean()) / v.std()
    ytp = zs(np.nanmean(s3["draw"][sel][:, abi_k], axis=1))
    yc = zs(s3["mean"][sel])
    X = np.column_stack([np.ones(len(R)), R, male])
    b_tp, se_tp = ols(X, ytp)
    b_c, se_c = ols(X, yc)
    diffs = []
    for _ in range(1000):
        i = rng.integers(0, len(R), len(R))
        diffs.append(ols(X[i], ytp[i])[0][1] - ols(X[i], yc[i])[0][1])
    lo, hi = np.percentile(diffs, [2.5, 97.5])
    decomp = {"shift_slope": float(ols(X, zs(s3["shift"][sel]))[0][1])}
    for k, c in enumerate(E.CONSTRUCTS):
        decomp[f"construct_specific_slope_{c}"] = float(ols(X, zs(s3["dstd"][sel][:, k]))[0][1])
    g3 = {"n": int(sel.sum()), "beta_TP_per_month": float(b_tp[1]), "se_TP": float(se_tp[1]),
          "one_sided_p_TP": float(norm.sf(b_tp[1] / se_tp[1])), "beta_C_per_month": float(b_c[1]),
          "se_C": float(se_c[1]), "diff_TP_minus_C": float(b_tp[1] - b_c[1]),
          "diff_CI95": [float(lo), float(hi)],
          "youngest_minus_oldest_TP_sd": float(11 * b_tp[1]), "descriptive_decomposition": decomp}
    ok = b_tp[1] > 0 and g3["one_sided_p_TP"] < 0.01 and lo > 0
    gate("G3", g3, ok,
         "The relative-age gradient did not land in the teacher-minus-parent component as frozen "
         "(beta_TP > 0 with one-sided p < 0.01 and beta_TP - beta_C > 0 with a CI excluding 0).",
         "Localisation cannot be trusted to separate informant artefacts from pervasive traits; "
         "do not ship the disagreement map until a revised localisation passes a new pre-registered control.")

    # ---- G4: whom to ask ----
    full_label = np.where(st["p"] >= 0.5, "refer", "rule_out")
    runs, g4 = {}, {"n_test": int(len(test))}
    for pol in ("concord", "parent_first", "teacher_first"):
        r = E.simulate_policy(m, st["Z"], pol)
        agree = r["final"] == full_label
        runs[pol] = r
        g4[pol] = {"mean_queries": float(r["used"].mean()), "agreement": float(agree.mean()),
                   "confident_fraction": float(r["confident"].mean()),
                   "G4a_fraction": float(np.mean(r["confident"] & agree & (r["used"] <= 0.5 * r["n_avail"])))}
    best = min(("parent_first", "teacher_first"), key=lambda k: g4[k]["mean_queries"])
    d = runs["concord"]["used"] - runs[best]["used"]
    boot = [d[rng.integers(0, len(d), len(d))].mean() for _ in range(1000)]
    lo, hi = np.percentile(boot, [2.5, 97.5])
    full_avail = np.ones(m.J, bool)
    g4.update({"best_fixed_order": best, "mean_diff_concord_minus_best": float(d.mean()),
               "diff_CI95": [float(lo), float(hi)],
               "concord_order_all_available": [m.scales[j][0] for j in E.query_order(m, full_avail, "concord")]})
    ok = (g4["concord"]["G4a_fraction"] >= 0.85 and hi < 0
          and g4["concord"]["agreement"] >= g4[best]["agreement"] - 0.01)
    gate("G4", g4, ok,
         "The whom-to-ask controller missed a frozen G4 criterion (G4a >= 85% confident, matching decisions "
         "within 50% of queries; G4b fewer queries than the better fixed order, CI below 0, agreement within 1 pp).",
         "The patent's inventive step (choosing whom to ask) is not supported on these data; the claim must "
         "rest elsewhere or the controller needs a response-dependent policy tested in a new version.")

    # ---- G5: informative certificate ----
    tplus = complete(df, wp, ("T",))
    s5df = df[df.split.isin(["cal", "test"]) & pt & tplus]
    s5 = stats(m, s5df)
    flag = calib.pvalue(s5["groups"], "E", s5["E"]) < 0.10
    Zplus = mp.normalise(s5df)
    eta2, inv2, covs2, _ = E.posterior(mp, Zplus)
    p2, _, _ = E.refer_prob(mp, eta2, inv2, covs2)
    flip = ((s5["p"] >= 0.5) != (p2 >= 0.5)).astype(float)
    dist = np.abs(s5["mean"] - m.tau()) / s5["sd"]
    b, se = logit(np.column_stack([np.ones(len(flip)), flag.astype(float), dist]), flip)
    orr, ci = float(np.exp(b[1])), [float(np.exp(b[1] - 1.96 * se[1])), float(np.exp(b[1] + 1.96 * se[1]))]
    pt_test = calib.pvalue(st["groups"], "E", st["E"])
    gmap = calib.map(st["groups"])
    groups = []
    for key in np.unique(gmap):
        mk = gmap == key
        n = int(mk.sum())
        if n >= 200:
            rate = float(np.mean(pt_test[mk] < 0.10))
            lo_b, hi_b = binom.ppf(0.005, n, 0.1) / n, binom.ppf(0.995, n, 0.1) / n
            groups.append({"group": key, "n": n, "flag_rate": rate, "interval99": [lo_b, hi_b],
                           "ok": bool(lo_b <= rate <= hi_b)})
    p_shift = calib.pvalue(st["groups"], "shift2", st["shift"] ** 2)
    fe, fs = pt_test < 0.10, p_shift < 0.10
    g5 = {"n": int(len(s5df)), "flip_rate": float(flip.mean()), "flag_rate": float(flag.mean()),
          "flip_rate_flagged": float(flip[flag].mean()), "flip_rate_unflagged": float(flip[~flag].mean()),
          "OR_flag_adjusted": orr, "OR_CI95": ci, "G5b_groups": groups,
          "D2_patterns_test": {"consistent": float(np.mean(~fe & ~fs)), "informant_wide_shift": float(np.mean(~fe & fs)),
                               "construct_specific": float(np.mean(fe & ~fs)), "both": float(np.mean(fe & fs))}}
    ok = orr >= 1.5 and ci[0] > 1 and all(g["ok"] for g in groups)
    gate("G5", g5, ok,
         "The certificate was not informative as frozen (flagged children flip decisions with adjusted OR >= 1.5, "
         "CI above 1) or a subgroup's flag rate left its 99% binomial interval.",
         "A certificate that is valid but uninformative is the DART failure mode; revise the statistic before "
         "claiming it in the paper or the patent.")
    print("\nAll gates G2-G5 passed.")
    d1 = descriptive_d1(df, m, pt, rng)
    E.save_json(GATES / "D1.json", d1)
    print("\n== D1 (descriptive) ==")
    print(json.dumps(d1, indent=1, default=float))


if __name__ == "__main__":
    main()
