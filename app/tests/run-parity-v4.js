// Parity test for gate v4: JavaScript vs concord/engine_v4.py (node app/tests/run-parity-v4.js)
"use strict";
const path = require("path");
const engines = require(path.join(__dirname, "..", "engine-data.js"));
const { Engine } = require(path.join(__dirname, "..", "concord-engine.js"));
const T = require(path.join(__dirname, "parity-vectors-v4.js"));

const tol = 1e-6;
let worst = 0, total = 0;
const bad = [];
for (const id of Object.keys(T)) {
  const eng = new Engine(engines[id]);
  T[id].forEach((c, i) => {
    total++;
    const z = c.z.map(v => (v === null ? NaN : v));
    const g = eng.gateFromZ(z);
    [[g.p, c.p], [g.cp, c.cp], [g.ct, c.ct]].forEach(([a, b]) => {
      if (b === null) { if (a === a) bad.push(`${id}#${i} composite should be missing`); } else worst = Math.max(worst, Math.abs(a - b));
    });
    if (g.decision !== c.decision) bad.push(`${id}#${i} decision ${g.decision} vs ${c.decision}`);
    const s = eng.simulateV4(z, "concord");
    if (s.final !== c.sim_final || s.used !== c.sim_used || s.rounds !== c.sim_rounds)
      bad.push(`${id}#${i} simulate ${s.final}/${s.used}/${s.rounds} vs ${c.sim_final}/${c.sim_used}/${c.sim_rounds}`);
  });
}
console.log(`cases: ${total}; largest numeric difference: ${worst.toExponential(2)}; mismatches: ${bad.length}`);
bad.slice(0, 15).forEach(m => console.log("  " + m));
if (worst > tol || bad.length) { console.log("PARITY V4 FAIL"); process.exit(1); }
console.log("PARITY V4 PASS (tolerance " + tol + ")");
