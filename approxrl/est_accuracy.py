"""How well do sampled MRED estimates track the exhaustive MRED?

For rule and policy designs whose exhaustive MRED is known (run_exhaustive.py),
the design is rebuilt from its action sequence and its MRED is estimated on

  uniform-1k    1024 uniform pairs (what a small uniform batch would give)
  uniform-64k   65536 uniform pairs (the terminal check of the kappa mode)
  mixture-1k    1024 mixture pairs (the simulated mask, env.MASK_PAIRS)
  mixture-16k   16384 mixture pairs (the terminal check of the sim mode)

with the importance weights of tree.mixture_pairs for the mixtures.  Three
independent batches are drawn for the 1k estimators.

    python est_accuracy.py      -> results/tcad/est_accuracy.json
"""

from __future__ import annotations

import json
import os

import numpy as np

import tcad_data as TD
from env import Query, TreeEnv
from ppa import characterize, delay_table
from train import make_pairs
from tree import metrics, mixture_pairs


def designs():
    out = [d for d in TD.search_designs("rules", "rules")
           if d.get("exhaustive") and 1e-5 < d["MRED"] < 0.15]
    out = out[::max(1, len(out) // 40)]
    for s in (0, 1, 2):
        run = os.path.join(TD.HERE, "runs", "tcad", f"main_s{s}", "designs")
        for d in TD.rl_designs(seeds=(s,), verified=False, mask="kappa")[s::6]:
            stem = os.path.join(run, os.path.splitext(d["row"]["netlist"])[0])
            if d.get("exhaustive") and d["MRED"] > 1e-5 and \
                    os.path.exists(stem + ".json"):
                with open(stem + ".json") as f:
                    d["row"]["actions"] = json.load(f)["actions"]
                out.append(d)
    return out


def main():
    delays = delay_table(characterize())
    env = TreeEnv(16, delays, make_pairs(16, 1 << 10, 1), None,
                  use_feas_mask=False)
    est = {"uniform-1k": [], "uniform-64k": [], "mixture-1k": [],
           "mixture-16k": []}
    batches = {
        "uniform-1k": [make_pairs(16, 1 << 10, 100 + i) + (None,)
                       for i in range(3)],
        "uniform-64k": [make_pairs(16, 1 << 16, 1) + (None,)],
        "mixture-1k": [mixture_pairs(16, 1 << 10, 200 + i) for i in range(3)],
        "mixture-16k": [mixture_pairs(16, 1 << 14, 300)],
    }
    ds = designs()
    for d in ds:
        env.reset(Query(1.0, 1.0, [1 / 3] * 3))
        for a in d["row"]["actions"]:
            env.step(a)
        env.t.finish_exact()
        for k, bs in batches.items():
            est[k] += [metrics(env.t, A, B, w=w)["MRED"] / d["MRED"]
                       for A, B, w in bs]
    res = {k: dict(median=float(np.median(v)),
                   p10=float(np.percentile(v, 10)),
                   p90=float(np.percentile(v, 90)),
                   mean_abs_log10=float(np.mean(np.abs(np.log10(v)))),
                   n=len(v)) for k, v in est.items()}
    res["n_designs"] = len(ds)
    with open(os.path.join(TD.TC, "est_accuracy.json"), "w") as f:
        json.dump(res, f, indent=1)
    for k, v in res.items():
        print(k, v)


if __name__ == "__main__":
    main()
