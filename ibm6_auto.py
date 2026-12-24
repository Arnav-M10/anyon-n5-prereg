"""Arnav's OK (Dec 23): submit the ibm_fez PREREG6 job once, after round 6755486, only if every guard passes, the plan is "open",
>= 400 free seconds remain and the estimate is <= 60 s (blind6.submit cancels if IBM's estimate is above 60 s). Then fetch, classify,
commit the predictions and stop. No unblinding. Never reads or prints the key; never prints a label."""
import os, sys, time, json, subprocess
HERE = os.path.dirname(os.path.abspath(__file__)); os.chdir(HERE); sys.path.insert(0, HERE)
import blind6 as B, blind_test as BT
BK = "ibm_fez"; R = B.MACHINES[BK]
def say(s): print(f"[{time.strftime('%Y-%m-%d %H:%M:%S')}] {s}", flush=True); open("IBM6_LOG.md", "a", encoding="utf-8").write(f"- {time.strftime('%Y-%m-%d %H:%M:%S')}: {s}\n")
def commit(msg, files, force=False):
    """commits exactly these files (pathspec), whatever else is staged; stops if git fails"""
    trailer = "Co-Authored-By: Claude Code <noreply@anthropic.com>\nClaude-Session: https://claude.ai/code/session_01Rex6eU3PQfDNgNx4vobgSJ"
    for c in (["git", "add", *(["-f"] if force else []), *files], ["git", "commit", "-q", "-m", msg, "-m", trailer, "--", *files]):
        r = subprocess.run(c, capture_output=True, text=True)
        if r.returncode: say(f"git failed: {r.stderr.strip()[:300]}"); sys.exit(3)
while time.time() < BT.round_time(R) + 120: time.sleep(30)
say("round 6755486 published; deriving hidden6_ibm_fez.txt")
if not os.path.exists(B.F("hidden", BK)): B.derive(BK)
say(f"HIDDEN6 SHA-256 {B.committed_hash(BK)} (labels not shown)")
if not os.path.exists(B.F("job", BK)):
    commit("PREREG6 ibm_fez: SHA-256 of the hidden file (drand round 6755486), before submission", [os.path.basename(B.F("hash", BK))], force=True)   # hash only; the case-insensitive ignore rule hidden6_*.txt also matches it
from qiskit_ibm_runtime import QiskitRuntimeService
import ibm_run
svc = QiskitRuntimeService(); rem = ibm_run.check(svc)                  # exits unless the plan is "open"
if rem is None or rem < 400: say(f"NOT SUBMITTED: {rem} free seconds < 400"); sys.exit(1)
say(f"plan open, {rem} free seconds; estimate 9-22 QPU s (cap 60 s); submitting")
if os.path.exists(B.F("job", BK)): say("job file exists; not submitting again")
else:
    try: B.submit(BK)
    except SystemExit as e: say(f"submit stopped: {e}"); sys.exit(1)
J = json.load(open(B.F("job", BK))); job = svc.job(J["job_id"]); say(f"job {J['job_id']} recorded (shuffle seed {J['shuffle_seed']})")
for _ in range(12 * 360):
    st = str(job.status())
    if st in ("DONE", "ERROR", "CANCELLED"): break
    time.sleep(10)
say(f"job status {st}")
if st != "DONE": say("job did not complete; no data. Stopping (resubmission at most once, reported to Arnav)"); sys.exit(2)
B.fetch(BK); B.classify(BK)
C = json.load(open(B.F("counts", BK))); say(f"fetched and classified; QPU seconds {C['quantum_seconds']}")
commit("PREREG6 ibm_fez: raw counts and classifications before unblinding (drand round 6755486)",
       [os.path.basename(B.F(k, BK)) for k in ("job", "counts", "pred")] + ["IBM6_LOG.md", "ibm6_auto.py"])
say("committed counts and predictions: " + subprocess.run(["git", "log", "-1", "--format=%h %ci"], capture_output=True, text=True).stdout.strip() + " -> Arnav pushes; no unblinding before that")
