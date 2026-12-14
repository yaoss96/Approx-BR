"""Build the board design (build_sys.tcl) with every design of the study in
mult_array, and keep the bitstream, the hardware handoff, the reports and the
order of the designs (the select value of each) in results/tcad/fpga/board/.

    python fpga/build_sys.py <work dir> <threads> <PL clock, MHz>
    python fpga/build_sys.py <work dir> <threads> <MHz> --blur <batch>
(the blur engines of a batch of run_blur_ooc.py, results in
results/tcad/fpga/blur_board/b<batch>/; --collect only collects a build)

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
    out, top = OUT, "pe_top"
    sel, ids = rtl.designs()
    if "--blur" in sys.argv:              # the blur engines of one batch
        import run_blur_ooc
        b = int(sys.argv[sys.argv.index("--blur") + 1])
        ids = run_blur_ooc.board_batches()[b]
        out, top = os.path.join(rtl.RES, "blur_board", f"b{b}"), "blur_top"
    if "--collect" not in sys.argv:       # else only collect a finished build
        os.makedirs(work, exist_ok=True)
        if top == "pe_top":
            rtl.write_sources(ids, work, "mult_array")
            shutil.copy(os.path.join(HERE, "pe_top.v"), work)
        else:
            rtl.write_blur_sources(ids, work, "blur_top")
        shutil.copy(os.path.join(HERE, "build_sys.tcl"), work)
        p = subprocess.run([VIVADO, "-mode", "batch", "-nojournal", "-log",
                            "build.log", "-source", "build_sys.tcl",
                            "-tclargs", work.replace("\\", "/"), threads, mhz, top],
                           cwd=work,
                           capture_output=True, text=True)
        if p.returncode:
            sys.exit("Vivado failed:\n" + p.stdout[-4000:])
    wns, tns, whs = timing(os.path.join(work, "sys_timing.rpt"))
    os.makedirs(out, exist_ok=True)
    for f in ("approx_le.bit", "approx_le.hwh", "sys_timing.rpt",
              "sys_util.rpt", "sys_util_hier.rpt"):
        shutil.copy(os.path.join(work, f), out)
    # the clock the PS generates (the closest it can get to the request)
    hwh = open(os.path.join(work, "approx_le.hwh"), encoding="utf-8-sig").read()
    act = float(re.search(r'PSU__CRL_APB__PL0_REF_CTRL__ACT_FREQMHZ" '
                          r'VALUE="([\d.]+)"', hwh).group(1))
    info = dict(pl_clock_mhz=act, requested_mhz=float(mhz), wns=wns, tns=tns,
                whs=whs, select={i: k for k, i in enumerate(ids)})
    with open(os.path.join(out, "board_design.json"), "w") as fh:
        json.dump(info, fh, indent=1)
    print(f"{mhz} MHz: WNS {wns} ns, TNS {tns} ns, WHS {whs} ns")
    if wns < 0 or whs < 0:
        sys.exit("timing not met")


if __name__ == "__main__":
    main()
