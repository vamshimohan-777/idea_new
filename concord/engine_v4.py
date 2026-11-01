"""Engine v4 (proposal §19): evidence gate and response-dependent controller on top of the v2 model.

The v2 parameters and posterior are reused unchanged; engine_v2.py stays as it was for the record.
Three things are new:
- setting_composites: how elevated each setting's own report is, in reference-population SD units;
- gate_v4: refers only when both settings show concern, and never rules out over a setting that is high;
- simulate_v4: a controller whose next query depends on the answers so far, with a cost for going
  back to a different informant.
Thresholds are fixed a priori, before any v4 analysis of real data."""
import numpy as np
from scipy.stats import norm

from concord import engine_v2 as V
from concord.engine import ABI_CONSTRUCTS, P_REFER, P_RULEOUT

Z_ELEVATED = float(norm.ppf(0.75))   # a setting "shows concern" at or above its 75th percentile
Z_HIGH = float(norm.ppf(0.90))       # a setting is "high" at or above its 90th percentile, matching tau
MIN_ABI_SCALES = 2                   # a rule-out needs at least this many human-rated ABI scales
Z_REFER = float(norm.ppf(P_REFER))
Z_RULE = float(norm.ppf(1 - P_RULEOUT))
STATES = ("refer", "rule_out", "review", "collect_more", "indeterminate")


def marginal_cov(m):
    L = m.Lambda()
    return L @ m.prior_cov() @ L.T + m.Psi


def abi_scales(m, informant):
    return [j for j, s in enumerate(m.scales) if s[1] == informant and s[2] in ABI_CONSTRUCTS]


def setting_composites(m, Z):
    """Mean z over a setting's observed ABI scales, rescaled to unit reference variance. NaN if none observed."""
    Sig = marginal_cov(m)
    out = {}
    for s in ("P", "T"):
        js = np.array(abi_scales(m, s))
        c = np.full(len(Z), np.nan)
        obs = ~np.isnan(Z[:, js])
        masks, inv = np.unique(obs, axis=0, return_inverse=True)
        inv = inv.ravel()
        for g, mk in enumerate(masks):
            if not mk.any():
                continue
            sel = js[mk]
            sd = np.sqrt(Sig[np.ix_(sel, sel)].sum()) / len(sel)
            idx = np.where(inv == g)[0]
            c[idx] = Z[np.ix_(idx, sel)].mean(axis=1) / sd
        out[s] = c
    return out["P"], out["T"]


def gate_v4(p, cp, ct, n_abi):
    two = ~np.isnan(cp) & ~np.isnan(ct)
    cpf, ctf = np.nan_to_num(cp, nan=-np.inf), np.nan_to_num(ct, nan=-np.inf)
    both_elevated = two & (cpf >= Z_ELEVATED) & (ctf >= Z_ELEVATED)
    high = (cpf >= Z_HIGH) | (ctf >= Z_HIGH)
    other_low = two & (np.minimum(cpf, ctf) < Z_ELEVATED)
    dec = np.full(len(p), "collect_more", dtype=object)
    dec[two & (((p >= P_REFER) & ~both_elevated) | (high & other_low))] = "review"
    dec[(p >= P_REFER) & both_elevated] = "refer"
    dec[(p <= P_RULEOUT) & ~high & (n_abi >= MIN_ABI_SCALES)] = "rule_out"
    return dec


def n_abi_observed(m, Z):
    js = abi_scales(m, "P") + abi_scales(m, "T")
    return (~np.isnan(Z[:, js])).sum(axis=1)


def assess_v4(m, Z):
    """Decisions when every collected score is in hand; nothing further can be asked of an unavailable scale."""
    eta, inv, covs, _ = V.posterior(m, Z)
    p, mean, sd = V.refer_prob(m, eta, inv, covs)
    cp, ct = setting_composites(m, Z)
    return {"p": p, "mean": mean, "sd": sd, "cp": cp, "ct": ct, "decision": gate_v4(p, cp, ct, n_abi_observed(m, Z))}


class _Posterior:
    """Cached ABI posterior for each set of observed scales."""

    def __init__(self, m):
        self.m, self.Lam, self.P0inv, self.w = m, m.Lambda(), np.linalg.inv(m.prior_cov()), m.abi_weights()
        self.cache = {}

    def get(self, mask):
        key = mask.tobytes()
        if key not in self.cache:
            o = np.where(mask)[0]
            LO = self.Lam[o]
            Pinv = np.linalg.inv(self.m.Psi[np.ix_(o, o)]) if len(o) else np.zeros((0, 0))
            Sp = np.linalg.inv(self.P0inv + LO.T @ Pinv @ LO)
            self.cache[key] = (self.w @ Sp @ LO.T @ Pinv, float(self.w @ Sp @ self.w))
        return self.cache[key]


def simulate_v4(m, Z, policy="voi", switch_cost=0.0, gate="v4"):
    """Replay each child's scores as answers. policy: voi | concord | parent_first | teacher_first.

    voi scores a query by the chance that its answer ends the session, given this child's posterior so far,
    per unit of cost; the variance gain only breaks ties. switch_cost is added when the query goes to a
    different informant from the previous one. gate='v2' reproduces the historical stopping rule."""
    post = _Posterior(m)
    tau = m.tau()
    inf = np.array([sc[1] for sc in m.scales])
    abi_p, abi_t = abi_scales(m, "P"), abi_scales(m, "T")
    n = len(Z)
    used, rounds = np.zeros(n, int), np.zeros(n, int)
    final, confident = np.empty(n, dtype=object), np.zeros(n, bool)
    avail = ~np.isnan(Z)
    orders = {}

    def static_next(idx, mask):
        # the frozen comparators: the order depends only on which scales are available, never on answers
        chosen = np.full(len(idx), -1)
        pats, pinv = np.unique(avail[idx], axis=0, return_inverse=True)
        for g, a in enumerate(pats):
            key = a.tobytes()
            if key not in orders:
                orders[key] = V.query_order(m, a, policy)
            nxt = next((j for j in orders[key] if not mask[j]), -1)
            chosen[pinv.ravel() == g] = nxt
        return chosen

    def voi_next(idx, mask, mean, last):
        cand = [j for j in range(m.J) if not mask[j]]
        if not cand:
            return np.full(len(idx), -1)
        _, v = post.get(mask)
        score = np.full((len(idx), len(cand)), -np.inf)
        for c, j in enumerate(cand):
            nm = mask.copy()
            nm[j] = True
            _, v2 = post.get(nm)
            delta, sd2 = max(v - v2, 1e-12), np.sqrt(v2)
            hi, lo = tau + Z_REFER * sd2, tau - Z_RULE * sd2
            two = nm[abi_p].any() and nm[abi_t].any()
            enough = nm[abi_p + abi_t].sum() >= MIN_ABI_SCALES
            stop = (norm.sf((hi - mean) / np.sqrt(delta)) if two else 0.0) + (
                norm.cdf((lo - mean) / np.sqrt(delta)) if enough else 0.0)
            cost = 1.0 + (switch_cost if last is not None and inf[j] != last else 0.0)
            s = (stop + 1e-3 * delta / max(v, 1e-12)) / cost
            score[:, c] = np.where(avail[idx, j], s, -np.inf)
        best = score.argmax(axis=1)
        ok = score[np.arange(len(idx)), best] > -np.inf
        return np.where(ok, np.array(cand)[best], -1)

    empty = np.zeros(m.J, bool)
    stack = [(empty, None, np.arange(n))]
    while stack:
        mask, last, idx = stack.pop()
        g, v = post.get(mask)
        o = np.where(mask)[0]
        mean = Z[np.ix_(idx, o)] @ g if len(o) else np.zeros(len(idx))
        p = norm.sf((tau - mean) / np.sqrt(v))
        if len(o):
            Zm = np.full((len(idx), m.J), np.nan)
            Zm[:, o] = Z[np.ix_(idx, o)]
            if gate == "v4":
                cp, ct = setting_composites(m, Zm)
                dec = gate_v4(p, cp, ct, n_abi_observed(m, Zm))
            else:
                dec = V.decisions(p, np.full(len(idx), bool(set(inf[o]) >= {"P", "T"})))
        else:
            dec = np.full(len(idx), "collect_more", dtype=object)
        # a discordance is only settled once both settings' ABI scales are in, so it does not stop early
        abi_all = avail[np.ix_(idx, abi_p + abi_t)]
        abi_done = (abi_all <= mask[abi_p + abi_t]).all(axis=1)
        stop = (dec == "refer") | (dec == "rule_out") | ((dec == "review") & abi_done)
        final[idx[stop]] = dec[stop]
        confident[idx[stop]] = True
        rest = np.where(~stop)[0]
        if not len(rest):
            continue
        ridx = idx[rest]
        nxt = voi_next(ridx, mask, mean[rest], last) if policy == "voi" else static_next(ridx, mask)
        none = nxt < 0
        if none.any():
            ended = ridx[none]
            final[ended] = np.where(dec[rest][none] == "review", "review", "indeterminate")
            confident[ended] = dec[rest][none] == "review"
        for j in np.unique(nxt[~none]):
            sub = ridx[nxt == j]
            nm = mask.copy()
            nm[j] = True
            used[sub] += 1
            if inf[j] != last:
                rounds[sub] += 1
            stack.append((nm, inf[j], sub))
    return {"final": final, "used": used, "rounds": rounds, "confident": confident, "n_avail": avail.sum(axis=1)}


def common_scale_map(a, b):
    """Index pairs of the primary parent and teacher scales the two models share, by informant and construct."""
    def primary(m):
        return {(s[1], s[2]): j for j, s in enumerate(m.scales) if s[4] == "primary" and s[1] in "PT"}
    pa, pb = primary(a), primary(b)
    return [(pa[k], pb[k], k) for k in sorted(pa) if k in pb]


def draw_model_world(m, n, rng):
    """Synthetic children drawn from a fitted model. For design and code checks only; this is never evidence."""
    eta = rng.multivariate_normal(np.zeros(m.prior_cov().shape[0]), m.prior_cov(), n)
    eps = rng.multivariate_normal(np.zeros(m.J), m.Psi, n)
    return eta @ m.Lambda().T + eps, eta @ m.abi_weights()
