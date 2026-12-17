# ZULU A7 Fab B Rev 5 (REV 2.8) pin file: XC7A35T-2CPG236I (U1)
#
# README - what changed against Rev 4 (REV 2.7)
#   Rev 4 uses the original map, vivado/zulu_a7_pins.xdc, unchanged: all 101 balls in it agree with the Rev 4 schematic.
#   Rev 5 adds a STEMMA QT / Qwiic I2C connector (X5) and takes three balls for it:
#     ball  Rev 4 port                     Rev 5 port
#     P19   FT_PWREN_N    (from U2-60)     I2C_SDA  (X5-3, 4.7K pull-up R137)
#     M19   LED2                           I2C_SCL  (X5-4, 4.7K pull-up R138)
#     M18   UART_FT_DTR_N (from U2-43)     LED2     (same LED, LD2 through R84)
#   FT_PWREN_N and UART_FT_DTR_N are gone: U2-60 and U2-43 are open, so the FPGA can see neither USB suspend nor DTR.
#   The other 98 ports keep their balls, BTN (N19) among them.  In total 101 ports on 101 balls, as on Rev 4.
#   A Rev 4 bitstream that drives LED2 on M19 drives SCL on this board.  Rebuild it before plugging in an I2C module.
#   X5 is a 3.3 V port.  These pins do not tolerate 5 V, so no module may pull SDA or SCL above 3.3 V.
#
# U1 has 106 user I/O balls.  The five without a port here: G3/G2 and H2/J2 (AIN15_P/N, AIN16_P/N, the XADC inputs from
# X2) and E18 (PUDC_B, a strap).  A design that uses the XADC adds its own constraints for the first four.
# Top module of the matching IO harness: zulu_a7_fab_b_rev5_top (zulu_a7_fab_b_rev5_top.v).  Check this file against the
# schematic with tools/stemma5_pins_check.py.
set_property CFGBVS VCCO [current_design]
set_property CONFIG_VOLTAGE 3.3 [current_design]
set_property CONFIG_MODE SPIx4 [current_design]

set_property -dict {PACKAGE_PIN U2   IOSTANDARD LVCMOS33} [get_ports {A0}]  ;# A0  bank 34  IO_L9N_T1_DQS_34
set_property -dict {PACKAGE_PIN T3   IOSTANDARD LVCMOS33} [get_ports {A1}]  ;# A1  bank 34  IO_L2N_T0_34
set_property -dict {PACKAGE_PIN U3   IOSTANDARD LVCMOS33} [get_ports {A10}]  ;# A10  bank 34  IO_L9P_T1_DQS_34
set_property -dict {PACKAGE_PIN N1   IOSTANDARD LVCMOS33} [get_ports {A11}]  ;# A11  bank 35  IO_L10N_T1_AD15N_35
set_property -dict {PACKAGE_PIN M3   IOSTANDARD LVCMOS33} [get_ports {A12}]  ;# A12  bank 35  IO_L8N_T1_AD14N_35
set_property -dict {PACKAGE_PIN T2   IOSTANDARD LVCMOS33} [get_ports {A2}]  ;# A2  bank 34  IO_L1N_T0_34
set_property -dict {PACKAGE_PIN T1   IOSTANDARD LVCMOS33} [get_ports {A3}]  ;# A3  bank 34  IO_L3P_T0_DQS_34
set_property -dict {PACKAGE_PIN R3   IOSTANDARD LVCMOS33} [get_ports {A4}]  ;# A4  bank 34  IO_L2P_T0_34
set_property -dict {PACKAGE_PIN R2   IOSTANDARD LVCMOS33} [get_ports {A5}]  ;# A5  bank 34  IO_L1P_T0_34
set_property -dict {PACKAGE_PIN P3   IOSTANDARD LVCMOS33} [get_ports {A6}]  ;# A6  bank 35  IO_L12N_T1_MRCC_35
set_property -dict {PACKAGE_PIN P1   IOSTANDARD LVCMOS33} [get_ports {A7}]  ;# A7  bank 35  IO_L19N_T3_VREF_35
set_property -dict {PACKAGE_PIN N3   IOSTANDARD LVCMOS33} [get_ports {A8}]  ;# A8  bank 35  IO_L12P_T1_MRCC_35
set_property -dict {PACKAGE_PIN N2   IOSTANDARD LVCMOS33} [get_ports {A9}]  ;# A9  bank 35  IO_L10P_T1_AD15P_35
set_property -dict {PACKAGE_PIN V2   IOSTANDARD LVCMOS33} [get_ports {BS0}]  ;# BS0  bank 34  IO_L5P_T0_34
set_property -dict {PACKAGE_PIN U1   IOSTANDARD LVCMOS33} [get_ports {BS1}]  ;# BS1  bank 34  IO_L3N_T0_DQS_34
set_property -dict {PACKAGE_PIN N19  IOSTANDARD LVCMOS33} [get_ports {BTN}]  ;# BTN  bank 14  IO_L9N_T1_DQS_D13_14
set_property -dict {PACKAGE_PIN W3   IOSTANDARD LVCMOS33} [get_ports {CAS_N}]  ;# CAS#  bank 34  IO_L6N_T0_VREF_34
set_property -dict {PACKAGE_PIN B18  IOSTANDARD LVCMOS33} [get_ports {CHAN0}]  ;# CHAN0  bank 16  IO_L19P_T3_16
set_property -dict {PACKAGE_PIN A18  IOSTANDARD LVCMOS33} [get_ports {CHAN1}]  ;# CHAN1  bank 16  IO_L19N_T3_VREF_16
set_property -dict {PACKAGE_PIN J19  IOSTANDARD LVCMOS33} [get_ports {CHAN10}]  ;# CHAN10  bank 14  IO_L6N_T0_D08_VREF_14
set_property -dict {PACKAGE_PIN K18  IOSTANDARD LVCMOS33} [get_ports {CHAN11}]  ;# CHAN11  bank 14  IO_L8N_T1_D12_14
set_property -dict {PACKAGE_PIN E19  IOSTANDARD LVCMOS33} [get_ports {CHAN12}]  ;# CHAN12  bank 14  IO_L3N_T0_DQS_EMCCLK_14
set_property -dict {PACKAGE_PIN H19  IOSTANDARD LVCMOS33} [get_ports {CHAN13}]  ;# CHAN13  bank 14  IO_L4P_T0_D04_14
set_property -dict {PACKAGE_PIN W17  IOSTANDARD LVCMOS33} [get_ports {CHAN14}]  ;# CHAN14  bank 14  IO_L20N_T3_A07_D23_14
set_property -dict {PACKAGE_PIN V17  IOSTANDARD LVCMOS33} [get_ports {CHAN15}]  ;# CHAN15  bank 14  IO_L19N_T3_A09_D25_VREF_14
set_property -dict {PACKAGE_PIN W16  IOSTANDARD LVCMOS33} [get_ports {CHAN16}]  ;# CHAN16  bank 14  IO_L20P_T3_A08_D24_14
set_property -dict {PACKAGE_PIN U16  IOSTANDARD LVCMOS33} [get_ports {CHAN17}]  ;# CHAN17  bank 14  IO_L23N_T3_A02_D18_14
set_property -dict {PACKAGE_PIN V16  IOSTANDARD LVCMOS33} [get_ports {CHAN18}]  ;# CHAN18  bank 14  IO_L19P_T3_A10_D26_14
set_property -dict {PACKAGE_PIN W15  IOSTANDARD LVCMOS33} [get_ports {CHAN19}]  ;# CHAN19  bank 14  IO_L21N_T3_DQS_A06_D22_14
set_property -dict {PACKAGE_PIN B17  IOSTANDARD LVCMOS33} [get_ports {CHAN2}]  ;# CHAN2  bank 16  IO_L14N_T2_SRCC_16
set_property -dict {PACKAGE_PIN V15  IOSTANDARD LVCMOS33} [get_ports {CHAN20}]  ;# CHAN20  bank 14  IO_L21P_T3_DQS_14
set_property -dict {PACKAGE_PIN U15  IOSTANDARD LVCMOS33} [get_ports {CHAN21}]  ;# CHAN21  bank 14  IO_L23P_T3_A03_D19_14
set_property -dict {PACKAGE_PIN W14  IOSTANDARD LVCMOS33} [get_ports {CHAN22}]  ;# CHAN22  bank 14  IO_L22N_T3_A04_D20_14
set_property -dict {PACKAGE_PIN V14  IOSTANDARD LVCMOS33} [get_ports {CHAN23}]  ;# CHAN23  bank 14  IO_L24N_T3_A00_D16_14
set_property -dict {PACKAGE_PIN U14  IOSTANDARD LVCMOS33} [get_ports {CHAN24}]  ;# CHAN24  bank 14  IO_25_14
set_property -dict {PACKAGE_PIN W13  IOSTANDARD LVCMOS33} [get_ports {CHAN25}]  ;# CHAN25  bank 14  IO_L22P_T3_A05_D21_14
set_property -dict {PACKAGE_PIN V13  IOSTANDARD LVCMOS33} [get_ports {CHAN26}]  ;# CHAN26  bank 14  IO_L24P_T3_A01_D17_14
set_property -dict {PACKAGE_PIN T18  IOSTANDARD LVCMOS33} [get_ports {CHAN27}]  ;# CHAN27  bank 14  IO_L17N_T2_A13_D29_14
set_property -dict {PACKAGE_PIN T17  IOSTANDARD LVCMOS33} [get_ports {CHAN28}]  ;# CHAN28  bank 14  IO_L17P_T2_A14_D30_14
set_property -dict {PACKAGE_PIN A17  IOSTANDARD LVCMOS33} [get_ports {CHAN3}]  ;# CHAN3  bank 16  IO_L12N_T1_MRCC_16
set_property -dict {PACKAGE_PIN C16  IOSTANDARD LVCMOS33} [get_ports {CHAN4}]  ;# CHAN4  bank 16  IO_L13P_T2_MRCC_16
set_property -dict {PACKAGE_PIN D17  IOSTANDARD LVCMOS33} [get_ports {CHAN5}]  ;# CHAN5  bank 14  IO_0_14
set_property -dict {PACKAGE_PIN H17  IOSTANDARD LVCMOS33} [get_ports {CHAN6}]  ;# CHAN6  bank 14  IO_L5P_T0_D06_14
set_property -dict {PACKAGE_PIN G17  IOSTANDARD LVCMOS33} [get_ports {CHAN7}]  ;# CHAN7  bank 14  IO_L5N_T0_D07_14
set_property -dict {PACKAGE_PIN J18  IOSTANDARD LVCMOS33} [get_ports {CHAN8}]  ;# CHAN8  bank 14  IO_L7N_T1_D10_14
set_property -dict {PACKAGE_PIN J17  IOSTANDARD LVCMOS33} [get_ports {CHAN9}]  ;# CHAN9  bank 14  IO_L7P_T1_D09_14
set_property -dict {PACKAGE_PIN P18  IOSTANDARD LVCMOS33} [get_ports {CHAN_CLK}]  ;# CHAN-CLK  bank 14  IO_L14P_T2_SRCC_14
set_property -dict {PACKAGE_PIN M2   IOSTANDARD LVCMOS33} [get_ports {CKE}]  ;# CKE  bank 35  IO_L9P_T1_DQS_AD7P_35
set_property -dict {PACKAGE_PIN L17  IOSTANDARD LVCMOS33} [get_ports {CLK_12M_FPGA}]  ;# CLK-12M-FPGA  bank 14  IO_L12P_T1_MRCC_14
set_property -dict {PACKAGE_PIN V8   IOSTANDARD LVCMOS33} [get_ports {D0}]  ;# D0  bank 34  IO_L14N_T2_SRCC_34
set_property -dict {PACKAGE_PIN V7   IOSTANDARD LVCMOS33} [get_ports {D1}]  ;# D1  bank 34  IO_L19N_T3_VREF_34
set_property -dict {PACKAGE_PIN K2   IOSTANDARD LVCMOS33} [get_ports {D10}]  ;# D10  bank 35  IO_L5P_T0_AD13P_35
set_property -dict {PACKAGE_PIN J1   IOSTANDARD LVCMOS33} [get_ports {D11}]  ;# D11  bank 35  IO_L3N_T0_DQS_AD5N_35
set_property -dict {PACKAGE_PIN J3   IOSTANDARD LVCMOS33} [get_ports {D12}]  ;# D12  bank 35  IO_L7P_T1_AD6P_35
set_property -dict {PACKAGE_PIN H1   IOSTANDARD LVCMOS33} [get_ports {D13}]  ;# D13  bank 35  IO_L3P_T0_DQS_AD5P_35
set_property -dict {PACKAGE_PIN A14  IOSTANDARD LVCMOS33} [get_ports {D14}]  ;# D14  bank 16  IO_L6P_T0_16
set_property -dict {PACKAGE_PIN A15  IOSTANDARD LVCMOS33} [get_ports {D15}]  ;# D15  bank 16  IO_L6N_T0_VREF_16
set_property -dict {PACKAGE_PIN W7   IOSTANDARD LVCMOS33} [get_ports {D2}]  ;# D2  bank 34  IO_L13P_T2_MRCC_34
set_property -dict {PACKAGE_PIN W6   IOSTANDARD LVCMOS33} [get_ports {D3}]  ;# D3  bank 34  IO_L13N_T2_MRCC_34
set_property -dict {PACKAGE_PIN U5   IOSTANDARD LVCMOS33} [get_ports {D4}]  ;# D4  bank 34  IO_L16P_T2_34
set_property -dict {PACKAGE_PIN W5   IOSTANDARD LVCMOS33} [get_ports {D5}]  ;# D5  bank 34  IO_L12P_T1_MRCC_34
set_property -dict {PACKAGE_PIN V5   IOSTANDARD LVCMOS33} [get_ports {D6}]  ;# D6  bank 34  IO_L16N_T2_34
set_property -dict {PACKAGE_PIN U4   IOSTANDARD LVCMOS33} [get_ports {D7}]  ;# D7  bank 34  IO_L11P_T1_SRCC_34
set_property -dict {PACKAGE_PIN L1   IOSTANDARD LVCMOS33} [get_ports {D8}]  ;# D8  bank 35  IO_L6N_T0_VREF_35
set_property -dict {PACKAGE_PIN K3   IOSTANDARD LVCMOS33} [get_ports {D9}]  ;# D9  bank 35  IO_L7N_T1_AD6N_35
set_property -dict {PACKAGE_PIN K19  IOSTANDARD LVCMOS33} [get_ports {FLASH_CS_N}]  ;# FLASH-CS#  bank 14  IO_L6P_T0_FCS_B_14
set_property -dict {PACKAGE_PIN D18  IOSTANDARD LVCMOS33} [get_ports {FLASH_D00}]  ;# FLASH-D00  bank 14  IO_L1P_T0_D00_MOSI_14
set_property -dict {PACKAGE_PIN D19  IOSTANDARD LVCMOS33} [get_ports {FLASH_D01}]  ;# FLASH-D01  bank 14  IO_L1N_T0_D01_DIN_14
set_property -dict {PACKAGE_PIN G18  IOSTANDARD LVCMOS33} [get_ports {FLASH_D02}]  ;# FLASH-D02  bank 14  IO_L2P_T0_D02_14
set_property -dict {PACKAGE_PIN F18  IOSTANDARD LVCMOS33} [get_ports {FLASH_D03}]  ;# FLASH-D03  bank 14  IO_L2N_T0_D03_14
# STEMMA QT / Qwiic (X5).  Open-drain: drive only 0 or Z from the fabric.  R137 and R138 (4.7K to VCC3V3) pull the lines
# up on the board, so no PULLUP here.  SLEW SLOW DRIVE 8 is ample: the board pull-ups need about 0.7 mA, and I2C asks for 3 mA at 0.4 V.
set_property -dict {PACKAGE_PIN M19  IOSTANDARD LVCMOS33 SLEW SLOW DRIVE 8} [get_ports {I2C_SCL}]  ;# I2C-SCL  bank 14  IO_L11N_T1_SRCC_14
set_property -dict {PACKAGE_PIN P19  IOSTANDARD LVCMOS33 SLEW SLOW DRIVE 8} [get_ports {I2C_SDA}]  ;# I2C-SDA  bank 14  IO_L10P_T1_D14_14
set_property -dict {PACKAGE_PIN U18  IOSTANDARD LVCMOS33} [get_ports {JA1}]  ;# JA1  bank 14  IO_L18N_T2_A11_D27_14
set_property -dict {PACKAGE_PIN U17  IOSTANDARD LVCMOS33} [get_ports {JA10}]  ;# JA10  bank 14  IO_L18P_T2_A12_D28_14
set_property -dict {PACKAGE_PIN U19  IOSTANDARD LVCMOS33} [get_ports {JA2}]  ;# JA2  bank 14  IO_L15P_T2_DQS_RDWR_B_14
set_property -dict {PACKAGE_PIN W18  IOSTANDARD LVCMOS33} [get_ports {JA3}]  ;# JA3  bank 14  IO_L16P_T2_CSI_B_14
set_property -dict {PACKAGE_PIN C17  IOSTANDARD LVCMOS33} [get_ports {JA4}]  ;# JA4  bank 16  IO_L14P_T2_SRCC_16
set_property -dict {PACKAGE_PIN R19  IOSTANDARD LVCMOS33} [get_ports {JA7}]  ;# JA7  bank 14  IO_L10N_T1_D15_14
set_property -dict {PACKAGE_PIN W19  IOSTANDARD LVCMOS33} [get_ports {JA8}]  ;# JA8  bank 14  IO_L16N_T2_A15_D31_14
set_property -dict {PACKAGE_PIN V19  IOSTANDARD LVCMOS33} [get_ports {JA9}]  ;# JA9  bank 14  IO_L15N_T2_DQS_DOUT_CSO_B_14
set_property -dict {PACKAGE_PIN W4   IOSTANDARD LVCMOS33} [get_ports {LDQM}]  ;# LDQM  bank 34  IO_L12N_T1_MRCC_34
set_property -dict {PACKAGE_PIN N17  IOSTANDARD LVCMOS33} [get_ports {LED0_B}]  ;# LED0_B  bank 14  IO_L13P_T2_MRCC_14
set_property -dict {PACKAGE_PIN R18  IOSTANDARD LVCMOS33} [get_ports {LED0_G}]  ;# LED0_G  bank 14  IO_L14N_T2_SRCC_14
set_property -dict {PACKAGE_PIN P17  IOSTANDARD LVCMOS33} [get_ports {LED0_R}]  ;# LED0_R  bank 14  IO_L13N_T2_MRCC_14
set_property -dict {PACKAGE_PIN N18  IOSTANDARD LVCMOS33} [get_ports {LED1}]  ;# LED1  bank 14  IO_L9P_T1_DQS_14
set_property -dict {PACKAGE_PIN M18  IOSTANDARD LVCMOS33} [get_ports {LED2}]  ;# LED2  bank 14  IO_L11P_T1_SRCC_14
set_property -dict {PACKAGE_PIN V3   IOSTANDARD LVCMOS33} [get_ports {RAS_N}]  ;# RAS#  bank 34  IO_L6P_T0_34
set_property -dict {PACKAGE_PIN M1   IOSTANDARD LVCMOS33} [get_ports {SDRAM_CLK}]  ;# SDRAM-CLK  bank 35  IO_L9N_T1_DQS_AD7N_35
set_property -dict {PACKAGE_PIN W2   IOSTANDARD LVCMOS33} [get_ports {SDRAM_CS_N}]  ;# SDRAM-CS#  bank 34  IO_L5N_T0_34
set_property -dict {PACKAGE_PIN U8   IOSTANDARD LVCMOS33} [get_ports {SD_CLK}]  ;# SD-CLK  bank 34  IO_L14P_T2_SRCC_34
set_property -dict {PACKAGE_PIN U7   IOSTANDARD LVCMOS33} [get_ports {SD_CMD}]  ;# SD-CMD  bank 34  IO_L19P_T3_34
set_property -dict {PACKAGE_PIN C15  IOSTANDARD LVCMOS33} [get_ports {SD_DAT0}]  ;# SD-DAT0  bank 16  IO_L11P_T1_SRCC_16
set_property -dict {PACKAGE_PIN B15  IOSTANDARD LVCMOS33} [get_ports {SD_DAT1}]  ;# SD-DAT1  bank 16  IO_L11N_T1_SRCC_16
set_property -dict {PACKAGE_PIN L3   IOSTANDARD LVCMOS33} [get_ports {SD_DAT2}]  ;# SD-DAT2  bank 35  IO_L8P_T1_AD14P_35
set_property -dict {PACKAGE_PIN A16  IOSTANDARD LVCMOS33} [get_ports {SD_DAT3}]  ;# SD-DAT3  bank 16  IO_L12P_T1_MRCC_16
set_property -dict {PACKAGE_PIN B16  IOSTANDARD LVCMOS33} [get_ports {UART_FT_CTS_N}]  ;# UART_FT_CTS#  bank 16  IO_L13N_T2_MRCC_16
set_property -dict {PACKAGE_PIN L18  IOSTANDARD LVCMOS33} [get_ports {UART_FT_RTS_N}]  ;# UART_FT_RTS#  bank 14  IO_L8P_T1_D11_14
set_property -dict {PACKAGE_PIN G19  IOSTANDARD LVCMOS33} [get_ports {UART_FT_RXD}]  ;# UART_FT_RXD  bank 14  IO_L4N_T0_D05_14
set_property -dict {PACKAGE_PIN K17  IOSTANDARD LVCMOS33} [get_ports {UART_FT_TXD}]  ;# UART_FT_TXD  bank 14  IO_L12N_T1_MRCC_14
set_property -dict {PACKAGE_PIN L2   IOSTANDARD LVCMOS33} [get_ports {UDQM}]  ;# UDQM  bank 35  IO_L5N_T0_AD13N_35
set_property -dict {PACKAGE_PIN V4   IOSTANDARD LVCMOS33} [get_ports {WE_N}]  ;# WE#  bank 34  IO_L11N_T1_SRCC_34

# ---- SDRAM bus drive strength, 2026-09-15 -----------------------------------------------
# Derived from the board by tools/xdc_sdram_drive.py: the 39 SDRAM nets on U1
# (Zulu_Altrium/docs/sdram_bus_widths.md).  The bus is an unterminated 3.3 V
# LVTTL run of 9-33 mm; overshoot at the open SDRAM inputs is set by DRIVE, not
# by trace width: 8 mA gives <= +0.24 V at any width, 12/16 mA FAST gives
# +0.7..1.0 V.  Vivado's default (DRIVE 12 SLEW SLOW) was acceptable only by
# omission.  NEVER FAST at 12 or 16 mA without a series resistor -- that is a
# schematic change, not a constraint.  SDRAM_CLK gets FAST at 8 mA: it wants
# one monotonic step, and its tAC penalty [(tr+tf)/2 - 1] ns is zero up to a
# 2.0 ns edge.
set_property -dict {DRIVE 8 SLEW SLOW} [get_ports {D0 D1 D2 D3 D4 D5 D6 D7 D8 D9 D10 D11 D12 D13 D14 D15}]  ;# SDRAM data
set_property -dict {DRIVE 8 SLEW SLOW} [get_ports {A0 A1 A2 A3 A4 A5 A6 A7 A8 A9 A10 A11 A12 BS0 BS1}]  ;# SDRAM address + bank
set_property -dict {DRIVE 8 SLEW SLOW} [get_ports {CAS_N CKE LDQM RAS_N SDRAM_CS_N UDQM WE_N}]  ;# SDRAM control
set_property -dict {DRIVE 8 SLEW FAST} [get_ports {SDRAM_CLK}]  ;# SDRAM clock: one clean edge
# ---- end SDRAM bus drive strength -------------------------------------------------

create_clock -period 83.333 -name sysclk  [get_ports CLK_12M_FPGA]
create_clock -period 20.000 -name chanclk [get_ports CHAN_CLK]
