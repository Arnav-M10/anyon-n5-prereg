"""Blind test #2 (PREREG5): the run after the draw. Settings are fixed here and in PREREG5.md.
Usage: python blind5_run.py predict    train old design, then fermiondet (one after the other), evaluate, bound checks -> blind5_predictions.json
       python blind5_run.py grade      only when blind5_predictions.json is on origin/main: lattice reference, extrapolation, grading"""
import os, sys, json, time, hashlib, subprocess
HERE = os.path.dirname(os.path.abspath(__file__)); os.chdir(HERE); sys.path.insert(0, HERE)
import blind5_draw as D
N, STEPS, TSEED, RSEED, SEL, REP, THR = 4, 8000, 4, 1004, 640001, 640002, 0.3
OLD, FD = "b5_old_N4", "b5_fd_N4"; EV, BD, LAT, GR, PRED = "b5_eval_N4.json", "b5_bounds_N4.json", "b5_lattice_N4.json", "b5_grade_N4.json", "blind5_predictions.json"
sha = lambda f: hashlib.sha256(open(f, "rb").read()).hexdigest()
def say(s): print(f"[{time.strftime('%Y-%m-%d %H:%M:%S')}] {s}", flush=True)
def py(*a): return subprocess.run([sys.executable, *map(str, a)]).returncode

def guard():
    R = D.round_guard()
    if json.load(open("blind5_shape.json")) != D.derive(R): sys.exit("STOP: blind5_shape.json is not the derivation from the round")

def train(kind, tag):
    """exit 6 = 20 non-finite draws in a row: one restart from scratch with both seeds + 100. Any other crash resumes from the checkpoint."""
    rf = f"{tag}_restart.json"; crashes = 0
    while not os.path.exists(f"{tag}_net.pt"):
        while os.path.exists("PAUSE"): time.sleep(60)
        add = 100 if os.path.exists(rf) else 0
        rc = py("star_pinn.py", "train", kind, "BLIND", N, STEPS, TSEED + add, RSEED + add, tag); say(f"{tag} exit {rc}")
        if rc == 6:
            if add: say(f"{tag}: non-finite again after the one allowed restart -> the test is reported as a FAIL (technical)"); sys.exit(6)
            json.dump(dict(tag=tag, reason="20 non-finite draws in a row", seeds=[TSEED + 100, RSEED + 100], time=time.strftime("%Y-%m-%d %H:%M:%S")), open(rf, "w"))
            for e in ("_ckpt.pt", "_ckpt.pt.prev"):
                if os.path.exists(tag + e): os.replace(tag + e, tag + "_nonfinite" + e)
        elif rc not in (0, 3):
            crashes += 1; time.sleep(60)
            if crashes >= 20: sys.exit(f"STOP: {tag} crashed 20 times")

def predict():
    guard()
    if os.path.exists(PRED): sys.exit("STOP: predictions already exist")
    train("old", OLD); train("fd1", FD)
    if py("star_pinn.py", "eval", EV, "BLIND", N, SEL, REP, OLD, FD): sys.exit("STOP: evaluation failed")
    say(f"bound checks exit {py('star_pinn.py', 'bounds', BD, 'BLIND', N, OLD, FD)} (0 = pass)")
    ev = json.load(open(EV)); T = {t: json.load(open(f"{t}_train.json")) for t in (OLD, FD)}
    json.dump(dict(shape=json.load(open("blind5_shape.json")), N=N, threshold_pct=THR, seeds=dict(selection=SEL, report=REP), report_reps=ev["rep"]["reps"],
                   predictions=ev["summary"], flagged_alphas=[a for a, r in ev["summary"].items() if r["flag"]], bounds=json.load(open(BD)),
                   training={t: {k: v for k, v in d.items() if k != "geo"} for t, d in T.items()}, restarts=[t for t in (OLD, FD) if os.path.exists(f"{t}_restart.json")],
                   sha256={f: sha(f) for f in (EV, BD, f"{OLD}_net.pt", f"{FD}_net.pt")}), open(PRED, "w"), indent=1)
    say(f"wrote {PRED}: commit it; Arnav pushes; no lattice run before that")

def grade():
    guard(); D.on_origin([PRED]); P = json.load(open(PRED))
    for f, h in P["sha256"].items():
        if sha(f) != h: sys.exit(f"STOP: {f} changed after the predictions were committed")
    if json.load(open(EV))["summary"] != P["predictions"]: sys.exit("STOP: evaluation and predictions differ")
    if py("star_lattice.py", "run", LAT, "BLIND", N, "1,1.25,1.5,1.75,2", "0,0.25,0.5,0.75,1") or py("star_lattice.py", "extrap", LAT): sys.exit("STOP: lattice run failed")
    sys.exit(py("star_grade.py", EV, LAT, "BLIND", N, THR, GR))

if __name__ == "__main__": {"predict": predict, "grade": grade}[sys.argv[1]]()
