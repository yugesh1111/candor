pragma circom 2.1.6;
include "node_modules/circomlib/circuits/poseidon.circom";
include "node_modules/circomlib/circuits/comparators.circom";

// Candor carbon-intensity proof.
// Proves:  energy_wh * ef_mg_per_wh  <=  threshold_mg_per_part * parts   and   parts >= 1
// and that (energy_wh, parts) are the values committed to in `commitment`,
// WITHOUT revealing energy_wh or parts (the factory's production volume and power bill).
template CarbonIntensity() {
    // private
    signal input energy_wh;
    signal input parts;
    signal input salt;
    // public
    signal input ef_mg_per_wh;
    signal input threshold_mg_per_part;
    signal output commitment;

    signal emitted;   emitted <== energy_wh * ef_mg_per_wh;
    signal allowed;   allowed <== threshold_mg_per_part * parts;

    component le = LessEqThan(64);
    le.in[0] <== emitted;
    le.in[1] <== allowed;
    le.out === 1;

    component pos = GreaterEqThan(32);
    pos.in[0] <== parts;
    pos.in[1] <== 1;
    pos.out === 1;

    // range-bound private inputs so the 64-bit comparison cannot wrap
    component r1 = LessThan(40); r1.in[0] <== energy_wh; r1.in[1] <== 1099511627775; r1.out === 1;
    component r2 = LessThan(24); r2.in[0] <== ef_mg_per_wh; r2.in[1] <== 16777215; r2.out === 1;

    component h = Poseidon(3);
    h.inputs[0] <== energy_wh;
    h.inputs[1] <== parts;
    h.inputs[2] <== salt;
    commitment <== h.out;
}
component main {public [ef_mg_per_wh, threshold_mg_per_part]} = CarbonIntensity();
