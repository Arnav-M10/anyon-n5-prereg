# N=5 lattice reference: decision log

Started Dec 21 after PREREG2 (commit 3f62fa5) was pushed. CPU only. Every decision, grid, solver choice, timing and problem is logged here.

## Method and validation before the run
- Model: hard-core anyons on the Y-junction lattice (lattice_ref.py; lattice_lowmem.py is the disk-backed version of the same
  Hamiltonian). The statistics phase is the planar gauge of anyon_hamiltonian. Lumped site weights; continuum limit by extrapolation.
- Check: at alpha = 1 the lattice energy equals the free-fermion sum exactly, at every resolution.
- Validation on N=3 against the existing references, with the coarse grids feasible for N=5 (k = 1, 1.25, 1.5) and the h^2+h^3 fit:
  - alpha = 0: 33.8915 vs 33.8902 (+0.004%);
  - alpha = 0.5: 34.2120 vs 34.2120 (0.000%);
  - alpha = 1: 34.5426 vs exact 34.5433 (-0.002%).
  The finer grids (k = 1.5, 2, 3) agree to 0.0013% / 0.0006% / 0.0001%.
- The low-memory solver reproduces the in-RAM solver to 1e-10 (N=3 k=1 at alpha = 0.5 and 1; N=4 k=1.25 at alpha = 0.25).
- Memory rule (user, latest): use as much RAM as needed, keep about 2 GB free for Windows. The in-RAM solver is used wherever a grid
  fits; the low-memory solver only for grids that do not. No grid is skipped.
- Grid plan: N=5 at k = 1, 1.25, 1.5, 1.75, 2. The finest, k = 2, has h = 0.025 on every arm, V = 96 sites and 61,124,064
  configurations; it was added as the finest grid because it is uniform like k = 1. N=4 validation grids: k = 1, 1.25, 1.5, 2.
  Extra alphas 0.02, 0.05, 0.95, 0.98 on N=5 k = 1 and 1.25 give the lattice's own end slopes. Neither pre-registration gives a
  numeric flag threshold, so a slope counts as a flag if it is more than 3 sigma from the lattice slope.
- Grading: n5_grade.py applies PREREG.md and PREREG2.md exactly as written (point estimates against 0.3%; sigmas reported alongside).

## Run log
- 2026-12-21 03:16:21: driver started
- 2026-12-21 03:16:21: N=4 k=1.0: grid m = [20, 16, 13] steps per arm (h = 0.05000, 0.05000, 0.05000), V = 47 sites, 178,365 configurations; in-RAM estimate 0.1 GB, RAM used by other programs now 24.1 GB of 31.7 GB -> in-RAM solver
- 2026-12-21 03:16:21: N=4 k=1.25: grid m = [25, 20, 16] steps per arm (h = 0.04000, 0.04000, 0.04063), V = 59 sites, 455,126 configurations; in-RAM estimate 0.3 GB, RAM used by other programs now 24.1 GB of 31.7 GB -> in-RAM solver
- 2026-12-21 03:16:21: N=4 k=1.5: grid m = [30, 24, 20] steps per arm (h = 0.03333, 0.03333, 0.03250), V = 72 sites, 1,028,790 configurations; in-RAM estimate 0.7 GB, RAM used by other programs now 24.1 GB of 31.7 GB -> in-RAM solver
- 2026-12-21 03:19:04: N=4 k=1.5 in-RAM solver (lattice_ref.py): exit 0, 2.7 min; N4_k1.5 alpha=0.0: E=66.350837 (34s); N4_k1.5 alpha=0.25: E=66.482677 (33s); N4_k1.5 alpha=0.5: E=66.806051 (31s); N4_k1.5 alpha=0.75: E=67.137306 (30s); N4_k1.5 alpha=1.0: E=67.277052 (32s)  free-fermion sum 67.277052
- 2026-12-21 03:19:04: N=4 k=2.0: grid m = [40, 32, 26] steps per arm (h = 0.02500, 0.02500, 0.02500), V = 96 sites, 3,321,960 configurations; in-RAM estimate 2.2 GB, RAM used by other programs now 24.1 GB of 31.7 GB -> in-RAM solver
- 2026-12-21 03:19:11: FLAG_RULE.md committed (74464db) before any N=5 lattice value existed (checked: no N5 entries in lattice_ref.json, no lat/ N=5 runs).
- 2026-12-21 03:33:06: N=4 k=2.0 in-RAM solver (lattice_ref.py): exit 0, 14.0 min; N4_k2.0 alpha=0.0: E=66.395734 (154s); N4_k2.0 alpha=0.25: E=66.530257 (171s); N4_k2.0 alpha=0.5: E=66.859817 (182s); N4_k2.0 alpha=0.75: E=67.196842 (162s); N4_k2.0 alpha=1.0: E=67.338854 (161s)  free-fermion sum 67.338854
- 2026-12-21 03:33:06: N=5 k=1.0: grid m = [20, 16, 13] steps per arm (h = 0.05000, 0.05000, 0.05000), V = 47 sites, 1,533,939 configurations; in-RAM estimate 1.2 GB, RAM used by other programs now 23.1 GB of 31.7 GB -> in-RAM solver
- 2026-12-21 03:36:45: N=5 k=1.0 in-RAM solver (lattice_ref.py): exit 0, 3.6 min; N5_k1.0 alpha=0.0: E=114.664321 (24s); N5_k1.0 alpha=0.25: E=114.829642 (25s); N5_k1.0 alpha=0.5: E=115.234130 (24s); N5_k1.0 alpha=0.75: E=115.646723 (25s); N5_k1.0 alpha=1.0: E=115.820162 (25s)  free-fermion sum 115.820162; N5_k1.0 alpha=0.02: E=114.665431 (23s); N5_k1.0 alpha=0.05: E=114.671245 (23s); N5_k1.0 alpha=0.95: E=115.812841 (23s); N5_k1.0 alpha=0.98: E=115.818989 (24s)
- 2026-12-21 03:36:45: N=5 k=1.25: grid m = [25, 20, 16] steps per arm (h = 0.04000, 0.04000, 0.04063), V = 59 sites, 5,006,386 configurations; in-RAM estimate 3.9 GB, RAM used by other programs now 22.6 GB of 31.7 GB -> in-RAM solver
- 2026-12-21 03:54:02: N=5 k=1.25 in-RAM solver (lattice_ref.py): exit 0, 17.3 min; N5_k1.25 alpha=0.0: E=114.913745 (111s); N5_k1.25 alpha=0.25: E=115.086091 (113s); N5_k1.25 alpha=0.5: E=115.507219 (111s); N5_k1.25 alpha=0.75: E=115.935982 (117s); N5_k1.25 alpha=1.0: E=116.115976 (111s)  free-fermion sum 116.115976; N5_k1.25 alpha=0.02: E=114.914902 (115s); N5_k1.25 alpha=0.05: E=114.920965 (114s); N5_k1.25 alpha=0.95: E=116.108381 (121s); N5_k1.25 alpha=0.98: E=116.114758 (111s)
- 2026-12-21 03:54:02: N=5 k=1.5: grid m = [30, 24, 20] steps per arm (h = 0.03333, 0.03333, 0.03250), V = 72 sites, 13,991,544 configurations; in-RAM estimate 10.9 GB, RAM used by other programs now 22.5 GB of 31.7 GB -> does not fit in RAM -> low-memory solver
- 2026-12-21 03:54:39: N=5 k=1.5: low-memory structure ready (dim 13,991,544, 35 parts on disk, 0.6 min for the last build call)
- 2026-12-21 03:54:39: N=5 k=1.5 alpha=0.0: low-memory Lanczos started (1 running, free RAM 8942 MB, about 1070 MB per job)
- 2026-12-21 03:54:59: N=5 k=1.5 alpha=0.25: low-memory Lanczos started (2 running, free RAM 8333 MB, about 1070 MB per job)
- 2026-12-21 03:55:19: N=5 k=1.5 alpha=0.5: low-memory Lanczos started (3 running, free RAM 8169 MB, about 1070 MB per job)
- 2026-12-21 03:55:39: N=5 k=1.5 alpha=0.75: low-memory Lanczos started (4 running, free RAM 7479 MB, about 1070 MB per job)
- 2026-12-21 03:55:59: N=5 k=1.5 alpha=1.0: low-memory Lanczos started (5 running, free RAM 7272 MB, about 1070 MB per job)
- 2026-12-21 04:24:49: N=5 k=1.5 alpha=0.25: low-memory Lanczos converged, E = 115.23182674 after 213 iterations, 29.8 min
- 2026-12-21 04:24:49: N=5 k=1.5 alpha=1.0: low-memory Lanczos converged, E = 116.28754250 after 204 iterations, 28.8 min
- 2026-12-21 04:25:19: N=5 k=1.5 alpha=0.5: low-memory Lanczos converged, E = 115.66400572 after 211 iterations, 30.0 min
- 2026-12-21 04:25:49: N=5 k=1.5 alpha=0.0: low-memory Lanczos converged, E = 115.05476150 after 224 iterations, 31.2 min
- 2026-12-21 04:25:49: N=5 k=1.5 alpha=0.75: low-memory Lanczos converged, E = 116.10332429 after 215 iterations, 30.2 min
- 2026-12-21 04:26:19: N=5 k=1.75: grid m = [35, 28, 23] steps per arm (h = 0.02857, 0.02857, 0.02826), V = 84 sites, 30,872,016 configurations; in-RAM estimate 24.2 GB, RAM used by other programs now 22.7 GB of 31.7 GB -> does not fit in RAM -> low-memory solver
- 2026-12-21 04:27:42: N=5 k=1.75: low-memory structure ready (dim 30,872,016, 78 parts on disk, 1.4 min for the last build call)
- 2026-12-21 04:27:42: N=5 k=1.75 alpha=0.0: low-memory Lanczos started (1 running, free RAM 8587 MB, about 1636 MB per job)
- 2026-12-21 04:28:02: N=5 k=1.75 alpha=0.25: low-memory Lanczos started (2 running, free RAM 8194 MB, about 1636 MB per job)
- 2026-12-21 04:28:22: N=5 k=1.75 alpha=0.5: low-memory Lanczos started (3 running, free RAM 7337 MB, about 1636 MB per job)
- 2026-12-21 04:28:42: N=5 k=1.75 alpha=0.75: low-memory Lanczos started (4 running, free RAM 6723 MB, about 1636 MB per job)
- 2026-12-21 04:29:02: N=5 k=1.75 alpha=1.0: low-memory Lanczos started (5 running, free RAM 5372 MB, about 1636 MB per job)
- 2026-12-21 04:29:22: Claude Code's background wait loop (not the solver) was stopped by the host because free RAM ran low. Driver PID 65672 and its 5 Lanczos jobs were unaffected (free RAM 3.9 GB, above the 2 GB floor). Restarted the wait loop.
- 2026-12-21 05:44:22: N=5 k=1.75 alpha=0.25: low-memory Lanczos converged, E = 115.31202822 after 232 iterations, 76.3 min
- 2026-12-21 05:45:22: N=5 k=1.75 alpha=0.0: low-memory Lanczos converged, E = 115.13211353 after 239 iterations, 77.7 min
- 2026-12-21 05:47:22: N=5 k=1.75 alpha=0.5: low-memory Lanczos converged, E = 115.75082376 after 241 iterations, 79.0 min
- 2026-12-21 05:47:52: N=5 k=1.75 alpha=1.0: low-memory Lanczos converged, E = 116.38307080 after 241 iterations, 78.8 min
- 2026-12-21 05:49:52: N=5 k=1.75 alpha=0.75: low-memory Lanczos converged, E = 116.19638116 after 251 iterations, 81.2 min
- 2026-12-21 05:50:22: N=5 k=2.0: grid m = [40, 32, 26] steps per arm (h = 0.02500, 0.02500, 0.02500), V = 96 sites, 61,124,064 configurations; in-RAM estimate 47.8 GB, RAM used by other programs now 20.0 GB of 31.7 GB -> does not fit in RAM -> low-memory solver
- 2026-12-21 05:53:08: N=5 k=2.0: low-memory structure ready (dim 61,124,064, 153 parts on disk, 2.8 min for the last build call)
- 2026-12-21 05:53:08: N=5 k=2.0 alpha=0.0: low-memory Lanczos started (1 running, free RAM 11314 MB, about 2652 MB per job)
- 2026-12-21 05:53:28: N=5 k=2.0 alpha=0.25: low-memory Lanczos started (2 running, free RAM 10014 MB, about 2652 MB per job)
- 2026-12-21 05:53:48: N=5 k=2.0 alpha=0.5: low-memory Lanczos started (3 running, free RAM 8862 MB, about 2652 MB per job)
- 2026-12-21 05:54:08: N=5 k=2.0 alpha=0.75: low-memory Lanczos started (4 running, free RAM 7329 MB, about 2652 MB per job)
- 2026-12-21 05:54:28: N=5 k=2.0 alpha=1.0: low-memory Lanczos started (5 running, free RAM 6022 MB, about 2652 MB per job)
- 2026-12-21 05:56:18: N=5 k=2.0 alpha=0.25: exit 3 (memory guard; resumes from its checkpoint)
- 2026-12-21 05:56:18: N=5 k=2.0 alpha=0.25: low-memory Lanczos started (5 running, free RAM 5349 MB, about 2652 MB per job)
- 2026-12-21 05:57:08: N=5 k=2.0 alpha=0.0: exit 3 (memory guard; resumes from its checkpoint)
- 2026-12-21 05:57:08: N=5 k=2.0 alpha=0.5: exit 3 (memory guard; resumes from its checkpoint)
- 2026-12-21 05:57:08: N=5 k=2.0 alpha=0.75: exit 3 (memory guard; resumes from its checkpoint)
- 2026-12-21 05:57:08: N=5 k=2.0 alpha=0.25: exit 3 (memory guard; resumes from its checkpoint)
- 2026-12-21 05:57:08: N=5 k=2.0 alpha=0.0: low-memory Lanczos started (2 running, free RAM 11256 MB, about 2652 MB per job)
- 2026-12-21 05:57:28: N=5 k=2.0 alpha=0.5: low-memory Lanczos started (3 running, free RAM 9780 MB, about 2652 MB per job)
- 2026-12-21 05:57:48: N=5 k=2.0 alpha=0.75: low-memory Lanczos started (4 running, free RAM 8144 MB, about 2652 MB per job)
- 2026-12-21 05:58:08: N=5 k=2.0 alpha=0.25: low-memory Lanczos started (5 running, free RAM 6684 MB, about 2652 MB per job)
- 2026-12-21 05:58:58: N=5 k=2.0 alpha=0.75: exit 3 (memory guard; resumes from its checkpoint)
- 2026-12-21 05:58:58: N=5 k=2.0 alpha=0.25: exit 3 (memory guard; resumes from its checkpoint)
- 2026-12-21 05:58:58: N=5 k=2.0 alpha=0.75: low-memory Lanczos started (4 running, free RAM 8049 MB, about 2652 MB per job)
- 2026-12-21 05:59:18: N=5 k=2.0 alpha=0.25: low-memory Lanczos started (5 running, free RAM 5718 MB, about 2652 MB per job)
- 2026-12-21 06:00:08: N=5 k=2.0 alpha=0.5: exit 3 (memory guard; resumes from its checkpoint)
- 2026-12-21 06:00:08: N=5 k=2.0 alpha=0.5: low-memory Lanczos started (5 running, free RAM 7163 MB, about 2652 MB per job)
- 2026-12-21 06:00:58: N=5 k=2.0 alpha=0.75: exit 3 (memory guard; resumes from its checkpoint)
- 2026-12-21 06:00:58: N=5 k=2.0 alpha=0.75: low-memory Lanczos started (5 running, free RAM 6745 MB, about 2652 MB per job)
- 2026-12-21 06:01:48: N=5 k=2.0 alpha=0.75: exit 3 (memory guard; resumes from its checkpoint)
- 2026-12-21 06:01:48: N=5 k=2.0 alpha=0.75: low-memory Lanczos started (5 running, free RAM 6472 MB, about 2652 MB per job)
- 2026-12-21 09:05:38: N=5 k=2.0 alpha=0.0: low-memory Lanczos converged, E = 115.18190181 after 272 iterations, 188.5 min
- 2026-12-21 09:06:08: N=5 k=2.0 alpha=1.0: low-memory Lanczos converged, E = 116.44563153 after 271 iterations, 191.7 min
- 2026-12-21 09:11:38: N=5 k=2.0 alpha=0.75: low-memory Lanczos converged, E = 116.25723310 after 276 iterations, 189.8 min
- 2026-12-21 09:13:08: N=5 k=2.0 alpha=0.25: low-memory Lanczos converged, E = 115.36384695 after 282 iterations, 193.8 min
- 2026-12-21 09:13:08: N=5 k=2.0 alpha=0.5: low-memory Lanczos converged, E = 115.80731983 after 282 iterations, 193.0 min
- 2026-12-21 09:13:38: all grids done -> extrapolating and grading (n5_grade.py)
- 2026-12-21 09:13:43: n5_grade.py exit 0; output in N5_GRADE.md / n5_grade.json
- 2026-12-21 09:15:03: Reviewed N5_GRADE.md. The wait loop printed 'DRIVER GONE' only because the driver exited normally right after writing LATTICE_DONE. No solver processes remain. The lat/ scratch data was kept.
