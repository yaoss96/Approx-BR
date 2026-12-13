# Out-of-context synthesis of ooc_top (rtl.py): every multiplier between
# registers on a clock of its own.
#   vivado -mode batch -source ooc_synth.tcl -tclargs <dir> <threads> <part>
lassign $argv dir threads part
set_param general.maxThreads $threads
read_verilog [list $dir/designs.v $dir/ooc_top.v]
read_xdc -mode out_of_context $dir/synth.xdc
synth_design -top ooc_top -part $part -mode out_of_context
write_checkpoint -force $dir/post_synth.dcp
report_utilization -hierarchical -file $dir/util_synth.rpt
