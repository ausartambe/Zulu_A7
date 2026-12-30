set root [file normalize [file join [file dirname [info script]] ..]]
set part xc7a35tcpg236-2
if {$argc == 0} {
    set output [file join $root build linux_icache_hw]
    set name zulu_linux_icache
    set firmware [file join $root firmware linux_fast_firmware.hex]
} elseif {$argc == 1 && [lindex $argv 0] eq "sparse"} {
    set output [file join $root build linux_sparse_sd vivado]
    set name zulu_linux_icache_sparse
    set firmware [file join $root build linux_sparse_sd linux_sparse_firmware.hex]
} elseif {$argc == 1 && [lindex $argv 0] eq "sdram"} {
    set output [file join $root build linux_sdram_io]
    set name zulu_linux_sdram_io
    set firmware [file join $root build linux_sparse_sd linux_sparse_firmware.hex]
} elseif {$argc == 1 && [lindex $argv 0] eq "sdram1"} {
    set output [file join $root build linux_sdram_io_grade1]
    set name zulu_linux_sdram_io_grade1
    set firmware [file join $root build linux_sparse_sd linux_sparse_firmware.hex]
    set part xc7a35tcpg236-1
} elseif {$argc == 1 && [lindex $argv 0] eq "sdram_fast"} {
    set output [file join $root build linux_sdram_io_fast]
    set name zulu_linux_sdram_io_fast
    set firmware [file join $root firmware linux_fast_firmware.hex]
} else {
    error "Usage: create_linux_icache_project.tcl ?sparse|sdram|sdram1|sdram_fast?"
}
source [file join $root scripts linux_sources.tcl]
set cache_rtl_sources [list rtl/zulu_icache.sv]
set cache_generics [list ENABLE_ICACHE=1]
if {[string match "zulu_linux_sdram_io*" $name]} {
    lappend cache_rtl_sources rtl/zulu_dcache.sv
    lappend cache_generics ENABLE_DCACHE=1
}

if {[file exists $output]} {
    error "Output already exists: $output. Refusing to overwrite it."
}
foreach relative [concat $linux_rtl_sources $cache_rtl_sources] {
    if {![file isfile [file join $root $relative]]} {
        error "Required RTL not found: $relative"
    }
}
foreach file [list $firmware [file join $root constraints zulu_hdi.xdc] \
                   [file join $root constraints zulu_original_ja.xdc] \
                   [file join $root constraints zulu_linux.xdc]] {
    if {![file isfile $file]} { error "Required file not found: $file" }
}
if {[string match "zulu_linux_sdram_io*" $name] &&
    ![file isfile [file join $root constraints zulu_hdi_sdram_exploratory.xdc]]} {
    error "Exploratory SDRAM constraints not found"
}

file mkdir $output
create_project $name $output -part $part
foreach relative [concat $linux_rtl_sources $cache_rtl_sources] {
    add_files -norecurse [file join $root $relative]
}
add_files -norecurse $firmware
set_property file_type {Memory File} [get_files $firmware]
add_files -fileset constrs_1 -norecurse [list \
    [file join $root constraints zulu_hdi.xdc] \
    [file join $root constraints zulu_original_ja.xdc] \
    [file join $root constraints zulu_linux.xdc]]
if {[string match "zulu_linux_sdram_io*" $name]} {
    add_files -fileset constrs_1 -norecurse \
        [file join $root constraints zulu_hdi_sdram_exploratory.xdc]
}
set_property top zulu_a7_linux_top [get_filesets sources_1]
set_property generic [concat [list FIRMWARE_HEX=$firmware ENABLE_BUTTON_RESET=0] $cache_generics] \
    [get_filesets sources_1]
update_compile_order -fileset sources_1
if {[string match "zulu_linux_sdram_io*" $name]} {
    source [file join $root scripts create_dcache_runs.tcl]
    create_dcache_runs
}
close_project
puts "Created [file join $output ${name}.xpr]"
