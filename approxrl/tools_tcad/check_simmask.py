"""Validate the simulated mask of env.py (mixture pairs) against tree.metrics
and against exhaustive MRED."""
import json
import os
import sys
import time

import numpy as np

sys.path.insert(0, sys.argv[1])
os.chdir(sys.argv[1])
import env as E                                    # noqa: E402
import tcad_data as TD                             # noqa: E402
from cells import ACTIONS                          # noqa: E402
from ppa import characterize, delay_table          # noqa: E402
from tree import metrics, mixture_pairs, simulate  # noqa: E402
from train import make_pairs                       # noqa: E402

delays = delay_table(characterize())
pairs = make_pairs(16, 1 << 10, 1)
mA, mB, mw = mixture_pairs(16, E.MASK_PAIRS, E.MASK_SEED)

# 1. incremental state == full simulation; mask MRED == weighted metrics
env = E.TreeEnv(16, delays, pairs, None, use_feas_mask=False, mask_mode="sim")
r = np.random.default_rng(1)
worst_e, worst_m = 0, 0.0
for ep in range(30):
    env.reset(E.Query(0.01, 0.01, [0.5, 0.5, 0.0]))
    p_apx, p_drop = r.uniform(0, 0.6), r.uniform(0, 0.15)
    while not env.done():
        legal = np.flatnonzero(env.mask())
        apx = [i for i in legal if ACTIONS[i].kind == "apx"]
        drop = [i for i in legal if ACTIONS[i].kind in ("drop1", "dropall")]
        ex = [i for i in legal if ACTIONS[i].kind == "exact"]
        u = r.random()
        a = (r.choice(drop) if drop and u < p_drop else
             r.choice(apx) if apx and u < p_drop + p_apx else
             r.choice(ex) if ex else r.choice(legal))
        env.step(int(a))
    E0, _ = simulate(env.t, mA, mB)
    worst_e = max(worst_e, int(np.abs(E0 - env._E).max()))
    worst_m = max(worst_m, abs(metrics(env.t, mA, mB, w=mw)["MRED"] - env._pm))
print(f"1. max |E_inc - E_sim| = {worst_e};  max |MRED_mask - metrics| = {worst_m:.2e}")

# 2. accuracy against exhaustive MRED (rules and policy designs)
designs = [d for d in TD.search_designs("rules", "rules") if d.get("exhaustive")
           and 1e-5 < d["MRED"] < 0.15]
designs = designs[::max(1, len(designs) // 40)]
run = os.path.join(TD.HERE, "runs", "tcad", "main_s0", "designs")
for d in TD.rl_designs(seeds=(0,), verified=False)[::3]:
    stem = os.path.join(run, os.path.splitext(d["row"]["netlist"])[0])
    if d.get("exhaustive") and os.path.exists(stem + ".json"):
        d["row"]["actions"] = json.load(open(stem + ".json"))["actions"]
        designs.append(d)
rm, rt = [], []
for d in designs:
    env.reset(E.Query(1.0, 1.0, [1 / 3] * 3))
    for a in d["row"]["actions"]:
        env.step(a)
    rm.append(env._pm / d["MRED"])
    rt.append(env.evaluate()["MRED"] / d["MRED"])
for name, v in (("mask batch (1024)", rm), ("terminal (16384)", rt)):
    v = np.array(v)
    print(f"2. {name:18s} / exhaustive: median {np.median(v):.3f}  p10 "
          f"{np.percentile(v, 10):.3f}  p90 {np.percentile(v, 90):.3f}  (n={len(v)})")

# 3. masked random rollouts: terminal MRED against the budget
env2 = E.TreeEnv(16, delays, pairs, None, use_feas_mask=True, mask_mode="sim")
ratio, t0, steps = [], time.time(), 0
for ep in range(30):
    eps = 10 ** r.uniform(-3.7, -1)
    env2.reset(E.Query(eps, eps, [0.5, 0.5, 0.0]))
    while not env2.done():
        env2.step(int(r.choice(np.flatnonzero(env2.mask()))))
        steps += 1
    ratio.append(env2.evaluate()["MRED"] / eps)
dt = time.time() - t0
ratio = np.array(ratio)
print(f"3. random masked rollouts: terminal MRED / budget median "
      f"{np.median(ratio):.3f}, p90 {np.percentile(ratio, 90):.3f}, "
      f"feasible {int((ratio <= 1).sum())}/{len(ratio)}; "
      f"{dt / steps * 1e3:.2f} ms per step incl. evaluation")
