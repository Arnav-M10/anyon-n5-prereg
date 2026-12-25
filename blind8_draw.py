"""Blind N=5 test (PREREG8): the candidate pool, the lock on the shape, and the draw from a drand round. The round number goes into
blind8_round.txt (one integer), which does not exist until Arnav sets it. Same method as PREREG5 (blind5_draw.Stream), new domain prefix:
  byte stream = SHA-256(b"PREREG8|shape|" + randomness bytes + i as 4-byte big-endian), i = 0, 1, ...; read 4-byte big-endian unsigned
  integers u; uniform(n): take the next u, reject if u >= (2**32 // n) * n, else u % n. Shape = pool()[uniform(len(pool()))].
Beacon rules as in blind_test.fetch_beacon (at least two relays, all that answer agree, mainnet chain, randomness = SHA-256(signature));
https://api3.drand.sh is added to its relay list, in this process only.
Usage: python blind8_draw.py selftest     pool + method checks on made-up randomness (no beacon round is read)
       python blind8_draw.py draw         guards, then writes blind8_shape.json"""
import os, sys, json, time, hashlib
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import geos, blind5_draw as D5
BT = D5.BT; PREFIX, LEAD = b"PREREG8|shape|", 3600; DOC, ROUND, SHAPE = "PREREG8.md", "blind8_round.txt", "blind8_shape.json"
if "https://api3.drand.sh" not in BT.RELAYS: BT.RELAYS.append("https://api3.drand.sh")
COMPUTED = [(18, 15, 13)]                                  # the only PREREG5 candidate ever computed: the PREREG5 blind shape (N = 4)
FROZEN = ["geos.py", "star_pinn.py", "star_lattice.py", "star_grade.py", "lattice_ref.py", "lattice_lowmem.py", "blind_test.py", "blind5_draw.py",
          "n5hard_pinn.py", "blind8_draw.py", "blind8_pinn.py", "blind8_lattice.py", "blind8_run.py"]
def pool(): return [t for t in geos.candidates() if t not in COMPUTED]

def round_guard():
    """PREREG8, the round file and all frozen code are on origin/main unchanged; the round was set >= 1 h ahead and is published."""
    D5.on_origin([DOC, ROUND] + FROZEN); R = int(open(os.path.join(HERE, ROUND)).read())
    if f"Round: {R}" not in open(os.path.join(HERE, DOC), encoding="utf-8").read(): sys.exit(f"STOP: {DOC} does not name this round")
    ct = [int(t) for t in D5.git("log", "origin/main", "--format=%ct", "--", ROUND).stdout.split()]
    if len(ct) != 1: sys.exit(f"STOP: {ROUND} was committed more than once")
    if BT.round_time(R) - ct[0] < LEAD: sys.exit("STOP: the round was not at least 1 h after the commit that names it")
    if time.time() < BT.round_time(R): sys.exit("STOP: the round has not been published yet")
    return R

def derive(R, rnd=None):
    C = pool(); rnd = rnd or BT.fetch_beacon(R); i = D5.Stream(rnd, PREFIX).uniform(len(C))
    return dict(round=R, randomness=rnd, n_pool=len(C), index=i, units=list(C[i]), arms=[round(0.05 * u, 2) for u in C[i]])

def draw():
    d = derive(round_guard()); f = os.path.join(HERE, SHAPE)
    if os.path.exists(f) and json.load(open(f)) != d: sys.exit(f"STOP: an existing {SHAPE} differs from the derivation")
    json.dump(d, open(f, "w"), indent=1); print(f"round {d['round']}: shape #{d['index'] + 1} of {d['n_pool']}, arms {d['arms']}")

def register():
    """Makes the shape name BLIND8 usable in this process, only once blind8_shape.json exists and is in the pool. No file is changed."""
    f = os.path.join(HERE, SHAPE)
    if not os.path.exists(f): raise SystemExit("blind shape locked: PREREG8 not pushed / round not drawn yet")
    t = tuple(json.load(open(f))["units"])
    if t not in pool(): raise SystemExit(f"{SHAPE} is not in the PREREG8 pool")
    geos.SHAPES["BLIND8"] = dict(name="BLIND8", L=tuple(round(0.05 * u, 2) for u in t), PHI=geos.Y3); return geos.SHAPES["BLIND8"]

def selftest():
    C = pool(); assert len(geos.candidates()) == 11 and len(C) == 10 and set(geos.candidates()) - set(C) == set(COMPUTED)
    for i, t in enumerate(C):                              # pure arm arithmetic: level n lies below the n-th value of m pi / L_a, so a level shared by two arms must come after the 5th
        P = sorted(m * 1.0 / u for u in t for m in range(1, 9)); s = next((j for j in range(len(P) - 1) if P[j + 1] - P[j] < 1e-12), None); assert s is None or s >= 5
        print(f"{i + 1:2d}  ({', '.join(f'{0.05 * u:.2f}' for u in t)})  total {0.05 * sum(t):.2f}")
    fake = [hashlib.sha256(b"selftest8 %d" % k).hexdigest() for k in range(50000)]; n = [0] * len(C)
    for h in fake:
        n[derive(0, h)["index"]] += 1
    for h in fake[:500]:                                   # the method again, written independently
        b = b"".join(hashlib.sha256(PREFIX + bytes.fromhex(h) + i.to_bytes(4, "big")).digest() for i in range(4)); u = next(v for v in (int.from_bytes(b[j:j + 4], "big") for j in range(0, 128, 4)) if v < 2**32 // 10 * 10)
        assert u % 10 == derive(0, h)["index"]
    e = len(fake) / len(C); print(f"{len(C)} shapes; independent rebuild agrees on 500 made-up seeds; uniformity chi2 {sum((x - e)**2 / e for x in n):.1f} for {len(C) - 1} dof")

if __name__ == "__main__": {"selftest": selftest, "draw": draw}[sys.argv[1]]()
