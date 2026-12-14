"""Application quality of every design through its and-inverter graph.

The 16-bit blend and 5x5 Gaussian-blur kernels of apps.py are run on the
journal's test image (apps.load_tcad_image) with the products of each netlist (exhaustive.aig_products), so the policy's designs,
the rule-based floor and the library designs go through the same path.  For
each design: PSNR of both kernels and the mean signed error of the products
the kernel issued, relative to their mean (the bias that accumulates in the
blur's sum of five products).

    python run_apps_tcad.py <designs.json> ...   (lists of {key, src} records)
"""

from __future__ import annotations

import hashlib
import json
import os
import sys
import time

import numpy as np

import apps
import exhaustive

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, "results", "tcad", "apps_tcad.json")


class Recorder:
    """A mul callable that also accumulates the error of the products."""

    def __init__(self, aag, amap):
        self.aag, self.amap = aag, amap
        self.err = self.prod = 0.0

    def __call__(self, x, y):
        p = exhaustive.aig_products(self.aag, self.amap, x, y)
        ex = x.astype(np.int64) * y.astype(np.int64)
        self.err += float((p - ex).sum())
        self.prod += float(ex.sum())
        return p


def quality(src, X, Y, ref_b, ref_s, incdirs=()):
    aag, amap = exhaustive.aig_from_verilog(src, "mult", incdirs)
    out = {}
    for name, fn in (("blend", lambda m: apps.blend16(m, X, Y)),
                     ("blur", lambda m: apps.smooth16(m, X))):
        rec = Recorder(aag, amap)
        img = np.clip(fn(rec), 0, 255)
        ref = ref_b if name == "blend" else ref_s
        out[name + "_psnr"] = apps.psnr(ref, img)
        out[name + "_bias"] = rec.err / max(rec.prod, 1.0)
    return out


def main():
    X = apps.load_tcad_image()
    Y = apps.second_image(X.shape)
    ref_b = np.clip(apps.blend16(apps.exact_mul, X, Y), 0, 255)
    ref_s = np.clip(apps.smooth16(apps.exact_mul, X), 0, 255)
    res = {}
    if os.path.exists(OUT):
        with open(OUT) as f:
            res = json.load(f)
    t0 = time.time()
    for path in sys.argv[1:]:
        with open(path) as f:
            items = json.load(f)
        for it in items:
            key = hashlib.sha1(it["src"].encode()).hexdigest()
            if key in res:
                continue
            res[key] = quality(it["src"], X, Y, ref_b, ref_s,
                               tuple(it.get("incdirs", ())))
            with open(OUT, "w") as f:
                json.dump(res, f)
    print(f"{len(res)} designs, {time.time() - t0:.0f}s")


if __name__ == "__main__":
    main()
