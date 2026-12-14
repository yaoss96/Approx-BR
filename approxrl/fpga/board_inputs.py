"""Inputs of the board run (board_app.py) and the results it must reproduce.

The operand streams of the 16-bit blend and 5x5 Gaussian blur of apps.py on
the test image (apps.load_tcad_image), in the order pe_top consumes them
({b, a} words, the products of one output pixel consecutive: 2 for the blend,
25 for the blur), and 2^20 random operand
pairs (with all-ones operands mixed in) whose products are checked one by
one.  For every design, the sums the paper's simulation gives
(exhaustive.aig_products on its and-inverter graph, as run_apps_tcad.py) are
reduced to SHA-1 digests, with the simulated PSNR of both kernels.

    python fpga/board_inputs.py <out dir>
(with APRL_WINBRIDGE=<dir of winbridge.py> when Yosys runs in WSL)
"""

from __future__ import annotations

import hashlib
import json
import os
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
SRC = os.path.dirname(HERE)
sys.path.insert(0, SRC)
sys.path.insert(0, HERE)
if os.environ.get("APRL_WINBRIDGE"):
    sys.path.insert(0, os.environ["APRL_WINBRIDGE"])
    import winbridge  # noqa: F401,E402

import apps  # noqa: E402
import exhaustive  # noqa: E402
import rtl  # noqa: E402

Q16 = apps.Q16
DIV = {"blend": Q16 * 257, "blur": (Q16 // 256) * 256 * 257, "check": 1}
GROUP = {"blend": 2, "blur": 25, "check": 1}


def streams():
    """(a, b) operand arrays of each stream, products of an output adjacent."""
    X = apps.load_tcad_image()
    Y = apps.second_image(X.shape)
    S = {}

    def capture(name, n):
        def mul(a, b):
            # apps.py lays the products out factor-major (all first products
            # of the output pixels, then all second ...); pe_top wants them
            # pixel-major
            S[name] = (np.asarray(a, np.uint32).reshape(n, -1).T.ravel(),
                       np.asarray(b, np.uint32).reshape(n, -1).T.ravel())
            return apps.exact_mul(a, b)
        return mul

    ref = {"blend": np.clip(apps.blend16(capture("blend", 2), X, Y), 0, 255),
           "blur": np.clip(apps.smooth16(capture("blur", 25), X), 0, 255)}
    g = np.random.default_rng(20261213)
    a = g.integers(0, 1 << 16, 1 << 20, dtype=np.uint32)
    b = g.integers(0, 1 << 16, 1 << 20, dtype=np.uint32)
    a[::8] = 0xFFFF
    b[3::8] = 0xFFFF
    S["check"] = (a, b)
    return S, ref


def sums(prod, n):
    return prod.astype(np.int64).reshape(-1, n).sum(axis=1)


def main():
    out = sys.argv[1]
    os.makedirs(out, exist_ok=True)
    S, ref = streams()
    for k, (a, b) in S.items():
        np.save(os.path.join(out, f"{k}.npy"),
                (b.astype(np.uint32) << 16) | a.astype(np.uint32))
    for k, r in ref.items():
        np.save(os.path.join(out, f"ref_{k}.npy"), r.astype(np.uint8))
    sel, ids = rtl.designs()
    exp = {}
    for i in ids:
        with open(os.path.join(rtl.RES, "v", i + ".v"), encoding="utf-8") as fh:
            src = fh.read()
        aag, amap = exhaustive.aig_from_verilog(src, "mult")
        e = {}
        for k, (a, b) in S.items():
            s = sums(exhaustive.aig_products(aag, amap, a, b), GROUP[k])
            e[k + "_sha1"] = hashlib.sha1(s.tobytes()).hexdigest()
            if k in ref:
                img = np.clip(s // DIV[k], 0, 255).reshape(ref[k].shape)
                e[k + "_psnr"] = apps.psnr(ref[k], img)
        exp[i] = e
        print(i, {k: round(v, 3) for k, v in e.items() if k.endswith("psnr")},
              flush=True)
    with open(os.path.join(out, "expected.json"), "w") as fh:
        json.dump(dict(group=GROUP, div=DIV, designs=exp), fh, indent=1)


if __name__ == "__main__":
    main()
