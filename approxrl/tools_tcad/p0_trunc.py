"""Rule-based floor (doc 4.2): exact Dadda/Wallace with the k least-significant
PP columns truncated and a static compensation constant in the CPA.

    python3 p0_trunc.py dadda 9 14      # k = 9..14, appended to p0_trunc.jsonl
"""
import os, sys, json
sys.path.insert(0, os.environ["APRL_SRC"])
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np
import synth
from cells import library_verilog
import exact_trees as et

kind, k0, k1 = sys.argv[1], int(sys.argv[2]), int(sys.argv[3])
out = os.path.join(os.environ["SCR"], "wsl", "p0_trunc.jsonl")
done = set()
if os.path.exists(out):
    for line in open(out):
        r = json.loads(line); done.add((r["kind"], r["trunc"]))
lib = library_verilog()
rng = np.random.default_rng(2027)
N = 1 << 22
A = rng.integers(0, 1 << 16, N, dtype=np.uint64)
B = rng.integers(0, 1 << 16, N, dtype=np.uint64)
for k in range(k0, k1 + 1):
    if (kind, k) in done:
        continue
    t = et.build(kind, 16, trunc=k)
    K, P = et.best_K(t, A, B) if k else (0, t.evaluate(A, B, 0))
    m = et.error_metrics(P, A, B, 16)
    r = synth.synth(lib + "\n" + t.verilog(K=K), tag=f"{kind}_t{k}")
    row = dict(kind=kind, trunc=k, K=K, cells=len(t.cells), **m,
               area=r["area"], delay=r["delay"], power=r["p_total"],
               adp=r["adp"], pdp=r["pdp"])
    with open(out, "a") as f:
        f.write(json.dumps(row) + "\n")
    print(f"{kind:7s} k={k:2d} K={K:9d} MRED={100*m['MRED']:9.5f}% NMED={m['NMED']:.2e} "
          f"area={r['area']:7.1f} delay={r['delay']:.4f} ADP={r['adp']:6.0f} PDP={r['pdp']:7.3f}",
          flush=True)
