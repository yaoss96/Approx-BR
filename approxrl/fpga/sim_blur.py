"""Simulate a blur engine (blur_engine.v) in Vivado's simulator on two small
random padded images and compare every output with the products of the
design's and-inverter graph (as run_apps_tcad.py and board_inputs.py).

    python fpga/sim_blur.py <work dir (ASCII path)> <id> [<id> ...]
(with APRL_WINBRIDGE=<dir of winbridge.py> when Yosys runs in WSL)
"""

from __future__ import annotations

import os
import shutil
import subprocess
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE))
sys.path.insert(0, HERE)
if os.environ.get("APRL_WINBRIDGE"):
    sys.path.insert(0, os.environ["APRL_WINBRIDGE"])
    import winbridge  # noqa: F401,E402

import apps  # noqa: E402
import exhaustive  # noqa: E402
import rtl  # noqa: E402
from sim_pe import BIN  # noqa: E402

WP, HP = 24, 16                     # padded image of the test
D = (apps.Q16 // 256) * 256 * 257   # normalization of apps.smooth16


def sh(work, *cmd):
    p = subprocess.run([os.path.join(BIN, cmd[0] + ".bat"), *cmd[1:]],
                       cwd=work, capture_output=True, text=True)
    if p.returncode:
        sys.exit(p.stdout[-3000:] + p.stderr[-2000:])
    return p.stdout


def expected(did, imgs, coef):
    with open(os.path.join(rtl.RES, "v", did + ".v"), encoding="utf-8") as fh:
        aag, amap = exhaustive.aig_from_verilog(fh.read(), "mult")
    out = []
    for P in imgs:
        a, b = [], []
        for y in range(HP - 4):
            for x in range(WP - 4):
                for t in range(25):
                    a.append(int(P[y + t // 5, x + t % 5]) * 257)
                    b.append(int(coef[t]))
        pr = exhaustive.aig_products(aag, amap, np.array(a, np.uint32),
                                     np.array(b, np.uint32))
        s = pr.astype(np.int64).reshape(-1, 25).sum(axis=1)
        out.append(np.stack([s, np.minimum(s // D, 255)], axis=1))
    return np.concatenate(out)


def main():
    work = os.path.abspath(sys.argv[1])
    rng = np.random.default_rng(1)
    imgs = [rng.integers(0, 256, (HP, WP)) for _ in range(2)]
    imgs[0][0, :] = 255
    imgs[1][-1, :] = 0
    coef = (apps.GAUSS5.ravel() * (apps.Q16 // 256)).astype(np.int64)
    for did in sys.argv[2:]:
        w = os.path.join(work, did)
        os.makedirs(w, exist_ok=True)
        with open(os.path.join(w, "designs.v"), "w", encoding="ascii",
                  errors="replace") as fh:
            fh.write(rtl.prefixed(did) + "\n" + rtl.blur_engine(did))
        with open(os.path.join(HERE, "tb_blur.sv")) as fh:
            tb = fh.read()
        n = HP * WP
        for k, v in (("@@ENGINE@@", f"be_{did}"), ("@@WP@@", str(WP)),
                     ("@@NPIX@@", str(n)),
                     ("@@NOUT@@", str(2 * (HP - 4) * (WP - 4)))):
            tb = tb.replace(k, v)
        with open(os.path.join(w, "tb_blur.sv"), "w") as fh:
            fh.write(tb)
        with open(os.path.join(w, "img.hex"), "w") as fh:
            fh.write("\n".join(f"{int(v):02x}" for P in imgs
                               for v in P.ravel()) + "\n")
        with open(os.path.join(w, "coef.hex"), "w") as fh:
            fh.write("\n".join(f"{int(v):04x}" for v in coef) + "\n")
        sh(w, "xvlog", "designs.v")
        sh(w, "xvlog", "-sv", "tb_blur.sv")
        sh(w, "xelab", "tb", "-s", "tbsim", "--override_timeunit",
           "--timescale", "1ns/1ps")
        log = sh(w, "xsim", "tbsim", "-R")
        got = np.loadtxt(os.path.join(w, "out.txt"), dtype=np.int64, ndmin=2)
        want = expected(did, imgs, coef)
        last = got[:, 2]
        ok = (got.shape[0] == want.shape[0]
              and np.array_equal(got[:, :2], want)
              and last.sum() == 2 and last[-1] == 1
              and last[want.shape[0] // 2 - 1] == 1)
        print(did, "DONE" in log, got.shape[0], "outputs,",
              "match" if ok else "MISMATCH")
        if not ok:
            bad = np.nonzero((got[:, :2] != want[:len(got)]).any(axis=1))[0]
            print("  first differences at", bad[:5], got[bad[:3]], want[bad[:3]])


if __name__ == "__main__":
    main()
