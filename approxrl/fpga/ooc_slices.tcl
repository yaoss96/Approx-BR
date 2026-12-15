# Slices of every blur engine of a routed batch of run_blur_ooc.py (on
# UltraScale+, a CLB is one slice).
#   vivado -mode batch -source ooc_slices.tcl -tclargs <routed dcp> <out>
# writes <out>, lines: id CLB CLBL CLBM sites, the CLBs of Vivado's
# utilization report of the engine and the number of slice sites that hold
# a cell of it.
lassign $argv dcp out
open_checkpoint $dcp
set fh [open $out w]
foreach c [lsort [get_cells -filter {NAME =~ dut_*}]] {
    set id [string range $c 4 end]
    set rpt [report_utilization -cells $c -return_string]
    set n {}
    foreach t {CLB CLBL CLBM} {
        if {![regexp -line "^\\|\\s*$t\\s*\\|\\s*(\\d+)\\s*\\|" $rpt -> v]} {
            error "no $t in the utilization of $c"
        }
        lappend n $v
    }
    set leaves [get_cells -hier -filter "IS_PRIMITIVE && NAME =~ $c/*"]
    set sites [filter [get_sites -of_objects $leaves] {SITE_TYPE =~ SLICE*}]
    puts $fh "$id [join $n] [llength [lsort -unique $sites]]"
}
close $fh
