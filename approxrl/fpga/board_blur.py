"""Runs on the ZCU104 under PYNQ, in a directory holding one batch of blur
engines (approx_le.bit/.hwh, board_design.json from build_sys.py --blur),
blur_pad.npy (the padded test image), ref_blur.npy (the exact blur) and
expected.json (board_inputs.py).

Loads the 25 coefficients of apps.smooth16 into every engine, then streams
the padded image through each engine and compares its sums with the
simulation's digest; computes the PSNR of the 8-bit image against the exact
one.  Writes board_blur_results.json and the images to blur_images.npz.
"""

import hashlib
import json
import time

import numpy as np
from pynq import Clocks, Overlay, allocate

info = json.load(open("board_design.json"))
exp = json.load(open("expected.json"))
ol = Overlay("approx_le.bit")
dma, cfg = ol.dma, ol.cfg
mask = np.uint64((1 << 40) - 1)
D = exp["div"]["blur"]
coef = [k * 255 for k in (1, 4, 6, 4, 1, 4, 16, 24, 16, 4, 6, 24, 36, 24, 6,
                          4, 16, 24, 16, 4, 1, 4, 6, 4, 1)]


def psnr(ref, test):
    mse = float(np.mean((ref.astype(np.float64) - test.astype(np.float64)) ** 2))
    return float("inf") if mse <= 0 else 10.0 * np.log10(255.0 ** 2 / mse)


tog = 0
for c in coef:                      # tap (dy, dx) = 5 dy + dx first
    cfg.write(0x8, c)
    tog ^= 1
    cfg.write(0x0, tog << 8)

P = np.load("blur_pad.npy")
ref = np.load("ref_blur.npy")
ibuf = allocate(shape=(P.size,), dtype=np.uint32)
ibuf[:] = P.ravel()
ibuf.flush()
obuf = allocate(shape=(ref.size,), dtype=np.uint64)

res = dict(pl_clock_mhz=Clocks.fclk0_mhz, words=int(P.size),
           outputs=int(ref.size), designs={})
images = {}
for did, sel in sorted(info["select"].items(), key=lambda t: t[1]):
    cfg.write(0x0, (tog << 8) | sel)
    obuf[:] = 0
    obuf.flush()
    t0 = time.perf_counter()
    dma.recvchannel.transfer(obuf)
    dma.sendchannel.transfer(ibuf)
    dma.sendchannel.wait()
    dma.recvchannel.wait()
    ms = 1e3 * (time.perf_counter() - t0)
    obuf.invalidate()
    out = np.array(obuf)
    s = (out & mask).astype(np.int64)
    q = (out >> np.uint64(56)).astype(np.uint8).reshape(ref.shape)
    r = dict(ms=ms,
             match=hashlib.sha1(s.tobytes()).hexdigest()
             == exp["designs"][did]["blur_sha1"],
             q_ok=bool(np.array_equal(q, np.clip(s // D, 0, 255)
                                      .astype(np.uint8).reshape(ref.shape))),
             psnr=psnr(ref, q))
    res["designs"][did] = r
    images[did] = q
    print(did, sel, {k: (round(v, 2) if isinstance(v, float) else v)
                     for k, v in r.items()}, flush=True)

json.dump(res, open("board_blur_results.json", "w"), indent=1)
np.savez_compressed("blur_images.npz", **images)
bad = [d for d, r in res["designs"].items() if not (r["match"] and r["q_ok"])]
print("PL clock", res["pl_clock_mhz"], "MHz; designs differing from the "
      "simulation:", bad or "none")
