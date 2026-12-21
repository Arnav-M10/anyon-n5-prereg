"""POST-HOC re-evaluation of both N=5 networks with 10x samples (user request, Dec 21; after the official grading in N5_GRADE.md).
This does not change either official verdict. Nothing is trained and no physics code is changed: it loads the saved networks and calls
the same evaluation routines with reps x10.
  energies: gpu_param_pinn.evaluate(net, 5, 'cuda', M=8192, reps=400) on the same 11-alpha grid (float64). evaluate() seeds its sampler
            with 12345, so the first 40 reps are the samples of the official evaluation; the other 360 are new.
  slopes  : same-sample end slopes as fd_slopes / fermiondet2.same_samples with reps=400 (seed 24680, so again the official 40 + 360 new).
Each network/part is saved as soon as it finishes (posthoc_N5_<net>_<part>.json); a finished part is skipped on a rerun.
Usage: python posthoc_reeval_n5.py run | python posthoc_reeval_n5.py report"""
import os, sys, json, time, math
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
REPS, M = 400, 8192
GRID = [0.0, 0.1, 0.25, 0.4, 0.5, 0.6, 0.75, 0.9, 0.95, 0.98, 1.0]
NETS = {"old": ("gpu_net_N5.pt", "PREREG.md", "gpu_reeval_N5.json", "fd_same_N5.json"),
        "fd2": ("fd2_N5_s0_net.pt", "PREREG2.md", "fd2_N5_s0.json", "fd_same_fd2_N5_s0.json")}
LABEL = "POST-HOC (after the official grading); does not change the official verdict"

def load(kind):
    import torch
    argv = sys.argv; sys.argv = argv[:1]
    import gpu_param_pinn as g
    torch.set_default_device("cuda"); torch.set_num_threads(2); torch.set_default_dtype(torch.float32)
    if kind == "old": net = g.ParamNet(5)
    else:
        import fermiondet2 as F; net = F.FD2Net(5)
    sys.argv = argv
    sd = torch.load(os.path.join(HERE, NETS[kind][0]), map_location="cuda"); net.load_state_dict(sd["net"] if "net" in sd else sd)
    return g, net

def run():
    import torch, numpy as np
    for kind in ("old", "fd2"):
        for part in ("energies", "slopes"):
            out = os.path.join(HERE, f"posthoc_N5_{kind}_{part}.json")
            if os.path.exists(out): print(f"{kind} {part}: already done", flush=True); continue
            g, net = load(kind); t0 = time.time(); print(f"{kind} {part}: start {time.strftime('%H:%M:%S')}", flush=True)
            if part == "energies": d = energies(g, net, kind)
            else: d = slopes(g, net, kind)
            d["seconds"] = round(time.time() - t0, 1); json.dump(d, open(out, "w"), indent=1)
            print(f"{kind} {part}: done in {d['seconds']} s", flush=True); del net; torch.cuda.empty_cache()
    report()

def _ckpt(kind, part): return os.path.join(HERE, f"posthoc_N5_{kind}_{part}.partial.json")

def energies(g, net, kind):
    """= gpu_param_pinn.evaluate(net, 5, 'cuda', M, REPS) step by step (same seed 12345, same order), but keeping every rep's
    estimate (E and dE/dalpha) and checkpointing after each alpha (with the sampler state) so a restart resumes exactly."""
    import torch, numpy as np, sdr
    torch.set_default_dtype(torch.float64); net = net.double(); rng = np.random.default_rng(12345); per = {}
    ck = _ckpt(kind, "energies")
    if os.path.exists(ck): c = json.load(open(ck)); per = c["per_rep"]; rng.bit_generator.state = c["rng"]
    for a in GRID:
        if str(a) in per: continue
        Es, Hs = [], []
        for _ in range(REPS):
            E, H = g.energy(net, sdr.sample(5, M, rng), a, extras=True, detach=True); Es.append(float(E)); Hs.append(float(H))
        per[str(a)] = dict(E=Es, dEdalpha=Hs); json.dump(dict(per_rep=per, rng=rng.bit_generator.state), open(ck, "w"))
        print(f"   {kind} alpha={a}: E = {np.mean(Es):.5f} +- {np.std(Es, ddof=1) / np.sqrt(REPS):.5f}", flush=True)
    res = {str(a): dict(E=float(np.mean(v["E"])), E_err=float(np.std(v["E"], ddof=1) / np.sqrt(REPS)), dEdalpha=float(np.mean(v["dEdalpha"])),
                        dEdalpha_err=float(np.std(v["dEdalpha"], ddof=1) / np.sqrt(REPS)), gamma=float(net.gamma(a))) for a, v in ((a, per[str(a)]) for a in GRID)}
    return dict(label=LABEL, network=NETS[kind][0], M=M, reps=REPS, sampler_seed=12345, results=res, per_rep=per)

def slopes(g, net, kind):
    """= fd_slopes.same_samples with reps=REPS (seed 24680, same order), keeping every rep's energies; checkpoint every 20 reps."""
    import torch, numpy as np, sdr, fd_slopes
    torch.set_default_dtype(torch.float64); net = net.double(); rng = np.random.default_rng(24680)
    E = {str(a): [] for end in fd_slopes.ENDS for a in end}; ck = _ckpt(kind, "slopes")
    if os.path.exists(ck): c = json.load(open(ck)); E = c["E"]; rng.bit_generator.state = c["rng"]
    for r in range(len(E["1.0"]), REPS):
        for alphas in fd_slopes.ENDS:
            regs = sdr.sample(5, M, rng)
            for a in alphas: E[str(a)].append(float(g.energy(net, regs, a, detach=True)))
        if (r + 1) % 20 == 0: json.dump(dict(E=E, rng=rng.bit_generator.state), open(ck, "w"))
    sl = {}
    for lab, a, b in fd_slopes.SLOPES:
        d = (np.array(E[str(a)]) - np.array(E[str(b)])) / (a - b); sl[lab] = [float(d.mean()), float(d.std(ddof=1) / np.sqrt(REPS))]
    return dict(label=LABEL, network=NETS[kind][0], M=M, reps=REPS, sampler_seed=24680,
                E={k: [float(np.mean(v)), float(np.std(v, ddof=1) / np.sqrt(REPS))] for k, v in E.items()}, slopes=sl, per_rep=E)

def combined():
    """n5_reeval_10x.json: both networks, per alpha: mean, sigma and all 400 per-rep estimates (each from 8192 fresh samples)."""
    out = dict(label=LABEL, M=M, reps=REPS, note="each per-rep value is the energy estimate from one fresh set of M samples; the samples themselves "
               "can be regenerated exactly with sdr.sample and the given seeds (energies: 12345, one stream over the alpha grid in order; slopes: 24680)",
               networks={})
    for kind in NETS:
        d = {}
        for part in ("energies", "slopes"):
            f = os.path.join(HERE, f"posthoc_N5_{kind}_{part}.json")
            if os.path.exists(f): d[part] = json.load(open(f))
        out["networks"][kind] = dict(network=NETS[kind][0], prereg=NETS[kind][1], **d)
    json.dump(out, open(os.path.join(HERE, "n5_reeval_10x.json"), "w"))

def report():
    combined()
    G = json.load(open(os.path.join(HERE, "n5_grade.json")))
    L = ["# POST-HOC: both N=5 networks re-evaluated with 10x samples", "",
         "**Post-hoc, does not change the official verdict.** The official verdicts are in N5_GRADE.md (both FAIL). This re-evaluation was",
         "requested after the official grading. Same networks, same evaluation code, M = 8192 samples x 400 reps instead of x 40",
         "(the first 40 reps are the official samples, so the official numbers are a subset of these).", ""]
    for kind, (netf, pre, offj, offs) in NETS.items():
        pe = os.path.join(HERE, f"posthoc_N5_{kind}_energies.json"); ps = os.path.join(HERE, f"posthoc_N5_{kind}_slopes.json")
        name = "old N=5 network" if kind == "old" else "fermiondet N=5, second attempt"
        L += [f"## {name} ({netf}, graded under {pre})", ""]
        if not os.path.exists(pe): L += ["pending", ""]; continue
        R = {float(k): v for k, v in json.load(open(pe))["results"].items()}; O = {float(k): v for k, v in json.load(open(os.path.join(HERE, offj)))["results"].items()}
        L += ["| alpha | official (x40) | post-hoc (x400) | reference | rel. error (x400) | sigma | within 0.3%? |", "|---|---|---|---|---|---|---|"]
        for a in (0.0, 0.25, 0.5, 0.75, 1.0):
            r = ref_value(G, a); e = (R[a]["E"] - r) / r * 100; s = R[a]["E_err"] / r * 100
            L.append(f"| {a} | {O[a]['E']:.5f} ± {O[a]['E_err']:.5f} | {R[a]['E']:.5f} ± {R[a]['E_err']:.5f} | {r:.5f} | {e:+.3f}% | ±{s:.3f}% | {'yes' if abs(e) <= 0.3 else 'NO'} |")
        if os.path.exists(ps):
            S = json.load(open(ps))["slopes"]; So = json.load(open(os.path.join(HERE, offs)))["slopes"]
            L += ["", "| end slope | official (x40) | post-hoc (x400) |", "|---|---|---|"]
            for k in S: L.append(f"| {k} | {So[k][0]:+.4f} ± {So[k][1]:.4f} | {S[k][0]:+.4f} ± {S[k][1]:.4f} |")
        L.append("")
    open(os.path.join(HERE, "POSTHOC_N5_REEVAL.md"), "w", encoding="utf-8").write("\n".join(L)); print("\n".join(L))

def ref_value(G, a):
    """lattice reference from n5_grade.json (alpha = 1: exact free-fermion value, as in the official grading)."""
    if a == 1.0: return 116.65482899249669
    return G["N5_reference"][str(a)]["E"]

if __name__ == "__main__":
    {"run": run, "report": report}[sys.argv[1]]()
