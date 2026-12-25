"""Blind N=5 test (PREREG8): the run after the draw. Settings are fixed in PREREG8.md and n5hard_pinn.py.
Usage: python blind8_run.py predict    old_a, fd2_a, old_b, fd2_b (one after the other), evaluation, bound checks -> blind8_predictions.json
       python blind8_run.py grade      only when blind8_predictions.json is on origin/main: lattice reference, alpha = 1 check, grading"""
import os, sys, json, time, hashlib, subprocess
HERE = os.path.dirname(os.path.abspath(__file__)); os.chdir(HERE); sys.path.insert(0, HERE)
import blind8_draw as D
N, THR, STAGES = 5, 0.3, ("old_a", "fd2_a", "old_b", "fd2_b"); NEED = dict(old_a=3500, fd2_a=4000, old_b=9000, fd2_b=9000)
EV, BD, LAT, GR, PRED, DONE = "b8_eval.json", "b8_bounds.json", "b8_lattice.json", "b8_grade.json", "blind8_predictions.json", "b8_LATTICE_DONE"
sha = lambda f: hashlib.sha256(open(f, "rb").read()).hexdigest()
def say(s):
    line = f"[{time.strftime('%Y-%m-%d %H:%M:%S')}] {s}"; print(line, flush=True); open("blind8_run_log.txt", "a").write(line + "\n")
def py(*a): return subprocess.run([sys.executable, *map(str, a)], env=dict(os.environ, OMP_NUM_THREADS="4", PYTHONUNBUFFERED="1")).returncode
def gpu_free(): return int(subprocess.run(["nvidia-smi", "--query-gpu=memory.free", "--format=csv,noheader,nounits"], capture_output=True, text=True).stdout or 0)

def guard():
    R = D.round_guard()
    if json.load(open(D.SHAPE)) != D.derive(R): sys.exit(f"STOP: {D.SHAPE} is not the derivation from the round")
    D.register()

def persist(name, *a, need=4000):
    """Repeat until exit 0; every step resumes from its own checkpoint. Exit 6 (20 non-finite draws in a row in one stage): that stage restarts
    once from its own start with its seeds + 100; a second time is a FAIL (technical)."""
    mark, crashes = f"b8_{name}_restart.json", 0
    while True:
        while os.path.exists("PAUSE") or gpu_free() < need: time.sleep(60)
        shift = 100 if os.path.exists(mark) else 0; rc = py("blind8_pinn.py", *a, *([shift] if a[0] == "train" else [])); say(f"{name} exit {rc}")
        if rc == 0: return
        if rc == 6:
            if shift: say(f"{name}: non-finite again after the one allowed restart -> the test is reported as a FAIL (technical)"); sys.exit(6)
            json.dump(dict(stage=name, reason="20 non-finite draws in a row", seed_shift=100, time=time.strftime("%F %T")), open(mark, "w"))
            for e in ("_ckpt.pt", "_ckpt.pt.prev"):
                if os.path.exists(f"b8_{name}{e}"): os.replace(f"b8_{name}{e}", f"b8_{name}_nonfinite{e}")
        elif rc != 3:
            crashes += 1; time.sleep(60)
            if crashes >= 30: sys.exit(f"STOP: {name} crashed 30 times")

def predict():
    guard()
    if os.path.exists(PRED): sys.exit("STOP: predictions already exist")
    if os.path.exists(LAT) or os.path.exists("b8_lat"): sys.exit("STOP: a lattice file for the blind shape exists before the predictions")
    for s in STAGES: persist(s, "train", s, need=NEED[s])
    persist("eval", "eval"); say(f"bound checks exit {py('blind8_pinn.py', 'bounds')} (0 = pass)")
    ev = json.load(open(EV)); T = {s: json.load(open(f"b8_{s}_train.json")) for s in STAGES}
    json.dump(dict(shape=json.load(open(D.SHAPE)), N=N, threshold_pct=THR, seeds=dict(selection=ev["sel_seed"], report=ev["rep_seed"]), report_reps=ev["reps"], predictions=ev["summary"],
                   flagged_alphas=[a for a, r in ev["summary"].items() if r["flag"]], bounds=json.load(open(BD)), training={s: {k: v for k, v in d.items() if k != "geo"} for s, d in T.items()},
                   restarts=[s for s in STAGES if os.path.exists(f"b8_{s}_restart.json")], sha256={f: sha(f) for f in (EV, BD, *(f"b8_{s}_net.pt" for s in STAGES))}), open(PRED, "w"), indent=1)
    say(f"wrote {PRED}: commit it with {D.SHAPE}; Arnav pushes; no lattice run before that")

def grade():
    if os.path.exists(GR): sys.exit(f"STOP: {GR} exists, PREREG8 is already graded")
    D.D5.on_origin([D.SHAPE, PRED]); guard(); P = json.load(open(PRED))
    for f, h in P["sha256"].items():
        if sha(f) != h: sys.exit(f"STOP: {f} changed after the predictions were committed")
    if json.load(open(EV))["summary"] != P["predictions"]: sys.exit("STOP: evaluation and predictions differ")
    t = 0
    while not os.path.exists(DONE):
        t += 1
        if t > 10: sys.exit("STOP: the lattice failed 10 times")
        say(f"lattice exit {py('blind8_lattice.py', 'all')}")
    import star_pinn as S
    ex = S.exact_fermion_E(S.geo_of("BLIND8"), N); d = 100 * (json.load(open(LAT))["_extrap"][f"BLIND8_N{N}"]["1.0"]["E"] / ex - 1); say(f"lattice at alpha = 1 vs exact: {d:+.4f}%")
    if abs(d) > 0.05: sys.exit("STOP: lattice and exact energy differ by more than 0.05% at alpha = 1; report before any verdict")
    import runpy; sys.argv = ["star_grade.py", EV, LAT, "BLIND8", str(N), str(THR), GR]; runpy.run_path("star_grade.py", run_name="__main__")   # in this process, where BLIND8 is registered; exit 8 = safety violation

if __name__ == "__main__": {"predict": predict, "grade": grade}[sys.argv[1]]()
