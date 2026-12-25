# Pre-registration 8: blind N=5 test of the longer-trained network recipe on a new Y shape chosen by a public beacon

Committed **before** the shape is known. The shape comes from a drand round that is not yet set. Nothing has been trained, solved or
evaluated on any of the 10 shapes in the pool.

**Round: 6760646** (drand mainnet), published 2026-12-26 02:00:00 UTC = 2026-12-25 20:00:00 CST. Set in an amendment on 2026-12-25, about 2 hours
before publication, after Arnav approved this file as written, including the training. Only this paragraph changed; it replaces "Round: OPEN"
and is why the text above says the round is not yet set. The same number is in `blind8_round.txt`. Arnav pushes before the round is published.
The family network (see "Disclosures") has not been evaluated on any of the 10 shapes and will not be.

## Question
Do the two N=5 networks, trained twice as long as in the failed tests, predict the ground-state energy of 5 hard-core anyons on a **new** Y
shape to 0.3%, at five statistics values, when the shape is random and the reference does not exist until the predictions are public?

This is the first blind N=5 test since both earlier ones failed. A PASS would not change those two verdicts.

## Every earlier N=5 result
Reference values were unknown for 1 to 3, and known for 4 and 5. **There is no blind N=5 success so far.**

**1. FAIL, blind (PREREG.md): old design, original Y (1.0, 0.8, 0.65).** Outside 0.3% at 3 of 5 alphas.

**2. Aborted: the first fermiondet N=5 run.** Its loss stopped improving, its junction exponent became unphysical, and its energy at
alpha = 0 was 17.6% above the old network's. It was stopped at step 2018 of 8000 and never used as a prediction (PREREG2.md).

**3. FAIL, blind (PREREG2.md): fermiondet2, original Y.** Outside 0.3% at all 4 graded alphas.

| alpha | old design, official | fermiondet2, official | old design, 10x samples (post-hoc) | fermiondet2, 10x samples (post-hoc) |
|---|---|---|---|---|
| 0 | **+0.354%** | **+0.314%** | +0.305% | +0.252% |
| 0.25 | +0.133% | **+0.696%** | +0.159% | +0.710% |
| 0.5 | +0.223% | **+0.457%** | +0.238% | +0.494% |
| 0.75 | **+0.552%** | **+0.445%** | +0.322% | +0.213% |
| 1 (exact) | **+0.395%** | -0.112% (not graded) | +0.552% | +0.031% |

- Bold: outside the limit in the official grading (N5_GRADE.md). The official sampling error was 0.19-0.28%, close to the limit itself.
- The 10x evaluation (POSTHOC_N5_REEVAL.md; sampling error 0.07-0.08%) shows that both networks were really off by more than 0.3% somewhere.
  More samples alone do not repair them.

**4. The post-hoc fix, original Y, reference known (2026-12-23 and 24).** Copies of both failed networks were trained for 8000 more steps
with a fresh, lower learning rate and 4 times the batch. Same samples before and after; ensemble rule as below:

| alpha | old before | old after | fermiondet2 before | fermiondet2 after | ensemble before | ensemble after |
|---|---|---|---|---|---|---|
| 0 | +0.178% | +0.103% | +0.131% | +0.069% | +0.131% | +0.069% |
| 0.25 | +0.116% | +0.060% | +0.659% | +0.134% | +0.116% | +0.060% |
| 0.5 | +0.148% | +0.076% | +0.406% | +0.084% | +0.148% | +0.076% |
| 0.75 | +0.245% | +0.130% | +0.138% | +0.035% | +0.138% | +0.035% |
| 1 (exact) | +0.530% | +0.306% | +0.008% | +0.007% | +0.008% | +0.007% |

- **This fix was found after the failures, with the answer known.** It is the reason for this test, and it is not evidence of a blind success.
- The failed networks were not converged. Steps, learning rate and batch changed together, so this does not show which one helped.
- The ensemble of the two *failed* networks was already within 0.15% on these samples. So taking the lower of two networks (an upper-bound
  argument, chosen after the failures) and using enough samples matter as well as the longer training.
- One pause: fermiondet2 was paused at step 2122 and then reused sample points from the start of its stream (a bug in the resume code). The
  bug is fixed in the code used here.

**5. PASS, rehearsal on a known hard Y, arms (1.0, 0.75, 0.55), from scratch (gate 0.15%, 2026-12-24 and 25).** The recipe, code and seeds
below, no pause, no restart, no non-finite draw. **Ensemble max error 0.145%, just inside the gate:**

| alpha | reference (systematic) | old design | fermiondet2 | ensemble (chosen) | sigma | HF-FD of chosen |
|---|---|---|---|---|---|---|
| 0 | 130.78220 (0.008%) | +0.165% | +0.134% | +0.134% (fermiondet2) | 0.046% | 49.1 FLAG |
| 0.25 | 130.99338 (0.009%) | +0.126% | +0.288% | +0.126% (old) | 0.046% | 0.109 FLAG |
| 0.5 | 131.50718 (0.010%) | +0.145% | +0.214% | +0.145% (old) | 0.047% | 0.020 |
| 0.75 | 132.02721 (0.012%) | +0.206% | +0.135% | +0.135% (fermiondet2) | 0.048% | 0.175 FLAG |
| 1 (exact) | 132.24451 | +0.392% | +0.076% | +0.076% (fermiondet2) | 0.049% | 0.297 FLAG |

- The margin to the gate (0.005%) is much smaller than the sampling error (0.047%), so another sample could have landed on either side of
  0.15%. The margin to the 0.3% limit of this test is about 3 sampling errors.
- The errors are about twice those on the original Y after the fix. Neither network alone has a comfortable margin: the
  old design misses 0.3% at alpha = 1, and fermiondet2 reaches 0.288% at 0.25. The recipe depends on the ensemble.
- The lattice at alpha = 1 agrees with the exact energy to +0.0001%.
- **The alpha = 0 flag is a real defect, not noise.** fermiondet2 is trained on alpha = 0 exactly in every step, and its energy jumps by about
  0.5 (0.4%) between alpha = 0 and 0.01. Its value *at* alpha = 0 is a valid upper bound, but it does not describe the neighbourhood of
  alpha = 0. The failed fermiondet2 of result 3 had a similar jump. This test says nothing about alphas between the five.

**Other sizes:** the N=4 blind test on a random Y (PREREG5) passed with a max error of 0.071%, using different settings and the first fermiondet.
The N=3 gate on a 4-arm star failed (0.229% against 0.15%; PREREG5.md). fermiondet3 was tried at N=3 and dropped.

## Shape: 10 candidates, one drawn uniformly
**Pool:** the 11 candidates of PREREG5.md, minus every shape already computed. That removes one, the PREREG5 blind shape (0.90, 0.75, 0.65).

| # | arms | total | | # | arms | total |
|---|---|---|---|---|---|---|
| 1 | (1.00, 0.90, 0.70) | 2.60 | | 6 | (0.95, 0.85, 0.70) | 2.50 |
| 2 | (1.00, 0.90, 0.60) | 2.50 | | 7 | (0.95, 0.85, 0.60) | 2.40 |
| 3 | (1.00, 0.90, 0.55) | 2.45 | | 8 | (0.95, 0.85, 0.55) | 2.35 |
| 4 | (1.00, 0.85, 0.75) | 2.60 | | 9 | (0.90, 0.80, 0.70) | 2.40 |
| 5 | (0.95, 0.85, 0.75) | 2.55 | | 10 | (0.90, 0.80, 0.60) | 2.30 |

- **Draw:** the PREREG5 method with the domain prefix `b"PREREG8|shape|"`.
  - Byte stream: SHA-256(prefix + the round's randomness bytes + counter as 4-byte big-endian), counter = 0, 1, ...
  - Read 4-byte big-endian integers u; reject u >= floor(2^32 / 10) * 10; the index is u mod 10, and index 0 is candidate 1.
- **Beacon:** drand mainnet, chain 8990e7a9aaed2ffed73dbd7092123d6f289930540d7651336225dc172e51b2ce. At least two relays must answer, all that
  answer must agree, and the randomness must equal SHA-256(signature). The relay list is that of PREREG5 plus https://api3.drand.sh, because
  two of the three old relays were down when PREREG5 was graded (PREREG5_GRADING_NOTE.md).
- **One draw.** Whatever shape comes out is used.
- **Disclosures:**
  - All saved project text files up to 30 MB were searched for these arm triples, also up to an overall scale. Only the PREREG5 blind shape has been
    computed. Candidate 1's arms are the first three arms of the failed 4-arm star, which is a different system.
  - The free-fermion root finder cannot see a level shared by two arms. By an argument that uses only the arm lengths, any such level lies
    above the five used at N=5 for every shape in the pool. No candidate's levels were computed.
  - A separate project trains one network for a continuous range of Y shapes at N=3 ("family network"). It is not used here. If it is ever evaluated
    on one of these 10 shapes before the draw, that will be disclosed in the round amendment.

## Physics
N = 5 hard-core anyons, statistics alpha (0 = bosons, 1 = fermions), Kirchhoff junction, Dirichlet ends, H = sum of -d^2/dx^2 with the gauge
-i alpha grad(theta), as in all earlier tests. The network energy is a Rayleigh quotient, so its exact value is an upper bound.

## Recipe (frozen): the rehearsal's, unchanged
Four stages on the drawn shape, one after the other, each 8000 steps, Adam with cosine decay, float32:

| Stage | Network | Starts from | Samples per sector | Alphas per step | Learning rate | Seeds (torch / numpy) |
|---|---|---|---|---|---|---|
| old_a | old design | scratch | 2048 | 4 stratified | 2e-3 to 4e-5 | 5 / 1005 |
| fd2_a | fermiondet2 | warm start from old_a | 2048 | 0, 1 and 4 stratified | 2e-3 to 4e-5 | 205 / 2005 |
| old_b | old design | old_a | 8192 | 4 stratified | 5e-4 to 2e-5 | - / 5051 |
| fd2_b | fermiondet2 | fd2_a | 8192 | 0, 1 and 4 stratified | 5e-4 to 2e-5 | - / 5052 |

- The two final networks are old_b and fd2_b. The code is n5hard_pinn.py, byte-identical to the rehearsal; blind8_pinn.py replaces only the
  shape, the file names and the evaluation seeds. Checked on the hard Y: 4 steps of every stage give bit-identical weights.
- **fermiondet2 contains the exact free-fermion determinant of the shape,** so **alpha = 1 is an easy point** by construction. The real tests are
  alpha = 0, 0.25, 0.5 and 0.75.
- Training uses the energy functional only. No reference value is read.

**Ensemble rule (separate samples, so the reported value has no selection bias):**
- **Selection set:** seed 680001, 40 repetitions, 8192 samples per sector, float64. At each alpha the network with the lower energy is chosen.
- **Report set:** seed 680002, independent, at least 160 repetitions, continued in blocks of 40 until sigma <= 0.05% for both networks at every
  alpha (at most 2000). The prediction is the chosen network's mean on this set.

## Flag rule (reported separately from PASS/FAIL)
- An alpha is **flagged** if |HF dE/dalpha - finite difference (h = 0.01)| > 0.1 for the chosen network, on the selection samples (one-sided
  at alpha = 0 and 1).
- In the rehearsal this flagged 4 of 5 alphas, all with errors below 0.15%. **So at N=5 the rule is not a useful warning at this threshold.** It is
  kept unchanged and reported; flags never change the verdict.

## Technical crashes
- **Non-finite training** (20 non-finite draws in a row) may restart that stage **once**, from the stage's own start, with its seeds + 100. This is
  reported. A second time in the same stage is reported as a FAIL (technical).
- **Any other crash, or a pause,** resumes from the last checkpoint with the same random stream (checked: bit-identical to an uninterrupted run
  on the CPU).
- If the GPU runs out of memory, the run waits and retries from the checkpoint. The batch is never cut.
- No other rerun, no seed picking, no change of settings.

## Order of events
1. This file and the code are committed; Arnav pushes.
2. Arnav says "ready" and approves the training. The round is committed (at least 1 hour ahead), and Arnav pushes before it is published.
3. After the round: `blind8_draw.py draw`, then `blind8_run.py predict`. Both refuse to run unless this file, the round file and the code are on
   origin/main unchanged and the round is published.
4. `blind8_shape.json` and `blind8_predictions.json` (energies, sigmas, flags, bound checks, file hashes) are committed; Arnav pushes.
5. Only then `blind8_run.py grade` computes the lattice reference and grades. It refuses to run before the predictions are on origin/main, and
   it refuses a second grading.

## Reference and grading
- **alpha = 0, 0.25, 0.5, 0.75:** the lattice solver of the earlier N=5 references on grids k = 1, 1.25, 1.5, 1.75 and 2. The three finest are
  extrapolated with h^2 + h^3. The systematic is the largest shift among the alternative fits; it is reported but not added to the tolerance.
  blind8_lattice.py is the rehearsal's script with only the shape and file names changed (checked on the hard Y: equal to 3e-12).
- **alpha = 1:** the exact free-fermion energy. If the lattice at alpha = 1 differs from it by more than 0.05%, stop and report before any verdict.
- **PASS** if |E_prediction / E_reference - 1| <= **0.3%** and sigma <= 0.05% at **all five** alphas. Otherwise **FAIL**.
- **Safety:** if any network energy is more than 3 sigma below its reference, stop and report, because that would break the upper bound.
- **Also reported, not graded:** both networks separately at every alpha, which one was chosen, the systematic, the flags, training hours, any
  restart or pause, and the bound checks (Dirichlet ends, continuity at the junction, exchange symmetry, hard core).
- The result is reported whatever it is.

**Expected time, from the rehearsal:** training 11.1 h and evaluation 1.3 h on the GPU. The lattice took 6.4 h on the hard Y; the largest shapes
in the pool have about twice as many lattice states, so allow up to about 13 h.

## Code (SHA-256 at commit, LF line endings as stored in git)
- geos.py `d555239b95da57784e617eab382d90cfb44cd1f33f44758b34e21f875cf14890`
- star_pinn.py `9cc9958c7c6a1de0f2316987d8ee23a8941ad3ac39c126f73d6d91c8ec22fc9d`
- star_lattice.py `db08a7fd446d7be3f96be1a79286ddbaee4a6e4f21835dbb4bed7cdce5242370`
- star_grade.py `6abd7a653f0200ce8f924eefcf82dca134693dffcc8a247744679423e78d5e37`
- lattice_ref.py `a0c2b5984574d89e8fd16294b3c0307405eef7a5a87d614720daa4faece34c37`
- lattice_lowmem.py `06984971a6338093c0cb37723e705c6c951b9ed67ed882ce891df332d1cfb4ad` (disk-backed solver of the N=5 references)
- blind_test.py `45d65dc413ec231d87a1208fe597f4b945d16eb21fa02a73cf63f02d7bd9c5c7` (beacon functions; unchanged since PREREG4)
- blind5_draw.py `58dd827c4c89e65d492a0695817db4c34d56a9f6d8675573e8319211e081f365`
- n5hard_pinn.py `f8111b19be7e76cca5a1b8ab268a7485131e9d38b945f54fa4902555bac2f3d9` (networks, training, evaluation; same file as in the rehearsal)
- blind8_draw.py `910e376697d6e9a816493bcf65c9330e1d54120e1e1b5b49be0e3d7af7aa7216` (pool, shape lock, draw)
- blind8_pinn.py `4054303328ccfcc66a8507b29dacc0775e358e019f2c1ad9e85f2cad644c6bcc` (the recipe on the drawn shape)
- blind8_lattice.py `fb06025b0e5572da43e674a6eece11d4a4e800131a0076d1facd9a86dc5e1ad2` (reference)
- blind8_run.py `d4594e1ba3766e30210afda77bc8ac3a8a201b0ebacaccaeb65f9622afd11ff2` (order of events, guards, grading call)

**Evidence committed with this file:** n5h_*.json, n5hard_lattice.json, n5hard_log.txt, n5hard_lattice.py and n5hard_night.py (the rehearsal);
n5cont_*.json, n5_continue.py and fermiondet2.py (the post-hoc fix and the original fermiondet2 code).
