"""Diagnostic B (Arnav, Dec 23; post-hoc, original Y, N=5, reference known): were the N=5 networks undertrained?
Continues COPIES of gpu_net_N5.pt (old) and fd2_N5_s0_net.pt (fermiondet2) for 8000 steps with batched energy, a fresh Adam at lr 5e-4,
cosine to 2e-5. The originals are only read. Alphas per step as in each network's own training (old: 4 stratified; fd2: 0, 1 + 4 stratified).
Usage: python n5_continue.py time KIND M STEPS | verify | train KIND M STEPS TAG | eval OUT TAG_OLD TAG_FD2"""
import os, sys, math, time, json
HERE = os.path.dirname(os.path.abspath(__file__)); os.chdir(HERE); sys.path.insert(0, HERE)
import numpy as np, torch
import star_pinn as S
argv = sys.argv; sys.argv = argv[:1]
import fermiondet2 as F2, gpu_param_pinn as g, sdr
sys.argv = argv
Y = S.geo_of("Y"); SRC = {"old": "gpu_net_N5.pt", "fd2": "fd2_N5_s0_net.pt"}; SEED = {"old": 5051, "fd2": 5052}; N = 5; LR, ETA = 5e-4, 2e-5
def load(kind, path):
    torch.set_default_dtype(torch.float32); net = S.OldNet(N, Y) if kind == "old" else F2.FD2Net(N)
    sd = torch.load(path, map_location=torch.get_default_device(), weights_only=False); net.load_state_dict(sd.get("net", sd)); return net
def energy(kind, net, X, W, A, a, extras=False):
    if kind == "old": return S.energy_b(net, X, W, A, a, extras=extras)
    x = X.clone().requires_grad_(True); Phi = F2.forward_b(net, x, A, a)          # = fermiondet2.energy_b on concatenated samples
    gR = torch.autograd.grad(Phi.real.sum(), x, create_graph=True)[0]; gI = torch.autograd.grad(Phi.imag.sum(), x, create_graph=True)[0]
    th = S.theta_b(Y, x, A); dth = torch.autograd.grad(th.sum(), x)[0]; D = torch.complex(gR, gI) - 1j * a * dth * Phi[:, None]
    return (W * (D.abs()**2).sum(1)).sum() / (W * Phi.abs()**2).sum()
def alphas(kind, rng): return ([0.0, 1.0] if kind == "fd2" else []) + list((np.arange(4) + rng.random(4)) / 4)
def step(kind, net, opt, M, rng):
    al = alphas(kind, rng); opt.zero_grad(); loss = 0.0
    for a in al:
        X, W, A = S.sample(Y, N, M, rng); l = energy(kind, net, X, W, A, float(a)) / len(al); l.backward(); loss += float(l.detach())
    return loss
def timing(kind, M, n):
    torch.set_default_device("cuda"); net = load(kind, SRC[kind]); opt = torch.optim.Adam(net.parameters(), lr=0.0); rng = np.random.default_rng(1); ts = []
    for _ in range(n): t = time.time(); step(kind, net, opt, M, rng); torch.cuda.synchronize(); ts.append(time.time() - t)
    print(f"{kind} N=5 M={M}: median {np.median(ts[2:]):.3f} s/step, peak {torch.cuda.max_memory_reserved() / 1e9:.2f} GB", flush=True)
def verify():
    torch.set_default_device("cpu"); torch.set_num_threads(8); ok = True
    for kind in SRC:
        net = load(kind, SRC[kind]); ref = net
        if kind == "old": ref = g.ParamNet(N); ref.load_state_dict(net.state_dict())
        torch.set_default_dtype(torch.float64); net = net.double(); ref = ref.double()
        regs = sdr.sample(N, 128, np.random.default_rng(3)); X, W, A = S.sample(Y, N, 128, np.random.default_rng(3))
        for a in (0.0, 0.5, 1.0):
            e0, e1 = float(g.energy(ref, regs, a, detach=True)), float(energy(kind, net, X, W, A, a)); ok &= abs(e0 - e1) < 1e-10; print(kind, a, e0, e1, f"{abs(e0 - e1):.1e}")
    print("N5 VERIFY", "PASS" if ok else "FAIL"); return 0 if ok else 1
def train(kind, M, steps, tag):
    if tag + "_net.pt" in SRC.values(): sys.exit("refusing to overwrite an original")
    if os.path.exists(f"{tag}_net.pt"): return 0
    torch.set_default_device("cuda"); torch.set_num_threads(2); net = load(kind, SRC[kind]); ck = f"{tag}_ckpt.pt"
    opt = torch.optim.Adam(net.parameters(), lr=LR); sch = torch.optim.lr_scheduler.CosineAnnealingLR(opt, steps, eta_min=ETA); rng = np.random.default_rng(SEED[kind]); it0, sec, nonf = 0, 0.0, 0
    if os.path.exists(ck):
        st = torch.load(ck, map_location="cuda", weights_only=False); net.load_state_dict(st["net"]); opt.load_state_dict(st["opt"]); sch.load_state_dict(st["sched"]); it0, sec, nonf = st["it"], st["sec"], st["nonf"]; rng.bit_generator.state = st["rng"]
    S.log(f"{tag}: continue {SRC[kind]} steps {it0}->{steps} M={M} lr {LR}->{ETA} seed {SEED[kind]}"); hist = []; bad = 0
    def save(it):
        torch.save(dict(net=net.state_dict(), opt=opt.state_dict(), sched=sch.state_dict(), it=it, sec=sec, nonf=nonf, rng=rng.bit_generator.state), ck + ".tmp"); os.replace(ck + ".tmp", ck)
    it = it0
    while it < steps:
        if os.path.exists("PAUSE"): save(it); S.log(f"{tag}: PAUSE at {it}"); return 3
        t = time.time(); loss = step(kind, net, opt, M, rng)
        if not (math.isfinite(loss) and all(bool(p.grad.isfinite().all()) for p in net.parameters() if p.grad is not None)):
            bad += 1; nonf += 1; S.log(f"{tag} step {it}: non-finite, redrawn ({bad})")
            if bad >= 20: return 6
            continue
        bad = 0; opt.step(); sch.step(); d = time.time() - t; sec += d; hist.append(loss)
        if it % 250 == 0 or it == steps - 1: S.log(f"{tag} step {it} mean E {np.mean(hist[-100:]):.4f}  {d:.2f}s/step")
        it += 1
        if it % 200 == 0 or it == steps: save(it)
    torch.save(net.state_dict(), f"{tag}_net.pt"); json.dump(dict(tag=tag, kind=kind, source=SRC[kind], M=M, steps=steps, lr=LR, eta_min=ETA, seed=SEED[kind], hours=round(sec / 3600, 2), nonfinite=nonf), open(f"{tag}_train.json", "w"), indent=1)
    S.log(f"{tag}: done ({sec / 3600:.2f} h)"); return 0
def evaluate(out, told, tfd):
    """All four networks on identical samples; selection seed 630001 (40 reps), report seed 630002 (blocks of 40 until sigma <= 0.05% everywhere, max 2000)."""
    torch.set_default_device("cuda"); specs = {"old_before": ("old", SRC["old"]), "old_after": ("old", told + "_net.pt"), "fd2_before": ("fd2", SRC["fd2"]), "fd2_after": ("fd2", tfd + "_net.pt")}
    nets = {k: (kd, load(kd, p)) for k, (kd, p) in specs.items()}; torch.set_default_dtype(torch.float64); nets = {k: (kd, n.double()) for k, (kd, n) in nets.items()}
    AL = S.AL; R = json.load(open("n5_grade.json"))["N5_reference"]; res = {}; t0 = time.time()
    for part, seed, lo, hi in (("sel", 630001, 40, 40), ("rep", 630002, 160, 2000)):
        rng = np.random.default_rng(seed); E = {k: {str(a): [] for a in AL} for k in nets}; r = 0
        while True:
            X, W, A = S.sample(Y, N, 8192, rng)
            for k, (kd, n) in nets.items():
                for a in AL: E[k][str(a)].append(float(energy(kd, n, X, W, A, a).detach()))
            r += 1
            if r % 40 == 0:
                w = max(np.std(v, ddof=1) / math.sqrt(r) / np.mean(v) for d in E.values() for v in d.values()); print(f"{part} {r} reps, worst sigma {100 * w:.4f}%, {time.time() - t0:.0f}s", flush=True)
                res[part] = E; json.dump(res, open(out, "w"))
                if r >= lo and (w <= 5e-4 or r >= hi): break
    se = lambda v: float(np.std(v, ddof=1) / math.sqrt(len(v))); T = {}
    for a in AL:
        k = str(a); ref = R[k]["E"]; row = dict(ref=ref, ref_sys_pct=100 * R[k]["sys"] / ref)
        if a == 1.0: ref = row["ref"] = S.exact_fermion_E(Y, N); row["ref_sys_pct"] = 0.0
        for n in nets: v = res["rep"][n][k]; row[n] = dict(E=float(np.mean(v)), err_pct=100 * (np.mean(v) / ref - 1), sigma_pct=100 * se(v) / ref)
        for w in ("before", "after"):
            c = min(("old_" + w, "fd2_" + w), key=lambda n: np.mean(res["sel"][n][k])); row["ens_" + w] = dict(chosen=c, err_pct=row[c]["err_pct"])
        for kd in ("old", "fd2"): d = np.array(res["rep"][kd + "_after"][k]) - np.array(res["rep"][kd + "_before"][k]); row[kd + "_change_pct"] = [100 * float(d.mean()) / ref, 100 * se(d) / ref]
        T[k] = row; print(k, " ".join(f"{n} {row[n]['err_pct']:+.3f}({row[n]['sigma_pct']:.3f})" for n in nets), "ens", f"{row['ens_before']['err_pct']:+.3f} -> {row['ens_after']['err_pct']:+.3f}", flush=True)
    res["table"] = T; json.dump(res, open(out, "w"), indent=1); return 0
if __name__ == "__main__":
    c, a = sys.argv[1], sys.argv[2:]
    if c == "time": timing(a[0], int(a[1]), int(a[2]))
    elif c == "verify": sys.exit(verify())
    elif c == "train": sys.exit(train(a[0], int(a[1]), int(a[2]), a[3]))
    elif c == "eval": sys.exit(evaluate(*a))
