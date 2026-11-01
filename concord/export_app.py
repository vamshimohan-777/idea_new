"""Export the validated v2 engines for the offline Concord app (app/) plus parity test vectors.

Writes app/engine-data.js (window.CONCORD_ENGINES) and app/tests/parity-vectors.js.
Test vectors are synthetic: each scale is drawn independently from its training marginal, with
random missingness, so no real child's record is copied into the app."""
import json

import numpy as np
import pandas as pd

from concord import engine_v2 as V
from concord.engine import CONSTRUCTS, INFORMANTS, K, Calibrator, raw_group
from concord.gates_v2 import COHORTS, complete, load
from concord.paths import OUT, ROOT

APP = ROOT / "app"
META = {
    "PRNAPP": ("parent", "approaches_to_learning", "Approaches to learning", "SRS"),
    "PRNCON": ("parent", "self_control", "Self-control", "SRS"),
    "PRNSOC": ("parent", "social_interaction", "Social interaction", "SRS"),
    "PRNIMP": ("parent", "impulsive_overactive", "Impulsive / overactive", "SRS"),
    "PRNSAD": ("parent", "sad_lonely", "Sad / lonely", "SRS"),
    "TCHAPP": ("teacher", "approaches_to_learning", "Approaches to learning", "SRS"),
    "TCHCON": ("teacher", "self_control", "Self-control", "SRS"),
    "TCHPER": ("teacher", "interpersonal", "Interpersonal skills", "SRS"),
    "TCHEXT": ("teacher", "externalizing", "Externalizing problem behaviours", "SRS"),
    "TCHINT": ("teacher", "internalizing", "Internalizing problem behaviours", "SRS"),
    "ATTNFS": ("teacher", "attentional_focus", "Attentional focus", "CBQ"),
    "INBCNT": ("teacher", "inhibitory_control", "Inhibitory control", "CBQ"),
    "DCCSTOT": ("device", "card_sort", "Card sort (combined score)", "DCCS"),
    "NRWABL": ("device", "numbers_reversed", "Numbers reversed (W-ability)", "NR"),
    "LEARN": (None, "approaches_to_learning", "Approaches to learning", "SRS"),
    "CONTRO": (None, "self_control", "Self-control", "SRS"),
    "SOCIAL": ("parent", "social_interaction", "Social interaction", "SRS"),
    "IMPULS": ("parent", "impulsive_overactive", "Impulsive / overactive", "SRS"),
    "SADLON": ("parent", "sad_lonely", "Sad / lonely", "SRS"),
    "INTERP": ("teacher", "interpersonal", "Interpersonal skills", "SRS"),
    "EXTERN": ("teacher", "externalizing", "Externalizing problem behaviours", "SRS"),
    "INTERN": ("teacher", "internalizing", "Internalizing problem behaviours", "SRS"),
}
UNITS = {"SRS": "scale mean, 1 = never … 4 = very often", "CBQ": "scale mean, 1 = extremely untrue … 7 = extremely true",
         "DCCS": "NIH Toolbox card-sort combined score", "NR": "Woodcock-Johnson numbers-reversed W-ability score"}
INFORMANT_OF = {"P": "parent", "T": "teacher", "D": "device"}
PROFILES = {"ecls2011": {"label": "Kindergarten (ECLS-K:2011 reference)", "wave_label": "spring of kindergarten",
                         "cohort": "ECLS-K:2011, 18,174 children, kindergarten 2010-11"},
            "ecls1998": {"label": "Kindergarten, ratings only (ECLS-K 1998-99 reference)",
                         "wave_label": "spring of kindergarten",
                         "cohort": "ECLS-K 1998-99, 21,409 children, kindergarten 1998-99"}}


def strip_wave(name):
    for key in sorted(META, key=len, reverse=True):
        if name.endswith(key):
            return key
    raise KeyError(name)


def r6(a):
    return [float(f"{x:.6g}") for x in a]


def validation_summary(name):
    v3, v31 = OUT / "v3" / name, OUT / "v31" / name
    j = lambda p: json.loads(p.read_text())
    g2, g3, g4, g5, d1 = (j(v3 / f"{g}.json") for g in ("G2", "G3", "G4", "G5", "D1"))
    r = j(v31 / "results.json")
    best = g4["best_fixed_order"]
    return {
        "single_setting_safety": {"unsafe_ruleouts": g2["G2a_confident_ruleout_among_full_refer"],
                                  "agreement_confident": g2["G2b_agreement_among_confident"]},
        "whom_to_ask": {"concord_queries": g4["concord"]["mean_queries"], "best_fixed": best,
                        "best_fixed_queries": g4[best]["mean_queries"],
                        "worse_fixed_queries": g4["teacher_first" if best == "parent_first" else "parent_first"]["mean_queries"],
                        "diff_ci95": g4["diff_CI95"], "agreement": g4["concord"]["agreement"]},
        "relative_age": {"spring_k_p": g3["one_sided_p_TP"], "fall_k_p": r["G3R"]["one_sided_p_TP"]},
        "flag_decision_change_or": [g5["OR_flag_adjusted"], r["G5R"]["OR_flag_adjusted"]],
        "adhd_medication_auc": {k: d1[k]["auc"] for k in ("parent_only", "teacher_only", "concord_all")},
        "adhd_outcome": d1["outcome"], "adhd_positives": d1["n_positive"],
    }


def export_profile(name):
    cfg = COHORTS[name]
    m = V.Model2.from_json(json.loads((OUT / "v3" / name / "model_w_star.json").read_text()))
    cj = json.loads((OUT / "v3" / name / "calibrator.json").read_text())
    df = load(cfg)
    train = df[df.split == "train"]
    scales = []
    for col, inf, con, sign, role in m.scales:
        meta = META[strip_wave(col)]
        vals = train[col].dropna().to_numpy(float)
        scales.append({"column": col, "informant": inf, "who": INFORMANT_OF[inf], "construct": con, "sign": sign,
                       "role": role, "key": meta[1], "label": meta[2], "instrument": meta[3], "units": UNITS[meta[3]],
                       "min": float(vals.min()), "max": float(vals.max()),
                       "p10": float(np.percentile(vals, 10)), "p50": float(np.percentile(vals, 50)),
                       "p90": float(np.percentile(vals, 90)),
                       "step": 0.01 if meta[3] in ("SRS", "CBQ") else 1.0,
                       "higher_means": "more difficulty" if sign > 0 else "fewer difficulties"})
    ref = {k: {n: r6(v) for n, v in d.items() if n in ("E", "shift2")} for k, d in cj["ref"].items()}
    bundle = {"id": name, **PROFILES[name], "scales": scales,
              "lam": m.lam.tolist(), "gam": m.gam.tolist(), "Psi": m.Psi.tolist(), "Phi": m.Phi.tolist(),
              "normalisers": {s[0]: m.normalisers[s[0]] for s in m.scales},
              "tau": m.tau(), "constructs": CONSTRUCTS, "informants": INFORMANTS,
              "abi_constructs": ["ATT", "SC", "EXT"], "thresholds": {"refer": V.P_REFER, "rule_out": V.P_RULEOUT},
              "calibrator": {"small": cj["small"], "ref": ref},
              "fit": m.fit_info, "validation": validation_summary(name)}
    return m, bundle, train


def calibrator_from(bundle):
    cal = Calibrator.__new__(Calibrator)
    cal.small = set(bundle["calibrator"]["small"])
    cal.ref = {k: {n: np.array(v) for n, v in d.items()} for k, d in bundle["calibrator"]["ref"].items()}
    return cal


def vectors(m, bundle, train, n=400, seed=7):
    rng = np.random.default_rng(seed)
    cols = [s[0] for s in m.scales]
    inf = np.array([s[1] for s in m.scales])
    raw = {c: rng.choice(train[c].dropna().to_numpy(float), n) for c in cols}
    df = pd.DataFrame(raw)
    kind = rng.choice(["complete", "parent_only", "teacher_only", "random"], n, p=[0.25, 0.2, 0.2, 0.35])
    for i, kd in enumerate(kind):
        for j, c in enumerate(cols):
            drop = ((kd == "parent_only" and inf[j] == "T") or (kd == "teacher_only" and inf[j] == "P")
                    or (kd == "random" and rng.random() < 0.3))
            if drop:
                df.loc[i, c] = np.nan
    df["X_CHSEX_R"] = rng.choice([1, 2], n)
    df["X_RACETH_R"] = rng.choice([1, 2, 3, 5, 8], n)
    cal = calibrator_from(bundle)
    Z = m.normalise(df)
    eta, inv, covs, _ = V.posterior(m, Z)
    p, mean, sd = V.refer_prob(m, eta, inv, covs)
    two = V.settings_observed(m, Z)
    dec = V.decisions(p, two)
    _, dstd = V.coboundaries(m, Z, eta)
    E = V.energy(dstd)
    sh = V.shift_stat(eta, inv, covs)
    dcols = [j for j, s in enumerate(m.scales) if s[1] == "D"]
    has_d = ~np.isnan(Z[:, dcols]).all(axis=1) if dcols else np.zeros(n, bool)
    groups = raw_group(df, has_d)
    pE, pS = cal.pvalue(groups, "E", E), cal.pvalue(groups, "shift2", sh ** 2)
    sim = V.simulate_policy(m, Z, "concord")
    nan = lambda a: [None if (x != x) else float(x) for x in a]
    cases = []
    for i in range(n):
        cases.append({"raw": nan(df.loc[i, cols].to_numpy(float)), "sex": int(df.X_CHSEX_R[i]), "race": int(df.X_RACETH_R[i]),
                      "z": nan(Z[i]), "eta": eta[i].tolist(), "p_refer": float(p[i]), "sd": float(sd[i]),
                      "two_settings": bool(two[i]), "decision": str(dec[i]), "dstd": nan(dstd[i]), "E": float(E[i]),
                      "shift": float(sh[i]), "group": str(groups[i]), "pE": float(pE[i]), "pS": float(pS[i]),
                      "sim_final": str(sim["final"][i]), "sim_used": int(sim["used"][i]),
                      "sim_confident": bool(sim["confident"][i])})
    orders = {pol: [int(j) for j in V.query_order(m, np.ones(m.J, bool), pol)]
              for pol in ("concord", "parent_first", "teacher_first")}
    return {"cases": cases, "orders_all_available": orders}


def main():
    APP.mkdir(exist_ok=True)
    (APP / "tests").mkdir(exist_ok=True)
    engines, tests = {}, {}
    for name in ("ecls2011", "ecls1998"):
        m, bundle, train = export_profile(name)
        engines[name] = bundle
        tests[name] = vectors(m, bundle, train)
    head = "/* Generated by concord/export_app.py - validated Concord engines (do not edit). */\n"
    js = head + "(function (g) { var E = " + json.dumps(engines, separators=(",", ":")) + ";\n" \
         "if (typeof module !== 'undefined' && module.exports) { module.exports = E; } else { g.CONCORD_ENGINES = E; }\n" \
         "})(typeof window !== 'undefined' ? window : globalThis);\n"
    (APP / "engine-data.js").write_text(js, encoding="utf-8")
    tj = head + "(function (g) { var T = " + json.dumps(tests, separators=(",", ":")) + ";\n" \
         "if (typeof module !== 'undefined' && module.exports) { module.exports = T; } else { g.CONCORD_PARITY = T; }\n" \
         "})(typeof window !== 'undefined' ? window : globalThis);\n"
    (APP / "tests" / "parity-vectors.js").write_text(tj, encoding="utf-8")
    print({k: len(v["scales"]) for k, v in engines.items()}, "engine-data.js KB:",
          round((APP / "engine-data.js").stat().st_size / 1024), "vectors KB:",
          round((APP / "tests" / "parity-vectors.js").stat().st_size / 1024))


if __name__ == "__main__":
    main()
