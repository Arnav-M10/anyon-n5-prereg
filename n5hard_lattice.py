"""N=5 lattice reference on the hard Y (1.0, 0.75, 0.55), same recipe as the N=5 reference of the original Y: k = 1, 1.25, 1.5, 1.75, 2, five
alphas, h^2 + h^3 on the three finest grids. k = 1, 1.25: star_lattice.run (in RAM). k >= 1.5: lattice_lowmem (disk-backed), unmodified, with
only the arm lengths replaced in this process, in its own folder n5hard_lat/ (nothing in lat/ is touched).
Usage: all | job KIND k [alpha]   (KIND build/solve; internal) | check"""
import os, sys, json, math, time, subprocess, threading
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
WORK, OUT = os.path.join(HERE, "n5hard_lat"), os.path.join(HERE, "n5hard_lattice.json"); AL = [0.0, 0.25, 0.5, 0.75, 1.0]; N = 5; JOBS = 3; KEEP_MB = 5000
import lattice_ref as LR, star_lattice as L
G0 = L.geo_of("HARD")
def log(s):
    with open(os.path.join(HERE, "n5hard_lattice_log.txt"), "a") as f: f.write(f"[{time.strftime('%F %T')}] {s}\n")
def job(kind, n, k, a=None):
    os.makedirs(WORK, exist_ok=True); os.chdir(WORK); LR.geometry = lambda kk: L.geometry(kk, G0["L"], G0["PHI"])
    import lattice_lowmem as LL
    threading.Thread(target=LL.watchdog, daemon=True).start()
    if kind == "build": LL.build(n, k)
    else: LL.solve(n, k, a)
def spawn(*a): return subprocess.Popen([sys.executable, os.path.join(HERE, "n5hard_lattice.py"), "job", *map(str, a)], stdout=open(os.path.join(HERE, "n5hard_lattice_console.txt"), "a"), stderr=subprocess.STDOUT,
                                       env=dict(os.environ, OMP_NUM_THREADS="3", OPENBLAS_NUM_THREADS="3", MKL_NUM_THREADS="3"), creationflags=0x4000)   # below-normal priority
def state(k, a):
    f = os.path.join(WORK, f"lat/N{N}_k{k}/alpha_{a}/state.json")
    try: return json.load(open(f)).get("E")
    except Exception: return None
def grid(k):
    for t in range(100):
        if spawn("build", N, k).wait() == 0: break
        log(f"k={k}: build interrupted, retry in 120 s"); time.sleep(120)
    else: raise SystemExit(f"k={k}: build failed")
    meta = json.load(open(os.path.join(WORK, f"lat/N{N}_k{k}/struct/meta.json"))); need = meta["dim"] * 16 * 2.2 / 2**20 + 600; log(f"k={k}: m={meta['m']} dim {meta['dim']:,}, about {need:.0f} MB per job")
    todo = [a for a in AL if state(k, a) is None]; run, fails = {}, 0; t0 = time.time()
    while todo or run:
        for a in list(run):
            if run[a].poll() is None: continue
            rc = run.pop(a).returncode
            if state(k, a) is None:
                todo.append(a); fails += rc != 3; log(f"k={k} alpha={a}: exit {rc}, resumes from its checkpoint")
                if fails > 15: raise SystemExit(f"k={k}: too many failures")
            else: log(f"k={k} alpha={a}: E = {state(k, a):.8f} ({(time.time() - t0) / 60:.0f} min since the grid started)")
        if todo and len(run) < JOBS and LR.free_mb() - need > KEEP_MB: a = todo.pop(0); run[a] = spawn("solve", N, k, a); log(f"k={k} alpha={a}: started, free RAM {LR.free_mb():.0f} MB"); time.sleep(40)
        time.sleep(20)
    res = json.load(open(OUT)); res[f"HARD_N{N}_k{k}"] = dict(geo="HARD", L=G0["L"], N=N, k=k, m=meta["m"], h=meta["h"], heff=meta["heff"], V=meta["V"], dim=meta["dim"], free_fermion_sum=meta["free_fermion_sum"], E={str(a): state(k, a) for a in AL}); json.dump(res, open(OUT, "w"), indent=1)
def everything():
    log("start"); L.run(OUT, "HARD", N, [1.0, 1.25], AL); log("k = 1, 1.25 done (in RAM)")
    for k in (1.5, 1.75, 2.0):
        if f"HARD_N{N}_k{k}" not in json.load(open(OUT)): grid(k)
    X = L.extrap(OUT)[f"HARD_N{N}"]; [log(f"alpha {a}: {v['E']:.5f} +- {v['sys']:.5f}") for a, v in X.items()]
    open(os.path.join(HERE, "n5hard_LATTICE_DONE"), "w").write(time.strftime("%F %T")); log("DONE")
if __name__ == "__main__":
    c = sys.argv[1]
    if c == "job": job(sys.argv[2], int(sys.argv[3]), float(sys.argv[4]), float(sys.argv[5]) if len(sys.argv) > 5 else None)
    elif c == "all": everything()
    elif c == "check":                                     # low-memory path on the hard Y, N=4 k=1: must equal star_lattice_hard.json
        [spawn("build", 4, 1.0).wait()] + [spawn("solve", 4, 1.0, a).wait() for a in (0.0, 0.5)]
        ref = json.load(open(os.path.join(HERE, "star_lattice_hard.json")))["HARD_N4_k1.0"]["E"]
        for a in (0.0, 0.5): print(a, json.load(open(os.path.join(WORK, f"lat/N4_k1.0/alpha_{a}/state.json")))["E"] - ref[str(a)])
