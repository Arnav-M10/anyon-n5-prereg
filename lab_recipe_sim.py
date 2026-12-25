"""SIMULATION STUDY for LAB_RECIPE.md: two bosonic atoms on the 4- and 7-site Y with a density-dependent phase and finite U.
Units: hopping J = 1, time in tau = hbar/J (15.0 ms in Kwan et al., arXiv 2306.01737). theta = pi*alpha.
Sites: 0 = junction c, then arm 0 (start arm), arm 1, arm 2 (mirror pair). Linear order arm 1 (outer->inner) < c < arm 0 < arm 2.
Model "paper": H = -J sum_(i->j uphill in the order) b_j^+ exp(-i theta n_j) b_i + h.c. + U/2 sum n(n-1) + eps_c n_c. The phase of Eq. (1)
  of the paper: it needs an occupied TARGET site. A square-lattice T-junction with |tilt| = E on every bond gives this with global 3-tone drive.
Model "full": the anyon-Hubbard model on the Y, H = -J sum a_i^+ a_j with a_j = b_j exp(i theta sum_(k after j) n_k) (the paper's Eq. 6).
  Bond c - arm 2 then also carries a phase that depends on the atoms on arm 0. In the hard-core limit it is the project's Y-anyon model."""
import os, sys, math, json, itertools
for v in ("OMP_NUM_THREADS", "OPENBLAS_NUM_THREADS", "MKL_NUM_THREADS"): os.environ.setdefault(v, "2")
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np

class Y:
    def __init__(s, L, hard=False, N=2):
        s.L, s.V, s.N, s.hard = L, 3 * L + 1, N, hard
        s.arms = [[1 + k * L + r for r in range(L)] for k in range(3)]
        s.edges = [e for a in s.arms for e in [(0, a[0])] + [(a[r], a[r + 1]) for r in range(L - 1)]]
        order = s.arms[1][::-1] + [0] + s.arms[0] + s.arms[2]; s.pos = {x: i for i, x in enumerate(order)}
        it = itertools.combinations(range(s.V), N) if hard else itertools.combinations_with_replacement(range(s.V), N)
        s.occ = np.array([[c.count(x) for x in range(s.V)] for c in it]); s.idx = {tuple(o): i for i, o in enumerate(s.occ)}; s.dim = len(s.occ)
        s.dn = s.occ[:, s.arms[1]].sum(1) - s.occ[:, s.arms[2]].sum(1); s.dbl = (s.occ > 1).any(1)
        o = np.zeros(s.V, int); st = ([0, s.arms[0][0]] if L == 1 else s.arms[0][-2:]) if N == 2 else [s.arms[0][-1]]
        for x in st: o[x] += 1
        s.start = s.idx[tuple(o)]
    def H(s, theta, U=0.0, ec=0.0, model="paper", eps=None, phi=None, J=None, extra=()):
        """eps: site energies; phi: plain Peierls phase per edge; J: hopping per edge; extra: (i, j, J', phase) loop-closing hops."""
        M = np.zeros((s.dim, s.dim), complex); E = np.zeros(s.V) if eps is None else np.array(eps, float); E[0] += ec
        M[np.diag_indices(s.dim)] = s.occ @ E + U / 2 * (s.occ * (s.occ - 1)).sum(1)
        ed = [(i, j, 1.0 if J is None else J[k], 0.0 if phi is None else phi[k]) for k, (i, j) in enumerate(s.edges)] + list(extra)
        for i, j, t, p in ed:
            if s.pos[i] > s.pos[j]: i, j, p = j, i, -p                       # i before j: "tunnelling right / uphill"
            for a, o in enumerate(s.occ):
                if not o[i]: continue
                r = o.copy(); r[i] -= 1; amp = math.sqrt(o[i] * (r[j] + 1)); n = r[j]           # atoms already on the target
                if model == "full": n = n + sum(r[k] for k in range(s.V) if s.pos[i] < s.pos[k] < s.pos[j])
                r[j] += 1; b = s.idx.get(tuple(r))
                if b is None: continue
                M[b, a] += -t * amp * np.exp(1j * (p - theta * n)); M[a, b] = np.conj(M[b, a])
        return M
    def P(s, H, ts):
        e, V = np.linalg.eigh(H); c = V.conj().T[:, s.start]; return np.abs((V[None] * (np.exp(-1j * np.outer(ts, e)) * c)[:, None]).sum(-1))**2

def Dn(S, P, parity=True):
    """mean and per-shot variance of Dn, and the kept fraction. parity=True: doublons image as empty sites, those runs are discarded."""
    w = P * (~S.dbl) if parity else P; k = w.sum(-1); m = w @ S.dn / k; return m, w @ S.dn**2 / k - m**2, k
def signal(S, ts, theta=math.pi / 2, parity=True, **kw):
    a, b = (Dn(S, S.P(S.H(x, **kw), ts), parity) for x in (theta, -theta)); A = (a[0] - b[0]) / 2; k = 2 / (1 / a[2] + 1 / b[2])
    with np.errstate(all="ignore"): n = (a[1] / a[2] + b[1] / b[2]) / 4 / A**2                # runs per setting for 1 sigma
    return A, n, k

def verify():
    import quench_y as Q
    ts = np.linspace(0, 12, 121); out = {}
    for L in (1, 2):
        S, q = Y(L, hard=True), Q.system(L, 2); Q.TS = ts; r = []
        for al in (0.25, 0.5, 0.75):
            for ec in (-2.0, 1.0):
                m = Q.evolve_probs(Q.ham(q, al, ec), q["psi0"]) @ q["dn"]; d = [Dn(S, S.P(S.H(sg * math.pi * al, ec=ec, model="full"), ts))[0] for sg in (1, -1)]
                r.append(min(np.abs(m - x).max() for x in d))
        big = Y(L); A1 = signal(big, ts, U=1e5, ec=-2.0, model="full")[0]; A2 = signal(S, ts, ec=-2.0, model="full")[0]
        p0 = np.abs(signal(S, ts, ec=-2.0, model="paper")[0]).max()
        out[L] = dict(vs_project_hardcore=float(max(r)), U1e5_vs_hardcore=float(np.abs(A1 - A2).max()), paper_model_hardcore_maxA=float(p0))
    # chain check: the paper's Fig. 5 (two atoms, U = 1.9 J, theta = +-pi/2, t = 2.4): theta < 0 -> transport to the right
    V = 21; c = V // 2; occ = list(itertools.combinations_with_replacement(range(V), 2)); ix = {o: i for i, o in enumerate(occ)}
    def chain(th, U, t):
        M = np.zeros((len(occ),) * 2, complex)
        for a, o in enumerate(occ):
            if o[0] == o[1]: M[a, a] = U
            for i in set(o):
                if i + 1 < V:
                    r = list(o); r.remove(i); n = r.count(i + 1); b = ix[tuple(sorted(r + [i + 1]))]; M[b, a] = -math.sqrt(o.count(i) * (n + 1)) * np.exp(-1j * th * n); M[a, b] = np.conj(M[b, a])
        e, W = np.linalg.eigh(M); p = np.abs(W @ (np.exp(-1j * e * t) * W.conj().T[:, ix[(c, c + 1)]]))**2
        return sum(p[a] * sum(1 if x > c else -1 for x in o) for a, o in enumerate(occ)), p[ix[(c + 1, c + 2)]], p[ix[(c - 1, c)]]
    out["chain"] = {f"theta/pi={th / math.pi:+.1f} U={U}": round(float(chain(th, U, 2.4)[0]), 4) for th in (0, math.pi / 2, -math.pi / 2, math.pi) for U in (0, 1.9)}
    out["chain_Pright_t0.7"] = {f"{x:.1f}": round(float(chain(x * math.pi, 0, 0.7)[1]), 4) for x in (0, 0.5, 1)}
    return out

if __name__ == "__main__" and sys.argv[1] == "scan":
    print(json.dumps(verify(), indent=1)); ts = np.linspace(0, 12, 241)
    for L in (1, 2):
        S = Y(L)
        for tm in (4.0, 12.0):
            for ec in (0.0, -2.0, 2.0):
                for model in ("paper", "full"):
                    row = []
                    for U in (-6, -3, 0, 1, 2, 3, 4, 6, 10, 20, 50, 200, 1000):
                        A, n, k = signal(S, ts, U=float(U), ec=ec, model=model); n = np.where((ts > 0) & (ts <= tm), n, np.inf); i = int(np.nanargmin(n)); row.append(f"{U}:{A[i]:+.2f}@{ts[i]:.1f}({9 * n[i]:.0f})" if abs(A[i]) > 1e-9 else f"{U}:0")
                    print(f"{3 * L + 1}-site t<={tm:.0f} eps={ec:+.0f} {model:5s}", " ".join(row))
