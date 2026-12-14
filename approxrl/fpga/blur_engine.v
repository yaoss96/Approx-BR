// 5x5 blur engine of the application study: the whole kernel of
// apps.smooth16 in hardware, every product through the multiplier under test.
// rtl.py instantiates this template once per design, replacing @@NAME@@ and
// @@MULT@@ (the design's multiplier module, ports A, B, P).
//
// in:   the padded image (reflection, 2 pixels per side), row-major, WP pixels
//       per row, one 8-bit pixel per beat; TLAST on its last pixel.
// out:  one beat per output pixel, row-major: sum of the 25 products and
//       q = min(255, floor(sum / D)); TLAST on the last one.
// coef: 25 coefficients shifted in, tap (dy, dx) = 5 dy + dx first.
//
// The datapath never stalls: an output FIFO takes its results, and the input
// is accepted only while the FIFO can hold everything still in flight.
module @@NAME@@ #(
    parameter integer WP = 516,
    parameter [39:0] D = 40'd16776960
) (
    input  wire        clk,
    input  wire        rstn,
    input  wire [7:0]  in_pix,
    input  wire        in_valid,
    input  wire        in_last,
    output wire        in_ready,
    input  wire        coef_we,
    input  wire [15:0] coef_in,
    output wire [7:0]  out_q,
    output wire [39:0] out_sum,
    output wire        out_valid,
    output wire        out_last,
    input  wire        out_ready
);
    localparam integer DEPTH = 64;      // output FIFO
    localparam integer LAT = 24;        // > stages from input to FIFO write
    integer k, t;

    // coefficients
    reg [15:0] coef [0:24];
    always @(posedge clk) if (coef_we) begin
        for (k = 0; k < 24; k = k + 1) coef[k] <= coef[k+1];
        coef[24] <= coef_in;
    end

    // S0: input, position in the padded image
    reg  [6:0]  fcnt;                   // FIFO occupancy
    assign in_ready = rstn && (fcnt < DEPTH - LAT);
    reg  [7:0]  p0;
    reg  [9:0]  a0, col, row;
    reg         v0, l0, ok0;
    always @(posedge clk) begin
        if (!rstn) begin
            v0 <= 1'b0; col <= 10'd0; row <= 10'd0;
        end else begin
            v0 <= in_valid && in_ready;
            if (in_valid && in_ready) begin
                p0 <= in_pix; l0 <= in_last; a0 <= col;
                ok0 <= (row >= 10'd4) && (col >= 10'd4);
                if (in_last) begin
                    col <= 10'd0; row <= 10'd0;
                end else if (col == WP - 1) begin
                    col <= 10'd0; row <= row + 10'd1;
                end else
                    col <= col + 10'd1;
            end
        end
    end

    // S1: line buffer read; word at column c = rows r-4 .. r-1 (bytes 3 .. 0)
    // (a pixel's read and the write of the previous one never share an
    // address; after a gap the stale read is never used)
    (* ram_style = "block" *) reg [31:0] lb [0:WP-1];
    reg  [31:0] rd;
    reg  [7:0]  p1;
    reg  [9:0]  a1;
    reg         v1, l1, ok1;
    always @(posedge clk) begin
        if (v1) lb[a1] <= {rd[23:0], p1};
        rd <= lb[a0];
    end
    always @(posedge clk) begin
        p1 <= p0; a1 <= a0; l1 <= l0; ok1 <= ok0;
        v1 <= rstn && v0;
    end

    // S2: shift the 5x5 window (the line buffer takes the column above)
    reg  [7:0]  w [0:4][0:4];           // w[dy][dx]: row r-4+dy, column c-4+dx
    reg         v2, l2;
    always @(posedge clk) begin
        if (v1) begin
            for (k = 0; k < 5; k = k + 1)
                for (t = 0; t < 4; t = t + 1) w[k][t] <= w[k][t+1];
            w[0][4] <= rd[31:24]; w[1][4] <= rd[23:16];
            w[2][4] <= rd[15:8];  w[3][4] <= rd[7:0];
            w[4][4] <= p1;
        end
        v2 <= rstn && v1 && ok1;
        l2 <= l1;
    end

    // S3: multiplier operands (16-bit pixel = 257 x 8-bit pixel); S4: products
    reg  [15:0] a [0:24];
    reg         v3, l3, v4, l4;
    wire [31:0] pw [0:24];
    reg  [31:0] pr [0:24];
    always @(posedge clk) begin
        for (k = 0; k < 25; k = k + 1) a[k] <= {w[k/5][k%5], w[k/5][k%5]};
        v3 <= rstn && v2; l3 <= l2;
        for (k = 0; k < 25; k = k + 1) pr[k] <= pw[k];
        v4 <= rstn && v3; l4 <= l3;
    end
    genvar g;
    generate
        for (g = 0; g < 25; g = g + 1) begin : m
            @@MULT@@ u (.A(a[g]), .B(coef[g]), .P(pw[g]));
        end
    endgenerate

    // S5 .. S9: adder tree, 25 -> 13 -> 7 -> 4 -> 2 -> 1
    reg  [39:0] s1 [0:12], s2 [0:6], s3 [0:3], s4 [0:1], s5;
    reg  [4:0]  vs, ls;
    always @(posedge clk) begin
        for (k = 0; k < 12; k = k + 1) s1[k] <= pr[2*k] + pr[2*k+1];
        s1[12] <= pr[24];
        for (k = 0; k < 6; k = k + 1) s2[k] <= s1[2*k] + s1[2*k+1];
        s2[6] <= s1[12];
        for (k = 0; k < 3; k = k + 1) s3[k] <= s2[2*k] + s2[2*k+1];
        s3[3] <= s2[6];
        for (k = 0; k < 2; k = k + 1) s4[k] <= s3[2*k] + s3[2*k+1];
        s5 <= s4[0] + s4[1];
        vs <= rstn ? {vs[3:0], v4} : 5'd0;
        ls <= {ls[3:0], l4};
    end

    // S10 .. S18: q = min(255, floor(sum / D)), restoring division
    localparam integer ND = 9;
    reg  [39:0] ds [0:ND-1], dr [0:ND-1];
    reg  [7:0]  dq [0:ND-1];
    reg         dsat [0:ND-1], dv [0:ND-1], dl [0:ND-1];
    always @(posedge clk) begin
        ds[0] <= s5; dr[0] <= s5; dq[0] <= 8'd0; dsat[0] <= s5 >= (D << 8);
        dv[0] <= rstn && vs[4]; dl[0] <= ls[4];
        for (k = 1; k < ND; k = k + 1) begin
            ds[k] <= ds[k-1]; dsat[k] <= dsat[k-1];
            dv[k] <= rstn && dv[k-1]; dl[k] <= dl[k-1];
            if (dr[k-1] >= (D << (ND - 1 - k))) begin
                dr[k] <= dr[k-1] - (D << (ND - 1 - k));
                dq[k] <= dq[k-1] | (8'd1 << (ND - 1 - k));
            end else begin
                dr[k] <= dr[k-1];
                dq[k] <= dq[k-1];
            end
        end
    end

    // output FIFO (first word falls through)
    reg  [48:0] fm [0:DEPTH-1];
    reg  [5:0]  wp, rp;
    wire        push = dv[ND-1];
    wire        pop = out_valid && out_ready;
    always @(posedge clk) begin
        if (push)
            fm[wp] <= {dl[ND-1], dsat[ND-1] ? 8'hff : dq[ND-1], ds[ND-1]};
        if (!rstn) begin
            wp <= 6'd0; rp <= 6'd0; fcnt <= 7'd0;
        end else begin
            if (push) wp <= wp + 6'd1;
            if (pop) rp <= rp + 6'd1;
            fcnt <= fcnt + {6'd0, push} - {6'd0, pop};
        end
    end
    assign out_valid = (fcnt != 7'd0);
    assign {out_last, out_q, out_sum} = fm[rp];
endmodule
