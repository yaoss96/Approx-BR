"""Open-source synthesis + timing/power flow.

    Verilog  --Yosys/ABC-->  Nangate45 gate netlist  --OpenROAD/OpenSTA-->
    area, critical-path delay, power

Every design (ours and every baseline) goes through the identical script, which
is what makes the comparison fair.  Results are cached on a hash of the netlist
so repeated evaluations of the same design are free.
"""

from __future__ import annotations

import hashlib
import json
import os
import re
import shutil
import subprocess
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
PDK = os.environ.get("APRL_PDK", "/opt/aprl/pdk/nangate45")
LIB = os.path.join(PDK, "lib", "NangateOpenCellLibrary_typical.lib")
TECH_LEF = os.path.join(PDK, "lef", "NangateOpenCellLibrary.tech.lef")
CELL_LEF = os.path.join(PDK, "lef", "NangateOpenCellLibrary.macro.lef")
WORK = os.environ.get("APRL_WORK", "/opt/aprl/work")
CACHE = os.environ.get("APRL_CACHE", "/opt/aprl/cache")
YOSYS = os.environ.get("APRL_YOSYS", "yosys")
OPENROAD = os.environ.get("APRL_OPENROAD", "openroad")

# Delay target handed to ABC (ps).  Tight enough that every design is mapped
# delay-first; the achieved delay is then measured by STA.
TARGET_PS = int(os.environ.get("APRL_TARGET_PS", "400"))
# Clock period used for the power report (ns).
POWER_PERIOD_NS = float(os.environ.get("APRL_POWER_NS", "2.0"))

os.makedirs(WORK, exist_ok=True)
os.makedirs(CACHE, exist_ok=True)


class SynthError(RuntimeError):
    pass


def _sh(cmd, cwd, timeout=1800):
    p = subprocess.run(cmd, cwd=cwd, shell=True, capture_output=True,
                       text=True, timeout=timeout)
    return p.returncode, p.stdout, p.stderr


YOSYS_TCL = """
read_verilog {incs}{src}
hierarchy -check -top {top}
proc; opt; fsm; opt; memory; opt
techmap; opt
dfflibmap -liberty {lib}
abc -liberty {lib} -D {target}
setundef -zero
splitnets
opt_clean -purge
write_verilog -noattr {out}
stat -liberty {lib}
"""

STA_TCL = """
read_lef {tech_lef}
read_lef {cell_lef}
read_liberty {lib}
read_verilog {mapped}
link_design {top}
{clock}
set_load 4.0 [all_outputs]
puts "APRL_AREA [sta::format_area [rsz::design_area] 6]"
puts "APRL_WNS [sta::worst_slack_cmd max]"
report_checks -path_delay max -digits 6
set_power_activity -input -activity 0.5 -duty 0.5
report_power -digits 6
exit
"""


def _parse_power(txt):
    """Pull the Total row out of an OpenSTA report_power table."""
    out = {}
    for line in txt.splitlines():
        s = line.strip()
        if s.lower().startswith("total"):
            nums = re.findall(r"[-+]?\d*\.?\d+(?:e[-+]?\d+)?", s)
            if len(nums) >= 4:
                out = dict(p_internal=float(nums[0]), p_switching=float(nums[1]),
                           p_leakage=float(nums[2]), p_total=float(nums[3]))
                break
    return out


def _parse_yosys_cells(txt):
    # `stat` prints one block per module; the top module's block is last.
    m = re.findall(r"Number of cells:\s*(\d+)", txt)
    return int(m[-1]) if m else None


def _parse_yosys_area(txt_):
    m = re.findall(r"Chip area for (?:top )?module.*?:\s*([0-9.]+)", txt_)
    return float(m[-1]) if m else None


def synth(verilog: str, top="mult", tag=None, use_cache=True,
          target_ps=None, period_ns=None, incdirs=(), clk_port=None):
    """Synthesize and characterize one design.

    Returns dict with area (um^2), delay (ns), power (W) and gate count.
    """
    target_ps = TARGET_PS if target_ps is None else target_ps
    period_ns = POWER_PERIOD_NS if period_ns is None else period_ns
    key = hashlib.sha1(
        (verilog + f"|{top}|{target_ps}|{period_ns}|"
         + "|".join(sorted(incdirs)) + f"|{clk_port}|v7").encode()).hexdigest()
    cpath = os.path.join(CACHE, key + ".json")
    if use_cache and os.path.exists(cpath):
        with open(cpath) as f:
            return json.load(f)

    d = tempfile.mkdtemp(prefix="aprl_", dir=WORK)
    try:
        src = os.path.join(d, "design.v")
        mapped = os.path.join(d, "mapped.v")
        with open(src, "w") as f:
            f.write(verilog)
        ys = os.path.join(d, "run.ys")
        with open(ys, "w") as f:
            incs = "".join(f'-I{q} ' for q in incdirs)
            f.write(YOSYS_TCL.format(src=src, top=top, lib=LIB, incs=incs,
                                     target=target_ps, out=mapped))
        rc, so, se = _sh(f"{YOSYS} -s {ys}", d)
        if rc != 0 or not os.path.exists(mapped):
            raise SynthError(f"yosys failed rc={rc}\n{se[-3000:]}\n{so[-2000:]}")
        res = dict(area_yosys=_parse_yosys_area(so),
                   n_gates=_parse_yosys_cells(so),
                   target_ps=target_ps, period_ns=period_ns)

        tcl = os.path.join(d, "sta.tcl")
        with open(tcl, "w") as f:
            if clk_port:
                # OpenSTA has no remove_from_collection; a clock port needs no
                # input delay, so constrain the data inputs only.
                clock = (f"create_clock -name clk -period {period_ns} "
                         f"[get_ports {clk_port}]" + chr(10) +
                         f"set_input_delay -clock clk 0 "
                         f"[all_inputs -no_clocks]" + chr(10) +
                         f"set_output_delay -clock clk 0 [all_outputs]")
            else:
                clock = (f"create_clock -name vclk -period {period_ns}\n"
                         f"set_input_delay -clock vclk 0 [all_inputs]\n"
                         f"set_output_delay -clock vclk 0 [all_outputs]")
            f.write(STA_TCL.format(lib=LIB, mapped=mapped, top=top,
                                   period=period_ns, tech_lef=TECH_LEF,
                                   cell_lef=CELL_LEF, clock=clock))
        rc, so, se = _sh(f"{OPENROAD} -no_init -exit {tcl}", d)
        if rc != 0:
            raise SynthError(f"openroad failed rc={rc}\n{se[-3000:]}\n{so[-3000:]}")
        m = re.search(r"APRL_AREA\s+([0-9.eE+-]+)", so)
        if m:
            res["area"] = float(m.group(1))
        # Critical-path delay: prefer the arrival time printed by
        # report_checks; fall back to (period - worst slack), which is
        # equivalent because I/O delays are zero against a virtual clock.
        m = re.search(r"([-0-9.eE+]+)\s+data arrival time", so)
        if m:
            res["delay"] = abs(float(m.group(1)))
        else:
            m = re.search(r"APRL_WNS\s+([-0-9.eE+]+)", so)
            if m:
                res["delay"] = period_ns - float(m.group(1)) * 1e9
        mw = re.search(r"APRL_WNS\s+([-0-9.eE+]+)", so)
        # sta::worst_slack_cmd returns seconds; the rest of this module is ns
        res["wns"] = float(mw.group(1)) * 1e9 if mw else None
        res.update(_parse_power(so))
        if "area" not in res:
            res["area"] = res["area_yosys"]
        res["adp"] = res["area"] * res["delay"]
        res["pdp"] = res["p_total"] * res["delay"] * 1e3    # pJ = W * ns * 1e3
        if tag:
            res["tag"] = tag
        with open(cpath, "w") as f:
            json.dump(res, f)
        return res
    finally:
        shutil.rmtree(d, ignore_errors=True)


def tool_versions():
    v = {}
    for name, cmd in (("yosys", f"{YOSYS} -V"),
                      ("openroad", f"{OPENROAD} -version")):
        try:
            rc, so, se = _sh(cmd, WORK, timeout=120)
            v[name] = (so + se).strip().splitlines()[0]
        except Exception as e:                                # pragma: no cover
            v[name] = f"unavailable ({e})"
    v["liberty"] = LIB
    return v


if __name__ == "__main__":
    import sys
    print(json.dumps(tool_versions(), indent=2))
    demo = """
module mult(A,B,P);
  input [7:0] A; input [7:0] B; output [15:0] P;
  assign P = A*B;
endmodule
"""
    print(json.dumps(synth(demo, use_cache=False), indent=2))
