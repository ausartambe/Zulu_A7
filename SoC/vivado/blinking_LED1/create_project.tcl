set project_dir [file normalize [file dirname [info script]]]
set project_file [file join $project_dir blinking_LED1.xpr]
set source_file [file join $project_dir blinking_led1.sv]
set constraint_file [file join $project_dir blinking_led1.xdc]
set testbench_file [file join $project_dir blinking_led1_tb.sv]

if {[file exists $project_file]} {
    error "Project already exists: $project_file. Refusing to overwrite it."
}
foreach file [list $source_file $constraint_file $testbench_file] {
    if {![file isfile $file]} {
        error "Required file not found: $file"
    }
}

create_project blinking_LED1 $project_dir -part xc7a35tcpg236-2
add_files -norecurse $source_file
add_files -fileset constrs_1 -norecurse $constraint_file
add_files -fileset sim_1 -norecurse $testbench_file
set_property top blinking_led1 [get_filesets sources_1]
set_property top blinking_led1_tb [get_filesets sim_1]
update_compile_order -fileset sources_1
update_compile_order -fileset sim_1

launch_runs impl_1 -to_step write_bitstream -jobs 2
wait_on_run impl_1
set status [get_property STATUS [get_runs impl_1]]
if {![string match "write_bitstream Complete*" $status]} {
    error "Implementation did not complete successfully: $status"
}
open_run impl_1
foreach kind {max min} {
    set paths [get_timing_paths -delay_type $kind -max_paths 1]
    if {[llength $paths] == 0} {
        error "No $kind timing path found"
    }
    if {[get_property SLACK [lindex $paths 0]] < 0} {
        error "$kind timing failed; inspect the implementation timing report"
    }
}
close_project
puts "Created and built $project_file"
