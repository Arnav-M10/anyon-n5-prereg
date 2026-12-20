# Pre-registration 2: fermiondet N=5 blind test

Written and committed after the fermiondet N=5 network was trained and evaluated, and BEFORE any N=5 lattice
reference or extrapolation exists.

**Rule (Arnav, Dec 18):** PASS if E is within 0.3% of the lattice reference at alpha = 0, 0.25, 0.5 and 0.75;
end slopes reported as the self-check.

Files: `fd2_N5_s0.json` (float64 evaluation, M = 8192 x 40, 11 alphas) and `fd_same_fd2_N5_s0.json` (same-sample end slopes).
Code: `fermiondet2.py`, sha256 `3d35fe2000e2f424b3eff2d32c028919440cec92072f83c108f9a5261cbc811e`.

## Failed first attempt (disclosed)

A first fermiondet N=5 run (original design, `fermiondet_pinn.py`) was stopped on Dec 19 at step 2018 of 8000, after an offline
diagnosis that used no N=5 reference: its training loss stopped improving after about step 250, and its energy at alpha = 0
(136.6) was 17.6% above the old N=5 network's (116.2) on the same samples; it jumped from 121.5 at alpha = 0.02 because training
never sampled alpha = 0 exactly. Its learned junction exponent fell to gamma(1) = -1.58 (infinite Monte Carlo variance of the
kinetic term for alpha > 0.875, divergent kinetic integral for alpha > 0.986) and 7 float32 overflows occurred near the junction.
That run was not evaluated as a prediction; its checkpoints and logs are kept locally.

This second run changes only: (1) alpha = 0 and alpha = 1 are in every training step's alpha draws, besides the 4 stratified
draws; (2) gamma(alpha) is bounded to (0.5, 4) by a sigmoid map; (3) the envelope is computed as prod(d/r) * r^gamma, identical
in float64 to the old form (checked to 4e-14 in E); (4) warm start of the shared trunk and the boson output a0 from the old N=5
network (no reference values used). Before it, a short N=3 check with the same changes was run against fermiondet N=3.
