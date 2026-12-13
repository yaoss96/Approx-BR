"""Finish the Wallace floor sweep (k = 3..24) exactly as run_p0.py would and
merge the rows into results/p0_trunc.json."""
import json, os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import winbridge  # noqa
import numpy as np
import synth, exact_trees as et
from cells import library_verilog
from run_p0 import pairs
R = r"D:\0906论文工程备份\Approx-RL\approxrl\results\p0_trunc.json"
rows = json.load(open(R))
have = {(r["kind"], r["trunc"]) for r in rows}
lib = library_verilog()
A, B = pairs(16, 1 << 22, 2027)
A15, B15 = pairs(15, 1 << 22, 2028)
for k in range(0, 25):
    if ("wallace", k) in have:
        continue
    t = et.build("wallace", 16, trunc=k)
    K, P = et.best_K(t, A, B) if k else (0, t.evaluate(A, B, 0))
    m = et.error_metrics(P, A, B, 16)
    m15 = et.error_metrics(t.evaluate(A15, B15, K), A15, B15, 16)
    r = synth.synth(lib + "\n" + t.verilog(K=K), tag=f"wallace_t{k}")
    rows.append(dict(kind="wallace", trunc=k, K=K, cells=len(t.cells), **m,
                     **{q + "15": m15[q] for q in m15},
                     area=r["area"], delay=r["delay"], power=r["p_total"],
                     adp=r["adp"], pdp=r["pdp"]))
    print(f"wallace k={k:2d} MRED={100*m['MRED']:9.5f}% ADP={r['adp']:7.1f}", flush=True)
    rows.sort(key=lambda r: (r["kind"], r["trunc"]))
    json.dump(rows, open(R, "w"), indent=1)
