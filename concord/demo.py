"""S5 product demo: one child's reports (JSON) -> the one-screen Concord output (proposal §3.2).

Uses the validated v2 engine fitted on ECLS-K:2011 spring kindergarten (outputs/v3/ecls2011).
usage: py -3.11 -I concord/pipeline.py demo <child.json> [--json]
       py -3.11 -I concord/pipeline.py demo --make-examples   (writes examples/ from training quantiles)"""
import json
import sys

import numpy as np
import pandas as pd
from scipy.stats import norm

from concord import engine_v2 as V
from concord.engine import CONSTRUCTS, K, Calibrator, raw_group
from concord.paths import OUT, ROOT

ENGINE_DIR = OUT / "v3" / "ecls2011"
FRIENDLY = {
    "parent": {"approaches_to_learning": "PRNAPP", "self_control": "PRNCON", "social_interaction": "PRNSOC",
               "impulsive_overactive": "PRNIMP", "sad_lonely": "PRNSAD"},
    "teacher": {"approaches_to_learning": "TCHAPP", "attentional_focus": "ATTNFS", "self_control": "TCHCON",
                "inhibitory_control": "INBCNT", "interpersonal": "TCHPER", "externalizing": "TCHEXT",
                "internalizing": "TCHINT"},
    "device": {"card_sort": "DCCSTOT", "numbers_reversed": "NRWABL"},
}
WHO = {"P": "parent", "T": "teacher", "D": "device"}
NICE = {"ATT": "Attention", "SC": "Self-control", "SOC": "Social", "EXT": "Externalizing", "INT": "Internalizing"}


def load_engine():
    m = V.Model2.from_json(json.loads((ENGINE_DIR / "model_w_star.json").read_text()))
    cj = json.loads((ENGINE_DIR / "calibrator.json").read_text())
    cal = Calibrator.__new__(Calibrator)
    cal.small = set(cj["small"])
    cal.ref = {k: {n: np.array(v) for n, v in d.items()} for k, d in cj["ref"].items()}
    return m, cal


def wave(m):
    return int(m.label.split("_w")[-1])


def column(m, informant, field):
    return f"X{wave(m)}{FRIENDLY[informant][field]}"


def next_query(m, observed):
    Lam, P0inv, w = m.Lambda(), np.linalg.inv(m.prior_cov()), m.abi_weights()
    base = V.abi_var(m, P0inv, Lam, w, observed)
    best, gain = None, 0.0
    for j in range(m.J):
        if not observed[j]:
            o = observed.copy()
            o[j] = True
            g = base - V.abi_var(m, P0inv, Lam, w, o)
            if g > gain:
                best, gain = j, g
    return best, gain / base if base > 0 else 0.0


def assess(child, m, cal):
    row = {sc[0]: np.nan for sc in m.scales}
    for informant, fields in child.get("reports", {}).items():
        for field, value in fields.items():
            row[column(m, informant, field)] = float(value)
    sub = pd.DataFrame([row])
    sub["X_CHSEX_R"] = {"M": 1, "F": 2}.get(child.get("child", {}).get("sex"), -9)
    sub["X_RACETH_R"] = {"WHITE": 1, "BLACK": 2, "HISP": 3, "ASIAN": 5}.get(child.get("child", {}).get("race"), 8)
    Z = m.normalise(sub)
    eta, inv, covs, _ = V.posterior(m, Z)
    p, _, _ = V.refer_prob(m, eta, inv, covs)
    two = V.settings_observed(m, Z)
    dec = V.decisions(p, two)[0]
    profile = {}
    for k, c in enumerate(CONSTRUCTS):
        th, s = eta[0, k], np.sqrt(covs[inv[0]][k, k])
        profile[c] = {"percentile": int(round(100 * norm.cdf(th))),
                      "range": [int(round(100 * norm.cdf(th - s))), int(round(100 * norm.cdf(th + s)))]}
    out = {"recommendation": dec, "p_refer": float(p[0]), "two_settings": bool(two[0]), "profile": profile}
    _, dstd = V.coboundaries(m, Z, eta)
    dcols = [j for j, sc in enumerate(m.scales) if sc[1] == "D"]
    groups = raw_group(sub, ~np.isnan(Z[:, dcols]).all(axis=1))
    if bool(two[0]):
        pE = float(cal.pvalue(groups, "E", V.energy(dstd))[0])
        shift = V.shift_stat(eta, inv, covs)
        pS = float(cal.pvalue(groups, "shift2", shift ** 2)[0])
        gaps = [{"construct": CONSTRUCTS[k], "z": float(dstd[0, k]),
                 "higher": "teacher" if dstd[0, k] > 0 else "parent"}
                for k in range(K) if not np.isnan(dstd[0, k]) and abs(dstd[0, k]) >= 1.645]
        out["consistency"] = {"p": pE, "consistent": pE >= 0.10, "construct_gaps": gaps,
                              "informant_wide_shift_p": pS,
                              "shift_direction": "teacher higher" if shift[0] > 0 else "parent higher"}
    else:
        out["consistency"] = {"p": None, "note": "one setting only: no decision to refer is made from a single setting"}
    j, frac = next_query(m, ~np.isnan(Z[0]))
    if j is not None and dec == "collect_more":
        name, s = m.scales[j][0], m.scales[j][1]
        field = next(f for f, suf in FRIENDLY[WHO[s]].items() if name.endswith(suf))
        out["next_query"] = {"ask": WHO[s], "scale": field, "construct": m.scales[j][2],
                             "cuts_uncertainty_by": round(frac, 3)}
    return out


def ordinal(n):
    return f"{n}{'th' if 10 <= n % 100 <= 20 else {1: 'st', 2: 'nd', 3: 'rd'}.get(n % 10, 'th')}"


def render(out, wv):
    rec = {"refer": "REFER for evaluation", "rule_out": "RULE OUT for now",
           "collect_more": "COLLECT MORE before deciding"}[out["recommendation"]]
    lines = [f"CONCORD - child summary (engine: ECLS-K:2011, wave X{wv})", "",
             f"Recommendation: {rec}   P(refer) = {out['p_refer']:.2f}   (refer >= 0.80 with two settings; rule out <= 0.02)",
             "", "Reconciled profile, what both settings agree on (higher = more problems; percentile, +/-1 SD):"]
    for c, v in out["profile"].items():
        lines.append(f"  {NICE[c]:14s} {ordinal(v['percentile']):>5s}   ({v['range'][0]}-{v['range'][1]})")
    c = out["consistency"]
    lines.append("")
    if c.get("p") is None:
        lines.append("Consistency: " + c["note"])
    else:
        lines.append(f"Consistency flag: {'consistent' if c['consistent'] else 'INCONSISTENT'} (calibrated p = {c['p']:.2f})")
        for g in c["construct_gaps"]:
            lines.append(f"  Gap on {NICE[g['construct']].lower()}: {g['higher']} reports more problems (z = {g['z']:+.1f})")
        lines.append(f"  Informant-wide shift: {('yes, ' + c['shift_direction']) if c['informant_wide_shift_p'] < 0.10 else 'none'}"
                     f" (p = {c['informant_wide_shift_p']:.2f})")
        lines.append("  (Patterns only; no cause is claimed.)")
    if "next_query" in out:
        q = out["next_query"]
        lines += ["", f"Next query: ask the {q['ask'].upper()} for \"{q['scale'].replace('_', ' ')}\""
                      f" (cuts decision uncertainty by {100 * q['cuts_uncertainty_by']:.0f}%)"]
    return "\n".join(lines)


def make_examples(m):
    from concord.gates_v2 import COHORTS, load
    df = load(COHORTS["ecls2011"])
    tr = df[df.split == "train"]

    def q(informant, field, problems_pct):
        col = column(m, informant, field)
        sign = next(sc[3] for sc in m.scales if sc[0] == col)
        return round(float(np.nanpercentile(tr[col], problems_pct if sign > 0 else 100 - problems_pct)), 3)

    def child(levels, drop=()):
        rep = {inf: {f: q(inf, f, levels.get((inf, f), levels.get(inf, 50))) for f in fields}
               for inf, fields in FRIENDLY.items() if inf not in drop}
        return {"child": {"sex": "M", "race": "WHITE"}, "reports": rep}

    teacher_att = {("teacher", f): 97 for f in ("approaches_to_learning", "attentional_focus", "self_control",
                                                "inhibitory_control", "externalizing")}
    both_high = {("parent", f): 95 for f in ("approaches_to_learning", "self_control", "impulsive_overactive")}
    ex = {
        "typical_consistent": child({"parent": 35, "teacher": 35, "device": 40}),
        "teacher_only_attention_gap": child({"parent": 40, "teacher": 45, "device": 50, **teacher_att}),
        "both_settings_high": child({"parent": 60, "teacher": 60, "device": 70, **teacher_att, **both_high}),
        "parent_only_high": child({"parent": 90, "device": 60}, drop=("teacher",)),
    }
    d = ROOT / "examples"
    d.mkdir(exist_ok=True)
    for name, c in ex.items():
        (d / f"{name}.json").write_text(json.dumps(c, indent=1))
    print(f"wrote {len(ex)} examples to {d} (values are training-set percentiles, not real children)")


def main():
    m, cal = load_engine()
    args = sys.argv[2:]
    if args and args[0] == "--make-examples":
        return make_examples(m)
    out = assess(json.loads(open(args[0]).read()), m, cal)
    print(json.dumps(out, indent=1) if "--json" in args else render(out, wave(m)))


if __name__ == "__main__":
    main()
