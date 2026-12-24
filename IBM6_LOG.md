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
