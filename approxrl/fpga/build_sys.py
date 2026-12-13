"""Build the board design (build_sys.tcl) with every design of the study in
mult_array, and keep the bitstream, the hardware handoff, the reports and the
order of the designs (the select value of each) in results/tcad/fpga/board/.

    python fpga/build_sys.py <work dir> <threads> <PL clock, MHz>

Use a short ASCII work path (the block design's generated files are deeply
nested; on Windows, e.g. `subst Q: <dir>` and pass Q:/sys).
"""

from __future__ import annotations

import json
import os
import re
import shutil
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import rtl  # noqa: E402

VIVADO = os.environ.get("VIVADO", r"D:\xilinx\Vivado\2024.2\bin\vivado.bat")
OUT = os.path.join(rtl.RES, "board")


def timing(path):
    """(WNS, TNS, WHS) of the design from report_timing_summary."""
    txt = open(path).read()
    m = re.search(r"WNS\(ns\)\s+TNS\(ns\).*?\n[-\s]+\n\s*(\S+)\s+(\S+)\s+\S+\s+\S+"
                  r"\s+(\S+)", txt)
    return tuple(float(x) for x in m.groups())


def main():
    work = os.path.abspath(sys.argv[1])
    threads, mhz = sys.argv[2], sys.argv[3]
    sel, ids = rtl.designs()
    if "--collect" not in sys.argv:       # else only collect a finished build
        os.makedirs(work, exist_ok=True)
        rtl.write_sources(ids, work, "mult_array")
        for f in ("pe_top.v", "build_sys.tcl"):
            shutil.copy(os.path.join(HERE, f), work)
        p = subprocess.run([VIVADO, "-mode", "batch", "-nojournal", "-log",
                            "build.log", "-source", "build_sys.tcl",
                            "-tclargs", work, threads, mhz], cwd=work,
                           capture_output=True, text=True)
        if p.returncode:
            sys.exit("Vivado failed:\n" + p.stdout[-4000:])
    wns, tns, whs = timing(os.path.join(work, "sys_timing.rpt"))
    os.makedirs(OUT, exist_ok=True)
    for f in ("approx_le.bit", "approx_le.hwh", "sys_timing.rpt",
              "sys_util.rpt", "sys_util_hier.rpt"):
        shutil.copy(os.path.join(work, f), OUT)
    # the clock the PS generates (the closest it can get to the request)
    hwh = open(os.path.join(work, "approx_le.hwh"), encoding="utf-8-sig").read()
    act = float(re.search(r'PSU__CRL_APB__PL0_REF_CTRL__ACT_FREQMHZ" '
                          r'VALUE="([\d.]+)"', hwh).group(1))
    info = dict(pl_clock_mhz=act, requested_mhz=float(mhz), wns=wns, tns=tns,
                whs=whs, select={i: k for k, i in enumerate(ids)})
    with open(os.path.join(OUT, "board_design.json"), "w") as fh:
        json.dump(info, fh, indent=1)
    print(f"{mhz} MHz: WNS {wns} ns, TNS {tns} ns, WHS {whs} ns")
    if wns < 0 or whs < 0:
        sys.exit("timing not met")


if __name__ == "__main__":
    main()
