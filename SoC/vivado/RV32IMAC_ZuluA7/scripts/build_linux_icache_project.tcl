set root [file normalize [file join [file dirname [info script]] ..]]
set output [file join $root build linux_icache_hw]
set project [file join $output zulu_linux_icache.xpr]
set bitstream [file join $output zulu_linux_icache_experimental.bit]
if {![file isfile $project]} { error "Project not found: $project" }
if {[file exists $bitstream]} { error "Refusing to overwrite $bitstream" }
open_project $project
launch_runs synth_1 -jobs 2
wait_on_run synth_1
set status [get_property STATUS [get_runs synth_1]]
if {![string match "*Complete*" $status]} { error "Synthesis failed: $status" }
launch_runs impl_1 -to_step route_design -jobs 2
wait_on_run impl_1
set status [get_property STATUS [get_runs impl_1]]
if {![string match "*Complete*" $status]} { error "Implementation failed: $status" }
open_run impl_1
report_utilization -file [file join $output utilization.rpt]
report_timing_summary -report_unconstrained -file [file join $output timing_summary.rpt]
report_drc -file [file join $output drc.rpt]
foreach kind {max min} {
    set paths [get_timing_paths -delay_type $kind -max_paths 1]
    if {[llength $paths] == 0} { error "No $kind timing path found" }
    set slack [get_property SLACK [lindex $paths 0]]
    puts "Worst $kind slack: $slack ns"
    if {$slack < 0} { error "$kind timing failed; see timing_summary.rpt" }
}
write_bitstream $bitstream
close_project
puts "Experimental bitstream: $bitstream"
