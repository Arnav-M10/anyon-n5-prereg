# Pre-registration 6: replication of blind test #1 (PREREG4) on another IBM machine

Written and committed **before** the beacon round below is published (so no label exists yet) and before any hardware job for
this test. Blind test #1 (PREREG4, ibm_kingston, beacon round 6748467) scored 12/12, a PASS. This test asks whether that result
holds on a different machine, with **nothing retuned**.

## Machine (selection rule written before any backend was listed: IBM6_LOG.md)
- Rule:
  - candidates are the real backends of the open-plan instance, except ibm_kingston;
  - each must be operational and "active" with at least 3 qubits;
  - rank by the lowest median two-qubit gate error at selection time, and take at most two.
- The instance offers only ibm_fez and ibm_kingston, so **one machine: ibm_fez** (Heron, 156 qubits, native CZ).
- Calibration at selection (2026-12-23, last calibration 19:29:54 CST): median CZ error 0.00251, median readout error 0.0115,
  median T1 140 us, median T2 106 us, 0 pending jobs. Full record: ibm6_calibration.json.

## Circuits, shots, rule: identical to PREREG4 (with its Amendments 1-3)
The code is blind_test.py, unchanged since the PREREG4 commits. blind6.py imports its pair_circuits, features, rule, subrule and
classify_counts and redefines none of them.

**Circuits**
- 4-site Y: 2 hard-core particles, eps_c = -2, t* = 4.15.
- Five settings: anyon+0.5, anyon-0.5, boson, fermion, magnet (Peierls phi = +pi/2).
- Each entry is its circuit x plus the mirror x'. Each is transpiled for **ibm_fez** (optimization level 3, seed 7; transpiling
  for the target machine is the only difference).
- 10 Pauli-twirled copies (2-qubit-gate twirling, seeds 1000-1009), each with X-X dynamical decoupling (ALAP), 100 shots per copy.
- 12 entries x 2 x 10 = 240 PUBs, 24,000 shots, in ONE Sampler job.

**Features (unchanged):** A = [Dn(x) - Dn(x')]/2 and G = P(c1) + P(c2) - P(c3) - P(c4), with outcomes 6 and 7 discarded.

**Primary rule (graded; unchanged, Amendment 1)**
- z_A = A / sigma_A.
- z_A >= +5 -> "anyon +"; z_A <= -5 -> "anyon -"; otherwise "no statistics signal".
- True classes: anyon+0.5 -> anyon +; anyon-0.5 -> anyon -; boson, fermion and magnet -> no statistics signal.

**Secondary (reported, not graded; unchanged)**
- Only for "no statistics signal": z_G = (G - 0.40)/sigma_G.
- z_G >= +3 -> "boson or flux"; z_G <= -3 -> "fermion"; otherwise "undetermined".

## Labels: a new drand round per machine
- **ibm_fez: drand mainnet round 6755486, published 2026-12-24 07:00:00 UTC (01:00:00 CST).** That is more than 3 hours after this
  commit, so Arnav can push first. The chain is the default League of Entropy mainnet chain
  (8990e7a9aaed2ffed73dbd7092123d6f289930540d7651336225dc172e51b2ce), as in PREREG4 Amendment 3.
- **Derivation:** the PREREG4 Amendment 3 algorithm, byte for byte, except that the domain prefix b"PREREG4-A3|" becomes
  b"PREREG6|ibm_fez|". So the labels are new and unrelated to blind test #1.
  - The algorithm: SHA-256 stream; 4-byte rejection sampling; the 5 labels once each plus 7 uniform draws; Fisher-Yates.
  - blind6.labels_from_randomness with the PREREG4 prefix equals blind_test.labels_from_randomness on 200 random seeds (checked
    before this commit).
- The round must come from at least two relays that agree, with randomness = SHA-256(signature) (blind_test.fetch_beacon).

## Blinding and guards (as PREREG4; new file names, so no PREREG4 file is overwritten)
- **File names:** hidden6_ibm_fez.txt (git-ignored and never committed before unblinding), HIDDEN6_SHA256_ibm_fez.txt,
  blind6_job_ibm_fez.json, blind6_counts_ibm_fez.json, blind6_predictions_ibm_fez.json, blind6_result_ibm_fez.json.
- **Labels are never printed before unblind.** derive prints only the file hash.
- **submit runs only after Arnav's OK** given in chat, and only when all of these hold:
  - PREREG6.md, blind6.py and blind_test.py are on origin/main, unchanged;
  - the round is published;
  - the hidden file equals the derivation and matches its committed hash;
  - the hidden file is not tracked;
  - the instance plan is "open".

  It prints the free seconds. Entries are submitted in a freshly shuffled order, and the seed is recorded.
- **The classifier sees only counts.** classify reads only blind6_counts_ibm_fez.json (blind_test.classify_counts).
- **Predictions are pushed before unblinding.** The predictions file is committed and pushed by Arnav before unblind, which refuses
  otherwise.

## Cost cap and job rules
- $0 only (open plan). Before submitting, the free seconds left and the estimate are shown, and Arnav's OK is awaited.
- **Cap:** max_execution_time = 60 s, and the job is cancelled if IBM's estimate exceeds 60 s.
- **Expected:** about 9-22 QPU s. Blind test #1 used 9 s for the same 240 PUBs x 100 shots on ibm_kingston.
- **A job that never returns data** (status ERROR or CANCELLED with no results) may be resubmitted once, with the same circuits and
  a new shuffle seed. This is reported. A completed job is never rerun.

## Scoring and reporting
- **PASS** per machine if 12/12 entries are classified correctly; FAIL otherwise. The number correct is reported.
- Every selected machine is reported whatever happens, including a FAIL or a job that never completes.
- **Also reported, not graded:**
  - magnets called anyons;
  - the secondary boson/fermion split;
  - A, G and the z values per entry;
  - QPU seconds;
  - the calibration at selection.

## Simulation before hardware (blind6_sim_ibm_fez.json; noise model of ibm_fez; nothing submitted)
| setting | exact A | exact G | noise-model A | noise-model G | discarded |
|---|---|---|---|---|---|
| anyon+0.5 | +0.725 | +0.488 | +0.630 | +0.422 | 3.3% |
| anyon-0.5 | -0.725 | +0.488 | -0.630 | +0.422 | 3.3% |
| boson | 0 | +0.828 | 0.000 | +0.727 | 2.8% |
| fermion | 0 | -0.031 | -0.007 | -0.027 | 3.2% |
| magnet | 0 | +0.828 | +0.001 | +0.724 | 2.9% |

- Multinomial resampling at 100 shots x 10 copies (4000 random 12-entry lists): entry accuracy 1.0000, all-12-correct 1.0000,
  secondary 1.0000.
- About 30 CZ gates per transpiled circuit.
- The noise model does not include the coherent errors that twirling converts. Real hardware may do worse; that is what is tested.

## Code (SHA-256 at commit)
- blind6.py `8143764fe63263977d53e6a2803ae4431a7da81c64074b4f3bae115d50d3627b`
- blind_test.py `45d65dc413ec231d87a1208fe597f4b945d16eb21fa02a73cf63f02d7bd9c5c7` (unchanged since PREREG4)
- Circuit dependencies, committed here for the first time so the circuits can be rebuilt (unchanged since blind test #1):
  - ibm_more.py `3a0d075e1adfa9df72b274dadc6f75c004b3803c11e1a0c6363896c4248c9359`
  - ibm_run.py `49695926cd2f9cd7e6e1acb46d2e3814b857f854e768d639586080e57a4bfdb1`
  - ibm_prep.py `9ccb72dd5b14802aa9c3fbce78f1650ffae97bbc3f18ae1a562c4a2daf732c45`
  - quench_y.py `43809bedaf662c2efccef3e06dac136d5e525c91f637232d73e7057aedb056c1`
  - tree_anyon_pc_size.py `f562319f946e5908ad240f844935c872592e828db8d660c46fadc56fca7c8005`
- Selection: ibm6_select.py `cc3e0cfb5860abbf870bdd955de6a3c61d391a4931cc8f203bfa8e977e53ac01`
