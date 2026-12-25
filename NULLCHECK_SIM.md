# Simulation-only note: can the anyon zero-checks find hidden coherent errors?

**Answer: yes in simulation, but a standard repeated-gate check is about 8 times more sensitive with the same shots.** No IBM job was run, and
the planned hardware test was shelved.

## Setup
- **Zero-check:** a circuit whose exact Dn is 0. The most sensitive of 384 scanned (128 settings, 3 compiler seeds) is the fermion check: 4-site Y,
  α = 1, ε_c = −1, t = 2.5, 31 CZs. Its slope is about 3.0 per radian; the PREREG3 checks reach at most 0.63, because their gate errors mostly cancel.
- **Planted error:** ZZ(ε) after every CZ. Each CZ + ZZ(ε) is built from two CZs with an RX(−π/2 + ε) between them, so all entries have the same gates.
  - *Clean:* ε = 0. *Coherent:* +ε at every gate. *Random:* the sign of ε is random at every gate and copy.
  - Averaged over signs, the random version is exactly the Pauli twirl of ZZ(ε), so its average gate infidelity is identical.
- **Twirling:** wraps each native CZ. ε sits outside those frames and survives (checked: difference below 1e-12).
- **Natural error:** 12 different coherent error sets (ZZ, ZI, IZ per CZ and pair; over-rotation per qubit). Each reproduces the offsets measured
  without twirling: −0.093 and +0.037, plus −0.007 and +0.026 for the other two checks.
- **Other noise (assumed values):** 0.25% per CZ, 0.025% per single-qubit pulse, T1 = 250 µs, T2 = 180 µs, readout errors 0.6% and 1.2%.
- **Rule:** flag an entry if it differs from the clean reference in the same job by 5σ or more. σ comes from the scatter between twirled copies.
- **Check of the simulator:** it agrees with Qiskit to 2e-12 for planted and natural ZZ errors.

## Results (12 entries, shared reference, 100 shots per copy)
| Planted ε (rad) | Extra infidelity per CZ | Coherent entries caught | All 12 correct |
|---|---|---|---|
| 0.020 | 0.008% | 66% | 33% |
| 0.025 | 0.013% | 91% | 75% |
| 0.030 | 0.018% | 99.1% | 96.8% (worst natural error: 82%) |
| 0.035 | 0.025% | 99.97% | 99.9% (worst: 99.5%) |
| 0.040 | 0.032% | 100% | 100% |

*150 copies per entry (15,000 shots) and 525 reference copies: 232,500 shots, about 95 QPU s.*

- **Smallest error at 5σ:** ε ≈ 0.019 rad in half the cases. ε ≈ 0.030 is needed for 95% of whole jobs.
- **False alarms:** 1 in 422,138 clean or random entries.
- **Cheaper job at ε = 0.04:** 125 copies gives 99.9% (worst 99.1%) in about 80 s; 100 copies gives 99.3% (worst 93.9%) in about 64 s.
- **Drift:** a natural error 30% larger in the reference than in the entries changes nothing (96.8% at ε = 0.03).
- **Without a reference:** no false alarms with twirling. Without twirling, 8 of 12 natural errors cause false alarms more than 5% of the time, and 3 do every time.

## Against standard checks with the same shots
| Check | ε at 5σ (half the cases) | ε for 95% of jobs correct |
|---|---|---|
| Zero-check | 0.019 | 0.030 |
| **Repeated CZ (31 in a row, phase readout)** | **0.0024** | **0.004** |

- **The repeated-gate check wins clearly.** At ε = 0.03 it gets every simulated job right with 1,600 shots per entry instead of 15,000.
- Comparing the whole output distribution with the reference does worse: 27% caught at ε = 0.03, where the zero-check caught 82% (first design, 50 copies).
- **Blind spot:** if ε has opposite signs on the two qubit pairs, the zero-check catches 0.4% (ε = 0.04). On one pair only, it catches 94% or 23%.
- **What the zero-check still offers:** it tests the application circuit itself, and its correct answer is known to be exactly 0.

## Closest prior work
I found no paper with this exact combination, but every ingredient is known, so novelty would be modest. This was a web and arXiv search, not a full
literature review; I read abstracts and key passages only.
1. [Chasseur et al. 2017, arXiv 1710.04563](https://arxiv.org/abs/1710.04563): benchmarking through symmetry conservation.
2. [Prakash and Madhusudhana 2023, arXiv 2311.03452](https://arxiv.org/abs/2311.03452): **closest idea.** Uses symmetries of a Hamiltonian to separate coherent errors from
   shot-to-shot fluctuations.
3. [Kim et al. (IBM) 2021, arXiv 2104.10221](https://arxiv.org/abs/2104.10221): **closest experiment.** Plants a coherent Z error after each CNOT on hardware and separates it from
   incoherent noise.
4. [Vyas 2026, arXiv 2607.26756](https://arxiv.org/abs/2607.26756): plants a known phase on ibm_marrakesh and recovers it to 0.006 rad from the twirl labels, with a zero point.
5. [Kaufmann et al. 2023, arXiv 2307.08741](https://arxiv.org/abs/2307.08741): measures coherent errors in gate layers, robust to Pauli noise, on superconducting hardware.
6. [Sheldon et al. 2015, arXiv 1504.06597](https://arxiv.org/abs/1504.06597): repeats a gate to tell unitary from non-unitary errors.
7. [Wallman et al. 2015, arXiv 1503.07865](https://arxiv.org/abs/1503.07865): unitarity, a measure of how coherent noise is.
8. [Gottesman 2019, arXiv 1907.05950](https://arxiv.org/abs/1907.05950): states that are most sensitive to coherent errors.
9. [Hashim et al. 2020, arXiv 2010.00215](https://arxiv.org/abs/2010.00215): randomized compiling turns coherent errors into random ones on hardware.
10. [Robust phase estimation for CZ, 2025, arXiv 2502.06698](https://arxiv.org/abs/2502.06698): the precise version of the repeated-gate check (search summary only).

## Limits
- The planted error's form is known, and the circuit was chosen to be sensitive to it.
- The noise model is mine, not an IBM calibration. Leakage, crosstalk to other qubits and dynamical decoupling are not simulated.
- QPU time assumes 0.3 ms per shot, 10 ms per circuit and 2 s of overhead, a cautious fit to our earlier jobs.

The simulation code is not part of this commit.
