"""SIMULATION STUDY, part 4: exact U crossings, tilt and site disorder separately, tolerances, control comparisons. Uses lab_recipe_errors."""
import json, math, sys, io, contextlib
import numpy as np, lab_recipe_sim as R
src = open("lab_recipe_errors.py").read(); exec(compile(src[:src.rindex("main()")], "errors", "exec"))
o = {}; U = np.concatenate([np.linspace(0, 20, 401), np.geomspace(20.05, 2000, 400)])
for L, t, ec, mo in ((1, 3.9, -2., "full"), (2, 6.6, -2., "full"), (1, 1.3, 0., "paper"), (2, 4., 0., "paper")):
    A = np.array([R.signal(S4[L], np.array([t]), U=u, ec=ec, model=mo)[0][0] for u in U]); k = f"{mo} {3 * L + 1}"
    if mo == "full":
        h = R.signal(R.Y(L, hard=True), np.array([t]), ec=ec, model=mo)[0][0]; o[k] = dict(hardcore=float(h), **{f"U_above_which_A>={int(100 * f)}%": float(U[np.nonzero(A < f * h)[0].max() + 1]) for f in (0, .5, .9)})
    else: i = np.abs(A[:200]).argmax(); w = np.abs(A) >= .5 * abs(A[i]); j = [x for x in range(len(U)) if w[x]]; lo = i; hi = i; 
    if mo == "paper":
        while w[lo - 1]: lo -= 1
        while w[hi + 1]: hi += 1
        o[k] = dict(peak=float(A[i]), U_peak=float(U[i]), half_max_window=[float(U[lo]), float(U[hi])], A_at_U20=float(A[400]), A_times_U_large=float(A[-1] * U[-1]))
base = dict(E)
for name, c in CASES.items():
    r = {}; cl = run(c); r["clean"] = cl["n3"]
    for lab, ti, si in (("tilt only", 1, 0), ("site noise only", 0, 1)):
        E["tilt"], E["site"] = base["tilt"] * ti, base["site"] * si; x = run(c, {"disorder"}, n=600); r[lab] = {k: x[k] for k in ("A", "sd", "wrong_sign", "n3")}
        for s in (.1, .2, .3, .4, .5, .6, .7, .8, .9, 1, 1.25, 1.5, 1.75, 2, 2.5, 3, 4, 5, 6):
            x = run(c, {"disorder"}, s=s, n=300)
            if abs(x["A"]) < 3 * x["sd"]: r[lab]["limit_J"] = round(s * (base["tilt"] if ti else base["site"]), 3); break
    E.update(base)
    k = {}
    for e, sc in (("disorder", 1), ("timing", 1), ("U", 1), ("phase", 1), ("loss", 1), ("detection", 1), ("dephasing", 1)):
        for s in np.concatenate([np.arange(.1, 1, .1), np.arange(1, 6, .25), np.arange(6, 40, 1)]):
            x = run(c, {e}, s=float(s), n=300)
            if x["n3"] >= 4 * cl["n3"] or abs(x["A"]) < 3 * x["sd"] or x["A"] * cl["A"] <= 0: k[e] = round(float(s), 2); break
    r["kill_scale_fine"] = k; h = run(c, set(ERR), s=.25, n=300); r["all errors x 1/4"] = {q: h[q] for q in ("A", "sd", "wrong_sign", "kept", "n3", "n5")}; o[name + " errors"] = r
S = S4[1]; al = np.linspace(0, 1, 11); o["A(alpha) paper 4"] = [float(R.signal(S, np.array([1.3]), theta=math.pi * a, U=2., model="paper")[0][0]) for a in al]
o["sign flips with U, paper 4"] = [float(R.signal(S, np.array([1.3]), U=u, model="paper")[0][0]) for u in (2., -2.)]
json.dump(o, open("lab_recipe_extra.json", "w"), indent=1); print(json.dumps(o, indent=1))
