/*
 * Concord engine (JavaScript port of concord/engine_v2.py). Runs offline in a browser or in Node.
 * Every per-child quantity is closed form: normalisation -> Gaussian posterior (the sheaf's harmonic
 * extension) -> referral probability -> two-setting decision gate -> coboundaries, informant-wide
 * shift and Mondrian-conformal p-values -> next query chosen across informants.
 */
(function (root, factory) {
  if (typeof module === "object" && module.exports) module.exports = factory();
  else root.ConcordEngine = factory();
})(typeof self !== "undefined" ? self : this, function () {
  "use strict";

  var SQRT2 = Math.SQRT2, SQRTPI = Math.sqrt(Math.PI), SQRT2PI = Math.sqrt(2 * Math.PI);

  // ---------- special functions ----------
  function erfc(x) {
    if (x !== x) return NaN;
    if (x < 0) return 2 - erfc(-x);
    if (x < 2.5) {
      // erf(x) = 2/sqrt(pi) * exp(-x^2) * sum_n 2^n x^(2n+1) / (1*3*...*(2n+1)), all terms positive
      var x2 = x * x, term = x, sum = x;
      for (var n = 1; n < 500; n++) {
        term *= 2 * x2 / (2 * n + 1);
        sum += term;
        if (term < 1e-17 * sum) break;
      }
      return 1 - (2 / SQRTPI) * Math.exp(-x2) * sum;
    }
    // continued fraction x + (1/2)/(x + 1/(x + (3/2)/(x + ...))), modified Lentz
    var tiny = 1e-300, f = x, C = f, D = 0;
    for (var j = 1; j < 1000; j++) {
      var a = j / 2;
      D = x + a * D; if (D === 0) D = tiny;
      C = x + a / C; if (C === 0) C = tiny;
      D = 1 / D;
      var delta = C * D;
      f *= delta;
      if (Math.abs(delta - 1) < 1e-16) break;
    }
    return Math.exp(-x * x) / (SQRTPI * f);
  }
  function normCdf(x) { return 0.5 * erfc(-x / SQRT2); }
  function normSf(x) { return 0.5 * erfc(x / SQRT2); }
  function normPpf(p) {
    if (!(p > 0)) return p === 0 ? -Infinity : NaN;
    if (!(p < 1)) return p === 1 ? Infinity : NaN;
    var q = p < 0.5 ? p : 1 - p;               // solve the lower tail, then reflect
    var t = Math.sqrt(-2 * Math.log(q));
    var x = -(t - (2.515517 + 0.802853 * t + 0.010328 * t * t) /
                  (1 + 1.432788 * t + 0.189269 * t * t + 0.001308 * t * t * t));
    for (var i = 0; i < 5; i++) {            // Halley refinement on Phi(x) = q
      var u = (normCdf(x) - q) * SQRT2PI * Math.exp(x * x / 2);
      x = x - u / (1 + x * u / 2);
    }
    return p < 0.5 ? x : -x;
  }

  // ---------- small dense linear algebra ----------
  function zeros(r, c) { var M = []; for (var i = 0; i < r; i++) { M.push(new Array(c).fill(0)); } return M; }
  function inv(A) {
    var n = A.length, M = A.map(function (row, i) {
      var r = row.slice(); for (var k = 0; k < n; k++) r.push(i === k ? 1 : 0); return r;
    });
    for (var c = 0; c < n; c++) {
      var piv = c;
      for (var r = c + 1; r < n; r++) if (Math.abs(M[r][c]) > Math.abs(M[piv][c])) piv = r;
      if (Math.abs(M[piv][c]) < 1e-300) throw new Error("singular matrix");
      var tmp = M[c]; M[c] = M[piv]; M[piv] = tmp;
      var d = M[c][c];
      for (var k = 0; k < 2 * n; k++) M[c][k] /= d;
      for (var r2 = 0; r2 < n; r2++) {
        if (r2 === c) continue;
        var fct = M[r2][c];
        if (fct !== 0) for (var k2 = 0; k2 < 2 * n; k2++) M[r2][k2] -= fct * M[c][k2];
      }
    }
    return M.map(function (row) { return row.slice(n); });
  }
  function quad(w, M) { var s = 0; for (var i = 0; i < w.length; i++) for (var j = 0; j < w.length; j++) s += w[i] * M[i][j] * w[j]; return s; }

  // ---------- engine ----------
  function Engine(bundle) {
    this.b = bundle;
    this.scales = bundle.scales;
    this.J = bundle.scales.length;
    this.C = bundle.constructs;
    this.I = bundle.informants;
    this.K = this.C.length;
    this.S = this.I.length;
    this.L = this.K + this.S;
    var self = this;
    this.Lam = zeros(this.J, this.L);
    this.scales.forEach(function (s, j) {
      self.Lam[j][self.C.indexOf(s.construct)] = bundle.lam[j];
      self.Lam[j][self.K + self.I.indexOf(s.informant)] = bundle.gam[j];
    });
    var P0 = zeros(this.L, this.L);
    for (var i = 0; i < this.L; i++) for (var k = 0; k < this.L; k++) {
      P0[i][k] = (i < this.K && k < this.K) ? bundle.Phi[i][k] : (i === k ? 1 : 0);
    }
    this.P0 = P0;
    this.P0inv = inv(P0);
    this.w = new Array(this.L).fill(0);
    bundle.abi_constructs.forEach(function (c) { self.w[self.C.indexOf(c)] = 1 / bundle.abi_constructs.length; });
    this.tau = bundle.tau;
    this.pRefer = bundle.thresholds.refer;
    this.pRule = bundle.thresholds.rule_out;
    this.dcols = [];
    this.scales.forEach(function (s, j) { if (s.informant === "D") self.dcols.push(j); });
  }

  Engine.prototype.interp = function (x, u, F) {
    if (x <= u[0]) return F[0];
    if (x >= u[u.length - 1]) return F[F.length - 1];
    var lo = 0, hi = u.length - 1;
    while (hi - lo > 1) { var mid = (lo + hi) >> 1; if (u[mid] <= x) lo = mid; else hi = mid; }
    return F[lo] + (F[hi] - F[lo]) * (x - u[lo]) / (u[hi] - u[lo]);
  };

  // raw scale scores (NaN/null = not collected) -> oriented normal scores
  Engine.prototype.normalise = function (raw) {
    var self = this;
    return this.scales.map(function (s, j) {
      var v = raw[j];
      if (v === null || v === undefined || v !== v) return NaN;
      var nm = self.b.normalisers[s.column], n = nm.n;
      var p = self.interp(s.sign * v, nm.u, nm.F);
      p = Math.min(Math.max(p, 0.5 / n), 1 - 0.5 / n);
      return normPpf(p);
    });
  };

  // normal score -> raw scale value (inverse of normalise, for displaying estimates)
  Engine.prototype.denormalise = function (j, z) {
    var s = this.scales[j], nm = this.b.normalisers[s.column];
    var p = normCdf(z), F = nm.F, u = nm.u, v;
    if (p <= F[0]) v = u[0];
    else if (p >= F[F.length - 1]) v = u[u.length - 1];
    else {
      var lo = 0, hi = F.length - 1;
      while (hi - lo > 1) { var mid = (lo + hi) >> 1; if (F[mid] <= p) lo = mid; else hi = mid; }
      v = u[lo] + (u[hi] - u[lo]) * (p - F[lo]) / (F[hi] - F[lo]);
    }
    return s.sign * v;
  };

  Engine.prototype.observedIdx = function (z) {
    var o = []; for (var j = 0; j < this.J; j++) if (z[j] === z[j]) o.push(j); return o;
  };

  Engine.prototype.posteriorCov = function (o) {
    var L = this.L, A = this.P0inv.map(function (r) { return r.slice(); });
    if (o.length) {
      var self = this, PsiOO = o.map(function (a) { return o.map(function (b) { return self.b.Psi[a][b]; }); });
      var Pinv = inv(PsiOO);
      // A += LO^T Pinv LO
      for (var p = 0; p < L; p++) for (var q = 0; q < L; q++) {
        var s = 0;
        for (var a = 0; a < o.length; a++) {
          var la = this.Lam[o[a]][p]; if (la === 0) continue;
          for (var b = 0; b < o.length; b++) s += la * Pinv[a][b] * this.Lam[o[b]][q];
        }
        A[p][q] += s;
      }
      return { Sp: inv(A), Pinv: Pinv };
    }
    return { Sp: inv(A), Pinv: null };
  };

  Engine.prototype.posterior = function (z) {
    var o = this.observedIdx(z), r = this.posteriorCov(o), L = this.L, eta = new Array(L).fill(0);
    if (o.length) {
      var y = o.map(function (_, a) { var s = 0; for (var b = 0; b < o.length; b++) s += r.Pinv[a][b] * z[o[b]]; return s; });
      var g = new Array(L).fill(0);
      for (var p = 0; p < L; p++) { var s = 0; for (var a = 0; a < o.length; a++) s += this.Lam[o[a]][p] * y[a]; g[p] = s; }
      for (var p2 = 0; p2 < L; p2++) { var t = 0; for (var q = 0; q < L; q++) t += r.Sp[p2][q] * g[q]; eta[p2] = t; }
    }
    return { eta: eta, Sp: r.Sp, observed: o };
  };

  Engine.prototype.referProb = function (post) {
    var mean = 0; for (var i = 0; i < this.L; i++) mean += this.w[i] * post.eta[i];
    var sd = Math.sqrt(quad(this.w, post.Sp));
    return { p: normSf((this.tau - mean) / sd), mean: mean, sd: sd };
  };

  Engine.prototype.twoSettings = function (z) {
    var hasP = false, hasT = false, self = this;
    this.scales.forEach(function (s, j) { if (z[j] === z[j]) { if (s.informant === "P") hasP = true; if (s.informant === "T") hasT = true; } });
    return hasP && hasT;
  };

  Engine.prototype.decision = function (p, two) {
    if (p >= this.pRefer && two) return "refer";
    if (p <= this.pRule) return "rule_out";
    return "collect_more";
  };

  Engine.prototype.coboundaries = function (z, eta, removeOffsets) {
    if (removeOffsets === undefined) removeOffsets = true;
    var self = this, out = new Array(this.K).fill(NaN), raw = new Array(this.K).fill(NaN);
    this.C.forEach(function (c, k) {
      var t = {}, info = {}, ok = true;
      ["P", "T"].forEach(function (s) {
        if (!ok) return;
        var js = []; self.scales.forEach(function (sc, j) { if (sc.informant === s && sc.construct === c) js.push(j); });
        if (!js.length) { ok = false; return; }
        var I = 0, num = 0, si = self.K + self.I.indexOf(s);
        js.forEach(function (j) {
          if (z[j] !== z[j]) return;
          var lam = self.b.lam[j], psi = self.b.Psi[j][j];
          var zz = removeOffsets ? z[j] - self.b.gam[j] * eta[si] : z[j];
          I += lam * lam / psi; num += zz * lam / psi;
        });
        t[s] = I > 0 ? num / I : NaN; info[s] = I;
      });
      if (!ok) return;
      var d = t.T - t.P;
      raw[k] = d;
      out[k] = (info.T > 0 && info.P > 0) ? d / Math.sqrt(1 / info.T + 1 / info.P) : NaN;
    });
    return { dstd: out, delta: raw };
  };

  Engine.prototype.shift = function (post) {
    var iP = this.K + this.I.indexOf("P"), iT = this.K + this.I.indexOf("T"), Sp = post.Sp;
    var v = Sp[iP][iP] + Sp[iT][iT] - 2 * Sp[iP][iT];
    return (post.eta[iT] - post.eta[iP]) / Math.sqrt(Math.max(2 - v, 1e-6));
  };

  Engine.prototype.energy = function (dstd) {
    var s = 0; dstd.forEach(function (d) { if (d === d) s += d * d; }); return s;
  };

  Engine.prototype.groupKey = function (z, sex, race) {
    var hasD = false; this.dcols.forEach(function (j) { if (z[j] === z[j]) hasD = true; });
    var sx = sex === 1 ? "M" : sex === 2 ? "F" : "U";
    var rc = { 1: "WHITE", 2: "BLACK", 3: "HISP", 4: "HISP", 5: "ASIAN" }[race] || "OTHER";
    return (hasD ? "D" : "noD") + "|" + sx + "|" + rc;
  };

  Engine.prototype.mapGroup = function (key) {
    var cal = this.b.calibrator, small = cal.small, m = key;
    if (small.indexOf(key) >= 0) m = "OTHER|" + key.split("|")[0];
    if (cal.ref[m]) return m;
    var parts = m.split("|");
    return "ALL|" + (m.indexOf("OTHER|") === 0 ? parts[parts.length - 1] : parts[0]);
  };

  Engine.prototype.pvalue = function (key, stat, value) {
    var ref = this.b.calibrator.ref[this.mapGroup(key)];
    if (!ref) return NaN;
    var r = ref[stat], lo = 0, hi = r.length;
    while (lo < hi) { var mid = (lo + hi) >> 1; if (r[mid] < value) lo = mid + 1; else hi = mid; }  // searchsorted left
    return (1 + (r.length - lo)) / (r.length + 1);
  };

  Engine.prototype.abiVar = function (observedMask) {
    var o = []; for (var j = 0; j < this.J; j++) if (observedMask[j]) o.push(j);
    return quad(this.w, this.posteriorCov(o).Sp);
  };

  var RANK = {
    concord: { P: 0, T: 0, D: 0 },
    parent_first: { P: 0, T: 1, D: 2 },
    teacher_first: { T: 0, P: 1, D: 2 }
  };

  // one greedy step: best unobserved, available query under a policy
  Engine.prototype.bestQuery = function (observed, available, policy) {
    var rank = RANK[policy || "concord"], self = this, cand = [];
    for (var j = 0; j < this.J; j++) if (available[j] && !observed[j]) cand.push(j);
    if (!cand.length) return null;
    var top = Math.min.apply(null, cand.map(function (j) { return rank[self.scales[j].informant]; }));
    cand = cand.filter(function (j) { return rank[self.scales[j].informant] === top; });
    var base = this.abiVar(observed), best = cand[0], bestGain = -Infinity;
    cand.forEach(function (j) {
      var o = observed.slice(); o[j] = true;
      var g = base - self.abiVar(o);
      if (g > bestGain) { bestGain = g; best = j; }
    });
    return { j: best, gain: bestGain, frac: base > 0 ? bestGain / base : 0 };
  };

  Engine.prototype.queryOrder = function (available, policy) {
    var observed = new Array(this.J).fill(false), order = [], q;
    while ((q = this.bestQuery(observed, available, policy)) !== null) { observed[q.j] = true; order.push(q.j); }
    return order;
  };

  // replay a session in policy order using the child's scores as answers (proposal §7, G4)
  Engine.prototype.simulate = function (z, policy) {
    var available = z.map(function (v) { return v === v; });
    var order = this.queryOrder(available, policy), zz = new Array(this.J).fill(NaN), last = null;
    for (var t = 0; t < order.length; t++) {
      zz[order[t]] = z[order[t]];
      var post = this.posterior(zz), p = this.referProb(post).p, two = this.twoSettings(zz);
      last = p;
      if ((p >= this.pRefer && two) || p <= this.pRule) {
        return { final: p >= this.pRefer ? "refer" : "rule_out", used: t + 1, confident: true, order: order };
      }
    }
    return { final: last !== null && last >= 0.5 ? "refer" : "rule_out", used: order.length, confident: false, order: order };
  };

  // estimates (harmonic extension) for scales not observed, with 80% intervals in raw units
  Engine.prototype.estimates = function (z, post) {
    var self = this, out = {};
    for (var j = 0; j < this.J; j++) {
      if (z[j] === z[j]) continue;
      var mu = 0; for (var p = 0; p < this.L; p++) mu += this.Lam[j][p] * post.eta[p];
      var v = quad(this.Lam[j], post.Sp) + this.b.Psi[j][j], sd = Math.sqrt(v);
      var a = this.denormalise(j, mu - 1.2816 * sd), b = this.denormalise(j, mu + 1.2816 * sd);
      out[j] = { value: this.denormalise(j, mu), lo: Math.min(a, b), hi: Math.max(a, b) };
    }
    return out;
  };

  // ---------- gate v4 (port of concord/engine_v4.py): concern must show in both settings ----------
  var Z_ELEVATED = normPpf(0.75), Z_HIGH = normPpf(0.90), MIN_ABI_SCALES = 2;

  Engine.prototype.abiScales = function (informant) {
    var abi = this.b.abi_constructs, out = [];
    this.scales.forEach(function (s, j) { if (s.informant === informant && abi.indexOf(s.construct) >= 0) out.push(j); });
    return out;
  };

  Engine.prototype.marginalCov = function () {
    if (this._sig) return this._sig;
    var J = this.J, L = this.L, Lam = this.Lam, P0 = this.P0, Psi = this.b.Psi, S = zeros(J, J);
    for (var a = 0; a < J; a++) for (var b = 0; b < J; b++) {
      var s = Psi[a][b];
      for (var p = 0; p < L; p++) { if (Lam[a][p] === 0) continue; for (var q = 0; q < L; q++) s += Lam[a][p] * P0[p][q] * Lam[b][q]; }
      S[a][b] = s;
    }
    return (this._sig = S);
  };

  // mean z over a setting's observed ABI scales, rescaled to unit reference variance; NaN if none observed
  Engine.prototype.settingComposite = function (z, informant) {
    var sel = this.abiScales(informant).filter(function (j) { return z[j] === z[j]; });
    if (!sel.length) return NaN;
    var Sig = this.marginalCov(), v = 0, m = 0;
    sel.forEach(function (a) { m += z[a]; sel.forEach(function (b) { v += Sig[a][b]; }); });
    return (m / sel.length) / (Math.sqrt(v) / sel.length);
  };

  Engine.prototype.gateV4 = function (p, cp, ct, nAbi) {
    var two = cp === cp && ct === ct;
    var bothElevated = two && cp >= Z_ELEVATED && ct >= Z_ELEVATED;
    var high = cp >= Z_HIGH || ct >= Z_HIGH;   // comparisons with NaN are false
    var otherLow = two && Math.min(cp, ct) < Z_ELEVATED;
    var dec = "collect_more";
    if (two && ((p >= this.pRefer && !bothElevated) || (high && otherLow))) dec = "review";
    if (p >= this.pRefer && bothElevated) dec = "refer";
    if (p <= this.pRule && !high && nAbi >= MIN_ABI_SCALES) dec = "rule_out";
    return dec;
  };

  // the better one-informant-first order for this reference cohort (V3: joint orders cost too many contacts)
  Engine.prototype.defaultPolicy = function () {
    return { ecls2011: "teacher_first", ecls1998: "parent_first" }[this.b.id] || "concord";
  };

  Engine.prototype.gateFromZ = function (z) {
    var post = this.posterior(z), rp = this.referProb(post), cp = this.settingComposite(z, "P"), ct = this.settingComposite(z, "T");
    var abi = this.abiScales("P").concat(this.abiScales("T")), n = abi.filter(function (j) { return z[j] === z[j]; }).length;
    return { p: rp.p, cp: cp, ct: ct, nAbi: n, decision: this.gateV4(rp.p, cp, ct, n), abiRemaining: abi.filter(function (j) { return z[j] !== z[j]; }) };
  };

  // the same scores read by another reference engine, on the primary scales the two share
  Engine.prototype.crosswalkZ = function (z, other) {
    var out = new Array(other.J).fill(NaN), self = this;
    other.scales.forEach(function (s, j) {
      if (s.role !== "primary" || s.informant === "D") return;
      self.scales.forEach(function (t, i) { if (t.role === "primary" && t.informant === s.informant && t.construct === s.construct) out[j] = z[i]; });
    });
    return out;
  };

  // replay a session under gate v4, with the frozen answer-independent orders
  Engine.prototype.simulateV4 = function (z, policy) {
    var available = z.map(function (v) { return v === v; }), order = this.queryOrder(available, policy);
    var zz = new Array(this.J).fill(NaN), rounds = 0, last = null, g = null, self = this;
    var abiAvail = this.abiScales("P").concat(this.abiScales("T")).filter(function (j) { return available[j]; });
    for (var t = 0; t < order.length; t++) {
      var inf = self.scales[order[t]].informant;
      if (inf !== last) rounds++;
      last = inf;
      zz[order[t]] = z[order[t]];
      g = this.gateFromZ(zz);
      var abiDone = abiAvail.every(function (j) { return zz[j] === zz[j]; });
      if (g.decision === "refer" || g.decision === "rule_out" || (g.decision === "review" && abiDone)) {
        return { final: g.decision, used: t + 1, rounds: rounds, confident: true, order: order };
      }
    }
    var ended = g && g.decision === "review";
    return { final: ended ? "review" : "indeterminate", used: order.length, rounds: rounds, confident: !!ended, order: order };
  };

  // full one-screen assessment
  Engine.prototype.assess = function (raw, sex, race) {
    var z = this.normalise(raw), post = this.posterior(z), rp = this.referProb(post), two = this.twoSettings(z);
    var dec = this.decision(rp.p, two), cb = this.coboundaries(z, post.eta), self = this;
    var profile = this.C.map(function (c, k) {
      var th = post.eta[k], s = Math.sqrt(post.Sp[k][k]);
      return { construct: c, z: th, sd: s, percentile: 100 * normCdf(th), lo: 100 * normCdf(th - s), hi: 100 * normCdf(th + s) };
    });
    var key = this.groupKey(z, sex, race), res = {
      z: z, eta: post.eta, p: rp.p, mean: rp.mean, sd: rp.sd, two: two, decision: dec, profile: profile,
      dstd: cb.dstd, group: key, estimates: this.estimates(z, post)
    };
    var E = this.energy(cb.dstd), sh = this.shift(post);
    res.E = E; res.shift = sh;
    res.pE = this.pvalue(key, "E", E);
    res.pShift = this.pvalue(key, "shift2", sh * sh);
    var observed = z.map(function (v) { return v === v; });
    res.next = dec === "collect_more" ? this.bestQuery(observed, new Array(this.J).fill(true), "concord") : null;
    // gate v4: what the app shows. res.decision stays the frozen v2 decision, which the parity test checks.
    var gate = this.gateFromZ(z);
    if (gate.decision === "refer" || gate.decision === "rule_out") res.nextV4 = null;
    else if (gate.decision === "review") {
      var mask = new Array(this.J).fill(false); gate.abiRemaining.forEach(function (j) { mask[j] = true; });
      res.nextV4 = this.bestQuery(observed, mask, this.defaultPolicy());
    } else {
      res.nextV4 = this.bestQuery(observed, new Array(this.J).fill(true), this.defaultPolicy());
      if (!res.nextV4) gate.decision = "indeterminate";
    }
    res.gate = gate;
    res.gaps = cb.dstd.map(function (d, k) { return { construct: self.C[k], z: d }; })
      .filter(function (g) { return g.z === g.z && Math.abs(g.z) >= 1.645; });
    return res;
  };

  return { Engine: Engine, erfc: erfc, normCdf: normCdf, normSf: normSf, normPpf: normPpf, inv: inv };
});
