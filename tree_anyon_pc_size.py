"""
Overnight atlas: level statistics of hard-core anyons on random quantum-wire TREES.

Physics question: on a tree no magnetic flux can break time reversal, but exchange
statistics can. Does the spacing ratio <r> go Poisson (fermions, alpha=1) /
GOE (hard-core bosons, alpha=0) / GUE (anyons, 0<alpha<1), and how does that depend
on the number of junctions J?

Model: lattice tight-binding on a random cubic tree with J degree-3 junctions
(J=0 is a plain chain = control), wires subdivided into random numbers of sites,
embedded in the plane without crossings. N hard-core particles. Exchange statistics
enters through the planar gauge: when particle i hops a->b, the amplitude picks up
exp(i*alpha*sum_j [arg(b - r_j) - arg(a - r_j)]), a flat gauge field on
configuration space whose exchange holonomy is exp(i*pi*alpha).

Built-in checks run before production; the script STOPS if any fails:
  (1) alpha=1 reproduces free-fermion Slater sums,
  (2) random magnetic (Peierls) phases on every wire change nothing on a tree,
  (3) on a chain (J=0) the spectrum is independent of alpha.

Usage:
  python tree_anyon_atlas.py --hours 12            # production run (resumable)
  python tree_anyon_atlas.py --summarize           # table of <r> +- SE per cell
  python tree_anyon_atlas.py --checks-only         # just run the checks
Outputs go to ./atlas_out/ (results.csv, one row per diagonalisation; eigs/*.npy).
"""
import os
os.environ.setdefault("OMP_NUM_THREADS", "1")
os.environ.setdefault("OPENBLAS_NUM_THREADS", "1")
os.environ.setdefault("MKL_NUM_THREADS", "1")
os.environ.setdefault("VECLIB_MAXIMUM_THREADS", "1")
os.environ.setdefault("NUMEXPR_NUM_THREADS", "1")
import argparse, csv, itertools, math, sys, time
from multiprocessing import Pool
import numpy as np

OUT = "atlas_out_pc"
W_DIS = 0.4  # on-site disorder width (breaks accidental branch symmetries, keeps time reversal)
POISSON, GOE, GUE = 0.3863, 0.5307, 0.5996

# ---------------- tree generation ----------------
def random_cubic_tree(J, rng):
    """Nodes 0..J-1 are degree-3 junctions, the rest are leaves. Returns edge list."""
    if J == 0:
        return 2, [(0, 1)]
    edges = []
    if J >= 2:  # random tree on the junctions via a Pruefer sequence
        seq = list(rng.integers(0, J, size=J - 2))
        deg = [1] * J
        for s in seq: deg[s] += 1
        for s in seq:
            leaf = min(i for i in range(J) if deg[i] == 1)
            edges.append((leaf, s)); deg[leaf] -= 1; deg[s] -= 1
        u, v = [i for i in range(J) if deg[i] == 1]
        edges.append((u, v))
    d = [0] * J
    for a, b in edges: d[a] += 1; d[b] += 1
    if any(x > 3 for x in d):
        return None
    n = J
    for j in range(J):
        for _ in range(3 - d[j]):
            edges.append((j, n)); n += 1
    return n, edges

def planar_layout(nnodes, edges, rng):
    """Radial layout with DFS-ordered leaves (no crossings); returns node xy."""
    adj = {i: [] for i in range(nnodes)}
    for a, b in edges: adj[a].append(b); adj[b].append(a)
    root = 0
    order, parent, depth = [], {root: None}, {root: 0}
    stack = [root]
    while stack:
        u = stack.pop(); order.append(u)
        kids = [w for w in adj[u] if w != parent[u]]
        rng.shuffle(kids)
        for w in kids:
            parent[w] = u; depth[w] = depth[u] + 1; stack.append(w)
    leaves = [u for u in order if len(adj[u]) == 1 and u != root] or [root]
    ang = {u: 2 * math.pi * k / len(leaves) for k, u in enumerate(leaves)}
    for u in reversed(order):
        if u not in ang:
            kids = [w for w in adj[u] if parent.get(w) == u]
            ang[u] = float(np.mean([ang[w] for w in kids])) if kids else 0.0
    xy = np.zeros((nnodes, 2))
    for u in order:
        r = depth[u] + (0.0 if u == root else rng.uniform(-0.2, 0.2))
        xy[u] = (r * math.cos(ang[u]), r * math.sin(ang[u]))
    return xy

def segments_cross(p1, p2, p3, p4):
    def orient(a, b, c):
        return np.sign((b[0]-a[0])*(c[1]-a[1]) - (b[1]-a[1])*(c[0]-a[0]))
    return (orient(p1, p2, p3) * orient(p1, p2, p4) < 0) and (orient(p3, p4, p1) * orient(p3, p4, p2) < 0)

def build_lattice_tree(J, V_target, rng, junction_t=True):
    """Subdivide each wire; returns site xy (V,2), hopping list [(a,b,t)], V."""
    for _ in range(200):
        tr = random_cubic_tree(J, rng)
        if tr is None: continue
        nnodes, edges = tr
        xy_nodes = planar_layout(nnodes, edges, rng)
        crossed = any(segments_cross(xy_nodes[a], xy_nodes[b], xy_nodes[c], xy_nodes[d])
                      for (a, b), (c, d) in itertools.combinations(edges, 2)
                      if len({a, b, c, d}) == 4)
        if crossed: continue
        nE = len(edges)
        interior = V_target - nnodes
        if interior < 2 * nE: return None
        extra = rng.multinomial(interior - 2 * nE, np.ones(nE) / nE) + 1
        sites = [tuple(p) for p in xy_nodes]
        hops = []
        deg = np.zeros(nnodes, int)
        for a, b in edges: deg[a] += 1; deg[b] += 1
        for (a, b), m in zip(edges, extra + 1):
            ids = [a]
            for k in range(1, m + 1):
                s = k / (m + 1)
                sites.append(tuple((1 - s) * xy_nodes[a] + s * xy_nodes[b])); ids.append(len(sites) - 1)
            ids.append(b)
            for u, w in zip(ids[:-1], ids[1:]):
                t = 1.0
                if junction_t:  # Kirchhoff-consistent coupling at junction sites, t_c = sqrt(2/d)
                    for x in (u, w):
                        if x < nnodes and deg[x] >= 3: t = math.sqrt(2.0 / deg[x])
                hops.append((u, w, t))
        xy = np.array(sites)
        onsite = rng.uniform(-W_DIS / 2, W_DIS / 2, size=len(sites))
        return xy, hops, len(sites), onsite
    return None

# ---------------- Hamiltonian ----------------
def anyon_hamiltonian(xy, hops, N, alpha, flux=None, Vnn=0.0, onsite=None):
    V = len(xy)
    basis = list(itertools.combinations(range(V), N))
    index = {c: i for i, c in enumerate(basis)}
    dim = len(basis)
    H = np.zeros((dim, dim), dtype=complex)
    nbr = {}
    for k, (a, b, t) in enumerate(hops):
        ph = 1.0 if flux is None else np.exp(1j * flux[k])
        nbr.setdefault(a, []).append((b, t * ph)); nbr.setdefault(b, []).append((a, t * np.conj(ph)))
    nnset = {(min(a, b), max(a, b)) for a, b, _ in hops}
    z = xy[:, 0] + 1j * xy[:, 1]
    for i, conf in enumerate(basis):
        occ = set(conf)
        if onsite is not None:
            H[i, i] += sum(onsite[c] for c in conf)
        if Vnn:
            H[i, i] += Vnn * sum(1 for p, q in itertools.combinations(conf, 2) if (min(p, q), max(p, q)) in nnset)
        for a in conf:
            others = [x for x in conf if x != a]
            for b, amp in nbr.get(a, []):
                if b in occ: continue
                dphi = 0.0
                for x in others:
                    d = np.angle((z[b] - z[x]) / (z[a] - z[x]))  # wrapped angle change, |d| < pi
                    dphi += d
                new = tuple(sorted(others + [b]))
                H[index[new], i] += -amp * np.exp(1j * alpha * dphi)
    return H

def r_stats(E, lo, hi):
    E = np.sort(E)
    n = len(E)
    w = E[int(lo * n): int(hi * n)]
    s = np.diff(w)
    if len(s) < 3: return float("nan"), 0
    r = np.minimum(s[1:], s[:-1]) / np.maximum(np.maximum(s[1:], s[:-1]), 1e-300)
    return float(np.mean(r)), len(r)

# ---------------- checks ----------------
def run_checks(verbose=True):
    rng = np.random.default_rng(12345)
    ok = True
    for J, V, N in [(1, 18, 3), (3, 26, 3), (2, 18, 4)]:
        lat = build_lattice_tree(J, V, rng)
        xy, hops, Vs, ons = lat
        # (1) fermion point vs Slater sums
        h1 = np.zeros((Vs, Vs))
        for a, b, t in hops: h1[a, b] = h1[b, a] = -t
        h1 += np.diag(ons)
        e1 = np.linalg.eigvalsh(h1)
        slater = np.sort([sum(c) for c in itertools.combinations(e1, N)])
        Ef = np.linalg.eigvalsh(anyon_hamiltonian(xy, hops, N, 1.0, onsite=ons))
        d1 = np.max(np.abs(Ef - slater))
        # (2) flux null at alpha=0.5
        flux = rng.uniform(-math.pi, math.pi, size=len(hops))
        Ea = np.linalg.eigvalsh(anyon_hamiltonian(xy, hops, N, 0.5, onsite=ons))
        Eb = np.linalg.eigvalsh(anyon_hamiltonian(xy, hops, N, 0.5, flux=flux, onsite=ons))
        d2 = np.max(np.abs(Ea - Eb))
        # (3b) statistics matters on a tree: alpha=0 vs alpha=0.5 differ
        E0 = np.linalg.eigvalsh(anyon_hamiltonian(xy, hops, N, 0.0, onsite=ons))
        d3b = np.max(np.abs(E0 - Ea))
        if verbose:
            print(f"  J={J} V={Vs} N={N}: |fermion-Slater|={d1:.1e}  |flux effect|={d2:.1e}  |stat effect|={d3b:.2e}")
        ok &= (d1 < 1e-8) and (d2 < 1e-8) and (d3b > 1e-3)
    # (3) chain: alpha-independent
    lat = build_lattice_tree(0, 14, rng)
    xy, hops, Vs, ons = lat
    E0 = np.linalg.eigvalsh(anyon_hamiltonian(xy, hops, 3, 0.0, onsite=ons))
    E5 = np.linalg.eigvalsh(anyon_hamiltonian(xy, hops, 3, 0.37, onsite=ons))
    d3 = np.max(np.abs(E0 - E5))
    if verbose: print(f"  chain V={Vs} N=3: |alpha effect|={d3:.1e} (must be ~0)")
    ok &= d3 < 1e-8
    return ok

# ---------------- production ----------------
CELLS = []
# v3: finite-size scaling of the fermion-side crossover (N=3, 2 junctions, no interaction)
for (Vmin, Vmax) in [(44, 46)]:   # extends the Mac size test (20-40 sites) to ~45 sites
    for alpha in [0.8, 0.9, 0.95, 0.98, 1.0]:
        CELLS.append((3, 2, alpha, 0.0, Vmin, Vmax))

def one_job(args):
    (N, J, alpha, Vnn, Vmin, Vmax), seed = args
    rng = np.random.default_rng(seed)
    lat = None
    for _try in range(50):
        lat = build_lattice_tree(J, int(rng.integers(Vmin, Vmax + 1)), rng)
        if lat is not None: break
    if lat is None:
        raise RuntimeError(f'cannot build tree J={J} V={Vmin}-{Vmax}')
    xy, hops, Vs, ons = lat
    t0 = time.time()
    E = np.linalg.eigvalsh(anyon_hamiltonian(xy, hops, N, alpha, Vnn=Vnn, onsite=ons))
    rb, nb = r_stats(E, 0.10, 0.45)
    rl, nl = r_stats(E, 0.0, 0.08)
    tag = f"N{N}_J{J}_a{alpha:.2f}_V{Vnn:.0f}_s{seed}"
    np.save(os.path.join(OUT, "eigs", tag + ".npy"), E.astype(np.float32))
    return dict(N=N, J=J, alpha=alpha, Vnn=Vnn, seed=seed, sites=Vs, dim=len(E),
                r_bulk=rb, n_bulk=nb, r_low=rl, n_low=nl, secs=round(time.time() - t0, 2))

def done_seeds():
    path = os.path.join(OUT, "results.csv")
    s = set()
    if os.path.exists(path):
        with open(path) as f:
            for row in csv.DictReader(f): s.add(int(row["seed"]))
    return s

def produce(hours, workers):
    os.makedirs(os.path.join(OUT, "eigs"), exist_ok=True)
    path = os.path.join(OUT, "results.csv")
    fields = ["N", "J", "alpha", "Vnn", "seed", "sites", "dim", "r_bulk", "n_bulk", "r_low", "n_low", "secs"]
    new = not os.path.exists(path)
    have = done_seeds()
    deadline = time.time() + hours * 3600
    # round-robin: each round adds one random tree to every cell, so ensembles stay balanced
    def jobs():
        # finite (Pool pre-reads its whole task iterator, so it must not be infinite)
        for rnd in range(3000):
            for ci, cell in enumerate(CELLS):
                seed = 1_000_000 * (rnd + 1) + ci
                if seed not in have: yield (cell, seed)
    with open(path, "a", newline="") as f, Pool(workers) as pool:
        w = csv.DictWriter(f, fieldnames=fields)
        if new: w.writeheader()
        count = 0
        for res in pool.imap_unordered(one_job, jobs(), chunksize=1):
            w.writerow(res); f.flush(); count += 1
            if count % 50 == 0:
                left = (deadline - time.time()) / 3600
                print(f"[{time.strftime('%H:%M:%S')}] {count} diagonalisations, {left:.2f} h left", flush=True)
            if time.time() > deadline:
                pool.terminate(); break
    print("done:", count, "new diagonalisations")

def summarize():
    import collections
    rows = list(csv.DictReader(open(os.path.join(OUT, "results.csv"))))
    g = collections.defaultdict(list); gl = collections.defaultdict(list)
    for r in rows:
        k = (int(r["N"]), int(r["J"]), float(r["Vnn"]), float(r["alpha"]))
        g[k].append(float(r["r_bulk"])); gl[k].append(float(r["r_low"]))
    print(f"reference <r>: Poisson {POISSON}  GOE {GOE}  GUE {GUE}")
    print(" N  J  V  alpha   n   r_bulk +- SE     r_low +- SE")
    for k in sorted(g):
        a = np.array(g[k]); b = np.array(gl[k])
        print(f"{k[0]:2d} {k[1]:2d} {k[2]:2.0f}  {k[3]:.2f}  {len(a):4d}  {a.mean():.4f} +- {a.std(ddof=1)/np.sqrt(len(a)) if len(a)>1 else 0:.4f}"
              f"   {np.nanmean(b):.4f} +- {np.nanstd(b, ddof=1)/np.sqrt(len(b)) if len(b)>1 else 0:.4f}")

if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--hours", type=float, default=12.0)
    ap.add_argument("--workers", type=int, default=2)  # ~9-10 GB RAM per worker at 45 sites  # ~1-1.5 GB RAM per worker; 12 is safe on 32 GB
    ap.add_argument("--summarize", action="store_true")
    ap.add_argument("--checks-only", action="store_true")
    a = ap.parse_args()
    if a.summarize:
        summarize(); sys.exit(0)
    print("Running correctness checks ...")
    if not run_checks():
        print("CHECKS FAILED - not starting production. Send this output back."); sys.exit(1)
    print("All checks passed.")
    if a.checks_only: sys.exit(0)
    print(f"{len(CELLS)} parameter cells, {a.workers} worker processes, {a.hours} h budget")
    produce(a.hours, a.workers)
    summarize()
