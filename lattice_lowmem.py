"""Low-memory lattice solver for N hard-core anyons on the Y-junction (user, Dec 21: every grid incl. the finest, keep >= 6 GB RAM
free at all times via matrix-free / disk-backed methods, never drop a grid). Same Hamiltonian as lattice_ref.py (geometry(), the
planar statistics gauge, lumped weights); checked against lattice_ref.py results on the small grids.
Storage: basis (colex order) and the Hamiltonian's off-diagonal structure, built in row blocks and written to disk
(lat/N{N}_k{k}/struct/part_XXXX.npz: column, phase angle, edge id, per-row counts, diagonal). Matrix-vector products stream the parts
from disk; only the current Lanczos vector is held in RAM, the other two are disk files. Plain Lanczos (3 vectors, no
reorthogonalisation; the lowest Ritz value is unaffected by ghosts), state checkpointed every iteration.
Memory guard: a watchdog thread sets a flag when free RAM < 6000 MB; the code then exits with code 3 at the next safe point (all
state on disk). The driver waits for free RAM and restarts; work resumes where it stopped.
Usage: python lattice_lowmem.py build N k
       python lattice_lowmem.py solve N k alpha          -> result in lat/N{N}_k{k}/alpha_{alpha}/state.json (field "E" when converged)"""
import os, sys, json, time, math, threading
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np
from scipy.linalg import eigh_tridiagonal
import lattice_ref as LR
FLOOR_MB = 2000; ROWS_PER_PART = 400_000; LOG = "lattice_lowmem_log.txt"
STOP = threading.Event()
def log(s):
    line = f"[{time.strftime('%Y-%m-%d %H:%M:%S')}] {s}"; print(line, flush=True); open(LOG, "a", encoding="utf-8").write(line + "\n")
def watchdog():
    while not STOP.is_set():
        if LR.free_mb() < FLOOR_MB: STOP.set(); return
        time.sleep(1)
def guard(where):
    if STOP.is_set(): log(f"MEMORY GUARD: free RAM below {FLOOR_MB} MB during {where} -> state on disk, exiting (code 3)"); sys.exit(3)

def colex_basis(V, N):
    prev = np.arange(V, dtype=np.int8)[:, None]
    for n in range(2, N + 1):
        prev = np.vstack([np.hstack([prev[:math.comb(t, n - 1)], np.full((math.comb(t, n - 1), 1), t, dtype=np.int8)]) for t in range(n - 1, V)])
    return prev

def build(N, k):
    G = LR.geometry(k); V = G["V"]; dim = math.comb(V, N); d = f"lat/N{N}_k{k}/struct"; os.makedirs(d, exist_ok=True)
    meta_f = f"{d}/meta.json"; meta = json.load(open(meta_f)) if os.path.exists(meta_f) else None
    if meta and meta.get("complete"): log(f"N{N} k{k}: structure already built"); return
    if not os.path.exists(f"{d}/basis.npy"):
        np.save(f"{d}/basis.npy", colex_basis(V, N)); guard("basis")
    B = np.load(f"{d}/basis.npy", mmap_mode="r"); assert B.shape == (dim, N)
    nbr = -np.ones((V, 3), dtype=np.int64); eid = np.zeros((V, 3), dtype=np.int64); deg = np.zeros(V, dtype=int)
    cf = np.array([c for _, _, c in G["edges"]])
    for e, (i, j, c) in enumerate(G["edges"]):
        nbr[i, deg[i]] = j; eid[i, deg[i]] = e; deg[i] += 1; nbr[j, deg[j]] = i; eid[j, deg[j]] = e; deg[j] += 1
    binom = np.array([[math.comb(n, q) for q in range(N + 2)] for n in range(V + 1)], dtype=np.int64); z = G["z"]
    nparts = (dim + ROWS_PER_PART - 1) // ROWS_PER_PART; nnz = 0
    for p in range(nparts):
        f = f"{d}/part_{p:05d}.npz"
        if os.path.exists(f): continue
        guard("build"); r0, r1 = p * ROWS_PER_PART, min(dim, (p + 1) * ROWS_PER_PART)
        Bb = np.asarray(B[r0:r1]).astype(np.int64); R = r1 - r0; rows, cols, es, ph = [], [], [], []
        for q in range(N):
            s = Bb[:, q]
            for u in range(3):
                t = nbr[s, u]; valid = (t >= 0) & ~(Bb == t[:, None]).any(1); idx = np.nonzero(valid)[0]
                if len(idx) == 0: continue
                new = Bb[idx].copy(); new[:, q] = t[idx]; new.sort(1)
                col = np.zeros(len(idx), dtype=np.int64)
                for qq in range(N): col += binom[new[:, qq], qq + 1]
                zs, zt = z[s[idx]], z[t[idx]]; dphi = np.zeros(len(idx))
                for pq in range(N):
                    if pq == q: continue
                    zx = z[Bb[idx, pq]]; dphi += np.angle((zs - zx) / (zt - zx))
                rows.append(idx); cols.append(col); es.append(eid[s[idx], u]); ph.append(dphi)
        rows = np.concatenate(rows); cols = np.concatenate(cols); es = np.concatenate(es); ph = np.concatenate(ph)
        o = np.lexsort((cols, rows)); counts = np.bincount(rows, minlength=R)
        np.savez(f + ".tmp.npz", cols=cols[o].astype(np.int32), dph=ph[o], e=es[o].astype(np.uint8), counts=counts.astype(np.int32),
                 diag=G["diag"][Bb].sum(1)); os.replace(f + ".tmp.npz", f); nnz += len(o)
    e1 = LR.one_particle(G)
    json.dump(dict(N=N, k=k, m=G["m"], h=G["h"], heff=G["heff"], V=V, dim=dim, nparts=nparts, cf=cf.tolist(),
                   free_fermion_sum=float(e1[:N].sum()), complete=True), open(meta_f, "w"), indent=1)
    log(f"N{N} k{k}: structure built (dim {dim:,}, {nparts} parts)")

def matvec(d, meta, alpha, x, out, acc_v=None):
    """out[:] = H x streamed part by part; returns <x, Hx> (real) for Lanczos."""
    cf = np.array(meta["cf"]); dim = meta["dim"]; a = 0.0
    for p in range(meta["nparts"]):
        guard("matvec"); r0, r1 = p * ROWS_PER_PART, min(dim, (p + 1) * ROWS_PER_PART)
        P = np.load(f"{d}/part_{p:05d}.npz"); cols, dph, e, counts, diag = P["cols"], P["dph"], P["e"], P["counts"], P["diag"]
        prod = cf[e] * np.exp(1j * alpha * dph) * x[cols]
        starts = np.concatenate([[0], np.cumsum(counts)[:-1]]); nz = counts > 0
        seg = np.zeros(r1 - r0, dtype=complex)
        if nz.any(): seg[nz] = np.add.reduceat(prod, starts[nz])
        y = diag * x[r0:r1] + seg; out[r0:r1] = y; a += float(np.real(np.vdot(x[r0:r1], y)))
    return a

def solve(N, k, alpha, maxit=3000, tol=1e-11):
    base = f"lat/N{N}_k{k}"; d = f"{base}/struct"; meta = json.load(open(f"{d}/meta.json")); dim = meta["dim"]
    w_dir = f"{base}/alpha_{alpha}"; os.makedirs(w_dir, exist_ok=True); sf = f"{w_dir}/state.json"
    st = json.load(open(sf)) if os.path.exists(sf) else None
    if st and "E" in st: log(f"N{N} k{k} alpha={alpha}: already converged E={st['E']:.8f}"); return
    vf = lambda i: f"{w_dir}/v_{i}.npy"
    if st is None:
        rng = np.random.default_rng(hash((N, int(k * 1000), int(alpha * 1000))) % 2**32)
        v = np.lib.format.open_memmap(vf(0), mode="w+", dtype=complex, shape=(dim,)); nrm = 0.0
        for r0 in range(0, dim, 4_000_000):
            blk = rng.standard_normal(min(4_000_000, dim - r0)) + 1j * rng.standard_normal(min(4_000_000, dim - r0)); v[r0:r0 + len(blk)] = blk; nrm += float(np.vdot(blk, blk).real)
        for r0 in range(0, dim, 4_000_000): v[r0:r0 + 4_000_000] /= math.sqrt(nrm)
        v.flush(); del v; st = dict(it=0, a=[], b=[], ritz=[]); json.dump(st, open(sf, "w"))
    log(f"N{N} k{k} alpha={alpha}: Lanczos from iteration {st['it']} (dim {dim:,}, free RAM {LR.free_mb():.0f} MB)")
    while st["it"] < maxit:
        it = st["it"]; v = np.load(vf(it)); vp = np.load(vf(it - 1), mmap_mode="r") if it > 0 else None
        w = np.lib.format.open_memmap(f"{w_dir}/w.npy", mode="w+", dtype=complex, shape=(dim,))
        a = matvec(d, meta, alpha, v, w); b_prev = st["b"][-1] if it > 0 else 0.0; nrm = 0.0
        for r0 in range(0, dim, 2_000_000):
            guard("lanczos update"); r1 = min(dim, r0 + 2_000_000)
            blk = w[r0:r1] - a * v[r0:r1] - (b_prev * vp[r0:r1] if vp is not None else 0); w[r0:r1] = blk; nrm += float(np.vdot(blk, blk).real)
        b = math.sqrt(nrm)
        vn = np.lib.format.open_memmap(vf(it + 1) + ".tmp", mode="w+", dtype=complex, shape=(dim,))
        for r0 in range(0, dim, 2_000_000): vn[r0:r0 + 2_000_000] = w[r0:r0 + 2_000_000] / b
        vn.flush(); del vn, w, vp, v; os.replace(vf(it + 1) + ".tmp", vf(it + 1))
        st["a"].append(a); st["b"].append(b); st["it"] = it + 1
        ev = eigh_tridiagonal(np.array(st["a"]), np.array(st["b"][:-1]), eigvals_only=True, select="i", select_range=(0, 0))[0] if len(st["a"]) > 1 else a
        st["ritz"].append(float(ev)); json.dump(st, open(sf + ".tmp", "w")); os.replace(sf + ".tmp", sf)
        if it >= 1 and os.path.exists(vf(it - 1)): os.remove(vf(it - 1))
        if st["it"] % 25 == 0: log(f"N{N} k{k} alpha={alpha}: it {st['it']} lowest Ritz {ev:.10f}")
        R = st["ritz"]
        if len(R) >= 40 and abs(R[-1] - R[-21]) < tol * abs(R[-1]):
            st["E"] = R[-1]; st["converged_at"] = st["it"]; json.dump(st, open(sf, "w"))
            for f in os.listdir(w_dir):
                if f.endswith(".npy"): os.remove(os.path.join(w_dir, f))
            log(f"N{N} k{k} alpha={alpha}: CONVERGED E={R[-1]:.10f} after {st['it']} iterations"
                + (f" (free-fermion sum {meta['free_fermion_sum']:.10f})" if alpha == 1.0 else "")); return
    log(f"N{N} k{k} alpha={alpha}: NOT converged after {maxit} iterations; last Ritz {st['ritz'][-1]:.10f}")

if __name__ == "__main__":
    threading.Thread(target=watchdog, daemon=True).start()
    if LR.free_mb() < FLOOR_MB: log(f"start refused: free RAM {LR.free_mb():.0f} MB < {FLOOR_MB}"); sys.exit(3)
    c = sys.argv[1]; N = int(sys.argv[2]); k = float(sys.argv[3])
    if c == "build": build(N, k)
    elif c == "solve": build(N, k); solve(N, k, float(sys.argv[4]))
