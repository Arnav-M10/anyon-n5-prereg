# POST-HOC: both N=5 networks re-evaluated with 10x samples

**Post-hoc, does not change the official verdict.** The official verdicts are in N5_GRADE.md (both FAIL). This re-evaluation was
requested after the official grading. Same networks, same evaluation code, M = 8192 samples x 400 reps instead of x 40
(the first 40 reps are the official samples, so the official numbers are a subset of these).

## old N=5 network (gpu_net_N5.pt, graded under PREREG.md)

| alpha | official (x40) | post-hoc (x400) | reference | rel. error (x400) | sigma | within 0.3%? |
|---|---|---|---|---|---|---|
| 0.0 | 115.74938 ± 0.21630 | 115.69268 ± 0.07812 | 115.34128 | +0.305% | ±0.068% | NO |
| 0.25 | 115.68507 ± 0.25492 | 115.71458 ± 0.08636 | 115.53138 | +0.159% | ±0.075% | yes |
| 0.5 | 116.25178 ± 0.28381 | 116.26998 ± 0.08472 | 115.99336 | +0.238% | ±0.073% | yes |
| 0.75 | 117.10288 ± 0.26701 | 116.83475 ± 0.09117 | 116.46010 | +0.322% | ±0.078% | NO |
| 1.0 | 117.11589 ± 0.32384 | 117.29866 ± 0.09284 | 116.65483 | +0.552% | ±0.080% | NO |

| end slope | official (x40) | post-hoc (x400) |
|---|---|---|
| (E(1)-E(0.95))/0.05 | +2.0839 ± 0.0526 | +2.1039 ± 0.0159 |
| (E(1)-E(0.98))/0.02 | +2.1020 ± 0.0537 | +2.1231 ± 0.0162 |
| (E(0.05)-E(0))/0.05 | -0.4837 ± 0.0256 | -0.4870 ± 0.0087 |
| (E(0.02)-E(0))/0.02 | -0.6529 ± 0.0253 | -0.6553 ± 0.0087 |

## fermiondet N=5, second attempt (fd2_N5_s0_net.pt, graded under PREREG2.md)

| alpha | official (x40) | post-hoc (x400) | reference | rel. error (x400) | sigma | within 0.3%? |
|---|---|---|---|---|---|---|
| 0.0 | 115.70382 ± 0.22260 | 115.63172 ± 0.07883 | 115.34128 | +0.252% | ±0.068% | yes |
| 0.25 | 116.33494 ± 0.26389 | 116.35114 ± 0.08982 | 115.53138 | +0.710% | ±0.078% | NO |
| 0.5 | 116.52382 ± 0.29232 | 116.56675 ± 0.08651 | 115.99336 | +0.494% | ±0.075% | NO |
| 0.75 | 116.97837 ± 0.26682 | 116.70805 ± 0.09157 | 116.46010 | +0.213% | ±0.079% | yes |
| 1.0 | 116.52421 ± 0.32198 | 116.69142 ± 0.09193 | 116.65483 | +0.031% | ±0.079% | yes |

| end slope | official (x40) | post-hoc (x400) |
|---|---|---|
| (E(1)-E(0.95))/0.05 | +0.0719 ± 0.0397 | +0.0710 ± 0.0131 |
| (E(1)-E(0.98))/0.02 | +0.0786 ± 0.0407 | +0.0776 ± 0.0136 |
| (E(0.05)-E(0))/0.05 | +17.3012 ± 0.3752 | +16.9263 ± 0.1127 |
| (E(0.02)-E(0))/0.02 | +48.9272 ± 1.3859 | +47.5664 ± 0.4618 |
