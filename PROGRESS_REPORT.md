# Science fair progress report

As of **Mon Dec 21, 03:05**. Written by the Claude Code session looking after `pc_run`.

### Dec 20, 07:51: fermiondet2 N=5 DONE; PREREG2 committed (3f62fa5, not pushed); all jobs stopped, GPU idle

- Evaluation (8192 x 40, float64), E at alpha = 0 / 0.25 / 0.5 / 0.75 / 1: 115.70 / 116.33 / 116.52 / 116.98 / 116.52 (+-0.22 to 0.32).
  No bound violations; 0 non-finite draws; 4.5 h of training.
- Same-sample end slopes:
  - alpha = 1: +0.072 +- 0.040 and +0.079 +- 0.041 (consistent with 0);
  - alpha = 0: +17.3 +- 0.4 and +48.9 +- 1.4 (FLAG: E still jumps about 1.0 between alpha = 0 and 0.02; the first attempt jumped about 15).
- Old vs new on identical samples (`n5_compare.json`), fermiondet2 - old: alpha 0 -0.054%, 0.25 +0.535%, 0.5 +0.257%, 0.75 -0.101%,
  1 -0.510% (all +-0.01 to 0.02 absolute). The old network is an upper bound, so at alpha = 0.25 fermiondet2 is at least 0.5% above
  the true energy: it will likely fail the 0.3% rule there. Grading waits for the N=5 lattice reference.
- PREREG2 commit `3f62fa5dc2b07df0f1eaa4125191ae1f19e8d9c6` (PREREG2.md, fd2_N5_s0.json, fd_same_fd2_N5_s0.json). Not pushed.

### Dec 19, 22:15: N=3 check PASSED; fermiondet N=5 second attempt running (`fd2_N5_s0`, driver `fd2_driver.sh`)

**N=3 check** (`fd2_N3_check`: 1500 steps, M=4096, same fixes; `fd2_N3_check_compare.json`). The first fermiondet N=3 network and the new
one were compared on identical samples (float64, 8192 x 40):

| alpha | first fermiondet | new | new - first | vs reference (first -> new) |
|---|---|---|---|---|
| 0 | 33.90319 | 33.89410 | -0.00910 +- 0.00008 | +0.038% -> +0.011% |
| 0.5 | 34.21544 | 34.21498 | -0.00046 +- 0.00005 | +0.010% -> +0.009% |
| 1 | 34.54431 | 34.54359 | -0.00072 +- 0.00003 | +0.003% -> +0.001% |

The new network is no worse at any alpha; it is better at all three. Same-sample end slopes: at alpha = 1, (E(1)-E(0.98))/0.02 = +0.036;
at alpha = 0, (E(0.02)-E(0))/0.02 = +0.015.

**N=5:** started 22:09, warm start E 117.1 at step 0. **2.0 s/step** (the first attempt ran at 20 s/step), with no non-finite draws
so far. ETA for the end of training about 02:40 Dec 20, then evaluation, slopes, PREREG2 and the commit (not pushed).

**Step 2000 check (23:18):** training mean E 116.84, below the 117.0 threshold, so nothing to flag. No non-finite draws. The mean now
includes alpha = 0 and 1 in every step, so it is not directly comparable with the first attempt's 118.6. gamma(0, 0.5, 1) =
2.87 / 1.17 / 0.525: gamma(1) is close to its lower bound of 0.5.

### Dec 19, 21:30: fermiondet N=5 first attempt STOPPED (failed attempt); second attempt with fixes (user decision, option 3)

**Failed first attempt (honest record).** The original fermiondet design (`fermiondet_pinn.py`) was stopped at step 2018 of 8000.
The diagnosis below (offline, no N=5 reference) showed:
- it was on course to fail at alpha <= 0.5: E 136.6 / 119.5 / 118.4 at alpha = 0 / 0.25 / 0.5, against 116.2 / 115.4 / 116.6 for the
  old N=5 network on the same samples;
- its junction exponent fell into the singular range at large alpha.
Its checkpoints and logs are kept (`fd_N5_s0_ckpt.pt*`, `fd_N5_attempt1/`). It was never evaluated as a prediction, and no PREREG2
was written for it.

**Fixes (`fermiondet2.py`; the old scripts are unchanged):**
1. alpha = 0 and alpha = 1 are in every step's draws, plus 4 stratified draws (each weighted 1/6).
2. gamma(alpha) = 0.5 + 3.5 sigmoid(quadratic), bounded to (0.5, 4).
3. Overflow-safe envelope prod(d/r) r^gamma.
4. Warm start of phi, psi, the rho trunk and a0 from the old network of the same N. The old gamma is fitted onto the bounded form
   (maximum error 0.01).
5. Batched energy.

**Verification (`fd2_verify.json`):** float64, fixed samples, N = 3, 4, 5, alpha 0 to 1:
- the safe envelope matches the old envelope to Phi relative 2e-15 and E 4e-14;
- the batched energy matches the per-sector energy to E 6e-14 and gradients 9e-14.
At alpha = 0 the warm-started network reproduces the old network's energy (N=5: -0.069 +- 0.004 lower; N=3: -0.007).

### Dec 19 evening: N=5 fermiondet training diagnosis (offline, CPU; the running job untouched; awaiting Arnav's decision)

Files: `n5_diag.py`, `n5_diag2.py`, `n5_diag_*.json`, `n5_diag2_*.json`, `fig_n5_gamma.png`. No N=5 lattice reference was used.
Only checkpoints at steps 1601/1801 still exist (the job keeps the last two); gamma comes from the coefficients logged every 250 steps.
- E(alpha), float64, 8192 x 10, same fixed samples for every network (alpha 0 / 0.25 / 0.5 / 0.75 / 1):
  fermiondet 1801: 136.63 / 119.46 / 118.43 / 117.01 / 116.68;  old N=5 final: 116.17 / 115.44 / 116.60 / 116.74 / 117.31;
  old N=5 at step 198: 118.94 / 118.45 / 119.97 / 121.19 / 124.08.  Exact free-fermion energy at alpha = 1: 116.655.
  Fermiondet E jumps from 121.5 at alpha = 0.02 to 136.6 at alpha = 0 (training never samples alpha = 0 exactly).
- gamma(alpha) falls at large alpha after step ~250: gamma(1) = 2.21 -> 1.62 (250) -> -0.81 (1000) -> -1.58 (1801); gamma(0) about 2.3 throughout.
  Since step ~1250, gamma < -0.875 for alpha > 0.875 (infinite Monte Carlo variance of the kinetic term) and, since ~1500,
  gamma < -1.5 for alpha > 0.986 (kinetic integral diverges). The old N=5 network keeps gamma = 2.7-3.3.
- Non-finite draws (7 so far: 1179, 1285, 1315, 1506, 1743, 1883, 1907): the random-stream replay matches the stored states exactly.
  Each failing draw had a sample unusually close to the junction (r = 4.5e-4 to 1.3e-3), at alpha = 0.94, 0.61, 0.96, 0.83, 1.00.
  float32 overflow of the separately computed (r^2)^((gamma-P)/2) factor in the second-derivative graph; fermiondet fails below
  r of about 1e-3 to 2.5e-3, the old network only below about 6e-5. The old network is finite on all 5 replayed draws.

### Dec 19: N=4 fermiondet done; N=5 slowdown diagnosed; batched energy for N=6 (verified)

**N=4 fermiondet (3 seeds, done 10:12):** relative error vs reference at alpha = 0 / 0.25 / 0.5 / 0.75 / 1:
seed 0 +0.094 / +0.080 / +0.083 / -0.036 / +0.013%; seeds 1-2 within 0.013% of these. All within 0.3%; no bound violations.
The old N=4 network had +0.222% at alpha = 1. Same-sample slope near alpha = 0: -0.29 to -0.37 per unit alpha (flag).

**N=5 slowdown (22 s/step vs 7-8 for the old network):** not caused by the WSL "Target A" job. Freezing it for 3 min cut CPU load from
97% to 46%, but N=5's GPU use stayed at 31%. N=5 is limited by one Python thread launching many small GPU operations, one sector at
a time. Its Windows priority was raised to AboveNormal (user-approved). Decision (Arnav): leave N=5 as is (ETA Mon Dec 21 about 11:00).

**Batched energy for N=6 only (`batched.py`, user-approved Dec 19):** the same energy, Hellmann-Feynman term and gradients as
`gpu_param_pinn.energy`, but all sectors of a draw are evaluated in one network pass, with per-sample arm labels. The networks
(ParamNet, FermionDetNet) are used unchanged. Verification (`batched_verify.json`): fixed samples (seed 4242, M = 512 per sector),
N = 3 and N = 4, ParamNet and FermionDetNet, alpha = 0 / 0.25 / 0.5 / 0.75 / 1:
- float64: max |E diff| = 2.1e-14, max |HF diff| = 6.7e-16, max relative gradient diff = 1.8e-13 -> **PASS (1e-6)**.
- float32 (training precision): |E diff| up to 1.5e-5 at E about 64 (relative 2.4e-7), which is float32 rounding, the same size as the
  original loop's own float32-vs-float64 difference.
- CPU time per energy + backward: 2.2-3.7x faster. GPU speed-up to be measured before N=6 (the GPU is busy with N=5).
Not used by any running job; N=5 keeps the original code.

## Dec 18 overnight results (newest)

**All overnight jobs finished.** Trees: 600/600 done 15:46, summary refreshed. No N=5 lattice reference computed.

### fermiondet (N=3 ablation), done 08:04, 2.38 h, no bound violations

| | control | fermiondet |
|---|---|---|
| rel E error, α=0 | +0.076% | **+0.044%** |
| rel E error, α=0.5 | +0.044% | **+0.013%** |
| rel E error, α=1 (exact) | +0.199% | **+0.005%** |
| dE/dα at 0.5 (lattice 1.0256) | 1.0679 | **1.0117** |
| (E(1)-E(0.95))/0.05, same samples | +0.3423 | **+0.0917** |
| (E(1)-E(0.98))/0.02 | +0.3152 | **+0.0486** |
| (E(0.05)-E(0))/0.05 | -0.0311 | **+0.0004** |
| (E(0.02)-E(0))/0.02 | -0.0921 | -0.0747 |

### N=5 blind prediction (old design), done 08:48, 8000 steps, 14.2 h

Committed `8b2465f9b3a91046c3bfad2419ab3d0e5219af04` (2026-12-18 08:55:52 -0600) after PREREG `9de72d1`.
E(α): 0: 115.749±0.216, 0.25: 115.685±0.255, 0.5: 116.252±0.284, 0.75: 117.103±0.267, 1: 117.116±0.324 (exact fermion 116.655 → **+0.395%, fails the α=1 rule**).
Same-sample end slopes: (E1-E0.95)/0.05 = +2.08±0.05, (E1-E0.98)/0.02 = +2.10±0.05, (E0.05-E0)/0.05 = -0.48±0.03, (E0.02-E0)/0.02 = -0.65±0.03 → the self-check flags it.

### PREREG3 twirling + DD test: SUPPORTED (jobs dcivhu9kg2os73ek9v9g, dcivihpkg2os73eka03g; 22 + 22 QPU s; 470 of 600 free seconds left)

Pre-registered (commits e2e7249, amendment 48db305) before submission. Pooled over 2 repeats, sigma from 0:

| null (exact 0) | twirling + DD OFF | ON |
|---|---|---|
| Dn(0), encoding average | +0.006 +- 0.008 (0.8) | -0.012 +- 0.008 (1.4) |
| A(1), eps_c = -2 | -0.007 +- 0.008 (0.9) | -0.001 +- 0.008 (0.1) |
| A(1), eps_c = 0 | **+0.037 +- 0.006 (5.8)** | +0.010 +- 0.006 (1.5) |
| control A(0.5), eps_c = 0 | **-0.093 +- 0.009 (10.6)** | -0.006 +- 0.009 (0.7) |
| magnet A(pi/2) | **+0.026 +- 0.008 (3.1)** | +0.001 +- 0.008 (0.1) |
| signal A(0.5), eps_c = -2 (exact +0.725) | +0.610 +- 0.007 | +0.639 +- 0.007 |

The offset is a coherent gate error: twirling + DD removes it (all nulls < 2 sigma ON) and raises the signal. Data: `ibm_twirl_hw.json`.

### IBM control rerun, eps_c = 0 (job dcisjre3bgfs73do6jo0, 12 QPU s; 514 of 600 free seconds left)

TREX + arm-swap average, 3000 shots per circuit: Dn(alpha=0) = -0.002 +- 0.008 (0.3 sigma); A(alpha=1) = +0.022 +- 0.006 (3.5 sigma);
A(alpha=0.5) = -0.041 +- 0.006 (6.7 sigma, reproduces -0.036). If A(0.5) came from a junction shift, the shift would be
eps_c_eff = -0.28 (1-sigma range -0.23 to -0.41). But a junction shift gives A(1) = 0 exactly, and the hardware gives +0.022 (3.5 sigma),
so the offset is NOT purely a junction energy shift. Bosons stay at 0; fermions do not. Data: `ibm_swap_hw_ctrl2.json`.

### IBM offset check: TREX + arm swap (job dcishics3rfc73ba5ag0, 19 QPU s; 526 of 600 free seconds left)

Estimator, resilience level 1 (TREX), 3000 shots per circuit, two encodings (B = arm-1/arm-2 configurations exchanged), sigma from 0:

| A | encoding A | encoding B | average |
|---|---|---|---|
| control eps_c = 0 | -0.029 +- 0.009 (3.4) | -0.042 +- 0.010 (4.2) | **-0.036 +- 0.007 (5.4)** |
| alpha = 1 | +0.007 +- 0.009 (0.8) | -0.000 +- 0.010 (0.0) | +0.004 +- 0.007 (0.5) |
| magnet phi = pi/2 | +0.020 +- 0.009 (2.2) | -0.012 +- 0.009 (1.4) | +0.004 +- 0.006 (0.6) |
| A(0.5), eps_c = -2 (exact +0.725) | +0.602 +- 0.008 | +0.630 +- 0.008 | +0.616 +- 0.006 |

The alpha = 1 and magnet offsets drop below 1 sigma after averaging. The control offset does NOT: it has the same sign in both encodings
and survives TREX, so it is not a readout or bitstring bias. Its shape (odd in alpha, like a weak eps_c > 0) fits a coherent diagonal
phase error in the compiled circuit (e.g. ZZ crosstalk), which acts like a small junction offset. Not tested yet.
Figure `fig_ibm_tests.png` now has the mitigated series (green). Data: `ibm_swap_hw.json`, `ibm_swap_sim.json`.

### IBM hardware tests (ibm_kingston, jobs dcisd64s3rfc73ba5360 + dcisddpkg2os73ek502g, 23 + 20 QPU s; 545 of 600 free seconds left)

3 qubits (4-site Y), eps_c = -2, t* = 4.15, 4000 shots per circuit. Hardware vs exact vs kingston noisy sim (errors about +-0.009):
- alpha scan, A(0.2/0.4/0.6/0.8/1.0): HW +0.502/+0.651/+0.514/+0.290/+0.015; exact +0.535/+0.754/+0.628/+0.331/0; sim +0.495/+0.699/+0.579/+0.305/-0.001.
- magnet null (Peierls phase phi on the wires): HW +0.003/+0.017/+0.009 at phi = pi/4, pi/2, 3pi/4 (0.3/1.6/0.9 sigma; exact 0).
- control eps_c = 0, alpha = 0.5: HW -0.029 +- 0.011 (2.7 sigma from 0; sim -0.000).
- time trace A(0.5): follows the exact curve; peak HW +0.550 at t = 4.45 (exact +0.650, sim +0.608). Small offsets at early/late times
  (t = 0.89: +0.037 +- 0.009, exact +0.004; t = 6.23: +0.028 +- 0.009, exact -0.006): about 3-4 sigma, more than the noise model predicts.
- Offline subsampling of the Dec 18 hardware shots: 3-qubit A(0.5) reaches 3 sigma at 5 shots per setting (median; 90% of subsamples at 15);
  5-qubit at 300 (90%: 600).
Figures: `fig_ibm_tests.png`, `fig_ibm_subsample.png`. Data: `ibm_more_sim.json`, `ibm_more_hw.json`, `ibm_subsample.json`.

### IBM hardware run (ibm_kingston, job dcis78cs3rfc73ba4rug, 12 QPU seconds; 588 of 600 free seconds left)

eps_c = -2, 4000 shots per setting, alpha in {0, +0.5, -0.5, 1}:

| | exact A(0.5) | kingston-noise sim | **hardware** | hardware Dn(0) | hardware Dn(1) | invalid outcomes |
|---|---|---|---|---|---|---|
| 4-site Y, 3 qubits (t* = 4.15) | +0.725 | +0.668 +- 0.008 | **+0.648 +- 0.008 (79 sigma)** | +0.009 +- 0.015 | +0.005 +- 0.014 | up to 2.8% |
| 7-site Y, 5 qubits (t* = 6.90) | +0.644 | +0.178 +- 0.014 | **+0.159 +- 0.014 (11 sigma)** | -0.028 +- 0.021 | +0.040 +- 0.018 | up to 24.5% |

### Trust score (17:20): which self-check predicts the true error? (CPU only; 7 networks, 25 points, N=3 and N=4; N=5 excluded, still blind)

Spearman rank correlation with |true relative error| (25 points):

| indicator | rho | p |
|---|---|---|
| same-sample end slope | +0.46 | 0.022 |
| HF vs same-sample finite difference | +0.45 | 0.024 |
| local-energy variance | +0.02 | 0.92 |
| combined (mean rank of the three) | **+0.49** | 0.012 |

Local-energy variance is set mainly by alpha and N (about 1.3e3 at alpha=0, 250-650 at alpha=1), not by network quality. The exception
is fermiondet at alpha=1, where the variance is 0.4 and the error is +0.005%. The worst network (N=4 partial, +0.98% at alpha=1) has the
largest end slope (1.31) and HF-FD gap (0.45). Caveat: the N=4 true errors are only 1-5 sigma from 0 (evaluation noise), so the ranks are
noisy. Files: `trust_score.csv`, `fig_trust_score.png`, `trust_score_corr.json`.

### IBM prep (simulations only; nothing submitted)

eps_c = -2, alpha in {0, +0.5, -0.5, 1}. 3 qubits (4-site Y, t* = 4.15, exact A(0.5) = +0.725): 30-31 CZ, depth about 125;
kingston-noise A(0.5) = +0.668 +- 0.008 at 4000 shots. 5 qubits (7-site Y, t* = 6.90, exact +0.644): 615 CZ, depth about 2,500;
kingston-noise +0.178 +- 0.014, fez +0.094 +- 0.014. Controls Dn(0) and Dn(1) are 0 within noise. Estimated QPU time under 30 s for both.
`ibm_prep.py`, `ibm_prep_results.json`.

### GitHub (option A)

Commits rewritten to the GitHub no-reply email (original dates kept) and pushed: https://github.com/Arnav-M10/anyon-n5-prereg
PREREG: `cab340873ca1f6e4e1e8870beb69c268cf2e75c7` (2026-12-18 02:49:08 -0600); N=5 blind: `f670f5b136de9f117857d293408f01c8a533674e` (2026-12-18 08:55:52 -0600).
(The old hashes 9de72d1 / 8b2465f no longer exist on any public branch.)

### Quench v4 (16:28): arm-onset window + fixed-time protocol

A(α,t) = [Dn(α) − Dn(−α)]/2 is exactly 0 for bosons (α=0, by definition) and fermions (α=±1, numerically ≤ 6e-15 at every t, every noise model).

**Arm-onset window** (starts when n(arm1)+n(arm2) of the α=0 run reaches 0.1, length 3): still tiny for eps_c=+1:
7-site window [0.75, 3.75] signal −0.0005 (≈1.4e7 shots), 10-site [1.30, 4.30] −0.0002 (≈1.2e8). The anyon signal is not in the
first arrival at the arms; it builds up later (peaks at t ≈ 5–7 for eps_c=+1).

**Fixed-time protocol** (one preset t* = time of max |A(0.5)| in the clean α=0.5 run; shots per setting, 3σ, A(0.5) vs 0):

| protocol, system | t* | A(0.5,t*) | clean: −0.5 / −0.25 / 0 / +0.25 / +0.5 | worst noise case at t* |
|---|---|---|---|---|
| eps_c=+1, 7-site | 4.95 | −0.388 | 57 / 46 / 42 / 42 / 43 | readout 5%: 49 (67 at −0.5) |
| eps_c=+1, 10-site | 7.20 | −0.308 | 77 / 70 / 67 / 67 / 67 | readout 5%: 84 (96 at −0.5) |
| eps_c=−2, 7-site | 6.90 | +0.644 | 26 / 22 / 21 / 23 / 27 | eps_c ×1.1: 29 (31) |
| eps_c=−2, 10-site | 11.20 | +0.409 | 53 / 48 / 47 / 49 / 57 | eps_c ×0.9: 61 (69) |
| V=1, 7-site | 9.50 | +0.498 | 43 / 31 / 26 / 27 / 33 | readout 5%: 31 (50) |
| V=1, 10-site | 18.60 | +0.309 | 64 / 50 / 46 / 52 / 72 | disorder W=0.2: 74 (113) |

A timing error of ±0.25 costs at most ~10–20%; ±0.5 at most ~1.5×. The ±4 eps_c scan (now scored by the arm-onset window) picked
eps_c = −2 as a second protocol; it needs about half the shots of +1 on the 7-site Y. New figure: `fig_quench_fixed_time.png`.

## Project plan (approved by Arnav, Dec 18)

**Headline:** "A current that flows only for anyons, and how many measurements it takes to see it." Physics line underneath: particle identity alone acts like a magnetic field on loop-free networks.

**Deliverables:**
1. The quench fingerprint, made testable: signal against alpha, disorder, preparation and readout noise, and shot counts. Status below.
2. A small IBM quantum-hardware test (3–5 qubits), 28 Dec–3 Jan, go or no-go by 10 Jan. Arnav signs up himself.
3. A pip package with an alpha-slider demo and the PINN with its self-checks and stated limits, by mid-February.

**Cut:** the statistics detector, reproducing the Kwan et al. (Harvard) data, the circulator optimisation, the near-fermion result as a headline (kept as an open question), and new PINN designs after 28 Dec. If fermiondet passes, N = 4–6 are rerun on Modal; if not, the PINN is frozen at N = 4.

## Deliverable 1: quench fingerprint on small Y-junctions (`quench_y.py`; results in `quench_results.json`; figures `fig_quench_*.png`)

**Protocol (approved Dec 18):** a symmetric Y (arms 1 and 2 are mirror images); one site-energy offset ε_c on the junction site; the particles start on the outer end of arm 0. Exact time evolution. Measure the occupations and form Dn = n(arm 1) − n(arm 2). The main quantity is the antisymmetrised signal A = [Dn(α) − Dn(−α)]/2. A(0) = A(±1) = 0 exactly, so "tell α = 0.5 from 0" and "from 1" both mean "is A nonzero". Shots are counted per setting, with two settings (+α and −α), at 3σ and at the best time t*.

**Shots per setting to detect α = 0.5 at 3σ (antisymmetrised A):**

| noise | 7-site, ε_c = +1 | 10-site, ε_c = +1 | 7-site, ε_c = +2 | 10-site, ε_c = +2 | 7-site, V = 1 (secondary) | 10-site, V = 1 |
|---|---|---|---|---|---|---|
| clean | **35** (t* = 10.8, A = +0.32) | **65** (t* = 8.7, A = −0.30) | 19 (A = +0.44) | 47 (A = −0.41) | 26 | 46 |
| disorder W = 0.05 / 0.1 / 0.2 | 35 / 36 / 38 | 66 / 65 / 66 | 19 / 20 / 22 | 47 / 48 / 48 | 26 / 27 / 30 | 47 / 51 / 74 |
| preparation error p = 0.05 / 0.1 | 34 / 34 | 66 / 67 | 19 / 19 | 49 / 51 | 27 / 27 | 47 / 48 |
| readout flips ε = 0.01 / 0.03 / 0.05 | 37 / 41 / 45 | 68 / 75 / 82 | 20 / 22 / 24 | 48 / 52 / 56 | 27 / 28 / 30 | 49 / 55 / 62 |
| ε_c miscalibrated −10% / +10% | 39 / 34 | 70 / 60 | 18 / 19 | 53 / 43 | n/a | n/a |

**Raw Dn instead** (no antisymmetrisation; two-sample test against a measured α = 0 or α = 1 run), shots per setting at ε_c = +1, clean: 7 sites, 89 against α = 0 and 147 against α = 1; 10 sites, 280 and 234. At the worst noise level these rise to about 100–350.

**Robustness details:**
- **Disorder:** A(0.5) barely moves on average.
  - ε_c = +1, 7 sites: 0.323 clean, 0.329 ± 0.016 (spread across realisations) at W = 0.2.
  - ε_c = +1, 10 sites: −0.30 clean, −0.30 ± 0.06 at W = 0.2.
  - In 100% of realisations at ε_c = +1, A keeps its sign and stays above half its clean value (93–96% for the hardest cases at W = 0.2).
  - Disorder makes the raw Dn nonzero even for bosons (spread 0.01–0.24). The antisymmetrised A at α = ±1 stays 0 to 1e-14 in every realisation, so antisymmetrising is what makes the test clean.
- **Readout flips** shrink the signal by (1 − 2ε) and add noise. Even at 5% they cost only about 30% more shots.
- **Preparation errors and a ±10% offset miscalibration** change the counts by less than about 15%.
- **The checks pass:** Dn = 0 to rounding (≤ 1e-14) at α = 0 and 1 for every ε_c from −2 to +2 and every protocol. Dn is odd in α.

**ε_c scan (α = 0.5, mean over the three systems of max |Dn|):**
- 0 at ε_c = 0, rising to 0.16 at 0.25, 0.29 at 0.5, 0.42 at 1, 0.52 at 1.5, 0.60 at 1.75 and 0.61 at 2.
- It is exactly symmetric under ε_c → −ε_c.
- ε_c = ±2 was clearly better than +1, so it was kept as a second protocol (it needs about 30–45% fewer shots). The curve flattens at 1.75–2; the scan stopped at 2.

**Clean signal, largest |Dn| over t ≤ 20 at ε_c = +1 (α = 0.25 / 0.5 / 0.75):**

| system | ε_c = +1 | ε_c = +2 |
|---|---|---|
| 4 sites, 2 particles | 0.41 / 0.52 / 0.65 | 0.63 / 0.73 / 0.78 |
| 7 sites, 2 particles | 0.33 / 0.39 / 0.51 | 0.48 / 0.64 / 0.44 |
| 10 sites, 2 particles | 0.28 / 0.31 / 0.20 | 0.33 / 0.41 / 0.25 |
| 10 sites, 3 particles | 0.44 / 0.57 / 0.52 | 0.29 / 0.76 / 0.68 |

**Caveats:**
- t* is picked from the clean theory curve. An experiment needs time control of about ±0.5 hopping times, since the 10-site dip around t = 7–9 is broad.
- In the disorder shot counts, each shot sees a fresh disorder realisation. For one fixed device, use the spread column above as the systematic error.
- These are noiseless-evolution numbers: no decoherence during the evolution. That belongs to the hardware step.

**Gauge check (step 1): passed.** On the 4-site Y the 6 configurations form a ring with flux exactly πα, and the spectrum matches the 6-site-ring formula to 2e-15. E(α) = E(−α) = E(2 − α); α = 1 equals the free-fermion spectrum; random flux on the wires has no effect (all to about 1e-15). Without the offset, Dn is zero at every α. The Y is bipartite, which makes the occupations even in time, while mirror symmetry plus time reversal makes Dn odd in time. That is why the offset is needed.

## N=3 ablation: why is dE/dalpha at alpha = 1 not 0?

All runs are N=3, with the same seeds, the same learning rate and 3,431 training steps. They were evaluated with M=8192 and reps=40, on the same 11 alpha values. Reference energies: 33.890248, 34.211967 and the exact fermion energy 34.54325. **Each variant should be compared with the control.** The control is the baseline settings with the full 3,431-step cosine schedule. The old baseline is listed only for reference, because its learning rate never finished winding down. batch4x was cancelled.

| | baseline (old net, 6000-step schedule cut at 3,431) | control | endweight | pinnedgamma |
|---|---|---|---|---|
| rel. E error, alpha=0 | +0.058% (±0.009) | +0.076% (±0.009) | +0.061% (±0.009) | +0.089% (±0.009) |
| rel. E error, alpha=0.5 | +0.030% (±0.006) | +0.044% (±0.006) | +0.049% (±0.006) | +0.050% (±0.006) |
| rel. E error, alpha=1 | +0.138% (±0.006) | +0.199% (±0.006) | +0.170% (±0.006) | +0.226% (±0.006) |
| dE/dalpha at 0.5 (lattice 1.0256) | 1.0625 ± 0.0000 | 1.0679 ± 0.0000 | 1.0668 ± 0.0000 | 1.0859 ± 0.0000 |
| dE/dalpha at 1 (should be 0) | **0.2031** ± 0.0000 | **0.1832** ± 0.0000 | **0.2086** ± 0.0000 | **0.2309** ± 0.0000 |
| learned gamma at alpha 0 / 0.5 / 1 | 1.887 / 1.804 / 1.675 | 1.898 / 1.821 / 1.702 | 1.913 / 1.834 / 1.708 | 1.940 / 1.969 / 2.000 |
| training time | 2.00 h | 1.20 h | 1.28 h | 1.18 h |

The error bars on dE/dalpha are 0.0000-0.0001, so these differences are not noise. Training times include pauses for memory.

**Control (finished 00:01).** dE/dalpha at alpha = 1 is 0.183, still far from 0. Fully winding down the learning rate barely changed the slope (0.203 for the old baseline). It made the energies slightly *worse* everywhere (+0.199% at alpha = 1, against +0.138%).

**Endweight against control (finished 22:47).** Sampling alpha more often near 0 and 1 lowered the energy errors at the ends (alpha = 1: +0.170% against +0.199%; alpha = 0: +0.061% against +0.076%). But the slope at alpha = 1 got *larger*: 0.209 against 0.183. So more training near the fermion end doesn't fix the slope.

**Pinnedgamma against control (finished 01:13): the hypothesis is rejected.** The free networks all learn gamma(alpha = 1) at about 1.70, while the exact value is 2.0. But pinning gamma(1) = 2 made things *worse*: the slope at alpha = 1 rose to 0.231 (against 0.183), and E at alpha = 1 rose to +0.226% (against +0.199%). dE/dalpha at 0.5 also moved further from the lattice value (1.086 against 1.068). The learned g1 = -0.063 and g2 = 0.003, so gamma(0) = 1.94. No NaN redraws happened.

**Conclusion so far:** the slope of about 0.18-0.23 at alpha = 1 survives all three changes (learning-rate schedule, alpha sampling, junction exponent). The junction exponent isn't the cause, and neither is too little training near alpha = 1. One cheap test, which needs no training, would compare the dE/dalpha estimator with a finite-difference slope of E(alpha), using the same samples at alpha = 0.98, 0.99 and 1.0. That would show whether the reported slope is a property of the networks or of the estimator.

## Re-evaluation of N=3 and N=4 (10x more samples)

Same trained networks (`gpu_net_N3.pt`, `gpu_net_N4.pt`), evaluated again by `reeval.py` with M=8192 and reps=40 (was 4), on 11 alpha values. Results are saved as `gpu_reeval_N3.json` and `gpu_reeval_N4.json`. Each took 1-3 minutes and used under 1 GB of GPU memory, next to N=5.

### N=3 (3431 training steps; evaluated with M=8192, reps=40)

| alpha | E ± err | Reference | Rel. error | (E-ref)/err | dE/dalpha ± err |
|---|---|---|---|---|---|
| 0 | 33.90978 ± 0.00317 | 33.89025 | +0.058% | +6.2 | -0.1341 ± 0.0000 |
| 0.1 | 33.91788 ± 0.00187 | - | - | - | 0.2657 ± 0.0000 |
| 0.25 | 33.98802 ± 0.00247 | - | - | - | 0.7311 ± 0.0000 |
| 0.4 | 34.12291 ± 0.00263 | - | - | - | 1.0007 ± 0.0000 |
| 0.5 | 34.22240 ± 0.00203 | 34.21197 | +0.030% | +5.1 | 1.0625 ± 0.0000 (lattice ref 1.0256) |
| 0.6 | 34.32591 ± 0.00259 | - | - | - | 1.0320 ± 0.0000 |
| 0.75 | 34.46351 ± 0.00275 | - | - | - | 0.8308 ± 0.0000 |
| 0.9 | 34.55474 ± 0.00229 | - | - | - | 0.4851 ± 0.0000 |
| 0.95 | 34.58101 ± 0.00244 | - | - | - | 0.3477 ± 0.0000 |
| 0.98 | 34.58709 ± 0.00186 | - | - | - | 0.2616 ± 0.0000 |
| 1 | 34.59085 ± 0.00193 | 34.54325 | +0.138% | +24.6 | 0.2031 ± 0.0000 |

dE/dalpha at alpha=1: 0.2031 ± 0.0000, i.e. 11231 sigma from 0 -> **not consistent** with 0 within 2 sigma.
Old 4-rep values at alpha=1: E 34.59249 ± 0.00762 dE/da 0.203

### N=4 (8000 training steps; evaluated with M=8192, reps=40)

| alpha | E ± err | Reference | Rel. error | (E-ref)/err | dE/dalpha ± err |
|---|---|---|---|---|---|
| 0 | 66.50515 ± 0.05395 | 66.44942 | +0.084% | +1.0 | -0.2598 ± 0.0002 |
| 0.1 | 66.47994 ± 0.05299 | - | - | - | 0.3638 ± 0.0003 |
| 0.25 | 66.64706 ± 0.04342 | 66.58878 | +0.088% | +1.3 | 1.0781 ± 0.0005 |
| 0.4 | 66.84292 ± 0.05945 | - | - | - | 1.4796 ± 0.0011 |
| 0.5 | 67.00979 ± 0.05758 | 66.92934 | +0.120% | +1.4 | 1.5749 ± 0.0011 (lattice ref 1.525) |
| 0.6 | 67.18505 ± 0.05410 | - | - | - | 1.5432 ± 0.0010 |
| 0.75 | 67.30512 ± 0.03927 | 67.27625 | +0.043% | +0.7 | 1.2820 ± 0.0008 |
| 0.9 | 67.50705 ± 0.04990 | - | - | - | 0.8014 ± 0.0005 |
| 0.95 | 67.53484 ± 0.05912 | - | - | - | 0.6040 ± 0.0003 |
| 0.98 | 67.62280 ± 0.05795 | - | - | - | 0.4800 ± 0.0004 |
| 1 | 67.57151 ± 0.05454 | 67.42194 | +0.222% | +2.7 | 0.3951 ± 0.0002 |

dE/dalpha at alpha=1: 0.3951 ± 0.0002, i.e. 1804 sigma from 0 -> **not consistent** with 0 within 2 sigma.
Old 4-rep values at alpha=1: E 67.81007 ± 0.12448 dE/da 0.3965

**What this shows:**
- **The miss at alpha = 1 is real, not sampling noise.** dE/dalpha is 0.203 (N=3) and 0.395 (N=4), with error bars of 0.0002 or less. The trained networks really do have a nonzero slope at the fermion end.
- **All energies sit above the reference values,** as expected for this kind of method. N=4: +0.04% to +0.22%, within 0.7-2.7σ. N=3: +0.03% to +0.14%, many σ, because its error bars are tiny.
- **The odd N=4 dip at alpha = 0.4 was noise.** With more samples, the N=4 curve now rises smoothly.
- N=3 trained for only 3,431 of 6,000 steps (old 2-hour limit). More training is the obvious next step for it, if you want it.

## At a glance

| What | Status | Progress | Expected finish |
|---|---|---|---|
| **GPU job** (one PINN for all exchange statistics) | Running, healthy | N=3 done, N=4 done, **N=5 at step 2,250 of 8,000**, N=6 not started | N=5 around 4-5 AM Fri; N=6 roughly Sat (very uncertain) |
| **CPU job** (paired trees) | **Paused** to leave room for Lean | **227 of 600 trees** | About 11 h at 5 workers, but only once Lean finishes and memory frees up |
| **Lean build** (Sector 17, other Claude session) | Running, in its final big join steps | See the Lean section | The other session expects it soon, but gave no exact time |

## 1. GPU job: PINN for all statistics (`gpu_param_pinn.py`)

One neural network covers every exchange statistic, alpha = 0 (bosons) to alpha = 1 (fermions), for N particles on the Y-junction. Stages run in order: N = 3, 4, 5, 6.

**The accuracy check:** at alpha = 1 (fermions), **dE/dalpha should be near 0**, and E should match the exact fermion energy.

### N=3: done (Dec 16, 22:07), cut short by its 2-hour limit at step 3,431 of 6,000

| alpha | E (network) | Reference | Relative error | dE/dalpha |
|---|---|---|---|---|
| 0 | 33.9077 ± 0.0045 | 33.8902 | +0.05% | -0.134 |
| 0.5 | 34.2186 ± 0.0277 | 34.2120 | +0.02% | 1.063 (lattice ref 1.026) |
| 1 | 34.5925 ± 0.0076 | 34.5433 (exact fermion) | +0.14% | **0.203** (should be about 0) |

The energies are close but the check is only partly met. N=3 got about 57% of its planned steps, so it could get more later from its checkpoint (`gpu_ckpt_N3.pt`).

### N=4: done (Dec 17, 11:16), all 8,000 steps (9.1 h of training)

| alpha | E (network) | Reference | Relative error | dE/dalpha |
|---|---|---|---|---|
| 0 | 66.626 ± 0.060 | 66.449 | +0.27% | -0.260 |
| 0.25 | 66.481 ± 0.072 | 66.589 | -0.16% | 1.075 |
| 0.5 | 67.098 ± 0.172 | 66.929 | +0.25% | 1.577 (lattice ref 1.525) |
| 0.75 | 67.284 ± 0.136 | 67.276 | +0.01% | 1.282 |
| 1 | 67.810 ± 0.124 | 67.422 (exact fermion) | +0.58% | **0.397** (should be about 0) |

**Better than the first attempt, but it still misses the check.** The first attempt stopped at step 2,651. It had dE/dalpha = 1.72 and E +0.98% at alpha = 1. That result is kept as `gpu_results_N4_partial2651.json`.

Part of what's left is evaluation noise, with error bars of 0.06-0.25. Note that alpha = 0.4 (66.35) sits below both its neighbours, which a smooth curve shouldn't do. Evaluation takes only about 16 s, so evaluating again with many more samples would be cheap and wouldn't need retraining.

### N=5: running

- At step 2,250 of 8,000 (19:14), with mean E around 117.1 and still falling slowly. It runs at about 5.7 s per step.
- **A setback today:** the first N=5 attempt broke around 15:45. Its numbers turned to NaN somewhere between steps 2,000 and 2,250, and about 4.4 hours of training were lost. It restarted from step 198, the only good checkpoint.
- **Probable cause:** a rare 32-bit overflow when all 5 particles land next to the junction. I reproduced that failure on purpose, and 64-bit gives normal numbers there. I can't prove that this is what triggered the original NaN.
- **Fix:** a guard now redraws the samples whenever a step comes out non-finite. On the rerun it caught exactly one bad draw, at **step 2,111**, and training carried on normally. The step-2,201 checkpoint is healthy.

### N=6: not started

It starts after N=5. I'd expect a couple of these bad draws during N=6, which the guard should handle. Its speed isn't known yet. It may hit its 20-hour limit before finishing 6,000 steps, and I'll check when it starts.

### Changes made to `gpu_param_pinn.py` (your go-ahead, passed on by the Sector 17 session)

1. **Less GPU memory:** the 4 phase values are processed one at a time instead of all together, with the same samples and batch size. In CPU tests the old and new versions gave the same results to rounding error. GPU memory use went from about 11.9 GB, with 5.7 GB spilling into system RAM, to about 3.5 GB.
2. **Safer evaluation:** the final evaluation frees memory as it goes. The old version would probably have crashed at the end of N=5 or N=6.
3. **Longer time limits:** N=4 16 h, N=5 20 h, N=6 20 h. They were 3.5, 4 and 4 h.
4. **NaN guard,** and the previous checkpoint is kept as `.prev`.

The physics formulas are unchanged. Backups: `gpu_param_pinn.py.bak-before-micro` (original) and `gpu_param_pinn.py.bak-before-nanguard`.

### Speed

| Stage | Before fixes | After fixes |
|---|---|---|
| N=4 | 4.7-5.1 s/step | 3.1-3.5 s/step |
| N=5 | about 11 s/step | about 5.7 s/step |

The GPU is only about 13-20% busy. Its speed is probably limited by the CPU feeding it many small pieces of work, which Lean and the other jobs compete for.

## 2. CPU job: paired near-fermion crossover test (`tree_paired.py`)

**227 of 600 trees are done** (150 per size group is the target). It has been **paused since 16:00** to leave memory for Lean. A restart at 18:04 with 1 worker was stopped by my memory guard after a minute, when free memory fell to 3.3 GB. No finished trees have been lost.

**Results so far.** d(alpha) = r_bulk(alpha) - r_bulk(1.0) on the same tree, mean ± SE:

| Sites | Trees | a=0.8 | a=0.9 | a=0.95 | a=0.98 |
|---|---|---|---|---|---|
| 20-22 | 57 | +0.1691 ± 0.0035 | +0.0988 ± 0.0033 | +0.0519 ± 0.0026 | +0.0238 ± 0.0016 |
| 27-29 | 57 | +0.1820 ± 0.0025 | +0.1013 ± 0.0021 | +0.0504 ± 0.0020 | +0.0238 ± 0.0014 |
| 34-36 | 57 | +0.1861 ± 0.0018 | +0.1032 ± 0.0016 | +0.0460 ± 0.0015 | +0.0195 ± 0.0011 |
| 39-40 | 56 | +0.1941 ± 0.0012 | +0.1133 ± 0.0014 | +0.0501 ± 0.0013 | +0.0226 ± 0.0010 |

These are preliminary, at about 38% of the target. Every difference is positive and many error bars wide. At a=0.8 and a=0.9 the difference grows slightly with size. Closer to fermions (a=0.95 and a=0.98) there's no clear size trend.

**Speed and ETA:** about 7 trees per hour per worker. With 5 workers, the remaining 373 trees would take about 11 hours; with 1 worker, about 2 days. When it can restart depends on Lean.

## 3. Lean build (Sector 17), as reported by the other Claude session

I'm not running this; this is what that session has told me.
- All 2,809 modules of branch 353 were built by 16:21.
- It's now combining all the pieces of sub-branch 929. That step had run for over 2 hours by 18:01, holding about 6 GB.
- Two bigger steps come next: all of branch 353, then the whole sector (Eight17). Their memory needs are unknown, and they could be heavy.
- Lean has priority (your call). The other session will tell me when it finishes, and then the CPU job restarts with more workers.

## 4. Timeline

| Time | Event |
|---|---|
| Dec 16, 19:49 | Run started: venv set up, smoke and dry-run tests passed, GPU confirmed (RTX 4070 SUPER) |
| 20:28-20:34 | Paused and restarted to cut CPU workers from 6 to 5 (you asked for less RAM) |
| about 21:24 | Claude Code stopped the run and a Lean build for low memory |
| 21:30 | Sector 17 session restarted the run with 1 tree worker |
| 22:07 | N=3 finished (2-hour limit) |
| Dec 17, 01:38 | N=4 finished at 2,651 steps; it failed the accuracy check. N=5 was spilling out of GPU memory and running slowly |
| 02:14 | Paused for 3 hours at your request |
| 02:20 | Fixed the GPU memory use and raised the time limits, with your go-ahead |
| 04:16 | Resumed, with N=4 continuing from step 2,601 |
| 04:18-06:18 | Quiet mode at your request; Lunar launcher closed; Lean ran 2 jobs |
| 06:52 | Tree job raised to 2 workers |
| 07:32 | Back to 1 worker after memory dropped to 0.8 GB and Lean was stopped |
| 11:16 | N=4 finished all 8,000 steps; much better, but still not quite passing |
| about 15:45 | N=5 went NaN and lost about 4.4 h; restarted from step 198 with the guard |
| 16:00 | Tree job paused because free memory hit 0.65 GB during a big Lean step |
| 18:05 | Tree restart stopped automatically by the memory guard |
| 19:00 | The guard caught the bad draw at N=5 step 2,111, and N=5 kept going |

## 5. Things you might want to decide

1. **Re-evaluate N=3 and N=4 with more samples.** This is cheap, about 1 minute of GPU time. It would show how much of the miss at alpha = 1 is noise. I can run it next to the main job.
2. **Train N=3 more.** It stopped at step 3,431 of 6,000 because of its old 2-hour limit.
3. **Run N=6 alongside N=5.** The GPU is mostly idle, and that could save about a day. It needs about 1.5-2 GB more RAM, so probably not until Lean is done.
4. **Free memory:** Chrome is using about 5.4 GB. Closing it would let the tree job restart sooner.

## 6. Files (all in `pc_run`)

- **GPU logs:** `gpu_log.txt` (main log), `gpu_console.txt` (raw output), `run_log.txt` (start, stop and restart notes, including corrections)
- **Results:** `gpu_results_N3.json`, `gpu_results_N4.json` (8,000 steps), `gpu_results_N4_partial2651.json` (first attempt)
- **Checkpoints:** `gpu_ckpt_N*.pt`, plus `.prev` copies and labelled backups. `gpu_ckpt_N5_at_nan.pt` is the broken one, kept for reference.
- **Trees:** `paired_out/results.csv` and `paired_out/eigs/`. `paired_out/summary.txt` is out of date; the table above is current.
- **Scheduler:** `run_pc_night2.py` is set to 1 worker (backup `run_pc_night2.py.bak-5workers`). The jobs currently run outside it.

## Dec 21, 09:15: N=5 lattice reference DONE, both N=5 networks graded

- All grids were run; none were skipped. N=4 validation: k = 1, 1.25, 1.5, 2. N=5: k = 1, 1.25, 1.5, 1.75 and 2 (2: 61.1M configurations; low-memory Lanczos, about 3.2 h). Every decision is logged in N5_REFERENCE_LOG.md; the full tables are in N5_GRADE.md and n5_grade.json.
- N=4 validation: within 0.009% of the existing references at every alpha. N=5 check at alpha = 1: extrapolated 116.65496 vs exact 116.65483 (+0.0001%).
- N=5 reference (h2h3 extrapolation): 115.34128 / 115.53138 / 115.99336 / 116.46010 / 116.65496 at alpha = 0 / 0.25 / 0.5 / 0.75 / 1; systematic error ≤ 0.009%.
- Old N=5 network (PREREG): FAIL. Errors: +0.354% (alpha 0, fail), +0.133% (0.25), +0.223% (0.5), +0.552% (0.75, fail), +0.395% (alpha 1 vs exact, fail).
- fermiondet2 N=5 (PREREG2): FAIL. Errors: +0.314% (alpha 0, fail), +0.696% (0.25, fail), +0.457% (0.5, fail), +0.445% (0.75, fail); alpha = 1 (not part of the rule) −0.112%.
- Safety rule: no evaluated E is more than 3 sigma below any reference (the lowest is fermiondet2 at alpha = 1: −0.4 sigma).
- Flag analysis (post-hoc, per FLAG_RULE.md): old network flagged at alpha = 0 and 1 and both failed; alpha = 0.75 failed without a flag. fermiondet2 flagged at alpha = 0 (failed); its 3 mid-alpha failures could not be flagged by end slopes.

## Dec 21, afternoon: next phase (no new physics, no PINN training)

- **PREREG4** (blind hardware classification): committed 5b5df21, then Amendment 1 (3 classes, |A/sigma| >= 5) committed 5f55e04,
  both before the hidden file exists. Simulation: 100% accuracy; QPU estimate 8-22 s. No hardware job until Arnav's OK.
- **Poster figures (a)-(f):** in poster_figs/, PNG and SVG; sources in poster_figs/SOURCES.md. Figure (a) uses the Mac atlas.
  The PC regeneration agrees within 1.2 sigma.
- **Post-hoc 10x re-evaluation of both N=5 networks:** running on the GPU (posthoc_reeval_n5.py). It writes
  n5_reeval_10x.json and POSTHOC_N5_REEVAL.md, and is labelled post-hoc: it does not change the official verdicts.
- **README.md:** committed 1892b15. Nothing has been pushed.

## Dec 21, 13:04 CST: PREREG4 Amendment 3 pushed; beacon round confirmed

- GitHub recorded the push of f65857e at 2026-12-21 19:03:23 UTC (13:03:23 CST), before the 14:00:30 CST deadline.
- **Wording slip in Amendment 3.** It calls round 6748467 "the first round at least 30 minutes after the push". For a push at
  19:03:23 UTC, the first such round is actually 6748353 (19:33:30 UTC).
- **Decision.** Arnav said to proceed with round 6748467, the exact round number stated in the amendment, which was fixed before the
  push. The decision was recorded at 19:04 UTC, before either round was published, so it was made without knowing either value.

## Dec 21, 14:35 CST: blind hardware run done, classified, not unblinded

- drand round 6748467: hidden file derived (SHA-256 a0b56335...), and verify_beacon and check both pass.
- IBM job dckopgss3rfc73bcjvkg on ibm_kingston: 240 PUBs x 100 shots, shuffle seed 517654725, 9 QPU s. Free seconds
  were 470 before and 461 after.
- Predictions:
  - anyon +: entries 5 and 8;
  - anyon -: entries 4, 7, 10 and 11;
  - no statistics signal: entries 1, 2, 3, 6, 9 and 12. The secondary G split puts 1, 3 and 12 as fermion and 2, 6 and 9 as boson or flux.
- Committed as 57f1197. Waiting for Arnav's push before unblinding.

## Dec 21: PREREG4 blind test unblinded: PASS

The blind test classified all 12 entries correctly, so PREREG4 is a PASS.

- Push guard: the predictions (57f1197) were on GitHub before unblinding.
- unblind re-derived the hidden file from drand round 6748467, and it matched.
- Contents: 3 fermions, 1 boson, 2 magnets, 2 anyon +0.5 and 4 anyon -0.5.
- No magnet was called an anyon.
- Secondary G split (not graded): 6/6 correct.
