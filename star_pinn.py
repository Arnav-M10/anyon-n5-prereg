"""Blind test #2 recipe (Arnav, Dec 23): the two designs already proven at N=4, ported unchanged to a general star graph
(one junction; arm a has length L_a and planar angle PHI_a; Kirchhoff junction, Dirichlet ends; gauge -i alpha grad(theta),
theta = sum over pairs of arg(z_k - z_l), as in deep_ritz / gpu_param_pinn / the lattice).

  old : gpu_param_pinn.ParamNet          (one-hot arm feature of width = number of arms; identical to ParamNet on the Y)
  fd1 : ablation_n3.FermionDetNet        (the FIRST fermiondet: Phi = cos^2(pi a/2) env a0 + sin^2(pi a/2) e^{iT} D e^{c1}
                                           + i sin(pi a)(env b0 + e^{iT} D b1); D = exact free-fermion determinant of the star)
Training (original settings, gpu_param_pinn.run_stage / fermiondet_pinn.main): Adam lr 2e-3, cosine over all steps to 4e-5, K = 4
stratified alphas per step (gradient accumulated per alpha), M = 4096 Sobol samples per sector, NaN guard (redraw), checkpoint every
200 steps + .prev, PAUSE file. Energy evaluated in one batched pass over all sectors (verified equal to the per-sector code).
Evaluation: float64, M = 8192; selection set (40 reps) chooses the lower-energy network per alpha; the reported value comes from an
independent report set (>= 160 reps, more in blocks of 40 until sigma <= 0.05% of E, at most 640). HF-FD gap on the selection samples.
Usage: python star_pinn.py verify
       python star_pinn.py train KIND GEO N STEPS TORCHSEED RNGSEED TAG
       python star_pinn.py eval OUT GEO N SELSEED REPSEED TAG_OLD TAG_FD
       python star_pinn.py bounds OUT GEO N TAG_OLD TAG_FD"""
import os, sys, math, time, json, itertools, hashlib, datetime as dt
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import numpy as np, torch
from scipy.stats import qmc
from scipy.optimize import brentq

from geos import get as geo_of          # shapes and the lock on the blind shape
LOGF = "star_log.txt"; M_TRAIN, K_TRAIN, LR, ETA_MIN = 4096, 4, 2e-3, 4e-5
AL = [0.0, 0.25, 0.5, 0.75, 1.0]; H_FD = 0.01; M_EVAL = 8192

def log(msg):
    line = f"[{dt.datetime.now():%Y-%m-%d %H:%M:%S}] {msg}"; print(line, flush=True)
    with open(os.path.join(HERE, LOGF), "a") as f: f.write(line + "\n")

def sectors(N, na): return [c for c in itertools.product(range(N + 1), repeat=na) if sum(c) == N]

def sample(geo, N, M, rng):
    """= sdr.sample on the Y (same Sobol draws, same order), all sectors concatenated: X (B x N), W (B), A (B x N arm labels)."""
    L = geo["L"]; Xs, Ws, As = [], [], []; dt_ = torch.get_default_dtype()
    for c in sectors(N, len(L)):
        arms = tuple(a for a in range(len(L)) for _ in range(c[a]))
        t = qmc.Sobol(d=N, scramble=True, seed=rng).random(M); t = np.clip(t, 1e-9, 1 - 1e-12)
        Lv = np.array([L[a] for a in arms]); x = Lv * t**2
        w = np.prod(2 * Lv * t, 1) / np.prod([math.factorial(k) for k in c]) / M
        Xs.append(torch.tensor(x, dtype=dt_)); Ws.append(torch.tensor(w, dtype=dt_)); As.append(torch.tensor(arms, dtype=torch.long).expand(M, -1))
    return torch.cat(Xs), torch.cat(Ws), torch.cat(As)

def cs(geo, x, A):
    PH = torch.tensor(geo["PHI"], dtype=x.dtype, device=x.device); return torch.cos(PH)[A], torch.sin(PH)[A]

def theta_b(geo, x, A):
    c, s = cs(geo, x, A); th = 0
    for k, l in itertools.combinations(range(x.shape[1]), 2):
        th = th + torch.atan2(x[:, k] * s[:, k] - x[:, l] * s[:, l], x[:, k] * c[:, k] - x[:, l] * c[:, l])
    return th

def orbitals(geo, nlev):
    """= vmc_pre.orbitals on the Y: roots of sum_a cot(k L_a) = 0, phi_n(a, x) = c_n sin(k (L_a - x)) / sin(k L_a)."""
    Ls = geo["L"]; f = lambda k: sum(1 / np.tan(k * l) for l in Ls)
    g = np.linspace(1e-4, 60, 600001); v = f(g)
    s = np.nonzero((np.sign(v[:-1]) != np.sign(v[1:])) & (np.abs(v[:-1]) < 50) & (np.abs(v[1:]) < 50))[0]
    ks = np.array([brentq(f, g[i], g[i + 1]) for i in s[:nlev]])
    return ks, np.array([1 / np.sqrt(sum((l / 2 - np.sin(2 * k * l) / (4 * k)) / np.sin(k * l)**2 for l in Ls)) for k in ks])

def exact_fermion_E(geo, N): return float((orbitals(geo, N)[0]**2).sum())

class OldNet(torch.nn.Module):
    """gpu_param_pinn.ParamNet with the geometry as a parameter (state_dict-compatible on the Y)."""
    def __init__(self, N, geo, width=64):
        super().__init__(); self.N, self.P, self.geo, self.na = N, N * (N - 1) // 2, geo, len(geo["L"]); act = torch.nn.Tanh
        self.phi = torch.nn.Sequential(torch.nn.Linear(4 + self.na, width), act(), torch.nn.Linear(width, width), act())
        self.psi = torch.nn.Sequential(torch.nn.Linear(4, width), act(), torch.nn.Linear(width, width), act())
        self.rho = torch.nn.Sequential(torch.nn.Linear(2 * width + 1, width), act(), torch.nn.Linear(width, width), act(), torch.nn.Linear(width, 2))
        self.g = torch.nn.Parameter(torch.tensor([2.0 + 0.1 * (N - 3), 0.0, 0.0]))
        with torch.no_grad(): self.rho[-1].weight.mul_(0.1); self.rho[-1].bias.copy_(torch.tensor([1.0, 0.0]))
    def gamma(self, alpha): return self.g[0] + self.g[1] * alpha + self.g[2] * alpha**2
    def trunk(self, x, A, alpha):
        N = self.N; a = torch.full_like(x[:, 0], alpha); c, s = cs(self.geo, x, A)
        zr, zi = x * c, x * s; oh = torch.nn.functional.one_hot(A, self.na).to(x.dtype)
        f1 = torch.stack([zr, zi] + [x * oh[..., q] for q in range(self.na)] + [x**2, a[:, None].expand_as(x)], -1)
        h1 = self.phi(f1).sum(1); h2, dists = 0, []
        for k, l in itertools.combinations(range(N), 2):
            d = torch.sqrt((zr[:, k] - zr[:, l])**2 + (zi[:, k] - zi[:, l])**2 + 1e-30); dists.append(d)
            same = (A[:, k] == A[:, l]).to(x.dtype)
            h2 = h2 + self.psi(torch.stack([d, same * x[:, k] * x[:, l], d**2, a], -1))
        out = self.rho(torch.cat([h1, h2, a[:, None]], -1))
        Lv = torch.tensor(self.geo["L"], dtype=x.dtype, device=x.device)[A]
        env = torch.prod(1 - (x / Lv)**2, 1) * torch.prod(torch.stack(dists, -1), 1) * ((x**2).sum(1) + 1e-12) ** ((self.gamma(alpha) - self.P) / 2)
        return out, env
    def forward(self, x, A, alpha):
        out, env = self.trunk(x, A, alpha); return env * torch.complex(out[:, 0], out[:, 1])

class FD1Net(OldNet):
    """ablation_n3.FermionDetNet with the geometry as a parameter (same construction order, so the same seed gives the same init on the Y)."""
    def __init__(self, N, geo, width=64):
        super().__init__(N, geo, width)
        last = torch.nn.Linear(width, 4)
        with torch.no_grad(): last.weight.mul_(0.1); last.bias.copy_(torch.tensor([1.0, 0.0, 0.0, 0.0]))
        self.rho[-1] = last; k, c = orbitals(geo, N); self._k, self._c = k.astype(float), c.astype(float)
    def det(self, x, A):
        k = torch.as_tensor(self._k, dtype=x.dtype, device=x.device); c = torch.as_tensor(self._c, dtype=x.dtype, device=x.device)
        La = torch.tensor(self.geo["L"], dtype=x.dtype, device=x.device)[A]
        return torch.linalg.det(c[None, None, :] * torch.sin(k[None, None, :] * (La[:, :, None] - x[..., None])) / torch.sin(k[None, None, :] * La[:, :, None]))
    def forward(self, x, A, alpha):
        out, env = self.trunk(x, A, alpha); fd = torch.exp(1j * theta_b(self.geo, x, A)) * self.det(x, A)
        cb, sf, sm = math.cos(math.pi * alpha / 2)**2, math.sin(math.pi * alpha / 2)**2, math.sin(math.pi * alpha)
        return cb * env * out[:, 0] + sf * fd * torch.exp(out[:, 1]) + 1j * sm * (env * out[:, 2] + fd * out[:, 3])

NETS = {"old": OldNet, "fd1": FD1Net}

def energy_b(net, X, W, A, alpha, extras=False, detach=False):
    x = X.clone().requires_grad_(True); Phi = net(x, A, alpha)
    gR = torch.autograd.grad(Phi.real.sum(), x, create_graph=True)[0]; gI = torch.autograd.grad(Phi.imag.sum(), x, create_graph=True)[0]
    th = theta_b(net.geo, x, A); dth = torch.autograd.grad(th.sum(), x, create_graph=True)[0]
    D = torch.complex(gR, gI) - 1j * alpha * dth * Phi[:, None]
    num = (W * (D.abs()**2).sum(1)).sum(); den = (W * Phi.abs()**2).sum()
    hf = (-2 * W * (dth.detach() * (Phi.conj()[:, None] * D).imag).sum(1)).sum() if extras else 0.0
    if detach: num, den = num.detach(), den.detach(); hf = hf.detach() if extras else hf
    return (num / den, hf / den) if extras else num / den

def load_net(path, kind, N, geo, dtype=torch.float64, device="cpu"):
    torch.set_default_dtype(torch.float32); net = NETS[kind](N, geo)
    sd = torch.load(path, map_location="cpu", weights_only=False); net.load_state_dict(sd.get("net", sd))
    torch.set_default_dtype(dtype); return net.to(dtype).to(device)

def sha(f): return hashlib.sha256(open(os.path.join(HERE, f), "rb").read()).hexdigest()

# ------------------------------------------------------------------ verification against the existing code (CPU, float64)
def verify():
    torch.set_default_device("cpu"); torch.set_num_threads(8)
    argv = sys.argv; sys.argv = argv[:1]
    import sdr, vmc_pre, gpu_param_pinn as g, ablation_n3 as AB, batched as BT
    sys.argv = argv; Y = geo_of("Y"); rep = dict(rows=[], checks={}); ok = True
    torch.set_default_dtype(torch.float64)
    for N in (3, 4):
        regs = sdr.sample(N, 256, np.random.default_rng(77)); X, W, A = sample(Y, N, 256, np.random.default_rng(77)); X0, W0, A0 = BT.concat(regs)
        d = max(float((X - X0).abs().max()), float((W - W0).abs().max()), int((A != A0).sum())); rep["checks"][f"sample_N{N}"] = d; ok &= d == 0
    for N in (3, 4, 5):
        k, c = orbitals(Y, N); k0, c0 = vmc_pre.orbitals(N); d = max(float(np.abs(k - k0.numpy()).max()), float(np.abs(c - c0.numpy()).max()))
        rep["checks"][f"orbitals_N{N}"] = d; ok &= d < 1e-12
    for N in (3, 4):                                      # same seed -> same initial network as the original classes
        torch.set_default_dtype(torch.float32)
        for kind, cls in (("old", g.ParamNet), ("fd1", AB.FermionDetNet)):
            torch.manual_seed(N); a = cls(N).state_dict(); torch.manual_seed(N); b = NETS[kind](N, Y).state_dict()
            d = max(float((a[k].float() - b[k].float()).abs().max()) for k in a); rep["checks"][f"init_{kind}_N{N}"] = d; ok &= d == 0
    nets = [("old", 3, "gpu_net_N3.pt", g.ParamNet), ("old", 4, "gpu_net_N4.pt", g.ParamNet), ("fd1", 3, "ablation_N3_fermiondet_net.pt", AB.FermionDetNet),
            ("fd1", 4, "fd_N4_s0_net.pt", AB.FermionDetNet), ("fd1", 4, "fd_N4_s1_net.pt", AB.FermionDetNet), ("fd1", 4, "fd_N4_s2_net.pt", AB.FermionDetNet)]
    for kind, N, f, cls in nets:
        new = load_net(f, kind, N, Y); torch.set_default_dtype(torch.float32); ref = cls(N); sd = torch.load(f, map_location="cpu", weights_only=False)
        ref.load_state_dict(sd.get("net", sd)); torch.set_default_dtype(torch.float64); ref = ref.double()
        regs = sdr.sample(N, 512, np.random.default_rng(4242)); X, W, A = sample(Y, N, 512, np.random.default_rng(4242))
        for a in AL:
            ref.zero_grad(); E0, H0 = g.energy(ref, regs, a, extras=True); E0.backward(); G0 = torch.cat([p.grad.flatten() for p in ref.parameters() if p.grad is not None])
            new.zero_grad(); E1, H1 = energy_b(new, X, W, A, a, extras=True); E1.backward(); G1 = torch.cat([p.grad.flatten() for p in new.parameters() if p.grad is not None])
            r = dict(net=f, alpha=a, E_ref=float(E0), E_new=float(E1), dE=abs(float(E0 - E1)), dHF=abs(float(H0 - H1)), grad_rel=float((G0 - G1).abs().max() / G0.abs().max()))
            rep["rows"].append(r); ok &= r["dE"] < 1e-10 and r["dHF"] < 1e-10 and r["grad_rel"] < 1e-8
            print(f"{f:32s} a={a:.2f}  E {r['E_ref']:.12f} vs {r['E_new']:.12f}  |dE| {r['dE']:.1e}  |dHF| {r['dHF']:.1e}  grad rel {r['grad_rel']:.1e}", flush=True)
    rep["max_dE"] = max(r["dE"] for r in rep["rows"]); rep["PASS"] = bool(ok); rep["star_pinn_sha256"] = sha("star_pinn.py")
    json.dump(rep, open("star_pinn_verify.json", "w"), indent=1); print(rep["checks"]); print("VERIFY", "PASS" if ok else "FAIL"); return 0 if ok else 1

# ------------------------------------------------------------------ training
def train(kind, geo, N, steps, tseed, rseed, tag):
    ck = f"{tag}_ckpt.pt"; M, K = M_TRAIN, K_TRAIN
    if os.path.exists(f"{tag}_net.pt"): log(f"{tag}: already trained"); return 0
    dev = "cuda"; torch.set_default_device(dev); torch.set_num_threads(2); torch.set_default_dtype(torch.float32)
    torch.manual_seed(tseed); net = NETS[kind](N, geo)
    opt = torch.optim.Adam(net.parameters(), lr=LR); sched = torch.optim.lr_scheduler.CosineAnnealingLR(opt, steps, eta_min=ETA_MIN)
    it0, trained_s, rng = 0, 0.0, np.random.default_rng(rseed)
    if os.path.exists(ck):
        try: st = torch.load(ck, map_location=dev, weights_only=False)
        except Exception as e: log(f"{tag}: checkpoint unreadable ({e}) -> .prev"); st = torch.load(ck + ".prev", map_location=dev, weights_only=False)
        net.load_state_dict(st['net']); opt.load_state_dict(st['opt']); sched.load_state_dict(st['sched'])
        it0, trained_s, M = st['it'], st['trained_s'], st.get('M', M); rng.bit_generator.state = st['rng']; log(f"{tag}: resumed at step {it0}")
    def save(it):
        if os.path.exists(ck): os.replace(ck, ck + ".prev")
        torch.save(dict(net=net.state_dict(), opt=opt.state_dict(), sched=sched.state_dict(), it=it, trained_s=trained_s, rng=rng.bit_generator.state, M=M), ck)
    log(f"{tag}: {kind} N={N} geo={geo['name']} L={geo['L']} steps {it0}->{steps}, M={M}, K={K}, seeds {tseed}/{rseed}")
    hist, bad, nonfinite = [], 0, 0
    for it in range(it0, steps):
        if os.path.exists("PAUSE"): save(it); log(f"{tag}: PAUSE -> checkpoint at step {it}, exiting"); return 3
        t = time.time(); al = (np.arange(K) + rng.random(K)) / K
        while True:
            try:
                opt.zero_grad(); loss = 0.0
                for a in al:
                    X, W, A = sample(geo, N, M, rng); la = energy_b(net, X, W, A, float(a)) / K; la.backward(); loss += float(la.detach())
                if not (math.isfinite(loss) and all(bool(p.grad.isfinite().all()) for p in net.parameters() if p.grad is not None)):
                    bad += 1; nonfinite += 1; log(f"{tag} step {it}: non-finite loss/gradient, samples redrawn (retry {bad})")
                    if bad >= 20: save(it); log(f"{tag}: 20 non-finite draws in a row -> NONFINITE stop"); return 6
                    continue
                opt.step(); sched.step(); bad = 0; break
            except torch.cuda.OutOfMemoryError:
                torch.cuda.empty_cache(); M = max(256, M // 2); opt.zero_grad(); log(f"{tag}: out of GPU memory -> M={M}")
        dtt = time.time() - t; trained_s += dtt; hist.append(loss)
        if it % 250 == 0 or it == steps - 1:
            log(f"{tag} step {it} mean E {np.mean(hist[-100:]):.4f}  {dtt:.2f}s/step  gamma coeffs {[round(float(v), 3) for v in net.g.detach().cpu()]}")
        if it % 200 == 0 or it == steps - 1: save(it + 1)
    torch.save(net.state_dict(), f"{tag}_net.pt")
    json.dump(dict(tag=tag, kind=kind, geo=geo, N=N, steps=steps, M=M, K=K, lr=LR, eta_min=ETA_MIN, torch_seed=tseed, rng_seed=rseed,
                   trained_hours=round(trained_s / 3600, 2), nonfinite_redraws=nonfinite, star_pinn_sha256=sha("star_pinn.py")), open(f"{tag}_train.json", "w"), indent=1)
    log(f"{tag}: training done ({trained_s / 3600:.2f} h)"); return 0

# ------------------------------------------------------------------ evaluation (ensemble rule)
def fd_pair(a): return (a, round(a + H_FD, 4)) if a == 0 else (round(a - H_FD, 4), a) if a == 1 else (round(a - H_FD, 4), round(a + H_FD, 4))

def evaluate(out, geo, N, sel_seed, rep_seed, tags):
    dev = "cuda" if torch.cuda.is_available() else "cpu"; torch.set_default_device(dev)
    res = json.load(open(out)) if os.path.exists(out) else dict(geo=geo, N=N, sel_seed=sel_seed, rep_seed=rep_seed, M=M_EVAL, nets=tags)
    nets = {t: load_net(f"{t}_net.pt", json.load(open(f"{t}_train.json"))["kind"], N, geo, device=dev) for t in tags}
    fd_al = sorted({b for a in AL for b in fd_pair(a)} | set(AL)); t0 = time.time()
    if "sel" not in res:
        rng = np.random.default_rng(sel_seed); E = {l: {str(a): [] for a in fd_al} for l in nets}; HF = {l: {str(a): [] for a in AL} for l in nets}
        for r in range(40):
            X, W, A = sample(geo, N, M_EVAL, rng)
            for l, net in nets.items():
                for a in fd_al:
                    if a in AL: e, hf = energy_b(net, X, W, A, a, extras=True, detach=True); HF[l][str(a)].append(float(hf))
                    else: e = energy_b(net, X, W, A, a, detach=True)
                    E[l][str(a)].append(float(e))
            if r % 10 == 9: print(f"selection rep {r + 1}/40  {time.time() - t0:.0f}s", flush=True)
        res["sel"] = dict(E=E, HF=HF); json.dump(res, open(out, "w"), indent=1)
    if "rep" not in res:
        rng = np.random.default_rng(rep_seed); E = {l: {str(a): [] for a in AL} for l in nets}; r = 0
        while True:
            X, W, A = sample(geo, N, M_EVAL, rng)
            for l, net in nets.items():
                for a in AL: E[l][str(a)].append(float(energy_b(net, X, W, A, a, detach=True)))
            r += 1
            if r % 40 == 0:
                worst = max(np.std(v, ddof=1) / math.sqrt(r) / np.mean(v) for d in E.values() for v in d.values())
                print(f"report rep {r}  worst sigma {100 * worst:.4f}%  {time.time() - t0:.0f}s", flush=True)
                if r >= 160 and (worst <= 5e-4 or r >= 640): break
        res["rep"] = dict(E=E, reps=r); json.dump(res, open(out, "w"), indent=1)
    se = lambda v: float(np.std(v, ddof=1) / math.sqrt(len(v))); S = {}
    for a in AL:
        k = str(a); row = dict(nets={})
        for l in nets:
            es = res["sel"]["E"][l]; lo, hi = fd_pair(a)
            x = np.array(res["sel"]["HF"][l][k]) - (np.array(es[str(hi)]) - np.array(es[str(lo)])) / (hi - lo)
            row["nets"][l] = dict(E_sel=float(np.mean(es[k])), E_sel_err=se(es[k]), E_rep=float(np.mean(res["rep"]["E"][l][k])),
                                  E_rep_err=se(res["rep"]["E"][l][k]), hffd=float(abs(x.mean())), hffd_err=se(x))
        ch = min(nets, key=lambda l: row["nets"][l]["E_sel"]); c = row["nets"][ch]
        row.update(chosen=ch, E=c["E_rep"], E_err=c["E_rep_err"], sigma_pct=100 * c["E_rep_err"] / c["E_rep"], hffd=c["hffd"], flag=bool(c["hffd"] > 0.1))
        S[k] = row
    res["summary"] = S; res["star_pinn_sha256"] = sha("star_pinn.py"); json.dump(res, open(out, "w"), indent=1)
    for k, r in S.items():
        print(f"alpha {k}: chosen {r['chosen']}  E {r['E']:.5f} +- {r['E_err']:.5f} ({r['sigma_pct']:.3f}%)  HF-FD {r['hffd']:.3f} {'FLAG' if r['flag'] else ''}  | "
              + "  ".join(f"{l}: {d['E_rep']:.5f}" for l, d in r["nets"].items()), flush=True)
    return 0

# ------------------------------------------------------------------ upper-bound conditions on random configurations
def bounds(out, geo, N, tags):
    torch.set_default_device("cpu"); torch.set_num_threads(8); rng = np.random.default_rng(777004); res = {}; B = 2000; na = len(geo["L"])
    for t in tags:
        net = load_net(f"{t}_net.pt", json.load(open(f"{t}_train.json"))["kind"], N, geo); m = dict(dirichlet=0.0, continuity=0.0, relabel=0.0, hard_core=0.0)
        with torch.no_grad():
            for a in AL:
                for c in sectors(N, na):
                    arms = [q for q in range(na) for _ in range(c[q])]; A = torch.tensor(arms).expand(B, -1)
                    x = torch.tensor(rng.random((B, N)) * np.array([geo["L"][q] for q in arms])); p0 = net(x, A, a); s = float(p0.abs().max())
                    xe = x.clone(); xe[:, 0] = geo["L"][arms[0]]; m["dirichlet"] = max(m["dirichlet"], float(net(xe, A, a).abs().max()) / s)
                    xj = x.clone(); xj[:, 0] = 0.0; pj = net(xj, A, a)
                    for q in range(na):
                        if q != arms[0]: A2 = A.clone(); A2[:, 0] = q; m["continuity"] = max(m["continuity"], float((net(xj, A2, a) - pj).abs().max()) / s)
                    perm = [1, 0] + list(range(2, N)); m["relabel"] = max(m["relabel"], float((net(x[:, perm], A[:, perm], a) - p0).abs().max()) / s)
                    same = [(k, l) for k, l in itertools.combinations(range(N), 2) if arms[k] == arms[l]]
                    if same: k, l = same[0]; xh = x.clone(); xh[:, l] = xh[:, k]; m["hard_core"] = max(m["hard_core"], float(net(xh, A, a).abs().max()) / s)
        m["PASS"] = all(v < 1e-8 for v in m.values()); res[t] = m; print(t, m, flush=True)
    json.dump(res, open(out, "w"), indent=1); return 0 if all(r["PASS"] for r in res.values()) else 7

if __name__ == "__main__":
    c, a = sys.argv[1], sys.argv[2:]
    if c == "verify": sys.exit(verify())
    if c == "train": sys.exit(train(a[0], geo_of(a[1]), int(a[2]), int(a[3]), int(a[4]), int(a[5]), a[6]))
    if c == "eval": sys.exit(evaluate(a[0], geo_of(a[1]), int(a[2]), int(a[3]), int(a[4]), a[5:7]))
    if c == "bounds": sys.exit(bounds(a[0], geo_of(a[1]), int(a[2]), a[3:5]))
