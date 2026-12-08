set root [file normalize [file join [file dirname [info script]] ..]]
set project_dir $root
set project_file [file join $project_dir zulu_a7.xpr]
set firmware_file [file join $root firmware firmware.hex]
set constraint_files [list [file join $root constraints zulu_hdi.xdc] \
                           [file join $root constraints zulu_original_ja.xdc]]
set sources [list \
    [file join $root rtl rv32imac_pkg.sv] \
    [file join $root rtl rv32c_decoder.sv] \
    [file join $root rtl rv32_muldiv.sv] \
    [file join $root rtl sv32_mmu.sv] \
    [file join $root rtl rv32imac_core.sv] \
    [file join $root rtl rv32imac_wb.sv] \
    [file join $root rtl zulu_spi.sv] \
    [file join $root rtl zulu_uart_tx.sv] \
    [file join $root rtl zulu_soc.sv] \
    [file join $root rtl zulu_a7_top.sv]]

if {[file exists $project_file]} {
    error "Project already exists: $project_file. Refusing to overwrite it."
}
foreach file [concat $sources $constraint_files [list $firmware_file]] {
    if {![file isfile $file]} {
        error "Required file not found: $file. Build the firmware first."
    }
}

create_project zulu_a7 $project_dir -part xc7a35tcpg236-2
add_files -norecurse $sources
add_files -norecurse $firmware_file
set_property file_type {Memory File} [get_files $firmware_file]
add_files -fileset constrs_1 -norecurse $constraint_files
set_property top zulu_a7_top [get_filesets sources_1]
set_property generic [list FIRMWARE_HEX=$firmware_file] [get_filesets sources_1]
update_compile_order -fileset sources_1
close_project
puts "Created $project_file"
