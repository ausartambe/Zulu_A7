proc create_dcache_runs {} {
    set project [current_project]
    set run_root [file join [get_property DIRECTORY $project] "[get_property NAME $project].runs"]
    foreach name {dcache_synth dcache_impl} {
        if {[llength [get_runs -quiet $name]] != 0 || [file exists [file join $run_root $name]]} {
            error "Refusing to overwrite existing run: $name"
        }
    }
    set synth [get_runs synth_1]
    set impl [get_runs impl_1]
    create_run dcache_synth -flow [get_property FLOW $synth] \
        -strategy [get_property STRATEGY $synth] -constrset constrs_1
    create_run dcache_impl -flow [get_property FLOW $impl] \
        -strategy [get_property STRATEGY $impl] -constrset constrs_1 -parent_run dcache_synth
    current_run -synthesis [get_runs dcache_synth]
    current_run -implementation [get_runs dcache_impl]
}
