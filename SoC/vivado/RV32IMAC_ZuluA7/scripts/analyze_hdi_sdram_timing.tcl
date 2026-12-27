if {$argc != 2} {
    error "Usage: analyze_hdi_sdram_timing.tcl <routed.dcp> <new-output-directory>"
}
set root [file normalize [file join [file dirname [info script]] ..]]
set checkpoint [file normalize [lindex $argv 0]]
set output [file normalize [lindex $argv 1]]
if {![file isfile $checkpoint]} { error "Checkpoint not found: $checkpoint" }
if {[file exists $output]} { error "Refusing to overwrite: $output" }
file mkdir $output

open_checkpoint $checkpoint
source [file join $root constraints zulu_hdi_sdram_exploratory.xdc]
if {[llength $sdram_clk_source] != 1 || [llength $sdram_clk_port] != 1 ||
    [llength $sdram_inputs] != 16 || [llength $sdram_outputs] != 38} {
    error "Unexpected SDRAM clock or port counts; constraints not applied"
}
report_clocks -file [file join $output clocks.rpt]
report_timing_summary -report_unconstrained -file [file join $output timing_summary.rpt]
check_timing -verbose -file [file join $output check_timing.rpt]
foreach kind {max min} {
    report_timing -from $sdram_inputs -delay_type $kind -nworst 2 -max_paths 64 \
        -file [file join $output read_${kind}.rpt]
    report_timing -to $sdram_outputs -delay_type $kind -nworst 2 -max_paths 152 \
        -file [file join $output output_${kind}.rpt]
}

set coverage [open [file join $output coverage.csv] w]
puts $coverage "direction,port,max_slack_ns,min_slack_ns"
foreach direction {read output} {
    if {$direction eq "read"} { set ports $sdram_inputs } else { set ports $sdram_outputs }
    foreach port $ports {
        set slacks {}
        foreach kind {max min} {
            if {$direction eq "read"} {
                set path [get_timing_paths -quiet -from $port -delay_type $kind -max_paths 1]
            } else {
                set path [get_timing_paths -quiet -to $port -delay_type $kind -max_paths 1]
            }
            if {[llength $path] != 1} {
                close $coverage
                error "Missing $kind timing path for $direction $port"
            }
            lappend slacks [get_property SLACK $path]
        }
        puts $coverage "$direction,[get_property NAME $port],[lindex $slacks 0],[lindex $slacks 1]"
    }
}
close $coverage
# Sensitivity only: remove the 1 ns unvalidated reserve, retaining 0..0.5 ns
# board delays. This is not a hardware-release timing scenario.
set_output_delay -clock sdram_forwarded -max 2.0 $sdram_outputs
report_timing -to $sdram_outputs -delay_type max -nworst 2 -max_paths 152 \
    -file [file join $output output_max_without_reserve.rpt]
puts "Exploratory timing analysis only; no project or bitstream was modified."
close_design
exit
