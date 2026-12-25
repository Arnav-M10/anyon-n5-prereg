# PREREG5 grading note: one more drand relay as a fallback

Written 2026-12-25 00:30:19 CST, after the predictions were pushed and **before any lattice energy or grade exists for the drawn shape
(0.90, 0.75, 0.65)**. PREREG5.md and all frozen files are unchanged.

## What failed
- The predictions (commit e1c1a51) were pushed to GitHub at 2026-12-25 00:08:39 CST.
- `python blind5_run.py grade` was started at 00:09:23 CST and stopped at 00:09:26 with:
  `STOP: round 6756446 not available from two relays`.
- The frozen code reads the drand round again before grading and needs two agreeing relays out of three. Tested directly at about
  00:10 and again at 00:29 CST:

| Relay | In the frozen list | Answer |
|---|---|---|
| api.drand.sh | yes | round 6756446, equal to the committed value |
| drand.cloudflare.com | yes | HTTP 403 Forbidden |
| api2.drand.sh | yes | HTTP 502 Bad Gateway |
| api3.drand.sh | no | round 6756446, equal to the committed value |

- The unchanged command has been repeated every 5 minutes since 00:10:56 CST. When this note was written, 5 attempts had stopped at
  this same check. It runs before any lattice work.

## The exact change
`blind5_grade_fallback.py` adds `https://api3.drand.sh` to the relay list of blind_test.py, in its own process only, and then calls the
frozen `blind5_run.grade()`. drand's documentation (https://docs.drand.love/developer/) lists api3.drand.sh as a public
mainnet endpoint, next to the three relays above.

Everything else is the frozen code:
- At least two relays must answer, and all that answer must agree.
- The chain hash must be the mainnet one, 8990e7a9aaed2ffed73dbd7092123d6f289930540d7651336225dc172e51b2ce.
- The randomness must equal SHA-256(signature).
- The shape derived from the beacon value must equal blind5_shape.json.
- The lattice grids, the extrapolation, the 0.3% threshold and the grading are untouched.

The wrapper also checks, before it calls the frozen code:
- blind5_shape.json is identical to the version on origin/main.
- For grading, this note and the wrapper are on origin/main.

sha256 of blind5_grade_fallback.py: `93c29b85a2051b0d2e9610a350506b1e58ce440bf56459f10685be871622f7d2`

## Why this cannot change the result
- The beacon value only confirms the shape. The shape was drawn on 2026-12-24 at 17:00 CST with the unchanged code, when two relays of
  the original list agreed, and it was pushed together with the predictions.
- A different value would stop the grading. It could not change the shape, the predictions or the reference.
- Limitation: api.drand.sh and api3.drand.sh share a domain, so they may be less independent of each other than of Cloudflare's relay.

## State of the lattice
- No PREREG5 lattice file (b5_lattice_N4.json) or grade file (b5_grade_N4.json) exists.
- A search of all the project's JSON files found this shape only in the shape, training, network-evaluation and prediction files.
- The wrapper was run only in its `check` mode, which does the beacon and shape checks and computes no energy. A test of its `grade` mode
  refused to start, as intended, because the unchanged command was still being repeated.

## One result only
- If the unchanged command gets through before this commit is pushed, its result is the official one and the wrapper is not used.
- Otherwise the repeats are stopped, the push is confirmed on GitHub, and the wrapper grades once.
- The wrapper refuses to start if a grade exists, if the unchanged command has started a lattice, or if that command or its repeat loop
  is running.
- If grading crashes for a technical reason, the same run resumes from the lattice energies already saved.
