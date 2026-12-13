// Processing element of the board design: multiply-accumulate with the
// multiplier under test, then normalize and clip to 8 bits.
//
// s_axis: one operand pair per word, {b[15:0], a[15:0]}.
// m_axis: one word per output, {q[7:0], 16'b0, sum[39:0]}: the sum of the
//         products of `n` consecutive pairs (a group; TLAST also ends one) and
//         q = min(255, floor(sum / d)).
// cfg0:   [7:0] design (mult_array), [15:8] n.   cfg1: d (d > 0).
//
// All stages advance together while the output register is empty or read,
// so a stalled output stream stops the pipeline and the input stream.
module pe_top (
    (* X_INTERFACE_INFO = "xilinx.com:signal:clock:1.0 clk CLK" *)
    (* X_INTERFACE_PARAMETER = "ASSOCIATED_BUSIF s_axis:m_axis, ASSOCIATED_RESET rstn" *)
    input  wire        clk,
    (* X_INTERFACE_INFO = "xilinx.com:signal:reset:1.0 rstn RST" *)
    (* X_INTERFACE_PARAMETER = "POLARITY ACTIVE_LOW" *)
    input  wire        rstn,
    input  wire [31:0] s_axis_tdata,
    input  wire        s_axis_tvalid,
    output wire        s_axis_tready,
    input  wire        s_axis_tlast,
    output wire [63:0] m_axis_tdata,
    output wire        m_axis_tvalid,
    input  wire        m_axis_tready,
    output wire        m_axis_tlast,
    input  wire [31:0] cfg0,
    input  wire [31:0] cfg1
);
    localparam ND = 9;                  // division stages (saturation + 8 bits)

    reg         vo;                     // output register valid
    wire        en = !vo || m_axis_tready;
    assign s_axis_tready = en && rstn;

    // stage 0: operands
    reg  [15:0] a0, b0;
    reg         v0, l0;
    always @(posedge clk) begin
        if (!rstn) v0 <= 1'b0;
        else if (en) begin
            v0 <= s_axis_tvalid;
            a0 <= s_axis_tdata[15:0];
            b0 <= s_axis_tdata[31:16];
            l0 <= s_axis_tlast;
        end
    end

    // stages 1-3: per-design operand registers, product registers, selection
    wire [31:0] p3;
    mult_array u_arr (.clk(clk), .en(en), .sel(cfg0[7:0]), .a(a0), .b(b0),
                      .p(p3));
    reg  [2:0]  vd, ld;
    always @(posedge clk) begin
        if (!rstn) vd <= 3'b0;
        else if (en) begin
            vd <= {vd[1:0], v0};
            ld <= {ld[1:0], l0};
        end
    end

    // stage 4: accumulate a group of n products
    reg  [39:0] acc, s4;
    reg  [7:0]  cnt;
    reg         v4, l4;
    wire [39:0] acc_next = acc + {8'b0, p3};
    always @(posedge clk) begin
        if (!rstn) begin
            acc <= 40'd0; cnt <= 8'd0; v4 <= 1'b0;
        end else if (en) begin
            v4 <= 1'b0;
            if (vd[2]) begin
                if (cnt + 8'd1 >= cfg0[15:8] || ld[2]) begin
                    s4 <= acc_next; l4 <= ld[2]; v4 <= 1'b1;
                    acc <= 40'd0; cnt <= 8'd0;
                end else begin
                    acc <= acc_next; cnt <= cnt + 8'd1;
                end
            end
        end
    end

    // stages 5-13: q = min(255, floor(sum / d)), restoring division
    reg  [39:0] s  [0:ND-1];            // the sum, passed along
    reg  [39:0] r  [0:ND-1];            // remainder
    reg  [7:0]  q  [0:ND-1];
    reg         sat[0:ND-1], v[0:ND-1], l[0:ND-1];
    wire [39:0] d = {8'b0, cfg1};
    integer k;
    always @(posedge clk) begin
        if (!rstn) begin
            for (k = 0; k < ND; k = k + 1) v[k] <= 1'b0;
        end else if (en) begin
            s[0] <= s4; r[0] <= s4; q[0] <= 8'd0; v[0] <= v4; l[0] <= l4;
            sat[0] <= s4 >= (d << 8);
            for (k = 1; k < ND; k = k + 1) begin
                s[k] <= s[k-1]; v[k] <= v[k-1]; l[k] <= l[k-1];
                sat[k] <= sat[k-1];
                if (r[k-1] >= (d << (ND - 1 - k))) begin
                    r[k] <= r[k-1] - (d << (ND - 1 - k));
                    q[k] <= q[k-1] | (8'd1 << (ND - 1 - k));
                end else begin
                    r[k] <= r[k-1];
                    q[k] <= q[k-1];
                end
            end
        end
    end

    // output register
    reg [63:0] dout;
    reg        lo;
    always @(posedge clk) begin
        if (!rstn) vo <= 1'b0;
        else if (en) begin
            vo   <= v[ND-1];
            lo   <= l[ND-1];
            dout <= {sat[ND-1] ? 8'hff : q[ND-1], 16'h0000, s[ND-1]};
        end
    end
    assign m_axis_tdata  = dout;
    assign m_axis_tvalid = vo;
    assign m_axis_tlast  = lo;
endmodule
