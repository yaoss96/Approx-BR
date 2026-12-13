"""Utilization and maximum frequency of every design of the FPGA study on the
ZCU104's XCZU7EV (-2), out of context.

Each multiplier sits between input and output registers on a clock of its
own, and all designs are implemented in one run.  The constraint of each
clock is then tightened until timing fails: a design that meets its period
is tried at the period it achieved and at least 5% below, one that fails at
the period it achieved, and once a met and a failed period are known, at
their midpoint, until they are within 2%.  A last run applies the tightest
met period of every design; Fmax = 1 / (T - min(WNS, 0)) of that run, and
the utilization is that of that run.  Results: results/tcad/fpga/ooc.json.

    python fpga/run_ooc.py <work dir (ASCII path)> [threads] [ids]
"""

from __future__ import annotations

import json
import math
import os
import re
import shutil
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import rtl  # noqa: E402

VIVADO = os.environ.get("VIVADO", r"D:\xilinx\Vivado\2024.2\bin\vivado.bat")
PART = "xczu7ev-ffvc1156-2-e"
TOL, STEP = 0.02, 0.95
T0 = float(os.environ.get("APRL_FPGA_T0", 2.0))
MAXIT = int(os.environ.get("APRL_FPGA_MAXIT", 9))
# the clocks of the out-of-context runs come from outside, so the minimum
# period of the global clock buffer is not checked there: BUFGCE/I of the
# XCZU7EV-2 in Vivado 2024.2 (bufg_limit.tcl); Fmax is capped at it
BUFG_MIN_NS = 1.290
OUT = os.environ.get("APRL_FPGA_OUT", os.path.join(rtl.RES, "ooc.json"))


def vivado(work, script, args, log):
    cmd = [VIVADO, "-mode", "batch", "-nojournal", "-log", log, "-source",
           script, "-tclargs", *args]
    p = subprocess.run(cmd, cwd=work, capture_output=True, text=True)
    if p.returncode:
        sys.exit(f"Vivado failed ({log}):\n" + p.stdout[-3000:])


def impl(work, threads, tag, periods, final):
    """One implementation run; a run whose results exist for the same
    periods is not repeated (the search can be resumed)."""
    want = "".join(f"{i} {T:.3f}\n" for i, T in periods.items())
    pf = os.path.join(work, f"periods_{tag}.txt")
    rf = os.path.join(work, f"result_{tag}.txt")
    done = (os.path.exists(rf) and os.path.exists(pf)
            and open(pf).read() == want
            and (not final or os.path.exists(os.path.join(work, f"util_{tag}.rpt"))))
    if not done:
        with open(pf, "w") as fh:
            fh.write(want)
        vivado(work, "ooc_impl.tcl", [".", str(threads), tag, str(int(final))],
               f"impl_{tag}.log")
    res = {}
    with open(os.path.join(work, f"result_{tag}.txt")) as fh:
        for ln in fh:
            i, T, w, c8 = ln.split()
            res[i] = dict(T=float(T), wns=float(w), carry8=int(c8))
    return res


def utilization(path):
    """Instance -> (total LUTs, FFs, block RAMs, DSPs) from a hierarchical
    utilization report (| Instance | Module | Total LUTs | Logic LUTs |
    LUTRAMs | SRLs | FFs | RAMB36 | RAMB18 | URAM | DSP Blocks |)."""
    out = {}
    for ln in open(path):
        f = [x.strip() for x in ln.split("|")]
        if len(f) > 11 and f[1].startswith("dut_"):
            out[f[1][4:]] = (int(f[3]), int(f[7]),
                             int(f[8]) + int(f[9]) + int(f[10]), int(f[11]))
    return out


def main():
    work = os.path.abspath(sys.argv[1])
    threads = int(sys.argv[2]) if len(sys.argv) > 2 else 4
    sel, ids = rtl.designs()
    if len(sys.argv) > 3:
        ids = sys.argv[3].split(",")
    os.makedirs(work, exist_ok=True)
    for s in ("ooc_synth.tcl", "ooc_impl.tcl"):
        shutil.copy(os.path.join(HERE, s), work)
    if not os.path.exists(os.path.join(work, "post_synth.dcp")):
        rtl.write_sources(ids, work, "ooc_top")
        with open(os.path.join(work, "synth.xdc"), "w") as fh:
            for i in ids:
                fh.write(f"create_clock -period {T0:.3f} -name clk_{i} "
                         f"[get_ports clk_{i}]\n")
        vivado(work, "ooc_synth.tcl", [".", str(threads), PART], "synth.log")
    st = {i: dict(T=T0, lo=None, hi=None) for i in ids}
    hist = []
    for it in range(MAXIT):
        res = impl(work, threads, f"it{it}", {i: st[i]["T"] for i in ids},
                   False)
        hist.append(res)
        busy = 0
        for i in ids:
            s, r = st[i], res[i]
            if math.isnan(r["wns"]):
                sys.exit(f"{i}: no timing path")
            ach = r["T"] - r["wns"]
            if r["wns"] >= 0:
                s["hi"] = r["T"] if s["hi"] is None else min(s["hi"], r["T"])
            else:
                s["lo"] = r["T"] if s["lo"] is None else max(s["lo"], r["T"])
            if s["hi"] is None:              # never met: try what it achieved
                s["T"] = ach
            elif s["lo"] is None:            # never failed: tighten
                s["T"] = min(ach, STEP * s["hi"])
            elif s["hi"] - s["lo"] > TOL * s["hi"]:
                s["T"] = 0.5 * (s["lo"] + s["hi"])
            else:                            # converged
                continue
            s["T"] = round(s["T"], 3)
            busy += 1
        print(f"iteration {it}: {busy} designs still searching", flush=True)
        if not busy:
            break
    final = impl(work, threads, "final", {i: st[i]["hi"] or st[i]["T"]
                                          for i in ids}, True)
    util = utilization(os.path.join(work, "util_final.rpt"))
    out = {}
    for i in ids:
        r = final[i]
        # Fmax: the tightest constraint met after routing in any run; the
        # last run, with every design at that constraint, gives the
        # utilization (placement varies by a few percent between runs, so
        # it need not meet that constraint again: wns)
        met = [h[i]["T"] for h in hist + [final] if h[i]["wns"] >= 0]
        capped = min(met) <= BUFG_MIN_NS
        out[i] = dict(T=r["T"], wns=r["wns"], carry8=r["carry8"],
                      luts=util[i][0], ffs=util[i][1], brams=util[i][2],
                      dsps=util[i][3], fmax_logic=1e3 / min(met),
                      fmax=1e3 / max(min(met), BUFG_MIN_NS), capped=capped,
                      # a capped design needs no failed period above the cap
                      converged=capped or (st[i]["lo"] is not None and
                                           st[i]["hi"] - st[i]["lo"]
                                           <= TOL * st[i]["hi"]),
                      search=[h[i] for h in hist])
    with open(OUT, "w") as fh:
        json.dump(dict(part=PART, tool="Vivado 2024.2",
                       bufg_min_ns=BUFG_MIN_NS, designs=out), fh, indent=1)
    for i in ids:
        o = out[i]
        print(f"{i} LUT={o['luts']:5d} CARRY8={o['carry8']:3d} "
              f"Fmax={o['fmax']:6.1f} MHz (T={o['T']:.3f}, WNS={o['wns']:+.3f})"
              + (" capped" if o["capped"] else "")
              + ("" if o["converged"] else " not converged"))


if __name__ == "__main__":
    main()
