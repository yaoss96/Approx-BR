"""Exact references and the truncated Dadda/Wallace floor at another operand
width (8 or 12 bits), with and without the compensation constant, with
exhaustive error metrics over all operand pairs.

    python run_floor_n.py 8 results/tcad/floor_n8.json
"""

from __future__ import annotations

import json
import sys

import numpy as np

import exact_trees as et
import synth
from cells import library_verilog


def main():
    n, out = int(sys.argv[1]), sys.argv[2]
    lib = library_verilog()
    v = np.arange(1 << n, dtype=np.uint64)
    A = np.repeat(v, 1 << n)
    B = np.tile(v, 1 << n)
    rows = []
    for kind in ("dadda", "wallace"):
        for k in range(0, 2 * n - 3):
            t = et.build(kind, n, trunc=k)
            Kb = et.best_K(t, A, B)[0] if k else 0
            # with and without the MED-optimal constant (see run_p0.py)
            for K in dict.fromkeys((Kb, 0)):
                P = t.evaluate(A, B, K)
                m = et.error_metrics(P, A, B, n)                # exhaustive
                tag = f"{kind}{n}_t{k}" + ("_K0" if K != Kb else "")
                r = synth.synth(lib + "\n" + t.verilog(K=K), tag=tag)
                rows.append(dict(kind=kind, n=n, trunc=k, K=K, **m,
                                 area=r["area"], delay=r["delay"],
                                 power=r["p_total"], adp=r["adp"]))
                print(f"{kind} n={n} k={k:2d} K={K:6d} "
                      f"MRED={100*m['MRED']:9.5f}% ADP={r['adp']:7.1f}",
                      flush=True)
    with open(out, "w") as f:
        json.dump(rows, f, indent=1)


if __name__ == "__main__":
    main()
