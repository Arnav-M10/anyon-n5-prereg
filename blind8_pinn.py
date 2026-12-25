"""PREREG8 networks: n5hard_pinn.py (the rehearsal's recipe) unchanged, with three things replaced in this process only: the shape, the file
prefix (b8_ instead of n5h_) and the evaluation seeds. Steps, batch sizes, learning rates, alphas and training seeds stay as they are there.
Usage: python blind8_pinn.py train STAGE SEEDSHIFT | eval | bounds      (exit 3 = PAUSE, 5 = out of GPU memory, 6 = non-finite)"""
import sys, torch
import blind8_draw as D, n5hard_pinn as H
SEL, REP, EV, BD, STAGES = 680001, 680002, "b8_eval.json", "b8_bounds.json", ("old_a", "fd2_a", "old_b", "fd2_b")
tag = lambda s: f"b8_{s}"
def setup():
    geo = D.register(); H.GEO, H.tag_of, H.SEL, H.REP, H.LOGF, H.S.LOGF = "BLIND8", tag, SEL, REP, "blind8_log.txt", "blind8_log.txt"; assert H.S.geo_of("BLIND8") == geo; return geo
if __name__ == "__main__":
    geo = setup(); c, a = sys.argv[1], sys.argv[2:]
    try:
        if c == "train" and a[0] in STAGES: sys.exit(H.train(a[0], int(a[1])))
        elif c == "eval": sys.exit(H.evaluate(EV))
        elif c == "bounds": sys.exit(H.S.bounds(BD, geo, H.N, [tag("old_b"), tag("fd2_b")]))
        sys.exit("usage: train STAGE SEEDSHIFT | eval | bounds")
    except torch.cuda.OutOfMemoryError: H.S.log(f"{c} {a}: out of GPU memory; exit 5, retry from checkpoint"); sys.exit(5)
