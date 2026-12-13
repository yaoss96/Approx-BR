# The minimum period of a global clock buffer (BUFGCE) of the XCZU7EV-2: the
# out-of-context runs of run_ooc.py do not contain the buffer that drives
# their clocks, so their Fmax is capped at this limit.
#   vivado -mode batch -source bufg_limit.tcl      (writes bufg_limit.rpt;
#   the BUFGCE/I "Min Period" line, 1.290 ns in Vivado 2024.2)
set fh [open t.v w]
puts $fh "module t(input clk_in, input d, output reg q);"
puts $fh "  always @(posedge clk_in) q <= d;"
puts $fh "endmodule"
close $fh
read_verilog t.v
synth_design -top t -part xczu7ev-ffvc1156-2-e
create_clock -period 1.000 [get_ports clk_in]
place_design
route_design
report_pulse_width -file bufg_limit.rpt
