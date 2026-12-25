"""Overnight driver for the N=5 hard-Y rehearsal (Arnav, Dec 24). Waits until the PREREG5 predictions are committed and blind5_auto.py has
ended, then: lattice reference (CPU, low priority) beside the four training stages (GPU, one at a time), evaluation, bound checks, gate 0.15%.
Never touches PREREG5. PAUSE file: trainers save and exit, and this driver waits."""
import os, sys, time, json, subprocess
HERE = os.path.dirname(os.path.abspath(__file__)); os.chdir(HERE); PY = sys.executable; ENV = dict(os.environ, PYTHONUNBUFFERED="1", PYTHONIOENCODING="utf-8", OMP_NUM_THREADS="4")
def note(s):
    line = f"[{time.strftime('%F %T')}] {s}"
    with open("n5hard_night_console.txt", "a") as f: f.write(line + "\n")
    with open("PHASE2_LOG.md", "a", encoding="utf-8") as f: f.write(f"- n5hard {line}\n")
def blind_running():
    r = subprocess.run(["powershell", "-NoProfile", "-Command", "(Get-CimInstance Win32_Process -Filter \"Name like 'python%'\").CommandLine"], capture_output=True, text=True)
    return r.returncode != 0 or any("blind5_" in l or "prereg5_launch" in l for l in r.stdout.splitlines())
def committed(): return bool(subprocess.run(["git", "log", "--format=%h", "--", "blind5_predictions.json"], capture_output=True, text=True).stdout.strip())
def gpu_free(): return int(subprocess.run(["nvidia-smi", "--query-gpu=memory.free", "--format=csv,noheader,nounits"], capture_output=True, text=True).stdout or 0)
def call(*a, log): return subprocess.run([PY, *a], stdout=open(log, "a"), stderr=subprocess.STDOUT, env=ENV).returncode
def persist(name, *a, need, tries=30):                     # repeat until exit 0; every step resumes from its own checkpoint
    n = 0; shift = 0
    while True:
        while os.path.exists("PAUSE") or gpu_free() < need: time.sleep(60)
        rc = call("n5hard_pinn.py", *a, *([str(shift)] if a[0] == "train" else []), log=f"console_n5h_{name}.txt"); note(f"{name} exit {rc}")
        if rc == 0: return
        if rc == 6:
            if shift: note(f"{name}: non-finite twice, STOP"); sys.exit(6)
            shift = 100
            for f in (f"n5h_{name}_ckpt.pt", f"n5h_{name}_ckpt.pt.prev"):
                if os.path.exists(f): os.replace(f, f.replace("_ckpt", "_nonfinite_ckpt"))
            note(f"{name}: one technical restart with seeds + 100")
        elif rc != 3:
            n += 1
            if n >= tries: note(f"{name}: {tries} failures, STOP"); sys.exit(1)
            time.sleep(60)
open("n5hard_night_console.txt", "a").write(f"[{time.strftime('%F %T')}] waiting for the PREREG5 predictions\n")
while not (committed() and os.path.exists("prereg5_launch_log.txt") and "blind5_auto exit 0" in open("prereg5_launch_log.txt").read() and not blind_running()): time.sleep(60)
note("PREREG5 predictions are committed; starting the N=5 hard-Y rehearsal"); lat = None
if not os.path.exists("n5hard_LATTICE_DONE"): lat = subprocess.Popen([PY, "n5hard_lattice.py", "all"], stdout=open("n5hard_lattice_console.txt", "a"), stderr=subprocess.STDOUT, env=ENV, creationflags=0x4000)
for s, need in (("old_a", 3500), ("fd2_a", 4000), ("old_b", 9000), ("fd2_b", 9000)): persist(s, "train", s, need=need)
persist("eval", "eval", need=4000); note(f"bounds exit {call('n5hard_pinn.py', 'bounds', log='console_n5h_bounds.txt')}")
tries = 0
while not os.path.exists("n5hard_LATTICE_DONE"):
    if lat is None or lat.poll() is not None:
        tries += 1
        if tries > 10: note("lattice failed 10 times, STOP"); sys.exit(1)
        note("restarting the lattice from its checkpoints"); lat = subprocess.Popen([PY, "n5hard_lattice.py", "all"], stdout=open("n5hard_lattice_console.txt", "a"), stderr=subprocess.STDOUT, env=ENV, creationflags=0x4000)
    time.sleep(60)
rc = call("star_grade.py", "n5h_eval.json", "n5hard_lattice.json", "HARD", "5", "0.15", "n5h_grade.json", log="console_n5h_grade.txt"); G = json.load(open("n5h_grade.json"))
note(f"gate {G['verdict']}: ensemble max |error| {G['max_abs_err_pct']:.3f}% (limit 0.15%), grade exit {rc}" + (" SAFETY VIOLATION, stop and report" if rc == 8 else "")); note("N5HARD_DONE")
