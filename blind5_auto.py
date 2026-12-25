"""Arnav's OK (Dec 24): after round 6756446 and after diagnostic B has fully finished and the GPU is free, run draw, then predict, once,
without waiting. Commits the draw and the predictions, then stops. Never pushes, never grades, never runs beside B."""
import os, sys, time, subprocess
HERE = os.path.dirname(os.path.abspath(__file__)); os.chdir(HERE); sys.path.insert(0, HERE)
import blind_test as BT
R, NEED_MB = 6756446, 9000                    # both N=4 trainings ran unhalved in the rehearsal with about 9.4 GB free
def say(s):
    line = f"[{time.strftime('%Y-%m-%d %H:%M:%S')}] {s}"; print(line, flush=True)
    open("PHASE2_LOG.md", "a", encoding="utf-8").write(f"- blind5_auto {line}\n")
def commit(msg, files):
    t = "Co-Authored-By: Claude Code <noreply@anthropic.com>\nClaude-Session: https://claude.ai/code/session_01Rex6eU3PQfDNgNx4vobgSJ"
    for c in (["git", "add", *files], ["git", "commit", "-q", "-m", msg, "-m", t, "--", *files]):
        r = subprocess.run(c, capture_output=True, text=True)
        if r.returncode: say(f"git failed: {(r.stderr or r.stdout).strip()[:300]}"); sys.exit(3)
    say("committed " + subprocess.run(["git", "log", "-1", "--format=%h %ci"], capture_output=True, text=True).stdout.strip())
def gpu(q): return subprocess.run(["nvidia-smi", f"--query-gpu={q}", "--format=csv,noheader,nounits"], capture_output=True, text=True).stdout.strip()
def ours():                                   # any training or evaluation of this project still running (B included)
    r = subprocess.run(["powershell", "-NoProfile", "-Command", "(Get-CimInstance Win32_Process -Filter \"Name like 'python%'\").CommandLine"], capture_output=True, text=True)
    if r.returncode: return ["process list unavailable"]
    return [l for l in r.stdout.splitlines() if "n5_continue" in l or "star_pinn" in l or "star_lattice" in l]
def run(*a, log): return subprocess.run([sys.executable, *a], stdout=open(log, "a"), stderr=subprocess.STDOUT, env=dict(os.environ, PYTHONUNBUFFERED="1", PYTHONIOENCODING="utf-8")).returncode

while time.time() < BT.round_time(R) + 120 or "B_DONE" not in open("night_ab_console.txt").read(): time.sleep(60)
if not os.path.exists("n5cont_eval.json") or "eval exit 0" not in open("night_ab_console.txt").read(): say("STOP: B ended without a complete evaluation; asking first"); sys.exit(4)
say("round published and B finished; waiting for a free GPU")
low = 0
while ours() or int(gpu("memory.free")) < NEED_MB:
    low += 1
    if low == 60: say(f"still waiting after 1 h: GPU free {gpu('memory.free')} MB")
    time.sleep(60)
for k in range(10):
    rc = run("blind5_draw.py", "draw", log="console_blind5_draw.txt")
    if rc == 0: break
    time.sleep(60)
say("draw: " + open("console_blind5_draw.txt").read().strip().splitlines()[-1])
if rc: sys.exit(1)
commit("PREREG5: shape drawn from drand round 6756446", ["blind5_shape.json"])
say(f"GPU before training: free {gpu('memory.free')} MB of {gpu('memory.total')} MB, utilisation {gpu('utilization.gpu')}%; starting predict")
rc = run("blind5_run.py", "predict", log="console_blind5_predict.txt")
say(f"predict exit {rc}")
if rc: sys.exit(rc)
commit("PREREG5: blind predictions and flags, before any lattice reference", ["blind5_predictions.json", "b5_eval_N4.json", "b5_bounds_N4.json", "b5_old_N4_train.json", "b5_fd_N4_train.json", "blind5_auto.py"])
say("stopped: Arnav pushes; no lattice and no grading before that")
