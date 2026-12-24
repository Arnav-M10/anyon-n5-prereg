"""Deliverable 1 (approved by the user, Dec 18): anyon quench fingerprint on small symmetric Y-junctions.

Geometry: centre site at the origin; arm 0 points along angle pi, arms 1 and 2 along +pi/3 and -pi/3 (mirror images
about the x-axis); arm length L = 1, 2, 3 sites (4, 7, 10 sites), hopping 1. Hamiltonian: tree_anyon_pc_size.anyon_hamiltonian
(planar gauge, hard-core), imported unchanged.

STEP 1  gauge check (2 particles, each Y): spectrum depends on alpha; E(alpha)=E(-alpha)=E(2-alpha); alpha=1 = free-fermion
        Slater sums; random Peierls flux changes nothing; on the 4-site Y the 6 configurations form a ring (its flux is
        reported). STOPS if the 4-site spectrum does not depend on alpha.
STEP 2  quench: both particles start on arm 0 (outermost sites; for L=1 one on arm 0 and one on the centre), exact exp(-iHt),
        t = 0..20 (step 0.05). Observable Dn(t) = n(arm 1) - n(arm 2). Checks: Dn = 0 at alpha = 0 and 1, Dn odd in alpha.
        Also 3 particles on the 10-site Y (all of arm 0).
STEP 3  robustness (7- and 10-site Y, 2 particles): (a) on-site disorder uniform in [-W/2, W/2], W = 0.05, 0.1, 0.2,
        200 realisations, the same realisation used at every alpha; (b) preparation error: probability p in a configuration
        one hop away from the ideal start (incoherent mixture); (c) readout: every site's occupation flips with probability eps.
STEP 4  shots to tell alpha=0.5 from alpha=0 (and from 1) at 3 sigma with n shots at each alpha:
        n = 9 (var_a + var_b) / (mean_a - mean_b)^2, from the per-shot distribution of Dn; t* minimises n (alpha 0.5 vs 0).
v2 (user-approved Dec 18): the plain protocol gives Dn = 0 at every alpha (bipartite/chiral symmetry + mirror x time reversal),
so the protocol adds a mirror-symmetric energy offset eps_c on the centre site (main setting eps_c = +1). Scan eps_c = -2..2.
Main quantity: antisymmetrised A(alpha,t) = [Dn(alpha) - Dn(-alpha)] / 2 (raw Dn reported too). A(0) = A(+-1) = 0 identically
(alpha = 0 and -0 are one experiment; alpha = +1 and -1 are gauge-equivalent), so "alpha = 0.5 vs 0" and "vs 1" both mean
"is A(0.5) nonzero": shots per setting n = 9 (v(+a) + v(-a)) / 4 / A^2, two settings (+a and -a).
Raw Dn: n = 9 (v_a + v_b) / (Dn_a - Dn_b)^2 per setting. Extra robustness case: eps_c miscalibrated by +-10%.
Secondary protocol: nearest-neighbour interaction V = 1 (eps_c = 0), tables only.
v3 (user, Dec 18): main metric = FIRST-ARRIVAL signal S(alpha) = Dn averaged over [t_arr, t_arr + 3], t_arr = first time the
junction (centre) occupation of the alpha = 0 run reaches 0.1 (for the 4-site Y the centre starts occupied, so t_arr = 0).
Shots for S: each shot is taken at a time spread uniformly over the window (mixture over the window). eps_c scan extended to
+-4. The peak-based t* shot counts are kept as a secondary table.
v4 (user, Dec 18): the window now starts when the ARM occupation n(arm 1) + n(arm 2) of the alpha = 0 run first reaches 0.1
(the arms respond 2-4 time units after the junction); length 3. Added the FIXED-TIME protocol: one preset t* = time of max |A(0.5, t)|
in the clean alpha = 0.5 run; shots per setting at t* for A(0.5) vs 0, for every noise model, and with the actual time off by
+-0.25 and +-0.5. A(alpha, t) is exactly 0 for bosons (alpha = 0) and fermions (alpha = +-1) at every t (checked numerically).
Outputs: quench_results.json, fig_quench_fixed_time.png, fig_quench_Dn_t.png, fig_quench_maxDn_alpha.png, fig_quench_shots.png, fig_quench_epsc_scan.png.
Usage: python quench_y.py"""
import os, sys, math, json, itertools, time
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np
from tree_anyon_pc_size import anyon_hamiltonian

HERE = os.path.dirname(os.path.abspath(__file__))
TS = np.round(np.arange(0, 20.0001, 0.05), 10)
AGRID = np.round(np.arange(-1, 1.0001, 0.1), 10)
ACURVE = np.array(sorted(set(AGRID.tolist()) | {-0.75, -0.25, 0.25, 0.75}))   # grid plus the curve alphas
DIRS = [math.pi, math.pi / 3, -math.pi / 3]

def make_y(L):
    """Sites: 0 = centre; arm k, distance r (1..L) -> 1 + k*L + (r-1). Returns xy, hops, arm site lists."""
    xy = [(0.0, 0.0)]; arms = []; hops = []
    for k in range(3):
        s = []
        for r in range(1, L + 1):
            xy.append((r * math.cos(DIRS[k]), r * math.sin(DIRS[k]))); s.append(len(xy) - 1)
        arms.append(s); hops.append((0, s[0], 1.0)); hops += [(s[i], s[i + 1], 1.0) for i in range(L - 1)]
    return np.array(xy), hops, arms

def basis_of(V, N): return list(itertools.combinations(range(V), N))

def start_conf(L, N, arms):
    return tuple(sorted([arms[0][0], 0])) if (L == 1 and N == 2) else tuple(sorted(arms[0][-N:]))

def dn_of(basis, arms):
    a1, a2 = set(arms[1]), set(arms[2])
    return np.array([sum(c in a1 for c in conf) - sum(c in a2 for c in conf) for conf in basis], float)

def evolve_probs(H, psi0):
    """|psi_c(t)|^2 for all t in TS, shape (len(TS), dim)."""
    E, V = np.linalg.eigh(H); c = V.conj().T @ psi0
    amp = (V[None, :, :] * (np.exp(-1j * np.outer(TS, E)) * c[None, :])[:, None, :]).sum(-1)
    return np.abs(amp)**2

def moments(P, dn):
    m = P @ dn; return m, P @ dn**2 - m**2           # per-shot mean and variance of Dn at each t

# ---------------- STEP 1 ----------------
def gauge_check(rng):
    out = {}
    for L in (1, 2, 3):
        xy, hops, arms = make_y(L); V = len(xy); N = 2
        spec = lambda a, **kw: np.linalg.eigvalsh(anyon_hamiltonian(xy, hops, N, a, **kw))
        E0 = spec(0.0)
        dep = {f"{a:.2f}": float(np.max(np.abs(spec(a) - E0))) for a in (0.1, 0.25, 0.5, 0.75, 0.9)}
        sym = max(float(np.max(np.abs(spec(a) - spec(-a)))) for a in (0.1, 0.3, 0.5, 0.7, 0.9))
        sym2 = max(float(np.max(np.abs(spec(a) - spec(2 - a)))) for a in (0.1, 0.3, 0.5, 0.7, 0.9))
        h1 = np.zeros((V, V))
        for a, b, t in hops: h1[a, b] = h1[b, a] = -t
        e1 = np.linalg.eigvalsh(h1); slater = np.sort([sum(c) for c in itertools.combinations(e1, N)])
        ferm = float(np.max(np.abs(spec(1.0) - slater)))
        fl = max(float(np.max(np.abs(spec(a) - spec(a, flux=rng.uniform(-math.pi, math.pi, len(hops)))))) for a in (0.0, 0.37, 0.5, 1.0) for _ in range(3))
        r = dict(sites=V, dim=len(basis_of(V, N)), spectrum_change_vs_alpha0=dep, max_diff_alpha_vs_minus_alpha=sym,
                 max_diff_alpha_vs_2_minus_alpha=sym2, max_diff_alpha1_vs_free_fermion=ferm, max_flux_effect=fl)
        if L == 1:   # the configuration-space ring
            B = basis_of(V, N); idx = {c: i for i, c in enumerate(B)}
            Hh = anyon_hamiltonian(xy, hops, N, 0.0)
            adj = {i: [j for j in range(len(B)) if abs(Hh[j, i]) > 0] for i in range(len(B))}
            cyc = [0, adj[0][0]]
            while len(cyc) < len(B):
                nxt = [j for j in adj[cyc[-1]] if j != cyc[-2]][0]; cyc.append(nxt)
            ring = all(len(adj[i]) == 2 for i in adj) and cyc[0] in adj[cyc[-1]]
            hol = {}
            for a in (0.0, 0.25, 0.5, 0.75, 1.0):
                Ha = anyon_hamiltonian(xy, hops, N, a); pr = 1.0 + 0j
                for i, j in zip(cyc, cyc[1:] + cyc[:1]): pr *= -Ha[j, i]
                Phi = float(np.angle(pr))
                ringE = np.sort([-2 * math.cos((2 * math.pi * m + Phi) / 6) for m in range(6)])
                hol[f"{a:.2f}"] = dict(ring_flux_over_pi=round(Phi / math.pi, 6), max_diff_vs_ring_formula=float(np.max(np.abs(spec(a) - ringE))))
            r.update(ring_6_states=bool(ring), cycle=[list(B[i]) for i in cyc], ring_flux=hol)
        out[f"L{L}"] = r
        print(f"STEP 1  Y with arm length {L} ({V} sites, {len(basis_of(V, N))} states): spectrum change vs alpha=0 at 0.5: {dep['0.50']:.3f};"
              f" |E(a)-E(-a)| {sym:.1e}; |E(a)-E(2-a)| {sym2:.1e}; |alpha=1 - Slater| {ferm:.1e}; |flux effect| {fl:.1e}")
        if L == 1:
            print(f"        6 configurations form a ring: {ring};  ring flux/pi at alpha 0, .25, .5, .75, 1: "
                  + ", ".join(str(h['ring_flux_over_pi']) for h in hol.values())
                  + f";  max |spectrum - ring formula| {max(h['max_diff_vs_ring_formula'] for h in hol.values()):.1e}")
    ok = (out["L1"]["spectrum_change_vs_alpha0"]["0.50"] > 1e-6 and all(
        o["max_diff_alpha_vs_minus_alpha"] < 1e-10 and o["max_diff_alpha_vs_2_minus_alpha"] < 1e-10 and
        o["max_diff_alpha1_vs_free_fermion"] < 1e-10 and o["max_flux_effect"] < 1e-10 for o in out.values()))
    return out, ok

# ---------------- STEP 2 ----------------
def system(L, N):
    xy, hops, arms = make_y(L); B = basis_of(len(xy), N); idx = {c: i for i, c in enumerate(B)}
    psi0 = np.zeros(len(B), complex); psi0[idx[start_conf(L, N, arms)]] = 1
    occ = np.array([[1.0 if s in conf else 0.0 for s in range(len(xy))] for conf in B])
    return dict(xy=xy, hops=hops, arms=arms, B=B, idx=idx, psi0=psi0, dn=dn_of(B, arms), L=L, N=N, occ=occ)

def ham(S, a, ec=0.0, V=0.0):
    ons = np.zeros(len(S["xy"])); ons[0] = ec
    return anyon_hamiltonian(S["xy"], S["hops"], S["N"], float(a), onsite=ons, Vnn=V)

WIN = 3.0
def t_arrival(S, ec=0.0, V=0.0, thr=0.1):
    nc = evolve_probs(ham(S, 0.0, ec, V), S["psi0"]) @ S["occ"][:, S["arms"][1] + S["arms"][2]].sum(1)   # v4: arm occupation
    k0 = int(np.argmax(nc >= thr)) if np.any(nc >= thr) else 0
    return k0, min(len(TS) - 1, k0 + int(round(WIN / (TS[1] - TS[0]))))

def wstats(m, v, k0, k1):
    """window-mixture mean and per-shot variance of Dn over TS[k0..k1]."""
    mu = float(m[k0:k1 + 1].mean()); return mu, float((v + m**2)[k0:k1 + 1].mean() - mu**2)

def curves_for(S, alphas, ec=0.0, V=0.0):
    M, Va = {}, {}
    for a in alphas:
        P = evolve_probs(ham(S, a, ec, V), S["psi0"]); M[a], Va[a] = moments(P, S["dn"])
    return M, Va

def nshots_raw(ma, va, mb, vb):
    d2 = (ma - mb)**2
    with np.errstate(divide="ignore", invalid="ignore"): n = np.where(d2 > 1e-14, 9 * (va + vb) / d2, np.inf)
    n[0] = np.inf; return n

def nshots_anti(mod, a):
    A = (mod[a][0] - mod[-a][0]) / 2; vA = (mod[a][1] + mod[-a][1]) / 4
    with np.errstate(divide="ignore", invalid="ignore"): n = np.where(A**2 > 1e-14, 9 * vA / A**2, np.inf)
    n[0] = np.inf; return n, A

def ri(x): return int(round(float(x))) if np.isfinite(x) else None

def neighbours(S):
    H = ham(S, 0.0); i0 = int(np.argmax(np.abs(S["psi0"])))
    return [j for j in range(len(S["B"])) if j != i0 and abs(H[j, i0]) > 0]

SYSTEMS = {"4-site Y, 2 particles": (1, 2), "7-site Y, 2 particles": (2, 2), "10-site Y, 2 particles": (3, 2), "10-site Y, 3 particles": (3, 3)}
NOISE_SYS = ("7-site Y, 2 particles", "10-site Y, 2 particles")
SA = (0.0, 0.25, -0.25, 0.5, -0.5, 0.75, -0.75, 1.0, -1.0)          # alphas needed for steps 3-4

def noise_models(S, ec, V, rng):
    """{model: {alpha: (per-shot mean of Dn(t), per-shot variance)}} plus disorder realisation data."""
    dn = S["dn"]; Ltot = len(S["arms"][1]) + len(S["arms"][2]); models = {}
    M, Va = curves_for(S, SA, ec, V); models["clean"] = {a: (M[a], Va[a]) for a in SA}
    dis = {}
    Hc = {a: ham(S, a, ec, V) for a in SA}; Vs = len(S["xy"])
    for W in (0.05, 0.1, 0.2):
        er = rng.uniform(-W / 2, W / 2, size=(200, Vs)); Ms = {a: [] for a in SA}; M2 = {a: [] for a in SA}
        for r in range(200):
            D = np.diag(S["occ"] @ er[r])
            for a in SA:
                m, v = moments(evolve_probs(Hc[a] + D, S["psi0"]), dn); Ms[a].append(m); M2[a].append(v + m**2)
        Ms = {a: np.array(x) for a, x in Ms.items()}; M2 = {a: np.array(x) for a, x in M2.items()}
        models[f"disorder W={W}"] = {a: (Ms[a].mean(0), M2[a].mean(0) - Ms[a].mean(0)**2) for a in SA}; dis[f"disorder W={W}"] = Ms
    nb = neighbours(S)
    for p in (0.05, 0.1):
        mod = {}
        for a in SA:
            H = Hc[a]; P = (1 - p) * evolve_probs(H, S["psi0"])
            for j in nb:
                e = np.zeros(len(S["B"]), complex); e[j] = 1; P = P + p / len(nb) * evolve_probs(H, e)
            mod[a] = moments(P, dn)
        models[f"preparation p={p}"] = mod
    for e in (0.01, 0.03, 0.05):
        models[f"readout eps={e}"] = {a: ((1 - 2 * e) * M[a], Ltot * e * (1 - e) + (1 - 2 * e)**2 * Va[a]) for a in SA}
    if ec != 0.0:
        for f in (0.9, 1.1):
            Mf, Vf = curves_for(S, SA, ec * f, V); models[f"eps_c miscalibrated x{f}"] = {a: (Mf[a], Vf[a]) for a in SA}
    return models, dis, nb

OFFS = (-0.5, -0.25, 0.0, 0.25, 0.5)
def shot_table(models, k0, k1, kstar):
    out = {}
    for mname, mod in models.items():
        w = {a: wstats(*mod[a], k0, k1) for a in mod}
        Sw = (w[0.5][0] - w[-0.5][0]) / 2; vS = (w[0.5][1] + w[-0.5][1]) / 4
        nS = 9 * vS / Sw**2 if Sw**2 > 1e-14 else float("inf")
        r0 = 9 * (w[0.5][1] + w[0.0][1]) / (w[0.5][0] - w[0.0][0])**2 if abs(w[0.5][0] - w[0.0][0]) > 1e-7 else float("inf")
        r1 = 9 * (w[0.5][1] + w[1.0][1]) / (w[0.5][0] - w[1.0][0])**2 if abs(w[0.5][0] - w[1.0][0]) > 1e-7 else float("inf")
        nA, A = nshots_anti(mod, 0.5); k = int(np.argmin(nA))
        n0 = nshots_raw(*mod[0.5], *mod[0.0]); n1 = nshots_raw(*mod[0.5], *mod[1.0]); kr = int(np.argmin(n0))
        out[mname] = dict(window=[float(TS[k0]), float(TS[k1])], window_signal_alpha05=float(Sw), window_per_shot_sd_alpha05=float(np.sqrt(w[0.5][1])),
                          window_antisym_shots_per_setting=ri(nS), window_raw_shots_vs_alpha0=ri(r0), window_raw_shots_vs_alpha1=ri(r1),
                          t_star=float(TS[k]), A_alpha05_at_t_star=float(A[k]), raw_Dn_alpha05_at_t_star=float(mod[0.5][0][k]),
                          raw_Dn_alpha0_at_t_star=float(mod[0.0][0][k]), per_shot_sd_alpha05=float(np.sqrt(mod[0.5][1][k])),
                          antisym_shots_per_setting=ri(nA[k]),
                          raw_t_star=float(TS[kr]), raw_shots_vs_alpha0=ri(n0[kr]), raw_shots_vs_alpha1=ri(n1[kr]),
                          fixed_t_star=float(TS[kstar]),
                          fixed_time_shots_per_setting={f"{o:+.2f}": ri(nA[kstar + int(round(o / (TS[1] - TS[0])))]) for o in OFFS},
                          fixed_time_A05={f"{o:+.2f}": float(A[kstar + int(round(o / (TS[1] - TS[0])))]) for o in OFFS},
                          max_abs_A_alpha1_all_t=float(np.max(np.abs(mod[1.0][0] - mod[-1.0][0])) / 2))   # A(0) = 0 by definition
    return out

def main():
    t0 = time.time(); rng = np.random.default_rng(2026); R = {"version": 4, "note": "A(alpha,t) = [Dn(alpha)-Dn(-alpha)]/2 is exactly 0 for bosons (alpha=0) and fermions (alpha=+-1) at every t"}
    g, ok = gauge_check(rng); R["step1_gauge_check"] = g; R["step1_pass"] = bool(ok)
    if not ok:
        json.dump(R, open(os.path.join(HERE, "quench_results.json"), "w"), indent=1); print("STEP 1 FAILED - STOP"); return 1
    S_all = {n: system(*v) for n, v in SYSTEMS.items()}
    # plain protocol (for the record): zero at every alpha
    R["step2_plain_protocol_max_abs_Dn"] = {n: max(float(np.max(np.abs(m))) for m in curves_for(S, (0.25, 0.5, 0.75))[0].values()) for n, S in S_all.items()}
    print("STEP 2  plain protocol, max |Dn| over alpha 0.25/0.5/0.75:", {k: f"{v:.1e}" for k, v in R["step2_plain_protocol_max_abs_Dn"].items()})
    # eps_c scan
    ECS = np.round(np.arange(-4, 4.0001, 0.25), 10); scan = {}; zero_chk = 0.0
    for n in ("7-site Y, 2 particles", "10-site Y, 2 particles", "10-site Y, 3 particles"):
        S = S_all[n]; row = {}
        for ec in ECS:
            M, _ = curves_for(S, (0.0, 0.5, 1.0), ec); zero_chk = max(zero_chk, float(np.max(np.abs(M[0.0]))), float(np.max(np.abs(M[1.0]))))
            k = int(np.argmax(np.abs(M[0.5]))); k0, k1 = t_arrival(S, ec)
            row[f"{ec:+.2f}"] = dict(max_abs_Dn=float(abs(M[0.5][k])), t=float(TS[k]), window_signal=float(M[0.5][k0:k1 + 1].mean()), t_arr=float(TS[k0]))
        scan[n] = row
    score = {ec: np.mean([abs(scan[n][f"{ec:+.2f}"]["window_signal"]) for n in scan]) for ec in ECS}   # v3: chosen by the window metric
    ec_best = float(max(score, key=score.get)); clearly = score[ec_best] >= 1.2 * score[1.0] and ec_best != 1.0
    R["step2_epsc_scan"] = dict(per_system=scan, mean_abs_window_signal=({f"{k:+.2f}": float(v) for k, v in score.items()}),
                                max_abs_Dn_alpha0_and_1_all_epsc=zero_chk, best_epsc=ec_best, best_clearly_better_than_plus1=bool(clearly))
    print(f"STEP 2  eps_c scan: |Dn| at alpha 0 and 1 (all eps_c) <= {zero_chk:.1e};  best eps_c = {ec_best:+.2f} (mean |window signal| "
          f"{score[ec_best]:.3f} vs {score[1.0]:.3f} at +1, window metric) -> {'kept as second protocol' if clearly else 'not clearly better; +1 only'}")
    protocols = {"eps_c=+1": (1.0, 0.0)}
    if clearly: protocols[f"eps_c={ec_best:+.2f}"] = (ec_best, 0.0)
    protocols["V=1 (secondary)"] = (0.0, 1.0)
    R["protocols"] = {k: dict(eps_c=v[0], Vnn=v[1]) for k, v in protocols.items()}
    R["step2_quench"] = {}; R["step3_robustness"] = {}; R["step4_shots"] = {}; keep = {}; R["step2_window_signal"] = {}
    AFINE = np.round(np.arange(-1, 1.0001, 0.05), 10)
    for pname, (ec, V) in protocols.items():
        R["step2_quench"][pname] = {}; R["step2_window_signal"][pname] = {}
        for n, S in S_all.items():
            k0, k1 = t_arrival(S, ec, V); Mf, Vf = curves_for(S, AFINE, ec, V)
            sig = {f"{round(a, 2) + 0.0:+.2f}": float(Mf[a][k0:k1 + 1].mean()) for a in AFINE}
            oddw = max(abs(sig[f"{round(a, 2) + 0.0:+.2f}"] + sig[f"{round(-a, 2) + 0.0:+.2f}"]) for a in AFINE if a >= 0)
            R["step2_window_signal"][pname][n] = dict(t_arr=float(TS[k0]), window=[float(TS[k0]), float(TS[k1])], signal=sig,
                                                      check_odd=oddw, check_zero_at_0_and_1=max(abs(sig["+0.00"]), abs(sig["+1.00"]), abs(sig["-1.00"])))
            print(f"STEP 2w [{pname}] {n}: t_arr={TS[k0]:.2f}, S(0.25/0.5/0.75) = {sig['+0.25']:+.3f}/{sig['+0.50']:+.3f}/{sig['+0.75']:+.3f}, odd {oddw:.0e}")
            M, Va = curves_for(S, ACURVE, ec, V)
            odd = max(float(np.max(np.abs(M[a] + M[np.round(-a, 10)]))) for a in ACURVE)
            per = {}
            for a in ACURVE:
                k = int(np.argmax(np.abs(M[a]))); per[f"{a:+.2f}"] = dict(max_abs_Dn=float(abs(M[a][k])), Dn_at_max=float(M[a][k]), t_at_max=float(TS[k]))
            R["step2_quench"][pname][n] = dict(check_max_abs_Dn_alpha0=float(np.max(np.abs(M[0.0]))), check_max_abs_Dn_alpha1=float(np.max(np.abs(M[1.0]))),
                                               check_Dn_odd_in_alpha=odd, per_alpha=per,
                                               curves={f"{a:.2f}": [round(float(v), 6) for v in M[a]] for a in (0.0, 0.25, 0.5, 0.75, 1.0)})
            if pname == "eps_c=+1": keep[n] = M
            print(f"STEP 2  [{pname}] {n}: checks {R['step2_quench'][pname][n]['check_max_abs_Dn_alpha0']:.0e}/{R['step2_quench'][pname][n]['check_max_abs_Dn_alpha1']:.0e}/{odd:.0e};"
                  f"  max|Dn| at 0.25/0.5/0.75: {per['+0.25']['max_abs_Dn']:.3f}/{per['+0.50']['max_abs_Dn']:.3f}/{per['+0.75']['max_abs_Dn']:.3f}")
        R["step3_robustness"][pname] = {}; R["step4_shots"][pname] = {}
        for n in NOISE_SYS:
            S = S_all[n]; models, dis, nb = noise_models(S, ec, V, rng); k0w, k1w = t_arrival(S, ec, V)
            Ac = (models["clean"][0.5][0] - models["clean"][-0.5][0]) / 2; kmax = len(TS) - 1 - int(round(0.5 / (TS[1] - TS[0])))
            kstar = int(np.argmax(np.abs(Ac[:kmax + 1])))          # preset t*: max |A(0.5)| in the clean run (room left for +0.5)
            tab = shot_table(models, k0w, k1w, kstar); R["step4_shots"][pname][n] = tab
            k = int(np.where(TS == tab["clean"]["t_star"])[0][0]); rob = {}
            for dn_, Ms in dis.items():
                clean_A = (models["clean"][0.5][0][k] - models["clean"][-0.5][0][k]) / 2
                d = {}
                for a in (0.0, 0.25, 0.5, 0.75, 1.0):
                    raw = Ms[a][:, k]; anti = (Ms[a][:, k] - Ms[-a][:, k]) / 2
                    d[f"{a:+.2f}"] = dict(raw_mean=float(raw.mean()), raw_spread=float(raw.std()), antisym_mean=float(anti.mean()), antisym_spread=float(anti.std()))
                anti05 = (Ms[0.5][:, k] - Ms[-0.5][:, k]) / 2
                d["fraction_of_realisations_with_A05_same_sign_and_over_half_clean"] = float(np.mean(anti05 * np.sign(clean_A) > 0.5 * abs(clean_A)))
                d["max_abs_antisym_alpha1_any_realisation"] = float(np.max(np.abs(Ms[1.0] - Ms[-1.0]))) / 2
                aw = (Ms[0.5][:, k0w:k1w + 1].mean(1) - Ms[-0.5][:, k0w:k1w + 1].mean(1)) / 2
                d["window_antisym_alpha05"] = dict(mean=float(aw.mean()), spread=float(aw.std()))
                rob[dn_] = d
            R["step3_robustness"][pname][n] = dict(evaluated_at_clean_t_star=float(TS[k]), disorder=rob, preparation_neighbours=[list(S["B"][j]) for j in nb],
                                                   miscalibration={m: dict(A05_at_own_t_star=tab[m]["A_alpha05_at_t_star"], t_star=tab[m]["t_star"]) for m in tab if "miscal" in m})
            print(f"STEP 3/4 [{pname}] {n}: window [{tab['clean']['window'][0]:.2f},{tab['clean']['window'][1]:.2f}] signal {tab['clean']['window_signal_alpha05']:+.4f}; shots/setting: "
                  + ", ".join(f"{m} {v['window_antisym_shots_per_setting']}" for m, v in tab.items()))
            print(f"STEP 4t [{pname}] {n}: fixed t* = {TS[kstar]:.2f}, A(0.5,t*) = {Ac[kstar]:+.4f}; shots/setting at offsets -0.5/-0.25/0/+0.25/+0.5: "
                  + "; ".join(f"{m} " + "/".join(str(x) for x in v['fixed_time_shots_per_setting'].values()) for m, v in tab.items())
                  + f";  max |A(+-1, t)| all t, all models: {max(v['max_abs_A_alpha1_all_t'] for v in tab.values()):.1e} (A(0) = 0 by definition)")
    R["times"] = TS.tolist(); R["seconds"] = round(time.time() - t0, 1)
    json.dump(R, open(os.path.join(HERE, "quench_results.json"), "w"), indent=1)
    figures(R, keep, S_all); print(f"done in {R['seconds']} s"); return 0

def figures(R, keep, S_all):
    import matplotlib; matplotlib.use("Agg"); import matplotlib.pyplot as plt
    cols = {0.25: "#2ca02c", 0.5: "#d62728", 0.75: "#9467bd"}
    fig, ax = plt.subplots(2, 2, figsize=(11, 7), sharex=True)
    for axx, n in zip(ax.flat, keep):
        axx.axhline(0, color="0.8", lw=0.6, zorder=0)
        for a, c in cols.items(): axx.plot(TS, keep[n][a], color=c, lw=1.3, label=f"alpha = {a}")
        axx.plot(TS, keep[n][0.0], color="#1f77b4", lw=2.2, ls=(0, (6, 3)), zorder=5, label="alpha = 0 (bosons): exactly 0")
        axx.plot(TS, keep[n][1.0], color="k", lw=1.6, ls=(3, (2, 4)), zorder=6, label="alpha = 1 (fermions): exactly 0")
        w = R["step2_window_signal"]["eps_c=+1"][n]["window"]; axx.axvspan(w[0], w[1], color="gold", alpha=0.15, lw=0)
        axx.set_title(n); axx.set_ylabel("Dn = n(arm 1) - n(arm 2)")
    for axx in ax[1]: axx.set_xlabel("time (1/hopping)")
    ax[0, 0].legend(fontsize=7); fig.suptitle("Quench with junction offset eps_c = +1 (shaded: first-arrival window)")
    fig.tight_layout(); fig.savefig(os.path.join(HERE, "fig_quench_Dn_t.png"), dpi=150); plt.close(fig)
    fig, ax = plt.subplots(figsize=(7.5, 4.5))
    for n, d in R["step2_window_signal"]["eps_c=+1"].items():
        sg = d["signal"]; ax.plot([float(k) for k in sg], list(sg.values()), "o-", ms=2.5, label=f"{n} (window {d['window'][0]:.1f}-{d['window'][1]:.1f})")
    ax.axhline(0, color="k", lw=0.5); ax.set_xlabel("statistics parameter alpha (0 = bosons, +-1 = fermions)")
    ax.set_ylabel("first-arrival signal: mean Dn over [t_arr, t_arr + 3]"); ax.set_title("eps_c = +1"); ax.legend(fontsize=8); fig.tight_layout()
    fig.savefig(os.path.join(HERE, "fig_quench_maxDn_alpha.png"), dpi=150); plt.close(fig)
    pn = [p for p in R["step4_shots"] if "secondary" not in p]
    fig, axs = plt.subplots(1, len(pn), figsize=(9 * len(pn), 4.8), squeeze=False)
    for axx, p in zip(axs[0], pn):
        for i, n in enumerate(R["step4_shots"][p]):
            mods = R["step4_shots"][p][n]; labs = list(mods)
            axx.bar(np.arange(len(labs)) + (i - 0.5) * 0.38, [mods[k]["window_antisym_shots_per_setting"] or np.nan for k in labs], 0.38, label=n)
        axx.set_xticks(np.arange(len(labs))); axx.set_xticklabels(labs, rotation=35, ha="right", fontsize=8)
        axx.set_ylabel("shots per setting (3 sigma, first-arrival signal, alpha 0.5 vs 0)"); axx.set_title(p); axx.legend(fontsize=8)
    fig.tight_layout(); fig.savefig(os.path.join(HERE, "fig_quench_shots.png"), dpi=150); plt.close(fig)
    fig, axs = plt.subplots(1, 2, figsize=(12, 4.5))
    for axx, n in zip(axs, R["step4_shots"]["eps_c=+1"]):
        mods = R["step4_shots"]["eps_c=+1"][n]
        for m in ("clean", "disorder W=0.1", "preparation p=0.05", "readout eps=0.05", "eps_c miscalibrated x1.1"):
            if m in mods: axx.plot(OFFS, [v if v is not None else np.nan for v in mods[m]["fixed_time_shots_per_setting"].values()], "o-", label=m)
        axx.set_xlabel(f"timing error (t - t*), t* = {mods['clean']['fixed_t_star']:.2f}"); axx.set_ylabel("shots per setting, A(0.5) vs 0 at 3 sigma")
        axx.set_title(f"{n}, eps_c = +1, fixed-time protocol"); axx.set_ylim(bottom=0); axx.legend(fontsize=8)
    fig.tight_layout(); fig.savefig(os.path.join(HERE, "fig_quench_fixed_time.png"), dpi=150); plt.close(fig)
    fig, ax = plt.subplots(figsize=(7, 4.3))
    for n, row in R["step2_epsc_scan"]["per_system"].items():
        l, = ax.plot([float(k) for k in row], [abs(v["window_signal"]) for v in row.values()], "o-", ms=3, label=f"{n}: |first-arrival signal|")
        ax.plot([float(k) for k in row], [v["max_abs_Dn"] for v in row.values()], ":", color=l.get_color(), lw=1, label=f"{n}: max |Dn| (dotted)")
    ax.set_xlabel("junction offset eps_c (hopping units)"); ax.set_ylabel("signal at alpha = 0.5"); ax.legend(fontsize=8); fig.tight_layout()
    fig.savefig(os.path.join(HERE, "fig_quench_epsc_scan.png"), dpi=150); plt.close(fig)

if __name__ == "__main__":
    sys.exit(main())
