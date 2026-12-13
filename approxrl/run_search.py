"""Search baselines on the budget grid of run_eval.py, with the same evaluator.

    python run_search.py --algo nsga2 --budget 5120 --seed 0 --out ...
    python run_search.py --algo ga --budget 1200 --ga-eps 0.0005,0.001 ...

NSGA-II runs once, calibrates its own tier-2 model by synthesizing a fraction
of the designs it evaluates (as the policy's training does), and answers every
query of the grid from its archive.  The GA runs once per budget with the
calibration of a trained policy (--cal-from), as in the conference version.
Rows have the format of run_eval.py, so the comparisons are drawn the same way.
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
from cells import library_verilog
from env import TreeEnv, Query
from ppa import StructuralPPA, Calibrator, characterize, delay_table
from run_eval import PREFS, read_pairs, cost_of, hist_of
from search import decode, run_ga, run_nsga2
from train import make_pairs
from tree import metrics, emit_verilog

HERE = os.path.dirname(os.path.abspath(__file__))


def nondominated_mask(F, chunk=512):
    """Rows of F (minimized) that no other row dominates."""
    F = np.asarray(F, dtype=np.float64)
    keep = np.ones(len(F), dtype=bool)
    for lo in range(0, len(F), chunk):
        blk = F[lo:lo + chunk]
        le = (F[None, :, :] <= blk[:, None, :]).all(-1)
        lt = (F[None, :, :] < blk[:, None, :]).any(-1)
        keep[lo:lo + chunk] = ~(le & lt).any(1)
    return keep


def rule_genomes(path, n, count):
    """Genomes of distinct rule trees of run_rules.py (truncate t columns, the
    cell x below column k, full and half adders elsewhere): those
    non-dominated in (MRED, ADP) or (MRED, PDP), thinned or filled up to
    `count` evenly over log MRED."""
    from cells import ACTION_INDEX, CELL_ACTIONS
    with open(path) as f:
        rows = json.load(f)["rows"]
    trees = {}
    for r in rows:                     # one entry per tree, its better K
        key = (int(r["t"]), int(r["k"]), r["cell"])
        if key not in trees or r["MRED"] < trees[key]["MRED"]:
            trees[key] = r
    keys = list(trees)
    mred = np.array([max(trees[k]["MRED"], 1e-9) for k in keys])
    keep = np.zeros(len(keys), dtype=bool)
    for c in ("adp", "pdp"):
        keep |= nondominated_mask(np.c_[mred, [trees[k][c] for k in keys]])

    def spread(idx, m):
        """m of the indices idx, evenly spaced in log MRED"""
        idx = sorted(idx, key=lambda i: mred[i])
        if len(idx) <= m:
            return idx
        return [idx[int(round(x))] for x in np.linspace(0, len(idx) - 1, m)]
    sel = spread(np.flatnonzero(keep), count)
    rest = [i for i in range(len(keys)) if i not in set(sel)]
    sel += spread(rest, count - len(sel)) if len(sel) < count else []
    ncol = 2 * n
    ex3 = CELL_ACTIONS.index(ACTION_INDEX["EX3:2"])
    out = []
    for i in sel:
        t, k, x = keys[i]
        g = np.zeros(2 * ncol, dtype=np.int64)
        g[:ncol] = ex3
        if x is not None:
            g[t:k] = CELL_ACTIONS.index(ACTION_INDEX[x])
        g[ncol:ncol + t] = 1
        out.append((g, trees[keys[i]]["actions"]))
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--algo", choices=("nsga2", "ga", "random"), required=True)
    ap.add_argument("--n", type=int, default=16)
    ap.add_argument("--budget", type=int, default=5120)
    ap.add_argument("--pop", type=int, default=64)
    ap.add_argument("--seed", type=int, default=0)
    ap.add_argument("--pairs", default="/opt/aprl/pairs_eval.bin")
    ap.add_argument("--pairs15", default="/opt/aprl/pairs15_eval.bin")
    ap.add_argument("--sim-pairs", type=int, default=1 << 16)
    ap.add_argument("--synth-prob", type=float, default=0.06)
    ap.add_argument("--synth-workers", type=int, default=2)
    ap.add_argument("--nbudget", type=int, default=32)
    ap.add_argument("--eps-lo", type=float, default=5e-4)
    ap.add_argument("--eps-hi", type=float, default=1e-1)
    ap.add_argument("--prefs", default="ADP,PDP")
    ap.add_argument("--ga-eps", default="0.0005,0.001,0.002,0.005,0.01,0.02,"
                                        "0.05,0.1")
    ap.add_argument("--cal-from", default=None,
                    help="run directory whose calibration the GA uses")
    ap.add_argument("--mask", choices=("kappa", "sim", "none"),
                    default="kappa",
                    help="feasibility mask of the environment: the "
                         "committed-error proxy, the simulated mask of the "
                         "final policy (MRED then estimated on its "
                         "importance-weighted pairs), or none.  NSGA-II "
                         "decodes with a free query, where no mask binds.")
    ap.add_argument("--mask-slack", type=float, default=None)
    ap.add_argument("--seed-rules", default=None,
                    help="rule rows (run_rules.py) whose trees seed the "
                         "initial population of NSGA-II")
    ap.add_argument("--designs", default=None)
    ap.add_argument("--out", required=True)
    a = ap.parse_args()

    rng = np.random.default_rng(a.seed)
    char = characterize()
    delays = delay_table(char)
    ppa = StructuralPPA(char)
    lib = library_verilog()
    ref = synth.synth(lib + "\n" + exact_trees.build("dadda", a.n).verilog(K=0),
                      tag="exact_dadda")
    sim = make_pairs(a.n, a.sim_pairs, a.seed + 1)
    A, B = read_pairs(a.pairs)
    A15, B15 = (read_pairs(a.pairs15) if os.path.exists(a.pairs15)
                else (None, None))
    env = TreeEnv(a.n, delays, sim, rng, use_feas_mask=a.mask != "none",
                  mask_mode="kappa" if a.mask == "kappa" else "sim",
                  slack=a.mask_slack)
    vdir = a.designs or os.path.splitext(a.out)[0] + "_designs"
    os.makedirs(vdir, exist_ok=True)
    rows, meta = [], dict(algo=a.algo, seed=a.seed, budget=a.budget,
                          mask=a.mask, mask_slack=a.mask_slack)

    def finish(row, genome, q, tag):
        """Full-set metrics, synthesis and archive of one returned design."""
        env.reset(q)
        decode(env, np.asarray(genome))
        env.t.finish_exact()
        mm = metrics(env.t, A, B)
        m15 = metrics(env.t, A15, B15, K=mm["K"]) if A15 is not None else {}
        v = lib + "\n" + emit_verilog(env.t, K=mm["K"])
        with open(os.path.join(vdir, tag + ".v"), "w") as f:
            f.write(v)
        real = synth.synth(v, tag=tag)
        row.update(feasible=bool(mm["MRED"] <= row["eps"]),
                   MRED=mm["MRED"], NMED=mm["NMED"], ER=mm["ER"],
                   MED=mm["MED"], WCE=mm["max_abs_err"], bias=mm["bias"],
                   MRED15=m15.get("MRED"), NMED15=m15.get("NMED"), K=mm["K"],
                   cells=env.t.n_cells(), area=real["area"],
                   delay=real["delay"], power=real["p_total"],
                   adp=real["adp"], pdp=real["pdp"],
                   hist=hist_of(env.t), genome=[int(x) for x in genome],
                   netlist=tag + ".v")
        return row

    grid = np.logspace(np.log10(a.eps_lo), np.log10(a.eps_hi), a.nbudget)
    if a.algo == "nsga2":
        cal = Calibrator()
        pool = ThreadPoolExecutor(max_workers=max(1, a.synth_workers))
        pending, nsyn = [], [0]

        def hook(env_, m, feat):
            if rng.random() < a.synth_prob:
                v = lib + "\n" + env_.verilog(m["K"])
                pending.append((pool.submit(synth.synth, v), feat))

        def on_gen(wait=False):
            keep = []
            for fut, feat in pending:
                if wait or fut.done():
                    try:
                        cal.add(feat, fut.result())
                        nsyn[0] += 1
                    except Exception as e:             # pragma: no cover
                        print("  [synth failed]", str(e)[:200])
                else:
                    keep.append((fut, feat))
            pending[:] = keep
            if cal.n() >= 8:
                cal.fit()

        init = None
        if a.seed_rules:
            seeds = rule_genomes(a.seed_rules, a.n, a.pop)
            same = 0
            for g, acts in seeds:          # does a genome rebuild its tree?
                env.reset(Query(1.0, 1.0, [1 / 3, 1 / 3, 1 / 3]))
                decode(env, g)
                same += list(env.actions) == list(acts)
            init = [g for g, _ in seeds]
            meta.update(seed_rules=a.seed_rules, n_seeded=len(init),
                        n_seeded_exact=same)
            print(f"seeded with {len(init)} rule trees, {same} rebuilt "
                  f"action for action", flush=True)
        t0 = time.time()
        archive = run_nsga2(env, ppa, cal, a.budget, rng, pop=a.pop,
                            synth_hook=hook, on_generation=on_gen, init=init)
        on_gen(wait=True)
        pool.shutdown()
        t_search = time.time() - t0
        # re-estimate the whole archive with the final calibration
        for ind in archive:
            ind["est"] = cal.apply(ind["feat"], ind["raw"])
        F = np.array([[i["MRED"], i["est"]["area"], i["est"]["delay"],
                       i["est"]["power"]] for i in archive])
        nd = [archive[i] for i in np.flatnonzero(nondominated_mask(F))]
        meta.update(seconds=t_search, n_archive=len(archive), n_front=len(nd),
                    nsynth=nsyn[0], cal=cal.report(),
                    front=[dict(MRED=i["MRED"], est=i["est"],
                                genome=[int(x) for x in i["genome"]])
                           for i in nd])
        print(f"NSGA-II: {len(archive)} designs, front {len(nd)}, "
              f"{nsyn[0]} syntheses, {t_search:.0f}s", flush=True)
        for pname in a.prefs.split(","):
            w = PREFS[pname]
            for eps in grid:
                tq = time.time()
                cands = sorted((i for i in nd if i["MRED"] <= eps),
                               key=lambda i: cost_of(i["est"], w, ref)[0])
                row = dict(pref=pname, eps=float(eps), feasible=False)
                for k, ind in enumerate(cands[:3]):     # verify, then retry
                    row = finish(dict(pref=pname, eps=float(eps), rank=k),
                                 ind["genome"], Query(1.0, 1.0, w),
                                 f"nsga2_{pname}_{eps:.3e}")
                    if row["feasible"]:
                        break
                row["seconds"] = time.time() - tq
                rows.append(row)
                print(f"  [{pname} eps={eps:.2e}] feasible={row['feasible']} "
                      f"adp={row.get('adp', float('nan')):.1f}", flush=True)
    else:
        from run_eval import load
        _, log, _ = load(a.cal_from)
        cal = Calibrator()
        cal.load(log["cal_state"])
        fn = run_ga if a.algo == "ga" else None
        if fn is None:
            from search import run_random as fn
        for pname in a.prefs.split(","):
            w = PREFS[pname]
            for eps in [float(x) for x in a.ga_eps.split(",")]:
                t1 = time.time()
                q = Query(eps, eps, w)
                kw = (dict(biased=True) if a.mask == "none" and fn is run_ga
                      else {})
                r = fn(env, q, ppa, cal, ref, a.budget,
                       np.random.default_rng(a.seed), **kw)
                row = dict(pref=pname, eps=eps, feasible=False,
                           search_seconds=time.time() - t1)
                if r is not None:
                    row = finish(row, r["genome"], q,
                                 f"{a.algo}_{pname}_{eps:.3e}")
                row["seconds"] = time.time() - t1
                rows.append(row)
                print(f"  [{a.algo} {pname} eps={eps:.2e}] "
                      f"feasible={row['feasible']} "
                      f"adp={row.get('adp', float('nan')):.1f} "
                      f"({row['seconds']:.0f}s)", flush=True)
    with open(a.out, "w") as f:
        json.dump(dict(meta=meta, rows=rows), f, indent=1)


if __name__ == "__main__":
    main()
