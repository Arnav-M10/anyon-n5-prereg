"""fermiondet, second design (user decision Dec 19, option 3, after the failed first N=5 attempt; see PROGRESS_REPORT.md):
 1. every training step's alpha draws always include alpha = 0 and alpha = 1, plus the usual K stratified draws in (0, 1)
    (each alpha's energy weighted 1/(K+2));
 2. bounded junction exponent: gamma(alpha) = 0.5 + 3.5 * sigmoid(g0 + g1 a + g2 a^2), always in (0.5, 4);
 3. overflow-safe envelope: prod(1-(x/L)^2) * prod(d_kl / rho) * rho^gamma, rho = sqrt(|x|^2 + 1e-12)
    (identical to the old prod(d) * rho^(gamma-P); checked in float64 by `verify`);
 4. warm start: phi, psi and the rho trunk from the old network of the same N (gpu_net_N{N}.pt); output a0 from the old output 0
    (real part); old gamma(alpha) mapped onto the bounded form by a least-squares fit; c1, b0, b1 initialised as in FermionDetNet.
    No reference values are used.
Network otherwise = ablation_n3.FermionDetNet (Phi = cos^2 env a0 + sin^2 e^{iT} D e^{c1} + i sin(pi a)(env b0 + e^{iT} D b1)).
Training: batched energy (one pass over all sectors, as in batched.py), Adam lr 2e-3, cosine to 4e-5, NaN guard, checkpoint every
200 steps + .prev, pause files PAUSE / PAUSE_FD. Evaluation: gpu_param_pinn.evaluate (float64, per sector), M=8192, reps=40, 11 alphas,
then same-sample end slopes as fd_slopes.same_samples.
Usage: python fermiondet2.py verify
       python fermiondet2.py train N STEPS M K TAG       (e.g. train 3 1500 4096 4 fd2_N3_check ; train 5 8000 2048 4 fd2_N5_s0)
       python fermiondet2.py compare3 TAG               (N=3 check against ablation_N3_fermiondet, paired, same samples)"""
import os, sys, math, time, json, itertools, hashlib
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import numpy as np, torch
argv = sys.argv; sys.argv = argv[:1]
import ablation_n3 as A
sys.argv = argv
import gpu_param_pinn as g, sdr, vmc_pre, batched as BT, fd_slopes
dr = g.dr
GRID = [0.0, 0.1, 0.25, 0.4, 0.5, 0.6, 0.75, 0.9, 0.95, 0.98, 1.0]
GLO, GHI = 0.5, 4.0
g.LOGF = "fd2_log.txt"

class FD2Net(A.FermionDetNet):
    def __init__(self, N, width=64, safe_env=True):
        super().__init__(N, width); self.safe_env = safe_env
        p = (2.0 + 0.1 * (N - 3) - GLO) / (GHI - GLO)
        with torch.no_grad(): self.g.copy_(torch.tensor([math.log(p / (1 - p)), 0.0, 0.0]))
    def gamma(self, alpha):
        return GLO + (GHI - GLO) * torch.sigmoid(self.g[0] + self.g[1] * alpha + self.g[2] * alpha**2)
    def env_from(self, x, Lv, dists, alpha):
        if self.safe_env:
            rho = torch.sqrt((x**2).sum(1) + 1e-12)
            return torch.prod(1 - (x / Lv)**2, 1) * torch.prod(torch.stack(dists, -1) / rho[:, None], 1) * rho ** self.gamma(alpha)
        return torch.prod(1 - (x / Lv)**2, 1) * torch.prod(torch.stack(dists, -1), 1) * ((x**2).sum(1) + 1e-12) ** ((self.gamma(alpha) - self.P) / 2)
    def parts(self, x, arms, alpha):                     # per-sector path (used by gpu_param_pinn.energy / evaluate)
        N = self.N; a = torch.full_like(x[:, 0], alpha)
        c = torch.tensor([math.cos(dr.PHI[k]) for k in arms], dtype=x.dtype, device=x.device)
        s = torch.tensor([math.sin(dr.PHI[k]) for k in arms], dtype=x.dtype, device=x.device)
        zr, zi = x * c, x * s
        oh = torch.zeros(N, 3, dtype=x.dtype, device=x.device); [oh.__setitem__((k, q), 1.0) for k, q in enumerate(arms)]
        f1 = torch.stack([zr, zi, x * oh[:, 0], x * oh[:, 1], x * oh[:, 2], x**2, a[:, None].expand_as(x)], -1)
        h1 = self.phi(f1).sum(1); h2, dists = 0, []
        for k, l in itertools.combinations(range(N), 2):
            d = torch.sqrt((zr[:, k] - zr[:, l])**2 + (zi[:, k] - zi[:, l])**2 + 1e-30); dists.append(d)
            same = 1.0 if arms[k] == arms[l] else 0.0
            h2 = h2 + self.psi(torch.stack([d, same * x[:, k] * x[:, l], d**2, a], -1))
        out = self.rho(torch.cat([h1, h2, a[:, None]], -1))
        Lv = torch.tensor([dr.L[k] for k in arms], dtype=x.dtype, device=x.device)
        env = self.env_from(x, Lv, dists, alpha)
        fd = torch.exp(1j * dr.theta_total(x, arms)) * self.det(x, arms)
        return out, env, fd

def forward_b(net, x, Aidx, alpha):
    """Batched forward (all sectors at once, per-sample arm labels); same formulas as FD2Net.parts/forward."""
    N = net.N; a = torch.full_like(x[:, 0], alpha)
    PH = torch.tensor(dr.PHI, dtype=x.dtype, device=x.device); c, s = torch.cos(PH)[Aidx], torch.sin(PH)[Aidx]
    zr, zi = x * c, x * s; oh = torch.nn.functional.one_hot(Aidx, 3).to(x.dtype)
    f1 = torch.stack([zr, zi, x * oh[..., 0], x * oh[..., 1], x * oh[..., 2], x**2, a[:, None].expand_as(x)], -1)
    h1 = net.phi(f1).sum(1); h2, dists = 0, []
    for k, l in itertools.combinations(range(N), 2):
        d = torch.sqrt((zr[:, k] - zr[:, l])**2 + (zi[:, k] - zi[:, l])**2 + 1e-30); dists.append(d)
        same = (Aidx[:, k] == Aidx[:, l]).to(x.dtype)
        h2 = h2 + net.psi(torch.stack([d, same * x[:, k] * x[:, l], d**2, a], -1))
    out = net.rho(torch.cat([h1, h2, a[:, None]], -1))
    Lv = torch.tensor(dr.L, dtype=x.dtype, device=x.device)[Aidx]
    env = net.env_from(x, Lv, dists, alpha)
    fd = torch.exp(1j * BT.theta_b(x, Aidx)) * BT.det_b(net, x, Aidx)
    cb, sf, sm = math.cos(math.pi * alpha / 2)**2, math.sin(math.pi * alpha / 2)**2, math.sin(math.pi * alpha)
    return cb * env * out[:, 0] + sf * fd * torch.exp(out[:, 1]) + 1j * sm * (env * out[:, 2] + fd * out[:, 3])

def energy_b(net, regs, alpha, extras=False):
    X, W, Aidx = BT.concat(regs); x = X.clone().requires_grad_(True); Phi = forward_b(net, x, Aidx, alpha)
    gR = torch.autograd.grad(Phi.real.sum(), x, create_graph=True)[0]; gI = torch.autograd.grad(Phi.imag.sum(), x, create_graph=True)[0]
    th = BT.theta_b(x, Aidx); dth = torch.autograd.grad(th.sum(), x, create_graph=True)[0]
    D = torch.complex(gR, gI) - 1j * alpha * dth * Phi[:, None]
    num = (W * (D.abs()**2).sum(1)).sum(); den = (W * Phi.abs()**2).sum()
    if extras: return num / den, (-2 * W * (dth.detach() * (Phi.conj()[:, None] * D).imag).sum(1)).sum() / den
    return num / den

def warm_start(net, N):
    old = torch.load(os.path.join(HERE, f"gpu_net_N{N}.pt"), map_location="cpu", weights_only=False); old = old.get("net", old)
    sd = net.state_dict(); last = "rho.4"; copied = []
    for k, v in old.items():
        if k == "g" or k.startswith(last): continue
        sd[k] = v.to(sd[k].dtype).to(sd[k].device); copied.append(k)
    sd[last + ".weight"][0] = old[last + ".weight"][0].to(sd[last + ".weight"].device); sd[last + ".bias"][0] = float(old[last + ".bias"][0])
    al = np.linspace(0, 1, 201); go = old["g"].double().cpu().numpy(); gam_old = go[0] + go[1] * al + go[2] * al**2
    p = np.clip((gam_old - GLO) / (GHI - GLO), 1e-3, 1 - 1e-3); h = np.log(p / (1 - p)); cf = np.polyfit(al, h, 2)[::-1].copy()
    sd["g"] = torch.tensor(cf, dtype=sd["g"].dtype, device=sd["g"].device); net.load_state_dict(sd)
    fit = GLO + (GHI - GLO) / (1 + np.exp(-(cf[0] + cf[1] * al + cf[2] * al**2)))
    return dict(copied=len(copied), a0_from_old_output0=True, old_gamma_coeffs=go.tolist(), bounded_raw_coeffs=cf.tolist(),
                gamma_fit_max_abs_err=float(np.abs(fit - gam_old).max()), old_gamma_range=[float(gam_old.min()), float(gam_old.max())])

def verify():
    torch.set_default_device("cpu"); torch.set_num_threads(6); rows = []
    for N in (3, 4, 5):
        torch.set_default_dtype(torch.float32); net = FD2Net(N); info = warm_start(net, N)
        with torch.no_grad():                                   # move c1, b0, b1 away from their near-zero start so every term is tested
            net.rho[-1].weight[1:].normal_(0, 0.3, generator=torch.Generator().manual_seed(N)); net.rho[-1].bias[1:].copy_(torch.tensor([0.3, -0.2, 0.25]))
        torch.set_default_dtype(torch.float64); net = net.double(); regs = sdr.sample(N, 256 if N == 5 else 512, np.random.default_rng(4242))
        for a in (0.0, 0.25, 0.5, 0.75, 0.98, 1.0):
            net.safe_env = False; E_old = float(g.energy(net, regs, a, detach=True))
            mx = 0.0
            for arms, X, W in regs:
                with torch.no_grad():
                    net.safe_env = False; p0 = net(X, arms, a); net.safe_env = True; p1 = net(X, arms, a)
                mx = max(mx, float(((p1 - p0).abs() / p0.abs().clamp_min(1e-300)).max()))
            net.safe_env = True; E_new = float(g.energy(net, regs, a, detach=True))
            net.zero_grad(); Eb = energy_b(net, regs, a); Eb.backward(); G1 = torch.cat([q.grad.flatten() for q in net.parameters() if q.grad is not None]).clone()
            net.zero_grad(); Es = g.energy(net, regs, a); Es.backward(); G0 = torch.cat([q.grad.flatten() for q in net.parameters() if q.grad is not None]).clone()
            r = dict(N=N, alpha=a, E_old_env=E_old, E_safe_env=E_new, env_E_abs_diff=abs(E_new - E_old), Phi_max_rel_diff=mx,
                     batched_E_abs_diff=abs(float(Eb) - float(Es)), batched_grad_max_rel_diff=float((G1 - G0).abs().max() / G0.abs().max()))
            rows.append(r)
            print(f"N={N} α={a:.2f}  E old env {E_old:.10f}  safe env {E_new:.10f}  |dE| {r['env_E_abs_diff']:.1e}  max rel dPhi {mx:.1e}  "
                  f"batched |dE| {r['batched_E_abs_diff']:.1e}  grad rel {r['batched_grad_max_rel_diff']:.1e}", flush=True)
        print(f"   warm start N={N}: {info['copied']} tensors copied; gamma fit max error {info['gamma_fit_max_abs_err']:.3f} (old gamma {info['old_gamma_range']})", flush=True)
    ok = max(r["env_E_abs_diff"] for r in rows) < 1e-10 and max(r["Phi_max_rel_diff"] for r in rows) < 1e-10 and max(r["batched_E_abs_diff"] for r in rows) < 1e-10
    json.dump(dict(rows=rows, PASS=ok), open("fd2_verify.json", "w"), indent=1); print("PASS" if ok else "FAIL")

def same_samples(name, net, N, M=8192, reps=40):            # = fd_slopes.same_samples for an already-loaded float64 network
    rng = np.random.default_rng(24680); t0 = time.time(); E = {a: [] for end in fd_slopes.ENDS for a in end}
    for _ in range(reps):
        for alphas in fd_slopes.ENDS:
            regs = sdr.sample(N, M, rng)
            for a in alphas: E[a].append(float(g.energy(net, regs, a, detach=True)))
    out = dict(name=name, net=f"{name}_net.pt", kind="fermiondet2", N=N, M=M, reps=reps, seconds=round(time.time() - t0, 1),
               E={str(a): [float(np.mean(v)), float(np.std(v, ddof=1) / np.sqrt(reps))] for a, v in E.items()}, slopes={})
    for lab, a, b in fd_slopes.SLOPES:
        d = (np.array(E[a]) - np.array(E[b])) / (a - b); out["slopes"][lab] = [float(d.mean()), float(d.std(ddof=1) / np.sqrt(reps))]
    json.dump(out, open(f"fd_same_{name}.json", "w"), indent=1); return out

def train(N, steps, M, K, tag):
    ck = f"{tag}_ckpt.pt"; LR = 2e-3
    if os.path.exists(f"{tag}.json"): g.log(f"{tag}: already done"); return 0
    dev = "cuda"; torch.set_default_device(dev); torch.set_num_threads(2); torch.set_default_dtype(torch.float32)
    torch.manual_seed(N + 200); net = FD2Net(N); info = warm_start(net, N)
    opt = torch.optim.Adam(net.parameters(), lr=LR); sched = torch.optim.lr_scheduler.CosineAnnealingLR(opt, steps, eta_min=4e-5)
    it0, trained_s, rng = 0, 0.0, np.random.default_rng(2000 + N)
    if os.path.exists(ck):
        st = torch.load(ck, map_location=dev); net.load_state_dict(st['net']); opt.load_state_dict(st['opt']); sched.load_state_dict(st['sched'])
        it0, trained_s, M = st['it'], st['trained_s'], st.get('M', M); rng.bit_generator.state = st['rng']; g.log(f"{tag}: resumed at step {it0}")
    else: g.log(f"{tag}: warm start {json.dumps(info)}")
    def save(it):
        if os.path.exists(ck): os.replace(ck, ck + ".prev")
        torch.save(dict(net=net.state_dict(), opt=opt.state_dict(), sched=sched.state_dict(), it=it, trained_s=trained_s, rng=rng.bit_generator.state, M=M), ck)
    refs = A.refs_for(N); train_check = 0.0 in refs
    g.log(f"{tag}: training steps {it0}->{steps}, M={M}, alphas per step = 0, 1 + {K} stratified, bound check {'on' if train_check else 'off'}")
    hist, bad, nonfinite = [], 0, 0
    for it in range(it0, steps):
        if os.path.exists("PAUSE_FD") or os.path.exists("PAUSE"):
            save(it); g.log(f"{tag}: pause file found -> checkpoint saved at step {it}, exiting"); return 3
        t = time.time(); al = [0.0, 1.0] + list((np.arange(K) + rng.random(K)) / K); KK = len(al)
        while True:
            try:
                opt.zero_grad(); loss = 0.0
                for a in al:
                    la = energy_b(net, sdr.sample(N, M, rng), float(a)) / KK; la.backward(); loss += float(la.detach())
                if not (math.isfinite(loss) and all(bool(p.grad.isfinite().all()) for p in net.parameters() if p.grad is not None)):
                    bad += 1; nonfinite += 1; g.log(f"{tag} step {it}: non-finite loss/gradient, samples redrawn (retry {bad})")
                    if bad >= 20: raise RuntimeError("20 non-finite draws in a row")
                    continue
                opt.step(); sched.step(); bad = 0; break
            except torch.cuda.OutOfMemoryError:
                torch.cuda.empty_cache(); M = max(256, M // 2); opt.zero_grad(); g.log(f"{tag}: out of GPU memory -> M={M}")
        dtt = time.time() - t; trained_s += dtt; hist.append(loss)
        if it % 250 == 0 or it == steps - 1:
            gm = [round(float(net.gamma(a)), 3) for a in (0.0, 0.5, 1.0)]
            g.log(f"{tag} step {it} mean E {np.mean(hist[-100:]):.4f}  {dtt:.2f}s/step  gamma(0,0.5,1) {gm}")
            if train_check and it > 0 and np.mean(hist[-100:]) < min(refs.values()) - 0.1:
                save(it + 1); g.log(f"{tag}: BOUND VIOLATION in training -> stopped"); return 4
        if it % 200 == 0 or it == steps - 1: save(it + 1)
    g.log(f"{tag}: evaluating in float64 (M=8192, reps=40) ..."); g.AGRID = GRID; t0 = time.time()
    res = g.evaluate(net, N, dev, 8192, 40)
    out = dict(N=N, variant="fermiondet2", tag=tag, torch_seed=N + 200, rng_seed=2000 + N, steps_done=steps, M=M, K=K, alphas_per_step="0, 1 + K stratified",
               lr=LR, cosine_T_max=steps, trained_hours=round(trained_s / 3600, 2), nonfinite_redraws=nonfinite, warm_start=info,
               gamma_bounds=[GLO, GHI], exact_fermion=vmc_pre.FermionRef(N).E, lattice_refs=g.REFS.get(N, {}), eval_M=8192, eval_reps=40,
               eval_seconds=round(time.time() - t0, 1), results=res, g_raw=[float(v) for v in net.g.detach().cpu()],
               code_sha256=hashlib.sha256(open(os.path.abspath(__file__), "rb").read()).hexdigest())
    viol = [(a, res[a]['E'], ref, (ref - res[a]['E']) / res[a]['E_err']) for a, ref in refs.items()
            if a in res and res[a]['E_err'] > 0 and res[a]['E'] < ref - 3 * res[a]['E_err']]
    out["bound_violations"] = [dict(alpha=a, E=E, ref=ref, sigma_below=round(z, 1)) for a, E, ref, z in viol]
    json.dump(out, open(f"{tag}.json", "w"), indent=1); torch.save(net.state_dict(), f"{tag}_net.pt")
    for a, r in res.items(): g.log(f"   {tag} alpha={a:.2f} E={r['E']:.5f}+-{r['E_err']:.5f} gamma={r['gamma']:.3f}")
    if viol:
        for a, E, ref, z in viol: g.log(f"{tag}: BOUND VIOLATION: E({a}) = {E:.5f} is {z:.1f} sigma below reference {ref:.5f}")
        return 4
    torch.set_default_dtype(torch.float64); net = net.double(); s = same_samples(tag, net, N)
    g.log(f"{tag}: same-sample slopes " + json.dumps(s["slopes"])); return 0

def compare3(tag):
    """N=3 check: new network vs ablation_N3_fermiondet, paired on identical samples (float64, M=8192, 40 reps), alpha = 0, 0.5, 1."""
    torch.set_default_device("cuda" if torch.cuda.is_available() else "cpu"); torch.set_default_dtype(torch.float32)
    old = A.FermionDetNet(3); old.load_state_dict(torch.load("ablation_N3_fermiondet_net.pt", map_location=torch.get_default_device()))
    new = FD2Net(3); new.load_state_dict(torch.load(f"{tag}_net.pt", map_location=torch.get_default_device()))
    torch.set_default_dtype(torch.float64); old, new = old.double(), new.double(); rng = np.random.default_rng(13579); al = (0.0, 0.5, 1.0)
    E = {k: {a: [] for a in al} for k in ("old", "new")}
    for _ in range(40):
        regs = sdr.sample(3, 8192, rng)
        for a in al:
            E["old"][a].append(float(g.energy(old, regs, a, detach=True))); E["new"][a].append(float(g.energy(new, regs, a, detach=True)))
    refs = A.refs_for(3); out = {}
    for a in al:
        o, n = np.array(E["old"][a]), np.array(E["new"][a]); d = n - o; se = d.std(ddof=1) / np.sqrt(len(d))
        out[a] = dict(E_old=o.mean(), E_new=n.mean(), diff=d.mean(), diff_err=se, no_worse=bool(d.mean() <= 2 * se), ref=refs.get(a),
                      rel_old=(o.mean() / refs[a] - 1) * 100 if a in refs else None, rel_new=(n.mean() / refs[a] - 1) * 100 if a in refs else None)
        print(f"alpha {a}: first fermiondet {o.mean():.5f}  new {n.mean():.5f}  new - first = {d.mean():+.5f} ± {se:.5f}  "
              + (f"(vs reference: {out[a]['rel_old']:+.3f}% -> {out[a]['rel_new']:+.3f}%)" if a in refs else "") + ("  no worse" if out[a]["no_worse"] else "  WORSE"))
    json.dump({str(k): v for k, v in out.items()}, open(f"{tag}_compare.json", "w"), indent=1)
    print("N=3 check:", "PASS (no worse at alpha = 0, 0.5, 1)" if all(v["no_worse"] for v in out.values()) else "FAIL")

if __name__ == "__main__":
    c = sys.argv[1]
    if c == "verify": verify()
    elif c == "train": sys.exit(train(int(sys.argv[2]), int(sys.argv[3]), int(sys.argv[4]), int(sys.argv[5]), sys.argv[6]))
    elif c == "compare3": compare3(sys.argv[2])
