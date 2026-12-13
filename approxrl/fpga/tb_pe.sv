// Testbench of pe_top: random operand streams with random gaps and random
// back-pressure, groups of 1, 2 and 25 products, three designs.  The expected
// outputs use the same multiplier modules, instantiated combinationally, so
// the bench checks the stream, accumulation and normalization logic; the
// multipliers themselves are checked on the board against the simulation of
// the paper.  Needs mult_array.v and designs.v from rtl.py (three designs,
// whose multiplier modules are passed as REF0..REF2).
`timescale 1ns / 1ps
module tb;
    reg clk = 0, rstn = 0;
    always #2.5 clk = ~clk;

    reg  [31:0] s_tdata = 0;
    reg         s_tvalid = 0, s_tlast = 0;
    wire        s_tready;
    wire [63:0] m_tdata;
    wire        m_tvalid, m_tlast;
    reg         m_tready = 0;
    reg  [31:0] cfg0 = 0, cfg1 = 1;

    pe_top dut (.clk(clk), .rstn(rstn),
                .s_axis_tdata(s_tdata), .s_axis_tvalid(s_tvalid),
                .s_axis_tready(s_tready), .s_axis_tlast(s_tlast),
                .m_axis_tdata(m_tdata), .m_axis_tvalid(m_tvalid),
                .m_axis_tready(m_tready), .m_axis_tlast(m_tlast),
                .cfg0(cfg0), .cfg1(cfg1));

    wire [31:0] rp [0:2];
    `REF0 r0 (.A(s_tdata[15:0]), .B(s_tdata[31:16]), .P(rp[0]));
    `REF1 r1 (.A(s_tdata[15:0]), .B(s_tdata[31:16]), .P(rp[1]));
    `REF2 r2 (.A(s_tdata[15:0]), .B(s_tdata[31:16]), .P(rp[2]));

    // the tests: design, group size, divisor, groups
    int T_SEL[12] = '{0, 0, 0, 0, 1, 1, 1, 1, 2, 2, 2, 2};
    int T_N[12]   = '{1, 2, 25, 25, 1, 2, 25, 25, 1, 2, 25, 25};
    int T_D[12]   = '{1, 16842495, 16776960, 1000, 1, 16842495, 16776960,
                      1000, 1, 16842495, 16776960, 1000};
    int T_G[12]   = '{300, 200, 60, 40, 300, 200, 60, 40, 300, 200, 60, 40};

    longint unsigned exp_s[$], acc = 0, q, e;
    bit exp_l[$];
    int t = 0, sent = 0, got = 0, cnt = 0, errors = 0, outs = 0, sel;
    bit running = 0;

    // everything is sampled at the rising edge with the values before it,
    // and driven with nonblocking assignments
    always @(posedge clk) if (running) begin
        sel = T_SEL[t];
        if (s_tvalid && s_tready) begin
            acc += rp[sel];
            cnt++;
            sent++;
            if (cnt == T_N[t]) begin
                exp_s.push_back(acc);
                exp_l.push_back(s_tlast);
                acc = 0;
                cnt = 0;
            end
        end
        if (m_tvalid && m_tready) begin
            e = exp_s[0];
            q = e / T_D[t];
            if (q > 255) q = 255;
            if (m_tdata[39:0] !== e[39:0] || m_tdata[63:56] !== q[7:0]
                || m_tdata[55:40] !== 16'd0 || m_tlast !== exp_l[0]) begin
                errors++;
                if (errors < 10)
                    $display("MISMATCH test %0d: %h last %0d, want sum %0d q %0d last %0d",
                             t, m_tdata, m_tlast, e, q, exp_l[0]);
            end
            void'(exp_s.pop_front());
            void'(exp_l.pop_front());
            got++;
            outs++;
        end
        // next input word, once the one on the bus (if any) has been taken;
        // `sent` already counts a word taken at this edge
        if (!s_tvalid || s_tready) begin
            if (sent < T_N[t] * T_G[t] && $urandom % 4 != 0) begin
                s_tdata[15:0]  <= ($urandom % 8 == 0) ? 16'hffff : $urandom;
                s_tdata[31:16] <= ($urandom % 8 == 0) ? 16'hffff : $urandom;
                s_tvalid <= 1;
                s_tlast  <= (sent == T_N[t] * T_G[t] - 1);
            end else
                s_tvalid <= 0;
        end
        m_tready <= ($urandom % 3 != 0);
        if (got == T_G[t]) begin            // next test, after a pause
            running = 0;
        end
    end

    initial begin
        repeat (5) @(posedge clk);
        rstn = 1;
        for (t = 0; t < 12; t++) begin
            cfg0 = {16'd0, T_N[t][7:0], T_SEL[t][7:0]};
            cfg1 = T_D[t];
            sent = 0; got = 0; cnt = 0; acc = 0;
            repeat (3) @(posedge clk);
            running = 1;
            wait (!running);
            @(posedge clk);
            s_tvalid = 0;
            m_tready = 0;
        end
        $display("DONE outputs=%0d errors=%0d", outs, errors);
        $finish;
    end
endmodule
