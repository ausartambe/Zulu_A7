set root [file normalize [file join [file dirname [info script]] ..]]
cd $root
file mkdir build
if {[file exists build/zulu_a7.bit]} {
    file delete build/zulu_a7.bit
}
if {![file exists firmware/firmware.hex]} {
    error "Build firmware/firmware.hex before running Vivado"
}

read_verilog -sv [list \
    rtl/rv32imac_pkg.sv rtl/rv32c_decoder.sv rtl/rv32_muldiv.sv \
    rtl/sv32_mmu.sv rtl/rv32imac_core.sv rtl/rv32imac_wb.sv \
    rtl/zulu_spi.sv rtl/zulu_uart_tx.sv rtl/zulu_soc.sv rtl/zulu_a7_top.sv]
read_xdc constraints/zulu_hdi.xdc
read_xdc constraints/zulu_original_ja.xdc
synth_design -top zulu_a7_top -part xc7a35tcpg236-2
opt_design
place_design
route_design
report_utilization -file build/utilization.rpt
report_timing_summary -file build/timing_summary.rpt
report_drc -file build/drc.rpt
write_checkpoint -force build/zulu_a7_routed.dcp
foreach kind {max min} {
    set paths [get_timing_paths -delay_type $kind -max_paths 1]
    if {[llength $paths] == 0} {
        error "No $kind timing path found"
    }
    if {[get_property SLACK [lindex $paths 0]] < 0} {
        error "$kind timing failed; see build/timing_summary.rpt"
    }
}
write_bitstream -force build/zulu_a7.bit
