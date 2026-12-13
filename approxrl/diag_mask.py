"""Does the feasibility mask admit the best rule designs?

For each representative budget, the cheapest rule design whose exhaustive MRED
meets it is replayed action by action in an environment with the trained
mask (final kappa of a run, query at that budget).  The script records the
first action the mask forbids, the share of forbidden actions, and how far the
mask's error estimate kappa * committed_err / (2^n-1)^2 is from the design's
exhaustive MRED.

    python diag_mask.py --run runs/tcad/main_s0 --out results/tcad/diag_mask.json
"""

from __future__ import annotations

import argparse
import json
import os

import numpy as np

import tcad_data as TD
from env import MASK_SLACK, Query, TreeEnv
from ppa import characterize, delay_table
from run_eval import load
from train import make_pairs

REPS = [5e-4, 1e-3, 2e-3, 5e-3, 1e-2, 2e-2, 5e-2, 1e-1]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--run", default="runs/tcad/main_s0")
    ap.add_argument("--out", default=os.path.join(TD.TC, "diag_mask.json"))
    a = ap.parse_args()
    _, log, _ = load(a.run)
    kappa = log["kappa_final"]
    delays = delay_table(characterize())
    env = TreeEnv(16, delays, make_pairs(16, 1 << 10, 1), None,
                  use_feas_mask=True)
    rules = [d for d in TD.search_designs("rules", "rules")
             if d.get("exhaustive")]
    out = []
    for eps in REPS:
        ok = [d for d in rules if d["MRED"] <= eps]
        if not ok:
            continue
        d = min(ok, key=lambda x: x["adp"])
        r = d["row"]
        env.set_kappa(kappa)
        env.reset(Query(eps, eps, [0.5, 0.5, 0.0]))
        blocked, first = 0, None
        for k, act in enumerate(r["actions"]):
            if not env.mask()[act]:
                blocked += 1
                if first is None:
                    first = dict(step=k, col=int(env.t.j))
            env.step(act)
        proxy = kappa * env._committed_err() / env._denom()
        out.append(dict(eps=eps, netlist=r["netlist"], t=r["t"], k=r["k"],
                        cell=r["cell"], adp=d["adp"], MRED=d["MRED"],
                        n_actions=len(r["actions"]), blocked=blocked,
                        first_blocked=first, proxy_MRED=proxy,
                        limit=MASK_SLACK * eps, kappa=kappa))
        print(f"eps={100 * eps:6.3f}%  {r['netlist']:30s} ADP={d['adp']:6.0f} "
              f"MRED={100 * d['MRED']:.4f}%  proxy={100 * proxy:9.3f}%  "
              f"blocked {blocked}/{len(r['actions'])}"
              + (f" (first in column {first['col']})" if first else ""),
              flush=True)
    with open(a.out, "w") as f:
        json.dump(out, f, indent=1)


if __name__ == "__main__":
    main()
