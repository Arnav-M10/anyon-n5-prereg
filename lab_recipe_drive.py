"""SIMULATION STUDY, part 3: the paper's real 3-tone lattice-depth modulation (not the effective model), first on the paper's straight chain
as a check, then on the 4-site T-junction. [paper]: V = 4 E_R, E_R/h = 1240 Hz, 20% per tone, E/h = 800 Hz, U0/h = 210 Hz. The bare hopping
J0(V) comes from the band structure. Virtual hopping shifts the interaction resonance; the paper calibrates U0 on the resonance itself, so the
tones here use U0 + du with du fixed on the chain by "no left-right asymmetry at U = 0, theta = pi/2" (as in the paper).
Not included: modulation of U0 with depth, higher bands, loss, light walls (sites outside the Y are simply absent)."""
import json, math
import lab_recipe_sim as R, numpy as np
from numpy.linalg import eigh
from scipy.optimize import minimize, brentq, minimize_scalar
from scipy.special import jv
def J0_Hz(V):
    q = np.linspace(-1, 1, 64, endpoint=False); l = np.arange(-8, 9); e = [eigh(np.diag((x + 2 * l)**2 + V / 2.) - V / 4 * (np.eye(17, k=1) + np.eye(17, k=-1)))[0][0] for x in q]
    return -1240 * float(np.mean(np.array(e) * np.cos(math.pi * q)))
Vg = np.linspace(1.2, 7, 60); Jg = np.array([J0_Hz(v) for v in Vg]); U0, V0, AMP, W2 = 210., 4., .2, 2 * math.pi * 1e-3; TH = math.pi / 2
def tones(t, E, th, U, du): return np.interp(V0 * (1 + AMP * (np.cos(W2 * E * t) + np.cos(W2 * (E - U0 - du + U) * t) + np.cos(W2 * (E + U0 + du - U) * t + th))), Vg, Jg)
def hopmat(occ, bonds):
    ix = {tuple(o): i for i, o in enumerate(occ)}; M = np.zeros((len(occ),) * 2)
    for i, j in bonds:
        for k, o in enumerate(occ):
            for s, r in ((i, j), (j, i)):
                if o[s]: p = o.copy(); p[s] -= 1; p[r] += 1; M[ix[tuple(p)], k] -= math.sqrt(o[s] * p[r])
    return M
def driven(occ, axes, onsite, starts, times, dt=.02):
    """axes: list of (eig of hop matrix, E, theta, U in Hz, du). Mean populations over `times` (ms), one column per start state."""
    D = occ @ np.asarray(onsite, float) + U0 / 2 * (occ * (occ - 1)).sum(1); n = int(round(max(times) / dt)); tm = (np.arange(n) + .5) * dt; J = [tones(tm, *a[1:]) for a in axes]
    ph = np.exp(-1j * W2 * D * dt / 2)[:, None]; psi = np.zeros((len(occ), len(starts)), complex); psi[starts, range(len(starts))] = 1; rec = {int(round(t / dt)) for t in times}; P = 0
    half = [np.exp(-.5j * W2 * dt * np.outer(J[a], axes[a][0][0])) for a in range(len(axes))]; W = [a[0][1] for a in axes]
    for k in range(n):
        psi = ph * psi
        for a in list(range(len(axes))) + list(range(len(axes)))[::-1]: psi = W[a] @ (half[a][k][:, None] * (W[a].T @ psi))
        psi = ph * psi
        if k + 1 in rec: P = P + np.abs(psi)**2
    return P / len(rec)
out = dict(J0_Hz=float(np.interp(V0, Vg, Jg)))
# ---- straight chain
V = 13; o1 = np.eye(V, dtype=int); ch = [(i, i + 1) for i in range(V - 1)]; E1 = eigh(hopmat(o1, ch)); p = driven(o1, [(E1, 800., 0., 0., 0.)], 800. * np.arange(V), [6], [30.])[:, 0]
JH = float(minimize_scalar(lambda J: sum((p[i] - jv(i - 6, 4 * math.pi * J * .03)**2)**2 for i in range(V)), bounds=(5, 25), method="bounded").x); tau = 1e3 / (2 * math.pi * JH); out["J_from_drive_Hz"] = JH
occ2 = np.array([[c.count(x) for x in range(V)] for c in R.itertools.combinations_with_replacement(range(V), 2)]); s0 = [i for i, o in enumerate(occ2) if o[6] == o[7] == 1][0]; E2 = eigh(hopmat(occ2, ch)); right = occ2[:, 7:].sum(1) - occ2[:, :7].sum(1)
cd = lambda th, UJ, du: float(right @ driven(occ2, [(E2, 800., th, UJ * JH, du)], 800. * np.arange(V), [s0], tau * np.linspace(2.24, 2.56, 9))[:, 0])
def ce(th, U):
    M = np.zeros((len(occ2),) * 2, complex); ix = {tuple(o): i for i, o in enumerate(occ2)}
    for k, o in enumerate(occ2):
        M[k, k] = U * (o > 1).any()
        for i, j in ch:
            if o[i]: q = o.copy(); q[i] -= 1; n = q[j]; q[j] += 1; x = ix[tuple(q)]; M[x, k] = -math.sqrt(o[i] * (n + 1)) * np.exp(-1j * th * n); M[k, x] = np.conj(M[x, k])
    e, W = eigh(M); return float(np.mean([np.abs(W @ (np.exp(-1j * e * t) * W.conj().T[:, s0]))**2 @ right for t in np.linspace(2.24, 2.56, 9)]))
g = [(d, cd(TH, 0., d)) for d in np.arange(-60, 21, 8.)]; print("chain, U=0, theta=pi/2, asymmetry against du:", [(d, round(x, 3)) for d, x in g])
i = min((k for k in range(len(g) - 1) if g[k][1] * g[k + 1][1] < 0), key=lambda k: abs(g[k][0] + 31)); du = brentq(lambda d: cd(TH, 0., d), g[i][0], g[i + 1][0], xtol=.1); out["du_Hz"] = du
out["chain"] = {f"theta/pi={th / math.pi:+.1f} U={u}": dict(effective=ce(th, u), driven=cd(th, u, du)) for th in (TH, -TH, math.pi) for u in (0., 1.9, 2.8)}
print("J0 %.0f Hz, J %.2f Hz (paper 10.6), du %.1f Hz" % (out["J0_Hz"], JH, du)); [print("  chain", k, {a: round(b, 3) for a, b in v.items()}) for k, v in out["chain"].items()]
# ---- T-junction: arm 1 below, arms 0 and 2 above; x bonds and the y bond each get their own three tones
S, S1 = R.Y(1), R.Y(1, N=1); a0, a1, a2 = (x[0] for x in S.arms); WIN = np.linspace(1.14, 1.46, 17); HX = {s: [eigh(hopmat(s.occ, b)) for b in ([(a1, 0), (0, a2)], [(0, a0)])] for s in (S, S1)}
def T(s, Ex, Ey, th, x, starts, dt=.02):                 # x: offsets of arms 0, 1, 2 and du (Hz)
    on = np.zeros(4); on[a0], on[a1], on[a2] = Ey + x[0], -Ex + x[1], Ex + x[2]; return driven(s.occ, [(HX[s][0], Ex, th, 2 * JH, x[3]), (HX[s][1], Ey, th, 2 * JH, x[3])], on, starts, tau * WIN, dt)
def eff(s, th, st, U=2.): e, W = eigh(s.H(th, U=U)); return np.mean([np.abs(W @ (np.exp(-1j * e * t)[:, None] * W.conj().T[:, st]))**2 for t in WIN], axis=0)
dn = lambda s, P: float(R.Dn(s, P.T)[0][0]); anti = lambda s, f: (dn(s, f(TH)) - dn(s, f(-TH))) / 2; al1 = [0, 1, 2, 3]; al2 = list(range(S.dim))
out["effective_A"] = anti(S, lambda th: eff(S, th, [S.start])); print("effective model, same time window: A = %+.3f" % out["effective_A"], flush=True); out["T"] = {}
e1, e2, e2a = eff(S1, 0., al1), eff(S, 0., al2), eff(S, TH, al2)
for nm, Ex, Ey in (("800/800", 800., 800.), ("800/650", 800., 650.), ("800/900", 800., 900.)):
    cost = lambda x: ((T(S1, Ex, Ey, 0., x, al1, .04) - e1)**2).sum() / 4 + ((T(S, Ex, Ey, 0., x, al2, .04) - e2)**2).sum() / 10    # boson walks only: the calibration never sees theta
    fits = [minimize(cost, x0, method="Nelder-Mead", options=dict(maxfev=400, xatol=.1, fatol=1e-6, initial_simplex=np.vstack([x0, x0 + 10 * np.eye(4)]))) for x0 in (np.array([0, 0, 0, du]), np.array([-28., 0, -28., du]), np.array([0, 0, 0, 0.]))]; b = min(fits, key=lambda r: r.fun)
    for lab, x in (("chain calibration only", np.array([0, 0, 0, du])), ("recalibrated on the junction", b.x)):
        r = dict(A=anti(S, lambda th: T(S, Ex, Ey, th, x, [S.start])), A_small_dt=anti(S, lambda th: T(S, Ex, Ey, th, x, [S.start], .005)), one_atom_A=anti(S1, lambda th: T(S1, Ex, Ey, th, x, [S1.start])), raw_Dn_boson=dn(S, T(S, Ex, Ey, 0., x, [S.start])), misfit=float(cost(x)), offsets_and_du_Hz=[round(float(v), 1) for v in x])
        out["T"][f"{nm}, {lab}"] = r; print(nm, lab, {k: (round(v, 3) if isinstance(v, float) else v) for k, v in r.items()}, flush=True)
json.dump(out, open("lab_recipe_drive.json", "w"), indent=1)
