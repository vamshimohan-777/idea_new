"""Evidence sheaf v2 (proposal §15.1).

x_j = lambda_j * theta_k(j) + gamma_j * g_s(j) + eps_j
- theta: correlated consensus constructs, identified only by variance shared across informants
  (the primary parent and teacher scale of each construct share one loading, lambda_k);
- g_s: one general factor per informant with free loadings (device: one shared loading);
- eps: uniqueness, correlated within the teacher for two scales of the same construct.
Per-child quantities stay closed form. v1 (engine.py) is kept unchanged for the record."""
from dataclasses import dataclass, field

import numpy as np
from scipy.optimize import minimize
from scipy.stats import norm

from concord.engine import (ABI_CONSTRUCTS, CONSTRUCTS, INFORMANTS, K, P_REFER, P_RULEOUT, S, Z90,
                            apply_normaliser, fit_normaliser)

ATT, SC, SOC, EXT, INT = CONSTRUCTS


def scales_2011(w):
    """(column, informant, construct, sign, role) for ECLS-K:2011 waves 1, 2 and 4."""
    return [(f"X{w}PRNAPP", "P", ATT, -1, "primary"), (f"X{w}PRNCON", "P", SC, -1, "primary"),
            (f"X{w}PRNSOC", "P", SOC, -1, "primary"), (f"X{w}PRNIMP", "P", EXT, 1, "primary"),
            (f"X{w}PRNSAD", "P", INT, 1, "primary"),
            (f"X{w}TCHAPP", "T", ATT, -1, "primary"), (f"X{w}TCHCON", "T", SC, -1, "primary"),
            (f"X{w}TCHPER", "T", SOC, -1, "primary"), (f"X{w}TCHEXT", "T", EXT, 1, "primary"),
            (f"X{w}TCHINT", "T", INT, 1, "primary"),
            (f"X{w}ATTNFS", "T", ATT, -1, "extra"), (f"X{w}INBCNT", "T", SC, -1, "extra"),
            (f"X{w}DCCSTOT", "D", ATT, -1, "extra"), (f"X{w}NRWABL", "D", ATT, -1, "extra")]


@dataclass
class Model2:
    label: str
    scales: list
    lam: np.ndarray
    gam: np.ndarray
    Psi: np.ndarray
    Phi: np.ndarray
    normalisers: dict
    fit_info: dict = field(default_factory=dict)

    @property
    def J(self):
        return len(self.scales)

    def Lambda(self):
        L = np.zeros((self.J, K + S))
        for j, sc in enumerate(self.scales):
            L[j, CONSTRUCTS.index(sc[2])] = self.lam[j]
            L[j, K + INFORMANTS.index(sc[1])] = self.gam[j]
        return L

    def prior_cov(self):
        C = np.eye(K + S)
        C[:K, :K] = self.Phi
        return C

    def abi_weights(self):
        w = np.zeros(K + S)
        for c in ABI_CONSTRUCTS:
            w[CONSTRUCTS.index(c)] = 1 / len(ABI_CONSTRUCTS)
        return w

    def tau(self):
        w = self.abi_weights()[:K]
        return Z90 * float(np.sqrt(w @ self.Phi @ w))

    def normalise(self, raw):
        Z = np.full((len(raw), self.J), np.nan)
        for j, sc in enumerate(self.scales):
            Z[:, j] = apply_normaliser(self.normalisers[sc[0]], sc[3] * raw[sc[0]].to_numpy(float))
        return Z

    def to_json(self):
        return {"label": self.label, "scales": self.scales, "lam": self.lam.tolist(), "gam": self.gam.tolist(),
                "Psi": self.Psi.tolist(), "Phi": self.Phi.tolist(), "normalisers": self.normalisers,
                "fit_info": self.fit_info}

    @staticmethod
    def from_json(d):
        return Model2(d["label"], [tuple(s) for s in d["scales"]], np.array(d["lam"]), np.array(d["gam"]),
                      np.array(d["Psi"]), np.array(d["Phi"]), d["normalisers"], d.get("fit_info", {}))


def fit_model_v2(label, scales, raw_train, style_lower=-2.0):
    J = len(scales)
    normalisers = {sc[0]: fit_normaliser(sc[3] * raw_train[sc[0]].to_numpy(float)) for sc in scales}
    m = Model2(label, scales, None, None, None, None, normalisers)
    Z = m.normalise(raw_train)
    Zc = Z[~np.isnan(Z).any(axis=1)]
    n = len(Zc)
    Sm = np.cov(Zc, rowvar=False)
    kidx = np.array([CONSTRUCTS.index(sc[2]) for sc in scales])
    inf = [sc[1] for sc in scales]
    # consensus loadings: one shared parameter per construct for its primary P/T pair, free otherwise
    lam_groups = []
    for j, sc in enumerate(scales):
        if sc[4] == "primary" and sc[1] in "PT" and sum(1 for o in scales if o[2] == sc[2] and o[4] == "primary"
                                                         and o[1] in "PT") == 2:
            lam_groups.append(("k", sc[2]))
        else:
            lam_groups.append(("j", j))
    lam_keys = sorted(set(lam_groups), key=str)
    # informant factor loadings: free per scale, device shares one
    gam_groups = [("D",) if sc[1] == "D" else ("j", j) for j, sc in enumerate(scales)]
    gam_keys = sorted(set(gam_groups), key=str)
    pairs = [(a, b) for a in range(J) for b in range(a + 1, J)
             if inf[a] == inf[b] == "T" and scales[a][2] == scales[b][2]]
    n_off = K * (K - 1) // 2
    tril = np.tril_indices(K, -1)
    sizes = [len(lam_keys), len(gam_keys), J, len(pairs), n_off]
    cuts = np.cumsum([0] + sizes)

    def unpack(p):
        lv = dict(zip(lam_keys, np.exp(p[cuts[0]:cuts[1]])))
        gv = dict(zip(gam_keys, p[cuts[1]:cuts[2]]))
        lam = np.array([lv[g] for g in lam_groups])
        gam = np.array([gv[g] for g in gam_groups])
        psi = np.exp(p[cuts[2]:cuts[3]])
        Psi = np.diag(psi)
        for (a, b), r in zip(pairs, np.tanh(p[cuts[3]:cuts[4]])):
            Psi[a, b] = Psi[b, a] = r * np.sqrt(psi[a] * psi[b])
        L = np.eye(K)
        L[tril] = p[cuts[4]:cuts[5]]
        C = L @ L.T
        d = np.sqrt(np.diag(C))
        return lam, gam, Psi, C / np.outer(d, d)

    def implied(p):
        lam, gam, Psi, Phi = unpack(p)
        A = np.zeros((J, K))
        A[np.arange(J), kidx] = lam
        G = np.zeros((J, S))
        for j in range(J):
            G[j, INFORMANTS.index(inf[j])] = gam[j]
        return A @ Phi @ A.T + G @ G.T + Psi

    def objective(p):
        Sig = implied(p)
        sign, logdet = np.linalg.slogdet(Sig)
        if sign <= 0:
            return 1e10
        return logdet + np.trace(np.linalg.solve(Sig, Sm))

    bounds = ([(np.log(0.01), np.log(2.0))] * sizes[0] + [(style_lower, 2.0)] * sizes[1]
              + [(np.log(0.01), np.log(2.0))] * J + [(-3.0, 3.0)] * sizes[3] + [(-5.0, 5.0)] * n_off)
    best = None
    for off0, g0 in ((0.0, 0.3), (0.5, 0.3), (1.0, 0.5)):
        p0 = np.concatenate([np.full(sizes[0], np.log(0.5)), np.full(sizes[1], g0), np.full(J, np.log(0.5)),
                             np.zeros(sizes[3]), np.full(n_off, off0)])
        res = minimize(objective, p0, method="L-BFGS-B", bounds=bounds,
                       options={"maxiter": 20000, "maxfun": 400000})
        if best is None or res.fun < best.fun:
            best = res
    lam, gam, Psi, Phi = unpack(best.x)
    for s in INFORMANTS:
        js = [j for j in range(J) if inf[j] == s]
        if js and gam[js].sum() < 0:
            gam[js] = -gam[js]
    Sig = implied(best.x)
    _, logdet_s = np.linalg.slogdet(Sm)
    chi2 = (n - 1) * (best.fun - logdet_s - J)
    df = J * (J + 1) // 2 - len(best.x)
    chi2_0 = (n - 1) * (np.sum(np.log(np.diag(Sm))) - logdet_s)
    df_0 = J * (J - 1) // 2
    d = np.sqrt(np.diag(Sm))
    resid = (Sm - Sig) / np.outer(d, d)
    m.lam, m.gam, m.Psi, m.Phi = lam, gam, Psi, Phi
    m.fit_info = {"n_complete": int(n), "converged": bool(best.success), "message": str(best.message),
                  "chi2": float(chi2), "df": int(df),
                  "srmr": float(np.sqrt(np.mean(resid[np.triu_indices(J)] ** 2))),
                  "rmsea": float(np.sqrt(max(chi2 / df - 1, 0) / (n - 1))),
                  "cfi": float(1 - max(chi2 - df, 0) / max(chi2_0 - df_0, chi2 - df, 1e-12)),
                  "params_at_bound": [scales[j][0] for j in range(J) if Psi[j, j] <= 0.0101 or lam[j] <= 0.0101]}
    return m


def posterior(m, Z):
    Lam, P0inv = m.Lambda(), np.linalg.inv(m.prior_cov())
    obs = ~np.isnan(Z)
    masks, inv = np.unique(obs, axis=0, return_inverse=True)
    inv = inv.ravel()
    eta = np.zeros((len(Z), K + S))
    covs = []
    for g, mk in enumerate(masks):
        idx = np.where(inv == g)[0]
        o = np.where(mk)[0]
        LO = Lam[o]
        Pinv = np.linalg.inv(m.Psi[np.ix_(o, o)]) if len(o) else np.zeros((0, 0))
        Sp = np.linalg.inv(P0inv + LO.T @ Pinv @ LO)
        if len(o):
            eta[idx] = Z[np.ix_(idx, o)] @ (Sp @ LO.T @ Pinv).T
        covs.append(Sp)
    return eta, inv, covs, masks


def settings_observed(m, Z):
    """True where both a parent scale and a teacher scale are observed (two settings)."""
    pc = [j for j, sc in enumerate(m.scales) if sc[1] == "P"]
    tc = [j for j, sc in enumerate(m.scales) if sc[1] == "T"]
    return (~np.isnan(Z[:, pc])).any(axis=1) & (~np.isnan(Z[:, tc])).any(axis=1)


def refer_prob(m, eta, inv, covs):
    w = m.abi_weights()
    mean = eta @ w
    sd = np.sqrt(np.array([w @ c @ w for c in covs]))[inv]
    return norm.sf((m.tau() - mean) / sd), mean, sd


def decisions(p, two_settings):
    """Frozen thresholds plus the v2 product rule: no referral from a single setting."""
    refer = (p >= P_REFER) & two_settings
    return np.where(refer, "refer", np.where(p <= P_RULEOUT, "rule_out", "collect_more"))


def coboundaries(m, Z, eta, remove_offsets=True):
    n = len(Z)
    delta = np.full((n, K), np.nan)
    dstd = np.full((n, K), np.nan)
    diagpsi = np.diag(m.Psi)
    for k, c in enumerate(CONSTRUCTS):
        t, info = {}, {}
        for s in ("P", "T"):
            js = [j for j, sc in enumerate(m.scales) if sc[1] == s and sc[2] == c]
            if not js:
                break
            lam, psi, gam = m.lam[js], diagpsi[js], m.gam[js]
            zs = Z[:, js]
            if remove_offsets:
                zs = zs - gam[None, :] * eta[:, [K + INFORMANTS.index(s)]]
            wts = np.where(np.isnan(zs), 0.0, lam ** 2 / psi)
            I = wts.sum(axis=1)
            num = np.nansum(np.where(np.isnan(zs), 0.0, zs) * (lam / psi), axis=1)
            with np.errstate(invalid="ignore", divide="ignore"):
                t[s] = np.where(I > 0, num / I, np.nan)
                info[s] = I
        if len(t) < 2:
            continue
        delta[:, k] = t["T"] - t["P"]
        with np.errstate(invalid="ignore", divide="ignore"):
            dstd[:, k] = delta[:, k] / np.sqrt(1 / info["T"] + 1 / info["P"])
    return delta, dstd


def shift_stat(eta, inv, covs):
    iP, iT = K + INFORMANTS.index("P"), K + INFORMANTS.index("T")
    v = np.array([c[iP, iP] + c[iT, iT] - 2 * c[iP, iT] for c in covs])[inv]
    return (eta[:, iT] - eta[:, iP]) / np.sqrt(np.maximum(2.0 - v, 1e-6))


def energy(dstd):
    return np.nansum(dstd ** 2, axis=1)


def abi_var(m, P0inv, Lam, w, observed):
    o = np.where(observed)[0]
    LO = Lam[o]
    Pinv = np.linalg.inv(m.Psi[np.ix_(o, o)]) if len(o) else np.zeros((0, 0))
    Sp = np.linalg.inv(P0inv + LO.T @ Pinv @ LO)
    return float(w @ Sp @ w)


def query_order(m, available, policy):
    Lam, P0inv, w = m.Lambda(), np.linalg.inv(m.prior_cov()), m.abi_weights()
    inf = np.array([sc[1] for sc in m.scales])
    rank = {"concord": {"P": 0, "T": 0, "D": 0}, "parent_first": {"P": 0, "T": 1, "D": 2},
            "teacher_first": {"T": 0, "P": 1, "D": 2}}[policy]
    observed = np.zeros(m.J, bool)
    order = []
    while True:
        cand = [j for j in range(m.J) if available[j] and not observed[j]]
        if not cand:
            return order
        top = min(rank[inf[j]] for j in cand)
        cand = [j for j in cand if rank[inf[j]] == top]
        base = abi_var(m, P0inv, Lam, w, observed)
        gains = []
        for j in cand:
            o = observed.copy()
            o[j] = True
            gains.append(base - abi_var(m, P0inv, Lam, w, o))
        j = cand[int(np.argmax(gains))]
        observed[j] = True
        order.append(j)


def simulate_policy(m, Z, policy):
    """Ask queries in policy order until a confident decision under the product rule (§15.1)."""
    Lam, P0inv, w, tau = m.Lambda(), np.linalg.inv(m.prior_cov()), m.abi_weights(), m.tau()
    inf = np.array([sc[1] for sc in m.scales])
    avail = ~np.isnan(Z)
    pats, inv = np.unique(avail, axis=0, return_inverse=True)
    inv = inv.ravel()
    n = len(Z)
    used, final, confident = np.zeros(n, int), np.empty(n, dtype=object), np.zeros(n, bool)
    for g, a in enumerate(pats):
        idx = np.where(inv == g)[0]
        order = query_order(m, a, policy)
        done = np.zeros(len(idx), bool)
        p_last = None
        for t in range(1, len(order) + 1):
            o = np.zeros(m.J, bool)
            o[order[:t]] = True
            two = ("P" in set(inf[o])) and ("T" in set(inf[o]))
            oi = np.where(o)[0]
            LO = Lam[oi]
            Pinv = np.linalg.inv(m.Psi[np.ix_(oi, oi)])
            Sp = np.linalg.inv(P0inv + LO.T @ Pinv @ LO)
            mean = Z[np.ix_(idx, oi)] @ (w @ Sp @ LO.T @ Pinv)
            p = norm.sf((tau - mean) / np.sqrt(w @ Sp @ w))
            hit = (~done) & (((p >= P_REFER) & two) | (p <= P_RULEOUT))
            final[idx[hit]] = np.where(p[hit] >= P_REFER, "refer", "rule_out")
            used[idx[hit]] = t
            confident[idx[hit]] = True
            done |= hit
            p_last = p
        rest = ~done
        final[idx[rest]] = np.where(p_last[rest] >= 0.5, "refer", "rule_out")
        used[idx[rest]] = len(order)
    return {"final": final, "used": used, "confident": confident, "n_avail": avail.sum(axis=1)}
