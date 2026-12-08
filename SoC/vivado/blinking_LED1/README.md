# Zulu A7 LED1 blink

Open `blinking_LED1.xpr` in Vivado 2026.1. The target is the HDI-optimized
Zulu A7 with FPGA `XC7A35T-2CPG236I` (Vivado part `xc7a35tcpg236-2`).

The 12 MHz clock enters on L17. LED1/LD1 is active-high on N18 and alternates
between one second off and one second on. The design parks the unused SDRAM
with clock and CKE low and CS# high. No processor or SD card is needed.

The generated JTAG bitstream is
`blinking_LED1.runs/impl_1/blinking_led1.bit`. Loading it configures FPGA
RAM only; it does not program the configuration flash and is lost at power-off.
This project has not been tested on the physical board. Before opening the
on-board FTDI JTAG target, resolve the ADBUS5/DONE contention concern for the
chosen cable and software.

The included testbench checks the actual 12,000,000-cycle interval and SDRAM
parked state. Vivado 2026.1 implementation met the internal timing constraints
and reported no DRC violations. The LED output has no external timing delay
constraint.

To rebuild the project, use Generate Bitstream in Vivado. The included
`create_project.tcl` creates and builds a project when its XPR does not exist;
it refuses to overwrite an existing project.
