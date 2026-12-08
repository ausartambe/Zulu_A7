set root [file normalize [file join [file dirname [info script]] ..]]
set project_file [file join $root zulu_linux.xpr]
set firmware_file [file join $root firmware linux_firmware.hex]
source [file join $root scripts linux_sources.tcl]
if {[file exists $project_file]} {
    error "Project already exists: $project_file. Refusing to overwrite it."
}
foreach relative $linux_rtl_sources {
    if {![file isfile [file join $root $relative]]} {
        error "Required RTL not found: $relative"
    }
}
foreach file [list $firmware_file [file join $root constraints zulu_hdi.xdc] \
                   [file join $root constraints zulu_original_ja.xdc] \
                   [file join $root constraints zulu_linux.xdc]] {
    if {![file isfile $file]} { error "Required file not found: $file" }
}
create_project zulu_linux $root -part xc7a35tcpg236-2
foreach relative $linux_rtl_sources { add_files -norecurse [file join $root $relative] }
add_files -norecurse $firmware_file
set_property file_type {Memory File} [get_files $firmware_file]
add_files -fileset constrs_1 -norecurse [list \
    [file join $root constraints zulu_hdi.xdc] [file join $root constraints zulu_original_ja.xdc] \
    [file join $root constraints zulu_linux.xdc]]
set_property top zulu_a7_linux_top [get_filesets sources_1]
set_property generic [list FIRMWARE_HEX=$firmware_file] [get_filesets sources_1]
update_compile_order -fileset sources_1
close_project
puts "Created $project_file"
