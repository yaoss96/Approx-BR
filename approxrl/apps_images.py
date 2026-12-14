"""Blur outputs of the designs shown in the figure of the applications
(gen_tcad.BLUR_FIG): the 5x5 Gaussian blur of apps.smooth16 on the journal's
test image, with each design's products from its and-inverter graph (as
run_apps_tcad.py).  Results: results/tcad/apps_blur_images.npz, one 8-bit
image per design id of results/tcad/fpga/designs.json.

    python apps_images.py
(on Windows with APRL_WINBRIDGE=<dir of winbridge.py>: Yosys in WSL)
"""

from __future__ import annotations

import json
import os
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
if os.environ.get("APRL_WINBRIDGE"):
    sys.path.insert(0, os.environ["APRL_WINBRIDGE"])
    import winbridge  # noqa: F401,E402

import apps  # noqa: E402
import exhaustive  # noqa: E402

R = os.path.join(HERE, "results", "tcad")
FAMILIES = ("rl", "rules", "floor", "nsga2r", "evoapprox", "opact", "nsga2")


def main():
    sel = json.load(open(os.path.join(R, "fpga", "designs.json")))
    eps = max(r["eps"] for r in sel["rows"])
    ids = {r["col"]: r["id"] for r in sel["rows"]
           if r["eps"] == eps and r["col"] in FAMILIES}
    X = apps.load_tcad_image()
    out = {}
    for c, did in ids.items():
        with open(os.path.join(R, "fpga", "v", did + ".v"), encoding="utf-8") as fh:
            aag, amap = exhaustive.aig_from_verilog(fh.read(), "mult")
        img = apps.smooth16(lambda x, y: exhaustive.aig_products(aag, amap, x, y), X)
        out[did] = np.clip(img, 0, 255).astype(np.uint8)
        print(c, did, flush=True)
    np.savez_compressed(os.path.join(R, "apps_blur_images.npz"), **out)


if __name__ == "__main__":
    main()
