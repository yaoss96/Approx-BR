"""Runs on the ZCU104 under PYNQ, in a directory holding approx_le.bit/.hwh,
board_design.json (build_sys.py) and the outputs of board_inputs.py.

For every design: select it in pe_top, stream the check pairs, the blend and
the blur through the DMA, and compare the sums with the simulation's digests;
compute the PSNR of both images against the exact ones.  Writes
board_results.json.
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
mask = (1 << 40) - 1


def psnr(ref, test):
    mse = float(np.mean((ref.astype(np.float64) - test.astype(np.float64)) ** 2))
    return float("inf") if mse <= 0 else 10.0 * np.log10(255.0 ** 2 / mse)


ibuf, obuf, ref = {}, {}, {}
for k in ("check", "blend", "blur"):
    w = np.load(k + ".npy")
    ibuf[k] = allocate(shape=w.shape, dtype=np.uint32)
    ibuf[k][:] = w
    ibuf[k].flush()
    obuf[k] = allocate(shape=(len(w) // exp["group"][k],), dtype=np.uint64)
    if k != "check":
        ref[k] = np.load(f"ref_{k}.npy")

res = dict(pl_clock_mhz=Clocks.fclk0_mhz, designs={},
           words={k: len(v) for k, v in ibuf.items()},
           outputs={k: len(v) for k, v in obuf.items()})
for did, sel in sorted(info["select"].items(), key=lambda t: t[1]):
    r = {}
    for k in ("check", "blend", "blur"):
        cfg.write(0x0, (exp["group"][k] << 8) | sel)
        cfg.write(0x8, exp["div"][k])
        obuf[k][:] = 0
        obuf[k].flush()
        t0 = time.perf_counter()
        dma.recvchannel.transfer(obuf[k])
        dma.sendchannel.transfer(ibuf[k])
        dma.sendchannel.wait()
        dma.recvchannel.wait()
        r[k + "_ms"] = 1e3 * (time.perf_counter() - t0)
        obuf[k].invalidate()
        out = np.array(obuf[k])
        s = (out & np.uint64(mask)).astype(np.int64)
        r[k + "_match"] = (hashlib.sha1(s.tobytes()).hexdigest()
                           == exp["designs"][did][k + "_sha1"])
        if k != "check":
            q = (out >> np.uint64(56)).astype(np.uint8).reshape(ref[k].shape)
            r[k + "_psnr"] = psnr(ref[k], q)
            # the 8-bit outputs of pe_top against the quotients of its sums
            r[k + "_q_ok"] = bool(np.array_equal(
                q, np.clip(s // exp["div"][k], 0, 255).astype(np.uint8)
                .reshape(ref[k].shape)))
    res["designs"][did] = r
    print(did, sel, {k: (round(v, 2) if isinstance(v, float) else v)
                     for k, v in r.items()}, flush=True)

json.dump(res, open("board_results.json", "w"), indent=1)
bad = [d for d, r in res["designs"].items()
       if not all(v for k, v in r.items() if k.endswith(("_match", "_q_ok")))]
print("PL clock", res["pl_clock_mhz"], "MHz; designs differing from the "
      "simulation:", bad or "none")
