"""Lattice reference for N hard-core anyons on a general star (blind test #2). Same discretisation, Hamiltonian, gauge and solver as
lattice_ref.py (whose structure/ground/one_particle are reused unchanged); only geometry() takes the arm lengths and angles as input.
Arm a: m_a = round(20 k L_a) steps of h_a = L_a / m_a; junction weight sum_a h_a / 2; hop phase exp(i alpha sum_others [arg(z_j - z_x)
- arg(z_i - z_x)]). Continuum limit as n5_grade.extrap: E0 + c2 h^2 + c3 h^3 on the three finest grids; systematic = largest shift
among h^2 (two finest), h^2 + h^4 (three finest), h^2 + h^3 (next three), h^2 + h^3 + h^4 (four finest).
Usage: python star_lattice.py run OUT GEO N k1,k2,... a1,a2,...      (GEO as in geos.py)
       python star_lattice.py verify                                (Y: reproduces lattice_ref.json N3 k=1, N4 k=1 and 1.25)
       python star_lattice.py extrap OUT"""
import os, sys, json, time, math, threading
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import numpy as np
import lattice_ref as LR

from geos import get as geo_of          # shapes and the lock on the blind shape

def geometry(k, L, PHI):
    m = [int(round(20 * k * La)) for La in L]; h = [La / ma for La, ma in zip(L, m)]
    z = [0j]; w = [sum(h) / 2]; edges = []; diag_extra = {}
    for a in range(len(L)):
        prev = 0
        for j in range(1, m[a]):
            z.append(j * h[a] * complex(math.cos(PHI[a]), math.sin(PHI[a]))); w.append(h[a]); s = len(z) - 1
            edges.append((prev, s, h[a])); prev = s
        diag_extra[prev] = diag_extra.get(prev, 0) + 1 / h[a]
    V = len(z); w = np.array(w); z = np.array(z); d = np.zeros(V)
    for i, j, he in edges: d[i] += 1 / he; d[j] += 1 / he
    for s, v in diag_extra.items(): d[s] += v
    d /= w
    heff = math.sqrt(sum(La * ha**2 for La, ha in zip(L, h)) / sum(L))
    return dict(k=k, m=m, h=h, heff=heff, V=V, z=z, w=w, diag=d, edges=[(i, j, 1 / he / math.sqrt(w[i] * w[j])) for i, j, he in edges])

def run(out, gname, N, ks, als):
    G0 = geo_of(gname); threading.Thread(target=LR.watchdog, daemon=True).start()
    res = json.load(open(out)) if os.path.exists(out) else {}
    for k in ks:
        G = geometry(k, G0["L"], G0["PHI"]); dim = math.comb(G["V"], N); key = f"{gname}_N{N}_k{k}"
        if all(f"{a}" in res.get(key, {}).get("E", {}) for a in als): print(key, "done"); continue
        print(f"{key}: m={G['m']} V={G['V']} dim={dim:,} free {LR.free_mb():.0f} MB", flush=True)
        t0 = time.time(); S = LR.structure(G, N); t1 = time.time(); e1 = LR.one_particle(G)
        rec = res.setdefault(key, dict(geo=gname, L=G0["L"], N=N, k=k, m=G["m"], h=G["h"], heff=G["heff"], V=G["V"], dim=dim, E={}))
        rec["free_fermion_sum"] = float(e1[:N].sum()); rec["seconds_build"] = round(t1 - t0)
        for a in als:
            if f"{a}" in rec["E"]: continue
            t = time.time(); rec["E"][f"{a}"] = LR.ground(S, a); json.dump(res, open(out, "w"), indent=1)
            print(f"   {key} alpha={a}: E={rec['E'][f'{a}']:.6f} ({time.time() - t:.0f}s)" + (f"  free-fermion sum {rec['free_fermion_sum']:.6f}" if a == 1.0 else ""), flush=True)
        del S
    json.dump(res, open(out, "w"), indent=1)

def fit(hs, Es, powers):
    A = np.vstack([np.asarray(hs)**p for p in powers]).T; return float(np.linalg.lstsq(A, np.asarray(Es), rcond=None)[0][0])

def extrap_one(recs, a):
    recs = sorted([r for r in recs if a in r["E"]], key=lambda r: -r["heff"]); h = [r["heff"] for r in recs]; E = [r["E"][a] for r in recs]
    main = fit(h[-3:], E[-3:], [0, 2, 3]); alts = dict(h2_two_finest=fit(h[-2:], E[-2:], [0, 2]), h2h4_three_finest=fit(h[-3:], E[-3:], [0, 2, 4]))
    if len(h) >= 4: alts["h2h3_next_three"] = fit(h[-4:-1], E[-4:-1], [0, 2, 3]); alts["h2h3h4_four_finest"] = fit(h[-4:], E[-4:], [0, 2, 3, 4])
    return dict(E=main, sys=max(abs(v - main) for v in alts.values()), alts=alts, ks=[r["k"] for r in recs], per_grid=E)

def extrap(out):
    res = json.load(open(out)); groups = {}
    for key, r in res.items():
        if key.startswith("_"): continue
        groups.setdefault((r["geo"], r["N"]), []).append(r)
    X = {}
    for (gname, N), recs in groups.items():
        als = sorted({a for r in recs for a in r["E"]}, key=float)
        X[f"{gname}_N{N}"] = {a: extrap_one(recs, a) for a in als}
        for a, v in X[f"{gname}_N{N}"].items(): print(f"{gname} N={N} alpha={a}: {v['E']:.5f} +- {v['sys']:.5f}  (grids {v['ks']})")
    res["_extrap"] = X; json.dump(res, open(out, "w"), indent=1); return X

def verify():
    old = json.load(open(os.path.join(HERE, "lattice_ref.json"))); out = "star_lattice_verify.json"
    if os.path.exists(out): os.remove(out)
    run(out, "Y", 3, [1.0], [0.0, 0.5, 1.0]); run(out, "Y", 4, [1.0, 1.25], [0.0, 0.25, 0.5, 0.75, 1.0])
    new = json.load(open(out)); rows = []
    for N, k in ((3, 1.0), (4, 1.0), (4, 1.25)):
        o, n = old[f"N{N}_k{k}"], new[f"Y_N{N}_k{k}"]
        for a, E in o["E"].items():
            if a in n["E"]: rows.append(dict(N=N, k=k, alpha=a, old=E, new=n["E"][a], diff=abs(E - n["E"][a])))
        rows.append(dict(N=N, k=k, alpha="dim/heff", old=[o["dim"], o["heff"]], new=[n["dim"], n["heff"]], diff=abs(o["heff"] - n["heff"]) + abs(o["dim"] - n["dim"])))
    mx = max(r["diff"] for r in rows); new["_verify"] = dict(rows=rows, max_diff=mx, PASS=mx < 1e-8); json.dump(new, open(out, "w"), indent=1)
    for r in rows: print(r)
    print("LATTICE VERIFY", "PASS" if mx < 1e-8 else "FAIL", f"(max diff {mx:.1e})")

if __name__ == "__main__":
    c = sys.argv[1]
    if c == "verify": verify()
    elif c == "run": run(sys.argv[2], sys.argv[3], int(sys.argv[4]), [float(x) for x in sys.argv[5].split(",")], [float(x) for x in sys.argv[6].split(",")])
    elif c == "extrap": extrap(sys.argv[2])
