"""Blind hardware classification test (user, Dec 21; pre-registered in PREREG4.md). 3-qubit circuits: 4-site Y, 2 particles,
eps_c = -2, t* = 4.15 (the same circuits as ibm_more.py / ibm_twirl.py), ibm_kingston, Pauli twirling + X-X dynamical decoupling.

Hidden settings file (made by someone else; never written or printed by this script before `unblind`):
    hidden_settings.txt, UTF-8 text. Line 1: "salt: <at least 16 random characters>". Lines 2-13: exactly 12 labels, one per line,
    each one of   anyon+0.5 | anyon-0.5 | boson | fermion | magnet
    (blank lines and lines starting with # are ignored). Only its SHA-256 is committed, in HIDDEN_SHA256.txt; the salt stops anyone
    from recovering the 12 labels from the hash by trying all 5^12 lists.
Settings per label (circuit x and its mirror x', alpha -> -alpha and phi -> -phi):
    anyon+0.5: alpha = +0.5 | anyon-0.5: alpha = -0.5 | boson: alpha = 0 | fermion: alpha = 1 | magnet: alpha = 0, Peierls phase phi = +pi/2
Per entry, in file order: for copy r = 0..9: x twirled with seed 1000+r, then x' twirled with seed 1000+r; each copy padded with X-X DD
(ALAP); 100 shots each. 12 entries x 20 = 240 PUBs, 24,000 shots, one Sampler job, max_execution_time 60 s.
Features per entry (counts of the 10 copies summed; outcomes 6 and 7 discarded):
    A = [Dn(x) - Dn(x')] / 2          Dn = n(arm 1) - n(arm 2) per shot
    G = P(c1) + P(c2) - P(c3) - P(c4)  over x and x' together. Sites: 0 = junction, 1 = third arm, 2 = arm 1, 3 = arm 2; configurations
                                       c0..c5 = (0,1),(0,2),(0,3),(1,2),(1,3),(2,3), so c1/c2 = junction + arm 1/2 and c3/c4 = third arm + arm 1/2.
                                       G is unchanged by the mirror (it swaps arms 1 and 2: c1<->c2, c3<->c4).
Decision rule (PREREG4.md, Amendment 1; thresholds in units of the measured sigma):
    primary (graded):  z_A = A / sigma_A.  z_A >= +5 -> "anyon +";  z_A <= -5 -> "anyon -";  otherwise -> "no statistics signal".
    secondary (reported, not graded), only for "no statistics signal":  z_G = (G - 0.40) / sigma_G.
                       z_G >= +3 -> "boson or flux";  z_G <= -3 -> "fermion";  otherwise "undetermined".
    (Raw Dn(t*) cannot do this split: it is exactly 0 for bosons, fermions and flux alike; G can.)
Modes:
    sim        noise-model simulation of the classifier (ibm_kingston, twirl+DD), accuracy vs shots, plus resampled real hardware shots
    plan       transpile a dummy list (one entry per class), print PUB/shot counts; reads no hidden file
    check      verify hidden_settings.txt against HIDDEN_SHA256.txt and its format; prints only OK/FAIL and the count of entries
    submit     (only after the user's OK) checks that the PREREG4 commits and HIDDEN_SHA256.txt are on origin/main, runs check,
               confirms plan "open" and prints the free seconds, builds the circuits in file order, then submits them in an order
               shuffled with a fresh random seed that is recorded in blind_job.json (with the permutation); one job
    fetch      download the shots; save raw counts per PUB and per entry to blind_counts.json; print the free seconds (no labels)
    classify   classify_counts(per-entry counts) -> blind_predictions.json; reads only blind_counts.json, never the hidden file
    unblind    read the hidden file, compare with blind_predictions.json, write blind_result.json
Never reads or prints the API key."""
import os, sys, json, math, time, hashlib, re
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import numpy as np

BK = "ibm_kingston"; NTW, SH = 10, 100; Z_A, G_MID, Z_G = 5.0, 0.40, 3.0
HIDDEN, HASHF, PRED, JOBF, COUNTSF = (os.path.join(HERE, f) for f in ("hidden_settings.txt", "HIDDEN_SHA256.txt", "blind_predictions.json", "blind_job.json", "blind_counts.json"))
REQUIRED_PUSHED = ["5b5df21", "5f55e04", "1892b15"]       # PREREG4, Amendment 1, README (Arnav, Dec 21)
# Amendment 3: hidden labels from the drand mainnet beacon (League of Entropy, chain "default", 30 s rounds), no human helper
BEACON_ROUND = 6748467                                      # published 2026-12-21 20:30:30 UTC
BEACON_CHAIN = "8990e7a9aaed2ffed73dbd7092123d6f289930540d7651336225dc172e51b2ce"
BEACON_GENESIS, BEACON_PERIOD = 1595431050, 30
RELAYS = ["https://api.drand.sh", "https://drand.cloudflare.com", "https://api2.drand.sh"]
LABELS = ["anyon+0.5", "anyon-0.5", "boson", "fermion", "magnet"]
SETTING = {"anyon+0.5": (0.5, 0.0), "anyon-0.5": (-0.5, 0.0), "boson": (0.0, 0.0), "fermion": (1.0, 0.0), "magnet": (0.0, math.pi / 2)}
CLASS_OF = {"anyon+0.5": "anyon +", "anyon-0.5": "anyon -", "boson": "no statistics signal", "magnet": "no statistics signal", "fermion": "no statistics signal"}
SUB_OF = {"boson": "boson or flux", "magnet": "boson or flux", "fermion": "fermion"}

# ---------------------------------------------------------------- hidden file
def read_hidden(path=HIDDEN):
    raw = open(path, "rb").read(); lines = [l.strip() for l in raw.decode("utf-8-sig").splitlines()]
    lines = [l for l in lines if l and not l.startswith("#")]
    if not lines or not lines[0].lower().startswith("salt:") or len(lines[0].split(":", 1)[1].strip()) < 16:
        raise ValueError("first line must be 'salt: <at least 16 random characters>'")
    labels = lines[1:]
    if len(labels) != 12 or any(l not in LABELS for l in labels): raise ValueError("need exactly 12 labels from " + ", ".join(LABELS))
    return labels, hashlib.sha256(raw).hexdigest()

def committed_hash():
    m = re.search(r"\b[0-9a-fA-F]{64}\b", open(HASHF, encoding="utf-8").read()); return m.group(0).lower() if m else None

def round_time(r): return BEACON_GENESIS + (r - 1) * BEACON_PERIOD

def fetch_beacon(r=BEACON_ROUND):
    """Randomness of round r from at least two independent relays; they must agree, the chain hash must be the mainnet one,
    and randomness must equal SHA-256(signature) (drand's definition). Returns the randomness hex. Prints nothing."""
    import urllib.request
    got = []
    for u in RELAYS:
        try:
            info = json.loads(urllib.request.urlopen(f"{u}/{BEACON_CHAIN}/info", timeout=20).read())
            d = json.loads(urllib.request.urlopen(f"{u}/{BEACON_CHAIN}/public/{r}", timeout=20).read())
            if info["hash"] == BEACON_CHAIN and int(d["round"]) == r: got.append((d["randomness"], d["signature"]))
        except Exception: pass
    if len(got) < 2: sys.exit(f"STOP: round {r} not available from two relays (published {time.strftime('%Y-%m-%d %H:%M:%S', time.gmtime(round_time(r)))} UTC)")
    if len(set(got)) != 1: sys.exit("STOP: relays disagree on the beacon value")
    rnd, sig = got[0]
    if hashlib.sha256(bytes.fromhex(sig)).hexdigest() != rnd: sys.exit("STOP: randomness != SHA-256(signature)")
    return rnd

def labels_from_randomness(rnd_hex):
    """PREREG4 Amendment 3, exactly: byte stream = SHA-256(b'PREREG4-A3|' + randomness bytes + i as 4-byte big-endian), i = 0, 1, ...;
    read 4-byte big-endian unsigned integers u; uniform(n): take the next u, reject if u >= (2**32 // n) * n, else return u % n.
    labels = the 5 labels once each, in the order of LABELS, then 7 x LABELS[uniform(5)]; then Fisher-Yates: for i = 11 .. 1,
    j = uniform(i + 1), swap positions i and j."""
    seed = bytes.fromhex(rnd_hex); buf = b""; state = {"i": 0, "buf": b""}
    def u32():
        while len(state["buf"]) < 4:
            state["buf"] += hashlib.sha256(b"PREREG4-A3|" + seed + state["i"].to_bytes(4, "big")).digest(); state["i"] += 1
        v = int.from_bytes(state["buf"][:4], "big"); state["buf"] = state["buf"][4:]; return v
    def uniform(n):
        lim = (2**32 // n) * n
        while True:
            v = u32()
            if v < lim: return v % n
    labels = list(LABELS) + [LABELS[uniform(5)] for _ in range(7)]
    for i in range(11, 0, -1):
        j = uniform(i + 1); labels[i], labels[j] = labels[j], labels[i]
    return labels

def hidden_bytes(rnd_hex, r=BEACON_ROUND):
    return (f"salt: drand-mainnet-round-{r}-{rnd_hex}\n" + "\n".join(labels_from_randomness(rnd_hex)) + "\n").encode("utf-8")

def derive():
    """Write hidden_settings.txt and HIDDEN_SHA256.txt from the beacon round. Prints only the file hash, never a label."""
    data = hidden_bytes(fetch_beacon())
    if os.path.exists(HIDDEN) and open(HIDDEN, "rb").read() != data: sys.exit("STOP: an existing hidden_settings.txt differs from the beacon derivation")
    open(HIDDEN, "wb").write(data); h = hashlib.sha256(data).hexdigest(); open(HASHF, "w", encoding="utf-8", newline="\n").write(h + "\n")
    print(f"hidden_settings.txt written from drand round {BEACON_ROUND}; SHA-256 {h} (labels not shown)")

def verify_beacon():
    """Anyone: re-derive the file from the round number alone and compare with hidden_settings.txt and HIDDEN_SHA256.txt."""
    data = hidden_bytes(fetch_beacon()); h = hashlib.sha256(data).hexdigest()
    ok_file = os.path.exists(HIDDEN) and open(HIDDEN, "rb").read() == data; ok_hash = os.path.exists(HASHF) and committed_hash() == h
    print(f"re-derived from round {BEACON_ROUND}: SHA-256 {h}; hidden_settings.txt {'matches' if ok_file else 'DOES NOT match'};"
          f" HIDDEN_SHA256.txt {'matches' if ok_hash else 'DOES NOT match'}")
    return ok_file and ok_hash

def check(quiet=False):
    if not os.path.exists(HIDDEN): sys.exit("FAIL: hidden_settings.txt not found")
    if not os.path.exists(HASHF): sys.exit("FAIL: HIDDEN_SHA256.txt not found")
    try: labels, h = read_hidden()
    except ValueError as e: sys.exit(f"FAIL: hidden file format: {e}")
    if h != committed_hash(): sys.exit("FAIL: SHA-256 of hidden_settings.txt does not match HIDDEN_SHA256.txt")
    if open(HIDDEN, "rb").read() != hidden_bytes(fetch_beacon()): sys.exit(f"FAIL: hidden_settings.txt is not the derivation from drand round {BEACON_ROUND}")
    import subprocess
    tracked = subprocess.run(["git", "ls-files", "--error-unmatch", "hidden_settings.txt"], cwd=HERE, capture_output=True).returncode == 0
    if tracked: sys.exit("FAIL: hidden_settings.txt is tracked by git; it must not be committed before unblinding")
    if not quiet: print(f"OK: hidden file = derivation from drand round {BEACON_ROUND}, matches HIDDEN_SHA256.txt; {len(labels)} entries (labels not shown)")
    return labels

# ---------------------------------------------------------------- circuits
def backend():
    from qiskit_ibm_runtime import QiskitRuntimeService
    import ibm_run
    svc = QiskitRuntimeService(); rem = ibm_run.check(svc); return svc, svc.backend(BK), rem

def pair_circuits(label, b):
    """[(copy r, 'x'|'m', circuit)] for one entry: 10 copies of (x, mirror), each Pauli-twirled (seed 1000+r) and padded with X-X DD."""
    import ibm_more as M
    from qiskit import transpile
    from qiskit.circuit import pauli_twirl_2q_gates
    from qiskit.circuit.library import XGate
    from qiskit.transpiler import PassManager
    from qiskit.transpiler.passes import ALAPScheduleAnalysis, PadDynamicalDecoupling
    dd = PassManager([ALAPScheduleAnalysis(target=b.target), PadDynamicalDecoupling(target=b.target, dd_sequence=[XGate(), XGate()])])
    a, phi = SETTING[label]
    tc = {w: transpile(M.circ(dict(alpha=s * a + 0.0, ec=M.EC, phi=s * phi + 0.0, t=M.TSTAR)), b, optimization_level=3, seed_transpiler=7)
          for w, s in (("x", 1), ("m", -1))}
    out = []
    for r in range(NTW):
        for w in ("x", "m"): out.append((r, w, dd.run(pauli_twirl_2q_gates(tc[w], seed=1000 + r, target=b.target))))
    return out

# ---------------------------------------------------------------- features and rule
def counts_vec(c):
    v = np.zeros(8)
    for k, n in c.items(): v[int(k, 2) if isinstance(k, str) else int(k)] += n
    return v

DN = np.array([0., 1., -1., 1., -1., 0.])      # Dn of configurations (0,1),(0,2),(0,3),(1,2),(1,3),(2,3)  [ibm_more.S['dn']]
GW = np.array([0., 1., 1., -1., -1., 0.])

def features(vx, vm):
    """vx, vm: summed 8-outcome count vectors of x and of the mirror -> A, sigma_A, G, sigma_G, discarded fraction."""
    def dn(v):
        w = v[:6]; n = w.sum(); m = float(w @ DN / n); var = float(w @ DN**2 / n - m * m); return m, var / n
    (mx, vx_), (mm, vm_) = dn(vx), dn(vm); A = (mx - mm) / 2; sA = math.sqrt(vx_ + vm_) / 2
    w = vx[:6] + vm[:6]; n = w.sum(); G = float(w @ GW / n); sG = math.sqrt(max(float(w @ GW**2 / n) - G * G, 0) / n)
    return dict(A=A, A_err=sA, G=G, G_err=sG, discarded=float((vx[6:].sum() + vm[6:].sum()) / (vx.sum() + vm.sum())))

def rule(f):
    z = f["A"] / f["A_err"]
    return "anyon +" if z >= Z_A else ("anyon -" if z <= -Z_A else "no statistics signal")

def subrule(f):
    z = (f["G"] - G_MID) / f["G_err"]
    return "boson or flux" if z >= Z_G else ("fermion" if z <= -Z_G else "undetermined")

# ---------------------------------------------------------------- simulation
def sim():
    from qiskit_aer import AerSimulator
    import ibm_more as M, scipy.linalg as sl
    t0 = time.time(); svc, b, rem = backend(); simr = AerSimulator.from_backend(b, seed_simulator=41)
    out = dict(note="simulation only; nothing submitted", Z_A=Z_A, G_mid=G_MID, Z_G=Z_G, copies=NTW, exact={}, noise_model={}, hardware_resample={})
    # exact features
    for lab in LABELS:
        a, phi = SETTING[lab]
        p = {w: np.abs(sl.expm(-1j * M.H(s * a, M.EC, s * phi) * M.TSTAR) @ M.S["psi0"])**2 for w, s in (("x", 1), ("m", -1))}
        f = features(np.append(p["x"], [0, 0]) * 1e9, np.append(p["m"], [0, 0]) * 1e9); out["exact"][lab] = dict(A=f["A"], G=f["G"], Dn_x=float(p["x"] @ DN))
    # noise model: outcome distribution of every twirled copy (40,000 shots each), then multinomial resampling
    dist = {}
    for lab in LABELS:
        cs = pair_circuits(lab, b); P = {}
        for r, w, c in cs: P[(r, w)] = counts_vec(simr.run(c, shots=40000).result().get_counts()) / 40000
        dist[lab] = P; vx = sum(P[(r, "x")] for r in range(NTW)) * 4000; vm = sum(P[(r, "m")] for r in range(NTW)) * 4000
        f = features(vx, vm); out["noise_model"][lab] = dict(A=f["A"], G=f["G"], discarded=f["discarded"], cz=int(cs[0][2].count_ops().get("cz", 0)))
        print(f"{lab:10s} exact A {out['exact'][lab]['A']:+.3f} G {out['exact'][lab]['G']:+.3f} | noise model A {f['A']:+.3f} G {f['G']:+.3f}"
              f" discarded {f['discarded']:.1%}", flush=True)
    rng = np.random.default_rng(2026); acc = {}
    for sh in (5, 10, 20, 50, 100):
        ok_e, ok_l, conf, sub_ok, sub_n, zs = 0, 0, {lab: {} for lab in LABELS}, 0, 0, {lab: [] for lab in LABELS}; T = 4000
        for _ in range(T):
            labs = rng.choice(LABELS, 12); allok = True
            for lab in labs:
                vx = sum(rng.multinomial(sh, dist[lab][(r, "x")]) for r in range(NTW)); vm = sum(rng.multinomial(sh, dist[lab][(r, "m")]) for r in range(NTW))
                f = features(vx.astype(float), vm.astype(float)); pr = rule(f); ok = pr == CLASS_OF[lab]; ok_e += ok; allok &= ok
                conf[lab][pr] = conf[lab].get(pr, 0) + 1; zs[lab].append(f["A"] / f["A_err"])
                if lab in SUB_OF and pr == "no statistics signal": sub_n += 1; sub_ok += subrule(f) == SUB_OF[lab]
            ok_l += allok
        zq = {lab: [float(np.percentile(v, q)) for q in (1, 50, 99)] for lab, v in zs.items()}
        acc[sh] = dict(entry_accuracy=ok_e / (12 * T), all12_correct=ok_l / T, secondary_accuracy=sub_ok / max(sub_n, 1), confusion=conf, z_A_percentiles_1_50_99=zq)
        print(f"noise model, {sh:3d} shots x {NTW} copies per circuit: entry accuracy {ok_e / (12 * T):.5f}, P(all 12 correct) {ok_l / T:.4f},"
              f" secondary boson/fermion accuracy {sub_ok / max(sub_n, 1):.4f}; median z_A anyon+ {zq['anyon+0.5'][1]:.1f}, null classes 1-99% "
              f"[{min(zq[l][0] for l in SUB_OF):.1f}, {max(zq[l][2] for l in SUB_OF):.1f}]", flush=True)
    out["noise_model_accuracy"] = acc
    # real hardware shots (untwirled, so they still carry the coherent offset): Dec 18 jobs, resampled
    try:
        hw = json.load(open(os.path.join(HERE, "ibm_more_hw.json"))); sets = hw["job"]["settings"]; real = {}
        for s, c in zip(sets, hw["counts"]):
            if s["group"] == "scan" and s["alpha"] in (0.0, 1.0, -1.0): real[("boson" if s["alpha"] == 0 else "fermion", "x" if s["alpha"] >= 0 else "m")] = counts_vec(c)
            if s["group"] == "magnet" and abs(abs(s["phi"]) - math.pi / 2) < 1e-9: real[("magnet", "x" if s["phi"] > 0 else "m")] = counts_vec(c)
        real[("boson", "m")] = real[("boson", "x")]
        J = json.load(open(os.path.join(HERE, "ibm_job.json"))); res = svc.job(J["job_id"]).result()
        for k, m in enumerate(J["meta"]):
            if m["system"].startswith("4-site") and m["alpha"] in (0.5, -0.5):
                v = counts_vec(res[k].data.c.get_counts()); real[("anyon+0.5", "x" if m["alpha"] > 0 else "m")] = v; real[("anyon-0.5", "m" if m["alpha"] > 0 else "x")] = v
        for sh in (50, 100, 1000):
            ok_e, T = 0, 4000; per = {}; sub = {}
            for lab in LABELS:
                px, pm = real[(lab, "x")] / real[(lab, "x")].sum(), real[(lab, "m")] / real[(lab, "m")].sum(); k = 0; ks = 0
                for _ in range(T // 5):
                    vx = rng.multinomial(sh * NTW, px).astype(float); vm = rng.multinomial(sh * NTW, pm).astype(float); f = features(vx, vm)
                    k += rule(f) == CLASS_OF[lab]; ks += (lab in SUB_OF) and subrule(f) == SUB_OF[lab]
                per[lab] = k / (T // 5); ok_e += k
                if lab in SUB_OF: sub[lab] = ks / (T // 5)
            out["hardware_resample"][sh] = dict(entry_accuracy=ok_e / T, per_class=per, secondary_per_class=sub)
            print(f"real untwirled hardware shots resampled, {sh * NTW} shots per circuit: entry accuracy {ok_e / T:.5f} {per}; secondary {sub}", flush=True)
        out["hardware_features_full_shots"] = {lab: features(real[(lab, "x")], real[(lab, "m")]) for lab in LABELS}
    except Exception as e: out["hardware_resample"] = f"skipped: {type(e).__name__}: {e}"; print(out["hardware_resample"])
    out["qpu_estimate"] = ("PREREG3 jobs: 240 PUBs x 300 shots of the same twirled+DD circuits used 22 QPU s each (2 jobs). This job: 240 PUBs x 100 "
                           "shots -> between ~8 s (if time scales with shots) and 22 s (if per-PUB overhead dominates). Cap: max_execution_time 60 s.")
    out["free_seconds_at_sim"] = rem; out["seconds"] = round(time.time() - t0, 1)
    json.dump(out, open(os.path.join(HERE, "blind_sim.json"), "w"), indent=1, default=str); print(out["qpu_estimate"])

def plan():
    svc, b, rem = backend(); n = sum(len(pair_circuits(lab, b)) for lab in LABELS)
    print(f"per entry {2 * NTW} PUBs x {SH} shots; 12 entries -> {12 * 2 * NTW} PUBs, {12 * 2 * NTW * SH} shots (checked build for {n // 5} PUBs per class)")

# ---------------------------------------------------------------- hardware (only after the user's OK)
def pushed_guard():
    """Arnav's conditions: the PREREG4 commits and the commit adding HIDDEN_SHA256.txt are on origin/main, and the pushed hash file
    equals the local one. Fetches origin first."""
    import subprocess
    git = lambda *a: subprocess.run(["git", *a], cwd=HERE, capture_output=True, text=True)
    if git("fetch", "origin").returncode != 0: sys.exit("STOP: git fetch origin failed")
    for c in REQUIRED_PUSHED:
        if git("merge-base", "--is-ancestor", c, "origin/main").returncode != 0: sys.exit(f"STOP: commit {c} is not on origin/main yet")
    if git("diff", "--quiet", "origin/main", "--", "PREREG4.md", "blind_test.py").returncode != 0:
        sys.exit("STOP: PREREG4.md or blind_test.py differs from origin/main (Amendment 2 must be pushed, and nothing changed since)")
    if time.time() < round_time(BEACON_ROUND): sys.exit("STOP: the beacon round has not been published yet")
    print("OK: PREREG4 (with Amendment 3) and blind_test.py are on origin/main, unchanged; beacon round is published")

def submit():
    pushed_guard(); labels = check(quiet=True)
    from qiskit_ibm_runtime import SamplerV2
    import secrets
    svc, b, rem = backend()                                   # prints the plan and the remaining free seconds (before)
    if rem is None or rem < 100: sys.exit("STOP: fewer than 100 free seconds left")
    if os.path.exists(JOBF): sys.exit("STOP: blind_job.json exists (already submitted)")
    pubs, meta = [], []                                       # meta holds only entry index, copy and x/mirror: never a label
    for e, lab in enumerate(labels):
        for r, w, c in pair_circuits(lab, b): pubs.append(c); meta.append(dict(entry=e, copy=r, circ=w))
    del labels
    seed = secrets.randbelow(2**32); order = np.random.default_rng(seed).permutation(len(pubs)).tolist()   # shuffled submission order
    sm = SamplerV2(mode=b); sm.options.max_execution_time = 60
    job = sm.run([pubs[i] for i in order], shots=SH); jid = job.job_id(); print(f"submitted {jid}: {len(pubs)} PUBs x {SH} shots, shuffle seed {seed}", flush=True)
    json.dump(dict(job_id=jid, backend=BK, hidden_sha256=committed_hash(), shuffle_seed=seed, order=order,
                   meta=[meta[i] for i in order], submitted=time.strftime("%Y-%m-%d %H:%M:%S")), open(JOBF, "w"), indent=1)
    for _ in range(180):
        try:
            est = job.usage_estimation.get("quantum_seconds")
            if est is not None and est > 40: job.cancel(); sys.exit(f"CANCELLED: IBM estimate {est:.1f} s above 40 s")
        except SystemExit: raise
        except Exception: pass
        if str(job.status()) in ("DONE", "ERROR", "CANCELLED"): break
        time.sleep(10)
    print("status:", job.status())
    try: print("QPU s:", job.usage())
    except Exception: pass

def fetch():
    """Download the shots and save the raw counts (per PUB, and summed per entry) to blind_counts.json. Reads no label."""
    from qiskit_ibm_runtime import QiskitRuntimeService
    import ibm_run
    svc = QiskitRuntimeService(); J = json.load(open(JOBF)); job = svc.job(J["job_id"]); res = job.result()
    per_pub, V = [], {}
    for n, m in enumerate(J["meta"]):
        c = res[n].data.c.get_counts(); per_pub.append(dict(position=n, **m, counts=c))
        key = (m["entry"], m["circ"]); V[key] = V.get(key, np.zeros(8)) + counts_vec(c)
    try: used = job.usage()
    except Exception: used = None
    json.dump(dict(job_id=J["job_id"], hidden_sha256=J["hidden_sha256"], shuffle_seed=J["shuffle_seed"], quantum_seconds=used,
                   per_entry={str(e): {w: V[(e, w)].astype(int).tolist() for w in ("x", "m")} for e in range(12)}, per_pub=per_pub,
                   written=time.strftime("%Y-%m-%d %H:%M:%S")), open(COUNTSF, "w"), indent=1)
    print(f"raw counts saved to blind_counts.json; QPU seconds: {used}"); ibm_run.check(svc)   # remaining free seconds (after)

def classify_counts(per_entry):
    """THE classifier. Input: {entry index: {'x': 8 counts, 'm': 8 counts}} -- shot counts and entry indices only, no labels.
    Output: one row per entry with A, G, z values and the predicted class."""
    rows = []
    for e in sorted(per_entry, key=int):
        f = features(np.array(per_entry[e]["x"], float), np.array(per_entry[e]["m"], float)); f["entry"] = int(e)
        f["prediction"] = rule(f); f["z_A"] = f["A"] / f["A_err"]; f["z_G"] = (f["G"] - G_MID) / f["G_err"]
        f["secondary"] = subrule(f) if f["prediction"] == "no statistics signal" else None; rows.append(f)
    return rows

def classify():
    """Reads only blind_counts.json (never hidden_settings.txt) and calls classify_counts."""
    C = json.load(open(COUNTSF)); rows = classify_counts(C["per_entry"])
    for f in rows:
        print(f"entry {f['entry'] + 1:2d}: A = {f['A']:+.3f} +- {f['A_err']:.3f} (z = {f['z_A']:+.1f}), G = {f['G']:+.3f} +- {f['G_err']:.3f} -> {f['prediction']}"
              + (f" / {f['secondary']}" if f["secondary"] else ""))
    json.dump(dict(job_id=C["job_id"], hidden_sha256=C["hidden_sha256"], shuffle_seed=C["shuffle_seed"], rule=dict(Z_A=Z_A, G_mid=G_MID, Z_G=Z_G),
                   entries=rows, quantum_seconds=C["quantum_seconds"], written=time.strftime("%Y-%m-%d %H:%M:%S")), open(PRED, "w"), indent=1)
    print("-> commit blind_counts.json and blind_predictions.json, push, and only then run unblind")

def unblind():
    import subprocess
    if subprocess.run(["git", "ls-files", "--error-unmatch", "blind_predictions.json"], cwd=HERE, capture_output=True).returncode != 0:
        sys.exit("STOP: commit blind_predictions.json first")
    git = lambda *a: subprocess.run(["git", *a], cwd=HERE, capture_output=True, text=True); git("fetch", "origin")
    if not git("log", "origin/main", "--format=%h", "--", "blind_predictions.json").stdout.strip():
        sys.exit("STOP: blind_predictions.json is not on origin/main yet (Arnav pushes it before unblinding)")
    labels = check(quiet=True); P = json.load(open(PRED)); rows = []
    for e, (lab, f) in enumerate(zip(labels, P["entries"])):
        rows.append(dict(entry=e + 1, truth=lab, true_class=CLASS_OF[lab], prediction=f["prediction"], correct=f["prediction"] == CLASS_OF[lab],
                         secondary=f.get("secondary"), secondary_truth=SUB_OF.get(lab),
                         secondary_correct=(f.get("secondary") == SUB_OF[lab]) if lab in SUB_OF and f.get("secondary") else None))
    k = sum(r["correct"] for r in rows); verdict = "PASS" if k == 12 else "FAIL"
    mag_anyon = [r["entry"] for r in rows if r["truth"] == "magnet" and r["prediction"].startswith("anyon")]
    sec = [r for r in rows if r["secondary_correct"] is not None]
    out = dict(correct=k, of=12, verdict=verdict, magnets_called_anyon=mag_anyon, rows=rows,
               secondary_not_graded=dict(correct=sum(r["secondary_correct"] for r in sec), of=len(sec)))
    json.dump(out, open(os.path.join(HERE, "blind_result.json"), "w"), indent=1)
    for r in rows: print(f"entry {r['entry']:2d}: truth {r['truth']:10s} predicted {r['prediction']:16s} {'ok' if r['correct'] else 'WRONG'}")
    print(f"{k}/12 correct -> {verdict}; magnets classified as anyons: {mag_anyon or 'none'}; secondary (not graded) "
          f"{out['secondary_not_graded']['correct']}/{out['secondary_not_graded']['of']}")

if __name__ == "__main__":
    {"sim": sim, "plan": plan, "check": check, "derive": derive, "verify_beacon": verify_beacon, "submit": submit, "fetch": fetch, "classify": classify, "unblind": unblind}[sys.argv[1]]()
