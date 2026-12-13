"""Independently re-verify designs produced by the trained policy.

Generates designs at a spread of budgets, writes the Verilog that synthesis
would consume, and checks with Verilator that the error metrics our fast
simulator reports are exactly what an independent simulator measures on that
netlist.  This is the strongest form of the claim in Sec. V: the numbers in the
paper are not an artefact of our own simulator.
"""

from __future__ import annotations

import argparse
import json
import os
import sys

import numpy as np
import torch

import vsim
from cells import library_verilog
from env import TreeEnv, Query
from ppa import characterize, delay_table
from run_eval import load, rollout, read_pairs
from tree import metrics, emit_verilog

HERE = os.path.dirname(os.path.abspath(__file__))
RES = os.path.join(HERE, "results")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--run", default="runs/main")
    ap.add_argument("--pairs", default="/opt/aprl/pairs_eval.bin")
    ap.add_argument("--budgets", default="0.0005,0.002,0.005,0.02,0.05,0.1")
    ap.add_argument("--seed", type=int, default=99)
    a = ap.parse_args()

    torch.manual_seed(a.seed)
    np.random.seed(a.seed)
    net, log, targs = load(a.run)
    delays = delay_table(characterize())
    A, B = read_pairs(a.pairs)
    env = TreeEnv(targs["n"], delays, (A[: 1 << 18], B[: 1 << 18]),
                  np.random.default_rng(a.seed))
    lib = library_verilog()
    vdir = os.path.join(RES, "verilog")
    os.makedirs(vdir, exist_ok=True)

    out, nbad = [], 0
    for eps in [float(x) for x in a.budgets.split(",")]:
        rollout(net, env, Query(eps, eps, [0.5, 0.5, 0.0]), greedy=True)
        m = metrics(env.t, A, B)
        v = lib + "\n" + emit_verilog(env.t, K=m["K"])
        path = os.path.join(vdir, f"verify_eps{eps:g}.v")
        with open(path, "w") as f:
            f.write(v)
        r = vsim.evaluate([path], "mult", n=16, pa="A", pb="B", pr="P",
                          pairs=a.pairs, wrap=False, use_cache=False)
        dn = abs(r["NMED"] - m["NMED"]) / max(m["NMED"], 1e-18)
        dm = abs(r["MRED"] - m["MRED"]) / max(m["MRED"], 1e-18)
        ok = dn < 1e-9 and dm < 1e-9
        nbad += (not ok)
        out.append(dict(eps=eps, cells=env.t.n_cells(),
                        py_NMED=m["NMED"], vl_NMED=r["NMED"],
                        py_MRED=m["MRED"], vl_MRED=r["MRED"], match=bool(ok)))
        print(f"  eps={eps:<8g} cells={env.t.n_cells():3d} "
              f"MRED py={m['MRED']:.6e} vl={r['MRED']:.6e}  "
              f"NMED py={m['NMED']:.6e} vl={r['NMED']:.6e}  "
              f"{'MATCH' if ok else 'MISMATCH'}", flush=True)
    json.dump(out, open(os.path.join(RES, "verify_designs.json"), "w"), indent=1)
    print(f"\n{len(out)-nbad}/{len(out)} policy-generated designs confirmed "
          f"by Verilator")
    return 1 if nbad else 0


if __name__ == "__main__":
    sys.exit(main())
