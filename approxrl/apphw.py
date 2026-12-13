"""Complete application datapaths, so area/power/PDP can be reported for the
whole system rather than for the multiplier in isolation.

Two processing elements are built, both registered so that timing and power are
measured against a real clock:

  blend PE   out = (a*X + b*Y) >> 16, with a+b = 2^16-1.
             Two multipliers, one adder, one normalising shift.

  blur PE    one row of a 5x5 Gaussian per cycle: five multipliers, a 5-input
             adder tree and an accumulator, so a pixel completes in five
             cycles.  This is the usual line-buffered convolution structure.

The multiplier is instantiated by name, so the identical PE is synthesised with
the exact multiplier, with one of ours, or with a published baseline; only the
multiplier changes between rows of the table.
"""

from __future__ import annotations

BLEND = """
module app_blend(clk, rst, x, y, wa, wb, q);
  input clk, rst;
  input [15:0] x, y;      // two 16-bit pixel streams
  input [15:0] wa, wb;    // blend weights, wa + wb = 65535
  output reg [15:0] q;
  wire [31:0] pa, pb;
  {MUL} u_a(.{PA}(x),  .{PB}(wa), .{PR}(pa));
  {MUL} u_b(.{PA}(y),  .{PB}(wb), .{PR}(pb));
  wire [32:0] sum = {{1'b0, pa}} + {{1'b0, pb}};
  always @(posedge clk) begin
    if (rst) q <= 16'd0;
    else     q <= sum[31:16];
  end
endmodule
"""

BLUR = """
module app_blur(clk, rst, p0, p1, p2, p3, p4, k0, k1, k2, k3, k4, start, q);
  input clk, rst, start;
  input [15:0] p0, p1, p2, p3, p4;   // five pixels of one kernel row
  input [15:0] k0, k1, k2, k3, k4;   // the five taps of that row
  output reg [31:0] q;
  wire [31:0] m0, m1, m2, m3, m4;
  {MUL} u0(.{PA}(p0), .{PB}(k0), .{PR}(m0));
  {MUL} u1(.{PA}(p1), .{PB}(k1), .{PR}(m1));
  {MUL} u2(.{PA}(p2), .{PB}(k2), .{PR}(m2));
  {MUL} u3(.{PA}(p3), .{PB}(k3), .{PR}(m3));
  {MUL} u4(.{PA}(p4), .{PB}(k4), .{PR}(m4));
  wire [33:0] row = {{2'b0, m0}} + {{2'b0, m1}} + {{2'b0, m2}}
                  + {{2'b0, m3}} + {{2'b0, m4}};
  always @(posedge clk) begin
    if (rst)        q <= 32'd0;
    else if (start) q <= row[31:0];
    else            q <= q + row[31:0];
  end
endmodule
"""


def wrap_mul(top, ports, params=None, name="app_mul", n=16):
    """Fixed-interface shim so every multiplier looks the same to the PE."""
    i0, i1, o = ports
    pm = ""
    if params:
        pm = "#(" + ", ".join(f".{k}({v})" for k, v in params.items()) + ") "
    return (f"module {name}(A, B, P);\n"
            f"  input [{n-1}:0] A; input [{n-1}:0] B; output [{2*n-1}:0] P;\n"
            f"  {top} {pm}u0(.{i0}(A), .{i1}(B), .{o}(P));\n"
            f"endmodule\n")


def build(app, mul_src, mul_top, ports=("A", "B", "P"), params=None):
    """Verilog for one complete application PE using the given multiplier.

    `mul_src` is the multiplier's own Verilog; `mul_top` its module name.
    """
    shim = wrap_mul(mul_top, ports, params)
    tpl = {"blend": BLEND, "blur": BLUR}[app]
    body = tpl.format(MUL="app_mul", PA="A", PB="B", PR="P")
    return mul_src + "\n" + shim + "\n" + body


TOP = {"blend": "app_blend", "blur": "app_blur"}
