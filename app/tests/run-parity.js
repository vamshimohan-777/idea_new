// Parity test: JavaScript engine vs Python reference outputs (node app/tests/run-parity.js)
"use strict";
const path = require("path");
const engines = require(path.join(__dirname, "..", "engine-data.js"));
const { Engine } = require(path.join(__dirname, "..", "concord-engine.js"));
const T = require(path.join(__dirname, "parity-vectors.js"));

const tol = 1e-6;
let worst = {}, mismatches = [], total = 0;
function track(name, a, b) {
  if ((a === null || a !== a) && (b === null || b !== b)) return;
  const d = Math.abs(a - b);
  worst[name] = Math.max(worst[name] || 0, d);
}
for (const id of Object.keys(T)) {
  const eng = new Engine(engines[id]);
  const { cases, orders_all_available } = T[id];
  for (const pol of Object.keys(orders_all_available)) {
    const got = eng.queryOrder(new Array(eng.J).fill(true), pol);
    if (JSON.stringify(got) !== JSON.stringify(orders_all_available[pol])) mismatches.push(`${id} order ${pol}: ${got} vs ${orders_all_available[pol]}`);
  }
  cases.forEach((c, i) => {
    total++;
    const raw = c.raw.map(v => (v === null ? NaN : v));
    const r = eng.assess(raw, c.sex, c.race);
    r.z.forEach((v, j) => track("z", v, c.z[j] === null ? NaN : c.z[j]));
    r.eta.forEach((v, j) => track("eta", v, c.eta[j]));
    track("p_refer", r.p, c.p_refer);
    track("sd", r.sd, c.sd);
    r.dstd.forEach((v, k) => track("dstd", v, c.dstd[k] === null ? NaN : c.dstd[k]));
    track("E", r.E, c.E);
    track("shift", r.shift, c.shift);
    track("pE", r.pE, c.pE);
    track("pS", r.pShift, c.pS);
    if (r.decision !== c.decision) mismatches.push(`${id}#${i} decision ${r.decision} vs ${c.decision}`);
    if (r.two !== c.two_settings) mismatches.push(`${id}#${i} two-settings`);
    if (r.group !== c.group) mismatches.push(`${id}#${i} group ${r.group} vs ${c.group}`);
    const s = eng.simulate(r.z, "concord");
    if (s.final !== c.sim_final || s.used !== c.sim_used || s.confident !== c.sim_confident)
      mismatches.push(`${id}#${i} simulate ${s.final}/${s.used}/${s.confident} vs ${c.sim_final}/${c.sim_used}/${c.sim_confident}`);
  });
}
const bad = Object.entries(worst).filter(([, d]) => d > tol);
console.log(`cases: ${total}`);
console.log("max abs differences:", Object.fromEntries(Object.entries(worst).map(([k, v]) => [k, Number(v.toExponential(2))])));
console.log(`categorical mismatches: ${mismatches.length}`);
mismatches.slice(0, 15).forEach(m => console.log("  " + m));
if (bad.length || mismatches.length) { console.log("PARITY FAIL"); process.exit(1); }
console.log("PARITY PASS (tolerance " + tol + ")");
