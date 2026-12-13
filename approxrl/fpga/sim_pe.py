"""Simulate pe_top with three designs in Vivado's simulator (tb_pe.sv).

    python fpga/sim_pe.py <work dir (ASCII path)> [id,id,id]
"""

from __future__ import annotations

import os
import shutil
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import rtl  # noqa: E402

BIN = os.path.dirname(os.environ.get("VIVADO",
                                     r"D:\xilinx\Vivado\2024.2\bin\vivado.bat"))


def sh(work, *cmd):
    p = subprocess.run([os.path.join(BIN, cmd[0] + ".bat"), *cmd[1:]],
                       cwd=work, capture_output=True, text=True)
    if p.returncode:
        sys.exit(p.stdout[-3000:] + p.stderr[-2000:])
    return p.stdout


def main():
    work = os.path.abspath(sys.argv[1])
    ids = (sys.argv[2] if len(sys.argv) > 2 else "d07,d00,d68").split(",")
    assert len(ids) == 3
    os.makedirs(work, exist_ok=True)
    rtl.write_sources(ids, work, "mult_array")
    shutil.copy(os.path.join(HERE, "pe_top.v"), work)
    # the reference modules by name (a .bat wrapper splits "-d X=Y" at the =)
    with open(os.path.join(HERE, "tb_pe.sv")) as fh:
        tb = fh.read()
    for k, i in enumerate(ids):
        tb = tb.replace(f"`REF{k} ", f"{i}_mult ")
    with open(os.path.join(work, "tb_pe.sv"), "w") as fh:
        fh.write(tb)
    sh(work, "xvlog", "designs.v", "mult_array.v", "pe_top.v")
    sh(work, "xvlog", "-sv", "tb_pe.sv")
    # some library sources carry a `timescale, the others none
    sh(work, "xelab", "tb", "-s", "tbsim", "--override_timeunit",
       "--timescale", "1ns/1ps")
    out = sh(work, "xsim", "tbsim", "-R")
    print("\n".join(ln for ln in out.splitlines()
                    if "MISMATCH" in ln or "DONE" in ln))


if __name__ == "__main__":
    main()
