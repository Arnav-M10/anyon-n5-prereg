# Pre-registration 5: blind test #2 of the network recipe, N=4 on a new Y shape chosen by a public beacon

Committed **before** the shape is known. The shape comes from a drand round that is not yet set (see "Round"). Nothing has been
trained, solved or evaluated on any of the 11 candidate shapes.

**Round: 6756446** (drand mainnet), published 2026-12-24 15:00:00 UTC = 09:00:00 CST. Set in an amendment on 2026-12-24, about 8 hours
before publication, after Arnav approved this file as written. Only this paragraph changed; it replaces "Round: OPEN" and is why the
text above says the round is not yet set. The same number is in `blind5_round.txt`. Arnav pushes before the round is published.

## Question
Does a recipe that worked at N=4 on two known Y shapes predict the ground-state energy of 4 hard-core anyons on a **new** Y shape to
0.3%, at five statistics values, when the shape is random and the reference does not exist until the predictions are public?

**Why N=4 and not N=5.** Blind test #1 of the networks (PREREG.md and PREREG2.md, N=5 on the original Y) FAILED for both designs
(N5_GRADE.md). This test does not repeat or replace it. It tests a new shape at a size where the recipe has worked, not a larger N, and
a PASS would say nothing about N=5.

## What was known before this commit
All of these are **post-hoc or rehearsal** results. None of them is blind.

**1. Original Y, arms (1.0, 0.8, 0.65), N=4 (post-hoc).**
- Three fermiondet seeds and one old-design network. The references were known.
- Ensemble (old design + fermiondet seed 0): max error 0.040%. Fermiondet alone (seed 0): 0.049%. Old design alone: 0.172%.
- Seeds 1 and 2 agreed with seed 0 to 0.013% in the earlier evaluation.

**2. FAIL: 4-arm star, arms (1.0, 0.9, 0.7, 0.6), N=3 (gate, 2026-12-23).**
- The first plan for blind test #2 was a 4-arm star. The same recipe (with its original N=3 settings) had to reach 0.15% on this test star first, and it did not:
  the ensemble max error was **0.229%**.

| alpha | reference | old design | fermiondet = ensemble | HF-FD |
|---|---|---|---|---|
| 0 | 28.82476 | +0.439% | **+0.229%** | 0.155 FLAG |
| 0.25 | 29.03219 | +0.261% | +0.142% | 0.026 |
| 0.5 | 29.50107 | +0.230% | +0.086% | 0.013 |
| 0.75 | 29.92492 | +0.310% | +0.057% | 0.043 |
| 1 (exact) | 30.09080 | +0.750% | +0.014% | 0.055 |

- **The 4-arm star was then shelved and the target was changed to a 3-arm Y.** So this test covers an easier family than first planned,
  and a PASS here would not show that the recipe works on stars with more arms.
- For the star first meant as the blind target, (1.0, 0.8, 0.65, 0.5), the lowest six free-fermion levels and the exact alpha = 1
  energies (N=3, 4) had been computed. No network or lattice ran on it. It is not used here.

**3. PASS: rehearsal on a hard Y, arms (1.0, 0.75, 0.55), N=4 (gate 0.15%, 2026-12-23).**
- Same recipe, code and settings as below, each network trained once from scratch. Ensemble max error **0.070%**.

| alpha | reference (systematic) | old design | fermiondet | ensemble (chosen) | HF-FD of chosen |
|---|---|---|---|---|---|
| 0 | 75.72147 (0.006%) | +0.070% | +0.109% | +0.070% (old) | 0.037 |
| 0.25 | 75.90121 (0.005%) | +0.047% | +0.047% | +0.047% (old) | 0.036 |
| 0.5 | 76.34330 (0.004%) | +0.056% | +0.030% | +0.030% (fermiondet) | 0.036 |
| 0.75 | 76.79843 (0.003%) | +0.095% | +0.021% | +0.021% (fermiondet) | 0.123 FLAG |
| 1 (exact) | 76.99127 | +0.213% | +0.003% | +0.003% (fermiondet) | 0.075 |

- Sampling error 0.036-0.041%. The lattice at alpha = 1 agrees with the exact energy to 0.0000%.
- **The one flag was a false alarm:** alpha = 0.75 was flagged with an error of only 0.021%.

**4. Another design was tried and dropped.** "fermiondet3" failed its N=3 check (2026-12-23) and is not used.

**5. Running at the time of this commit:** a post-hoc N=5 diagnostic on the original Y. Whatever it shows, it does not change this recipe.

## Shape: 11 candidates, one drawn uniformly
**Rule:** three arms at 0, 120 and 240 degrees, in descending order; multiples of 0.05 from 0.55 to 1.00; consecutive arms at least 0.10
apart; total 2.30 to 2.60. Excluded: (1.0, 0.8, 0.65), (1.0, 0.75, 0.55), and any shape whose summed arm difference from either is
below 0.15. Limits are inclusive.

| # | arms | total |
|---|---|---|
| 1 | (1.00, 0.90, 0.70) | 2.60 |
| 2 | (1.00, 0.90, 0.60) | 2.50 |
| 3 | (1.00, 0.90, 0.55) | 2.45 |
| 4 | (1.00, 0.85, 0.75) | 2.60 |
| 5 | (0.95, 0.85, 0.75) | 2.55 |
| 6 | (0.95, 0.85, 0.70) | 2.50 |
| 7 | (0.95, 0.85, 0.60) | 2.40 |
| 8 | (0.95, 0.85, 0.55) | 2.35 |
| 9 | (0.90, 0.80, 0.70) | 2.40 |
| 10 | (0.90, 0.80, 0.60) | 2.30 |
| 11 | (0.90, 0.75, 0.65) | 2.30 |

- **Draw:** the PREREG4 Amendment 3 method with the domain prefix `b"PREREG5|shape|"`.
  - Byte stream: SHA-256(prefix + the round's randomness bytes + counter as 4-byte big-endian), counter = 0, 1, ...
  - Read 4-byte big-endian integers u; reject u >= floor(2^32 / 11) * 11; the index is u mod 11, and index 0 is candidate 1.
- **Beacon:** drand mainnet, chain 8990e7a9aaed2ffed73dbd7092123d6f289930540d7651336225dc172e51b2ce. At least two relays must agree, and
  the randomness must equal SHA-256(signature).
- **One draw.** Whatever shape comes out is used.
- **Disclosures:**
  - Every saved project text file was searched for the candidate arm triples. The only geometry match is candidate 1, whose arms are the
    first three arms of the failed 4-arm star. That star is a different system.
  - The free-fermion root finder cannot see a level shared by two arms (sin(kL) = 0 on both). By an analytic argument, for these arm
    rules such levels lie above the four levels used at N=4. No candidate's levels were computed to check this.

## Physics
N = 4 hard-core anyons, statistics alpha (0 = bosons, 1 = fermions), Kirchhoff junction, Dirichlet ends, H = sum of -d^2/dx^2 with
the gauge -i alpha grad(theta), as in all earlier tests. The network energy is a Rayleigh quotient, so its exact value is an upper bound.

## Recipe (frozen)
Two networks, both trained **from scratch** on the drawn shape with their original N=4 settings, one after the other:
1. **Old design:** gpu_param_pinn.ParamNet.
2. **The first fermiondet:** ablation_n3.FermionDetNet, as in fd_N4_s0/s1/s2.

- **Both ported in star_pinn.py** and checked on the original Y: energies of six saved networks agree to 2.1e-14, and the seeded
  initial weights are identical (star_pinn_verify.json).
- **Training:** 8000 steps; M = 4096 samples per sector; K = 4 stratified alphas per step; Adam 2e-3 with cosine decay to 4e-5; float32.
- **Seeds:** torch 4, numpy 1004, for both networks (the original seeds, also used in the rehearsal).
- **Fermiondet contains the exact free-fermion determinant of the shape,** so **alpha = 1 is an easy point** by construction. The real
  tests are alpha = 0, 0.25, 0.5 and 0.75.

**Ensemble rule (separate samples, so the reported value has no selection bias):**
- **Selection set:** seed 640001, 40 repetitions, M = 8192, float64. At each alpha the network with the lower energy is chosen.
- **Report set:** seed 640002, independent, at least 160 repetitions, continued in blocks of 40 until sigma <= 0.05% for both networks at
  every alpha (at most 640). The prediction is the chosen network's mean on this set.

## Flag rule (declared in advance, reported separately from PASS/FAIL)
- An alpha is **flagged** if |HF dE/dalpha - finite difference (h = 0.01)| > 0.1 for the chosen network, on the selection samples
  (one-sided at alpha = 0 and 1).
- The threshold was chosen on earlier data (exploratory). Flags are committed with the predictions and never change the verdict.
- Reported afterwards: which alphas were flagged, and how large the error was at flagged and unflagged alphas.

## Technical crashes
- **Non-finite training** (20 non-finite draws in a row) may be restarted **once** per network, from scratch, with both seeds + 100
  (torch 104, numpy 1104). This is reported. A second time is reported as a FAIL (technical).
- **Any other crash, or a pause,** resumes from the last checkpoint with the same random stream.
- If the GPU runs out of memory, the code halves M; this would be reported as a deviation.
- No other rerun, no seed picking, no change of settings.

## Order of events
1. This file and the code are committed; Arnav pushes.
2. Arnav says "ready". The round number is committed (at least 1 hour ahead), and Arnav pushes before the round is published.
3. After the round: `blind5_draw.py draw`, then `blind5_run.py predict`. Both refuse to run unless PREREG5.md, the round file and the
   code are on origin/main unchanged and the round is published.
4. `blind5_predictions.json` (energies, sigmas, flags, bound checks, file hashes) is committed; Arnav pushes.
5. Only then `blind5_run.py grade` computes the lattice reference and grades. It refuses to run before the predictions are on origin/main.

## Reference and grading
- **alpha = 0, 0.25, 0.5, 0.75:** star_lattice.py (the lattice_ref.py solver; the original Y values are reproduced to 1.8e-12) on grids
  k = 1, 1.25, 1.5, 1.75 and 2. The three finest are extrapolated with h^2 + h^3. The systematic is the largest shift among the
  alternative fits, and it is reported but not added to the tolerance.
- **alpha = 1:** the exact free-fermion energy. The lattice at alpha = 1 is a check: if the two differ by more than 0.05%, stop and report
  before any verdict.
- **PASS** if |E_prediction / E_reference - 1| <= **0.3%** and sigma <= 0.05% at **all five** alphas. Otherwise **FAIL**.
- **Safety:** if any network energy is more than 3 sigma below its reference, stop and report, because that would break the upper bound.
- **Also reported, not graded:** both networks separately at every alpha, which one was chosen, the systematic, the flags, training
  hours, any restart, and the bound checks (Dirichlet ends, continuity at the junction, exchange symmetry, hard core).
- The result is reported whatever it is.

## Code (SHA-256 at commit, LF line endings as stored in git)
- geos.py `d555239b95da57784e617eab382d90cfb44cd1f33f44758b34e21f875cf14890` (candidate list, shape lock)
- star_pinn.py `9cc9958c7c6a1de0f2316987d8ee23a8941ad3ac39c126f73d6d91c8ec22fc9d` (networks, training, evaluation; same hash as in the rehearsal)
- star_lattice.py `db08a7fd446d7be3f96be1a79286ddbaee4a6e4f21835dbb4bed7cdce5242370`
- lattice_ref.py `a0c2b5984574d89e8fd16294b3c0307405eef7a5a87d614720daa4faece34c37`
- star_grade.py `6abd7a653f0200ce8f924eefcf82dca134693dffcc8a247744679423e78d5e37`
- blind_test.py `45d65dc413ec231d87a1208fe597f4b945d16eb21fa02a73cf63f02d7bd9c5c7` (beacon functions; unchanged since PREREG4)
- blind5_draw.py `58dd827c4c89e65d492a0695817db4c34d56a9f6d8675573e8319211e081f365`
- blind5_run.py `e9dcff8e41c75e528c519405eb974ca1f15e0b0945f70a5a91c0c1b1994a2d74`

**Evidence committed with this file:** star_pinn_verify.json and star_lattice_verify.json (port checks); ts_*.json and
star_lattice_test.json (the star FAIL); hy_*.json and star_lattice_hard.json (the rehearsal).
