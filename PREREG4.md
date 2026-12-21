# Pre-registration 4: blind hardware classification of particle statistics

Written and committed **before** the hidden settings file exists and before any hardware job for this test.

## Question

Given only the measured shots of an unknown 3-qubit circuit, can the chirality signal A tell an anyon (and the sign of its
statistics) from a boson, a fermion and a "fake magnet" (a Peierls phase on every wire), on real IBM hardware, without the
operator knowing which is which?

## System and circuits (fixed in `blind_test.py`, SHA-256 below)

- 4-site Y (junction + 3 arm sites), 2 hard-core particles, junction potential eps_c = -2, time t* = 4.15. These are the same circuits as
  in PREREG3 and `ibm_more.py`: X gates prepare the start state, then the exact unitary exp(-iHt*) on 3 qubits, then measurement.
- 5 possible settings: `anyon+0.5` (alpha = +0.5), `anyon-0.5` (alpha = -0.5), `boson` (alpha = 0), `fermion` (alpha = 1),
  `magnet` (alpha = 0 with a Peierls phase phi = +pi/2 on every wire).
- Each entry runs as a pair: its circuit x and the mirror x' (alpha -> -alpha, phi -> -phi). Each is transpiled once
  (ibm_kingston, optimization level 3, seed 7), then run as 10 Pauli-twirled copies (2-qubit-gate twirling, seeds 1000-1009).
  Each copy gets X-X dynamical decoupling (ALAP), 100 shots per copy.
- 12 entries x 2 circuits x 10 copies = 240 PUBs and 24,000 shots, in ONE Sampler job on ibm_kingston, in the order of the
  hidden file (per entry: x and x' alternating, copy by copy). max_execution_time is 60 s; the script cancels the job if IBM's
  estimate is above 40 s.

## Blinding

1. Someone other than Arnav and other than Claude writes `hidden_settings.txt`. Line 1 is `salt: ` followed by at least 16 random
   characters. Then come exactly 12 labels, one per line, each from the 5 above, in any mix.
2. Only its SHA-256 is committed, in `HIDDEN_SHA256.txt`. The salt matters: without it, the 5^12 (about 244 million) possible
   lists could be hashed in seconds and the list read back from the hash. `hidden_settings.txt` is in `.gitignore`.
3. `blind_test.py submit` refuses to run unless the file's SHA-256 matches the committed one. Nothing before `unblind` prints a
   label. Nobody inspects the hidden file or the transpiled circuits before unblinding.
4. `classify` uses only the measured counts. It writes `blind_predictions.json`, which is **committed before** `unblind` reads the
   labels (`unblind` refuses otherwise). The hidden file itself is committed only after unblinding, so its hash can be checked.

## Features and decision rule (fixed now)

For each entry, the 10 copies are summed and outcomes 6 and 7 are discarded. Sites: 0 = junction, 1 = third arm, 2 = arm 1,
3 = arm 2. Dn = n(arm 1) - n(arm 2) per shot.

- **A = [Dn(x) - Dn(x')] / 2**: the chirality signal, as in PREREG3.
- **G = P(c1) + P(c2) - P(c3) - P(c4)**, over x and x' together, where c1 and c2 are "junction + arm 1 or 2" and c3 and c4 are
  "third arm + arm 1 or 2". G is unchanged by the mirror. It separates bosons from fermions when A = 0.

**Rule:** A >= +0.36 -> `anyon+0.5`; A <= -0.36 -> `anyon-0.5`; otherwise G >= 0.40 -> `boson or magnet`; otherwise -> `fermion`.

Both thresholds are midpoints of the exact noiseless values: A = 0.725 vs 0, and G = 0.828 (boson) vs -0.031 (fermion). Neither
was tuned on any data.

**Why `boson` and `magnet` form one class.** On a tree graph a Peierls phase is a pure gauge choice. The magnet circuit therefore
gives exactly the same outcome probabilities as the boson circuit: exact A = 0 and G = 0.828 for both. Every possible measurement
of these circuits gives identical results, so no classifier can separate them, and none is claimed to. That a magnetic phase
cannot fake the anyon signal is itself part of what is tested.

## Scoring (fixed now)

- True class: `anyon+0.5`, `anyon-0.5` and `fermion` map to themselves; `boson` and `magnet` both map to `boson or magnet`.
- **PASS** if all 12 entries are classified correctly. **FAIL** otherwise. The result is reported as is, with the number correct.
- Also reported, not part of the verdict: any `magnet` entry called an anyon (the key false positive), A and G with their
  sigmas and the margin to each threshold for every entry, and the QPU seconds used.

## Simulation before hardware (`blind_sim.json`)

**ibm_kingston noise model, twirling and DD as above:**

| class | A | G |
|---|---|---|
| anyon+0.5 | +0.658 | – |
| anyon-0.5 | -0.658 | – |
| boson | 0.000 | 0.753 |
| fermion | -0.003 | -0.025 |
| magnet | 0.000 | 0.754 |

Classifier accuracy, from 4,000 random 12-entry lists per shot count:

| shots per copy | entries correct | all 12 correct |
|---|---|---|
| 5 | 99.994% | 99.9% |
| 10 to 100 | 100% | 100% |

**Real hardware shots from Dec 18:** these were untwirled, so they still carry the coherent offset. Resampled at 500 to 10,000 shots
per circuit, every class was 100% correct.

| class | A | G |
|---|---|---|
| anyons | ±0.648 | – |
| boson | 0.000 | 0.764 |
| fermion | +0.015 | -0.011 |
| magnet | +0.016 | 0.746 |

At 100 shots per copy, each A has sigma of about 0.008–0.01, so every class sits at least 25 sigma from its threshold. The test
therefore checks for gross failures: a wrong circuit, wrong signs, a mislabelled readout, or drift large enough to move a whole
class. It does not probe fine noise effects.

**QPU time estimate:** the PREREG3 jobs used 22 QPU s each for 240 PUBs x 300 shots of the same twirled + DD circuits. This job has
240 PUBs x 100 shots, so the estimate is 8 to 22 s. Free time left before this test: 470 s.

## Fixed code

- `blind_test.py` SHA-256: `b5ee75092c29c5e358616166ab3c7e63875d2b784137400c9d3e5250c62f969c`.
- No hardware job is submitted until Arnav approves it, after seeing the remaining free minutes and this estimate.
