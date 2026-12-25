"""Runs the frozen `blind5_run.py grade` once, unchanged, and keeps at least 4 GB of RAM free (Arnav, Dec 25): if free RAM falls below 5 GB
the N=5 lattice processes (n5hard_lattice.py only) are suspended and their RAM released; they are resumed when grading ends."""
import os, sys, time, ctypes, subprocess, psutil
HERE = os.path.dirname(os.path.abspath(__file__)); os.chdir(HERE); TRIP = 5000; FB = sys.argv[1:] == ["fallback"]; CMD = "blind5_grade_fallback.py" if FB else "blind5_run.py"   # fallback: PREREG5_GRADING_NOTE.md, one attempt
def log(s): open("prereg5_grade_watch_log.txt", "a").write(f"[{time.strftime('%F %T')}] {s}\n")
free = lambda: psutil.virtual_memory().available / 2**20
def lattice():
    out = []
    for p in psutil.process_iter(["cmdline"]):
        c = p.info["cmdline"] or []
        if len(c) > 1 and "python" in c[0].lower() and os.path.basename(c[1]) == "n5hard_lattice.py": out.append(p)
    return out
def trim(p):
    k = ctypes.windll.kernel32; k.OpenProcess.restype = ctypes.c_void_p; h = k.OpenProcess(0x0500, False, p.pid)
    if h: k.K32EmptyWorkingSet(ctypes.c_void_p(h)); k.CloseHandle(ctypes.c_void_p(h))
def attempt():
    """One run of the frozen command. Returns True only if it stopped at the two-relay beacon check, before any lattice work."""
    held = []; low = free(); t0 = time.time()
    with open("console_b5_grade.txt", "a") as f: f.write(f"--- attempt {time.strftime('%F %T')}\n")
    pos = os.path.getsize("console_b5_grade.txt")
    g = subprocess.Popen([sys.executable, "-u", CMD, "grade"], stdout=open("console_b5_grade.txt", "a"), stderr=subprocess.STDOUT)
    log(f"{CMD} grade started (pid {g.pid}), free RAM {low:.0f} MB, N=5 lattice pids {[p.pid for p in lattice()]}")
    try:
        while g.poll() is None:
            f = free(); low = min(low, f)
            if f < TRIP and not held:
                for p in lattice():
                    try: p.suspend(); held.append(p); trim(p)
                    except psutil.Error as e: log(f"pid {p.pid}: {e}")
                log(f"free RAM {f:.0f} MB: N=5 lattice paused, pids {[p.pid for p in held]}; free now {free():.0f} MB")
            time.sleep(1)
    finally:
        for p in held:
            try: p.resume()
            except psutil.Error as e: log(f"resume pid {p.pid}: {e}")
        log(f"grade exit {g.poll()} after {(time.time() - t0) / 60:.1f} min, lowest free RAM {low:.0f} MB, N=5 lattice {'resumed' if held else 'was never paused'}")
    with open("console_b5_grade.txt") as f: f.seek(pos); out = f.read()
    return g.returncode == 1 and "not available from two relays" in out and not os.path.exists("b5_lattice_N4.json")
while attempt() and not FB: time.sleep(300)
log("WATCH DONE")
