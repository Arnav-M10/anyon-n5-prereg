"""Grade a two-network ensemble (star_pinn eval) against the lattice reference (star_lattice extrap) and exact free fermions at alpha = 1.
Usage: python star_grade.py EVAL.json LATTICE.json GEO N THRESHOLD_PERCENT OUT.json"""
import json, sys
import star_pinn as S
ev, lat, gname, N, thr, out = sys.argv[1], sys.argv[2], sys.argv[3], int(sys.argv[4]), float(sys.argv[5]), sys.argv[6]
geo = S.geo_of(gname); E = json.load(open(ev))["summary"]; X = json.load(open(lat))["_extrap"][f"{gname}_N{N}"]; ex = S.exact_fermion_E(geo, N)
rows, viol = [], []
for a in ("0.0", "0.25", "0.5", "0.75", "1.0"):
    ref = ex if a == "1.0" else X[a]["E"]; sysm = 0.0 if a == "1.0" else X[a]["sys"]; r = E[a]
    row = dict(alpha=float(a), ref=ref, ref_sys_pct=100 * sysm / ref, chosen=r["chosen"], E=r["E"], sigma_pct=r["sigma_pct"], err_pct=100 * (r["E"] / ref - 1),
               ok=abs(r["E"] / ref - 1) * 100 <= thr, sigma_ok=r["sigma_pct"] <= 0.05, hffd=r["hffd"], flag=r["flag"], nets={})
    for l, d in r["nets"].items():
        row["nets"][l] = 100 * (d["E_rep"] / ref - 1); z = (ref - d["E_rep"]) / d["E_rep_err"]
        if z > 3: viol.append(dict(alpha=float(a), net=l, sigma_below=z, sigma_below_incl_sys=(ref - d["E_rep"]) / (d["E_rep_err"]**2 + sysm**2)**.5))
    rows.append(row)
    print(f"alpha {a}: ref {ref:.5f} (sys {row['ref_sys_pct']:.3f}%)  " + "  ".join(f"{l} {v:+.3f}%" for l, v in row["nets"].items())
          + f"  ensemble {row['err_pct']:+.3f}% ({r['chosen']}, sigma {r['sigma_pct']:.3f}%)  HF-FD {r['hffd']:.3f}{' FLAG' if r['flag'] else ''}  {'ok' if row['ok'] else 'OVER'}")
res = dict(geo=geo, N=N, threshold_pct=thr, exact_alpha1=ex, lattice_alpha1=X["1.0"]["E"], rows=rows, max_abs_err_pct=max(abs(r["err_pct"]) for r in rows),
           safety_violations=viol, verdict="PASS" if all(r["ok"] and r["sigma_ok"] for r in rows) else "FAIL")
json.dump(res, open(out, "w"), indent=1)
print(f"lattice at alpha = 1 vs exact: {100 * (X['1.0']['E'] / ex - 1):+.4f}%")
if viol: print("SAFETY: network more than 3 sigma below the reference:", viol)
print(f"max |error| {res['max_abs_err_pct']:.3f}%  threshold {thr}%  -> {res['verdict']}")
sys.exit(8 if viol else 0)
