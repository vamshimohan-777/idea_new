"""v2 gates (proposal §15). usage: pipeline.py gates-v2 <ecls1998|ecls2011>

ecls1998 is confirmatory: stops at the first failing gate (outputs/v2/ecls1998/STOP.md).
ecls2011 is development: runs every gate and reports, never stops."""
import json
import sys

import numpy as np
import pandas as pd
from scipy.stats import binom, norm

from concord import engine as E1
from concord import engine_v2 as V
from concord.engine import CONSTRUCTS, ABI_CONSTRUCTS, Calibrator, raw_group
from concord.gates import auc, logit, ols
from concord.paths import OUT, PROCESSED


def scales_1998(w):
    s = []
    if w in (1, 2, 4):
        s += [(f"P{w}LEARN", "P", "ATT", -1, "primary"), (f"P{w}CONTRO", "P", "SC", -1, "primary"),
              (f"P{w}SOCIAL", "P", "SOC", -1, "primary"), (f"P{w}IMPULS", "P", "EXT", 1, "primary"),
              (f"P{w}SADLON", "P", "INT", 1, "primary")]
    s += [(f"T{w}LEARN", "T", "ATT", -1, "primary"), (f"T{w}CONTRO", "T", "SC", -1, "primary"),
          (f"T{w}INTERP", "T", "SOC", -1, "primary"), (f"T{w}EXTERN", "T", "EXT", 1, "primary"),
          (f"T{w}INTERN", "T", "INT", 1, "primary")]
    return s


COHORTS = {
    "ecls1998": {"raw": "ecls_k1998_concord_raw.parquet", "split": "split_1998.parquet", "seed": 20261102,
                 "scales": scales_1998, "parent_waves": (1, 2, 4), "teacher_waves": (1, 2, 4, 5, 6),
                 "entry_year": 1998, "confirmatory": True},
    "ecls2011": {"raw": "ecls_k2011_concord_raw.parquet", "split": "split.parquet", "seed": 20261101,
                 "scales": V.scales_2011, "parent_waves": (1, 2, 4), "teacher_waves": (1, 2, 4),
                 "entry_year": 2010, "confirmatory": False},
}
DEMO = ["X_CHSEX_R", "X_RACETH_R", "X_DOBMM_R", "X_DOBYY_R", "X1FIRKDG", "X1AGEENT"]


def load(cfg):
    df = pd.read_parquet(PROCESSED / cfg["raw"]).merge(pd.read_parquet(PROCESSED / cfg["split"]), on="CHILDID")
    cols = sorted({sc[0] for w in cfg["teacher_waves"] for sc in cfg["scales"](w) if sc[0] in df})
    df[cols] = df[cols].where(df[cols] >= 0)
    for c in DEMO:
        df[c] = df[c].where(df[c] >= 0)
    return df


def complete(df, scales, informants=("P", "T")):
    cols = [sc[0] for sc in scales if sc[1] in informants]
    if not cols or not all(c in df for c in cols):
        return pd.Series(False, index=df.index)
    return df[cols].notna().all(axis=1)


def birth_window(df, entry_year, year_codes=None):
    """Born 1 Sep (entry-6) to 31 Aug (entry-5). Real years are used directly; coded years
    (year_codes: code -> first calendar year of a two-year band) are resolved from entry age."""
    m, y = df.X_DOBMM_R.to_numpy(float), df.X_DOBYY_R.to_numpy(float)
    if np.nanmax(y) > 1900:
        year = y
    else:
        age = df.X1AGEENT.where(df.X1AGEENT > 0).to_numpy(float)
        implied = entry_year + 8 / 12 - age / 12
        cands = np.array([year_codes.get(int(v), np.nan) if v == v else np.nan for v in y], dtype=float)
        lo, hi = cands + (m - 0.5) / 12, cands + 1 + (m - 0.5) / 12
        year = np.where(np.abs(lo - implied) <= np.abs(hi - implied), cands, cands + 1)
        year[np.isnan(age) | np.isnan(m)] = np.nan
    start = entry_year - 6
    return ((year == start) & (m >= 9)) | ((year == start + 1) & (m <= 8))


def stats(m, sub):
    Z = m.normalise(sub)
    eta, inv, covs, _ = V.posterior(m, Z)
    p, mean, sd = V.refer_prob(m, eta, inv, covs)
    _, dstd = V.coboundaries(m, Z, eta, remove_offsets=True)
    draw, _ = V.coboundaries(m, Z, eta, remove_offsets=False)
    dcols = [j for j, sc in enumerate(m.scales) if sc[1] == "D"]
    has_d = ~np.isnan(Z[:, dcols]).all(axis=1) if dcols else np.zeros(len(Z), bool)
    return {"Z": Z, "eta": eta, "inv": inv, "covs": covs, "p": p, "mean": mean, "sd": sd, "dstd": dstd,
            "draw": draw, "E": V.energy(dstd), "shift": V.shift_stat(eta, inv, covs),
            "groups": raw_group(sub, has_d)}


class Runner:
    def __init__(self, name):
        self.name, self.cfg = name, COHORTS[name]
        self.out = OUT / "v2" / name
        self.out.mkdir(parents=True, exist_ok=True)
        self.summary = {}

    def gate(self, gname, result, passed, why=None, needed=None):
        result["pass"] = bool(passed)
        self.summary[gname] = bool(passed)
        E1.save_json(self.out / f"{gname}.json", result)
        print(f"\n== {self.name} {gname}: {'PASS' if passed else 'FAIL'} ==")
        print(json.dumps(result, indent=1, default=float))
        if not passed and self.cfg["confirmatory"]:
            text = [f"# v2 confirmatory pipeline stopped at {gname} ({self.name})", "", "## What happened", "",
                    why or "", "", "## Numbers", "", "```json", json.dumps(result, indent=1, default=float), "```",
                    "", "## What is needed", "", needed or ""]
            (self.out / "STOP.md").write_text("\n".join(text))
            sys.exit(2)


def main():
    name = sys.argv[2] if len(sys.argv) > 2 else "ecls1998"
    R = Runner(name)
    cfg = R.cfg
    df = load(cfg)
    rng = np.random.default_rng(cfg["seed"])

    # ---- G1-v2 data audit (§15.2) ----
    counts = {w: int(complete(df, cfg["scales"](w)).sum()) for w in cfg["parent_waves"]}
    ws = max(counts, key=lambda w: (counts[w], -w))
    wp = next(w for w in cfg["teacher_waves"] if w > ws and complete(df, cfg["scales"](w), ("T",)).sum() > 0)
    S_star, S_plus = cfg["scales"](ws), cfg["scales"](wp)
    pt = complete(df, S_star)
    info = json.loads((OUT / "v2" / "extract_1998_info.json").read_text()) if name == "ecls1998" else {}
    yl = info.get("value_labels", {}).get("X_DOBYY_R", {})
    year_codes = {int(float(k)): int(v.split(":")[1].strip()[:4]) for k, v in yl.items()
                  if float(k) > 0 and v.split(":")[1].strip()[:4].isdigit()} if yl else {1: 2003, 2: 2005}
    win = birth_window(df, cfg["entry_year"], year_codes)
    g1 = {"complete_parent_teacher_by_wave": counts, "w_star": ws, "w_plus": wp, "n_complete_w_star": counts[ws],
          "teacher_complete_w_plus_given_w_star": int(complete(df, S_plus, ("T",))[pt].sum()),
          "first_time_k_in_window_complete": int(((df.X1FIRKDG == 1).to_numpy() & win & pt.to_numpy()).sum()),
          "sex_present": int(df.X_CHSEX_R.notna().sum()), "race_present": int(df.X_RACETH_R.notna().sum()),
          "dob_month_present": int(df.X_DOBMM_R.notna().sum()), "year_codes_used": year_codes,
          "split_complete_w_star": df[pt].split.value_counts().to_dict()}
    ok = (counts[ws] >= 5000 and g1["teacher_complete_w_plus_given_w_star"] > 0 and g1["sex_present"] > 0
          and g1["race_present"] > 0 and g1["dob_month_present"] > 0)
    R.gate("G1", g1, ok, "A G1 data criterion failed in the validation cohort.",
           "Find another independent cohort with parent and teacher ratings (e.g. Millennium Cohort Study).")

    # ---- S3: fit and calibrate ----
    train = df[df.split == "train"]
    m = V.fit_model_v2(f"{name}_w{ws}", S_star, train)
    mp = V.fit_model_v2(f"{name}_w{wp}", S_plus, train)
    for mm, tag in ((m, "w_star"), (mp, "w_plus")):
        E1.save_json(R.out / f"model_{tag}.json", mm.to_json())
    fit = {"fit_w_star": m.fit_info, "fit_w_plus": mp.fit_info,
           "consensus_loadings": {sc[0]: float(l) for sc, l in zip(m.scales, m.lam)},
           "informant_loadings": {sc[0]: float(g) for sc, g in zip(m.scales, m.gam)},
           "uniqueness": {sc[0]: float(p) for sc, p in zip(m.scales, np.diag(m.Psi))},
           "Phi": m.Phi.round(3).tolist(), "tau": m.tau()}
    R.gate("S3_fit", fit, m.fit_info["converged"] and mp.fit_info["converged"],
           "The v2 maximum-likelihood fit did not converge.", "Inspect engine_v2.fit_model_v2 starting values.")
    cal, test = df[(df.split == "cal") & pt], df[(df.split == "test") & pt]
    sc, st = stats(m, cal), stats(m, test)
    cstats = {"E": sc["E"], "shift2": sc["shift"] ** 2}
    cstats.update({f"d_{c}": sc["dstd"][:, k] ** 2 for k, c in enumerate(CONSTRUCTS)})
    calib = Calibrator(sc["groups"], cstats)
    E1.save_json(R.out / "calibrator.json", calib.to_json())

    # ---- G2-v2: missing teacher form under the product rule ----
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
          "G2b_agreement_among_confident": float(np.mean((dec[conf] == "refer") == full_ref[conf])) if conf.any() else None,
          "confident_fraction_descriptive": float(np.mean(conf)),
          "parent_only_decisions": {k: int(v) for k, v in zip(*np.unique(dec, return_counts=True))},
          "D2_extension_corr": {m.scales[j][0]: float(np.corrcoef(xhat[:, i], st["Z"][:, j])[0, 1])
                                for i, j in enumerate(tcols)}}
    ok = g2["G2a_confident_ruleout_among_full_refer"] <= 0.10 and (g2["G2b_agreement_among_confident"] or 0) >= 0.90
    R.gate("G2", g2, ok, "With the teacher form removed, G2a (<= 10% confident rule-outs among full-data "
           "referrals) or G2b (>= 90% agreement among confident decisions) failed.",
           "Single-setting rule-outs are unsafe on these data: allow no single-setting decision at all.")

    # ---- G3: relative-age positive control ----
    both = df[df.split.isin(["cal", "test"]) & pt]
    s3 = stats(m, both)
    wn = birth_window(both, cfg["entry_year"], year_codes)
    sel = (both.X1FIRKDG == 1).to_numpy() & wn
    Rm = ((both.X_DOBMM_R.to_numpy() - 9) % 12)[sel]
    male = (both.X_CHSEX_R.to_numpy() == 1)[sel].astype(float)
    abi_k = [CONSTRUCTS.index(c) for c in ABI_CONSTRUCTS]
    zs = lambda v: (v - v.mean()) / v.std()
    ytp, yc = zs(np.nanmean(s3["draw"][sel][:, abi_k], axis=1)), zs(s3["mean"][sel])
    X = np.column_stack([np.ones(len(Rm)), Rm, male])
    b_tp, se_tp = ols(X, ytp)
    b_c, se_c = ols(X, yc)
    diffs = []
    for _ in range(1000):
        i = rng.integers(0, len(Rm), len(Rm))
        diffs.append(ols(X[i], ytp[i])[0][1] - ols(X[i], yc[i])[0][1])
    lo, hi = np.percentile(diffs, [2.5, 97.5])
    dec3 = {"shift_slope": float(ols(X, zs(s3["shift"][sel]))[0][1])}
    for k, c in enumerate(CONSTRUCTS):
        dec3[f"construct_specific_slope_{c}"] = float(ols(X, zs(s3["dstd"][sel][:, k]))[0][1])
    g3 = {"n": int(sel.sum()), "beta_TP_per_month": float(b_tp[1]), "se_TP": float(se_tp[1]),
          "one_sided_p_TP": float(norm.sf(b_tp[1] / se_tp[1])), "beta_C_per_month": float(b_c[1]),
          "diff_TP_minus_C": float(b_tp[1] - b_c[1]), "diff_CI95": [float(lo), float(hi)],
          "youngest_minus_oldest_TP_sd": float(11 * b_tp[1]), "descriptive_decomposition": dec3}
    ok = b_tp[1] > 0 and g3["one_sided_p_TP"] < 0.01 and lo > 0
    R.gate("G3", g3, ok, "The relative-age gradient did not land in the teacher-minus-parent component.",
           "Localisation cannot separate informant artefacts from pervasive traits; do not claim it.")

    # ---- G4: whom to ask (product rule inside every policy) ----
    full_label = np.where(st["p"] >= 0.5, "refer", "rule_out")
    runs, g4 = {}, {"n_test": int(len(test))}
    for pol in ("concord", "parent_first", "teacher_first"):
        r = V.simulate_policy(m, st["Z"], pol)
        agree = r["final"] == full_label
        runs[pol] = r
        g4[pol] = {"mean_queries": float(r["used"].mean()), "agreement": float(agree.mean()),
                   "confident_fraction": float(r["confident"].mean()),
                   "G4a_fraction": float(np.mean(r["confident"] & agree & (r["used"] <= 0.5 * r["n_avail"])))}
    best = min(("parent_first", "teacher_first"), key=lambda k: g4[k]["mean_queries"])
    d = runs["concord"]["used"] - runs[best]["used"]
    boot = [d[rng.integers(0, len(d), len(d))].mean() for _ in range(1000)]
    lo, hi = np.percentile(boot, [2.5, 97.5])
    g4.update({"best_fixed_order": best, "mean_diff_concord_minus_best": float(d.mean()),
               "diff_CI95": [float(lo), float(hi)],
               "concord_order_all_available": [m.scales[j][0] for j in V.query_order(m, np.ones(m.J, bool), "concord")]})
    ok = g4["concord"]["G4a_fraction"] >= 0.85 and hi < 0 and g4["concord"]["agreement"] >= g4[best]["agreement"] - 0.01
    R.gate("G4", g4, ok, "The whom-to-ask controller missed a frozen G4 criterion.",
           "The patent's inventive step (choosing whom to ask) is not supported on this cohort.")

    # ---- G5: informative certificate ----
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
            groups.append({"group": key, "n": n, "flag_rate": rate, "interval99": [lb, ub], "ok": bool(lb <= rate <= ub)})
    p_shift = calib.pvalue(st["groups"], "shift2", st["shift"] ** 2)
    fe, fs = pt_test < 0.10, p_shift < 0.10
    g5 = {"n": int(len(s5df)), "flip_rate": float(flip.mean()), "flag_rate": float(flag.mean()),
          "flip_rate_flagged": float(flip[flag].mean()), "flip_rate_unflagged": float(flip[~flag].mean()),
          "OR_flag_adjusted": orr, "OR_CI95": ci, "G5b_groups": groups,
          "D2_patterns_test": {"consistent": float(np.mean(~fe & ~fs)), "informant_wide_shift": float(np.mean(~fe & fs)),
                               "construct_specific": float(np.mean(fe & ~fs)), "both": float(np.mean(fe & fs))}}
    ok = orr >= 1.5 and ci[0] > 1 and all(g["ok"] for g in groups)
    R.gate("G5", g5, ok, "The certificate was not informative, or a subgroup flag rate left its 99% interval.",
           "Revise the certificate statistic before claiming it.")
    # ---- D1 (descriptive; outcome fixed before analysis, proposal §14) ----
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
    E1.save_json(R.out / "D1.json", d1)
    print("\n== D1 (descriptive) ==")
    print(json.dumps(d1, indent=1, default=float))
    E1.save_json(R.out / "summary.json", R.summary)
    print(f"\n{name}: gate summary {R.summary}")


D1_OUTCOME = {"ecls1998": ("P6TKRTLN", "parent reports child taking Ritalin, spring of grade 5"),
              "ecls2011": ("P4MEDHD", "parent reports ADHD prescription, spring of grade 1")}


if __name__ == "__main__":
    main()
