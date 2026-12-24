"""Hardware run (approved by the user, Dec 18): both circuit sets of ibm_prep.py (3 and 5 qubits, alpha in {0, +0.5, -0.5, 1}),
4000 shots each, on ibm_kingston, as ONE Sampler job in job mode with max_execution_time = 60 s. Cancels if IBM's usage estimate
exceeds 60 s. Checks first that the instance plan is "open" (free). Never reads or prints the API key.
Usage: python ibm_run.py submit | python ibm_run.py fetch"""
import os, sys, json, math, time
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np
import ibm_prep as P, quench_y as Q
from qiskit import transpile
from qiskit_ibm_runtime import QiskitRuntimeService, SamplerV2

SYSTEMS = {"4-site Y (3 qubits)": (1, 3), "7-site Y (5 qubits)": (2, 5)}; SHOTS = 4000; BK = "ibm_kingston"

def check(svc):
    plans = [(i if isinstance(i, dict) else vars(i)).get("plan") for i in svc.instances()]
    u = svc.usage(); print(f"plan(s): {plans}; remaining free seconds: {u.get('usage_remaining_seconds')} of {u.get('usage_limit_seconds')}")
    if any(p != "open" for p in plans): sys.exit("STOP: instance plan is not 'open'")
    return u.get("usage_remaining_seconds")

def submit():
    svc = QiskitRuntimeService(); rem = check(svc)
    if rem is None or rem < 120: sys.exit("STOP: fewer than 120 free seconds left")
    b = svc.backend(BK); pubs, meta = [], []
    for name, (L, q) in SYSTEMS.items():
        S = Q.system(L, 2); ts, _ = P.preset_tstar(S)
        for a in P.ALPHAS:
            pubs.append(transpile(P.circuit(S, a, ts, q), b, optimization_level=3, seed_transpiler=7)); meta.append(dict(system=name, alpha=a, t_star=ts))
    sm = SamplerV2(mode=b); sm.options.max_execution_time = 60; sm.options.default_shots = SHOTS
    job = sm.run(pubs); jid = job.job_id(); print("submitted job", jid, flush=True)
    json.dump(dict(job_id=jid, backend=BK, shots=SHOTS, meta=meta, submitted=time.strftime("%Y-%m-%d %H:%M:%S")), open("ibm_job.json", "w"), indent=1)
    for _ in range(30):
        try:
            est = job.usage_estimation.get("quantum_seconds")
            if est is not None:
                print(f"IBM usage estimate: {est:.1f} s", flush=True)
                if est > 60: job.cancel(); print("CANCELLED: estimate above 60 s"); return
                break
        except Exception: pass
        time.sleep(10)
    print("status:", job.status())

def fetch():
    svc = QiskitRuntimeService(); J = json.load(open("ibm_job.json")); job = svc.job(J["job_id"]); st = job.status(); print("status:", st)
    if str(st) not in ("DONE", "JobStatus.DONE"): return
    res = job.result(); prep = json.load(open("ibm_prep_results.json")); out = dict(job=J, systems={})
    try: out["quantum_seconds"] = job.usage()
    except Exception: pass
    for k, m in enumerate(J["meta"]):
        S = Q.system(SYSTEMS[m["system"]][0], 2); counts = res[k].data.c.get_counts()
        out["systems"].setdefault(m["system"], {})[f"{m['alpha']:+.1f}"] = P.dn_stats(counts, S["dn"])
    for name, st in out["systems"].items():
        A = (st["+0.5"][0] - st["-0.5"][0]) / 2; eA = math.sqrt((st["+0.5"][1] / st["+0.5"][2] + st["-0.5"][1] / st["-0.5"][2]) / 4)
        e = lambda a: math.sqrt(st[a][1] / st[a][2])
        pr = prep[name]; sim = pr["sim"]["ibm_kingston"]["4000"]
        st["summary"] = dict(A05=A, A05_err=eA, Dn0=[st["+0.0"][0], e("+0.0")], Dn1=[st["+1.0"][0], e("+1.0")],
                             discarded={a: st[a][3] / SHOTS for a in ("+0.0", "+0.5", "-0.5", "+1.0")})
        print(f"{name}: HARDWARE A(0.5) = {A:+.4f} +- {eA:.4f} ({abs(A) / eA:.1f} sigma) | exact {pr['A05_exact']:+.4f} | kingston-noise sim {sim['A05']:+.4f} +- {sim['A05_err']:.4f}"
              f" | Dn(0) = {st['+0.0'][0]:+.4f} +- {e('+0.0'):.4f}, Dn(1) = {st['+1.0'][0]:+.4f} +- {e('+1.0'):.4f}, discarded up to {max(st['summary']['discarded'].values()):.1%}")
    json.dump(out, open("ibm_hw_results.json", "w"), indent=1, default=str)
    check(svc)

if __name__ == "__main__":
    {"submit": submit, "fetch": fetch}[sys.argv[1]]()
