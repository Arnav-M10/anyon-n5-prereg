"""Blind test #2 (PREREG5): draw the shape from a drand round. The round number is in blind5_round.txt (one integer), which does not
exist until Arnav says so. Same SHA-256 method as PREREG4 Amendment 3 (blind_test.labels_from_randomness), new domain prefix:
  byte stream = SHA-256(b"PREREG5|shape|" + randomness bytes + i as 4-byte big-endian), i = 0, 1, ...; read 4-byte big-endian unsigned
  integers u; uniform(n): take the next u, reject if u >= (2**32 // n) * n, else u % n. Shape = candidates()[uniform(number of candidates)].
Usage: python blind5_draw.py selftest     candidate list + method checks on made-up randomness (no beacon round is read)
       python blind5_draw.py draw         guards, then writes blind5_shape.json"""
import os, sys, json, time, hashlib, subprocess, itertools
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import blind_test as BT, geos
PREFIX = b"PREREG5|shape|"; LEAD = 3600
FROZEN = ["geos.py", "star_pinn.py", "star_lattice.py", "star_grade.py", "lattice_ref.py", "blind_test.py", "blind5_draw.py", "blind5_run.py"]
git = lambda *a: subprocess.run(["git", *a], cwd=HERE, capture_output=True, text=True)

class Stream:
    def __init__(self, rnd_hex, prefix=PREFIX): self.seed, self.prefix, self.i, self.buf = bytes.fromhex(rnd_hex), prefix, 0, b""
    def u32(self):
        while len(self.buf) < 4: self.buf += hashlib.sha256(self.prefix + self.seed + self.i.to_bytes(4, "big")).digest(); self.i += 1
        v = int.from_bytes(self.buf[:4], "big"); self.buf = self.buf[4:]; return v
    def uniform(self, n):
        lim = (2**32 // n) * n
        while True:
            v = self.u32()
            if v < lim: return v % n

def on_origin(files):
    if git("fetch", "origin").returncode: sys.exit("STOP: git fetch origin failed")
    for f in files:
        if not git("log", "origin/main", "--format=%h", "--", f).stdout.strip(): sys.exit(f"STOP: {f} is not on origin/main")
        if git("diff", "--quiet", "origin/main", "--", f).returncode: sys.exit(f"STOP: {f} differs from origin/main")

def round_guard():
    """PREREG5, the round file and all frozen code are on origin/main unchanged; the round was set >= 1 h ahead and is published."""
    on_origin(["PREREG5.md", "blind5_round.txt"] + FROZEN); R = int(open(os.path.join(HERE, "blind5_round.txt")).read())
    if f"Round: {R}" not in open(os.path.join(HERE, "PREREG5.md"), encoding="utf-8").read(): sys.exit("STOP: PREREG5.md does not name this round")
    ct = [int(t) for t in git("log", "origin/main", "--format=%ct", "--", "blind5_round.txt").stdout.split()]
    if len(ct) != 1: sys.exit("STOP: blind5_round.txt was committed more than once")
    if BT.round_time(R) - ct[0] < LEAD: sys.exit("STOP: the round was not at least 1 h after the commit that names it")
    if time.time() < BT.round_time(R): sys.exit("STOP: the round has not been published yet")
    return R

def derive(R):
    C = geos.candidates(); rnd = BT.fetch_beacon(R); i = Stream(rnd).uniform(len(C))
    return dict(round=R, randomness=rnd, n_candidates=len(C), index=i, units=list(C[i]), arms=[round(0.05 * u, 2) for u in C[i]])

def draw():
    d = derive(round_guard()); f = os.path.join(HERE, "blind5_shape.json")
    if os.path.exists(f) and json.load(open(f)) != d: sys.exit("STOP: an existing blind5_shape.json differs from the derivation")
    json.dump(d, open(f, "w"), indent=1); print(f"round {d['round']}: candidate #{d['index'] + 1} of {d['n_candidates']}, arms {d['arms']}")

def selftest():
    C = geos.candidates(); from fractions import Fraction as Fr
    brute = [t for t in itertools.product(range(0, 41), repeat=3)      # the rule again, in exact fractions, written independently
             if all(Fr(55, 100) <= Fr(u, 20) <= 1 for u in t) and Fr(t[0] - t[1], 20) >= Fr(1, 10) and Fr(t[1] - t[2], 20) >= Fr(1, 10)
             and Fr(23, 10) <= Fr(sum(t), 20) <= Fr(26, 10)
             and all(sum(abs(Fr(u, 20) - Fr(r)) for u, r in zip(t, ref)) >= Fr(15, 100) for ref in (("1", "0.8", "0.65"), ("1", "0.75", "0.55")))]
    assert sorted(brute, reverse=True) == C, "candidate list"
    for i, t in enumerate(C): print(f"{i + 1:2d}  ({', '.join(f'{0.05 * u:.2f}' for u in t)})  total {0.05 * sum(t):.2f}")
    fake = [hashlib.sha256(b"selftest %d" % k).hexdigest() for k in range(55000)]
    for h in fake[:200]:                                               # same method as PREREG4: rebuild its labels with this stream
        s = Stream(h, b"PREREG4-A3|"); L = list(BT.LABELS) + [BT.LABELS[s.uniform(5)] for _ in range(7)]
        for i in range(11, 0, -1): j = s.uniform(i + 1); L[i], L[j] = L[j], L[i]
        assert L == BT.labels_from_randomness(h), "stream differs from PREREG4"
    n = [0] * len(C)
    for h in fake: n[Stream(h).uniform(len(C))] += 1
    e = len(fake) / len(C); print(f"{len(C)} candidates; PREREG4 stream reproduced on 200 made-up seeds; uniformity chi2 {sum((x - e)**2 / e for x in n):.1f} for {len(C) - 1} dof")

if __name__ == "__main__": {"selftest": selftest, "draw": draw}[sys.argv[1]]()
