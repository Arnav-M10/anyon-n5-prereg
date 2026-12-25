"""SIMULATION STUDY, part 2: nulls, fakes and error budget for LAB_RECIPE.md. Error sizes marked [paper] or [assumed]."""
import sys, json, math
import lab_recipe_sim as R, numpy as np
from scipy.linalg import expm
rng = np.random.default_rng(20261225); TH = math.pi / 2; TAU_MS = 15.0
E = dict(loss_T=4 / math.log(.95 / .60), prep=.95,       # [paper] kept runs 95% at t=0, 60% at 4 tau; exponential in between is assumed
         flip=.01,                                        # [assumed] chance that a site is misread
         tilt=3 / 10.6, site=.1,                          # [paper] E/h = 800(3) Hz -> 0.28 J per site; [assumed] random site energies, sigma 0.1 J
         time=.05, J=.02,                                 # [paper] t = 2.40(5) tau, J/h = 10.6(2) Hz
         phase=.05 * math.pi,                             # [assumed]
         U=.4,                                            # [paper] U = 1.9(4) J
         gamma=2 / (440 / TAU_MS))                        # [paper] 0.44 s coherence time, mapped to site dephasing [assumed]
CASES = {"paper 4": dict(L=1, model="paper", U=2., ec=0., t=1.3), "paper 7": dict(L=2, model="paper", U=2., ec=0., t=4.0),
         "full 4": dict(L=1, model="full", U=20., ec=-2., t=3.9), "full 7": dict(L=2, model="full", U=20., ec=-2., t=6.6)}
S4 = {1: R.Y(1), 2: R.Y(2)}
# T-junction in the image plane: arm 1 = -x, arm 2 = +x, arm 0 = +y
def tilt_eps(S, gx, gy):
    e = np.zeros(S.V)
    for r in range(S.L): e[S.arms[1][r]] = -gx * (r + 1); e[S.arms[2][r]] = gx * (r + 1); e[S.arms[0][r]] = gy * (r + 1)
    return e
def readout(S, flip, lost):
    """matrix: observed two-atom pictures x true states. Doublons image as empty. lost = share of runs that lost one atom."""
    pics = [p for p in R.itertools.combinations(range(S.V), 2)]; M = np.zeros((len(pics), S.dim))
    def pr(true):                                        # P(picture | set of bright sites)
        b = np.zeros(S.V, bool); b[list(true)] = True; q = []
        for p in pics:
            o = np.zeros(S.V, bool); o[list(p)] = True; q.append(np.prod(np.where(o == b, 1 - flip, flip)))
        return np.array(q)
    for a, o in enumerate(S.occ):
        s = [x for x in range(S.V) if o[x] == 1]; at = [x for x in range(S.V) for _ in range(o[x])]
        M[:, a] = (1 - lost) * pr(s) + lost * (pr([at[0]]) + pr([at[1]])) / 2
    dn = np.array([sum(x in S.arms[1] for x in p) - sum(x in S.arms[2] for x in p) for p in pics]); return M, dn
def final(S, H, t, gamma=0.):
    if not gamma: return S.P(H, np.array([t]))[0]
    d = S.dim; I = np.eye(d); D = -gamma / 2 * ((S.occ[:, None] - S.occ[None]) ** 2).sum(-1)          # L_j = sqrt(gamma) n_j
    rho = np.zeros(d * d, complex); rho[S.start * d + S.start] = 1
    from scipy.sparse.linalg import expm_multiply; import scipy.sparse as sp
    G = sp.csr_matrix(-1j * (np.kron(H, I) - np.kron(I, H.T)) + np.diag(D.ravel())); return np.real(expm_multiply(G * t, rho).reshape(d, d).diagonal())
def run(c, on=(), s=1., n=200, both=None):
    """on: set of active errors, each scaled by s. Static errors are the same for +theta and -theta. Returns A of every realisation and shots."""
    S = S4[c["L"]]; o = lambda k: k in on; lossT = E["loss_T"] / s
    keep = (1 - (1 - E["prep"]) * min(s, 4)) * math.exp(-c["t"] / lossT) if o("loss") else 1.
    M, dn = readout(S, min(.5, E["flip"] * s) if o("detection") else 0., (1 - keep)); stat = o("disorder") or o("timing") or o("phase") or o("U"); A = []; mix = {1: 0, -1: 0}; n = n if stat else 1
    for _ in range(n):
        z = rng.standard_normal(6); eps = tilt_eps(S, *(s * E["tilt"] * z[:2])) + s * E["site"] * rng.standard_normal(S.V) if o("disorder") else None
        t = max(0, c["t"] * (1 + s * E["J"] * z[2]) + s * E["time"] * z[3]) if o("timing") else c["t"]; U = c["U"] + (s * E["U"] * z[4] if o("U") else 0); d = s * E["phase"] * z[5] if o("phase") else 0
        m = {}
        for sg in (1, -1):
            w = M @ final(S, S.H(sg * TH + sg * d, U=U, ec=c["ec"], model=c["model"], eps=eps), t, E["gamma"] * s if o("dephasing") else 0.); mix[sg] = mix[sg] + w / n; m[sg] = w @ dn / w.sum()
        A.append((m[1] - m[-1]) / 2)
    A = np.array(A); mm = {k: w @ dn / w.sum() for k, w in mix.items()}; v = {k: w @ dn**2 / w.sum() - mm[k]**2 for k, w in mix.items()}
    a = (mm[1] - mm[-1]) / 2; one = sum(v[k] / mix[k].sum() for k in v) / 4 / a**2
    return dict(A=float(a), sd=float(A.std()), wrong_sign=float((A * a < 0).mean()), kept=float(sum(mix[k].sum() for k in mix) / 2), n3=math.ceil(9 * one), n5=math.ceil(25 * one))
ERR = ["loss", "detection", "disorder", "timing", "phase", "U", "dephasing"]
def main():
    out = dict(params=E, cases=CASES)
    # 1. U needed, fixed protocol
    Us = [0, .5, 1, 1.5, 2, 2.5, 3, 4, 5, 6, 8, 10, 12, 15, 20, 25, 30, 40, 50, 70, 100, 200, 500, 1000]; out["U_scan"] = dict(U=Us)
    for L, tf in ((1, 3.9), (2, 6.6)):
        for mo in ("full", "paper"):
            out["U_scan"][f"{mo} {3 * L + 1} hardcore-protocol"] = [float(R.signal(S4[L], np.array([tf]), U=float(u), ec=-2., model=mo)[0][0]) for u in Us]
            t2 = CASES[f"paper {3 * L + 1}"]["t"]; out["U_scan"][f"{mo} {3 * L + 1} smallU-protocol"] = [float(R.signal(S4[L], np.array([t2]), U=float(u), ec=0., model=mo)[0][0]) for u in Us]
    out["hardcore"] = {f"{3 * L + 1}": float(R.signal(R.Y(L, hard=True), np.array([tf]), ec=-2., model="full")[0][0]) for L, tf in ((1, 3.9), (2, 6.6))}
    # 2. nulls and fakes
    N = {}
    for name, c in CASES.items():
        S = S4[c["L"]]; ts = np.linspace(0, 12, 121); kw = dict(U=c["U"], ec=c["ec"], model=c["model"]); mx = lambda x: float(np.abs(x).max()); t1 = np.array([c["t"]])
        D = lambda th, **k: R.Dn(S, S.P(S.H(th, **{**kw, **k}), t1))[0][0]; ph = rng.uniform(-3, 3, len(S.edges)); eps = rng.normal(0, .3, S.V)
        r = dict(signal=float(R.signal(S, t1, **kw)[0][0]), boson=mx(R.signal(S, ts, theta=0., **kw)[0]), fermion=mx(R.signal(S, ts, theta=math.pi, **kw)[0]),
                 raw_Dn_boson=mx(R.Dn(S, S.P(S.H(0., **kw), ts))[0]), raw_Dn_pi=mx(R.Dn(S, S.P(S.H(math.pi, **kw), ts))[0]))
        mg = [R.Dn(S, S.P(S.H(0., phi=x * ph, eps=eps, **kw), ts))[0] for x in (1, -1)]; r["magnet_random_phase_with_disorder"] = mx(mg[0] - mg[1]) / 2
        mg = [R.Dn(S, S.P(S.H(sg * TH, phi=x * ph, eps=eps, **kw), ts))[0] for sg in (1, -1) for x in (1, 0)]; r["magnet_on_top_of_anyon_changes_Dn_by"] = max(mx(mg[0] - mg[1]), mx(mg[2] - mg[3]))
        S1 = R.Y(c["L"], N=1); r["one_atom"] = mx(sum(sg * R.Dn(S1, S1.P(S1.H(sg * TH, eps=eps, **kw), ts))[0] for sg in (1, -1)) / 2)
        # fakes: bosons, but something else differs between the two settings
        for x in (.05, .1, .28): r[f"fake_boson_tilt_drift_{x}J"] = float(D(0., eps=tilt_eps(S, x / 2, 0)) - D(0., eps=tilt_eps(S, -x / 2, 0))) / 2
        for x in (.02, .05, .1): J = np.ones(len(S.edges)); K = J.copy(); i1 = S.edges.index((0, S.arms[1][0])); J[i1] += x / 2; K[i1] -= x / 2; r[f"fake_boson_J_drift_{x}"] = float(D(0., J=J) - D(0., J=K)) / 2
        for x in (.05, .1, .2):                          # a leak that closes a loop + a plain magnetic phase that flips sign with theta
            lk = lambda sg: ((S.arms[0][0], S.arms[1][0], x, sg * TH),); r[f"fake_boson_loop_leak_{x}J_flux_pi/2"] = float(D(0., extra=lk(1)) - D(0., extra=lk(-1))) / 2
            H1 = [R.Dn(S1, S1.P(S1.H(0., ec=c["ec"], extra=lk(sg)), t1))[0][0] for sg in (1, -1)]; r[f"same_leak_one_atom_{x}J"] = float(H1[0] - H1[1]) / 2
        r["fermion_setting_phase_scale_5pct"] = float(R.signal(S, t1, theta=1.05 * math.pi, **kw)[0][0]); N[name] = r
    out["nulls"] = N
    # 3. errors one at a time, all together, and the scale factor at which each one kills the signal
    B = {}
    for name, c in CASES.items():
        b = dict(clean=run(c)); [b.update({e: run(c, {e})}) for e in ERR]; b["all"] = run(c, set(ERR), n=200); b["all_no_dephasing"] = run(c, set(ERR) - {"dephasing"}, n=400); kill = {}
        for e in ERR:
            kill[e] = None
            for s in (1, 1.5, 2, 3, 4, 6, 8, 12, 16, 24):
                r = run(c, {e}, s=s, n=150)
                if r["n3"] >= 4 * b["clean"]["n3"] or r["A"] * b["clean"]["A"] <= 0 or abs(r["A"]) < 3 * r["sd"]: kill[e] = dict(scale=s, **r); break
        b["kill"] = kill; B[name] = b
        print(name, c); [print(f"   {k:17s}", {x: (round(y, 3) if isinstance(y, float) else y) for x, y in v.items()}) for k, v in b.items() if k != "kill"]
        print("   kill scale:", {k: (v and (v["scale"], round(v["A"], 3), round(v["sd"], 3), v["n3"])) for k, v in kill.items()}, flush=True)
    out["budget"] = B; json.dump(out, open("lab_recipe_results.json", "w"), indent=1)
    for k, v in N.items(): print(k); [print(f"     {a:45s} {b:+.2e}") for a, b in v.items()]
    for k, v in out["U_scan"].items(): print(k, [round(x, 3) for x in v])
    print(out["hardcore"], "loss T", E["loss_T"], "gamma", E["gamma"])
main()
