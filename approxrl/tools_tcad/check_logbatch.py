"""Accuracy of small-batch MRED estimators against exhaustive MRED.

uniform:      1024 uniform pairs, plain mean of |e| / AB
log-uniform:  1024 pairs with P(a) ~ 1/a, self-normalized importance weights
Both choose the compensation constant as tree.metrics does (uniform-weighted).
"""
import os
import sys

import numpy as np

sys.path.insert(0, sys.argv[1])
os.chdir(sys.argv[1])
import tcad_data as TD                     # noqa: E402
from env import Query, TreeEnv             # noqa: E402
from ppa import characterize, delay_table  # noqa: E402
from train import make_pairs               # noqa: E402
from tree import simulate                  # noqa: E402

n, S = 16, 1024
mod = (1 << 32) - 1


def batch(kind, seed):
    r = np.random.default_rng(seed)
    if kind == "uniform":
        A = r.integers(0, 1 << n, S, dtype=np.int64)
        B = r.integers(0, 1 << n, S, dtype=np.int64)
        w = np.ones(S)
    else:
        A = np.floor(np.exp(r.uniform(0, n * np.log(2), S))).astype(np.int64)
        B = np.floor(np.exp(r.uniform(0, n * np.log(2), S))).astype(np.int64)
        A, B = np.clip(A, 1, (1 << n) - 1), np.clip(B, 1, (1 << n) - 1)
        w = 1.0 / (np.log1p(1.0 / A) * np.log1p(1.0 / B))
    return A, B, w


def estimate(tree, A, B, w):
    E, _ = simulate(tree, A.astype(np.uint32), B.astype(np.uint32))
    prod = A * B
    nz = prod != 0
    kw = w / w.sum()
    best = None
    for K in {0, int(np.rint(-(E @ kw)))}:
        W = np.abs(((prod + E + K) & mod) - prod)
        med = W @ kw
        if best is None or med < best[0]:
            best = (med, (w[nz] * W[nz] / prod[nz]).sum() / w[nz].sum())
    return best[1]


delays = delay_table(characterize())
env = TreeEnv(n, delays, make_pairs(n, 1 << 10, 1), None, use_feas_mask=False)
designs = [d for d in TD.search_designs("rules", "rules") if d.get("exhaustive")
           and 1e-5 < d["MRED"] < 0.15]
designs = designs[::max(1, len(designs) // 40)]
for s in (0,):
    import json
    run = os.path.join(TD.HERE, "runs", "tcad", f"main_s{s}", "designs")
    for d in TD.rl_designs(seeds=(s,), verified=False)[::3]:
        if d.get("exhaustive"):
            stem = os.path.join(run, os.path.splitext(d["row"]["netlist"])[0])
            if os.path.exists(stem + ".json"):
                d["row"]["actions"] = json.load(open(stem + ".json"))["actions"]
                designs.append(d)
res = {"uniform": [], "log-uniform": []}
for d in designs:
    env.reset(Query(1.0, 1.0, [1 / 3] * 3))
    for a in d["row"]["actions"]:
        env.step(a)
    env.t.finish_exact()
    for kind in res:
        est = [estimate(env.t, *batch(kind, seed)) for seed in (11, 12, 13)]
        res[kind].append([e / d["MRED"] for e in est])
print(len(designs), "designs (rules and policy), 3 batches each")
for kind, v in res.items():
    v = np.array(v)
    print(f"{kind:12s} estimate/exhaustive: median {np.median(v):.3f}  "
          f"p10 {np.percentile(v, 10):.3f}  p90 {np.percentile(v, 90):.3f}  "
          f"mean |log10| {np.mean(np.abs(np.log10(v))):.3f}")
