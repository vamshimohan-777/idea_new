"""Evidence sheaf for one wave (proposal §4).

Correlated traits theta (K constructs) + one informant-wide offset m_s per informant + scale noise.
The Gaussian energy is the grounded sheaf Laplacian of §4.1; every per-child quantity is closed form."""
import json
from dataclasses import dataclass, field

import numpy as np
from scipy.optimize import minimize
from scipy.stats import norm

CONSTRUCTS = ["ATT", "SC", "SOC", "EXT", "INT"]
INFORMANTS = ["P", "T", "D"]
ABI_CONSTRUCTS = ["ATT", "SC", "EXT"]
Z90 = float(norm.ppf(0.90))
P_REFER, P_RULEOUT = 0.80, 0.02
K, S = len(CONSTRUCTS), len(INFORMANTS)


def wave_scales(w):
    """(column, informant, construct, sign); sign orients every scale so higher = more problems."""
    scales = []
    if w in (1, 2, 4):
        scales += [(f"X{w}PRNAPP", "P", "ATT", -1), (f"X{w}PRNCON", "P", "SC", -1),
                   (f"X{w}PRNSOC", "P", "SOC", -1), (f"X{w}PRNIMP", "P", "EXT", 1),
                   (f"X{w}PRNSAD", "P", "INT", 1)]
    att, inh, dccs = ("ATTNFS", "INBCNT", "DCCSTOT") if w <= 4 else ("ATTMCQ", "INTMCQ", "DCCSSCR")
    scales += [(f"X{w}TCHAPP", "T", "ATT", -1), (f"X{w}{att}", "T", "ATT", -1),
               (f"X{w}TCHCON", "T", "SC", -1), (f"X{w}{inh}", "T", "SC", -1),
               (f"X{w}TCHPER", "T", "SOC", -1), (f"X{w}TCHEXT", "T", "EXT", 1),
               (f"X{w}TCHINT", "T", "INT", 1),
               (f"X{w}{dccs}", "D", "ATT", -1), (f"X{w}NRWABL", "D", "ATT", -1)]
    return scales


# ---------- normalisation: training mid-rank ECDF -> standard-normal quantile (§5.4) ----------

def fit_normaliser(values):
    v = np.sort(values[~np.isnan(values)])
    u, c = np.unique(v, return_counts=True)
    F = (np.cumsum(c) - c / 2) / len(v)
    return {"u": u.tolist(), "F": F.tolist(), "n": int(len(v))}


def apply_normaliser(nm, x):
    u, F, n = np.asarray(nm["u"]), np.asarray(nm["F"]), nm["n"]
    p = np.interp(x, u, F)
    p = np.clip(p, 0.5 / n, 1 - 0.5 / n)
    out = norm.ppf(p)
    out[np.isnan(x)] = np.nan
    return out


# ---------- the model ----------

@dataclass
class Model:
    wave: int
    scales: list
    lam: np.ndarray
    mu: dict
    psi: np.ndarray
    Phi: np.ndarray
    normalisers: dict
    fit_info: dict = field(default_factory=dict)

    @property
    def J(self):
        return len(self.scales)

    def Lambda(self):
        L = np.zeros((self.J, K + S))
        for j, (_, s, k, _) in enumerate(self.scales):
            L[j, CONSTRUCTS.index(k)] = self.lam[j]
            L[j, K + INFORMANTS.index(s)] = self.mu.get(s, 0.0)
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
        """raw: DataFrame with the scale columns -> n x J array of oriented normal scores."""
        Z = np.full((len(raw), self.J), np.nan)
        for j, (name, _, _, sign) in enumerate(self.scales):
            Z[:, j] = apply_normaliser(self.normalisers[name], sign * raw[name].to_numpy(float))
        return Z

    def to_json(self):
        return {"wave": self.wave, "scales": self.scales, "lam": self.lam.tolist(), "mu": self.mu,
                "psi": self.psi.tolist(), "Phi": self.Phi.tolist(), "normalisers": self.normalisers,
                "fit_info": self.fit_info}

    @staticmethod
    def from_json(d):
        return Model(d["wave"], [tuple(s) for s in d["scales"]], np.array(d["lam"]), d["mu"],
                     np.array(d["psi"]), np.array(d["Phi"]), d["normalisers"], d.get("fit_info", {}))


def fit_model(wave, raw_train):
    """Maximum likelihood on training children with every scale of the wave observed."""
    scales = wave_scales(wave)
    names = [s[0] for s in scales]
    normalisers = {n: fit_normaliser(sg * raw_train[n].to_numpy(float)) for n, _, _, sg in scales}
    model = Model(wave, scales, None, {}, None, None, normalisers)
    Z = model.normalise(raw_train)
    Zc = Z[~np.isnan(Z).any(axis=1)]
    n, J = Zc.shape
    Sm = np.cov(Zc, rowvar=False)
    used = [s for s in INFORMANTS if any(sc[1] == s for sc in scales)]
    kidx = np.array([CONSTRUCTS.index(sc[2]) for sc in scales])
    sidx = np.array([used.index(sc[1]) for sc in scales])
    n_off = K * (K - 1) // 2
    tril = np.tril_indices(K, -1)

    def unpack(p):
        lam = np.exp(p[:J])
        mu = np.exp(p[J:J + len(used)])
        psi = np.exp(p[J + len(used):2 * J + len(used)])
        L = np.eye(K)
        L[tril] = p[2 * J + len(used):]
        C = L @ L.T
        d = np.sqrt(np.diag(C))
        return lam, mu, psi, C / np.outer(d, d)

    def implied(p):
        lam, mu, psi, Phi = unpack(p)
        A = np.zeros((J, K))
        A[np.arange(J), kidx] = lam
        M = np.zeros((J, len(used)))
        M[np.arange(J), sidx] = mu[sidx]
        return A @ Phi @ A.T + M @ M.T + np.diag(psi)

    def objective(p):
        Sig = implied(p)
        sign, logdet = np.linalg.slogdet(Sig)
        if sign <= 0:
            return 1e10
        return logdet + np.trace(np.linalg.solve(Sig, Sm))

    bounds = ([(np.log(0.01), np.log(2.0))] * J + [(np.log(1e-3), np.log(2.0))] * len(used)
              + [(np.log(0.01), np.log(2.0))] * J + [(-5.0, 5.0)] * n_off)
    best = None
    for start_off in (0.0, 0.5, 1.0):
        p0 = np.concatenate([np.full(J, np.log(0.6)), np.full(len(used), np.log(0.3)),
                             np.full(J, np.log(0.5)), np.full(n_off, start_off)])
        res = minimize(objective, p0, method="L-BFGS-B", bounds=bounds,
                       options={"maxiter": 20000, "maxfun": 400000})
        if best is None or res.fun < best.fun:
            best = res
    lam, mu, psi, Phi = unpack(best.x)
    Sig = implied(best.x)
    _, logdet_s = np.linalg.slogdet(Sm)
    fmin = best.fun - logdet_s - J
    chi2 = (n - 1) * fmin
    df = J * (J + 1) // 2 - len(best.x)
    chi2_0 = (n - 1) * (np.sum(np.log(np.diag(Sm))) - logdet_s)
    df_0 = J * (J - 1) // 2
    d = np.sqrt(np.diag(Sm))
    resid = (Sm - Sig) / np.outer(d, d)
    srmr = float(np.sqrt(np.mean(resid[np.triu_indices(J)] ** 2)))
    rmsea = float(np.sqrt(max(chi2 / df - 1, 0) / (n - 1)))
    cfi = float(1 - max(chi2 - df, 0) / max(chi2_0 - df_0, chi2 - df, 1e-12))
    at_bound = [names[j] for j in range(J) if psi[j] <= 0.0101 or lam[j] <= 0.0101]
    model.lam, model.psi, model.Phi = lam, psi, Phi
    model.mu = {s: float(mu[i]) for i, s in enumerate(used)}
    model.fit_info = {"n_complete": int(n), "converged": bool(best.success), "message": str(best.message),
                      "chi2": float(chi2), "df": int(df), "srmr": srmr, "rmsea": rmsea, "cfi": cfi,
                      "params_at_bound": at_bound}
    return model


# ---------- per-child closed form ----------

def posterior(model, Z):
    """Harmonic extension / Gaussian posterior for every child; children grouped by observed mask.

    Returns latent means (n x K+S), group index per child, and posterior covariance per group."""
    Lam = model.Lambda()
    P0inv = np.linalg.inv(model.prior_cov())
    obs = ~np.isnan(Z)
    masks, inv = np.unique(obs, axis=0, return_inverse=True)
    inv = inv.ravel()
    eta = np.zeros((len(Z), K + S))
    covs = []
    for g, m in enumerate(masks):
        idx = np.where(inv == g)[0]
        LO, psiO = Lam[m], model.psi[m]
        Sp = np.linalg.inv(P0inv + LO.T @ (LO / psiO[:, None]))
        if m.any():
            eta[idx] = Z[np.ix_(idx, np.where(m)[0])] @ (Sp @ (LO.T / psiO[None, :])).T
        covs.append(Sp)
    return eta, inv, covs, masks


def refer_prob(model, eta, inv, covs):
    w = model.abi_weights()
    mean = eta @ w
    sd = np.sqrt(np.array([w @ c @ w for c in covs]))[inv]
    return norm.sf((model.tau() - mean) / sd), mean, sd


def decisions(p):
    """'refer' / 'rule_out' / 'collect_more' (frozen thresholds §4.5)."""
    return np.where(p >= P_REFER, "refer", np.where(p <= P_RULEOUT, "rule_out", "collect_more"))


def coboundaries(model, Z, eta, remove_offsets=True):
    """Teacher-minus-parent crosswalked difference per construct, raw and standardised (§4.2, §4.4)."""
    n = len(Z)
    delta = np.full((n, K), np.nan)
    dstd = np.full((n, K), np.nan)
    for k, c in enumerate(CONSTRUCTS):
        t, info = {}, {}
        for s in ("P", "T"):
            js = [j for j, sc in enumerate(model.scales) if sc[1] == s and sc[2] == c]
            if not js:
                break
            lam, psi = model.lam[js], model.psi[js]
            zs = Z[:, js]
            if remove_offsets:
                zs = zs - model.mu.get(s, 0.0) * eta[:, [K + INFORMANTS.index(s)]]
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
    """Standardised informant-wide shift, teacher minus parent."""
    iP, iT = K + INFORMANTS.index("P"), K + INFORMANTS.index("T")
    v = np.array([c[iP, iP] + c[iT, iT] - 2 * c[iP, iT] for c in covs])[inv]
    return (eta[:, iT] - eta[:, iP]) / np.sqrt(np.maximum(2.0 - v, 1e-6))


def energy(dstd):
    return np.nansum(dstd ** 2, axis=1)


# ---------- Mondrian split-conformal calibration (§4.4) ----------

def race5(code):
    return {1: "WHITE", 2: "BLACK", 3: "HISP", 4: "HISP", 5: "ASIAN"}.get(int(code) if code == code else -9, "OTHER")


def raw_group(df, has_device):
    sex = df["X_CHSEX_R"].map({1: "M", 2: "F"}).fillna("U")
    race = df["X_RACETH_R"].map(race5)
    return (np.where(has_device, "D", "noD") + "|" + sex.to_numpy() + "|" + race.to_numpy()).astype(object)


class Calibrator:
    """Groups with < min_n calibration children merge into OTHER|<pattern>; keys never seen in
    calibration fall back to the pooled ALL|<pattern> reference."""

    def __init__(self, groups_cal, stats_cal, min_n=100):
        keys, counts = np.unique(groups_cal, return_counts=True)
        self.small = {k for k, c in zip(keys, counts) if c < min_n}
        g = self._merge(groups_cal)
        pattern = np.array([x.split("|")[0] for x in groups_cal], dtype=object)
        self.ref = {key: {name: np.sort(vals[g == key]) for name, vals in stats_cal.items()}
                    for key in np.unique(g)}
        for pat in np.unique(pattern):
            self.ref["ALL|" + pat] = {name: np.sort(vals[pattern == pat]) for name, vals in stats_cal.items()}

    def _merge(self, groups):
        return np.array(["OTHER|" + x.split("|")[0] if x in self.small else x for x in groups], dtype=object)

    def map(self, groups):
        return np.array([x if x in self.ref else "ALL|" + x.split("|")[-1 if x.startswith("OTHER|") else 0]
                         for x in self._merge(groups)], dtype=object)

    def pvalue(self, groups, name, values):
        g = self.map(groups)
        p = np.full(len(values), np.nan)
        for key in np.unique(g):
            ref = self.ref.get(key)
            if ref is None:
                continue
            r = ref[name]
            m = g == key
            ge = len(r) - np.searchsorted(r, values[m], side="left")
            p[m] = (1 + ge) / (len(r) + 1)
        return p

    def to_json(self):
        return {"small": sorted(self.small),
                "ref": {k: {n: v.tolist() for n, v in d.items()} for k, d in self.ref.items()}}


# ---------- controller: what and whom to ask (§4.6) ----------

def abi_var(model, P0inv, Lam, w, observed):
    LO, psiO = Lam[observed], model.psi[observed]
    Sp = np.linalg.inv(P0inv + LO.T @ (LO / psiO[:, None]))
    return float(w @ Sp @ w)


def query_order(model, available, policy):
    """Greedy variance-reduction order over available scales.

    policy: 'concord' (any informant), 'parent_first', 'teacher_first' (informant order fixed, device last)."""
    Lam, P0inv, w = model.Lambda(), np.linalg.inv(model.prior_cov()), model.abi_weights()
    inf = np.array([sc[1] for sc in model.scales])
    rank = {"concord": {"P": 0, "T": 0, "D": 0}, "parent_first": {"P": 0, "T": 1, "D": 2},
            "teacher_first": {"T": 0, "P": 1, "D": 2}}[policy]
    observed = np.zeros(model.J, bool)
    order = []
    while True:
        cand = [j for j in range(model.J) if available[j] and not observed[j]]
        if not cand:
            return order
        top = min(rank[inf[j]] for j in cand)
        cand = [j for j in cand if rank[inf[j]] == top]
        base = abi_var(model, P0inv, Lam, w, observed)
        gains = []
        for j in cand:
            o = observed.copy()
            o[j] = True
            gains.append(base - abi_var(model, P0inv, Lam, w, o))
        j = cand[int(np.argmax(gains))]
        observed[j] = True
        order.append(j)


def simulate_policy(model, Z, policy):
    """Ask queries in policy order until a confident decision (§7 G4). Returns per-child results."""
    Lam, P0inv, w, tau = model.Lambda(), np.linalg.inv(model.prior_cov()), model.abi_weights(), model.tau()
    avail = ~np.isnan(Z)
    pats, inv = np.unique(avail, axis=0, return_inverse=True)
    inv = inv.ravel()
    n = len(Z)
    used = np.zeros(n, int)
    final = np.empty(n, dtype=object)
    confident = np.zeros(n, bool)
    n_avail = avail.sum(axis=1)
    for g, a in enumerate(pats):
        idx = np.where(inv == g)[0]
        order = query_order(model, a, policy)
        done = np.zeros(len(idx), bool)
        p_last = None
        for t in range(1, len(order) + 1):
            o = np.zeros(model.J, bool)
            o[order[:t]] = True
            LO, psiO = Lam[o], model.psi[o]
            Sp = np.linalg.inv(P0inv + LO.T @ (LO / psiO[:, None]))
            gvec = w @ Sp @ (LO.T / psiO[None, :])
            mean = Z[np.ix_(idx, np.where(o)[0])] @ gvec
            sd = np.sqrt(w @ Sp @ w)
            p = norm.sf((tau - mean) / sd)
            hit = (~done) & ((p >= P_REFER) | (p <= P_RULEOUT))
            final[idx[hit]] = np.where(p[hit] >= P_REFER, "refer", "rule_out")
            used[idx[hit]] = t
            confident[idx[hit]] = True
            done |= hit
            p_last = p
        rest = ~done
        final[idx[rest]] = np.where(p_last[rest] >= 0.5, "refer", "rule_out")
        used[idx[rest]] = len(order)
    return {"final": final, "used": used, "confident": confident, "n_avail": n_avail}


def save_json(path, obj):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(obj, indent=1, default=float))
