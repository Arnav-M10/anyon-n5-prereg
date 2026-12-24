"""PREREG6: replication of blind test #1 (PREREG4, ibm_kingston, 12/12 PASS) on other IBM machines. Nothing is retuned: the circuits,
twirling + X-X DD, shots, features and decision rule are imported unchanged from blind_test.py (pair_circuits, features, rule,
subrule, classify_counts; Z_A = 5, G_mid = 0.40, Z_G = 3; 10 twirled copies x (circuit, mirror) x 100 shots per entry, 12 entries).
Per machine: its own drand mainnet round (MACHINES below) -> 12 new labels by the PREREG4 Amendment 3 algorithm with the domain prefix
b"PREREG6|<backend>|" instead of b"PREREG4-A3|". Files (new names; no PREREG4 file is touched):
    hidden6_<bk>.txt (never committed before unblinding), HIDDEN6_SHA256_<bk>.txt, blind6_job_<bk>.json, blind6_counts_<bk>.json,
    blind6_predictions_<bk>.json, blind6_result_<bk>.json, blind6_sim_<bk>.json
Modes (argument 2 = backend name):
    sim BK        noiseless + noise-model simulation of the classifier for that backend (nothing submitted; reads no label)
    derive BK     after the round is published: write hidden6/HIDDEN6_SHA256 (prints only the hash)
    submit BK     only after Arnav's OK: guards (PREREG6 + blind6.py on origin/main unchanged, round published, hidden file = derivation,
                  not tracked), plan "open", free seconds printed, one Sampler job, max_execution_time 60 s, cancel if IBM estimate > 60 s.
                  Resubmission only if the recorded job never returned data (status ERROR/CANCELLED without results): once, reported.
    fetch BK      raw counts per PUB and per entry -> blind6_counts_<bk>.json (no labels)
    classify BK   blind_test.classify_counts on the counts only -> blind6_predictions_<bk>.json
    unblind BK    only after blind6_predictions_<bk>.json is on origin/main: compare with the hidden labels -> blind6_result_<bk>.json
Never reads or prints the API key."""
import os, sys, json, math, time, hashlib, subprocess
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import numpy as np
import blind_test as BT

MACHINES = {"ibm_fez": 6755486}       # backend -> drand mainnet round (PREREG6): published 2026-12-24 07:00:00 UTC
LABELS, CLASS_OF, SUB_OF = BT.LABELS, BT.CLASS_OF, BT.SUB_OF
F = lambda kind, bk: os.path.join(HERE, {"hidden": f"hidden6_{bk}.txt", "hash": f"HIDDEN6_SHA256_{bk}.txt", "job": f"blind6_job_{bk}.json",
                                          "counts": f"blind6_counts_{bk}.json", "pred": f"blind6_predictions_{bk}.json",
                                          "result": f"blind6_result_{bk}.json", "sim": f"blind6_sim_{bk}.json"}[kind])
git = lambda *a: subprocess.run(["git", *a], cwd=HERE, capture_output=True, text=True)

def labels_from_randomness(rnd_hex, bk, pre=None):
    """PREREG4 Amendment 3 algorithm, domain prefix b'PREREG6|' + backend + b'|'."""
    seed = bytes.fromhex(rnd_hex); pre = pre or b"PREREG6|" + bk.encode() + b"|"; state = {"i": 0, "buf": b""}
    def u32():
        while len(state["buf"]) < 4:
            state["buf"] += hashlib.sha256(pre + seed + state["i"].to_bytes(4, "big")).digest(); state["i"] += 1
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

def hidden_bytes(rnd_hex, bk):
    r = MACHINES[bk]; return (f"salt: drand-mainnet-round-{r}-{rnd_hex}\n" + "\n".join(labels_from_randomness(rnd_hex, bk)) + "\n").encode("utf-8")

def read_hidden(bk):
    raw = open(F("hidden", bk), "rb").read(); lines = [l.strip() for l in raw.decode("utf-8").splitlines() if l.strip()]
    labels = lines[1:]; assert len(labels) == 12 and all(l in LABELS for l in labels); return labels, hashlib.sha256(raw).hexdigest()

def committed_hash(bk): return open(F("hash", bk), encoding="utf-8").read().strip().lower()

def derive(bk):
    r = MACHINES[bk]; data = hidden_bytes(BT.fetch_beacon(r), bk)
    if os.path.exists(F("hidden", bk)) and open(F("hidden", bk), "rb").read() != data: sys.exit("STOP: existing hidden file differs from the derivation")
    open(F("hidden", bk), "wb").write(data); h = hashlib.sha256(data).hexdigest(); open(F("hash", bk), "w", encoding="utf-8", newline="\n").write(h + "\n")
    print(f"{os.path.basename(F('hidden', bk))} written from drand round {r}; SHA-256 {h} (labels not shown)")

def check(bk):
    r = MACHINES[bk]
    if time.time() < BT.round_time(r): sys.exit("STOP: beacon round not yet published")
    labels, h = read_hidden(bk)
    if h != committed_hash(bk): sys.exit("FAIL: hidden file hash != HIDDEN6_SHA256 file")
    if open(F("hidden", bk), "rb").read() != hidden_bytes(BT.fetch_beacon(r), bk): sys.exit("FAIL: hidden file is not the derivation from its round")
    if git("ls-files", "--error-unmatch", os.path.basename(F("hidden", bk))).returncode == 0: sys.exit("FAIL: hidden file is tracked by git")
    return labels

def backend(bk):
    from qiskit_ibm_runtime import QiskitRuntimeService
    import ibm_run
    svc = QiskitRuntimeService(); rem = ibm_run.check(svc); return svc, svc.backend(bk), rem

def sim(bk):
    """As blind_test.sim (exact features; noise model of this backend; multinomial resampling at 100 shots x 10 copies)."""
    from qiskit_aer import AerSimulator
    import ibm_more as M, scipy.linalg as sl
    t0 = time.time(); svc, b, rem = backend(bk); simr = AerSimulator.from_backend(b, seed_simulator=41); DN = BT.DN
    out = dict(backend=bk, note="simulation only; nothing submitted", exact={}, noise_model={})
    dist = {}
    for lab in LABELS:
        a, phi = BT.SETTING[lab]
        p = {w: np.abs(sl.expm(-1j * M.H(s * a, M.EC, s * phi) * M.TSTAR) @ M.S["psi0"])**2 for w, s in (("x", 1), ("m", -1))}
        fe = BT.features(np.append(p["x"], [0, 0]) * 1e9, np.append(p["m"], [0, 0]) * 1e9); out["exact"][lab] = dict(A=fe["A"], G=fe["G"])
        cs = BT.pair_circuits(lab, b); P = {}
        for r, w, c in cs: P[(r, w)] = BT.counts_vec(simr.run(c, shots=40000).result().get_counts()) / 40000
        dist[lab] = P; vx = sum(P[(r, "x")] for r in range(BT.NTW)) * 4000; vm = sum(P[(r, "m")] for r in range(BT.NTW)) * 4000
        f = BT.features(vx, vm); out["noise_model"][lab] = dict(A=f["A"], G=f["G"], discarded=f["discarded"], cz=int(cs[0][2].count_ops().get("cz", 0)),
                                                              depth=cs[0][2].depth(), qubits=sorted({cs[0][2].find_bit(q).index for i in cs[0][2].data for q in i.qubits}))
        print(f"{lab:10s} exact A {fe['A']:+.3f} G {fe['G']:+.3f} | noise model A {f['A']:+.3f} G {f['G']:+.3f} discarded {f['discarded']:.1%}", flush=True)
    rng = np.random.default_rng(2026); T = 4000; ok_e = ok_l = sub_ok = sub_n = 0; conf = {lab: {} for lab in LABELS}
    for _ in range(T):
        labs = rng.choice(LABELS, 12); allok = True
        for lab in labs:
            vx = sum(rng.multinomial(BT.SH, dist[lab][(r, "x")]) for r in range(BT.NTW)); vm = sum(rng.multinomial(BT.SH, dist[lab][(r, "m")]) for r in range(BT.NTW))
            f = BT.features(vx.astype(float), vm.astype(float)); pr = BT.rule(f); ok = pr == CLASS_OF[lab]; ok_e += ok; allok &= ok
            conf[lab][pr] = conf[lab].get(pr, 0) + 1
            if lab in SUB_OF and pr == "no statistics signal": sub_n += 1; sub_ok += BT.subrule(f) == SUB_OF[lab]
        ok_l += allok
    out["noise_model_accuracy_100shots"] = dict(entry_accuracy=ok_e / (12 * T), all12_correct=ok_l / T, secondary_accuracy=sub_ok / max(sub_n, 1), confusion=conf)
    print(f"noise model, {BT.SH} shots x {BT.NTW} copies: entry accuracy {ok_e / (12 * T):.5f}, P(all 12 correct) {ok_l / T:.4f}, secondary {sub_ok / max(sub_n, 1):.4f}")
    out["free_seconds"] = rem; out["seconds"] = round(time.time() - t0, 1); json.dump(out, open(F("sim", bk), "w"), indent=1, default=str)

def pushed_guard(bk):
    if git("fetch", "origin").returncode != 0: sys.exit("STOP: git fetch origin failed")
    for f in ("PREREG6.md", "blind6.py", "blind_test.py"):
        if not git("log", "origin/main", "--format=%h", "--", f).stdout.strip(): sys.exit(f"STOP: {f} is not on origin/main")
        if git("diff", "--quiet", "origin/main", "--", f).returncode != 0: sys.exit(f"STOP: {f} differs from origin/main")
    print("OK: PREREG6.md, blind6.py and blind_test.py are on origin/main, unchanged")

def submit(bk):
    pushed_guard(bk); labels = check(bk)
    from qiskit_ibm_runtime import SamplerV2
    import secrets
    svc, b, rem = backend(bk)
    if rem is None or rem < 100: sys.exit("STOP: fewer than 100 free seconds left")
    prev = None
    if os.path.exists(F("job", bk)):
        J = json.load(open(F("job", bk)))
        if J.get("resubmitted"): sys.exit("STOP: already resubmitted once")
        st = str(svc.job(J["job_id"]).status())
        if st not in ("ERROR", "CANCELLED"): sys.exit(f"STOP: job {J['job_id']} has status {st}; a job is never rerun unless it returned no data")
        try: svc.job(J["job_id"]).result(); sys.exit("STOP: the earlier job has results; never rerun")
        except SystemExit: raise
        except Exception: prev = dict(job_id=J["job_id"], status=st)
    pubs, meta = [], []
    for e, lab in enumerate(labels):
        for r, w, c in BT.pair_circuits(lab, b): pubs.append(c); meta.append(dict(entry=e, copy=r, circ=w))
    del labels
    seed = secrets.randbelow(2**32); order = np.random.default_rng(seed).permutation(len(pubs)).tolist()
    sm = SamplerV2(mode=b); sm.options.max_execution_time = 60
    job = sm.run([pubs[i] for i in order], shots=BT.SH); jid = job.job_id(); print(f"submitted {jid} on {bk}: {len(pubs)} PUBs x {BT.SH} shots, shuffle seed {seed}", flush=True)
    json.dump(dict(job_id=jid, backend=bk, hidden_sha256=committed_hash(bk), shuffle_seed=seed, order=order, meta=[meta[i] for i in order],
                   submitted=time.strftime("%Y-%m-%d %H:%M:%S"), resubmitted=prev is not None, earlier_job=prev), open(F("job", bk), "w"), indent=1)
    for _ in range(180):
        try:
            est = job.usage_estimation.get("quantum_seconds")
            if est is not None and est > 60: job.cancel(); sys.exit(f"CANCELLED: IBM estimate {est:.1f} s above 60 s")
        except SystemExit: raise
        except Exception: pass
        if str(job.status()) in ("DONE", "ERROR", "CANCELLED"): break
        time.sleep(10)
    print("status:", job.status())

def fetch(bk):
    from qiskit_ibm_runtime import QiskitRuntimeService
    import ibm_run
    svc = QiskitRuntimeService(); J = json.load(open(F("job", bk))); job = svc.job(J["job_id"]); res = job.result(); per_pub, V = [], {}
    for n, m in enumerate(J["meta"]):
        c = res[n].data.c.get_counts(); per_pub.append(dict(position=n, **m, counts=c)); key = (m["entry"], m["circ"]); V[key] = V.get(key, np.zeros(8)) + BT.counts_vec(c)
    try: used = job.usage()
    except Exception: used = None
    json.dump(dict(backend=bk, job_id=J["job_id"], hidden_sha256=J["hidden_sha256"], shuffle_seed=J["shuffle_seed"], quantum_seconds=used,
                   per_entry={str(e): {w: V[(e, w)].astype(int).tolist() for w in ("x", "m")} for e in range(12)}, per_pub=per_pub,
                   written=time.strftime("%Y-%m-%d %H:%M:%S")), open(F("counts", bk), "w"), indent=1)
    print(f"raw counts saved; QPU seconds: {used}"); ibm_run.check(svc)

def classify(bk):
    C = json.load(open(F("counts", bk))); rows = BT.classify_counts(C["per_entry"])
    for f in rows:
        print(f"entry {f['entry'] + 1:2d}: A = {f['A']:+.3f} +- {f['A_err']:.3f} (z = {f['z_A']:+.1f}), G = {f['G']:+.3f} -> {f['prediction']}" + (f" / {f['secondary']}" if f["secondary"] else ""))
    json.dump(dict(backend=bk, job_id=C["job_id"], hidden_sha256=C["hidden_sha256"], rule=dict(Z_A=BT.Z_A, G_mid=BT.G_MID, Z_G=BT.Z_G), entries=rows,
                   quantum_seconds=C["quantum_seconds"], written=time.strftime("%Y-%m-%d %H:%M:%S")), open(F("pred", bk), "w"), indent=1)

def unblind(bk):
    git("fetch", "origin")
    if not git("log", "origin/main", "--format=%h", "--", os.path.basename(F("pred", bk))).stdout.strip(): sys.exit("STOP: predictions not on origin/main yet")
    labels = check(bk); P = json.load(open(F("pred", bk))); rows = []
    for e, (lab, f) in enumerate(zip(labels, P["entries"])):
        rows.append(dict(entry=e + 1, truth=lab, true_class=CLASS_OF[lab], prediction=f["prediction"], correct=f["prediction"] == CLASS_OF[lab],
                         secondary=f.get("secondary"), secondary_truth=SUB_OF.get(lab),
                         secondary_correct=(f.get("secondary") == SUB_OF[lab]) if lab in SUB_OF and f.get("secondary") else None))
    k = sum(r["correct"] for r in rows); sec = [r for r in rows if r["secondary_correct"] is not None]
    out = dict(backend=bk, correct=k, of=12, verdict="PASS" if k == 12 else "FAIL", rows=rows,
               magnets_called_anyon=[r["entry"] for r in rows if r["truth"] == "magnet" and r["prediction"].startswith("anyon")],
               secondary_not_graded=dict(correct=sum(r["secondary_correct"] for r in sec), of=len(sec)))
    json.dump(out, open(F("result", bk), "w"), indent=1)
    for r in rows: print(f"entry {r['entry']:2d}: truth {r['truth']:10s} predicted {r['prediction']:16s} {'ok' if r['correct'] else 'WRONG'}")
    print(f"{bk}: {k}/12 -> {out['verdict']}")

if __name__ == "__main__":
    {"sim": sim, "derive": derive, "submit": submit, "fetch": fetch, "classify": classify, "unblind": unblind}[sys.argv[1]](sys.argv[2])
