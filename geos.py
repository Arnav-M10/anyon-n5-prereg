"""Geometries for star_pinn.py / star_lattice.py, and the lock on the blind shape (blind test #2).
Allowed at any time: Y (original), TEST (shelved 4-arm star of the failed gate), HARD (rehearsal A). No other shape can be named.
BLIND exists only as blind5_shape.json, written by blind5_draw.py after PREREG5 is on origin/main and its drand round is published;
get("BLIND") also re-checks that the shape is on the PREREG5 candidate list."""
import json, math, os, itertools
HERE = os.path.dirname(os.path.abspath(__file__))
Y3 = (0.0, 2 * math.pi / 3, 4 * math.pi / 3)
SHAPES = {"Y": dict(name="Y", L=(1.0, 0.8, 0.65), PHI=Y3),
          "TEST": dict(name="TEST", L=(1.0, 0.9, 0.7, 0.6), PHI=(0.0, math.pi / 2, math.pi, 3 * math.pi / 2)),
          "HARD": dict(name="HARD", L=(1.0, 0.75, 0.55), PHI=Y3)}

def candidates():
    """Arms in units of 0.05 (integers 11..20), strictly descending with gaps >= 2, sum 46..52, summed |arm difference| >= 3 units from
    both (20,16,13) and (20,15,11). Listed in descending lexicographic order. Pure integer arithmetic: nothing physical is computed."""
    out = []
    for t in itertools.product(range(20, 10, -1), repeat=3):
        if t[0] - t[1] < 2 or t[1] - t[2] < 2 or not 46 <= sum(t) <= 52: continue
        if any(sum(abs(a - b) for a, b in zip(t, ref)) < 3 for ref in ((20, 16, 13), (20, 15, 11))): continue
        out.append(t)
    return out

def get(name):
    if name in SHAPES: return SHAPES[name]
    if name == "BLIND":
        f = os.path.join(HERE, "blind5_shape.json")
        if not os.path.exists(f): raise SystemExit("blind shape locked: PREREG5 not pushed / round not drawn yet")
        t = tuple(json.load(open(f))["units"])
        if t not in candidates(): raise SystemExit("blind5_shape.json is not on the candidate list")
        return dict(name="BLIND", L=tuple(round(0.05 * u, 2) for u in t), PHI=Y3)
    raise SystemExit(f"unknown shape {name}")
