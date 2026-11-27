// Usage: node prove.js '{"energy_wh":..,"parts":..,"salt":"..","ef_mg_per_wh":..,"threshold_mg_per_part":..}'
const snarkjs = require("snarkjs");
const path = require("path");
(async () => {
  const input = JSON.parse(process.argv[2]);
  const b = path.join(__dirname, "build");
  const { proof, publicSignals } = await snarkjs.groth16.fullProve(input, path.join(b, "carbon_js/carbon.wasm"), path.join(b, "carbon.zkey"));
  const vk = require(path.join(b, "verification_key.json"));
  const ok = await snarkjs.groth16.verify(vk, publicSignals, proof);
  process.stdout.write(JSON.stringify({ proof, publicSignals, selfCheck: ok }));
  process.exit(0);
})().catch(e => { process.stderr.write(String(e && e.message || e)); process.exit(1); });
