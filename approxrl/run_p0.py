"""P0 checks for the journal version: exact references and the rule-based floor.

1. Exact 16x16 references in the identical flow and with the identical CPA:
   the greedy single-pass tree of exact 4:2 cells that served as the
   reference so far, the same pass with full adders only, and stage-based
   Dadda and Wallace trees.
2. The rule-based floor: Dadda / Wallace with the k least-significant PP
   columns truncated and a static compensation constant in the CPA, k = 0..24,
   each also without the constant.

Error metrics use 2**22 uniform pairs (P1: 16-bit unsigned) and the same
number of non-negative 15-bit pairs (P2).  Results go to results/p0_*.json.
"""

from __future__ import annotations

import argparse
import json
import os

import numpy as np

import exact_trees as et
import synth
from cells import library_verilog
from ppa import characterize, delay_table
from tree import build_uniform, emit_verilog

OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "results")


def pairs(bits, N, seed):
    g = np.random.default_rng(seed)
    return (g.integers(0, 1 << bits, N, dtype=np.uint64),
            g.integers(0, 1 << bits, N, dtype=np.uint64))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--n", type=int, default=16)
    ap.add_argument("--npairs", type=int, default=1 << 22)
    ap.add_argument("--kmax", type=int, default=24)
    a = ap.parse_args()
    lib = library_verilog()
    A, B = pairs(a.n, a.npairs, 2027)
    A15, B15 = pairs(a.n - 1, a.npairs, 2028)

    exact = {}
    delays = delay_table(characterize())
    for name in ("EX4:2", "EX3:2"):
        t = build_uniform(a.n, name, delays)
        r = synth.synth(lib + "\n" + emit_verilog(t, K=0), tag="greedy_" + name)
        exact[f"greedy {name}"] = dict(cells=t.n_cells(), **r)
    for kind in ("dadda", "wallace"):
        t = et.build(kind, a.n)
        assert np.array_equal(t.evaluate(A[:1 << 16], B[:1 << 16]),
                              A[:1 << 16] * B[:1 << 16]), kind
        r = synth.synth(lib + "\n" + t.verilog(K=0), tag=kind)
        exact[kind] = dict(cells=len(t.cells), stages=t.stages, **r)
    exact["tools"] = synth.tool_versions()
    with open(os.path.join(OUT, "p0_exact.json"), "w") as f:
        json.dump(exact, f, indent=1)

    rows = []
    for kind in ("dadda", "wallace"):
        for k in range(a.kmax + 1):
            t = et.build(kind, a.n, trunc=k)
            Kb = et.best_K(t, A, B)[0] if k else 0
            # The MED-optimal constant adds |K|/AB to the relative error of
            # small products and can double MRED, so under an MRED budget
            # the uncompensated variant is a design of its own.
            for K in dict.fromkeys((Kb, 0)):
                P = t.evaluate(A, B, K)
                m = et.error_metrics(P, A, B, a.n)
                m15 = et.error_metrics(t.evaluate(A15, B15, K), A15, B15, a.n)
                tag = f"{kind}_t{k}" + ("_K0" if K != Kb else "")
                r = synth.synth(lib + "\n" + t.verilog(K=K), tag=tag)
                rows.append(dict(kind=kind, trunc=k, K=K, cells=len(t.cells),
                                 **m, **{q + "15": m15[q] for q in m15},
                                 area=r["area"], delay=r["delay"],
                                 power=r["p_total"], adp=r["adp"],
                                 pdp=r["pdp"]))
                print(f"{kind:7s} k={k:2d} K={K:7d} MRED={100*m['MRED']:9.5f}% "
                      f"ADP={r['adp']:7.1f} PDP={r['pdp']:7.3f}", flush=True)
    with open(os.path.join(OUT, "p0_trunc.json"), "w") as f:
        json.dump(rows, f, indent=1)


if __name__ == "__main__":
    main()
