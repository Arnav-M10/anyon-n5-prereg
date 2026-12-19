# Pre-registration 3: does Pauli twirling + dynamical decoupling remove the hardware offset?

Written and committed **before** any of these hardware jobs was submitted.

## Background

On ibm_kingston (Dec 18), the 3-qubit anyon circuits (4-site Y, 2 particles, t* = 4.15) showed small nonzero values where exact
theory gives 0. With readout mitigation (TREX) and arm-swap averaging, the eps_c = 0 control gave A(0.5) = -0.041 +- 0.006, and
A(alpha=1, eps_c=0) = +0.022 +- 0.006. Dn(alpha=0) stayed at 0. Simulation (`coherent_sim.py`) shows that coherent gate errors
(ZZ phase per CZ, single-qubit over-rotation) at the 0.1% infidelity level produce residuals of this size, while their Pauli-twirled
versions, at the same average infidelity, produce residuals 10-100x smaller.

**Hypothesis H:** the offset is a coherent gate error, so Pauli twirling of the two-qubit gates plus X-X dynamical decoupling removes it.

## Design (fixed in `ibm_twirl.py`, SHA-256 given below)

- Backend ibm_kingston, Sampler, encoding A (configuration j on bitstring j) except where stated; outcomes 6 and 7 are discarded.
- 12 circuits: Dn(alpha=0, eps_c=-2) in encoding A and in the arm-swapped encoding B (configurations on arm 1 and arm 2 exchanged; Dn = n(arm 1) - n(arm 2)); alpha = +-1 at eps_c = -2; alpha = +-1 at eps_c = 0; control alpha = +-0.5 at eps_c = 0;
  magnet null phi = +-pi/2 (alpha = 0, eps_c = -2); signal alpha = +-0.5 at eps_c = -2.
- **OFF:** the plain transpiled circuit (optimization level 3, seed 7), 3000 shots.
- **ON:** 10 Pauli-twirled copies (two-qubit gate twirling, seeds 1000-1009), each with X-X dynamical decoupling (ALAP), 300 shots each.
- One job per repeat, holding OFF and ON for all 12 settings (132 circuits) in a random order fixed by numpy seed 20261218 + repeat.
  **2 repeats.** Each job is capped at 60 s; the total cap is 180 QPU seconds.

## Quantities

Null quantities (exact value 0): N1 = Dn(alpha=0), averaged over encodings A and B; N2 = A(1) at eps_c = -2; N3 = A(1) at eps_c = 0; N4 = control A(0.5) at eps_c = 0;
N5 = magnet A(pi/2), where A(x) = [Dn(+x) - Dn(-x)] / 2. Signal: A(0.5) at eps_c = -2 (exact +0.725).
Each quantity is computed per repeat and configuration, then the 2 repeats are pooled (inverse-variance weights); z = |value| / sigma.

Why N1 is averaged over two encodings: in the noisy simulation of this design, the single-encoding Dn(0) moved to -0.037 +- 0.012
with DD on, because relaxation during the DD idle periods biases some bitstrings. N2-N5 are differences of a +- pair, which cancels
such a bias; N1 is not, so it is averaged over the two encodings, which cancels it instead. This was fixed before any hardware run.

## Decision rule

1. **INCONCLUSIVE** if no null reaches z >= 3 with OFF (the offset is not reproduced).
2. **SUPPORTED** if at least one null has z >= 3 with OFF, **and** every null has z < 2 with ON, **and** each null that was
   significant with OFF moves by at least 2 sigma (|ON - OFF| / sqrt(sigma_ON^2 + sigma_OFF^2) >= 2).
3. **NOT SUPPORTED** otherwise. Every outcome is reported as is.

Also reported, not part of the decision: the signal A(0.5) with OFF and ON; the difference between the 2 repeats for every quantity
(a difference above 3 sigma is flagged as drift); QPU seconds used.

## Fixed analysis code and simulation check

- `ibm_twirl.py` SHA-256: `8fe190bd3cad136d1af857ed460f0feda38414f597a204edb0859e11e6250f2c`.
- Simulation of this exact design with the ibm_kingston noise model (`ibm_twirl_sim.json`): all nulls within 0.3 sigma of 0, both OFF
  and ON; signal A(0.5) = +0.673 +- 0.007 (OFF) and +0.640 +- 0.007 (ON). Verdict on the simulation: INCONCLUSIVE, as expected,
  because the noise model contains no coherent offset.

## Amendment 1 (before any hardware job was submitted)

The first submission attempt was rejected locally by the IBM Sampler: all circuits of one job must use the same number of shots, so
the OFF circuits (3000 shots) could not share a job with the ON copies (300 shots). Nothing reached the hardware. Change: each OFF
circuit now runs as 10 identical copies of 300 shots (3000 in total, as before); each job therefore holds 240 circuits of 300 shots,
in a random order fixed by the same seeds. Settings, shot totals, pooling, quantities and the decision rule are unchanged.
New `ibm_twirl.py` SHA-256: `8df82f7ea782da14f7a5df8b6c85153fe6524c5afe8dcbeed59d0dbb9612e818`.
