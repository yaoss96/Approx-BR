"""The 5x5 Gaussian blur of apps.smooth16 as a datapath in the standard-cell
flow of the paper (synth.py: Yosys/ABC to Nangate45, OpenSTA), once with the
multiplier of each design of the budget table.

The datapath of one output pixel is combinational, as the multipliers are
synthesized: the 25 multipliers, one per tap, with the window pixels and the
coefficients as inputs (so synthesis cannot specialize the multipliers to the
kernel), and the balanced adder tree that sums their products.  The line
buffer that forms the windows and the final scaling by the constant
255 x 256 x 257 are the same for every design and are not synthesized.
Results: results/tcad/blur_pe.json (area, critical-path delay).

    python blur_pe.py [workers]
(on Windows with APRL_WINBRIDGE=<dir of winbridge.py>: synthesis in WSL)
"""

from __future__ import annotations

import json
import os
import sys
from concurrent.futures import ThreadPoolExecutor

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(HERE, "fpga"))
if os.environ.get("APRL_WINBRIDGE"):
    sys.path.insert(0, os.environ["APRL_WINBRIDGE"])
    import winbridge  # noqa: F401,E402

import rtl  # noqa: E402
import synth  # noqa: E402

OUT = os.path.join(HERE, "results", "tcad", "blur_pe.json")

PE = """
module bpe (win, coef, sum);
  input [199:0] win;          // tap t = 5 dy + dx: win[8t +: 8]
  input [399:0] coef;         // coef[16t +: 16]
  output [39:0] sum;
  wire [799:0] p;
  genvar g;
  generate for (g = 0; g < 25; g = g + 1) begin : t
    @@MULT@@ u (.A({win[8*g +: 8], win[8*g +: 8]}), .B(coef[16*g +: 16]),
                .P(p[32*g +: 32]));
  end endgenerate
  // balanced adder tree, 25 -> 13 -> 7 -> 4 -> 2 -> 1
  wire [519:0] s1;
  wire [279:0] s2;
  wire [159:0] s3;
  wire [79:0] s4;
  generate for (g = 0; g < 12; g = g + 1) begin : a1
    assign s1[40*g +: 40] = {8'd0, p[64*g +: 32]} + {8'd0, p[64*g+32 +: 32]};
  end endgenerate
  assign s1[480 +: 40] = {8'd0, p[768 +: 32]};
  generate for (g = 0; g < 6; g = g + 1) begin : a2
    assign s2[40*g +: 40] = s1[80*g +: 40] + s1[80*g+40 +: 40];
  end endgenerate
  assign s2[240 +: 40] = s1[480 +: 40];
  generate for (g = 0; g < 3; g = g + 1) begin : a3
    assign s3[40*g +: 40] = s2[80*g +: 40] + s2[80*g+40 +: 40];
  end endgenerate
  assign s3[120 +: 40] = s2[240 +: 40];
  generate for (g = 0; g < 2; g = g + 1) begin : a4
    assign s4[40*g +: 40] = s3[80*g +: 40] + s3[80*g+40 +: 40];
  end endgenerate
  assign sum = s4[0 +: 40] + s4[40 +: 40];
endmodule
"""


def verilog(did):
    return rtl.prefixed(did) + "\n" + PE.replace("@@MULT@@", f"{did}_mult")


def run(did):
    r = synth.synth(verilog(did), top="bpe", tag=f"bpe_{did}")
    return did, dict(area=r["area"], delay=r["delay"], wns=r.get("wns"),
                     n_gates=r.get("n_gates"))


def main():
    import run_blur_ooc
    ids, _ = run_blur_ooc.engines()
    if len(sys.argv) > 2:
        ids = sys.argv[2].split(",")
    res = {}
    if os.path.exists(OUT):
        with open(OUT) as fh:
            res = json.load(fh)
    todo = [i for i in ids if i not in res]
    workers = int(sys.argv[1]) if len(sys.argv) > 1 else 3
    with ThreadPoolExecutor(workers) as ex:
        for did, r in ex.map(run, todo):
            res[did] = r
            with open(OUT, "w") as fh:
                json.dump(res, fh, indent=1)
            print(f"{did} area={r['area']:9.1f} delay={r['delay']:.3f} "
                  f"gates={r['n_gates']}", flush=True)


if __name__ == "__main__":
    main()
