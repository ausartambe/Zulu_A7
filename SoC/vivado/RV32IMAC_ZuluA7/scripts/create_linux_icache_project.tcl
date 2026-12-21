set root [file normalize [file join [file dirname [info script]] ..]]
set output [file join $root build linux_icache_hw]
set firmware [file join $root firmware linux_fast_firmware.hex]
source [file join $root scripts linux_sources.tcl]

if {[file exists $output]} {
    error "Output already exists: $output. Refusing to overwrite it."
}
foreach relative [concat $linux_rtl_sources [list rtl/zulu_icache.sv]] {
    if {![file isfile [file join $root $relative]]} {
        error "Required RTL not found: $relative"
    }
}
foreach file [list $firmware [file join $root constraints zulu_hdi.xdc] \
                   [file join $root constraints zulu_original_ja.xdc] \
                   [file join $root constraints zulu_linux.xdc]] {
    if {![file isfile $file]} { error "Required file not found: $file" }
}

file mkdir $output
create_project zulu_linux_icache $output -part xc7a35tcpg236-2
foreach relative [concat $linux_rtl_sources [list rtl/zulu_icache.sv]] {
    add_files -norecurse [file join $root $relative]
}
add_files -norecurse $firmware
set_property file_type {Memory File} [get_files $firmware]
add_files -fileset constrs_1 -norecurse [list \
    [file join $root constraints zulu_hdi.xdc] \
    [file join $root constraints zulu_original_ja.xdc] \
    [file join $root constraints zulu_linux.xdc]]
set_property top zulu_a7_linux_top [get_filesets sources_1]
set_property generic [list FIRMWARE_HEX=$firmware ENABLE_BUTTON_RESET=0 ENABLE_ICACHE=1] \
    [get_filesets sources_1]
update_compile_order -fileset sources_1
close_project
puts "Created [file join $output zulu_linux_icache.xpr]"
