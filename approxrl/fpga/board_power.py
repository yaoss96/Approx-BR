"""Runs on the ZCU104 under PYNQ, in a directory prepared by
run_blur_board.py (approx_le.bit/.hwh, board_design.json, blur_pad.npy,
ref_blur.npy, expected.json): the power of every blur engine of the batch.

A second process reads the PMBus telemetry of the regulator of the 0.85 V
core rail VCCINT (the IRPS5401 at 0x43, output 1, which PYNQ calls INT):
output voltage and current, as fast as the bus allows, and every eighth
time also the regulator's own power reading and the board's 12 V input
(INA226).  Each engine first blurs the test image once, checked against the
simulation; then the processor polls the DMA for IDLE_S seconds with the
engine idle; then the engine blurs the image N times in a row, the last
output checked again.  The power of a span is the mean of the products of
voltage and current read in it.  A second pass, in the reverse order,
repeats the measurement.  Writes board_power_results.json and the samples to
board_power_samples.npz.
"""

import glob
import hashlib
import json
import os
import subprocess
import sys
import time

import numpy as np
from pynq import Clocks, Overlay, allocate

N = 1000                            # images per engine and pass
IDLE_S = 1.0
PASSES = 2

# the sampling process: reads until SIGTERM, then saves its samples
SAMPLER = """
import signal, sys, time
import numpy as np
run = [True]
signal.signal(signal.SIGTERM, lambda *a: run.__setitem__(0, False))
fv, fi, fp, f12 = [open(p, "rb", buffering=0) for p in sys.argv[1:5]]
def rd(f):
    f.seek(0)
    return int(f.read())
t, v, i, t8, p, q = [], [], [], [], [], []
k = 0
while run[0]:
    t.append(time.monotonic())
    v.append(rd(fv))                    # mV
    i.append(rd(fi))                    # mA
    if k % 8 == 0:
        t8.append(time.monotonic())
        p.append(rd(fp))                # uW
        q.append(rd(f12))               # uW
    k += 1
np.savez(sys.argv[5], t=np.array(t), v=np.array(v, np.int32),
         i=np.array(i, np.int32), t8=np.array(t8),
         pout=np.array(p, np.int64), p12=np.array(q, np.int64))
"""


def hwmon(name, dev=""):
    for d in sorted(glob.glob("/sys/class/hwmon/hwmon*")):
        if (open(d + "/name").read().strip() == name
                and dev in os.path.realpath(d)):
            return d
    raise RuntimeError(f"no hwmon device {name} {dev}")


INT = hwmon("irps5401", "-0043/")
assert open(INT + "/in2_label").read().strip() == "vout1"
assert open(INT + "/curr2_label").read().strip() == "iout1"
assert open(INT + "/power2_label").read().strip() == "pout1"
IN12 = hwmon("ina226")
AMS = hwmon("ams")
FILES = (INT + "/in2_input", INT + "/curr2_input", INT + "/power2_input",
         IN12 + "/power1_input")


def temps():
    """The AMS temperatures (deg C), by label."""
    out = {}
    for p in sorted(glob.glob(AMS + "/temp*_input")):
        lab = p.replace("_input", "_label")
        name = open(lab).read().strip() if os.path.exists(lab) else \
            os.path.basename(p)
        out[name] = int(open(p).read()) / 1e3
    return out


info = json.load(open("board_design.json"))
exp = json.load(open("expected.json"))
ol = Overlay("approx_le.bit")
dma, cfg = ol.dma, ol.cfg
mask = np.uint64((1 << 40) - 1)
coef = [k * 255 for k in (1, 4, 6, 4, 1, 4, 16, 24, 16, 4, 6, 24, 36, 24, 6,
                          4, 16, 24, 16, 4, 1, 4, 6, 4, 1)]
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


def blur():
    dma.recvchannel.transfer(obuf)
    dma.sendchannel.transfer(ibuf)
    dma.sendchannel.wait()
    dma.recvchannel.wait()


def cleared_blur(did):
    """One image into a cleared buffer; does it match the simulation?"""
    obuf[:] = 0
    obuf.flush()
    blur()
    obuf.invalidate()
    s = (np.array(obuf) & mask).astype(np.int64)
    return hashlib.sha1(s.tobytes()).hexdigest() \
        == exp["designs"][did]["blur_sha1"]


with open("power_sampler.py", "w") as fh:
    fh.write(SAMPLER)
proc = subprocess.Popen([sys.executable, "power_sampler.py", *FILES,
                         "power_raw.npz"])
time.sleep(2.0)

order = [d for d, _ in sorted(info["select"].items(), key=lambda t: t[1])]
runs = []
try:
    for ps in range(PASSES):
        for did in (order if ps % 2 == 0 else order[::-1]):
            cfg.write(0x0, (tog << 8) | info["select"][did])
            first = cleared_blur(did)
            t0 = time.monotonic()
            while time.monotonic() - t0 < IDLE_S:
                dma.sendchannel.idle    # the polling of DMA wait; idle engine
            t1 = time.monotonic()
            for _ in range(N - 1):
                blur()
            last = cleared_blur(did)
            t2 = time.monotonic()
            runs.append(dict(design=did, pass_=ps, t0=t0, t1=t1, t2=t2,
                             first=first, last=last, temps=temps()))
finally:
    proc.terminate()
    proc.wait(timeout=120)
with np.load("power_raw.npz") as z:
    S = {k: z[k] for k in z.files}
os.remove("power_raw.npz")

pw = S["v"].astype(np.float64) * S["i"] / 1e6           # W


def mean(t, x, a, b):
    m = (t >= a) & (t < b)
    return float(np.mean(x[m])), int(m.sum())


res = dict(pl_clock_mhz=Clocks.fclk0_mhz, images=N, idle_s=IDLE_S,
           passes=PASSES, rail="VCCINT (INT): IRPS5401 0x43 output 1",
           samples_per_s=len(S["t"]) / float(S["t"][-1] - S["t"][0]),
           designs={})
for r in runs:
    a, n = mean(S["t"], pw, r["t1"], r["t2"])
    b, m = mean(S["t"], pw, r["t0"], r["t1"])
    out = dict(s=r["t2"] - r["t1"], ms=1e3 * (r["t2"] - r["t1"]) / N,
               power_w=a, n=n, idle_w=b, n_idle=m,
               v_mv=mean(S["t"], S["v"], r["t1"], r["t2"])[0],
               i_ma=mean(S["t"], S["i"], r["t1"], r["t2"])[0],
               pout_w=mean(S["t8"], S["pout"] / 1e6, r["t1"], r["t2"])[0],
               pout_idle_w=mean(S["t8"], S["pout"] / 1e6, r["t0"], r["t1"])[0],
               board12v_w=mean(S["t8"], S["p12"] / 1e6, r["t1"], r["t2"])[0],
               board12v_idle_w=mean(S["t8"], S["p12"] / 1e6, r["t0"],
                                    r["t1"])[0],
               match_first=r["first"], match_last=r["last"],
               temps=r["temps"])
    res["designs"].setdefault(r["design"], {})[f"pass{r['pass_']}"] = out
    print(r["design"], r["pass_"], {k: (round(v, 4) if isinstance(v, float)
                                        else v) for k, v in out.items()
                                    if k != "temps"}, flush=True)

json.dump(res, open("board_power_results.json", "w"), indent=1)
t00 = S["t"][0]
np.savez_compressed(
    "board_power_samples.npz", t=S["t"] - t00, v_mv=S["v"], i_ma=S["i"],
    t8=S["t8"] - t00, pout_uw=S["pout"], p12_uw=S["p12"],
    spans=np.array([[r["t0"] - t00, r["t1"] - t00, r["t2"] - t00]
                    for r in runs]),
    span_design=np.array([r["design"] for r in runs]),
    span_pass=np.array([r["pass_"] for r in runs]))
bad = [r["design"] for r in runs if not (r["first"] and r["last"])]
print("PL clock", res["pl_clock_mhz"], "MHz;", round(res["samples_per_s"]),
      "samples/s; designs differing from the simulation:", bad or "none")
