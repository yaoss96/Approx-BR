"""Runs on the ZCU104 under PYNQ, in a directory prepared by
run_blur_board.py --trace (approx_le.bit/.hwh, board_design.json,
blur_pad.npy, ref_blur.npy, expected.json, blur_a53.c; the runner sets
TRACE_DESIGN): the power of the board's 0.85 V core rail over time while the
test image is blurred N times in a row, by the engine of TRACE_DESIGN and in
software on the processor (blur_a53.c, compiled here with gcc -O3: the
arithmetic of apps.smooth16 with exact products).  Every run sleeps SLEEP_S
seconds before and after its N images.

The rail feeds both the programmable logic and the processor's cores.  As
in board_power.py, a second process reads the output voltage and current of
its regulator over PMBus, and the board's 12 V input.  The runs: the engine;
the software on one A53 core and on four; and on one core with the clock of
the programmable logic slowed to SLOW_MHZ, so that the idle engines and the
DMA stop switching.  A second pass repeats them in the reverse order.  The
first and the last output of every run are checked: the engine's against
the simulation, the software's against the exact blur.  Writes
board_trace_results.json and the samples to board_trace_samples.npz.
"""

import ctypes
import glob
import hashlib
import json
import os
import subprocess
import sys
import time

import numpy as np
from pynq import Clocks, Overlay, allocate

DESIGN = TRACE_DESIGN               # noqa: F821 (set by run_blur_board.py)
N = 100                             # images per run
SLEEP_S = 0.5
SETTLE_S = min(0.5, SLEEP_S / 5)    # not counted at the start of a sleep
PASSES = 2
SLOW_MHZ = 1.0
KINDS = ("engine", "a53", "a53x4", "a53_plslow")
THREADS = {"a53": 1, "a53x4": 4, "a53_plslow": 1}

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
D = exp["div"]["blur"]
ol = Overlay("approx_le.bit")
dma, cfg = ol.dma, ol.cfg
pl_mhz = Clocks.fclk0_mhz
mask = np.uint64((1 << 40) - 1)
coef = [k * 255 for k in (1, 4, 6, 4, 1, 4, 16, 24, 16, 4, 6, 24, 36, 24, 6,
                          4, 16, 24, 16, 4, 1, 4, 6, 4, 1)]
tog = 0
for c in coef:                      # tap (dy, dx) = 5 dy + dx first
    cfg.write(0x8, c)
    tog ^= 1
    cfg.write(0x0, tog << 8)
cfg.write(0x0, (tog << 8) | info["select"][DESIGN])

P = np.load("blur_pad.npy")
ref = np.load("ref_blur.npy")
H, W = ref.shape
ibuf = allocate(shape=(P.size,), dtype=np.uint32)
ibuf[:] = P.ravel()
ibuf.flush()
obuf = allocate(shape=(ref.size,), dtype=np.uint64)
lbuf = allocate(shape=(ref.size,), dtype=np.uint64)     # the last image


def engine(buf):
    dma.recvchannel.transfer(buf)
    dma.sendchannel.transfer(ibuf)
    dma.sendchannel.wait()
    dma.recvchannel.wait()


def engine_ok(buf):
    buf.invalidate()
    s = (np.array(buf) & mask).astype(np.int64)
    return hashlib.sha1(s.tobytes()).hexdigest() \
        == exp["designs"][DESIGN]["blur_sha1"]


CC = ["gcc", "-O3", "-mcpu=cortex-a53", "-fopenmp", "-shared", "-fPIC",
      f"-DDIVISOR={D}u", "blur_a53.c", "-o", "libblur_a53.so"]
subprocess.run(CC, check=True)
lib = ctypes.CDLL(os.path.abspath("libblur_a53.so"))
lib.blur.argtypes = [ctypes.c_void_p] * 3 + [ctypes.c_int] * 3
lib.blur.restype = None
pin = np.ascontiguousarray(P, dtype=np.uint8)
cin = np.array(coef, dtype=np.uint32)
sout = np.zeros((H, W), dtype=np.uint8)


def software(threads):
    lib.blur(pin.ctypes.data, cin.ctypes.data, sout.ctypes.data, H, W,
             threads)


def run(kind):
    """Checks one image, then sleeps, blurs N images and sleeps again."""
    th = THREADS.get(kind)
    if kind == "a53_plslow":
        Clocks.fclk0_mhz = SLOW_MHZ
    try:
        if kind == "engine":
            obuf[:] = 0
            obuf.flush()
            engine(obuf)
            first = engine_ok(obuf)
            lbuf[:] = 0
            lbuf.flush()
        else:
            sout[:] = 0
            software(th)
            first = bool(np.array_equal(sout, ref))
            sout[:] = 0
        clk = Clocks.fclk0_mhz
        t0 = time.monotonic()
        time.sleep(SLEEP_S)
        t1 = time.monotonic()
        if kind == "engine":
            for _ in range(N - 1):
                engine(obuf)
            engine(lbuf)
        else:
            for _ in range(N):
                software(th)
        t2 = time.monotonic()
        time.sleep(SLEEP_S)
        t3 = time.monotonic()
    finally:
        if kind == "a53_plslow":
            Clocks.fclk0_mhz = pl_mhz
    last = engine_ok(lbuf) if kind == "engine" else \
        bool(np.array_equal(sout, ref))
    return dict(kind=kind, threads=th, pl_mhz=clk, t0=t0, t1=t1, t2=t2,
                t3=t3, first=first, last=last, temps=temps())


def sh(cmd):
    return subprocess.run(cmd, shell=True, capture_output=True,
                          text=True).stdout.strip()


with open("power_sampler.py", "w") as fh:
    fh.write(SAMPLER)
proc = subprocess.Popen([sys.executable, "power_sampler.py", *FILES,
                         "trace_raw.npz"])
time.sleep(2.0)
runs = []
try:
    for ps in range(PASSES):
        for kind in (KINDS if ps % 2 == 0 else KINDS[::-1]):
            r = run(kind)
            r["pass_"] = ps
            runs.append(r)
            print(kind, ps, round(r["t2"] - r["t1"], 4), "s", r["first"],
                  r["last"], r["pl_mhz"], flush=True)
finally:
    proc.terminate()
    proc.wait(timeout=120)
assert abs(Clocks.fclk0_mhz - pl_mhz) < 0.1, "PL clock not restored"
with np.load("trace_raw.npz") as z:
    S = {k: z[k] for k in z.files}
os.remove("trace_raw.npz")

pw = S["v"].astype(np.float64) * S["i"] / 1e6           # W


def mean(t, x, a, b):
    m = (t >= a) & (t < b)
    return float(np.mean(x[m])), int(m.sum())


res = dict(design=DESIGN, pl_clock_mhz=pl_mhz, images=N, sleep_s=SLEEP_S,
           passes=PASSES, slow_mhz=SLOW_MHZ,
           rail="VCCINT (INT): IRPS5401 0x43 output 1",
           samples_per_s=len(S["t"]) / float(S["t"][-1] - S["t"][0]),
           a53_mhz=int(open("/sys/devices/system/cpu/cpu0/cpufreq/"
                            "scaling_cur_freq").read()) / 1e3,
           gcc=sh("gcc --version").splitlines()[0], cc=" ".join(CC),
           runs=[])
for r in runs:
    s = r["t2"] - r["t1"]
    a, n = mean(S["t"], pw, r["t1"], r["t2"])
    b, _ = mean(S["t"], pw, r["t0"] + SETTLE_S, r["t1"])
    c, _ = mean(S["t"], pw, r["t2"] + SETTLE_S, r["t3"])
    p12 = S["p12"] / 1e6
    out = dict(kind=r["kind"], threads=r["threads"], pass_=r["pass_"],
               pl_mhz=r["pl_mhz"], t0=r["t0"], t1=r["t1"], t2=r["t2"],
               t3=r["t3"], s=s, ms=1e3 * s / N, power_w=a, n=n,
               sleep_w=b, sleep_after_w=c, energy_j=a * s,
               added_j=(a - b) * s,
               board12v_w=mean(S["t8"], p12, r["t1"], r["t2"])[0],
               board12v_sleep_w=mean(S["t8"], p12, r["t0"] + SETTLE_S,
                                     r["t1"])[0],
               match_first=r["first"], match_last=r["last"],
               temps=r["temps"])
    res["runs"].append(out)
    print({k: (round(v, 4) if isinstance(v, float) else v)
           for k, v in out.items() if k not in ("temps", "t0", "t1", "t2",
                                                 "t3")}, flush=True)

json.dump(res, open("board_trace_results.json", "w"), indent=1)
t00 = S["t"][0]
np.savez_compressed(
    "board_trace_samples.npz", t=S["t"] - t00, v_mv=S["v"], i_ma=S["i"],
    t8=S["t8"] - t00, pout_uw=S["pout"], p12_uw=S["p12"],
    spans=np.array([[r["t0"] - t00, r["t1"] - t00, r["t2"] - t00,
                     r["t3"] - t00] for r in runs]),
    span_kind=np.array([r["kind"] for r in runs]),
    span_pass=np.array([r["pass_"] for r in runs]))
bad = [(r["kind"], r["pass_"]) for r in runs if not (r["first"] and r["last"])]
print("PL clock", pl_mhz, "MHz; A53", res["a53_mhz"], "MHz;",
      round(res["samples_per_s"]), "samples/s; runs differing:", bad or "none")
