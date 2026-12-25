"""PREREG5 grading with one more drand relay (see PREREG5_GRADING_NOTE.md). The only change to `blind5_run.py grade` is that
https://api3.drand.sh is appended to the relay list of blind_test.py, in this process only. No frozen file is edited, and all frozen
checks run unchanged: two agreeing relays, the mainnet chain hash, randomness = SHA-256(signature), the derived shape.
Usage: python blind5_grade_fallback.py check    the frozen guard with the added relay; no lattice, no grading
       python blind5_grade_fallback.py grade    only when this file and the note are on origin/main and nothing else has graded"""
import os, sys, time, psutil
import blind5_run as R
D, BT = R.D, R.D.BT
RELAY, NOTE, MARK = "https://api3.drand.sh", "PREREG5_GRADING_NOTE.md", "b5_fallback_started.txt"
BT.RELAYS.append(RELAY)                                    # the one change

def others():
    """Any running unchanged grading command or its retry loop."""
    out = []
    for p in psutil.process_iter(["cmdline"]):
        c = [os.path.basename(x) for x in (p.info["cmdline"] or [])]
        if c[-2:] == ["blind5_run.py", "grade"] or c[-1:] == ["prereg5_grade_watch.py"]: out.append(p.pid)
    return out

c = sys.argv[1]
if c not in ("check", "grade"): sys.exit("usage: check | grade")
if c == "grade":                                           # only one grading run may produce the result
    if os.path.exists(R.GR): sys.exit(f"STOP: {R.GR} exists, PREREG5 is already graded")
    if os.path.exists(R.LAT) and not os.path.exists(MARK): sys.exit(f"STOP: {R.LAT} was started by the unchanged command")
    if others(): sys.exit(f"STOP: the unchanged grading command or its retry loop is still running: {others()}")
    D.on_origin([os.path.basename(__file__), NOTE])
D.on_origin(["blind5_shape.json"]); R.guard()              # the committed shape file must equal the derivation from the beacon value
print(f"guard passed with relays {BT.RELAYS}", flush=True)
if c == "grade":
    open(MARK, "a").write(time.strftime("%F %T") + "\n"); R.grade()
