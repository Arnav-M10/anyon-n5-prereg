"""More 3-qubit hardware tests (user, Dec 18; $0, hard cap 120 QPU seconds; ibm_kingston; 4-site Y, 2 particles, eps_c = -2 unless stated).
  scan    : alpha = -1..1 step 0.2 (11 circuits) at t*.  A(alpha) = [Dn(alpha) - Dn(-alpha)]/2.
  magnet  : the anyon phase replaced by a Peierls (magnetic) phase phi on every wire (alpha = 0), phi = +-pi/4, +-pi/2, +-3pi/4
            (6 circuits). On a tree the Peierls phase is a gauge choice, so A_mag(phi) = [Dn(phi) - Dn(-phi)]/2 = 0 exactly.
  control : eps_c = 0, alpha = +-0.5 (2 circuits): bipartite symmetry forces Dn = 0, so A = 0.
  time    : A(0.5) at 8 times t = 0 .. 1.5 t* (16 circuits).
t* = 4.15 (preset: max |A(0.5)| in the clean alpha = 0.5 run, eps_c = -2). 4000 shots per circuit, 35 circuits, one Sampler job,
max_execution_time = 60 s. Modes: sim (exact + noiseless Aer + ibm_kingston noise model), submit, fetch, offline (subsample the
Dec 18 hardware shots of job dcis78cs3rfc73ba4rug: shots needed for 3 sigma), plot.   Never reads or prints the API key."""
import os, sys, json, math, time
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np, scipy.linalg as sl
import ibm_prep as P, quench_y as Q
from tree_anyon_pc_size import anyon_hamiltonian
from qiskit import QuantumCircuit, transpile
from qiskit.circuit.library import UnitaryGate

SHOTS = 4000; BK = "ibm_kingston"; EC = -2.0; FLUX = [math.pi / 4, math.pi / 2, 3 * math.pi / 4]
S = Q.system(1, 2); TSTAR, _ = P.preset_tstar(S); NQ = 3

def H(alpha=0.0, ec=EC, phi=0.0):
    ons = np.zeros(len(S["xy"])); ons[0] = ec
    return anyon_hamiltonian(S["xy"], S["hops"], 2, float(alpha), flux=(np.full(len(S["hops"]), phi) if phi else None), onsite=ons)

def settings():
    out = []
    for a in np.round(np.arange(-1, 1.0001, 0.2), 10): out.append(dict(group="scan", alpha=float(a) + 0.0, ec=EC, phi=0.0, t=TSTAR))
    for f in FLUX:
        for sg in (1, -1): out.append(dict(group="magnet", alpha=0.0, ec=EC, phi=sg * f, t=TSTAR))
    for a in (0.5, -0.5): out.append(dict(group="control", alpha=a, ec=0.0, phi=0.0, t=TSTAR))
    for t in np.linspace(0, 1.5 * TSTAR, 8):
        for a in (0.5, -0.5): out.append(dict(group="time", alpha=a, ec=EC, phi=0.0, t=float(t)))
    return out

def circ(s):
    U = np.eye(2**NQ, dtype=complex); U[:6, :6] = sl.expm(-1j * H(s["alpha"], s["ec"], s["phi"]) * s["t"])
    qc = QuantumCircuit(NQ, NQ); j0 = int(np.argmax(np.abs(S["psi0"])))
    for b in range(NQ):
        if (j0 >> b) & 1: qc.x(b)
    qc.append(UnitaryGate(U, check_input=False), range(NQ)); qc.measure(range(NQ), range(NQ)); return qc

def exact(s):
    p = np.abs(sl.expm(-1j * H(s["alpha"], s["ec"], s["phi"]) * s["t"]) @ S["psi0"])**2; m = float(p @ S["dn"]); return [m, float(p @ S["dn"]**2 - m**2)]

def pairs(st):
    """A for each +/- pair: scan (alpha vs -alpha), magnet (phi vs -phi), control and time (alpha 0.5 vs -0.5 at the same t)."""
    def A(i, j):
        a, b = st[i], st[j]; return [(a[0] - b[0]) / 2, math.sqrt((a[1] / a[2] + b[1] / b[2]) / 4) if a[2] and b[2] else 0.0]
    sets = settings(); out = {"scan": {}, "magnet": {}, "control": {}, "time": {}}
    for i, s in enumerate(sets):
        for j, r in enumerate(sets):
            if s["group"] != r["group"] or i == j: continue
            if s["group"] == "scan" and s["alpha"] > 0 and abs(r["alpha"] + s["alpha"]) < 1e-9: out["scan"][f"{s['alpha']:.1f}"] = A(i, j)
            if s["group"] == "magnet" and s["phi"] > 0 and abs(r["phi"] + s["phi"]) < 1e-9: out["magnet"][f"{s['phi'] / math.pi:.2f}pi"] = A(i, j)
            if s["group"] in ("control", "time") and s["alpha"] > 0 and r["alpha"] < 0 and abs(s["t"] - r["t"]) < 1e-9:
                out[s["group"]][f"{s['t']:.3f}"] = A(i, j)
    return out

def stats_from_counts(counts_list):
    return [list(P.dn_stats(c, S["dn"])) for c in counts_list]

def sim():
    from qiskit_aer import AerSimulator
    from qiskit_ibm_runtime import QiskitRuntimeService
    b = QiskitRuntimeService().backend(BK); sets = settings(); tc = [transpile(circ(s), b, optimization_level=3, seed_transpiler=7) for s in sets]
    cz = [sum(v for k, v in c.count_ops().items() if k in ("cz", "cx", "ecr")) for c in tc]
    R = dict(t_star=TSTAR, settings=sets, cz=cz, depth=[c.depth() for c in tc],
             exact=[exact(s) + [10**9, 0] for s in sets])
    for nm, simr in (("noiseless", AerSimulator(seed_simulator=5)), ("kingston_noise", AerSimulator.from_backend(b, seed_simulator=5))):
        R[nm] = stats_from_counts([simr.run(c, shots=SHOTS).result().get_counts() for c in tc])
    R["A"] = {k: pairs(R[k]) for k in ("exact", "noiseless", "kingston_noise")}
    json.dump(R, open("ibm_more_sim.json", "w"), indent=1)
    print(f"{len(sets)} circuits, CZ count {min(cz)}-{max(cz)}, depth {min(R['depth'])}-{max(R['depth'])}, t* = {TSTAR:.2f}")
    for g in ("scan", "magnet", "control", "time"):
        print(g); [print(f"   {k:>8s}: exact {R['A']['exact'][g][k][0]:+.4f}  noiseless {R['A']['noiseless'][g][k][0]:+.4f}+-{R['A']['noiseless'][g][k][1]:.4f}"
                         f"  kingston-noise {R['A']['kingston_noise'][g][k][0]:+.4f}+-{R['A']['kingston_noise'][g][k][1]:.4f}") for k in R['A']['exact'][g]]
    print(f"magnet/control check, max |exact A| = {max(abs(v[0]) for g in ('magnet', 'control') for v in R['A']['exact'][g].values()):.1e}")

def submit():
    """Two jobs (user plan): job 1 = scan + magnet + control (19 circuits), job 2 = time trace (16), max_execution_time 60 s each."""
    from qiskit_ibm_runtime import QiskitRuntimeService, SamplerV2
    import ibm_run
    svc = QiskitRuntimeService(); rem = ibm_run.check(svc)
    if rem is None or rem < 150: sys.exit("STOP: fewer than 150 free seconds left")
    b = svc.backend(BK); sets = settings(); tc = [transpile(circ(s), b, optimization_level=3, seed_transpiler=7) for s in sets]
    groups = [[k for k, s in enumerate(sets) if s["group"] != "time"], [k for k, s in enumerate(sets) if s["group"] == "time"]]
    jobs = []
    for gi, idx in enumerate(groups):
        sm = SamplerV2(mode=b); sm.options.max_execution_time = 60; sm.options.default_shots = SHOTS
        job = sm.run([tc[k] for k in idx]); jid = job.job_id(); print(f"job {gi + 1}: submitted {jid} ({len(idx)} circuits)", flush=True)
        jobs.append(dict(job_id=jid, indices=idx))
        json.dump(dict(jobs=jobs, backend=BK, shots=SHOTS, settings=sets, submitted=time.strftime("%Y-%m-%d %H:%M:%S")), open("ibm_more_job.json", "w"), indent=1)
        for _ in range(90):
            st = str(job.status())
            try:
                est = job.usage_estimation.get("quantum_seconds")
                if est is not None and est > 60: job.cancel(); sys.exit(f"CANCELLED job {gi + 1}: estimate {est:.1f} s above 60 s")
            except SystemExit: raise
            except Exception: pass
            if st in ("DONE", "ERROR", "CANCELLED"): break
            time.sleep(10)
        st = str(job.status()); print(f"job {gi + 1}: status {st}", flush=True)
        try: used = job.usage(); print(f"job {gi + 1}: {used} QPU s", flush=True)
        except Exception: used = None
        if st != "DONE": sys.exit(f"STOP: job {gi + 1} ended with status {st}")

def fetch():
    from qiskit_ibm_runtime import QiskitRuntimeService
    import ibm_run
    svc = QiskitRuntimeService(); J = json.load(open("ibm_more_job.json")); counts = [None] * len(J["settings"]); used = []
    for jb in J["jobs"]:
        job = svc.job(jb["job_id"]); print(jb["job_id"], "status:", job.status())
        if str(job.status()) != "DONE": return
        res = job.result()
        for n, k in enumerate(jb["indices"]): counts[k] = res[n].data.c.get_counts()
        try: used.append(job.usage())
        except Exception: used.append(None)
    st = stats_from_counts(counts); out = dict(job=J, counts=counts, stats=st, A=pairs(st), quantum_seconds=used)
    json.dump(out, open("ibm_more_hw.json", "w"), indent=1); ibm_run.check(svc)
    simr = json.load(open("ibm_more_sim.json"))
    for g in ("scan", "magnet", "control", "time"):
        print(g); [print(f"   {k:>8s}: HW {v[0]:+.4f}+-{v[1]:.4f}  exact {simr['A']['exact'][g][k][0]:+.4f}  noisy sim {simr['A']['kingston_noise'][g][k][0]:+.4f}+-{simr['A']['kingston_noise'][g][k][1]:.4f}")
                   for k, v in out["A"][g].items()]
    print("QPU seconds per job:", used)

def offline():
    """Subsample the Dec 18 hardware shots (job dcis78cs3rfc73ba4rug) -> shots per setting needed for 3 sigma."""
    from qiskit_ibm_runtime import QiskitRuntimeService
    J = json.load(open("ibm_job.json")); res = QiskitRuntimeService().job(J["job_id"]).result(); rng = np.random.default_rng(3); out = {}
    for sysname, (L, q) in {"4-site Y (3 qubits)": (1, 3), "7-site Y (5 qubits)": (2, 5)}.items():
        Ss = Q.system(L, 2); D = len(Ss["B"]); shots = {}
        for k, m in enumerate(J["meta"]):
            if m["system"] != sysname: continue
            c = res[k].data.c.get_counts(); arr = np.concatenate([np.full(v, int(key, 2)) for key, v in c.items()]); shots[m["alpha"]] = arr
        dn = np.append(Ss["dn"], np.nan)                                         # invalid outcomes -> discarded
        rows = []
        for n in [5, 10, 15, 20, 30, 40, 50, 60, 80, 100, 150, 200, 300, 400, 600, 800, 1000, 1500, 2000, 3000, 4000]:
            z = []
            for _ in range(2000):
                a = dn[np.minimum(rng.choice(shots[0.5], n), D)]; b = dn[np.minimum(rng.choice(shots[-0.5], n), D)]
                a, b = a[~np.isnan(a)], b[~np.isnan(b)]
                if len(a) < 2 or len(b) < 2: z.append(0.0); continue
                A = (a.mean() - b.mean()) / 2; e = math.sqrt((a.var() / len(a) + b.var() / len(b)) / 4)
                z.append(A / e if e > 0 else (np.inf if A > 0 else 0.0))
            z = np.array(z); rows.append(dict(shots_per_setting=n, median_sigma=float(np.median(z)), frac_ge_3sigma=float(np.mean(z >= 3))))
        n50 = next((r["shots_per_setting"] for r in rows if r["median_sigma"] >= 3), None)
        n90 = next((r["shots_per_setting"] for r in rows if r["frac_ge_3sigma"] >= 0.9), None)
        out[sysname] = dict(rows=rows, shots_for_median_3sigma=n50, shots_for_90pct_3sigma=n90)
        print(f"{sysname}: median reaches 3 sigma at {n50} shots/setting; 3 sigma in >=90% of subsamples at {n90}")
    json.dump(out, open("ibm_subsample.json", "w"), indent=1)

def plot():
    import matplotlib; matplotlib.use("Agg"); import matplotlib.pyplot as plt
    simr = json.load(open("ibm_more_sim.json")); simr = {"A": simr["A"]["kingston_noise"]}
    hw = json.load(open("ibm_more_hw.json")) if os.path.exists("ibm_more_hw.json") else None
    fig, ax = plt.subplots(2, 2, figsize=(12, 8.5))
    # (a) alpha scan with a fine exact curve
    af = np.linspace(0, 1, 101); Af = []
    for a in af:
        d = [exact(dict(alpha=s, ec=EC, phi=0.0, t=TSTAR))[0] for s in (a, -a)]; Af.append((d[0] - d[1]) / 2)
    ax[0, 0].plot(af, Af, "k-", lw=1.2, label="exact")
    def pts(axx, g, xf, off, lab, src, col, mk):
        keys = list(src["A"][g]) if "A" in src else []
        x = [xf(k) + off for k in keys]; y = [src["A"][g][k][0] for k in keys]; e = [src["A"][g][k][1] for k in keys]
        axx.errorbar(x, y, yerr=e, fmt=mk, color=col, ms=5, capsize=3, label=lab)
    for g, axx, xf in (("scan", ax[0, 0], float), ("time", ax[1, 1], float)):
        pts(axx, g, xf, -0.01 if g == "scan" else -0.04, "noisy sim (kingston)", simr, "tab:blue", "s")
        if hw: pts(axx, g, xf, 0.01 if g == "scan" else 0.04, "hardware (ibm_kingston)", hw, "tab:red", "o")
    ax[0, 0].set_xlabel("alpha (0 = bosons, 1 = fermions)"); ax[0, 0].set_ylabel("A(alpha) at t*"); ax[0, 0].set_title(f"(a) alpha scan, eps_c = -2, t* = {TSTAR:.2f}")
    tf = np.linspace(0, 1.5 * TSTAR, 200); At = []
    for t in tf:
        d = [exact(dict(alpha=s, ec=EC, phi=0.0, t=t))[0] for s in (0.5, -0.5)]; At.append((d[0] - d[1]) / 2)
    ax[1, 1].plot(tf, At, "k-", lw=1.2, label="exact"); ax[1, 1].axvline(TSTAR, color="0.6", ls=":")
    ax[1, 1].set_xlabel("time t"); ax[1, 1].set_ylabel("A(0.5, t)"); ax[1, 1].set_title("(d) time trace, alpha = 0.5")
    for g, axx, title in (("magnet", ax[0, 1], "(b) magnet null: Peierls phase phi on the wires (alpha = 0)"), ("control", ax[1, 0], "(c) control: eps_c = 0, alpha = 0.5")):
        keys = list(simr["A"][g]); x = np.arange(len(keys))
        axx.axhline(0, color="k", lw=1.2, label="exact (0)")
        axx.errorbar(x - 0.08, [simr["A"][g][k][0] for k in keys], yerr=[simr["A"][g][k][1] for k in keys], fmt="s", color="tab:blue", capsize=3, label="noisy sim")
        if hw: axx.errorbar(x + 0.08, [hw["A"][g][k][0] for k in keys], yerr=[hw["A"][g][k][1] for k in keys], fmt="o", color="tab:red", capsize=3, label="hardware")
        axx.set_xticks(x); axx.set_xticklabels([f"phi = {k}" if g == "magnet" else f"t = {float(k):.2f}" for k in keys]); axx.set_ylim(-0.1, 0.1); axx.set_xlim(-0.5, len(keys) - 0.5)
        axx.set_ylabel("A"); axx.set_title(title)
    if os.path.exists("ibm_swap_hw.json"):   # TREX + arm-swap average (Estimator; invalid outcomes count as Dn = 0)
        mt = json.load(open("ibm_swap_hw.json"))["A"]; kw = dict(fmt="D", color="tab:green", ms=6, capsize=3, label="hardware, mitigated (TREX + arm swap)")
        ax[0, 0].errorbar([0.5, 1.0], [mt["alpha=0.5"]["swap_avg"][0], mt["alpha=1"]["swap_avg"][0]], yerr=[mt["alpha=0.5"]["swap_avg"][1], mt["alpha=1"]["swap_avg"][1]], **kw)
        ax[1, 1].errorbar([TSTAR], [mt["alpha=0.5"]["swap_avg"][0]], yerr=[mt["alpha=0.5"]["swap_avg"][1]], **kw)
        ax[0, 1].errorbar([1 + 0.24], [mt["magnet pi/2"]["swap_avg"][0]], yerr=[mt["magnet pi/2"]["swap_avg"][1]], **kw)
        ax[1, 0].errorbar([0.24], [mt["control eps_c=0"]["swap_avg"][0]], yerr=[mt["control eps_c=0"]["swap_avg"][1]], **kw)
    for axx in ax.flat: axx.legend(fontsize=8)
    fig.suptitle("4-site Y, 2 particles, 3 qubits" + (" - ibm_kingston hardware vs theory" if hw else " - simulations (hardware pending)"))
    fig.tight_layout(); fig.savefig("fig_ibm_tests.png", dpi=150)
    if os.path.exists("ibm_subsample.json"):
        sb = json.load(open("ibm_subsample.json")); fig, axx = plt.subplots(figsize=(6.5, 4.2))
        for k, v in sb.items():
            axx.plot([r["shots_per_setting"] for r in v["rows"]], [r["median_sigma"] for r in v["rows"]], "o-", ms=3, label=k)
        axx.axhline(3, color="k", ls="--", lw=0.8); axx.set_xscale("log"); axx.set_xlabel("shots per setting (subsampled from hardware)")
        axx.set_ylabel("median significance of A(0.5) (sigma)"); axx.legend(); fig.tight_layout(); fig.savefig("fig_ibm_subsample.png", dpi=150)

if __name__ == "__main__":
    {"sim": sim, "submit": submit, "fetch": fetch, "offline": offline, "plot": plot}[sys.argv[1]]()
