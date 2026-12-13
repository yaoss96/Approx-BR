"""Application-level study at 16 bits.

Both operands span the multiplier's full design range, so the comparison is not
confounded by where 8-bit data happens to sit inside a 16-bit datapath: place
it low and a constant-compensated design is swamped, place it high and every
low-column truncation becomes free.  Our designs are driven by the Python
simulator, the baselines by Verilator; both run the identical kernel code.
"""

from __future__ import annotations

import argparse
import json
import os

import numpy as np
import torch

import apps
import baselines as B
import synth
import vsim
from cells import library_verilog
from tree import emit_verilog
from env import TreeEnv, Query
from ppa import characterize, delay_table, StructuralPPA, Calibrator
from run_eval import load, rollout, read_pairs
from tree import metrics

HERE = os.path.dirname(os.path.abspath(__file__))
RES = os.path.join(HERE, "results")


def quality(mul, X, Y, ref_blend, ref_smooth):
    ob = np.clip(apps.blend16(mul, X, Y), 0, 255)
    os_ = np.clip(apps.smooth16(mul, X), 0, 255)
    return dict(blend_psnr=apps.psnr(ref_blend, ob),
                blend_ssim=apps.ssim(ref_blend, ob),
                smooth_psnr=apps.psnr(ref_smooth, os_),
                smooth_ssim=apps.ssim(ref_smooth, os_))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--run", default="runs/main")
    ap.add_argument("--pairs", default="/opt/aprl/pairs_eval.bin")
    ap.add_argument("--budgets", default="0.002,0.01,0.05")
    ap.add_argument("--samples", type=int, default=48)
    ap.add_argument("--nbase", type=int, default=8)
    ap.add_argument("--seed", type=int, default=5)
    ap.add_argument("--out", default=os.path.join(RES, "apps.json"))
    a = ap.parse_args()

    torch.manual_seed(a.seed)
    np.random.seed(a.seed)

    X = apps.load_image()
    Y = apps.second_image(X.shape)
    ref_b = np.clip(apps.blend16(apps.exact_mul, X, Y), 0, 255)
    ref_s = np.clip(apps.smooth16(apps.exact_mul, X), 0, 255)
    print(f"image {X.shape}, {X.size} pixels")

    rows = []
    # ---- our designs ------------------------------------------------------
    net, log, targs = load(a.run)
    char = characterize()
    delays = delay_table(char)
    ppa = StructuralPPA(char)
    cal = Calibrator()
    if log.get("cal_state"):
        cal.load(log["cal_state"])
    ref = log["ref"]
    A, Bp = read_pairs(a.pairs)
    env = TreeEnv(targs["n"], delays, (A[:1 << 18], Bp[:1 << 18]),
                  np.random.default_rng(a.seed))
    for eps in [float(x) for x in a.budgets.split(",")]:
        q = Query(eps, eps, [0.5, 0.5, 0.0])
        best = None
        for s in range(a.samples):
            rollout(net, env, q, greedy=(s == 0))
            m = env.evaluate()
            feat, raw = ppa.features(env.t)
            est = cal.apply(feat, raw)
            c = (0.5 * est["area"] / ref["area"]
                 + 0.5 * est["delay"] / ref["delay"])
            if m["MRED"] <= eps and (best is None or c < best[0]):
                best = (c, env.t, m)
        if best is None:
            print(f"  eps={eps}: no feasible design")
            continue
        _, t, m = best
        mul = lambda x, y, t=t, K=m["K"]: apps.amul16(t, K, x, y)
        r = dict(name=f"Approx-RL($\\epsilon$={100*eps:g}\\%)", lib="ours",
                 MRED=m["MRED"], NMED=m["NMED"],
                 **quality(mul, X, Y, ref_b, ref_s))
        r["gemm_rel_fro"] = apps.gemm(t, m["K"])
        # the table reports hardware alongside quality, so every design in it
        # goes through the same synthesis flow as everything else
        pv = synth.synth(library_verilog() + "\n" + emit_verilog(t, K=m["K"]),
                         tag=f"apps_{eps}")
        r.update(area=pv["area"], delay=pv["delay"], power=pv["p_total"])
        rows.append(r)
        print(f"  {r['name']:28s} blend={r['blend_psnr']:6.2f}dB "
              f"blur={r['smooth_psnr']:6.2f}dB "
              f"gemm={r['gemm_rel_fro']:.3e}", flush=True)
        json.dump(rows, open(a.out, "w"), indent=1)

    # ---- baselines --------------------------------------------------------
    bl = {r["name"]: r for r in json.load(open(os.path.join(RES,
                                                           "baselines.json")))}
    want = [d for d in B.all_designs() if bl.get(d["name"], {}).get("ok")]
    want.sort(key=lambda d: bl[d["name"]]["MRED"])
    pick = want[:: max(1, len(want) // a.nbase)][:a.nbase]
    for d in pick:
        try:
            mul = (lambda x, y, d=d: vsim.products(
                d["srcs"], d["top"], x, y, n=16, pa=d["ports"][0],
                pb=d["ports"][1], pr=d["ports"][2], params=d["params"]))
            b = bl[d["name"]]
            r = dict(name=d["name"], lib=d["lib"], MRED=b["MRED"],
                     NMED=b["NMED"], area=b.get("area"), delay=b.get("delay"),
                     power=b.get("p_total"),
                     **quality(mul, X, Y, ref_b, ref_s))
            gr = gemm_baseline(d)
            if gr is not None:
                r["gemm_rel_fro"] = gr
            rows.append(r)
            print(f"  {r['name']:28s} blend={r['blend_psnr']:6.2f}dB "
                  f"blur={r['smooth_psnr']:6.2f}dB", flush=True)
        except Exception as e:
            print(f"  {d['name']:28s} FAILED {str(e)[:110]}")
        json.dump(rows, open(a.out, "w"), indent=1)
    print(f"wrote {len(rows)} rows to {a.out}")


def gemm_baseline(d, n=128, seed=11, hi=1 << 16):
    g = np.random.default_rng(seed)
    A = g.integers(0, hi, (n, n), dtype=np.int64)
    Bm = g.integers(0, hi, (n, n), dtype=np.int64)
    Xi = np.repeat(A, n, axis=0).reshape(n, n, n).ravel().astype(np.uint32)
    Yi = np.tile(Bm.T, (n, 1)).reshape(n, n, n).ravel().astype(np.uint32)
    P = vsim.products(d["srcs"], d["top"], Xi, Yi, n=16, pa=d["ports"][0],
                      pb=d["ports"][1], pr=d["ports"][2], params=d["params"])
    Ca = P.reshape(n, n, n).sum(axis=2)
    Ce = A @ Bm
    return float(np.linalg.norm(Ca - Ce) / np.linalg.norm(Ce))


if __name__ == "__main__":
    main()
