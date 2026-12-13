"""System-level evaluation: synthesise the complete blend and blur datapaths
with each multiplier substituted in, and pair the result with the quality that
same multiplier produces on the same kernel.

Every row of the resulting table therefore describes one whole application,
not one arithmetic unit: area, power and PDP are the PE's, and the PSNR is the
image that PE would produce.
"""

from __future__ import annotations

import argparse
import json
import os

import numpy as np
import torch

import apphw
import apps
import baselines as B
import synth
import vsim
from cells import library_verilog
from env import TreeEnv, Query
from ppa import characterize, delay_table, StructuralPPA, Calibrator
from run_eval import load, rollout, read_pairs
from tree import build_uniform, emit_verilog, metrics

HERE = os.path.dirname(os.path.abspath(__file__))
RES = os.path.join(HERE, "results")


def quality(mul, X, Y, rb, rs):
    ob = np.clip(apps.blend16(mul, X, Y), 0, 255)
    os_ = np.clip(apps.smooth16(mul, X), 0, 255)
    return dict(blend_psnr=apps.psnr(rb, ob), blend_ssim=apps.ssim(rb, ob),
                smooth_psnr=apps.psnr(rs, os_), smooth_ssim=apps.ssim(rs, os_))


def synth_apps(mul_src, mul_top, ports, params, tag):
    """Synthesise both PEs with this multiplier; return system-level PPA."""
    out = {}
    for app in ("blend", "blur"):
        v = apphw.build(app, mul_src, mul_top, ports, params)
        r = synth.synth(v, top=apphw.TOP[app], tag=f"{tag}_{app}",
                        clk_port="clk")
        out[app] = dict(area=r["area"], delay=r["delay"], power=r["p_total"],
                        pdp=1e3 * r["p_total"] * r["delay"],
                        n_gates=r.get("n_gates"))
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--run", default="runs/main")
    ap.add_argument("--pairs", default="/opt/aprl/pairs_eval.bin")
    ap.add_argument("--budgets", default="0.002,0.005,0.01,0.02,0.05")
    ap.add_argument("--samples", type=int, default=48)
    ap.add_argument("--nbase", type=int, default=8)
    ap.add_argument("--seed", type=int, default=5)
    ap.add_argument("--out", default=os.path.join(RES, "apphw.json"))
    a = ap.parse_args()

    torch.manual_seed(a.seed)
    np.random.seed(a.seed)

    X = apps.load_image()
    Y = apps.second_image(X.shape)
    rb = np.clip(apps.blend16(apps.exact_mul, X, Y), 0, 255)
    rs = np.clip(apps.smooth16(apps.exact_mul, X), 0, 255)
    lib = library_verilog()
    rows = []

    # ---- exact reference system ------------------------------------------
    t = build_uniform(16, "EX4:2")
    ex_src = lib + "\n" + emit_verilog(t, K=0, top="exact_mult")
    hw = synth_apps(ex_src, "exact_mult", ("A", "B", "P"), None, "exact")
    rows.append(dict(name="Exact multiplier", lib="exact",
                     blend_psnr=float("inf"), smooth_psnr=float("inf"),
                     hw=hw))
    print(f"  {'Exact':26s} blend area={hw['blend']['area']:7.0f} "
          f"PDP={hw['blend']['pdp']:7.2f} | blur area={hw['blur']['area']:7.0f} "
          f"PDP={hw['blur']['pdp']:7.2f}", flush=True)
    json.dump(rows, open(a.out, "w"), indent=1)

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
        best = None
        q = Query(eps, eps, [0.5, 0.5, 0.0])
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
        _, tr, m = best
        mul = lambda x, y, tr=tr, K=m["K"]: apps.amul16(tr, K, x, y)
        src = lib + "\n" + emit_verilog(tr, K=m["K"], top="aprl_mult")
        hw = synth_apps(src, "aprl_mult", ("A", "B", "P"), None, f"aprl{eps}")
        rows.append(dict(name=f"Approx-RL($\\epsilon$={100*eps:g}\\%)",
                         lib="ours", MRED=m["MRED"], NMED=m["NMED"],
                         hw=hw, **quality(mul, X, Y, rb, rs)))
        print(f"  {rows[-1]['name'][:26]:26s} blend "
              f"area={hw['blend']['area']:7.0f} PDP={hw['blend']['pdp']:7.2f} "
              f"PSNR={rows[-1]['blend_psnr']:6.2f}", flush=True)
        json.dump(rows, open(a.out, "w"), indent=1)

    # ---- baselines --------------------------------------------------------
    bl = {r["name"]: r for r in json.load(open(os.path.join(RES,
                                                           "baselines.json")))}
    want = [d for d in B.all_designs() if bl.get(d["name"], {}).get("ok")]
    want.sort(key=lambda d: bl[d["name"]]["MRED"])
    pick = want[:: max(1, len(want) // a.nbase)][:a.nbase]
    for d in pick:
        try:
            src = "\n".join(open(x, encoding="utf-8", errors="replace").read()
                            for x in d["srcs"])
            incd = sorted({os.path.dirname(x) for x in d["srcs"]})
            mul = (lambda x, y, d=d: vsim.products(
                d["srcs"], d["top"], x, y, n=16, pa=d["ports"][0],
                pb=d["ports"][1], pr=d["ports"][2], params=d["params"]))
            hw = {}
            for app in ("blend", "blur"):
                v = apphw.build(app, src, d["top"], d["ports"], d["params"])
                r = synth.synth(v, top=apphw.TOP[app], tag=f"{d['name']}_{app}",
                                clk_port="clk", incdirs=incd)
                hw[app] = dict(area=r["area"], delay=r["delay"],
                               power=r["p_total"],
                               pdp=1e3 * r["p_total"] * r["delay"],
                               n_gates=r.get("n_gates"))
            rows.append(dict(name=d["name"], lib=d["lib"],
                             MRED=bl[d["name"]]["MRED"],
                             NMED=bl[d["name"]]["NMED"], hw=hw,
                             **quality(mul, X, Y, rb, rs)))
            print(f"  {d['name'][:26]:26s} blend "
                  f"area={hw['blend']['area']:7.0f} "
                  f"PDP={hw['blend']['pdp']:7.2f} "
                  f"PSNR={rows[-1]['blend_psnr']:6.2f}", flush=True)
        except Exception as e:
            print(f"  {d['name'][:26]:26s} FAILED {str(e)[:110]}")
        json.dump(rows, open(a.out, "w"), indent=1)
    print(f"wrote {len(rows)} rows to {a.out}")


if __name__ == "__main__":
    main()
