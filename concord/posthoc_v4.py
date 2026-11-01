"""Post-hoc descriptive breakdown of the v4 run. usage: pipeline.py posthoc-v4

Written after the V1-V8 results were seen, so nothing here is a gate or can rescue one. It asks what the frozen
relative-risk criteria leave out: how many later-high children each decision state holds, and how thin the
subgroup cells behind V6 are. Writes outputs/v4/posthoc.json."""
import json

import numpy as np

from concord import engine as E1
from concord import engine_v2 as V
from concord import engine_v4 as V4
from concord import gates_v4 as G4
from concord.engine import race5
from concord.gates_v2 import COHORTS, complete, load
from concord.paths import OUT

SEED = 20261106


def by_state(states, y, med, cl, rng):
    """For each state: its share of children, its anchor rate, and its share of all anchor-positive children."""
    known, pos = ~np.isnan(y), y == 1
    out = {}
    for s in sorted(set(states)):
        mk = states == s
        fn = lambda i, mk=mk: pos[i][mk[i]].sum() / pos[i].sum()
        out[s] = {"n": int(mk.sum()), "share": float(mk.mean()), "n_with_anchor": int((mk & known).sum()),
                  "anchor_events": int((mk & pos).sum()), "anchor_rate": G4.rate(mk, y), "medication_rate": G4.rate(mk, med),
                  "share_of_all_anchor_positive": float((mk & pos).sum() / pos.sum()),
                  "share_of_all_anchor_positive_boot": G4.boot_summary(fn, cl, rng)}
    return out


def run(name, rng):
    cfg = COHORTS[name]
    df = load(cfg)
    m, mp, _ = G4.models(name)
    ev = df[df.split.isin(["cal", "test"]) & complete(df, cfg["scales"](G4.WAVE_2))].reset_index(drop=True)
    cl = G4.schools(ev)[0]
    Z = m.normalise(ev)
    y, med = G4.next_year_teacher_high(mp, ev), G4.med_outcome(name, ev)
    a = V4.assess_v4(m, Z)
    d4 = a["decision"].copy()
    d4[d4 == "collect_more"] = "indeterminate"
    d2 = V.decisions(a["p"], V.settings_observed(m, Z))
    d2 = np.where(d2 == "collect_more", "undecided", d2)
    Zpo = Z.copy()
    Zpo[:, [j for j, s in enumerate(m.scales) if s[1] == "T"]] = np.nan
    po = V4.assess_v4(m, Zpo)["decision"]
    res = {"tag": "post hoc, descriptive", "base_rate": float(np.nanmean(y)), "n_with_anchor": int((~np.isnan(y)).sum()),
           "anchor_positive": int((y == 1).sum()), "medication_rate": float(np.nanmean(med)),
           "v4_full": by_state(d4, y, med, cl, rng), "v2_full": by_state(d2, y, med, cl, rng), "v4_parent_only": by_state(po, y, med, cl, rng)}
    keys = np.array([f"{s}|{r}" for s, r in zip(ev["X_CHSEX_R"].map({1: "M", 2: "F"}).fillna("U"), ev["X_RACETH_R"].map(race5))])
    groups = {}
    for k in sorted(set(keys)):
        mk = keys == k
        if mk.sum() < 200:
            continue
        ro = mk & (d4 == "rule_out")
        fn = lambda i, ro=ro: np.nanmean(y[i][ro[i]]) if (ro[i] & ~np.isnan(y[i])).any() else np.nan
        groups[k] = {"n": int(mk.sum()), "rule_outs_with_anchor": int((ro & ~np.isnan(y)).sum()), "anchor_events_in_rule_outs": int((ro & (y == 1)).sum()),
                     "anchor_rate_in_rule_outs": G4.rate(ro, y), "boot": G4.boot_summary(fn, cl, rng),
                     "group_anchor_rate": G4.rate(mk, y), "anchor_coverage": float((mk & ~np.isnan(y)).sum() / mk.sum())}
    res["rule_outs_by_group"] = groups
    return res


def main():
    rng = np.random.default_rng(SEED)
    out = {n: run(n, rng) for n in COHORTS}
    E1.save_json(OUT / "v4" / "posthoc.json", out)
    print(json.dumps(out, indent=1, default=float))


if __name__ == "__main__":
    main()
