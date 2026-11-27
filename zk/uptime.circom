pragma circom 2.1.6;
include "node_modules/circomlib/circuits/poseidon.circom";
include "node_modules/circomlib/circuits/comparators.circom";

// Candor uptime proof (#37).
// Proves: run_intervals * 10000 >= threshold_bp * total_intervals  and  total_intervals >= 1
// without revealing how many intervals the machine ran or how long it was observed (order-book signal).
template Uptime() {
    signal input run_intervals;     // private
    signal input total_intervals;   // private
    signal input salt;              // private
    signal input threshold_bp;      // public, basis points (9000 = 90%)
    signal output commitment;

    component r1 = LessThan(32); r1.in[0] <== run_intervals; r1.in[1] <== 4294967295; r1.out === 1;
    component r2 = LessThan(32); r2.in[0] <== total_intervals; r2.in[1] <== 4294967295; r2.out === 1;
    component r3 = LessEqThan(14); r3.in[0] <== threshold_bp; r3.in[1] <== 10000; r3.out === 1;
    component r4 = LessEqThan(32); r4.in[0] <== run_intervals; r4.in[1] <== total_intervals; r4.out === 1;

    signal lhs; lhs <== run_intervals * 10000;
    signal rhs; rhs <== threshold_bp * total_intervals;
    component ge = GreaterEqThan(64); ge.in[0] <== lhs; ge.in[1] <== rhs; ge.out === 1;
    component pos = GreaterEqThan(32); pos.in[0] <== total_intervals; pos.in[1] <== 1; pos.out === 1;

    component h = Poseidon(3);
    h.inputs[0] <== run_intervals; h.inputs[1] <== total_intervals; h.inputs[2] <== salt;
    commitment <== h.out;
}
component main {public [threshold_bp]} = Uptime();
