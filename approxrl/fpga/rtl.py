"""Verilog for the FPGA study.

* prefixed(): a design's netlist with every module renamed <id>_<name>, so
  that all designs can be read into one Vivado run;
* ooc_top(): the characterization top, every multiplier between input and
  output registers on a clock of its own (Fmax and utilization, run_ooc.py);
* pe_array(): the multiplier array of the board design, all designs fed by the
  same operands and selected by a register (pe_top.v, build_sys.py).
"""

from __future__ import annotations

import json
import os
import re

HERE = os.path.dirname(os.path.abspath(__file__))
RES = os.path.join(os.path.dirname(HERE), "results", "tcad", "fpga")


def designs():
    """The selection of select_designs.py and the ids of all its netlists."""
    with open(os.path.join(RES, "designs.json")) as fh:
        sel = json.load(fh)
    ids = sorted({r[k] for r in sel["rows"] for k in ("id", "alt") if r.get(k)}
                 | {r["id"] for r in sel["refs"]})
    return sel, ids


def prefixed(did):
    """Netlist <did>.v with each module renamed <did>_<module>."""
    with open(os.path.join(RES, "v", did + ".v"), encoding="utf-8") as fh:
        src = fh.read()
    names = set(re.findall(r"^\s*module\s+([A-Za-z_][A-Za-z0-9_$]*)", src, re.M))
    assert "mult" in names, did
    pat = re.compile(r"\b(" + "|".join(sorted(map(re.escape, names), key=len,
                                              reverse=True)) + r")\b")
    return pat.sub(lambda m: f"{did}_{m.group(1)}", src)


def ooc_top(ids):
    """One register-wrapped multiplier per design, each on clock clk_<id>."""
    L = ["module ooc_top("]
    L.append(",\n".join(f"  input clk_{i}, input [15:0] a_{i}, input [15:0] b_{i},"
                        f" output reg [31:0] p_{i}" for i in ids))
    L.append(");")
    for i in ids:
        L += [f"  reg [15:0] ar_{i}, br_{i};",
              f"  wire [31:0] pw_{i};",
              f"  always @(posedge clk_{i}) begin",
              f"    ar_{i} <= a_{i}; br_{i} <= b_{i}; p_{i} <= pw_{i};",
              "  end",
              f"  (* keep_hierarchy = \"yes\" *) {i}_mult dut_{i}"
              f"(.A(ar_{i}), .B(br_{i}), .P(pw_{i}));"]
    L.append("endmodule")
    return "\n".join(L) + "\n"


def pe_array(ids):
    """mult_array: the product of the selected design, registered.  Each
    design has input registers of its own, loaded only while it is selected,
    so that the others do not toggle."""
    n = len(ids)
    L = ["module mult_array(",
         "  input clk, input en, input [7:0] sel,",
         "  input [15:0] a, input [15:0] b,",
         "  output reg [31:0] p);"]
    for k, i in enumerate(ids):
        L += [f"  reg [15:0] ar_{k}, br_{k};",
              f"  reg [31:0] pr_{k};",
              f"  wire [31:0] pw_{k};",
              f"  always @(posedge clk) if (en) begin",
              f"    if (sel == 8'd{k}) begin ar_{k} <= a; br_{k} <= b; end",
              f"    pr_{k} <= pw_{k};",
              "  end",
              f"  (* keep_hierarchy = \"yes\" *) {i}_mult u_{k}"
              f"(.A(ar_{k}), .B(br_{k}), .P(pw_{k}));"]
    L += ["  always @(posedge clk) if (en) begin",
          "    case (sel)"]
    L += [f"      8'd{k}: p <= pr_{k};" for k in range(n)]
    L += ["      default: p <= 32'd0;",
          "    endcase",
          "  end",
          "endmodule"]
    return "\n".join(L) + "\n"


def write_sources(ids, out, top):
    """All prefixed netlists into out/designs.v, the top into out/<top>.v."""
    os.makedirs(out, exist_ok=True)
    # some library sources have comments in other scripts; Vivado gets ASCII
    with open(os.path.join(out, "designs.v"), "w", encoding="ascii",
              errors="replace") as fh:
        for i in ids:
            fh.write(f"// ---- {i}\n" + prefixed(i) + "\n")
    body = ooc_top(ids) if top == "ooc_top" else pe_array(ids)
    with open(os.path.join(out, top + ".v"), "w", encoding="ascii") as fh:
        fh.write(body)
