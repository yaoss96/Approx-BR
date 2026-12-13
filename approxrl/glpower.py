"""Power from gate-level simulation instead of vectorless propagation.

    p = gate_level_power(verilog)          # dict: vectorless, zero, delay

The design is synthesized with the commands of synth.py and flattened.  The
mapped netlist is simulated with Icarus Verilog on random operands applied at
the power-analysis clock (2 ns), against cell models that Yosys derives from
the Liberty functions, and OpenSTA reads the activity from the VCD:

  zero   zero-delay simulation: functional transitions only;
  delay  every cell output gets an inertial delay equal to its largest arc
         delay in the SDF that OpenSTA writes for the design, so the
         simulation contains the glitches of unbalanced paths.

Vectorless analysis (a fixed input activity of 0.5 propagated through the
logic) is reported for reference: it compounds activity through deep XOR and
carry logic and overstates multiplier power by an order of magnitude.
"""

from __future__ import annotations

import os
import re
import shutil
import subprocess
import tempfile

import synth

YOSYS = synth.YOSYS
OPENROAD = synth.OPENROAD
IVERILOG = os.environ.get("APRL_IVERILOG", "iverilog")
VVP = os.environ.get("APRL_VVP", "vvp")

SYN = """read_verilog {incs}{src}
hierarchy -check -top {top}
proc; opt; fsm; opt; memory; opt
techmap; opt
dfflibmap -liberty {lib}
abc -liberty {lib} -D {target}
setundef -zero
splitnets
opt_clean -purge
flatten
opt_clean -purge
write_verilog -noattr {out}
"""

STA = """read_lef {tech_lef}
read_lef {cell_lef}
read_liberty {lib}
read_verilog {net}
link_design {top}
create_clock -name vclk -period {period}
set_input_delay -clock vclk 0 [all_inputs]
set_output_delay -clock vclk 0 [all_outputs]
set_load 4.0 [all_outputs]
{body}
"""

TB = """`timescale 1ps/1ps
module tb;
  reg [{na}:0] A; reg [{nb}:0] B; wire [{npw}:0] P;
  {top} dut(.A(A), .B(B), .P(P));
  integer i; integer seed;
  initial begin
    seed = {seed}; A = 0; B = 0;
    $dumpfile("{vcd}"); $dumpvars(0, tb.dut);
    for (i = 0; i < {nvec}; i = i + 1) begin
      #{period_ps}; A = $random(seed) & {mask}; B = $random(seed) & {mask};
    end
    #{period_ps} $finish;
  end
endmodule
"""


def _sh(cmd, cwd, timeout=3600):
    p = subprocess.run(cmd, cwd=cwd, shell=True, capture_output=True,
                       text=True, timeout=timeout)
    if p.returncode != 0:
        raise RuntimeError(f"{cmd.split()[0]} failed:\n{p.stderr[-2000:]}"
                           f"\n{p.stdout[-2000:]}")
    return p.stdout


def cell_models(workdir):
    """Liberty functions as Verilog, with a delay parameter per output."""
    path = os.path.join(workdir, "cells_sim.v")
    if os.path.exists(path):
        return path
    raw = os.path.join(workdir, "cells_raw.v")
    _sh(f"{YOSYS} -q -p 'read_liberty -ignore_miss_func {synth.LIB}; "
        f"write_verilog -noattr {raw}'", workdir)
    out, outs = [], set()
    for line in open(raw):
        m = re.match(r"\s*module\s+(\w+)\(", line)
        if m:
            outs = set()
        m = re.match(r"\s*output\s+(\w+);", line)
        if m:
            outs.add(m.group(1))
            out.append(line)
            out.append(f"  parameter D_{m.group(1)} = 0;\n")
            continue
        m = re.match(r"(\s*)assign\s+(\w+)\s*=(.*)", line)
        if m and m.group(2) in outs:
            line = f"{m.group(1)}assign #(D_{m.group(2)}) {m.group(2)} ={m.group(3)}\n"
        out.append(line)
    with open(path, "w") as f:
        f.writelines(out)
    return path


def _power(txt):
    for line in txt.splitlines():
        s = line.strip()
        if s.startswith("Total"):
            v = [float(x) for x in re.findall(r"[-+]?\d*\.?\d+(?:e[-+]?\d+)?", s)]
            return dict(internal=v[0], switching=v[1], leakage=v[2], total=v[3])
    raise RuntimeError("no power report")


def _sdf_delays(sdf):
    """instance -> {output pin: largest IOPATH delay in ps}."""
    out, inst = {}, None
    for line in open(sdf):
        m = re.match(r"\s*\(INSTANCE\s*([^)]*)\)", line)
        if m:
            inst = m.group(1).strip()
            continue
        m = re.match(r"\s*\(IOPATH\s+\S+\s+(\S+)\s+(.*)\)\s*$", line)
        if m and inst:
            vals = [float(x) for x in re.findall(r"[-+]?\d*\.?\d+", m.group(2))]
            if vals:
                d = out.setdefault(inst, {})
                d[m.group(1)] = max(d.get(m.group(1), 0.0), 1000.0 * max(vals))
    return out


def _annotate(net, delays, dst):
    lines = []
    for line in open(net):
        m = re.match(r"(\s*)(\w+)\s+(\S+)\s*\($", line.rstrip("\n"))
        if m and m.group(3) in delays:
            ov = ", ".join(f".D_{p}({max(1, round(d))})"
                           for p, d in sorted(delays[m.group(3)].items()))
            line = f"{m.group(1)}{m.group(2)} #({ov}) {m.group(3)} (\n"
        lines.append(line)
    with open(dst, "w") as f:
        f.writelines(lines)


def gate_level_power(verilog, top="mult", n=16, nvec=2000, seed=2027,
                     period_ns=2.0, incdirs=(), modes=("zero", "delay"),
                     operand_bits=None, keep=None):
    """Power (W) of a multiplier with ports A, B (n bits) and P (2n bits)."""
    root = os.path.join(synth.WORK, "glpower")
    os.makedirs(root, exist_ok=True)
    models = cell_models(root)
    d = tempfile.mkdtemp(prefix="glp_", dir=root)
    try:
        src = os.path.join(d, "d.v")
        with open(src, "w") as f:
            f.write(verilog)
        incs = "".join(f"-I{q} " for q in incdirs)
        with open(os.path.join(d, "s.ys"), "w") as f:
            f.write(SYN.format(incs=incs, src=src, top=top, lib=synth.LIB,
                               target=synth.TARGET_PS,
                               out=os.path.join(d, "flat.v")))
        _sh(f"{YOSYS} -q -s s.ys", d)
        common = dict(tech_lef=synth.TECH_LEF, cell_lef=synth.CELL_LEF,
                      lib=synth.LIB, top=top, period=period_ns)
        with open(os.path.join(d, "v.tcl"), "w") as f:
            f.write(STA.format(net="flat.v", body=(
                "set_power_activity -input -activity 0.5 -duty 0.5\n"
                "report_power -digits 6\nwrite_sdf -digits 4 d.sdf\nexit"),
                **common))
        res = dict(vectorless=_power(_sh(f"{OPENROAD} -no_init -exit v.tcl", d)))
        ob = operand_bits or n
        for mode in modes:
            net = "flat.v"
            if mode == "delay":
                _annotate(os.path.join(d, "flat.v"),
                          _sdf_delays(os.path.join(d, "d.sdf")),
                          os.path.join(d, "flat_dly.v"))
                net = "flat_dly.v"
            vcd = f"{mode}.vcd"
            with open(os.path.join(d, "tb.v"), "w") as f:
                f.write(TB.format(na=n - 1, nb=n - 1, npw=2 * n - 1, top=top,
                                  seed=seed, vcd=vcd, nvec=nvec,
                                  period_ps=int(round(1000 * period_ns)),
                                  mask=f"{n}'h{(1 << ob) - 1:x}"))
            _sh(f"{IVERILOG} -o sim tb.v {net} {models}", d)
            _sh(f"{VVP} -n sim", d)
            with open(os.path.join(d, "p.tcl"), "w") as f:
                f.write(STA.format(net="flat.v", body=(
                    f"read_vcd -scope tb/dut {vcd}\nreport_power -digits 6\n"
                    "exit"), **common))
            res[mode] = _power(_sh(f"{OPENROAD} -no_init -exit p.tcl", d))
            os.remove(os.path.join(d, vcd))
        return res
    finally:
        if keep:
            shutil.copytree(d, keep, dirs_exist_ok=True)
        shutil.rmtree(d, ignore_errors=True)
