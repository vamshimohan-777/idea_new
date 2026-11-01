/* Concord app: UI for the validated engine (concord-engine.js). Everything runs in this browser. */
(function () {
  "use strict";
  var ENGINES = window.CONCORD_ENGINES, CE = window.ConcordEngine;
  var NICE = { ATT: "Attention", SC: "Self-control", SOC: "Social", EXT: "Externalizing", INT: "Internalizing" };
  var WHO = { P: "Parent", T: "Teacher", D: "Device task" };
  var POLICY = { concord: "Joint order across informants", parent_first: "Fixed order: parent first", teacher_first: "Fixed order: teacher first" };
  var DEC = {
    refer: "Refer for evaluation",
    rule_out: "No referral indicated for now",
    review: "Settings disagree: clinician review",
    collect_more: "Collect more before deciding",
    indeterminate: "Undetermined: use clinical judgement"
  };
  var S = { id: null, eng: null, vals: [], on: [], sex: 0, race: 0, caseId: "", token: token(), last: null, rows: [], guided: null };

  // ---------- helpers ----------
  function $(id) { return document.getElementById(id); }
  function h(tag, attrs, kids) {
    var e = document.createElement(tag);
    if (attrs) Object.keys(attrs).forEach(function (k) {
      var v = attrs[k];
      if (v === null || v === undefined || v === false) return;
      if (k === "class") e.className = v;
      else if (k === "text") e.textContent = v;
      else if (k.indexOf("on") === 0) e.addEventListener(k.slice(2), v);
      else e.setAttribute(k, v === true ? "" : v);
    });
    (kids || []).forEach(function (c) { if (c !== null && c !== undefined) e.appendChild(typeof c === "string" ? document.createTextNode(c) : c); });
    return e;
  }
  function svg(tag, attrs, kids) {
    var e = document.createElementNS("http://www.w3.org/2000/svg", tag);
    Object.keys(attrs || {}).forEach(function (k) { e.setAttribute(k, attrs[k]); });
    (kids || []).forEach(function (c) { if (c) e.appendChild(typeof c === "string" ? document.createTextNode(c) : c); });
    return e;
  }
  function txt(x, y, s, cls, anchor) { return svg("text", { x: x, y: y, class: "svgtext" + (cls ? " " + cls : ""), "text-anchor": anchor || "start" }, [s]); }
  function ordinal(n) { n = Math.round(n); var m = n % 100; return n + (m >= 11 && m <= 13 ? "th" : ({ 1: "st", 2: "nd", 3: "rd" }[n % 10] || "th")); }
  function pct(x) { return (100 * x).toFixed(x < 0.01 && x > 0 ? 2 : 1) + "%"; }
  function round(v, step) { var d = step < 1 ? 2 : 0; return Number(v.toFixed(d)); }
  function token() { var a = new Uint8Array(6); (window.crypto || window.msCrypto).getRandomValues(a); return Array.prototype.map.call(a, function (b) { return b.toString(16).padStart(2, "0"); }).join(""); }
  function b64e(obj) {
    var bytes = new TextEncoder().encode(JSON.stringify(obj)), s = "";
    bytes.forEach(function (b) { s += String.fromCharCode(b); });
    return btoa(s).replace(/\+/g, "-").replace(/\//g, "_").replace(/=+$/, "");
  }
  function b64d(str) {
    var s = str.trim().replace(/-/g, "+").replace(/_/g, "/"); while (s.length % 4) s += "=";
    var bin = atob(s), bytes = new Uint8Array(bin.length);
    for (var i = 0; i < bin.length; i++) bytes[i] = bin.charCodeAt(i);
    return JSON.parse(new TextDecoder().decode(bytes));
  }
  function copyText(el) {
    var v = el.value;
    if (navigator.clipboard && navigator.clipboard.writeText) navigator.clipboard.writeText(v).catch(function () { el.select(); document.execCommand("copy"); });
    else { el.select(); document.execCommand("copy"); }
  }
  function download(name, text, type) {
    var url = URL.createObjectURL(new Blob([text], { type: type }));
    var a = h("a", { href: url, download: name }); document.body.appendChild(a); a.click(); a.remove();
    setTimeout(function () { URL.revokeObjectURL(url); }, 1000);
  }
  function scales() { return S.eng.scales; }
  function rawVector(vals, on) {
    return (vals || S.vals).map(function (v, j) { var o = on ? on[j] : S.on[j]; return o && v !== null && v !== "" && isFinite(v) ? Number(v) : NaN; });
  }
  function rawForProblemPercentile(j, q) { return round(S.eng.denormalise(j, CE.normPpf(q / 100)), scales()[j].step); }

  // ---------- engine selection ----------
  function setEngine(id, keepValues) {
    S.id = id; S.eng = new CE.Engine(ENGINES[id]);
    try { localStorage.setItem("concord.engine", id); } catch (e) { /* storage may be unavailable */ }
    if (!keepValues) { S.vals = new Array(S.eng.J).fill(null); S.on = new Array(S.eng.J).fill(false); }
    $("engineSelect").value = id;
    $("engineFoot").textContent = "Engine: " + ENGINES[id].label;
    renderInformants(); update(); renderAbout(); renderGuidedIdle();
  }

  // ---------- informant cards ----------
  function renderInformants() {
    var box = $("informantCards"); box.innerHTML = ""; S.rows = [];
    ["P", "T", "D"].forEach(function (inf) {
      var idx = []; scales().forEach(function (s, j) { if (s.informant === inf) idx.push(j); });
      if (!idx.length) return;
      var count = h("span", { class: "tag" });
      var allBtn = h("button", { class: "ghost", type: "button", text: "Include all", onclick: function () {
        var anyOff = idx.some(function (j) { return !S.on[j]; });
        idx.forEach(function (j) { S.on[j] = anyOff; if (anyOff && S.vals[j] === null) S.vals[j] = round(scales()[j].p50, scales()[j].step); });
        syncRows(); update();
      } });
      var card = h("div", { class: "card", id: "card-" + inf }, [
        h("div", { class: "inf-head" }, [h("h2", {}, [h("span", { class: "dot " + inf }), WHO[inf]]), h("div", { class: "btnrow" }, [count, allBtn])])
      ]);
      idx.forEach(function (j) {
        var s = scales()[j];
        var cb = h("input", { type: "checkbox", id: "on-" + j, "aria-label": "Include " + WHO[inf] + " " + s.label });
        var range = h("input", { type: "range", min: s.min, max: s.max, step: s.step, id: "rng-" + j, "aria-label": s.label + " slider" });
        var num = h("input", { type: "number", min: s.min, max: s.max, step: s.step, id: "num-" + j, "aria-label": s.label + " value" });
        var est = h("div", { class: "est" });
        var row = h("div", { class: "scale", id: "row-" + j }, [
          cb, h("label", { class: "lbl", for: "num-" + j }, [s.label + " ", h("span", { class: "tag", text: NICE[s.construct] })]), num,
          h("div", { class: "sub", text: s.units + " · higher = " + s.higher_means + " · typical " + round(s.p10, s.step) + "–" + round(s.p90, s.step) }),
          range, est
        ]);
        cb.addEventListener("change", function () {
          S.on[j] = cb.checked;
          if (cb.checked && S.vals[j] === null) S.vals[j] = round(s.p50, s.step);
          syncRows(); update();
        });
        function setVal(v) { if (v === "" || !isFinite(v)) return; S.vals[j] = Number(v); S.on[j] = true; syncRows(j); update(); }
        range.addEventListener("input", function () { setVal(range.value); });
        num.addEventListener("change", function () { var v = Math.min(Math.max(Number(num.value), s.min), s.max); setVal(v); });
        card.appendChild(row);
        S.rows[j] = { row: row, cb: cb, range: range, num: num, est: est, count: count };
      });
      box.appendChild(card);
    });
    syncRows();
  }
  function syncRows(skip) {
    scales().forEach(function (s, j) {
      var r = S.rows[j]; if (!r) return;
      r.cb.checked = S.on[j];
      r.row.classList.toggle("off", !S.on[j]);
      var v = S.vals[j] === null ? s.p50 : S.vals[j];
      r.range.value = v;
      if (skip !== j) r.num.value = S.on[j] ? v : "";
    });
    ["P", "T", "D"].forEach(function (inf) {
      var idx = []; scales().forEach(function (s, j) { if (s.informant === inf) idx.push(j); });
      if (!idx.length) return;
      var n = idx.filter(function (j) { return S.on[j]; }).length;
      S.rows[idx[0]].count.textContent = n + " of " + idx.length + " collected";
    });
  }

  // ---------- assessment ----------
  function update() {
    var res = S.eng.assess(rawVector(), S.sex, S.race);
    S.last = res;
    scales().forEach(function (s, j) {
      var r = S.rows[j]; if (!r) return;
      var e = res.estimates[j];
      r.est.textContent = (!S.on[j] && e && res.eta && anyObserved()) ? "Estimated from the other reports: " + round(e.value, s.step) +
        " (80% range " + round(e.lo, s.step) + "–" + round(e.hi, s.step) + ")" : "";
    });
    renderResults(res);
  }
  function anyObserved() { return S.on.some(function (o, j) { return o && S.vals[j] !== null; }); }

  function renderResults(res) {
    var box = $("results"); box.innerHTML = "";
    if (!anyObserved()) {
      box.appendChild(h("div", { class: "card" }, [h("h2", { text: "Results" }),
        h("p", { text: "Enter scale scores from at least one informant, or load an example. Results update as you type." })]));
      return;
    }
    // decision banner
    var why, gate = res.gate, level = function (c) { if (c !== c) return "not collected"; var q = 100 * CE.normCdf(c); return q >= 99 ? "above the 99th percentile" : q < 1 ? "below the 1st percentile" : ordinal(q) + " percentile"; };
    if (gate.decision === "refer") why = "Both settings show concern, and the referral probability is at least 0.80.";
    else if (gate.decision === "rule_out") why = "The referral probability is at most 0.02 and no setting is high." + (res.two ? "" : " Only one setting has been heard, so this is provisional: the other setting has not been asked.");
    else if (gate.decision === "review") why = "One setting shows concern that the other does not. Concord does not settle this by averaging. A clinician should look at both reports.";
    else if (gate.decision === "indeterminate") why = "Every scale has been collected and the evidence stays between the thresholds. More forms will not settle this.";
    else if (!res.two) why = "Only one setting so far. Concord never refers on one setting. Add the " + (S.on.some(function (o, j) { return o && scales()[j].informant === "T"; }) ? "parent" : "teacher") + "'s report.";
    else why = "The referral probability is between the rule-out (0.02) and referral (0.80) thresholds.";
    var banner = h("div", { class: "banner " + gate.decision }, [
      h("div", { class: "verdict", text: DEC[gate.decision] }),
      h("div", { text: "P(refer) = " + res.p.toFixed(3) + " · parent report: " + level(gate.cp) + " · teacher report: " + level(gate.ct) }),
      h("p", { class: "hint", text: why }), gauge(res.p),
      h("p", { class: "hint", text: "Research prototype, not for clinical use. Tested only against a later teacher's rating, not a diagnosis. Decisions differ across subgroups in ways not yet explained." })
    ]);
    box.appendChild(banner);
    var second = secondOpinion(res);
    if (second) box.appendChild(second);
    // profile
    var prof = h("div", { class: "card" }, [h("h2", { text: "Reconciled profile: what both settings agree on" }),
      h("p", { class: "hint", text: "Percentile in the reference population, where higher means more difficulty. The band is ±1 SD of uncertainty." }), profileChart(res.profile)]);
    box.appendChild(prof);
    // consistency
    var cons = h("div", { class: "card" }, [h("h2", { text: "Consistency between informants" })]);
    if (res.two) {
      var ok = res.pE >= 0.10, shiftYes = res.pShift < 0.10;
      cons.appendChild(h("p", {}, [h("span", { class: "pill " + (ok ? "ok" : "warn"), text: ok ? "Consistent" : "Inconsistent" }),
        "  calibrated p = " + res.pE.toFixed(2)]));
      cons.appendChild(h("dl", { class: "kv" }, [
        h("dt", { text: "Informant-wide shift" }),
        h("dd", { text: shiftYes ? "Yes: the " + (res.shift > 0 ? "teacher" : "parent") + " rates everything higher (p = " + res.pShift.toFixed(2) + ")" : "None (p = " + res.pShift.toFixed(2) + ")" }),
        h("dt", { text: "Construct-specific gaps" }),
        h("dd", { text: res.gaps.length ? res.gaps.map(function (g) { return NICE[g.construct] + " (" + (g.z > 0 ? "teacher" : "parent") + " higher)"; }).join("; ") : "None beyond ±1.645 SD" })
      ]));
      cons.appendChild(gapChart(res.dstd));
      cons.appendChild(h("p", { class: "hint", text: "These are patterns only; Concord claims no cause. The flag is calibrated to a 10% false-flag rate in each sex × group." }));
    } else {
      cons.appendChild(h("p", { text: "Consistency needs both a parent report and a teacher report." }));
    }
    box.appendChild(cons);
    // next query
    var nextQ = res.nextV4;
    if (nextQ) {
      var s = scales()[nextQ.j];
      var nq = h("div", { class: "card next" }, [h("h2", { text: "Next best question" }),
        h("p", {}, [h("span", { class: "who", text: "Ask the " + WHO[s.informant] }), ": " + s.label + ". This cuts decision uncertainty by " + Math.round(100 * nextQ.frac) + "%."]),
        h("div", { class: "btnrow" }, [
          h("button", { type: "button", text: "Enter this score", onclick: function () { focusScale(nextQ.j); } }),
          h("button", { type: "button", class: "ghost", text: "Request it from the " + WHO[s.informant].toLowerCase(), onclick: function () {
            $("reqWho").value = s.informant === "D" ? "T" : s.informant; $("reqWhich").value = "next"; showTab("request"); makeRequest();
          } })
        ])]);
      box.appendChild(nq);
    }
    // export
    box.appendChild(h("div", { class: "card noprint" }, [h("h2", { text: "Export" }), h("div", { class: "btnrow" }, [
      h("button", { type: "button", text: "Download FHIR bundle (JSON)", onclick: exportFhir }),
      h("button", { type: "button", class: "ghost", text: "Print / save as PDF", onclick: function () { window.print(); } })
    ])]));
  }
  function focusScale(j) {
    S.on[j] = true; if (S.vals[j] === null) S.vals[j] = round(scales()[j].p50, scales()[j].step);
    syncRows(); update(); showTab("assess");
    var r = S.rows[j]; r.row.scrollIntoView({ behavior: "smooth", block: "center" }); r.num.focus(); r.num.select();
  }

  // ---------- charts ----------
  function gauge(p) {
    var W = 520, x = function (v) { return 10 + v * (W - 20); };
    return h("div", { class: "gauge" }, [svg("svg", { viewBox: "0 0 " + W + " 42", role: "img", "aria-label": "Referral probability " + p.toFixed(3) }, [
      svg("line", { x1: x(0), x2: x(1), y1: 18, y2: 18, class: "axis", "stroke-width": 6, "stroke-linecap": "round" }),
      svg("line", { x1: x(0.02), x2: x(0.02), y1: 8, y2: 28, class: "thresh" }),
      svg("line", { x1: x(0.8), x2: x(0.8), y1: 8, y2: 28, class: "thresh" }),
      svg("circle", { cx: x(Math.min(Math.max(p, 0), 1)), cy: 18, r: 7, class: "mark" + (p >= 0.8 ? " high" : "") }),
      txt(x(0.02), 40, "rule out ≤ 0.02", "", "start"), txt(x(0.8), 40, "refer ≥ 0.80", "", "middle"), txt(x(1), 40, "1", "", "end")
    ])]);
  }
  // the same scores under the other reference engine: if they differ, the answer depends on the reference population
  function secondOpinion(res) {
    var ids = Object.keys(ENGINES).filter(function (k) { return k !== S.id; });
    if (!ids.length || !res.two) return null;
    var other = new CE.Engine(ENGINES[ids[0]]), g = other.gateFromZ(S.eng.crosswalkZ(res.z, other));
    var open = function (d) { return d === "collect_more" || d === "indeterminate" ? "open" : d; };
    var same = open(g.decision) === open(res.gate.decision);
    return h("div", { class: "card", id: "secondOpinion" }, [h("h2", { text: "Same scores, other reference cohort" }),
      h("p", { text: ENGINES[ids[0]].label + ": " + DEC[g.decision] + " (P(refer) = " + g.p.toFixed(3) + ", shared rating scales only)." }),
      h("p", { class: "hint", text: same ? "The two reference cohorts lead to the same decision on these scores." : "The two reference cohorts lead to different decisions on these scores. Treat this result as dependent on the reference population." })]);
  }
  function profileChart(profile) {
    var W = 520, rowH = 30, L = 110, R = 60, x = function (v) { return L + v / 100 * (W - L - R); };
    var kids = [svg("line", { x1: x(0), x2: x(100), y1: profile.length * rowH + 2, y2: profile.length * rowH + 2, class: "axis" })];
    [0, 50, 90, 100].forEach(function (t) { kids.push(txt(x(t), profile.length * rowH + 16, String(t), "", "middle")); });
    kids.push(svg("line", { x1: x(90), x2: x(90), y1: 0, y2: profile.length * rowH, class: "thresh" }));
    profile.forEach(function (p, i) {
      var y = i * rowH + rowH / 2;
      kids.push(txt(0, y + 4, NICE[p.construct], "ink"));
      kids.push(svg("line", { x1: x(0), x2: x(100), y1: y, y2: y, class: "axis" }));
      kids.push(svg("rect", { x: x(p.lo), y: y - 7, width: Math.max(x(p.hi) - x(p.lo), 2), height: 14, rx: 4, class: "bandrect" }));
      kids.push(svg("circle", { cx: x(p.percentile), cy: y, r: 6, class: "mark" + (p.percentile >= 90 ? " high" : "") }));
      kids.push(txt(W, y + 4, ordinal(p.percentile), "ink", "end"));
    });
    return h("div", { class: "chart" }, [svg("svg", { viewBox: "0 0 " + W + " " + (profile.length * rowH + 22), role: "img", "aria-label": "Reconciled profile" }, kids)]);
  }
  function gapChart(dstd) {
    var W = 520, rowH = 26, L = 110, R = 10, lim = 4, mid = L + (W - L - R) / 2, sc = (W - L - R) / 2 / lim;
    var kids = [svg("line", { x1: mid, x2: mid, y1: 0, y2: dstd.length * rowH, class: "axis" }),
      svg("line", { x1: mid - 1.645 * sc, x2: mid - 1.645 * sc, y1: 0, y2: dstd.length * rowH, class: "thresh" }),
      svg("line", { x1: mid + 1.645 * sc, x2: mid + 1.645 * sc, y1: 0, y2: dstd.length * rowH, class: "thresh" }),
      txt(L, dstd.length * rowH + 14, "← parent rates higher", "", "start"), txt(W - R, dstd.length * rowH + 14, "teacher rates higher →", "", "end")];
    dstd.forEach(function (d, i) {
      var y = i * rowH + rowH / 2;
      kids.push(txt(0, y + 4, NICE[S.eng.C[i]], "ink"));
      if (d === d) {
        var v = Math.max(-lim, Math.min(lim, d)), x0 = v >= 0 ? mid : mid + v * sc;
        kids.push(svg("rect", { x: x0, y: y - 6, width: Math.max(Math.abs(v) * sc, 1), height: 12, rx: 3, class: "gapbar " + (v >= 0 ? "T" : "P") }));
      } else kids.push(txt(mid + 6, y + 4, "n/a"));
    });
    return h("div", { class: "chart" }, [svg("svg", { viewBox: "0 0 " + W + " " + (dstd.length * rowH + 20), role: "img", "aria-label": "Teacher minus parent gaps by construct" }, kids)]);
  }

  // ---------- examples ----------
  function loadExample(kind) {
    var lv = function (s) {
      var abi = ["ATT", "SC", "EXT"].indexOf(s.construct) >= 0;
      if (kind === "typical") return 35;
      if (kind === "teacher") return s.informant === "T" ? (abi ? 97 : 45) : s.informant === "P" ? 40 : 50;
      if (kind === "both") return s.informant === "D" ? 70 : (abi ? (s.informant === "T" ? 97 : 95) : 60);
      if (kind === "parentonly") return s.informant === "T" ? null : (s.informant === "P" ? 90 : 60);
      return 50;
    };
    scales().forEach(function (s, j) {
      var q = lv(s);
      S.on[j] = q !== null; S.vals[j] = q === null ? null : rawForProblemPercentile(j, q);
    });
    S.caseId = S.caseId || "EXAMPLE"; $("caseId").value = S.caseId;
    syncRows(); update();
  }

  // ---------- exports ----------
  function exportFhir() {
    var res = S.last, pid = "child-" + S.token, now = new Date().toISOString();
    var obs = function (code, display, value) {
      return { resource: Object.assign({ resourceType: "Observation", status: "preliminary", effectiveDateTime: now,
        code: { coding: [{ system: "urn:concord:observation", code: code, display: display }] },
        subject: { reference: "Patient/" + pid }, device: { reference: "Device/concord-" + S.id } }, value) };
    };
    var entries = [
      { resource: { resourceType: "Patient", id: pid, identifier: [{ system: "urn:concord:case", value: S.caseId || pid }] } },
      { resource: { resourceType: "Device", id: "concord-" + S.id, deviceName: [{ name: "Concord engine: " + ENGINES[S.id].label, type: "model-name" }], version: [{ value: "1.1" }] } }
    ];
    res.profile.forEach(function (p) {
      entries.push(obs("construct-" + p.construct, NICE[p.construct] + " (reconciled across informants)", {
        valueQuantity: { value: Number(p.percentile.toFixed(1)), unit: "percentile" },
        component: [{ code: { text: "posterior mean (z)" }, valueQuantity: { value: Number(p.z.toFixed(4)) } },
          { code: { text: "posterior SD" }, valueQuantity: { value: Number(p.sd.toFixed(4)) } }] }));
    });
    entries.push(obs("referral-probability", "Probability that the attention-behaviour index exceeds the referral threshold", { valueQuantity: { value: Number(res.p.toFixed(4)), unit: "probability" } }));
    entries.push(obs("decision", "Gated decision (a referral needs concern in both settings)", { valueCodeableConcept: { coding: [{ system: "urn:concord:decision", code: res.gate.decision, display: DEC[res.gate.decision] }] } }));
    if (res.two) entries.push(obs("consistency", "Cross-informant consistency (calibrated p)", { valueQuantity: { value: Number(res.pE.toFixed(4)), unit: "p" } }));
    scales().forEach(function (s, j) {
      if (S.on[j] && S.vals[j] !== null) entries.push(obs("input-" + s.column, WHO[s.informant] + ": " + s.label, { valueQuantity: { value: Number(S.vals[j]) } }));
    });
    download("concord-" + (S.caseId || "case") + "-fhir.json", JSON.stringify({ resourceType: "Bundle", type: "collection", timestamp: now, entry: entries }, null, 2), "application/fhir+json");
  }
  function exportCase() {
    var data = { app: "concord", v: 1, engine: S.id, caseId: S.caseId, sex: S.sex, race: S.race,
      values: scales().map(function (s, j) { return S.on[j] ? S.vals[j] : null; }) };
    download("concord-case-" + (S.caseId || "untitled") + ".json", JSON.stringify(data, null, 2), "application/json");
  }
  function importCase(file) {
    var fr = new FileReader();
    fr.onload = function () {
      try {
        var d = JSON.parse(fr.result);
        if (d.app !== "concord" || !ENGINES[d.engine]) throw new Error("not a Concord case file");
        setEngine(d.engine);
        S.caseId = d.caseId || ""; S.sex = d.sex || 0; S.race = d.race || 0;
        $("caseId").value = S.caseId; $("sex").value = String(S.sex); $("race").value = String(S.race);
        d.values.forEach(function (v, j) { S.on[j] = v !== null; S.vals[j] = v; });
        syncRows(); update();
      } catch (e) { alert("Could not open this file: " + e.message); }
    };
    fr.readAsText(file);
  }

  // ---------- guided session ----------
  function renderGuidedIdle() {
    S.guided = null;
    $("guidedStep").innerHTML = "";
    $("guidedSide").innerHTML = "";
    $("guidedSide").appendChild(h("div", { class: "card" }, [h("h2", { text: "How it decides whom to ask" }),
      h("p", { text: "Concord asks the informant who tells it most for this reference cohort first, and goes to the other only if needed. Within an informant it asks the scale that most reduces uncertainty about the decision. The order is fixed for each reference cohort: it does not change with the answers, only with which forms are available." }),
      h("p", { class: "hint", text: "On real data, mixing informants saved 2.2% (2011) and 0.9% (1998) of scales, for 2.15 and 0.71 more contacts per child. That did not justify the extra contacts, so one informant goes first. Replay compares the orders." })]));
  }
  function startGuided() {
    var J = S.eng.J;
    S.guided = { observed: new Array(J).fill(false), available: new Array(J).fill(true), vals: new Array(J).fill(null), history: [], done: false };
    stepGuided();
  }
  function guidedAssess() {
    var G = S.guided;
    return S.eng.assess(G.vals.map(function (v) { return v === null ? NaN : v; }), S.sex, S.race);
  }
  function stepGuided() {
    var G = S.guided, q = S.eng.bestQuery(G.observed, G.available, S.eng.defaultPolicy());
    var box = $("guidedStep"); box.innerHTML = "";
    if (!q || G.done) { finishGuided(!q); return; }
    var s = scales()[q.j];
    var num = h("input", { type: "number", min: s.min, max: s.max, step: s.step, id: "guidedVal", "aria-label": s.label + " value" });
    var range = h("input", { type: "range", min: s.min, max: s.max, step: s.step, value: s.p50, "aria-label": s.label + " slider" });
    range.addEventListener("input", function () { num.value = range.value; });
    num.addEventListener("input", function () { range.value = num.value; });
    box.appendChild(h("div", { class: "card next" }, [
      h("h2", { text: "Question " + (G.history.filter(function (x) { return !x.skipped; }).length + 1) }),
      h("p", {}, [h("span", { class: "who", text: "Ask the " + WHO[s.informant] }), ": " + s.label + "."]),
      h("p", { class: "hint", text: s.units + " · higher = " + s.higher_means + " · typical " + round(s.p10, s.step) + "–" + round(s.p90, s.step) + " · this question cuts decision uncertainty by " + Math.round(100 * q.frac) + "%" }),
      h("div", { class: "scale" }, [h("span"), range, num]),
      h("div", { class: "btnrow" }, [
        h("button", { type: "button", text: "Record answer", onclick: function () {
          var v = Number(num.value); if (num.value === "" || !isFinite(v)) { num.focus(); return; }
          v = Math.min(Math.max(v, s.min), s.max);
          G.vals[q.j] = v; G.observed[q.j] = true;
          var r = guidedAssess();
          G.history.push({ j: q.j, value: v, p: r.p, decision: r.gate.decision });
          var abiLeft = r.gate.abiRemaining.some(function (j) { return G.available[j]; });
          if (r.gate.decision === "refer" || r.gate.decision === "rule_out" || (r.gate.decision === "review" && !abiLeft)) G.done = true;
          stepGuided();
        } }),
        h("button", { type: "button", class: "ghost", text: "Not available", onclick: function () {
          G.available[q.j] = false; G.history.push({ j: q.j, skipped: true }); stepGuided();
        } })
      ])
    ]));
    renderGuidedSide();
    num.focus();
  }
  function renderGuidedSide(final) {
    var G = S.guided, side = $("guidedSide"); side.innerHTML = "";
    var asked = G.history.filter(function (x) { return !x.skipped; });
    var r = asked.length ? guidedAssess() : null;
    var by = { P: 0, T: 0, D: 0 }; asked.forEach(function (x) { by[scales()[x.j].informant]++; });
    var card = h("div", { class: "card" }, [h("h2", { text: final ? "Session result" : "So far" })]);
    if (r) card.appendChild(h("div", { class: "banner " + r.gate.decision }, [h("div", { class: "verdict", text: DEC[r.gate.decision] }), h("div", { text: "P(refer) = " + r.p.toFixed(3) }), gauge(r.p)]));
    card.appendChild(h("p", { text: asked.length + " question(s) asked, out of " + S.eng.J + " possible: parent " + by.P + ", teacher " + by.T + (S.eng.dcols.length ? ", device " + by.D : "") + "." }));
    if (G.history.length) card.appendChild(h("ol", { class: "history" }, G.history.map(function (x) {
      var s = scales()[x.j];
      return h("li", { text: WHO[s.informant] + " · " + s.label + (x.skipped ? ": not available" : ": " + x.value + "  →  P(refer) " + x.p.toFixed(3)) });
    })));
    if (final && asked.length) card.appendChild(h("button", { type: "button", text: "Copy answers into the Assess tab", onclick: function () {
      scales().forEach(function (s, j) { S.on[j] = S.guided.observed[j]; S.vals[j] = S.guided.observed[j] ? S.guided.vals[j] : null; });
      syncRows(); update(); showTab("assess");
    } }));
    side.appendChild(card);
  }
  function finishGuided(exhausted) {
    var box = $("guidedStep"); box.innerHTML = "";
    box.appendChild(h("div", { class: "card" }, [h("h2", { text: exhausted ? "No more questions available" : "Confident decision reached" }),
      h("p", { text: exhausted ? "Every available scale has been asked. If the result is still open, more forms will not settle it: use clinical judgement." : "Concord stopped when the gate was met. A referral needs P ≥ 0.80 and concern in both settings. No referral needs P ≤ 0.02, at least two rated scales and no high setting. A disagreement goes to a clinician once both settings' attention and behaviour scales are in." }),
      h("button", { type: "button", class: "ghost", text: "Start again", onclick: startGuided })]));
    renderGuidedSide(true);
  }
  function replayCase() {
    var z = S.eng.normalise(rawVector());
    if (!z.some(function (v) { return v === v; })) { alert("Enter some scores on the Assess tab first, or load an example."); return; }
    var box = $("guidedStep"), side = $("guidedSide"); box.innerHTML = ""; side.innerHTML = "";
    var rows = ["concord", "parent_first", "teacher_first"].map(function (pol) {
      var sim = S.eng.simulateV4(z, pol);
      return h("tr", {}, [h("td", { text: POLICY[pol] }), h("td", { text: String(sim.used) }), h("td", { text: String(sim.rounds) }), h("td", { text: DEC[sim.final] })]);
    });
    box.appendChild(h("div", { class: "card" }, [h("h2", { text: "Replay of the current case" }),
      h("p", { class: "hint", text: "Each policy asks scales one at a time, using this case's scores as the answers, until the gate is met. Contacts counts how many times the session has to go to a different informant." }),
      h("table", {}, [h("thead", {}, [h("tr", {}, [h("th", { text: "Policy" }), h("th", { text: "Questions" }), h("th", { text: "Contacts" }), h("th", { text: "Decision" })])]), h("tbody", {}, rows)])]));
    var sim = S.eng.simulateV4(z, S.eng.defaultPolicy());
    side.appendChild(h("div", { class: "card" }, [h("h2", { text: "Default question order: " + POLICY[S.eng.defaultPolicy()] }),
      h("ol", { class: "history" }, sim.order.map(function (j, t) {
        var s = scales()[j];
        return h("li", { text: WHO[s.informant] + " · " + s.label + (t + 1 === sim.used ? "  ← decision reached" : t + 1 > sim.used ? " (not needed)" : "") });
      }))]));
  }

  // ---------- request / reply ----------
  function makeRequest() {
    var who = $("reqWho").value, which = $("reqWhich").value, idx = [];
    if (which === "next") {
      var nx = S.last && S.last.nextV4;
      if (!nx) { $("reqCode").value = ""; $("reqCode").placeholder = "No next question: the current decision is already confident. Choose 'All'."; return; }
      who = scales()[nx.j].informant; idx = [nx.j]; $("reqWho").value = who === "D" ? "T" : who;
    } else scales().forEach(function (s, j) { if (s.informant === who) idx.push(j); });
    $("reqCode").value = b64e({ t: "concord-req", v: 1, e: S.id, i: who, s: idx, c: S.token });
  }
  function importReply() {
    var msg = $("replyMsg");
    try {
      var d = b64d($("replyIn").value);
      if (d.t !== "concord-reply") throw new Error("this is not a reply code");
      if (d.e !== S.id) throw new Error("the reply is for a different reference engine");
      if (d.c !== S.token) msg.textContent = "Note: this reply was made for a different request token. Imported anyway; check it belongs to this child.";
      else msg.textContent = "";
      var n = 0;
      Object.keys(d.vals).forEach(function (k) { var j = Number(k); if (j >= 0 && j < S.eng.J) { S.vals[j] = Number(d.vals[k]); S.on[j] = true; n++; } });
      syncRows(); update();
      msg.textContent = (msg.textContent ? msg.textContent + " " : "") + "Imported " + n + " scale score(s) from the " + WHO[d.i].toLowerCase() + ".";
    } catch (e) { msg.textContent = "Could not import: " + e.message; }
  }
  function openInformantForm(code) {
    var box = $("informantForm"); box.innerHTML = "";
    try {
      var d = b64d(code);
      if (d.t !== "concord-req" || !ENGINES[d.e]) throw new Error("this is not a Concord request code");
      var eng = ENGINES[d.e], inputs = {};
      box.appendChild(h("p", { text: "You have been asked for " + d.s.length + " " + (d.s.length === 1 ? "score" : "scores") + " as the child's " + WHO[d.i].toLowerCase() + ". Enter the scale scores from your form. Nothing here is uploaded." }));
      d.s.forEach(function (j) {
        var s = eng.scales[j];
        var num = h("input", { type: "number", min: s.min, max: s.max, step: s.step, "aria-label": s.label });
        inputs[j] = num;
        box.appendChild(h("div", { class: "scale" }, [h("span"), h("label", { class: "lbl", text: s.label }), num, h("div", { class: "sub", text: s.units + " · range " + s.min + "–" + s.max })]));
      });
      var out = h("textarea", { rows: 3, readonly: true, placeholder: "Your reply code appears here" });
      box.appendChild(h("button", { type: "button", text: "Create reply code", onclick: function () {
        var vals = {};
        Object.keys(inputs).forEach(function (j) { var v = inputs[j].value; if (v !== "" && isFinite(v)) vals[j] = Math.min(Math.max(Number(v), eng.scales[j].min), eng.scales[j].max); });
        out.value = b64e({ t: "concord-reply", v: 1, e: d.e, i: d.i, c: d.c, vals: vals });
      } }));
      box.appendChild(h("label", { class: "field" }, ["Reply code (send this back)", out]));
      box.appendChild(h("button", { type: "button", class: "ghost", text: "Copy reply code", onclick: function () { copyText(out); } }));
    } catch (e) { box.appendChild(h("p", { class: "hint", text: "Could not open: " + e.message })); }
  }

  // ---------- about ----------
  function renderAbout() {
    var b = ENGINES[S.id], v = b.validation, box = $("about"); box.innerHTML = "";
    var f = b.fit, w = v.whom_to_ask, a = v.adhd_medication_auc;
    var fixedName = { parent_first: "parent first", teacher_first: "teacher first" };
    var orStr = v.flag_decision_change_or.map(function (x) { return x.toFixed(2); }).join(" and ");
    box.appendChild(h("div", { class: "grid" }, [
      h("div", { class: "col" }, [
        h("div", { class: "card" }, [h("h2", { text: "What Concord does" }),
          h("p", { text: "Concord combines parent, teacher and device-task scale scores about a child into one profile of what both settings agree on. Then:" }),
          h("ul", {}, [h("li", { text: "it shows where and how the informants disagree;" }),
            h("li", { text: "it never refers on evidence from a single setting;" }),
            h("li", { text: "it picks the next question, and which informant to ask, that would most reduce decision uncertainty." })]),
          h("p", { class: "hint", text: "Intended use: decision support for referral to a full evaluation of kindergarten-age children. It is not a diagnosis. It is validated only against the US reference cohorts below." })]),
        h("div", { class: "card" }, [h("h2", { text: "This reference engine" }), h("dl", { class: "kv" }, [
          h("dt", { text: "Population" }), h("dd", { text: b.cohort + ", " + b.wave_label }),
          h("dt", { text: "Scales" }), h("dd", { text: b.scales.length + " (" + ["P", "T", "D"].filter(function (i) { return b.scales.some(function (s) { return s.informant === i; }); }).map(function (i) { return WHO[i].toLowerCase(); }).join(", ") + ")" }),
          h("dt", { text: "Model fit" }), h("dd", { text: "n = " + f.n_complete.toLocaleString() + ", CFI " + f.cfi.toFixed(3) + ", RMSEA " + f.rmsea.toFixed(3) + ", SRMR " + f.srmr.toFixed(3) })
        ])]),
        h("div", { class: "card" }, [h("h2", { text: "Privacy and instruments" }),
          h("p", { text: "Everything runs in this browser, and nothing is uploaded. Request and reply codes carry scale scores only: no names and no item answers." }),
          h("p", { class: "hint", text: "Scale scores must come from properly licensed instruments. Concord does not reproduce copyrighted items." })])
      ]),
      h("div", { class: "col" }, [
        h("div", { class: "card" }, [h("h2", { text: "Validation on this cohort (held-out data)" }), h("table", {}, [h("tbody", {}, [
          h("tr", {}, [h("th", { text: "Single-setting safety" }), h("td", { text: "Unsafe rule-outs: " + pct(v.single_setting_safety.unsafe_ruleouts) + ". Agreement of confident decisions: " + pct(v.single_setting_safety.agreement_confident) + ". The reference is this model's own full-data decision, not a clinical outcome." })]),
          h("tr", {}, [h("th", { text: "Choosing whom to ask" }), h("td", { text: "Concord needed " + w.concord_queries.toFixed(2) + " questions, against " + w.best_fixed_queries.toFixed(2) + " for the better fixed order (" + fixedName[w.best_fixed] + ") and " + w.worse_fixed_queries.toFixed(2) + " for the worse one. 95% CI of the saving: " + w.diff_ci95.map(function (x) { return x.toFixed(3); }).join(" to ") + ". Agreement: " + pct(w.agreement) + "." })]),
          h("tr", {}, [h("th", { text: "Relative-age positive control" }), h("td", { text: "Teacher-minus-parent gradient, one-sided p = " + v.relative_age.spring_k_p.toPrecision(2) + " (spring K) and " + v.relative_age.fall_k_p.toPrecision(2) + " (fall K)." })]),
          h("tr", {}, [h("th", { text: "Flag and later decision changes" }), h("td", { text: "Adjusted OR " + orStr + ". Not claimed: this replicated in one cohort only." })]),
          h("tr", {}, [h("th", { text: "Later ADHD medication (descriptive)" }), h("td", { text: "AUC: Concord " + a.concord_all.toFixed(2) + ", parent only " + a.parent_only.toFixed(2) + ", teacher only " + a.teacher_only.toFixed(2) + ". " + v.adhd_positives + " cases." })])
        ])])]),
        h("div", { class: "card" }, [h("h2", { text: "Claims, across both reference cohorts" }), h("table", {}, [h("tbody", {}, [
          ["Reconciled index beats a simple parent-teacher average", "not supported", "status-no"],
          ["Current gate moves the right children, on a later teacher's rating", "supported in both", "status-ok"],
          ["Parent-only rule-outs are lower-risk on that rating", "supported, but not \"safe\"", "status-ok"],
          ["Decisions are comparable across subgroups", "not supported", "status-no"],
          ["Decisions do not depend on the reference cohort", "not supported (63–64% same)", "status-no"],
          ["Mixing informants is worth its extra contacts", "not supported", "status-no"],
          ["Teacher-minus-parent gradient with relative age", "1998 yes; 2011 not after correction", "status-no"],
          ["Flag rate is 10% in each sex × group subgroup", "true by construction", "status-ok"],
          ["Flag predicts later decision changes", "not supported", "status-no"]
        ].map(function (c) { return h("tr", {}, [h("td", { text: c[0] }), h("td", { class: c[2], text: c[1] })]); }))])]),
        h("div", { class: "card" }, [h("h2", { text: "Limitations" }), h("ul", {}, [
          h("li", { text: "The outcomes are ratings and parent-reported medication, not clinical diagnoses." }),
          h("li", { text: "A Gaussian model on ordinal scales. Queries are whole scales, not items." }),
          h("li", { text: "Input scores are on the ECLS-K scales, which clinics do not normally have. No crosswalk from Vanderbilt, SNAP-IV or Conners has been validated." }),
          h("li", { text: "The per-cohort validation table on this page reports the earlier gate. The claims table reports the current gate (proposal §19.6). In 1998, parent-only rule-outs still held 35.5% of children a later teacher rated in the top decile." }),
          h("li", { text: "In the 2011 engine, device-task scores are raw (not age-normed)." }),
          h("li", { text: "Validated only on US kindergartners (cohorts from 1998–99 and 2010–11)." })])])
      ])
    ]));
  }

  // ---------- tabs and wiring ----------
  function showTab(name) {
    ["assess", "guided", "request", "about"].forEach(function (t) {
      $("tab-" + t).hidden = t !== name;
      $("tabbtn-" + t).setAttribute("aria-selected", t === name ? "true" : "false");
    });
  }
  function init() {
    var sel = $("engineSelect");
    Object.keys(ENGINES).forEach(function (id) { sel.appendChild(h("option", { value: id, text: ENGINES[id].label })); });
    sel.addEventListener("change", function () { setEngine(sel.value); });
    ["assess", "guided", "request", "about"].forEach(function (t) { $("tabbtn-" + t).addEventListener("click", function () { showTab(t); }); });
    $("caseId").addEventListener("input", function (e) { S.caseId = e.target.value.slice(0, 40); });
    $("sex").addEventListener("change", function (e) { S.sex = Number(e.target.value); update(); });
    $("race").addEventListener("change", function (e) { S.race = Number(e.target.value); update(); });
    $("exampleSelect").addEventListener("change", function (e) { if (e.target.value) loadExample(e.target.value); e.target.value = ""; });
    $("clearBtn").addEventListener("click", function () { S.vals = new Array(S.eng.J).fill(null); S.on = new Array(S.eng.J).fill(false); syncRows(); update(); });
    $("exportCaseBtn").addEventListener("click", exportCase);
    $("importCase").addEventListener("change", function (e) { if (e.target.files[0]) importCase(e.target.files[0]); e.target.value = ""; });
    $("guidedStart").addEventListener("click", startGuided);
    $("guidedReplay").addEventListener("click", replayCase);
    $("reqMake").addEventListener("click", makeRequest);
    $("reqCopy").addEventListener("click", function () { copyText($("reqCode")); });
    $("replyImport").addEventListener("click", importReply);
    $("informantOpen").addEventListener("click", function () { openInformantForm($("informantReq").value); });
    var start = "ecls2011";
    try { var saved = localStorage.getItem("concord.engine"); if (saved && ENGINES[saved]) start = saved; } catch (e) { /* ignore */ }
    setEngine(start);
    var m = /[?&]req=([^&]+)/.exec(location.search);
    if (m) { $("informantReq").value = decodeURIComponent(m[1]); showTab("request"); openInformantForm($("informantReq").value); }
  }
  window.ConcordApp = { state: S, loadExample: loadExample, showTab: showTab, startGuided: startGuided, replayCase: replayCase, makeRequest: makeRequest, openInformantForm: openInformantForm };
  init();
})();
