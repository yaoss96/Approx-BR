# Implementation of the synthesized ooc_top with one period per clock.
#   vivado -mode batch -source ooc_impl.tcl -tclargs <dir> <threads> <tag> <final>
# reads <dir>/periods_<tag>.txt (lines: id period), writes
# <dir>/result_<tag>.txt (lines: id period wns) and, for the final run, the
# hierarchical utilization and the timing summary.
lassign $argv dir threads tag final
set_param general.maxThreads $threads
open_checkpoint $dir/post_synth.dcp
# the clocks enter through global buffers spread over the device
set sites [get_sites -filter {SITE_TYPE == BUFGCE}]
set fh [open $dir/periods_$tag.txt r]
set rows {}
foreach ln [split [read $fh] "\n"] {
    if {[llength $ln] == 2} { lappend rows $ln }
}
close $fh
set k 0
foreach r $rows {
    lassign $r id T
    create_clock -period $T -name clk_$id [get_ports clk_$id]
    set_property HD.CLK_SRC [lindex $sites [expr {($k * 7) % [llength $sites]}]] \
        [get_ports clk_$id]
    incr k
}
opt_design
place_design
phys_opt_design
route_design
set out [open $dir/result_$tag.txt w]
foreach r $rows {
    lassign $r id T
    set p [get_timing_paths -setup -group clk_$id -max_paths 1]
    if {[llength $p]} { set wns [get_property SLACK $p] } else { set wns nan }
    set c8 [llength [get_cells -hier -filter "REF_NAME == CARRY8 && NAME =~ dut_$id/*"]]
    puts $out "$id $T $wns $c8"
}
close $out
if {$final} {
    report_utilization -hierarchical -file $dir/util_$tag.rpt
    report_timing_summary -max_paths 1 -file $dir/timing_$tag.rpt
    write_checkpoint -force $dir/routed_$tag.dcp
}
