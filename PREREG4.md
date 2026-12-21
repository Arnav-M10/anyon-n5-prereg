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

## Amendment 1 (Dec 21, before the hidden settings file exists and before any hardware job)

Arnav's correction, made after the commit above. The hidden file did not exist yet and no data had been taken, so this amendment
is allowed. It **replaces** the "Features and decision rule" and "Scoring" sections above. Circuits, shots, blinding and
features A and G are unchanged.

**Why.** Bosons, fermions and bosons with a Peierls flux all give A = 0 exactly; the flux on a tree is a pure gauge choice. A alone
therefore cannot separate those three, and calling a boson a flux (or the reverse) is never an error, because they are the same
physics.

**Primary rule (graded).** z_A = A / sigma_A, where sigma_A is the measured standard error of A for that entry:

- z_A >= +5 -> `anyon +` (alpha = +0.5)
- z_A <= -5 -> `anyon -` (alpha = -0.5)
- otherwise -> `no statistics signal`

The threshold of 5 sigma was chosen from what was already known before this test:
- In PREREG3, the twirled + DD hardware nulls all stayed below 2 sigma, while the untwirled offsets reached 10.6 sigma.
- In simulation the anyon entries sit near z_A = ±40.

So 5 sigma leaves room on both sides.

**Secondary split (reported, not graded).** For entries called `no statistics signal`, z_G = (G - 0.40) / sigma_G:

- z_G >= +3 -> `boson or flux`
- z_G <= -3 -> `fermion`
- otherwise `undetermined`

Raw Dn(t*) cannot make this split, because it is exactly 0 for bosons, fermions and flux alike (exact values: all three 0.0000).
The occupation feature G can: exact G = 0.828 for boson and flux, -0.031 for fermion.

**Scoring.**
- True classes: `anyon+0.5` -> `anyon +`; `anyon-0.5` -> `anyon -`; `boson`, `fermion` and `magnet` -> `no statistics signal`.
- **PASS** if all 12 entries get the correct primary class. FAIL otherwise. The number correct is reported either way.
- Also reported, not graded: the secondary split (its truth: boson and magnet -> `boson or flux`, fermion -> `fermion`); any
  magnet or other null entry called an anyon; z_A, z_G and the QPU seconds.

**Simulation of the amended rule (`blind_sim.json`, rerun).** At 100 shots x 10 copies per circuit, with the ibm_kingston noise
model and twirling + DD:

| | value |
|---|---|
| primary accuracy | 100% |
| P(all 12 correct) | 100% (4,000 random lists) |
| secondary accuracy | 100% |
| z_A, anyon entries | ±40.7 median (1st–99th percentile: 36.7 to 45.3) |
| z_A, null entries | between -2.5 and +2.4 (1st–99th percentile) |

At 5 shots per copy, P(all 12 correct) is still 99.1%.

**Resampled real untwirled hardware shots (Dec 18):** 100% at 500 and 1,000 shots per circuit. At 10,000 shots per circuit, the
untwirled coherent offset (A of about 0.016) reaches 5 sigma, and 1.4% of resampled magnet entries were called anyons. This is
why the design keeps twirling + DD and 1,000 shots per circuit. In PREREG3, twirling + DD removed that offset on this hardware.

**QPU estimate:** unchanged, 8 to 22 s of the 470 s left.

**Fixed code after this amendment:** `blind_test.py` SHA-256 `5791d272da929da5cb99420ca520c798c5be168b224c2921eed042eccc1b9886`.
This supersedes the hash above.

## Amendment 2 (Dec 21, before the hidden settings file exists and before any hardware job)

Arnav approved the hardware run on these conditions, and the code was changed to enforce them. Circuits, shots, features,
decision rule and scoring are unchanged from Amendment 1.

1. **No submission before the pushes.** `submit` first runs `git fetch origin` and stops unless all of these hold:
   - commits 5b5df21, 5f55e04 and 1892b15 are on origin/main;
   - `PREREG4.md` and `blind_test.py` are identical to origin/main, so this amendment is pushed and nothing changed since;
   - `HIDDEN_SHA256.txt` is committed on origin/main and identical to the local file.

   It then runs `check`, which verifies the hidden file's SHA-256 and format and that the hidden file is not tracked by git.
2. **The classifier never sees a label.**
   - The classification function is `classify_counts(per_entry)`. Its only input is {entry index: {"x": 8 outcome counts,
     "m": 8 outcome counts}}.
   - `classify` reads only `blind_counts.json`. `fetch` reads only the job file and the IBM results. Neither opens
     `hidden_settings.txt`.
   - The labels are used in exactly two places. `submit` uses them to build the circuits, then deletes them before
     submission. `unblind` reads them to compare.
   - The job file records only entry index, copy number and x/mirror for each circuit.
3. **Shuffled submission order.** The 240 circuits are built in hidden-file order, then submitted in an order shuffled by
   `numpy.random.default_rng(seed)`. The seed is drawn fresh at submission (`secrets.randbelow(2**32)`). The seed is recorded in
   `blind_job.json`, `blind_counts.json` and `blind_predictions.json`. The full permutation is in `blind_job.json`, and every
   circuit's submitted position is in `blind_counts.json`.
4. **Raw counts saved before unblinding.** `fetch` saves every circuit's raw counts, and the summed counts per entry, to
   `blind_counts.json`.
5. **Order of steps.**
   1. `submit` (prints the remaining free seconds).
   2. `fetch` (prints the remaining free seconds after).
   3. `classify`.
   4. Commit `blind_counts.json`, `blind_job.json` and `blind_predictions.json`.
   5. Arnav pushes that commit.
   6. Only then `unblind`, which stops unless `blind_predictions.json` is on origin/main.
6. **Caps.** 100 shots x 10 copies per circuit, 240 circuits, max_execution_time 60 s; the job is cancelled if IBM's estimate
   exceeds 40 s.

**Fixed code after this amendment:** `blind_test.py` SHA-256 `db6bac3089b3775a2a35bc7933721ecff4bc798ce6419a9e27ed58601a12ffda`. This supersedes the hashes above.

## Amendment 3 (Dec 21, before any hidden settings exist and before any hardware job): public randomness beacon

No human helper is available. This amendment replaces the hidden file from Amendment 2 (written by a helper, hash committed by
them) with labels drawn from a public randomness beacon. Everything else is unchanged: circuits, shots, features, decision rule,
scoring, the label-free classifier, the shuffled order, raw counts saved first, and unblinding only after Arnav pushes the
predictions.

**Beacon.**
- drand mainnet, run by the League of Entropy; chain "default", hash
  `8990e7a9aaed2ffed73dbd7092123d6f289930540d7651336225dc172e51b2ce`.
- Rounds come every 30 s. Round r is published at UTC time 1595431050 + 30 (r - 1).

**Round: 6748467**, published 2026-12-21 20:30:30 UTC (14:30:30 CST).
- This is the first round at least 30 minutes after the push of this amendment, **provided the push happens by 20:00:30 UTC
  (14:00:30 CST)**. GitHub's record of the push shows its time.
- If the push is later, this round is void: nothing is derived from it, and a new amendment with a new round is written.
- When this amendment was written (19:01 UTC), the latest published round was 6748287.

**Deterministic derivation** (`labels_from_randomness` in `blind_test.py`). It uses only the round's published
`randomness` (32 bytes, hex):

1. **Byte stream:** SHA-256(`b"PREREG4-A3|"` + randomness bytes + i as 4-byte big-endian), for i = 0, 1, 2, ..., concatenated.
   Read it as 4-byte big-endian unsigned integers u.
2. **uniform(n):** take the next u. If u >= floor(2^32 / n) x n, reject it and take another; otherwise return u mod n.
3. **The 12 labels:** the 5 labels once each, in the order `anyon+0.5, anyon-0.5, boson, fermion, magnet`. Then 7 more, each
   the label at position uniform(5) in that list.
4. **Shuffle (Fisher–Yates):** for i = 11 down to 1, set j = uniform(i + 1) and swap positions i and j. The result, in order,
   is entries 1-12.
5. **`hidden_settings.txt`:** the line `salt: drand-mainnet-round-6748467-<randomness>`, then the 12 labels, one per line.
   Encoding UTF-8, LF line endings, with a final newline. `HIDDEN_SHA256.txt` holds its SHA-256.

**Checks.**
- The randomness is fetched from at least two independent relays: api.drand.sh, drand.cloudflare.com and api2.drand.sh.
- The relays must agree, and the randomness must equal SHA-256(signature), drand's definition. The BLS signature can also be
  verified against the published group key with any drand client.
- `check` and `unblind` re-derive the file from the round and stop if it differs.
- **Anyone can re-derive the labels from the round number alone,** with `python blind_test.py verify_beacon` or by repeating
  steps 1-5 by hand.

**What this changes about blinding.** With a helper, the labels were secret until unblinding. With a beacon, they become public
at 20:30:30 UTC: anyone could compute them, including the operator. The blinding therefore rests on three things:
- `derive`, `check`, `submit`, `fetch` and `classify` never print or store a label anywhere except `hidden_settings.txt`,
  and nobody opens that file or computes the labels by another route before unblinding;
- the classifier receives only counts and entry indices (Amendment 2), so it cannot use the labels even if they are known;
- the predictions are committed and pushed before `unblind`.

The gain is that the selection itself is publicly verifiable and was fixed before anyone could know it.

**Push guard.** The requirement that `HIDDEN_SHA256.txt` be pushed before submission is replaced by two conditions:
- `PREREG4.md` and `blind_test.py` on origin/main must equal the local files, so this amendment is pushed;
- the beacon round must be published.

`HIDDEN_SHA256.txt` is committed together with the predictions. `hidden_settings.txt` stays untracked until unblinding.

**Fixed code after this amendment:** `blind_test.py` SHA-256 `45d65dc413ec231d87a1208fe597f4b945d16eb21fa02a73cf63f02d7bd9c5c7`. This supersedes the hashes above.
