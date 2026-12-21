# N=5 lattice reference and grading of both N=5 networks

## Validation of the method

| N=4 alpha | lattice (this solver) | existing reference | difference |
|---|---|---|---|
| 0.0 | 66.44752 ± 0.01562 | 66.44942 | -0.0029% |
| 0.25 | 66.58619 ± 0.01578 | 66.58878 | -0.0039% |
| 0.5 | 66.92513 ± 0.01636 | 66.92934 | -0.0063% |
| 0.75 | 67.27063 ± 0.01724 | 67.27625 | -0.0084% |
| 1.0 | 67.41588 ± 0.01769 | 67.42194 (exact fermion) | -0.0090% |

N=5 grids: k=1.0 (h_eff 0.05000), k=1.25 (h_eff 0.04017), k=1.5 (h_eff 0.03311), k=1.75 (h_eff 0.02849), k=2.0 (h_eff 0.02500)

## N=5 lattice reference

| alpha | k=1.0 | k=1.25 | k=1.5 | k=1.75 | k=2.0 | extrapolated | systematic |
|---|---|---|---|---|---|---|---|
| 0.0 | 114.66432 | 114.91374 | 115.05476 | 115.13211 | 115.18190 | **115.34128** | ±0.01024 (0.0089%) |
| 0.25 | 114.82964 | 115.08609 | 115.23183 | 115.31203 | 115.36385 | **115.53138** | ±0.00950 (0.0082%) |
| 0.5 | 115.23413 | 115.50722 | 115.66401 | 115.75082 | 115.80732 | **115.99336** | ±0.00797 (0.0069%) |
| 0.75 | 115.64672 | 115.93598 | 116.10332 | 116.19638 | 116.25723 | **116.46010** | ±0.00683 (0.0059%) |
| 1.0 | 115.82016 | 116.11598 | 116.28754 | 116.38307 | 116.44563 | **116.65496** | ±0.00647 (0.0055%) |

alpha = 1 check: extrapolated 116.65496 vs exact free-fermion 116.65483 (+0.0001%).

## old N=5 network (PREREG.md)

| alpha | E (network) | reference | rel. error | sigma of rel. error | within 0.3%? |
|---|---|---|---|---|---|
| 0.0 | 115.74938 ± 0.21630 | 115.34128 | +0.354% | ±0.188% | NO |
| 0.25 | 115.68507 ± 0.25492 | 115.53138 | +0.133% | ±0.221% | yes |
| 0.5 | 116.25178 ± 0.28381 | 115.99336 | +0.223% | ±0.245% | yes |
| 0.75 | 117.10288 ± 0.26701 | 116.46010 | +0.552% | ±0.229% | NO |
| 1.0 | 117.11589 ± 0.32384 | 116.65483 (exact fermion) | +0.395% | ±0.278% | NO |

- **Official verdict under its own pre-registration (PREREG.md, exactly as written): FAIL**
- For comparison only: under PREREG.md (0.3% at 0, 0.25, 0.5, 0.75 and at alpha = 1 vs exact): FAIL; under PREREG2.md (0.3% at 0, 0.25, 0.5, 0.75): FAIL
- End slopes, reported as the pre-registered self-check (no threshold given there): (E(1)-E(0.95))/0.05 = +2.0839 ± 0.0526; (E(1)-E(0.98))/0.02 = +2.1020 ± 0.0537; (E(0.05)-E(0))/0.05 = -0.4837 ± 0.0256; (E(0.02)-E(0))/0.02 = -0.6529 ± 0.0253

## fermiondet N=5, second attempt (PREREG2.md)

| alpha | E (network) | reference | rel. error | sigma of rel. error | within 0.3%? |
|---|---|---|---|---|---|
| 0.0 | 115.70382 ± 0.22260 | 115.34128 | +0.314% | ±0.193% | NO |
| 0.25 | 116.33494 ± 0.26389 | 115.53138 | +0.696% | ±0.228% | NO |
| 0.5 | 116.52382 ± 0.29232 | 115.99336 | +0.457% | ±0.252% | NO |
| 0.75 | 116.97837 ± 0.26682 | 116.46010 | +0.445% | ±0.229% | NO |
| 1.0 | 116.52421 ± 0.32198 | 116.65483 (exact fermion) | -0.112% | ±0.276% | yes |

- **Official verdict under its own pre-registration (PREREG2.md, exactly as written): FAIL**
- For comparison only: under PREREG.md (0.3% at 0, 0.25, 0.5, 0.75 and at alpha = 1 vs exact): FAIL; under PREREG2.md (0.3% at 0, 0.25, 0.5, 0.75): FAIL
- End slopes, reported as the pre-registered self-check (no threshold given there): (E(1)-E(0.95))/0.05 = +0.0719 ± 0.0397; (E(1)-E(0.98))/0.02 = +0.0786 ± 0.0407; (E(0.05)-E(0))/0.05 = +17.3012 ± 0.3752; (E(0.02)-E(0))/0.02 = +48.9272 ± 1.3859

---

# Self-check flag analysis: DEFINED AFTER PRE-REGISTRATION

This section is not part of either pre-registered verdict. The flag rule is in FLAG_RULE.md (commit 74464db). It was written
after PREREG.md and PREREG2.md, but before any N=5 lattice reference value existed: a slope is a flag if it is more than 3 sigma
from the lattice slope at alpha = 0.02/0.05 and 0.95/0.98.

## old N=5 network (PREREG.md)

| end slope | network | lattice | flag (> 3 sigma from lattice) |
|---|---|---|---|
| (E(1)-E(0.95))/0.05 | +2.0839 ± 0.0526 | +0.1619 | FLAG |
| (E(1)-E(0.98))/0.02 | +2.1020 ± 0.0537 | +0.0649 | FLAG |
| (E(0.05)-E(0))/0.05 | -0.4837 ± 0.0256 | +0.1552 | FLAG |
| (E(0.02)-E(0))/0.02 | -0.6529 ± 0.0253 | +0.0622 | FLAG |

- Failing alphas: [0.0, 0.75, 1.0]. Flagged in advance by the end slopes: [0.0, 1.0]; not flagged: [0.75] (end slopes only probe alpha = 0 and 1; they cannot flag 0.25-0.75).

## fermiondet N=5, second attempt (PREREG2.md)

| end slope | network | lattice | flag (> 3 sigma from lattice) |
|---|---|---|---|
| (E(1)-E(0.95))/0.05 | +0.0719 ± 0.0397 | +0.1619 | no |
| (E(1)-E(0.98))/0.02 | +0.0786 ± 0.0407 | +0.0649 | no |
| (E(0.05)-E(0))/0.05 | +17.3012 ± 0.3752 | +0.1552 | FLAG |
| (E(0.02)-E(0))/0.02 | +48.9272 ± 1.3859 | +0.0622 | FLAG |

- Failing alphas: [0.0, 0.25, 0.5, 0.75]. Flagged in advance by the end slopes: [0.0]; not flagged: [0.25, 0.5, 0.75] (end slopes only probe alpha = 0 and 1; they cannot flag 0.25-0.75).
