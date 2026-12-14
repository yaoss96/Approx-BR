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


def blur_engine(did):
    """The blur engine (blur_engine.v) of design did: module be_<did>."""
    with open(os.path.join(HERE, "blur_engine.v"), encoding="utf-8") as fh:
        src = fh.read()
    return src.replace("@@NAME@@", f"be_{did}").replace("@@MULT@@",
                                                       f"{did}_mult")


def ooc_blur_top(ids):
    """One blur engine per design, each on clock clk_<id>; every port of an
    engine is a top-level port (not timed out of context)."""
    P = []
    for i in ids:
        P += [f"input clk_{i}", f"input rstn_{i}", f"input [7:0] pix_{i}",
              f"input vin_{i}", f"input lin_{i}", f"output rdy_{i}",
              f"input cwe_{i}", f"input [15:0] cin_{i}",
              f"output [7:0] q_{i}", f"output [39:0] s_{i}",
              f"output vout_{i}", f"output lout_{i}", f"input ordy_{i}"]
    L = ["module ooc_top(", ",\n".join("  " + p for p in P), ");"]
    for i in ids:
        L.append(f"  (* keep_hierarchy = \"yes\" *) be_{i} dut_{i}("
                 f".clk(clk_{i}), .rstn(rstn_{i}), .in_pix(pix_{i}), "
                 f".in_valid(vin_{i}), .in_last(lin_{i}), .in_ready(rdy_{i}), "
                 f".coef_we(cwe_{i}), .coef_in(cin_{i}), .out_q(q_{i}), "
                 f".out_sum(s_{i}), .out_valid(vout_{i}), .out_last(lout_{i}), "
                 f".out_ready(ordy_{i}));")
    L.append("endmodule")
    return "\n".join(L) + "\n"


def blur_top(ids):
    """blur_top of the board design: the engines of ids side by side, the
    pixel stream (pixel in tdata[7:0]) to the selected one, its results
    ({q, 16'b0, sum}) out; coefficients go to all engines.
    cfg0: [7:0] engine, [8] toggled once per coefficient; cfg1: [15:0] the
    coefficient."""
    n = len(ids)
    L = ["module blur_top (",
         "    (* X_INTERFACE_INFO = \"xilinx.com:signal:clock:1.0 clk CLK\" *)",
         "    (* X_INTERFACE_PARAMETER = \"ASSOCIATED_BUSIF s_axis:m_axis, "
         "ASSOCIATED_RESET rstn\" *)",
         "    input  wire        clk,",
         "    (* X_INTERFACE_INFO = \"xilinx.com:signal:reset:1.0 rstn RST\" *)",
         "    (* X_INTERFACE_PARAMETER = \"POLARITY ACTIVE_LOW\" *)",
         "    input  wire        rstn,",
         "    input  wire [31:0] s_axis_tdata,",
         "    input  wire        s_axis_tvalid,",
         "    output wire        s_axis_tready,",
         "    input  wire        s_axis_tlast,",
         "    output wire [63:0] m_axis_tdata,",
         "    output wire        m_axis_tvalid,",
         "    input  wire        m_axis_tready,",
         "    output wire        m_axis_tlast,",
         "    input  wire [31:0] cfg0,",
         "    input  wire [31:0] cfg1",
         ");",
         "    reg tog;",
         "    always @(posedge clk) tog <= cfg0[8];",
         "    wire cwe = cfg0[8] ^ tog;",
         "    wire [7:0] sel = cfg0[7:0];",
         f"    wire [{n - 1}:0] rdy, vout, lout;",
         f"    wire [7:0] q [0:{n - 1}];",
         f"    wire [39:0] s [0:{n - 1}];"]
    for k, i in enumerate(ids):
        L.append(f"    (* keep_hierarchy = \"yes\" *) be_{i} e{k} (.clk(clk), "
                 f".rstn(rstn), .in_pix(s_axis_tdata[7:0]), "
                 f".in_valid(s_axis_tvalid && sel == 8'd{k}), "
                 f".in_last(s_axis_tlast), .in_ready(rdy[{k}]), .coef_we(cwe), "
                 f".coef_in(cfg1[15:0]), .out_q(q[{k}]), .out_sum(s[{k}]), "
                 f".out_valid(vout[{k}]), .out_last(lout[{k}]), "
                 f".out_ready(m_axis_tready && sel == 8'd{k}));")
    L += ["    wire ok = sel < 8'd%d;" % n,
          "    assign s_axis_tready = ok && rdy[sel];",
          "    assign m_axis_tvalid = ok && vout[sel];",
          "    assign m_axis_tlast = lout[sel];",
          "    assign m_axis_tdata = {q[sel], 16'h0000, s[sel]};",
          "endmodule"]
    return "\n".join(L) + "\n"


def write_blur_sources(ids, out, top):
    """Multipliers and blur engines into out/designs.v, the top (ooc_top or
    blur_top) into out/<top>.v."""
    os.makedirs(out, exist_ok=True)
    with open(os.path.join(out, "designs.v"), "w", encoding="ascii",
              errors="replace") as fh:
        for i in ids:
            fh.write(f"// ---- {i}\n" + prefixed(i) + "\n" + blur_engine(i)
                     + "\n")
    body = ooc_blur_top(ids) if top == "ooc_top" else blur_top(ids)
    with open(os.path.join(out, top + ".v"), "w", encoding="ascii") as fh:
        fh.write(body)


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
