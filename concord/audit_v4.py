"""v4 audit (proposal §19.2). usage: pipeline.py audit-v4

Tests the claims using only committed artefacts: fitted models, gate results and frozen plans. It needs no
microdata. Every number from a model-world simulation is tagged, because such a number shows how the shipped
parameters behave, not how real children behave. Writes outputs/v4/audit.json."""
import json

import numpy as np
from scipy.stats import beta, binom, norm

from concord import engine as E1
from concord import engine_v2 as V
from concord import engine_v4 as V4
from concord.engine import ABI_CONSTRUCTS
from concord.paths import OUT

COHORTS = ("ecls2011", "ecls1998")
SEED = 20261104
N_WORLD = 20000
N_BOOT = 1000


def load_model(name):
    return V.Model2.from_json(json.loads((OUT / "v3" / name / "model_w_star.json").read_text()))


def jload(*parts):
    return json.loads(OUT.joinpath(*parts).read_text())


def clopper(k, n):
    return [float(beta.ppf(0.025, k, n - k + 1)) if k else 0.0, float(beta.ppf(0.975, k + 1, n - k)) if k < n else 1.0]


def decide_v2(m, Z):
    e, i, c, _ = V.posterior(m, Z)
    p, _, _ = V.refer_prob(m, e, i, c)
    return p, V.decisions(p, V.settings_observed(m, Z))


def scenario(m, teacher, parent, abi_only=False):
    z = np.full((1, m.J), np.nan)
    for j, s in enumerate(m.scales):
        if s[1] not in "PT":
            continue
        v = teacher if s[1] == "T" else parent
        z[0, j] = v if not abi_only or s[2] in ABI_CONSTRUCTS else 0.0
    p, d2 = decide_v2(m, z)
    return {"teacher_z": teacher, "parent_z": parent, "abi_only": abi_only, "p": float(p[0]), "v2": str(d2[0]),
            "v4": str(V4.assess_v4(m, z)["decision"][0])}


SCENARIOS = [(2.33, -1), (2.33, 0), (2, -1), (2, 0), (-1, 2.33), (-1, 2), (0, 2.33), (0, 2), (2, 2), (1.5, 1.5)]


def informant_dominance(m):
    """Share of the decision variable's variance explained by each setting alone (the claim: neither defines it)."""
    L, P0, w = m.Lambda(), np.linalg.inv(m.prior_cov()), m.abi_weights()
    prior = float(w @ m.prior_cov() @ w)
    inf = np.array([s[1] for s in m.scales])
    prim = np.array([s[4] == "primary" for s in m.scales])
    out = {"all_scales": 1 - V.abi_var(m, P0, L, w, np.ones(m.J, bool)) / prior}
    for s in sorted(set(inf)):
        out[f"only_{s}"] = 1 - V.abi_var(m, P0, L, w, inf == s) / prior
        if s in "PT":
            out[f"only_{s}_primary_scales"] = 1 - V.abi_var(m, P0, L, w, (inf == s) & prim) / prior
    return {k: float(v) for k, v in out.items()}


def one_question_stops(m):
    """How low one scale must be to end the session under the v2 rule, and how many children are below it.

    Scores are rank-normalised, so a scale is N(0, 1) in the reference population by construction, and the
    share below a z cut-off is an empirical statement about the training cohort rather than a model assumption."""
    L, P0, w, tau = m.Lambda(), np.linalg.inv(m.prior_cov()), m.abi_weights(), m.tau()
    order = V.query_order(m, np.ones(m.J, bool), "concord")
    rows = {}
    for j, s in enumerate(m.scales):
        mask = np.zeros(m.J, bool)
        mask[j] = True
        LO = L[[j]]
        Sp = np.linalg.inv(P0 + LO.T @ LO / m.Psi[j, j])
        g = float((w @ Sp @ LO.T).item() / m.Psi[j, j])
        sd = float(np.sqrt(w @ Sp @ w))
        cut = (tau - norm.ppf(1 - V.P_RULEOUT) * sd) / g
        rows[s[0]] = {"informant": s[1], "z_cutoff": float(cut), "share_ruled_out_by_this_one_scale": float(norm.cdf(cut))}
    first = m.scales[order[0]][0]
    return {"first_question": first, "share_ending_on_first_question": rows[first]["share_ruled_out_by_this_one_scale"],
            "by_scale": rows}


def order_switches(m):
    inf = [m.scales[j][1] for j in V.query_order(m, np.ones(m.J, bool), "concord")]
    return {"informant_sequence": "".join(inf), "informant_contacts": 1 + sum(a != b for a, b in zip(inf, inf[1:]))}


def g4_arithmetic(name):
    g = jload("v3", name, "G4.json")
    best, worse = g["best_fixed_order"], "teacher_first" if g["best_fixed_order"] == "parent_first" else "parent_first"
    c, b, w = g["concord"]["mean_queries"], g[best]["mean_queries"], g[worse]["mean_queries"]
    return {"concord": c, "better_block": best, "better_block_queries": b, "worse_block_queries": w,
            "saving_vs_worse_pct": 100 * (w - c) / w, "saving_vs_better_pct": 100 * (b - c) / b,
            "better_block_is_derivable_from_training_data": True,
            "share_full_data_not_confident": 1 - g["full_data_confident_fraction"]}


def g2_context(name):
    g, g4 = jload("v3", name, "G2.json"), jload("v3", name, "G4.json")
    k = round(g["G2a_confident_ruleout_among_full_refer"] * g["n_full_refer"])
    return {"unsafe_ruleouts": int(k), "n_full_refer": g["n_full_refer"],
            "unsafe_rate_ci95_exact": clopper(int(k), g["n_full_refer"]),
            "agreement_of_always_ruling_out": 1 - g["n_full_refer"] / g["n_test"],
            "agreement_reported": g["G2b_agreement_among_confident"],
            "reference_standard": "the same model given more of the same data, not any independent outcome",
            "g4_agreement_reported": g4["concord"]["agreement"]}


def g5b_is_by_construction(name, rng, reps=2000):
    """Run the G5b test on a statistic that is pure noise, using the real group and calibration sizes."""
    g5, cal = jload("v3", name, "G5.json"), jload("v3", name, "calibrator.json")
    groups = [(x["n"], len(cal["ref"][x["group"]]["E"])) for x in g5["G5b_groups"]]
    ok = 0
    for _ in range(reps):
        passed = True
        for n, nc in groups:
            # a split-conformal flag at p < 0.10: its rate is Beta distributed around 10%, whatever the statistic
            thr = rng.beta(np.floor(0.10 * (nc + 1)), nc + 1 - np.floor(0.10 * (nc + 1)))
            rate = rng.binomial(n, thr) / n
            lb, ub = binom.ppf(0.005, n, 0.1) / n, binom.ppf(0.995, n, 0.1) / n
            passed &= bool(lb <= rate <= ub)
        ok += passed
    return {"n_groups": len(groups), "pass_rate_on_pure_noise": ok / reps}


def multiplicity():
    rows = {}
    for name in COHORTS:
        spring, fall = jload("v3", name, "G3.json"), jload("v31", name, "results.json")["G3R"]
        ps = [spring["one_sided_p_TP"], fall["one_sided_p_TP"]]
        rows[name] = {"spring_p": ps[0], "fall_p": ps[1], "two_looks_bonferroni_alpha": 0.005,
                      "passes_after_correction": bool(min(ps) < 0.005),
                      "consensus_slope_spring": spring["descriptive"]["beta_C_per_month"],
                      "teacher_minus_parent_slope_spring": spring["beta_TP_per_month"]}
    return rows


def policy_table(m, Z, truth, rng):
    """Model-world only. Each policy replays the same synthetic children."""
    runs = {"static_v2_gate": V4.simulate_v4(m, Z, "concord", gate="v2"),
            "static_concord": V4.simulate_v4(m, Z, "concord"),
            "block_parent_first": V4.simulate_v4(m, Z, "parent_first"),
            "block_teacher_first": V4.simulate_v4(m, Z, "teacher_first"),
            "voi": V4.simulate_v4(m, Z, "voi"),
            "voi_switch_cost_2": V4.simulate_v4(m, Z, "voi", switch_cost=2.0)}
    tau = m.tau()
    high = truth > tau
    out = {}
    for k, r in runs.items():
        f = r["final"]
        row = {"mean_queries": float(r["used"].mean()), "mean_informant_contacts": float(r["rounds"].mean())}
        row.update({f"share_{s}": float(np.mean(f == s)) for s in V4.STATES})
        row["sensitivity_refer"] = float(np.mean(f[high] == "refer"))
        row["ppv_refer"] = float(np.mean(high[f == "refer"])) if (f == "refer").any() else None
        row["missed_share_ruled_out_among_truly_high"] = float(np.mean(f[high] == "rule_out"))
        row["surfaced_among_truly_high"] = float(np.mean(np.isin(f[high], ["refer", "review", "indeterminate"])))
        out[k] = row
    blocks = {k: runs[k]["used"].mean() for k in ("block_parent_first", "block_teacher_first")}
    best = min(blocks, key=blocks.get)
    comps = {}
    for k in ("static_concord", "voi", "voi_switch_cost_2"):
        for metric, label in (("used", "queries"), ("rounds", "contacts")):
            d = (runs[k][metric] - runs[best][metric]).astype(float)
            boot = [d[rng.integers(0, len(d), len(d))].mean() for _ in range(N_BOOT)]
            se = float(np.std(boot))
            comps[f"{k}_minus_{best}_{label}"] = {"diff": float(d.mean()), "se": se, "beyond_2se": bool(abs(d.mean()) > 2 * se)}
    out["comparisons_vs_better_block"] = comps
    return out


def engine_agreement(ma, mb, rng):
    """Do the two shipped engines give the same answer for the same child? Common primary scales only."""
    pairs = V4.common_scale_map(ma, mb)
    out = {"common_scales": [f"{k[0]}:{k[1]}" for _, _, k in pairs]}
    for label, source, ia, ib in (("drawn_from_2011", ma, 0, 1), ("drawn_from_1998", mb, 1, 0)):
        Zs, _ = V4.draw_model_world(source, N_WORLD, rng)
        Za, Zb = np.full((N_WORLD, ma.J), np.nan), np.full((N_WORLD, mb.J), np.nan)
        for a, b, _ in pairs:
            col = Zs[:, a if source is ma else b]
            Za[:, a], Zb[:, b] = col, col
        pa, da = decide_v2(ma, Za)
        pb, db = decide_v2(mb, Zb)
        va, vb = V4.assess_v4(ma, Za)["decision"], V4.assess_v4(mb, Zb)["decision"]
        opposite = lambda x, y: float(np.mean(((x == "refer") & (y == "rule_out")) | ((x == "rule_out") & (y == "refer"))))
        out[label] = {"corr_referral_probability": float(np.corrcoef(pa, pb)[0, 1]),
                      "same_decision_v2": float(np.mean(da == db)), "opposite_refer_vs_ruleout_v2": opposite(da, db),
                      "share_referred_by_either_v2": float(np.mean((da == "refer") | (db == "refer"))),
                      "referred_by_both_v2": float(np.mean((da == "refer") & (db == "refer"))),
                      "same_decision_v4": float(np.mean(va == vb)), "opposite_refer_vs_ruleout_v4": opposite(va, vb)}
    return out


def write_parity_vectors(models, rng, n=150):
    """Reference outputs of gate v4 for the JavaScript port (app/tests/run-parity-v4.js)."""
    out = {}
    for name, m in models.items():
        Z, _ = V4.draw_model_world(m, n, rng)
        Z[rng.random(Z.shape) < 0.25] = np.nan
        Z = np.vstack([Z, *[z_scenario(m, t, p) for t, p in SCENARIOS]])
        a = V4.assess_v4(m, Z)
        sim = V4.simulate_v4(m, Z, "concord")
        nn = lambda v: None if v != v else float(v)
        out[name] = [{"z": [nn(v) for v in Z[i]], "p": float(a["p"][i]), "cp": nn(a["cp"][i]), "ct": nn(a["ct"][i]),
                      "decision": str(a["decision"][i]), "sim_final": str(sim["final"][i]), "sim_used": int(sim["used"][i]),
                      "sim_rounds": int(sim["rounds"][i])} for i in range(len(Z))]
    text = "// generated by concord/audit_v4.py\nmodule.exports = " + json.dumps(out) + ";\n"
    (OUT.parent / "app" / "tests" / "parity-vectors-v4.js").write_bytes(text.encode("utf-8"))


def z_scenario(m, teacher, parent):
    z = np.full((1, m.J), np.nan)
    for j, s in enumerate(m.scales):
        if s[1] in "PT":
            z[0, j] = teacher if s[1] == "T" else parent
    return z


def main():
    rng = np.random.default_rng(SEED)
    models = {n: load_model(n) for n in COHORTS}
    write_parity_vectors(models, np.random.default_rng(SEED + 1))
    res = {"tag": "No microdata used. Sections named model_world are synthetic children drawn from the fitted model.",
           "seed": SEED, "n_model_world": N_WORLD,
           "thresholds": {"z_elevated": V4.Z_ELEVATED, "z_high": V4.Z_HIGH, "min_abi_scales": V4.MIN_ABI_SCALES},
           "multiplicity_G3": multiplicity(), "engine_agreement_model_world": engine_agreement(*models.values(), rng)}
    for name, m in models.items():
        Z, truth = V4.draw_model_world(m, N_WORLD, rng)
        fit = jload("v3", name, "S3_fit.json")["fit_w_star"]
        real_q = jload("v3", name, "G4.json")["concord"]["mean_queries"]
        table = policy_table(m, Z, truth, rng)
        res[name] = {
            "fit": {k: fit[k] for k in ("cfi", "rmsea", "srmr")},
            "style_loadings_negative": [s[0] for s, g in zip(m.scales, m.gam) if g < 0],
            "informant_dominance": informant_dominance(m),
            "query_order_switches": order_switches(m),
            "one_question_stops": one_question_stops(m),
            "scenarios": [scenario(m, t, p) for t, p in SCENARIOS] + [scenario(m, t, p, True) for t, p in SCENARIOS[:4]],
            "g4_arithmetic": g4_arithmetic(name), "g2_context": g2_context(name),
            "g5b_on_pure_noise": g5b_is_by_construction(name, rng),
            "model_world_policies": table,
            "model_world_vs_real_mean_queries": {"model_world_v2_gate": table["static_v2_gate"]["mean_queries"], "real_test_set": real_q}}
    E1.save_json(OUT / "v4" / "audit.json", res)
    print(json.dumps(res, indent=1, default=float))


if __name__ == "__main__":
    main()
