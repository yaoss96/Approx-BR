# Board design for the ZCU104 (PYNQ): Zynq UltraScale+ PS, an AXI DMA that
# streams operand pairs to pe_top and its outputs back to DDR, and an AXI GPIO
# with the configuration of pe_top (design, group size, divisor).
#   vivado -mode batch -source build_sys.tcl -tclargs <dir> <threads> <MHz>
# <dir> holds designs.v, mult_array.v (rtl.py) and pe_top.v; the bitstream
# and the hardware handoff are copied to <dir>/approx_le.{bit,hwh}.
lassign $argv dir threads freq
# absolute: the project runs change Vivado's working directory
set dir [file normalize $dir]
set_param general.maxThreads $threads
proc latest {name} { return [lindex [lsort [get_ipdefs -all xilinx.com:ip:$name:*]] end] }

create_project -force sys $dir/sys -part xczu7ev-ffvc1156-2-e
set_property board_part [lindex [lsort [get_board_parts *zcu104*]] end] [current_project]
add_files [list $dir/designs.v $dir/mult_array.v $dir/pe_top.v]
set xdc $dir/bitstream.xdc
set fh [open $xdc w]
puts $fh "set_property BITSTREAM.GENERAL.COMPRESS TRUE \[current_design\]"
close $fh
add_files -fileset constrs_1 $xdc
update_compile_order -fileset sources_1

create_bd_design le
set ps [create_bd_cell -type ip -vlnv [latest zynq_ultra_ps_e] ps]
apply_bd_automation -rule xilinx.com:bd_rule:zynq_ultra_ps_e \
    -config {apply_board_preset "1"} $ps
set_property -dict [list \
    CONFIG.PSU__USE__M_AXI_GP0 {1} \
    CONFIG.PSU__USE__M_AXI_GP1 {0} \
    CONFIG.PSU__USE__M_AXI_GP2 {0} \
    CONFIG.PSU__USE__S_AXI_GP2 {1} \
    CONFIG.PSU__FPGA_PL0_ENABLE {1} \
    CONFIG.PSU__CRL_APB__PL0_REF_CTRL__FREQMHZ $freq] $ps

set dma [create_bd_cell -type ip -vlnv [latest axi_dma] dma]
set_property -dict [list \
    CONFIG.c_include_sg {0} \
    CONFIG.c_sg_length_width {26} \
    CONFIG.c_m_axi_mm2s_data_width {128} \
    CONFIG.c_m_axis_mm2s_tdata_width {32} \
    CONFIG.c_m_axi_s2mm_data_width {128} \
    CONFIG.c_s_axis_s2mm_tdata_width {64} \
    CONFIG.c_mm2s_burst_size {64} \
    CONFIG.c_s2mm_burst_size {64}] $dma

set gpio [create_bd_cell -type ip -vlnv [latest axi_gpio] cfg]
set_property -dict [list \
    CONFIG.C_ALL_OUTPUTS {1} CONFIG.C_GPIO_WIDTH {32} \
    CONFIG.C_IS_DUAL {1} CONFIG.C_ALL_OUTPUTS_2 {1} CONFIG.C_GPIO2_WIDTH {32}] $gpio

set pe [create_bd_cell -type module -reference pe_top pe]

set auto {Clk_master {Auto} Clk_slave {Auto} Clk_xbar {Auto} intc_ip {Auto} master_apm {0}}
apply_bd_automation -rule xilinx.com:bd_rule:axi4 \
    -config [concat $auto {Master {/ps/M_AXI_HPM0_FPD} Slave {/dma/S_AXI_LITE}}] \
    [get_bd_intf_pins dma/S_AXI_LITE]
apply_bd_automation -rule xilinx.com:bd_rule:axi4 \
    -config [concat $auto {Master {/ps/M_AXI_HPM0_FPD} Slave {/cfg/S_AXI}}] \
    [get_bd_intf_pins cfg/S_AXI]
apply_bd_automation -rule xilinx.com:bd_rule:axi4 \
    -config [concat $auto {Master {/dma/M_AXI_MM2S} Slave {/ps/S_AXI_HP0_FPD}}] \
    [get_bd_intf_pins ps/S_AXI_HP0_FPD]
apply_bd_automation -rule xilinx.com:bd_rule:axi4 \
    -config [concat $auto {Master {/dma/M_AXI_S2MM} Slave {/ps/S_AXI_HP0_FPD}}] \
    [get_bd_intf_pins dma/M_AXI_S2MM]

connect_bd_intf_net [get_bd_intf_pins dma/M_AXIS_MM2S] [get_bd_intf_pins pe/s_axis]
connect_bd_intf_net [get_bd_intf_pins pe/m_axis] [get_bd_intf_pins dma/S_AXIS_S2MM]
connect_bd_net [get_bd_pins cfg/gpio_io_o] [get_bd_pins pe/cfg0]
connect_bd_net [get_bd_pins cfg/gpio2_io_o] [get_bd_pins pe/cfg1]
connect_bd_net [get_bd_pins ps/pl_clk0] [get_bd_pins pe/clk]
set rst [lindex [get_bd_cells -filter {VLNV =~ *proc_sys_reset*}] 0]
connect_bd_net [get_bd_pins $rst/peripheral_aresetn] [get_bd_pins pe/rstn]
assign_bd_address
validate_bd_design
save_bd_design

set wrapper [make_wrapper -files [get_files le.bd] -top]
add_files -norecurse $wrapper
set_property top le_wrapper [current_fileset]
update_compile_order -fileset sources_1
launch_runs impl_1 -to_step write_bitstream -jobs $threads
wait_on_run impl_1
if {[get_property PROGRESS [get_runs impl_1]] != "100%"} {
    error "implementation failed"
}
open_run impl_1
report_timing_summary -max_paths 3 -file $dir/sys_timing.rpt
report_utilization -file $dir/sys_util.rpt
report_utilization -hierarchical -hierarchical_depth 4 -file $dir/sys_util_hier.rpt
file copy -force [glob $dir/sys/sys.runs/impl_1/*.bit] $dir/approx_le.bit
file copy -force [glob $dir/sys/sys.gen/sources_1/bd/le/hw_handoff/le.hwh] $dir/approx_le.hwh
