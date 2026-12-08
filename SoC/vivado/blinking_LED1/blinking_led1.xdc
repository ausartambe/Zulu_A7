set_property CFGBVS VCCO [current_design]
set_property CONFIG_VOLTAGE 3.3 [current_design]
set_property CONFIG_MODE SPIx4 [current_design]
set_property BITSTREAM.CONFIG.UNUSEDPIN PULLNONE [current_design]

set_property -dict {PACKAGE_PIN L17 IOSTANDARD LVCMOS33} [get_ports clk_12m]
create_clock -name clk_12m -period 83.333 [get_ports clk_12m]

set_property -dict {PACKAGE_PIN N18 IOSTANDARD LVCMOS33 DRIVE 8 SLEW SLOW} [get_ports led1]
set_property -dict {PACKAGE_PIN M1 IOSTANDARD LVCMOS33} [get_ports sdram_clk]
set_property -dict {PACKAGE_PIN M2 IOSTANDARD LVCMOS33} [get_ports sdram_cke]
set_property -dict {PACKAGE_PIN W2 IOSTANDARD LVCMOS33} [get_ports sdram_cs_n]

set_property BITSTREAM.CONFIG.SPI_BUSWIDTH 4 [current_design]
