# N=5 blind prediction: pre-registered test rule

Written 2026-12-18 02:48:00 CST while N=5 was still training, before any N=5 lattice or extrapolated reference existed.
It is committed together with gpu_reeval_N5.json and fd_same_N5.json.

**Blind test rule:** PASS if the PINN energy is within 0.3% of the later lattice/extrapolated reference at alpha = 0, 0.25, 0.5 and 0.75, AND within 0.3% of the exact fermion energy at alpha = 1. The same-sample end slopes are reported as the self-check; the claim is that they flag any alpha where the error exceeds 0.3%. FAIL otherwise; a FAIL will be reported as is.

**What is being tested:**
- The N=5 network from `gpu_param_pinn.py` (stage N=5, `gpu_net_N5.pt`).
- It is evaluated in float64 with M = 8192 samples per sector and 40 reps, at alpha = 0, 0.1, 0.25, 0.4, 0.5, 0.6, 0.75, 0.9, 0.95, 0.98 and 1.0 (`reeval.py 5`).
- The same-sample end slopes come from `fd_slopes.py --same N5 gpu_net_N5.pt plain 5`, at alpha = 0, 0.02, 0.05 and 0.95, 0.98, 1.0.
- The exact free-fermion energy at alpha = 1 is the analytic Slater-determinant value (`vmc_pre.FermionRef(5).E`). It is the only reference available at commit time.
