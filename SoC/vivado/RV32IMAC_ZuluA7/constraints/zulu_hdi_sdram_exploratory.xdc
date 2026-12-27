# Original HDI board, 50 MHz, AS4C32M16SB-7TCN, CAS latency 3.
# Analysis only: these assumptions are NOT validated board timing bounds.
# Do not add this file to a hardware-release project without sign-off.
#
# The extracted 39 nets have 0.060..0.193 ns nominal copper flight time
# and two vias each; 0..0.5 ns per board path is an exploratory envelope,
# not a guaranteed bound on threshold crossings, vias, loading, or crosstalk.
# Device values: tAC3=5.4 ns, tLZ(min)=0, tIS=1.5 ns, tIH=0.8 ns.
# An extra 1.0 ns is reserved for unvalidated slew/threshold/load effects.
# The device data is specified for the datasheet test load and 1 ns slew.
#
# Reference is the clock at the FPGA package pin. For each external path:
# read max = tAC3 + clock_board_max + data_board_max + reserve = 7.4 ns.
# read min = 0 (including the earliest DQ enable from high impedance).
# write max = tIS + data_board_max - clock_board_min + reserve = 3.0 ns.
# write min = -tIH + data_board_min - clock_board_max - reserve = -2.3 ns.

set sdram_clk_source [get_pins -quiet sdram_clock_output/C]
set sdram_clk_port [get_ports -quiet sdram_clk]
set sdram_inputs [get_ports -quiet {sdram_dq[*]}]
set sdram_outputs [get_ports -quiet {sdram_addr[*] sdram_ba[*] sdram_dq[*] \
    sdram_cke sdram_cs_n sdram_ras_n sdram_cas_n sdram_we_n sdram_dqm[*]}]
create_generated_clock -name sdram_forwarded -source $sdram_clk_source \
    -divide_by 1 -invert $sdram_clk_port
set_input_delay -clock sdram_forwarded -max 7.4 $sdram_inputs
set_input_delay -clock sdram_forwarded -min 0.0 $sdram_inputs
set_output_delay -clock sdram_forwarded -max 3.0 $sdram_outputs
set_output_delay -clock sdram_forwarded -min -2.3 $sdram_outputs
