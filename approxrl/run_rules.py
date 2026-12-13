"""Rule-based baseline in the unified action space (revision plan 4.2).

The rule follows how approximate compressors are used in the papers that
introduce them: truncate the t least-significant columns (with the usual
compensation constant, and also without it), use one approximate cell type X
in the next columns below k, and exact full/half adders elsewhere.  The grid over (t, k, X) is
screened with tier 1 and the calibrated tier 2 of a trained run; designs that,
within their cell type, are non-dominated in (MRED, ADP) or (MRED, PDP) are
synthesized (the cheapest per log-MRED bin and preference) and measured on the
evaluation pairs.  Rows have the format of run_eval.py.

    python run_rules.py --cal-from runs/tcad/main_s0 --out results/tcad/rules.json
"""

from __future__ import annotations

import argparse
import json
import os
import time
from concurrent.futures import ThreadPoolExecutor

import numpy as np

import exact_trees
import synth
from cells import ACTIONS, ACTION_INDEX, library_verilog
from env import TreeEnv, Query
from ppa import StructuralPPA, Calibrator, characterize, delay_table
from run_eval import read_pairs, load, hist_of, cost_of
from run_search import nondominated_mask
from train import make_pairs
from tree import metrics, emit_verilog

EX2, EX3 = ACTION_INDEX["EX2:2"], ACTION_INDEX["EX3:2"]
DROPALL = ACTION_INDEX["DROPALL"]


def build(env, t, k, x):
    """Episode driven by the rule (t, k, x); returns the action list."""
    env.reset(Query(1.0, 1.0, [1 / 3, 1 / 3, 1 / 3]))
    ax = ACTIONS[x].arity if x is not None else 99
    while not env.done():
        j = env.t.j
        h = env.t.height(j)
        m = env.mask()
        if j < t and m[DROPALL]:
            a = DROPALL
        elif x is not None and j < k and h >= ax and m[x]:
            a = x
        elif h >= 3 and m[EX3]:
            a = EX3
        else:
            a = EX2 if m[EX2] else int(np.flatnonzero(m)[0])
        env.step(a)
    return list(env.actions)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--n", type=int, default=16)
    ap.add_argument("--cal-from", required=True)
    ap.add_argument("--pairs", default="/opt/aprl/pairs_eval.bin")
    ap.add_argument("--pairs15", default="/opt/aprl/pairs15_eval.bin")
    ap.add_argument("--out", required=True)
    ap.add_argument("--mred-max", type=float, default=0.12,
                    help="screen only designs below this (sampled) MRED")
    ap.add_argument("--bins", type=int, default=12,
                    help="log-MRED bins per cell type and preference")
    ap.add_argument("--workers", type=int, default=3)
    a = ap.parse_args()

    char = characterize()
    delays = delay_table(char)
    ppa = StructuralPPA(char)
    _, log, _ = load(a.cal_from)
    cal = Calibrator()
    cal.load(log["cal_state"])
    lib = library_verilog()
    ref = synth.synth(lib + "\n" + exact_trees.build("dadda", a.n).verilog(K=0),
                      tag="exact_dadda")
    env = TreeEnv(a.n, delays, make_pairs(a.n, 1 << 16, 1), None,
                  use_feas_mask=False)
    cells = [None] + [i for i, c in enumerate(ACTIONS)
                      if c.kind == "apx"]
    ts = [0, 4, 8, 10, 12, 13, 14, 15, 16, 17, 18, 19, 20]
    ks = list(range(0, 2 * a.n + 1, 2))
    t0 = time.time()
    grid = []
    seen = set()
    for t in ts:
        for x in cells:
            for k in (ks if x is not None else [0]):
                if x is not None and k <= t:
                    continue
                acts = build(env, t, k, x)
                key = tuple(acts)
                if key in seen:
                    continue
                seen.add(key)
                m = env.evaluate()
                feat, raw = ppa.features(env.t)
                est = cal.apply(feat, raw)
                grid.append(dict(t=t, k=k, cell=None if x is None
                                 else ACTIONS[x].name, actions=acts,
                                 MRED=m["MRED"], est=est, k0=False))
                # The MED-optimal constant adds |K|/AB to the relative error
                # of small products and can double MRED, so under an MRED
                # budget the same tree without it is a candidate of its own.
                if m["K"] != 0:
                    m0 = metrics(env.t, env.A, env.B, K=0)
                    grid.append(dict(grid[-1], MRED=m0["MRED"], k0=True))
    print(f"{len(grid)} distinct rule designs screened in "
          f"{time.time() - t0:.0f}s", flush=True)

    # Selected separately for every cell type: the calibration was fitted on
    # the policy's designs and misjudges some rule trees by a factor of
    # several, which on a single front would crowd out the other cell types.
    # Within a cell type, the designs non-dominated in (MRED, estimated cost)
    # for either preference are binned by log MRED, and each bin keeps its
    # cheapest design for each preference, so every cell type covers the
    # budget range with a bounded number of syntheses.
    # The designs with and without the constant are selected separately as
    # well, so the uncompensated ones add to the compensated selection
    # instead of displacing it.
    edges = np.concatenate([[0.0], np.logspace(-6, np.log10(a.mred_max),
                                               a.bins)])
    pick = set()
    for x, k0 in sorted({(g["cell"] or "", g["k0"]) for g in grid}):
        idx = [i for i, g in enumerate(grid) if (g["cell"] or "") == x
               and g["k0"] == k0 and g["MRED"] <= a.mred_max]
        for w in ([0.5, 0.5, 0.0], [0.0, 0.5, 0.5]):
            F = np.array([[grid[i]["MRED"], cost_of(grid[i]["est"], w, ref)[0]]
                          for i in idx]).reshape(-1, 2)
            if not len(F):
                continue
            front = [(idx[j], F[j]) for j in np.flatnonzero(nondominated_mask(F))]
            best = {}
            for i, (m, c) in front:
                b = int(np.searchsorted(edges, m, side="right"))
                if b not in best or c < best[b][1]:
                    best[b] = (i, c)
            pick |= {i for i, _ in best.values()}
    print(f"{len(pick)} designs to synthesize", flush=True)
    A, B = read_pairs(a.pairs)
    A15, B15 = (read_pairs(a.pairs15) if os.path.exists(a.pairs15)
                else (None, None))
    vdir = os.path.splitext(a.out)[0] + "_designs"
    os.makedirs(vdir, exist_ok=True)
    jobs = []
    for i in sorted(pick):
        g = grid[i]
        env.reset(Query(1.0, 1.0, [1 / 3, 1 / 3, 1 / 3]))
        for act in g["actions"]:
            env.step(act)
        env.t.finish_exact()
        mm = metrics(env.t, A, B, K=0 if g["k0"] else None)
        m15 = metrics(env.t, A15, B15, K=mm["K"]) if A15 is not None else {}
        tag = f"rule_t{g['t']}_k{g['k']}_{(g['cell'] or 'exact').replace(':', '_')}"
        tag += "_K0" if g["k0"] else ""
        v = lib + "\n" + emit_verilog(env.t, K=mm["K"])
        with open(os.path.join(vdir, tag + ".v"), "w") as f:
            f.write(v)
        row = dict(pref="rule", eps=float(mm["MRED"]), t=g["t"], k=g["k"],
                   cell=g["cell"], feasible=True, MRED=mm["MRED"],
                   NMED=mm["NMED"], ER=mm["ER"], MED=mm["MED"],
                   WCE=mm["max_abs_err"], bias=mm["bias"],
                   MRED15=m15.get("MRED"), NMED15=m15.get("NMED"), K=mm["K"],
                   cells=env.t.n_cells(), hist=hist_of(env.t),
                   actions=g["actions"], netlist=tag + ".v")
        jobs.append((tag, v, row))

    def run(job):
        tag, v, row = job
        real = synth.synth(v, tag=tag)
        row.update(area=real["area"], delay=real["delay"],
                   power=real["p_total"], adp=real["adp"], pdp=real["pdp"])
        print(f"  {tag:34s} MRED={100 * row['MRED']:8.4f}% "
              f"ADP={real['adp']:7.1f} PDP={real['pdp']:6.2f}", flush=True)
        return row

    with ThreadPoolExecutor(max_workers=max(1, a.workers)) as pool:
        rows = list(pool.map(run, jobs))
    with open(a.out, "w") as f:
        json.dump(dict(meta=dict(n_grid=len(grid), seconds=time.time() - t0),
                       rows=rows), f, indent=1)


if __name__ == "__main__":
    main()
