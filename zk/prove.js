// Usage: node prove.js [carbon|uptime] '<json input>'   (circuit defaults to carbon)
const snarkjs = require("snarkjs");
const path = require("path");
const CIRCUITS = {
  carbon: { wasm: "build/carbon_js/carbon.wasm", zkey: "build/carbon.zkey", vk: "build/verification_key.json" },
  uptime: { wasm: "build/uptime/uptime_js/uptime.wasm", zkey: "build/uptime/uptime.zkey", vk: "build/uptime/verification_key.json" },
};
(async () => {
  const name = process.argv[2] in CIRCUITS ? process.argv[2] : "carbon";
  const input = JSON.parse(process.argv[2] in CIRCUITS ? process.argv[3] : process.argv[2]);
  const c = CIRCUITS[name], p = (f) => path.join(__dirname, f);
  const { proof, publicSignals } = await snarkjs.groth16.fullProve(input, p(c.wasm), p(c.zkey));
  const ok = await snarkjs.groth16.verify(require(p(c.vk)), publicSignals, proof);
  process.stdout.write(JSON.stringify({ proof, publicSignals, selfCheck: ok }));
  process.exit(0);
})().catch((e) => { process.stderr.write(String((e && e.message) || e)); process.exit(1); });
