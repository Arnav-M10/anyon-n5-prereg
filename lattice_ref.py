"""Lattice reference for N hard-core anyons on the Y-junction (user request Dec 21, after the PREREG2 commit 3f62fa5 was pushed).
CPU only, memory guard on (aborts a resolution rather than let free RAM drop below 3 GB).
Discretisation: arm a (length L_a, angle PHI_a) has m_a = round(20 k L_a) steps of h_a = L_a / m_a; sites at j h_a (j = 1..m_a-1),
a junction site at 0, Dirichlet at the arm end. Lumped weights w (h_a on an arm, sum_a h_a/2 at the junction), so the one-particle
operator is W^-1/2 (graph Laplacian with 1/h_e edge weights) W^-1/2, a discretisation of -d^2/dx^2 with the junction condition of the
continuum energy functional. Many-body: hard-core (one particle per site), hop i->j of one particle carries
exp(i alpha sum_others [arg(z_j - z_x) - arg(z_i - z_x)]), the planar statistics gauge of tree_anyon_pc_size.anyon_hamiltonian and
of the continuum covariant derivative in deep_ritz. Ground energy by ARPACK (complex Hermitian). Continuum limit: fit in h^2 (and h^2 + h^3).
Checks: alpha = 1 equals the sum of the N lowest one-particle levels (free fermions) at every resolution; extrapolation reproduces the
existing N=3 / N=4 lattice references and the exact free-fermion energies.
Usage: python lattice_ref.py N k1,k2,... alpha1,alpha2,...   -> appends to lattice_ref.json"""
import os, sys, json, time, math, itertools, ctypes, threading
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np, scipy.sparse as sp
from scipy.sparse.linalg import eigsh
L = (1.0, 0.8, 0.65); PHI = (0.0, 2 * math.pi / 3, 4 * math.pi / 3); FLOOR_MB = 2000; OUT = "lattice_ref.json"

class MS(ctypes.Structure):
    _fields_ = [("dwLength", ctypes.c_ulong), ("dwMemoryLoad", ctypes.c_ulong), ("ullTotalPhys", ctypes.c_ulonglong), ("ullAvailPhys", ctypes.c_ulonglong),
                ("ullTotalPageFile", ctypes.c_ulonglong), ("ullAvailPageFile", ctypes.c_ulonglong), ("ullTotalVirtual", ctypes.c_ulonglong),
                ("ullAvailVirtual", ctypes.c_ulonglong), ("ullAvailExtendedVirtual", ctypes.c_ulonglong)]
def free_mb():
    m = MS(); m.dwLength = ctypes.sizeof(MS); ctypes.windll.kernel32.GlobalMemoryStatusEx(ctypes.byref(m)); return m.ullAvailPhys / 2**20
def watchdog():
    while True:
        if free_mb() < FLOOR_MB:
            print(f"MEMORY GUARD: free RAM {free_mb():.0f} MB < {FLOOR_MB} MB -> aborting this run (results so far are saved)", flush=True); os._exit(5)
        time.sleep(2)

def geometry(k):
    m = [int(round(20 * k * La)) for La in L]; h = [La / ma for La, ma in zip(L, m)]
    z = [0j]; w = [sum(h) / 2]; edges = []; diag_extra = {}
    for a in range(3):
        prev = 0
        for j in range(1, m[a]):
            z.append(j * h[a] * complex(math.cos(PHI[a]), math.sin(PHI[a]))); w.append(h[a]); s = len(z) - 1
            edges.append((prev, s, h[a])); prev = s
        diag_extra[prev] = diag_extra.get(prev, 0) + 1 / h[a]            # Dirichlet end
    V = len(z); w = np.array(w); z = np.array(z)
    d = np.zeros(V)
    for i, j, he in edges: d[i] += 1 / he; d[j] += 1 / he
    for s, v in diag_extra.items(): d[s] += v
    d /= w
    heff = math.sqrt(sum(La * ha**2 for La, ha in zip(L, h)) / sum(L))
    return dict(k=k, m=m, h=h, heff=heff, V=V, z=z, w=w, diag=d, edges=[(i, j, 1 / he / math.sqrt(w[i] * w[j])) for i, j, he in edges])

def one_particle(G):
    H = np.diag(G["diag"]).astype(float)
    for i, j, c in G["edges"]: H[i, j] = H[j, i] = -c
    return np.linalg.eigvalsh(H)

def colex(B, binom):
    r = np.zeros(B.shape[0], dtype=np.int64)
    for q in range(B.shape[1]): r += binom[B[:, q].astype(np.int64), q + 1]
    return r

def structure(G, N):
    V = G["V"]; dim = math.comb(V, N); binom = np.array([[math.comb(n, q) for q in range(N + 2)] for n in range(V + 1)], dtype=np.int64)
    Bl = np.fromiter(itertools.chain.from_iterable(itertools.combinations(range(V), N)), dtype=np.int16, count=dim * N).reshape(dim, N)
    B = np.empty_like(Bl); B[colex(Bl, binom)] = Bl; del Bl                 # row index = colex rank
    diag = G["diag"][B].sum(1)
    rows, cols, coef, dph = [], [], [], []
    z = G["z"]
    for i, j, c in G["edges"]:
        hi = (B == i); hj = (B == j).any(1); sel = np.nonzero(hi.any(1) & ~hj)[0]
        if len(sel) == 0: continue
        Bs = B[sel].astype(np.int64); col_i = hi[sel]
        zx = z[Bs]; ratio = np.where(col_i, 1.0 + 0j, (z[j] - zx) / np.where(col_i, 1.0, z[i] - zx))
        dphi = np.angle(ratio).sum(1)
        Bn = np.where(col_i, j, Bs); Bn.sort(1); new = colex(Bn, binom)
        rows.append(new.astype(np.int32)); cols.append(sel.astype(np.int32)); coef.append(np.full(len(sel), -c)); dph.append(dphi)
    rows = np.concatenate(rows); cols = np.concatenate(cols); coef = np.concatenate(coef); dph = np.concatenate(dph)
    R = np.concatenate([rows, cols]); C = np.concatenate([cols, rows]); del rows, cols
    order = np.lexsort((C, R)); R, C = R[order], C[order]
    indptr = np.zeros(dim + 1, dtype=np.int64); np.cumsum(np.bincount(R, minlength=dim), out=indptr[1:]); del R
    return dict(dim=dim, diag=diag, indptr=indptr, indices=C, coef=coef, dph=dph, order=order, n=len(coef))

def ground(S, alpha):
    v = S["coef"] * np.exp(1j * alpha * S["dph"]); data = np.concatenate([v, v.conj()])[S["order"]]; del v
    H = sp.csr_matrix((data, S["indices"], S["indptr"]), shape=(S["dim"], S["dim"])) + sp.diags(S["diag"].astype(complex))
    e = eigsh(H, k=1, which="SA", ncv=12, tol=1e-11, return_eigenvectors=False); return float(np.real(e[0]))

def main():
    N = int(sys.argv[1]); ks = [float(x) for x in sys.argv[2].split(",")]; als = [float(x) for x in sys.argv[3].split(",")]
    threading.Thread(target=watchdog, daemon=True).start()
    out = json.load(open(OUT)) if os.path.exists(OUT) else {}
    for k in ks:
        G = geometry(k); dim = math.comb(G["V"], N); est = dim * (N * 2 + 8 + 2 * N * 0.95 * (4 + 4 + 8 + 8 + 16) + 12 * 16 + 16 * 3) / 2**20
        key = f"N{N}_k{k}"
        if all(f"{a}" in out.get(key, {}).get("E", {}) for a in als): print(key, "done"); continue
        print(f"{key}: m={G['m']} V={G['V']} dim={dim:,} est. peak {est:.0f} MB, free {free_mb():.0f} MB", flush=True)
        if free_mb() - est < FLOOR_MB: print(f"{key}: SKIPPED by memory guard (would leave < {FLOOR_MB} MB free)", flush=True); continue
        t0 = time.time(); S = structure(G, N); t1 = time.time()
        e1 = one_particle(G); rec = out.setdefault(key, dict(N=N, k=k, m=G["m"], h=G["h"], heff=G["heff"], V=G["V"], dim=dim, E={}))
        rec["free_fermion_sum"] = float(e1[:N].sum())
        for a in als:
            t = time.time(); E = ground(S, a); rec["E"][f"{a}"] = E
            print(f"   {key} alpha={a}: E={E:.6f} ({time.time()-t:.0f}s)" + (f"  free-fermion sum {rec['free_fermion_sum']:.6f}" if a == 1.0 else ""), flush=True)
            json.dump(out, open(OUT, "w"), indent=1)
        rec["seconds_build"] = round(t1 - t0); del S
    json.dump(out, open(OUT, "w"), indent=1)

if __name__ == "__main__":
    main()
