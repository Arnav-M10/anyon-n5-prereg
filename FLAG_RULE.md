# Self-check flag rule for the N=5 end slopes (defined AFTER pre-registration)

Written 2026-12-21, after PREREG.md (old N=5 network) and PREREG2.md (fermiondet N=5, commit 3f62fa5) were committed, and BEFORE
any N=5 lattice reference value existed: the N=5 lattice runs had not started; only N=3 and N=4 lattice validation values existed.
PREREG.md and PREREG2.md report the same-sample end slopes as a self-check but give no numeric flag threshold. This rule fills that
gap. It does NOT change either pre-registered PASS/FAIL rule, which are graded exactly as written and reported separately.

**Network end slopes** (from `fd_same_N5.json` and `fd_same_fd2_N5_s0.json`, already committed): the four same-sample
finite-difference slopes S = (E(a) - E(b)) / (a - b), each with its standard error sigma, for (a, b) = (1, 0.95), (1, 0.98),
(0.05, 0) and (0.02, 0).

**Lattice slope:** the same finite difference of the N=5 lattice energies at alpha = 0, 0.02, 0.05, 0.95, 0.98 and 1. Each energy is
extrapolated to zero spacing from the k = 1 and k = 1.25 grids with E(h) = E0 + c h^2 (h = h_eff). The lattice slope's own
uncertainty is not included.

**Flag:** a network end slope is a FLAG if |S_network - S_lattice| > 3 sigma_network.
- The alpha = 0 end is flagged if either (0.05, 0) or (0.02, 0) is a flag.
- The alpha = 1 end is flagged if either (1, 0.95) or (1, 0.98) is a flag.

**Use:**
- A failing alpha counts as "flagged in advance" only if it is alpha = 0 with the alpha = 0 end flagged, or alpha = 1 with the
  alpha = 1 end flagged.
- End slopes cannot flag alpha = 0.25, 0.5 or 0.75; a failure there is reported as not flagged.
- A flagged end whose alpha passes is reported as a false alarm.
