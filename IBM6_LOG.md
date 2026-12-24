# PREREG6 (replication of blind test #1 on other IBM machines): decision log

## Backend selection rule (written before any backend was listed, Dec 23)
1. Candidates: every real backend that `QiskitRuntimeService().backends(simulator=False)` returns for the saved open-plan instance,
   except ibm_kingston.
2. **Operational:** status.operational is True, status_msg is "active", and the backend has at least 3 qubits.
3. **Rank:** the median, over every two-qubit gate entry (cz, ecr or cx) in backend.target, of the reported gate error, read at
   selection time. Entries with no error value are skipped. Ties are broken alphabetically.
4. **Pick** the lowest one or two. If fewer than two pass step 2, use what there is.
5. **Recorded per candidate** in ibm6_calibration.json: name, processor family, qubit count, native 2q gate, median and quartiles of
   the 2q error, median readout error, median T1 and T2, last calibration time, pending jobs, and the selection time.
- The IBM key is never read or printed. The instance plan must be "open".

## Selection result (ibm6_calibration.json)
- Plan: "open". 461 of 600 free seconds remain.
- `backends()` returned only two real machines: ibm_fez and ibm_kingston. ibm_kingston is excluded.
- **Selected: ibm_fez.**

| backend | qubits | status | native 2q | median 2q error | median readout error | median T1 | median T2 | last calibration |
|---|---|---|---|---|---|---|---|---|
| ibm_fez | 156 | operational, active, 0 pending jobs | cz | 0.00251 | 0.0115 | 140 us | 106 us | 2026-12-23 19:29:54 CST |

- So PREREG6 has one machine. (ibm_kingston, for comparison only: median 2q error 0.00203.)

## PREREG6 commit
- d3a3972, 2026-12-23 20:47:40 CST (02:47:40 UTC). Not pushed; Arnav pushes.
- **Round:** 6755486, published 2026-12-24 07:00:00 UTC, which is 4 h 12 min after the commit.
- **Also in the commit:**
  - the circuit dependencies ibm_more.py, ibm_run.py, ibm_prep.py, quench_y.py and tree_anyon_pc_size.py (not tracked before;
    no keys in them);
  - the selection script and record, and the ibm_fez simulation;
  - .gitignore, now with hidden6_*.txt.
- **Next:** after Arnav pushes and the round is published, run derive (prints only the hash). Then show the free seconds and the
  estimate and wait for Arnav's OK before submit.
- 2026-12-24 01:02:20: round 6755486 published; deriving hidden6_ibm_fez.txt
- 2026-12-24 01:02:21: HIDDEN6 SHA-256 bde7f294b1b746e34997637053c400d33c537320611231a8a9b21b13ca699e80 (labels not shown)
- 2026-12-24 01:02:21: git failed: The following paths are ignored by one of your .gitignore files:
HIDDEN6_SHA256_ibm_fez.txt
hint: Use -f if you really want to add them.
hint: Disable this message with "git config set advice.addIgnoredFile false"
- 2026-12-24 01:0x: no job was submitted. Cause: .gitignore's hidden6_*.txt also matches HIDDEN6_SHA256_ibm_fez.txt on Windows (case-insensitive). Fix: force-add that one file (hash only); .gitignore unchanged; labels file still ignored. Wrapper restarted; all guards run again.
- 2026-12-24 01:03:51: round 6755486 published; deriving hidden6_ibm_fez.txt
- 2026-12-24 01:03:51: HIDDEN6 SHA-256 bde7f294b1b746e34997637053c400d33c537320611231a8a9b21b13ca699e80 (labels not shown)
- 2026-12-24 01:04:02: plan open, 461 free seconds; estimate 9-22 QPU s (cap 60 s); submitting
- 2026-12-24 01:05:21: job dcmc7su3bgfs73dt7pig recorded (shuffle seed 3920266270)
- 2026-12-24 01:05:21: job status DONE
- 2026-12-24 01:05:32: fetched and classified; QPU seconds 9
- 2026-12-24 01:05:32: committed counts and predictions: 1f6d9d9 2026-12-24 01:05:32 -0600 -> Arnav pushes; no unblinding before that

## Unblinding (2026-12-24)
- GitHub recorded the push of the predictions (1f6d9d9, within 64cf0b0) at 2026-12-24 07:07:19 UTC. Unblinded after that.
- **ibm_fez: 12/12 correct, PASS** (blind6_result_ibm_fez.json). Machine-level summary: one machine selected, one reported.
- Labels drawn: 4 boson, 3 anyon-0.5, 2 magnet, 2 fermion, 1 anyon+0.5. No magnet was called an anyon.
- Secondary, not graded: 8/8 (fermion against boson-or-flux).
- One completed job, 9 QPU s, no resubmission. The first wrapper attempt (01:02) stopped before contacting IBM; see above.
- The hash of the label file was committed locally before submission (ac209a8, 01:03:51 CST) but reached GitHub only with the
  predictions. The labels can be recomputed from the public round.
