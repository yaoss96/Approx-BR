"""Verify and repair (revision plan 5.3): make every answer meet its budget on
all operand pairs.

For each query of a run_eval.py result whose design violates the budget on
the exhaustive metric (or that returned no design at all), the policy is
sampled again and the candidates are verified exhaustively in increasing order
of estimated cost until one meets the budget.  Rows of answers that already
met it are copied unchanged, so the output is a complete, verified result.

    python run_repair.py --run runs/tcad/main_s0 --rows results/tcad/rl_s0.json
        --out results/tcad/rl_s0_verified.json
"""

from __future__ import annotations

import argparse
import hashlib
import json
import os
import time

import numpy as np
import torch

import exhaustive
import synth
from cells import library_verilog
from env import Query
from ppa import StructuralPPA, Calibrator, characterize, delay_table
from run_eval import (PREFS, load, eval_envs, rollout_batch, read_pairs,
                      cost_of, hist_of)
from tree import metrics, emit_verilog
import run_exhaustive as RX


def exh_mred(src, cache):
    return RX.evaluate(src, cache)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--run", required=True)
    ap.add_argument("--rows", required=True)
    ap.add_argument("--designs", default=None)
    ap.add_argument("--pairs", default="/opt/aprl/pairs_eval.bin")
    ap.add_argument("--pairs15", default="/opt/aprl/pairs15_eval.bin")
    ap.add_argument("--samples", type=int, default=64)
    ap.add_argument("--rounds", type=int, default=2)
    ap.add_argument("--max-verify", type=int, default=12)
    ap.add_argument("--margin", type=float, default=1.15)
    ap.add_argument("--threads", type=int, default=2)
    ap.add_argument("--seed", type=int, default=11)
    ap.add_argument("--out", required=True)
    a = ap.parse_args()
    torch.set_num_threads(a.threads)
    torch.manual_seed(a.seed)

    net, log, targs = load(a.run)
    char = characterize()
    ppa = StructuralPPA(char)
    cal = Calibrator()
    cal.load(log["cal_state"])
    ref = log["ref"]
    A, B = read_pairs(a.pairs)
    A15, B15 = read_pairs(a.pairs15)
    rng = np.random.default_rng(a.seed)
    envs = eval_envs(targs, log, targs["n"], delay_table(char),
                     (A[:1 << 18], B[:1 << 18]), rng, a.samples)
    lib = library_verilog()
    ddir = a.designs or os.path.join(a.run, "designs")
    vdir = os.path.join(a.run, "designs_verified")
    os.makedirs(vdir, exist_ok=True)
    cache = RX._load_cache()
    with open(a.rows) as f:
        rows = json.load(f)
    out = []
    t_all = time.time()
    for r in rows:
        t0 = time.time()
        eps, w = r["eps"], PREFS[r["pref"]]
        src = None
        if r.get("netlist") and os.path.exists(os.path.join(ddir, r["netlist"])):
            with open(os.path.join(ddir, r["netlist"])) as f:
                src = f.read()
        if src is not None:
            ex = exh_mred(src, cache)
            RX._save_cache(cache)
            if ex["P1"]["MRED"] <= eps:
                out.append(dict(r, exh=ex, verified=True, repaired=False,
                                n_verified=1, repair_seconds=0.0))
                continue
        # repair: resample, rank by estimated cost, verify in that order
        q = Query(eps, eps, w)
        cands = {}
        for _ in range(a.rounds):
            rollout_batch(net, envs, q, temp=1.0)
            for e in envs:
                m = e.evaluate()
                feat, raw = ppa.features(e.t)
                c, _ = cost_of(cal.apply(feat, raw), w, ref)
                key = tuple(e.actions)
                if m["MRED"] <= eps and key not in cands:
                    cands[key] = (c, m["MRED"], e.t, m["K"])
        # Sampled MRED underestimates the exhaustive one (by about the factor
        # --margin for compensated designs), so candidates within that margin
        # are verified first, each group in increasing order of cost.
        order = sorted(cands.items(), key=lambda kv: (
            kv[1][1] > eps / a.margin, kv[1][0]))
        best, nver = None, 0
        for key, (c, mred, tree, K) in order[:a.max_verify]:
            v = lib + "\n" + emit_verilog(tree, K=K)
            ex = exh_mred(v, cache)
            nver += 1
            if ex["P1"]["MRED"] <= eps:
                best = (key, tree, K, v, ex, c)
                break
        RX._save_cache(cache)
        if best is None:
            out.append(dict(r, verified=False, repaired=False, n_verified=nver,
                            n_candidates=len(cands), feasible=False,
                            repair_seconds=time.time() - t0))
            print(f"  [{r['pref']} eps={eps:.2e}] not repaired "
                  f"({nver} verified of {len(cands)})", flush=True)
            continue
        key, tree, K, v, ex, c = best
        mm = metrics(tree, A, B, K=K)
        m15 = metrics(tree, A15, B15, K=K)
        tag = f"aprl_{r['pref']}_{eps:.3e}"
        with open(os.path.join(vdir, tag + ".v"), "w") as f:
            f.write(v)
        real = synth.synth(v, tag=tag + "_verified")
        out.append(dict(pref=r["pref"], eps=eps, feasible=True, verified=True,
                        repaired=True, n_verified=nver, n_candidates=len(cands),
                        orig_adp=r.get("adp"), orig_pdp=r.get("pdp"),
                        MRED=mm["MRED"], NMED=mm["NMED"], ER=mm["ER"],
                        MED=mm["MED"], WCE=mm["max_abs_err"], bias=mm["bias"],
                        MRED15=m15["MRED"], NMED15=m15["NMED"], K=K,
                        cells=tree.n_cells(), area=real["area"],
                        delay=real["delay"], power=real["p_total"],
                        adp=real["adp"], pdp=real["pdp"],
                        n_gates=real.get("n_gates"), hist=hist_of(tree),
                        actions=list(key), exh=ex,
                        netlist="../designs_verified/" + tag + ".v",
                        repair_seconds=time.time() - t0))
        print(f"  [{r['pref']} eps={eps:.2e}] repaired with candidate "
              f"{nver}: exh MRED {100*ex['P1']['MRED']:.4f}% "
              f"ADP {r.get('adp', float('nan')):.0f} -> {real['adp']:.0f} "
              f"({time.time() - t0:.0f}s)", flush=True)
        with open(a.out, "w") as f:
            json.dump(out, f, indent=1)
    with open(a.out, "w") as f:
        json.dump(out, f, indent=1)
    print(f"done in {time.time() - t_all:.0f}s")


if __name__ == "__main__":
    main()
