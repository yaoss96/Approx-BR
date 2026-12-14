// Testbench of a blur engine (sim_blur.py): two small padded images, with
// random input gaps and random output back-pressure; every output is written
// to out.txt ("sum q last") and checked against the design's and-inverter
// graph by sim_blur.py.  @@ENGINE@@, @@WP@@, @@NPIX@@ are filled in.
`timescale 1ns / 1ps
module tb;
    reg clk = 0, rstn = 0;
    always #2.5 clk = ~clk;

    reg  [7:0]  pix [0:2*@@NPIX@@-1];
    reg  [15:0] cf [0:24];
    initial begin
        $readmemh("img.hex", pix);
        $readmemh("coef.hex", cf);
    end

    reg  [7:0]  in_pix = 0;
    reg         in_valid = 0, in_last = 0, cwe = 0, out_ready = 0;
    reg  [15:0] cin = 0;
    wire        in_ready, out_valid, out_last;
    wire [7:0]  out_q;
    wire [39:0] out_sum;

    @@ENGINE@@ #(.WP(@@WP@@)) dut (.clk(clk), .rstn(rstn), .in_pix(in_pix),
        .in_valid(in_valid), .in_last(in_last), .in_ready(in_ready),
        .coef_we(cwe), .coef_in(cin), .out_q(out_q), .out_sum(out_sum),
        .out_valid(out_valid), .out_last(out_last), .out_ready(out_ready));

    integer fo, sent = 0, got = 0, nout;
    reg go = 0;
    initial begin
        fo = $fopen("out.txt", "w");
        repeat (4) @(posedge clk);
        rstn <= 1;
        for (int k = 0; k < 25; k++) begin
            @(posedge clk);
            cwe <= 1; cin <= cf[k];
        end
        @(posedge clk);
        cwe <= 0;
        @(posedge clk);
        go <= 1;
    end

    // everything sampled at the rising edge, driven with nonblocking
    // assignments; two images, one after the other (TLAST on the end of each)
    always @(posedge clk) if (go && sent <= 2 * @@NPIX@@) begin
        if (in_valid && in_ready) sent = sent + 1;
        if (!in_valid || in_ready) begin
            if (sent < 2 * @@NPIX@@ && $urandom % 4 != 0) begin
                in_pix   <= pix[sent];
                in_valid <= 1;
                in_last  <= (sent % @@NPIX@@ == @@NPIX@@ - 1);
            end else
                in_valid <= 0;
        end
        if (out_valid && out_ready) begin
            $fwrite(fo, "%0d %0d %0d\n", out_sum, out_q, out_last);
            got = got + 1;
        end
        out_ready <= ($urandom % 3 != 0);
    end

    initial begin
        nout = @@NOUT@@;
        wait (got == nout);
        repeat (5) @(posedge clk);
        $fclose(fo);
        $display("DONE outputs=%0d", got);
        $finish;
    end
    initial begin
        #5000000;
        $display("TIMEOUT outputs=%0d", got);
        $fclose(fo);
        $finish;
    end
endmodule
