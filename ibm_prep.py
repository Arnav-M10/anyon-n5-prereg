"""IBM prep (user, Dec 18): first-quantised circuits for the fixed-time quench protocol, eps_c = -2.
Systems: 4-site Y, 2 particles (6 configurations -> 3 qubits) and 7-site Y, 2 particles (21 configurations -> 5 qubits).
Configuration j of quench_y.system(L, 2)["B"] <-> computational basis state |j>; unused basis states are left untouched.
Circuit: X gates prepare |start>, then the unitary exp(-i H t*) (H = quench_y.ham with eps_c = -2, embedded as a 2^q unitary,
identity on unused states), then measure all qubits. Dn per shot = dn[j] of the measured configuration (unused outcome -> discarded).
t* = preset time of max |A(0.5, t)| in the clean alpha = 0.5 run (same rule as quench_y v4).
alpha in {0, +0.5, -0.5, 1}; A(0.5) = [Dn(0.5) - Dn(-0.5)] / 2, with A = 0 exactly for alpha = 0 and 1 (controls: Dn(0), Dn(1)).
Simulations: exact, noiseless Aer sampling, and Aer with the noise model of ibm_kingston and ibm_fez (calibration data only;
NO job is submitted to IBM hardware by this script). Writes ibm_prep_results.json.   Usage: python ibm_prep.py"""
import os, sys, json, math, time
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np, scipy.linalg as sl
import quench_y as Q
from qiskit import QuantumCircuit, transpile
from qiskit.circuit.library import UnitaryGate
from qiskit_aer import AerSimulator

EC = -2.0; ALPHAS = [0.0, 0.5, -0.5, 1.0]; SHOTS = (1000, 4000)

def preset_tstar(S):
    M, _ = Q.curves_for(S, (0.5, -0.5), EC); A = (M[0.5] - M[-0.5]) / 2
    kmax = len(Q.TS) - 1 - int(round(0.5 / (Q.TS[1] - Q.TS[0]))); k = int(np.argmax(np.abs(A[:kmax + 1]))); return float(Q.TS[k]), float(A[k])

def circuit(S, a, t, q):
    D = len(S["B"]); U = np.eye(2**q, dtype=complex); U[:D, :D] = sl.expm(-1j * Q.ham(S, a, EC) * t)
    qc = QuantumCircuit(q, q); j0 = int(np.argmax(np.abs(S["psi0"])))
    for b in range(q):
        if (j0 >> b) & 1: qc.x(b)
    qc.append(UnitaryGate(U, check_input=False), range(q)); qc.measure(range(q), range(q)); return qc

def dn_stats(counts, dn):
    D = len(dn); vals, w, bad = [], [], 0
    for key, c in counts.items():
        j = int(key, 2)
        if j < D: vals.append(dn[j]); w.append(c)
        else: bad += c
    vals, w = np.array(vals), np.array(w, float); n = w.sum()
    m = float((vals * w).sum() / n); v = float((w * (vals - m)**2).sum() / n); return m, v, int(n), bad

def exact_dn(S, a, t):
    D = len(S["B"]); psi = sl.expm(-1j * Q.ham(S, a, EC) * t) @ S["psi0"]; p = np.abs(psi)**2
    m = float(p @ S["dn"]); return m, float(p @ S["dn"]**2 - m**2)

def main():
    t0 = time.time(); out = {"eps_c": EC, "alphas": ALPHAS, "note": "simulations only; nothing submitted to hardware"}
    from qiskit_ibm_runtime import QiskitRuntimeService
    svc = QiskitRuntimeService(); backs = {n: svc.backend(n) for n in ("ibm_kingston", "ibm_fez")}
    sims = {"noiseless": AerSimulator(seed_simulator=11)}
    for n, b in backs.items(): sims[n] = AerSimulator.from_backend(b, seed_simulator=11)
    for name, (L, q) in {"4-site Y (3 qubits)": (1, 3), "7-site Y (5 qubits)": (2, 5)}.items():
        S = Q.system(L, 2); ts, A_ex = preset_tstar(S); r = dict(qubits=q, configurations=len(S["B"]), t_star=ts, A05_exact=A_ex,
                                                                 exact={f"{a:+.1f}": exact_dn(S, a, ts) for a in ALPHAS})
        print(f"{name}: t* = {ts:.2f}, exact A(0.5) = {A_ex:+.4f}", flush=True)
        circs = {a: circuit(S, a, ts, q) for a in ALPHAS}
        r["transpiled"] = {}
        for bn, b in backs.items():
            tc = {a: transpile(c, b, optimization_level=3, seed_transpiler=7) for a, c in circs.items()}
            ops = {a: c.count_ops() for a, c in tc.items()}
            twoq = {a: sum(v for k, v in ops[a].items() if k in ("cz", "cx", "ecr")) for a in ALPHAS}
            depth = {a: tc[a].depth() for a in ALPHAS}
            dur = None
            try:
                dt = b.target.dt; tcs = {a: transpile(c, b, optimization_level=3, seed_transpiler=7, scheduling_method="alap") for a, c in circs.items()}
                dur = {a: float(tcs[a].estimate_duration(b.target, unit="s")) for a in ALPHAS}
            except Exception as e: dur = f"n/a ({type(e).__name__})"
            r["transpiled"][bn] = dict(two_qubit_gates={f"{a:+.1f}": v for a, v in twoq.items()}, depth={f"{a:+.1f}": v for a, v in depth.items()},
                                       circuit_seconds={f"{a:+.1f}": v for a, v in dur.items()} if isinstance(dur, dict) else dur)
            print(f"   {bn}: 2-qubit gates {list(twoq.values())}, depth {list(depth.values())}", flush=True)
            r["transpiled"][bn]["_tc"] = tc
        r["sim"] = {}
        for sn, sim in sims.items():
            tc = r["transpiled"]["ibm_kingston" if sn == "noiseless" else sn]["_tc"]; r["sim"][sn] = {}
            for shots in SHOTS:
                st = {a: dn_stats(sim.run(tc[a], shots=shots).result().get_counts(), S["dn"]) for a in ALPHAS}
                A = (st[0.5][0] - st[-0.5][0]) / 2; eA = math.sqrt((st[0.5][1] / st[0.5][2] + st[-0.5][1] / st[-0.5][2]) / 4)
                e = lambda a: math.sqrt(st[a][1] / st[a][2]) if st[a][2] else float("nan")
                r["sim"][sn][str(shots)] = dict(A05=A, A05_err=eA, A05_sigma=abs(A) / eA if eA else None,
                                                Dn_alpha0=[st[0.0][0], e(0.0)], Dn_alpha1=[st[1.0][0], e(1.0)],
                                                discarded_fraction={f"{a:+.1f}": st[a][3] / shots for a in ALPHAS})
                print(f"   {sn:12s} {shots} shots/setting: A(0.5) = {A:+.4f} +- {eA:.4f} ({abs(A) / eA:.1f} sigma); Dn(0) = {st[0.0][0]:+.4f} +- {e(0.0):.4f};"
                      f" Dn(1) = {st[1.0][0]:+.4f} +- {e(1.0):.4f}; discarded {max(st[a][3] for a in ALPHAS) / shots:.1%}", flush=True)
        for bn in backs: r["transpiled"][bn].pop("_tc")
        out[name] = r
    out["seconds"] = round(time.time() - t0, 1)
    json.dump(out, open("ibm_prep_results.json", "w"), indent=1, default=float); print(f"done in {out['seconds']} s")

if __name__ == "__main__":
    main()
