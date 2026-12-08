set root [file normalize [file join [file dirname [info script]] ..]]
set project_name zulu_linux_rev4
set project_file [file join $root ${project_name}.xpr]
set firmware_file [file join $root firmware linux_firmware.hex]
source [file join $root scripts linux_sources.tcl]
lappend linux_rtl_sources rtl/zulu_a7_linux_rev4_top.sv

foreach suffix {.xpr .cache .gen .hw .ip_user_files .runs .sim .srcs} {
    set path [file join $root ${project_name}${suffix}]
    if {[file exists $path]} { error "Refusing to overwrite existing project file or directory: $path" }
}
foreach relative $linux_rtl_sources {
    if {![file isfile [file join $root $relative]]} { error "Required RTL not found: $relative" }
}
set constraints [list \
    [file join $root constraints zulu_hdi.xdc] \
    [file join $root constraints zulu_linux.xdc]]
foreach file [concat [list $firmware_file] $constraints] {
    if {![file isfile $file]} { error "Required file not found: $file" }
}

create_project $project_name $root -part xc7a35tcpg236-2
foreach relative $linux_rtl_sources { add_files -norecurse [file join $root $relative] }
add_files -norecurse $firmware_file
set_property file_type {Memory File} [get_files $firmware_file]
add_files -fileset constrs_1 -norecurse $constraints
set_property top zulu_a7_linux_rev4_top [get_filesets sources_1]
set_property generic [list FIRMWARE_HEX=$firmware_file] [get_filesets sources_1]
update_compile_order -fileset sources_1
close_project
puts "Created $project_file"
