"""PREREG6 backend selection by the rule in IBM6_LOG.md. Lists backends, records calibration, picks up to 2. Never reads/prints the key."""
import json, time, statistics as st
from qiskit_ibm_runtime import QiskitRuntimeService
import ibm_run
svc = QiskitRuntimeService(); rem = ibm_run.check(svc)
rows = []
for b in svc.backends(simulator=False):
    r = dict(name=b.name, num_qubits=b.num_qubits)
    try:
        s = b.status(); r.update(operational=bool(s.operational), status_msg=s.status_msg, pending_jobs=s.pending_jobs)
    except Exception as e: r.update(operational=False, status_msg=f"status error {type(e).__name__}")
    try: r["processor"] = getattr(b, "processor_type", None)
    except Exception: pass
    try:
        t = b.target; g2 = [g for g in ("cz", "ecr", "cx") if g in t.operation_names]; r["native_2q"] = g2
        errs = [p.error for g in g2 for q, p in t[g].items() if p is not None and p.error is not None]
        ro = [p.error for q, p in t["measure"].items() if p is not None and p.error is not None]
        qp = [t.qubit_properties[i] for i in range(b.num_qubits)] if t.qubit_properties else []
        T1 = [q.t1 for q in qp if q is not None and q.t1]; T2 = [q.t2 for q in qp if q is not None and q.t2]
        qs = st.quantiles(errs, n=4) if len(errs) >= 4 else None
        r.update(n_2q_entries=len(errs), median_2q_error=st.median(errs) if errs else None, quartiles_2q_error=qs,
                 median_readout_error=st.median(ro) if ro else None, median_T1_us=st.median(T1) * 1e6 if T1 else None, median_T2_us=st.median(T2) * 1e6 if T2 else None)
    except Exception as e: r["target_error"] = f"{type(e).__name__}: {e}"
    try: r["last_calibration"] = str(b.properties().last_update_date)
    except Exception: r["last_calibration"] = None
    rows.append(r)
cand = sorted([r for r in rows if r["name"] != "ibm_kingston" and r.get("operational") and r.get("status_msg") == "active" and r["num_qubits"] >= 3
               and r.get("median_2q_error") is not None], key=lambda r: (r["median_2q_error"], r["name"]))
sel = [r["name"] for r in cand[:2]]
out = dict(selected_at=time.strftime("%Y-%m-%d %H:%M:%S %Z"), rule="IBM6_LOG.md", free_seconds=rem, all_backends=rows, ranked=[r["name"] for r in cand], selected=sel)
json.dump(out, open("ibm6_calibration.json", "w"), indent=1, default=str)
for r in rows: print({k: r.get(k) for k in ("name", "num_qubits", "operational", "status_msg", "pending_jobs", "native_2q", "median_2q_error", "median_readout_error", "median_T1_us", "median_T2_us", "last_calibration")})
print("ranked:", out["ranked"]); print("SELECTED:", sel)
