set root [file normalize [file join [file dirname [info script]] ..]]
if {$argc == 0} {
    set output [file join $root build linux_icache_hw]
    set project [file join $output zulu_linux_icache.xpr]
    set bitstream [file join $output zulu_linux_icache_experimental.bit]
} elseif {$argc == 1 && [lindex $argv 0] eq "sparse"} {
    set output [file join $root build linux_sparse_sd vivado]
    set project [file join $output zulu_linux_icache_sparse.xpr]
    set bitstream [file join $output zulu_linux_icache_sparse_experimental.bit]
} elseif {$argc == 1 && [lindex $argv 0] eq "sdram"} {
    set output [file join $root build linux_sdram_io]
    set project [file join $output zulu_linux_sdram_io.xpr]
    set bitstream [file join $output zulu_linux_sdram_io_dcache_experimental.bit]
} elseif {$argc == 1 && [lindex $argv 0] eq "sdram1"} {
    set output [file join $root build linux_sdram_io_grade1]
    set project [file join $output zulu_linux_sdram_io_grade1.xpr]
    set bitstream [file join $output zulu_linux_sdram_io_grade1_dcache_experimental.bit]
} elseif {$argc == 1 && [lindex $argv 0] eq "sdram_fast"} {
    set output [file join $root build linux_sdram_io_fast]
    set project [file join $output zulu_linux_sdram_io_fast.xpr]
    set bitstream [file join $output zulu_linux_sdram_io_fast_dcache_experimental.bit]
} else {
    error "Usage: build_linux_icache_project.tcl ?sparse|sdram|sdram1|sdram_fast?"
}
if {![file isfile $project]} { error "Project not found: $project" }
if {[file exists $bitstream]} { error "Refusing to overwrite $bitstream" }
set report_output $output
set dcache_build [expr {$argc == 1 && [lindex $argv 0] in {sdram sdram1 sdram_fast}}]
set synth_run synth_1
set impl_run impl_1
if {$dcache_build} {
    set synth_run dcache_synth
    set impl_run dcache_impl
    set report_output [file join $output "dcache_reports_[clock format [clock seconds] -format %Y%m%d_%H%M%S]"]
    if {[file exists $report_output]} { error "Refusing to overwrite $report_output" }
}
open_project $project
if {$dcache_build && [lsearch -exact [get_property GENERIC [get_filesets sources_1]] ENABLE_DCACHE=1] < 0} {
    error "Data cache is not enabled in $project"
}
if {[llength [get_runs -quiet $synth_run]] != 1 || [llength [get_runs -quiet $impl_run]] != 1} {
    error "Required synthesis or implementation run is missing"
}
if {$dcache_build} { file mkdir $report_output }
launch_runs $synth_run -jobs 2
wait_on_run $synth_run
set status [get_property STATUS [get_runs $synth_run]]
if {![string match "*Complete*" $status]} { error "Synthesis failed: $status" }
launch_runs $impl_run -to_step route_design -jobs 2
wait_on_run $impl_run
set status [get_property STATUS [get_runs $impl_run]]
if {![string match "*Complete*" $status]} { error "Implementation failed: $status" }
open_run $impl_run
if {$dcache_build && [llength [get_cells -hierarchical -filter {NAME =~ *with_dcache*}]] == 0} {
    error "Implemented design lacks the data cache. Reset the project runs and rebuild before generating a bitstream."
}
report_utilization -file [file join $report_output utilization.rpt]
report_timing_summary -report_unconstrained -file [file join $report_output timing_summary.rpt]
report_drc -file [file join $report_output drc.rpt]
if {$dcache_build} {
    set sdram_inputs [get_ports {sdram_dq[*]}]
    set sdram_outputs [get_ports {sdram_addr[*] sdram_ba[*] sdram_dq[*] \
        sdram_cke sdram_cs_n sdram_ras_n sdram_cas_n sdram_we_n sdram_dqm[*]}]
    if {[llength $sdram_inputs] != 16 || [llength $sdram_outputs] != 38} {
        error "Unexpected SDRAM port counts"
    }
    set coverage [open [file join $report_output sdram_timing_coverage.csv] w]
    puts $coverage "direction,port,max_slack_ns,min_slack_ns"
    set violations {}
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
                set slack [get_property SLACK $path]
                lappend slacks $slack
                if {$slack < 0} {
                    lappend violations "$direction $port $kind: $slack ns"
                }
            }
            puts $coverage "$direction,[get_property NAME $port],[lindex $slacks 0],[lindex $slacks 1]"
        }
    }
    close $coverage
    foreach kind {max min} {
        report_timing -from $sdram_inputs -delay_type $kind -nworst 2 -max_paths 64 \
            -file [file join $report_output sdram_read_${kind}.rpt]
        report_timing -to $sdram_outputs -delay_type $kind -nworst 2 -max_paths 152 \
            -file [file join $report_output sdram_output_${kind}.rpt]
    }
    set iob_file [open [file join $report_output sdram_register_placement.csv] w]
    puts $iob_file "cell,ref,loc,bel"
    set capture_count 0
    set tristate_count 0
    set output_count 0
    set misplaced {}
    foreach cell [get_cells -hierarchical -regexp \
        {.*sdram/(cke_out|cs_n_out|ras_n_out|cas_n_out|we_n_out|ba_out|dqm_out|addr_out|dq_out|dq_tristate|dq_capture)_reg.*}] {
        set name [get_property NAME $cell]
        set loc [get_property LOC $cell]
        set bel [get_property BEL $cell]
        puts $iob_file "$name,[get_property REF_NAME $cell],$loc,$bel"
        if {[string match "*dq_capture_reg*" $name]} {
            incr capture_count
            if {![string match "ILOGIC_*" $loc] || ![string match "*.IFF" $bel]} {
                lappend misplaced $name
            }
        } elseif {[string match "*dq_tristate_reg*" $name]} {
            incr tristate_count
            if {![string match "OLOGIC_*" $loc] || ![string match "*.TFF" $bel]} {
                lappend misplaced $name
            }
        } else {
            incr output_count
            if {![string match "OLOGIC_*" $loc] || ![string match "*.OUTFF" $bel]} {
                lappend misplaced $name
            }
        }
    }
    close $iob_file
    if {$capture_count != 16 || $tristate_count != 16 || $output_count != 38 ||
        [llength $misplaced] != 0} {
        error "Unexpected SDRAM I/O register placement: capture=$capture_count tristate=$tristate_count output=$output_count misplaced=$misplaced"
    }
    if {[llength $violations] != 0} {
        error "SDRAM timing failed: [join $violations {; }]"
    }
}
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
