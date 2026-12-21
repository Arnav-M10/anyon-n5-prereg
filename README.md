# anyon-n5-prereg

Pre-registrations and graded results for a science-fair project on **anyons**: particles whose exchange statistics sit between
bosons (α = 0) and fermions (α = 1). The project studies them on networks of quantum wires (Y-junctions and trees).

Each test here was written down and committed **before** the answer it is graded against existed. The git history shows the
order, and every result is reported as it came out, failures included.

## What is in this repository

| File | What it is |
|---|---|
| `PREREG.md` | Rule for the N = 5 blind energy prediction (original neural network) |
| `PREREG2.md` | Rule for the second N = 5 network (fermiondet), with a failed first attempt disclosed |
| `PREREG3.md` | Rule for the IBM hardware test: does Pauli twirling + dynamical decoupling remove an error offset? |
| `FLAG_RULE.md` | A threshold for the networks' self-checks, defined **after** PREREG/PREREG2 but before the answer existed |
| `PREREG4.md` | Rule for a blind classification test on IBM hardware. Outcome: PASS, 12/12 |
| `N5_GRADE.md`, `n5_grade.json` | The N = 5 reference calculation and the official grades |
| `N5_REFERENCE_LOG.md` | Log of every decision made while computing the N = 5 reference |
| `PROGRESS_REPORT.md` | Running lab notebook |
| `*.json` | The network evaluations that were committed together with each rule |
| `blind_test.py`, `blind_sim.json` | Fixed code and simulation for PREREG4 |
| `blind_job.json`, `blind_counts.json`, `blind_predictions.json`, `blind_result.json`, `hidden_settings.txt`, `HIDDEN_SHA256.txt` | The PREREG4 run: job, raw counts, predictions (committed before unblinding), result, hidden list and its hash |

Code that is not in the repository is pinned by its SHA-256 inside the pre-registration that uses it.

## The pre-registrations and their outcomes

### PREREG: N = 5 blind energy prediction, original network. Outcome: **FAIL**

**Question.** A physics-informed neural network (PINN) learned the ground-state energy E(α) of 5 anyons on a Y-junction for every
α at once. Is it within 0.3% of an independent reference that did not exist yet?

**Rule.** PASS if the energy is within 0.3% of the reference at α = 0, 0.25, 0.5 and 0.75, and within 0.3% of the exact fermion
energy at α = 1.

**Reference.** Computed afterwards by exact lattice diagonalisation on 5 grids, up to 61 million configurations, extrapolated to
the continuum. As a check, at α = 1 it matches the exact answer to 0.0001%.

**Result.** It failed at 3 of the 5 points:

| α | 0 | 0.25 | 0.5 | 0.75 | 1 |
|---|---|---|---|---|---|
| error | +0.35% | +0.13% | +0.22% | +0.55% | +0.40% |

Several misses are within about 1σ of the line. The rule grades the point estimate, so it is graded as written.

### PREREG2: N = 5 blind prediction, second network (fermiondet). Outcome: **FAIL**

**Question.** The same test for a redesigned network, which builds the fermion structure into its form. Its rule covers
α = 0, 0.25, 0.5 and 0.75.

**Disclosed failed attempt.** The first run of this design broke down: its junction exponent drifted to an unphysical value.
It was stopped, diagnosed without looking at any answer, and fixed. The fixes were then checked on N = 3 before N = 5 was run
again. All of this is written into PREREG2 itself.

**Result.** It failed at all 4 graded points:

| α | 0 | 0.25 | 0.5 | 0.75 |
|---|---|---|---|---|
| error | +0.31% | +0.70% | +0.46% | +0.45% |

It was −0.11% at α = 1, which is not part of its rule.

### FLAG_RULE: did the networks' self-checks warn in advance? (defined after pre-registration)

**Why it exists.** Both earlier rules said the networks' "end slopes" (how fast E changes near α = 0 and α = 1) would flag bad
points, but gave no threshold. `FLAG_RULE.md` fixed one: a slope more than 3σ from the reference slope counts as a flag.

**When it was written.** After PREREG and PREREG2, but before any N = 5 reference existed. It is reported separately and does not
change either verdict.

**Result.**
- Original network: it flagged its α = 0 and α = 1 failures, and missed α = 0.75.
- fermiondet: it flagged α = 0. End slopes cannot see the middle values, where its other three failures were.

### PREREG3: IBM hardware, Pauli twirling + dynamical decoupling. Outcome: **SUPPORTED**

**Question.** A 3-qubit circuit on IBM's ibm_kingston simulates 2 anyons on a 4-site Y-junction. It measured the predicted
chirality signal A, but also small nonzero values in "null" settings where theory says exactly 0. Hypothesis: these come from
coherent gate errors, so randomising them (Pauli twirling) plus dynamical decoupling should remove them.

**Rule.** SUPPORTED if at least one null is at least 3σ from 0 without the fix, all nulls are below 2σ with it, and each
significant null moves by at least 2σ.

**Result.**

| null | without the fix | with the fix |
|---|---|---|
| A(1), ε_c = 0 | 5.8σ | below 1.6σ |
| control A(0.5) | 10.6σ | below 1.6σ |
| magnet A(π/2) | 3.1σ | below 1.6σ |

The anyon signal stayed at A = 0.64 against a theory value of 0.73. One amendment, equal shots per circuit (an IBM requirement),
was made before anything ran.

### PREREG4: blind classification on IBM hardware. Outcome: **PASS (12/12)**

**Question.** A hidden list holds 12 settings: anyon α = +0.5, anyon α = −0.5, boson, fermion, or a fake
magnet (a magnetic phase on every wire). Using only the measured shots, can the chirality signal A sort them into "anyon +",
"anyon −" or "no statistics signal"?

**Why there are only 3 classes.** On a tree, a magnetic phase can be removed by a change of variables. So bosons, fermions and
the fake magnet all give A = 0 exactly, and they count as one class.

**Rule.** PASS if all 12 entries are classified correctly, with threshold |A/σ| ≥ 5. A boson/fermion split is reported but not
graded.

**Blinding.** No helper was available, so the list came from a public randomness beacon (Amendment 3):
- The source was drand mainnet (League of Entropy), round 6748467.
- The round number was fixed and pushed before that round existed.
- The list is the 5 settings once each, plus 7 drawn at random, then shuffled.
- Anyone can re-derive it from the round number with `python blind_test.py verify_beacon`.

Further safeguards (Amendment 2):
- The classifier saw only shot counts and entry numbers.
- Circuits were submitted in a shuffled order.
- Raw counts and predictions were committed and pushed before unblinding.

**Simulation.** 100% accuracy in the noise model.

**Result.** IBM job `dckopgss3rfc73bcjvkg` on ibm_kingston: 240 circuits × 100 shots, 9 s of QPU time.
- **All 12 entries correct:** 6 anyons, 3 fermions, 1 boson, 2 fake magnets.
- The anyons came out at about ±41σ, and every null was within 1.6σ of zero.
- **No fake magnet was mistaken for an anyon.**
- Guessing 1 of 3 classes at random would get all 12 right with probability (1/3)^12, about 1 in 530,000.
- The ungraded boson/fermion split was also 6/6.

## Plain-language summary

The hardware tests worked. The pre-registered error check caught a real error source, which the fix then removed. In a blind test on
IBM hardware, all 12 settings were classified correctly; the settings came from a public random beacon after the rules were locked. The neural
networks were within 0.23% of the references for 3 and 4 particles, but at 5 particles both missed the 0.3% bar they had committed
to beforehand. That is reported as a failure, not explained away.
