"""Characterise every baseline design: functional error (Verilator) and PPA
(Yosys + OpenROAD on Nangate45), using the identical flow applied to our own
designs."""

from __future__ import annotations

import argparse
import json
import os
import sys
import time

import numpy as np

import baselines as B
import vsim
import synth

OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "results")
os.makedirs(OUT, exist_ok=True)


def make_pairs(bits, N, seed, path):
    g = np.random.default_rng(seed)
    hi = 1 << bits
    A = g.integers(0, hi, N, dtype=np.int64).astype(np.uint32)
    Bb = g.integers(0, hi, N, dtype=np.int64).astype(np.uint32)
    vsim.write_pairs(A, Bb, path)
    return A, Bb


def wrap(d):
    """Verilog wrapper exposing every baseline as mult(A,B,P)."""
    i0, i1, o = d["ports"]
    pm = ""
    if d["params"]:
        pm = "#(" + ", ".join(f".{k}({v})" for k, v in d["params"].items()) + ") "
    return (f"module mult(A, B, P);\n"
            f"  input [15:0] A; input [15:0] B; output [31:0] P;\n"
            f"  {d['top']} {pm}u0(.{i0}(A), .{i1}(B), .{o}(P));\n"
            f"endmodule\n")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--pairs", default="/opt/aprl/pairs_eval.bin")
    ap.add_argument("--npairs", type=int, default=1 << 22)
    ap.add_argument("--seed", type=int, default=20260812)
    ap.add_argument("--pairs15", default="/opt/aprl/pairs15_eval.bin",
                    help="non-negative 15-bit operands; signed-arithmetic "
                         "designs are only comparable on this range")
    ap.add_argument("--func", action="store_true")
    ap.add_argument("--synth", action="store_true")
    ap.add_argument("--out", default=os.path.join(OUT, "baselines.json"))
    a = ap.parse_args()
    if not (a.func or a.synth):
        a.func = a.synth = True

    if not os.path.exists(a.pairs):
        make_pairs(16, a.npairs, a.seed, a.pairs)
        print(f"wrote {a.npairs} 16-bit pairs to {a.pairs}")
    if not os.path.exists(a.pairs15):
        make_pairs(15, a.npairs, a.seed, a.pairs15)
        print(f"wrote {a.npairs} 15-bit pairs to {a.pairs15}")

    prev = {}
    if os.path.exists(a.out):
        with open(a.out) as f:
            prev = {r["name"] + "|" + r["lib"]: r for r in json.load(f)}

    rows = []
    ds = B.all_designs()
    for i, d in enumerate(ds):
        key = d["name"] + "|" + d["lib"]
        r = dict(prev.get(key, {}), name=d["name"], lib=d["lib"])
        t0 = time.time()
        try:
            if a.func and "MRED" not in r:
                m = vsim.evaluate(d["srcs"], d["top"], n=16,
                                  pa=d["ports"][0], pb=d["ports"][1],
                                  pr=d["ports"][2], params=d["params"],
                                  pairs=a.pairs)
                r.update(m)
            if a.func and "MRED15" not in r:
                # signed cores are only meaningful on non-negative operands
                m15 = vsim.evaluate(d["srcs"], d["top"], n=16,
                                    pa=d["ports"][0], pb=d["ports"][1],
                                    pr=d["ports"][2], params=d["params"],
                                    pairs=a.pairs15)
                r.update({k + "15": v for k, v in m15.items()})
            if a.synth and "area" not in r:
                srcs = "\n".join(open(s, encoding="utf-8", errors="replace").read()
                                 for s in d["srcs"])
                # some designs `include` a header that lives beside the sources
                incd = sorted({os.path.dirname(s) for s in d["srcs"]})
                pv = synth.synth(srcs + "\n" + wrap(d), top="mult",
                                 tag=d["name"], incdirs=incd)
                r.update({k: v for k, v in pv.items() if k != "tag"})
            r["ok"] = r.get("MRED", 1.0) < B.MRED_SANITY
            r["ok15"] = r.get("MRED15", 1.0) < B.MRED_SANITY
            r["signed_like"] = bool(not r["ok"] and r["ok15"])
        except Exception as e:
            r["error"] = str(e)[:300]
            r["ok"] = False
        rows.append(r)
        st = (f"MRED={r.get('MRED', float('nan')):.3e} "
              f"area={r.get('area', float('nan')):8.1f} "
              f"delay={r.get('delay', float('nan')):.4f}"
              if "error" not in r else "FAIL " + r["error"][:80])
        print(f"[{i+1:3d}/{len(ds)}] {d['lib']:10s} {d['name']:24s} {st} "
              f"({time.time()-t0:.1f}s)", flush=True)
        with open(a.out, "w") as f:
            json.dump(rows, f, indent=1)
    ok = [r for r in rows if r.get("ok")]
    print(f"\n{len(ok)}/{len(rows)} designs usable "
          f"(MRED < {B.MRED_SANITY})")


if __name__ == "__main__":
    main()
