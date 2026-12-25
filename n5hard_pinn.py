"""N=5 rehearsal on the known hard Y (1.0, 0.75, 0.55) (Arnav, Dec 24): B's full path from scratch, same settings, in new files.
  old_a : gpu_param_pinn N=5 recipe        8000 steps, M 2048, 4 stratified alphas,        Adam 2e-3 -> 4e-5, torch 5,   numpy 1005
  fd2_a : fermiondet2 N=5 recipe           8000 steps, M 2048, alphas 0, 1 + 4 stratified, Adam 2e-3 -> 4e-5, torch 205, numpy 2005, warm start from old_a
  old_b : n5_continue on old_a             8000 steps, M 8192, 4 stratified,               fresh Adam 5e-4 -> 2e-5, numpy 5051
  fd2_b : n5_continue on fd2_a             8000 steps, M 8192, 0, 1 + 4 stratified,        fresh Adam 5e-4 -> 2e-5, numpy 5052
Networks: star_pinn.OldNet, and FD2 = star_pinn.FD1Net with fermiondet2's bounded exponent and safe envelope (checked against fermiondet2).
Resume bug fixed: every Sobol sequence gets an integer seed drawn from the saved generator, so a resumed run continues the same stream.
Training uses the energy functional only. No reference value is read here. Out of memory: exit 5 (retry from checkpoint), M is never cut.
Usage: verify | time STAGE STEPS | train STAGE [SEEDSHIFT] | eval | bounds"""
import os, sys, math, time, json
HERE = os.path.dirname(os.path.abspath(__file__)); os.chdir(HERE); sys.path.insert(0, HERE)
import numpy as np, torch
from scipy.stats import qmc
import star_pinn as S
N, GEO, LOGF = 5, "HARD", "n5hard_log.txt"; S.LOGF = LOGF; GLO, GHI = 0.5, 4.0; AL = S.AL
STAGES = {"old_a": dict(kind="old", src=None, M=2048, lr=2e-3, eta=4e-5, ts=5, rs=1005),
          "fd2_a": dict(kind="fd2", src="old_a", M=2048, lr=2e-3, eta=4e-5, ts=205, rs=2005),
          "old_b": dict(kind="old", src="old_a", M=8192, lr=5e-4, eta=2e-5, ts=None, rs=5051),
          "fd2_b": dict(kind="fd2", src="fd2_a", M=8192, lr=5e-4, eta=2e-5, ts=None, rs=5052)}
STEPS = 8000; tag_of = lambda s: f"n5h_{s}"

class FD2(S.FD1Net):
    def __init__(self, N, geo, width=64):
        super().__init__(N, geo, width); p = (2.0 + 0.1 * (N - 3) - GLO) / (GHI - GLO)
        with torch.no_grad(): self.g.copy_(torch.tensor([math.log(p / (1 - p)), 0.0, 0.0]))
    def gamma(self, a): return GLO + (GHI - GLO) * torch.sigmoid(self.g[0] + self.g[1] * a + self.g[2] * a**2)
    def trunk(self, x, A, alpha):                         # network part as OldNet.trunk; envelope as FD2Net.env_from (safe form)
        n = self.N; a = torch.full_like(x[:, 0], alpha); c, s = S.cs(self.geo, x, A); zr, zi = x * c, x * s
        oh = torch.nn.functional.one_hot(A, self.na).to(x.dtype)
        h1 = self.phi(torch.stack([zr, zi] + [x * oh[..., q] for q in range(self.na)] + [x**2, a[:, None].expand_as(x)], -1)).sum(1); h2, D = 0, []
        for k in range(n):
            for l in range(k + 1, n):
                d = torch.sqrt((zr[:, k] - zr[:, l])**2 + (zi[:, k] - zi[:, l])**2 + 1e-30); D.append(d); same = (A[:, k] == A[:, l]).to(x.dtype)
                h2 = h2 + self.psi(torch.stack([d, same * x[:, k] * x[:, l], d**2, a], -1))
        Lv = torch.tensor(self.geo["L"], dtype=x.dtype, device=x.device)[A]; rho = torch.sqrt((x**2).sum(1) + 1e-12)
        return self.rho(torch.cat([h1, h2, a[:, None]], -1)), torch.prod(1 - (x / Lv)**2, 1) * torch.prod(torch.stack(D, -1) / rho[:, None], 1) * rho ** self.gamma(alpha)
S.NETS["fd2"] = FD2                                        # only inside this process; star_pinn.py itself is unchanged

def warm_start(net, path):                                 # = fermiondet2.warm_start with the source file as an argument
    old = torch.load(path, map_location="cpu", weights_only=False); sd = net.state_dict(); last = "rho.4"
    for k, v in old.items():
        if k != "g" and not k.startswith(last): sd[k] = v.to(sd[k].dtype).to(sd[k].device)
    sd[last + ".weight"][0] = old[last + ".weight"][0].to(sd[last + ".weight"].device); sd[last + ".bias"][0] = float(old[last + ".bias"][0])
    al = np.linspace(0, 1, 201); go = old["g"].double().cpu().numpy(); p = np.clip((go[0] + go[1] * al + go[2] * al**2 - GLO) / (GHI - GLO), 1e-3, 1 - 1e-3)
    cf = np.polyfit(al, np.log(p / (1 - p)), 2)[::-1].copy(); sd["g"] = torch.tensor(cf, dtype=sd["g"].dtype, device=sd["g"].device); net.load_state_dict(sd)

def sample(geo, n, M, rng):                                # star_pinn.sample with an integer seed per Sobol sequence (resume-safe)
    L = geo["L"]; Xs, Ws, As = [], [], []; dt = torch.get_default_dtype()
    for c in S.sectors(n, len(L)):
        arms = tuple(a for a in range(len(L)) for _ in range(c[a])); t = np.clip(qmc.Sobol(d=n, scramble=True, seed=int(rng.integers(2**62))).random(M), 1e-9, 1 - 1e-12)
        Lv = np.array([L[a] for a in arms]); w = np.prod(2 * Lv * t, 1) / np.prod([math.factorial(k) for k in c]) / M
        Xs.append(torch.tensor(Lv * t**2, dtype=dt)); Ws.append(torch.tensor(w, dtype=dt)); As.append(torch.tensor(arms, dtype=torch.long).expand(M, -1))
    return torch.cat(Xs), torch.cat(Ws), torch.cat(As)

def alphas(kind, rng): return ([0.0, 1.0] if kind == "fd2" else []) + list((np.arange(4) + rng.random(4)) / 4)
def step(kind, net, opt, geo, M, rng):
    al = alphas(kind, rng); opt.zero_grad(); loss = 0.0
    for a in al: X, W, A = sample(geo, N, M, rng); l = S.energy_b(net, X, W, A, float(a)) / len(al); l.backward(); loss += float(l.detach())
    return loss
def finite(net, loss): return math.isfinite(loss) and all(bool(p.grad.isfinite().all()) for p in net.parameters() if p.grad is not None)

def make(stage, shift=0, src=None):
    c = STAGES[stage]; torch.set_default_dtype(torch.float32); geo = S.geo_of(GEO)
    if c["ts"] is not None: torch.manual_seed(c["ts"] + shift)
    net = S.NETS[c["kind"]](N, geo); src = src or (c["src"] and tag_of(c["src"]) + "_net.pt")
    if stage == "fd2_a": warm_start(net, src)
    elif src: net.load_state_dict(torch.load(src, map_location=torch.get_default_device(), weights_only=False))
    return net, geo

def train(stage, shift=0, steps=STEPS, tag=None, M=None, dev="cuda", src=None, stop_at=None):
    c = STAGES[stage]; tag = tag or tag_of(stage); M = M or c["M"]; ck = f"{tag}_ckpt.pt"
    if os.path.exists(f"{tag}_net.pt"): return 0
    torch.set_default_device(dev); torch.set_num_threads(2); net, geo = make(stage, shift, src)
    opt = torch.optim.Adam(net.parameters(), lr=c["lr"]); sch = torch.optim.lr_scheduler.CosineAnnealingLR(opt, steps, eta_min=c["eta"])
    rng = np.random.default_rng(c["rs"] + shift); it0, sec, nonf, resumes = 0, 0.0, 0, 0
    if os.path.exists(ck) or os.path.exists(ck + ".prev"):
        try: st = torch.load(ck, map_location=dev, weights_only=False)
        except Exception as e: S.log(f"{tag}: checkpoint unreadable ({e}) -> .prev"); st = torch.load(ck + ".prev", map_location=dev, weights_only=False)
        net.load_state_dict(st["net"]); opt.load_state_dict(st["opt"]); sch.load_state_dict(st["sched"]); it0, sec, nonf, resumes = st["it"], st["sec"], st["nonf"], st["resumes"] + 1; rng.bit_generator.state = st["rng"]
    S.log(f"{tag}: {c['kind']} N={N} L={geo['L']} steps {it0}->{steps} M={M} lr {c['lr']}->{c['eta']} seeds {c['ts']}/{c['rs']} shift {shift} source {c['src']} resumes {resumes}")
    def save(it):
        torch.save(dict(net=net.state_dict(), opt=opt.state_dict(), sched=sch.state_dict(), it=it, sec=sec, nonf=nonf, resumes=resumes, rng=rng.bit_generator.state), ck + ".tmp")
        if os.path.exists(ck): os.replace(ck, ck + ".prev")
        os.replace(ck + ".tmp", ck)
    hist, bad, it, t_int = [], 0, it0, []
    while it < steps:
        if os.path.exists("PAUSE") and dev == "cuda": save(it); S.log(f"{tag}: PAUSE at {it}"); return 3
        if it == stop_at: save(it); return 3
        t = time.time(); loss = step(c["kind"], net, opt, geo, M, rng)
        if not finite(net, loss):
            bad += 1; nonf += 1; S.log(f"{tag} step {it}: non-finite, redrawn ({bad})")
            if bad >= 20: return 6
            continue
        bad = 0; opt.step(); sch.step(); d = time.time() - t; sec += d; hist.append(loss); t_int.append(d)
        if it % 250 == 0 or it == steps - 1 or it == it0 + 50:
            m = float(np.median(t_int[-250:])); S.log(f"{tag} step {it} mean E {np.mean(hist[-100:]):.4f}  {m:.3f}s/step  stage ETA {(steps - it) * m / 3600:.2f} h  gamma {[round(float(net.gamma(a)), 3) for a in (0.0, 0.5, 1.0)]}")
        it += 1
        if it % 200 == 0 or it == steps: save(it)
    json.dump(dict(tag=tag, kind=c["kind"], geo=geo, N=N, stage=stage, steps=steps, M=M, lr=c["lr"], eta_min=c["eta"], torch_seed=c["ts"], rng_seed=c["rs"], shift=shift, source=c["src"],
                   hours=round(sec / 3600, 2), nonfinite=nonf, resumes=resumes, code_sha256=S.sha("n5hard_pinn.py")), open(f"{tag}_train.json", "w"), indent=1)
    torch.save(net.state_dict(), f"{tag}_net.pt"); S.log(f"{tag}: done ({sec / 3600:.2f} h)"); return 0

def E_eval(net, X, W, A, a, hf=False, chunk=5 * 8192):     # same Rayleigh quotient as star_pinn.energy_b, summed over chunks, no second-order graph
    num = den = h = 0.0
    for i in range(0, len(X), chunk):
        x = X[i:i + chunk].clone().requires_grad_(True); w, Ai = W[i:i + chunk], A[i:i + chunk]; Phi = net(x, Ai, a)
        gR = torch.autograd.grad(Phi.real.sum(), x, retain_graph=True)[0]; gI = torch.autograd.grad(Phi.imag.sum(), x)[0]; dth = torch.autograd.grad(S.theta_b(net.geo, x, Ai).sum(), x)[0]
        Phi = Phi.detach(); D = torch.complex(gR, gI) - 1j * a * dth * Phi[:, None]
        num += float((w * (D.abs()**2).sum(1)).sum()); den += float((w * Phi.abs()**2).sum())
        if hf: h += float((-2 * w * (dth * (Phi.conj()[:, None] * D).imag).sum(1)).sum())
    return (num / den, h / den) if hf else num / den

SEL, REP, OUT = 650001, 650002, "n5h_eval.json"
def evaluate(out=OUT, dev="cuda"):
    """Selection 40 reps chooses per alpha; independent report set, blocks of 40 until sigma <= 0.05% everywhere (160 to 2000 reps). Resumable: block b uses seed [SEED, b]."""
    torch.set_default_device(dev); geo = S.geo_of(GEO); tags = [tag_of("old_b"), tag_of("fd2_b")]; se = lambda v: float(np.std(v, ddof=1) / math.sqrt(len(v)))
    nets = {t: S.load_net(f"{t}_net.pt", json.load(open(f"{t}_train.json"))["kind"], N, geo, device=dev) for t in tags}; fdal = sorted({b for a in AL for b in S.fd_pair(a)} | set(AL)); t0 = time.time()
    part = out + ".partial"; res = json.load(open(part)) if os.path.exists(part) else dict(sel=None, rep={t: {str(a): [] for a in AL} for t in tags}, blocks=0)
    def put(): json.dump(res, open(part + ".tmp", "w")); os.replace(part + ".tmp", part)
    if not res["sel"]:
        rng = np.random.default_rng([SEL, 0]); E = {t: {str(a): [] for a in fdal} for t in tags}; HF = {t: {str(a): [] for a in AL} for t in tags}
        for r in range(40):
            X, W, A = sample(geo, N, 8192, rng)
            for t, n in nets.items():
                for a in fdal:
                    if a in AL: e, h = E_eval(n, X, W, A, a, hf=True); HF[t][str(a)].append(h)
                    else: e = E_eval(n, X, W, A, a)
                    E[t][str(a)].append(e)
        res["sel"] = dict(E=E, HF=HF); put(); S.log(f"eval: selection done, {time.time() - t0:.0f}s")
    while True:
        r = 40 * res["blocks"]; w = max(se(v) / np.mean(v) for d in res["rep"].values() for v in d.values()) if r else 1
        if r: S.log(f"eval: report {r} reps, worst sigma {100 * w:.4f}%, {time.time() - t0:.0f}s")
        if r >= 160 and (w <= 5e-4 or r >= 2000): break
        rng = np.random.default_rng([REP, res["blocks"]]); new = {t: {str(a): [] for a in AL} for t in tags}
        for _ in range(40):
            if os.path.exists("PAUSE") and dev == "cuda": S.log("eval: PAUSE"); return 3
            X, W, A = sample(geo, N, 8192, rng)
            for t, n in nets.items():
                for a in AL: new[t][str(a)].append(E_eval(n, X, W, A, a))
        for t in tags:
            for a in AL: res["rep"][t][str(a)] += new[t][str(a)]
        res["blocks"] += 1; put()
    summ = {}
    for a in AL:
        k = str(a); lo, hi = S.fd_pair(a); row = dict(nets={})
        for t in tags:
            e = res["sel"]["E"][t]; x = np.array(res["sel"]["HF"][t][k]) - (np.array(e[str(hi)]) - np.array(e[str(lo)])) / (hi - lo); v = res["rep"][t][k]
            row["nets"][t] = dict(E_sel=float(np.mean(e[k])), E_sel_err=se(e[k]), E_rep=float(np.mean(v)), E_rep_err=se(v), hffd=float(abs(x.mean())), hffd_err=se(x))
        ch = min(tags, key=lambda t: row["nets"][t]["E_sel"]); c = row["nets"][ch]
        row.update(chosen=ch, E=c["E_rep"], E_err=c["E_rep_err"], sigma_pct=100 * c["E_rep_err"] / c["E_rep"], hffd=c["hffd"], flag=bool(c["hffd"] > 0.1)); summ[k] = row
        S.log(f"eval alpha {k}: chosen {ch} E {row['E']:.5f} sigma {row['sigma_pct']:.3f}% HF-FD {row['hffd']:.3f}{' FLAG' if row['flag'] else ''}")
    json.dump(dict(geo=geo, N=N, sel_seed=SEL, rep_seed=REP, reps=40 * res["blocks"], M=8192, summary=summ, **{k: res[k] for k in ("sel", "rep")}), open(out, "w"), indent=1); return 0

def timing(stage, n):
    torch.set_default_device("cuda"); src = {"old_a": None, "fd2_a": "gpu_net_N5.pt", "old_b": "n5cont_old_net.pt", "fd2_b": "n5cont_fd2_net.pt"}[stage]; net, geo = make(stage, 0, src); c = STAGES[stage]
    opt = torch.optim.Adam(net.parameters(), lr=0.0); rng = np.random.default_rng(1); ts = []
    for _ in range(n): t = time.time(); step(c["kind"], net, opt, geo, c["M"], rng); torch.cuda.synchronize(); ts.append(time.time() - t)
    print(f"{stage}: median {np.median(ts[2:]):.3f} s/step, peak {torch.cuda.max_memory_reserved() / 1e9:.2f} GB", flush=True)

def verify():
    argv = sys.argv; sys.argv = argv[:1]
    import fermiondet2 as F2, n5_continue as C, lattice_ref as LR, star_lattice as L
    sys.argv = argv; S.LOGF = "n5hard_test_log.txt"; torch.set_default_device("cpu"); torch.set_num_threads(4); Y = S.geo_of("Y"); H = S.geo_of(GEO); ok = True
    def chk(name, v, tol): nonlocal ok; ok &= bool(v <= tol); print(f"{'PASS' if v <= tol else 'FAIL'} {name}: {v:.1e} (tol {tol:.0e})", flush=True)
    torch.set_default_dtype(torch.float32); torch.manual_seed(205); a = F2.FD2Net(N); torch.manual_seed(205); b = FD2(N, Y); F2.warm_start(a, N); warm_start(b, "gpu_net_N5.pt")
    chk("fd2 warm-started weights = fermiondet2", max(float((a.state_dict()[k].float() - v.float()).abs().max()) for k, v in b.state_dict().items()), 0)
    torch.manual_seed(5); import gpu_param_pinn as g; a = g.ParamNet(N); torch.manual_seed(5); b = S.OldNet(N, Y); chk("old initial weights = ParamNet", max(float((a.state_dict()[k] - v).abs().max()) for k, v in b.state_dict().items()), 0)
    for kind, f in (("old", "n5cont_old_net.pt"), ("fd2", "n5cont_fd2_net.pt")):
        torch.set_default_dtype(torch.float32); net = S.load_net(f, kind, N, Y); ref = C.load(kind, f); torch.set_default_dtype(torch.float64); ref = ref.double(); X, W, A = S.sample(Y, N, 128, np.random.default_rng(3)); dE = dG = dV = dH = 0
        for al in (0.0, 0.3, 0.5, 1.0):
            v = []
            for q, fn in ((net, lambda: S.energy_b(net, X, W, A, al)), (ref, lambda: C.energy(kind, ref, X, W, A, al))): q.zero_grad(); e = fn(); e.backward(); v.append((float(e), {k: p.grad.clone() for k, p in q.named_parameters() if p.grad is not None}))
            dE = max(dE, abs(v[0][0] / v[1][0] - 1)); m = max(float(t.abs().max()) for t in v[1][1].values()); dG = max(dG, max(float((v[0][1][k] - t).abs().max()) for k, t in v[1][1].items()) / m)
            e, h = E_eval(net, X, W, A, al, hf=True, chunk=300); e2, h2 = S.energy_b(net, X, W, A, al, extras=True); dV = max(dV, abs(e / float(e2) - 1)); dH = max(dH, abs(h - float(h2)))
        chk(f"{kind}: energy = B's code on the Y", dE, 1e-12); chk(f"{kind}: gradient = B's code", dG, 1e-9); chk(f"{kind}: chunked evaluation energy", dV, 1e-12); chk(f"{kind}: chunked HF slope", dH, 1e-9)
    e1 = LR.one_particle(L.geometry(6.0, H["L"], H["PHI"])); chk("hard-Y free-fermion levels vs one-particle lattice (k=6)", float(np.max(np.abs(np.sort(e1)[:N] / S.orbitals(H, N)[0]**2 - 1))), 3e-3)
    for f in [x for x in os.listdir(".") if x.startswith("n5htest_")]: os.remove(f)
    train("old_a", steps=6, tag="n5htest_x", M=64, dev="cpu"); train("old_a", steps=6, tag="n5htest_y", M=64, dev="cpu", stop_at=3); train("old_a", steps=6, tag="n5htest_y", M=64, dev="cpu")
    train("fd2_a", steps=6, tag="n5htest_u", M=64, dev="cpu", src="n5htest_x_net.pt"); train("fd2_a", steps=6, tag="n5htest_v", M=64, dev="cpu", src="n5htest_x_net.pt", stop_at=2); train("fd2_a", steps=6, tag="n5htest_v", M=64, dev="cpu", src="n5htest_x_net.pt")
    for p, q in (("x", "y"), ("u", "v")):
        a, b = (torch.load(f"n5htest_{t}_net.pt", weights_only=False) for t in (p, q)); chk(f"pause + resume bit-identical ({p}{q})", max(float((a[k] - b[k]).abs().max()) for k in a), 0)
    for f in [x for x in os.listdir(".") if x.startswith("n5htest_")]: os.remove(f)
    print("N5HARD VERIFY", "PASS" if ok else "FAIL"); return 0 if ok else 1

if __name__ == "__main__":
    c, a = sys.argv[1], sys.argv[2:]
    try:
        if c == "verify": sys.exit(verify())
        elif c == "time": timing(a[0], int(a[1]))
        elif c == "train": sys.exit(train(a[0], int(a[1]) if len(a) > 1 else 0))
        elif c == "eval": sys.exit(evaluate())
        elif c == "bounds": sys.exit(S.bounds("n5h_bounds.json", S.geo_of(GEO), N, [tag_of("old_b"), tag_of("fd2_b")]))
    except torch.cuda.OutOfMemoryError: S.log(f"{c} {a}: out of GPU memory; exit 5, retry from checkpoint"); sys.exit(5)
