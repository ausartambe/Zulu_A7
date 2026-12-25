# Zulu A7

Zulu A7 is a USB FPGA board built around an AMD/Xilinx Artix-7
XC7A35T-2CPG236I. An FTDI FT2232HL bridge provides JTAG (channel A) and a
UART (channel B) over one micro-USB port. The board carries 64 MB of SDRAM,
a 128 Mbit quad-SPI configuration flash, a microSD socket, a Pmod host
header and a 40-pin breadboard header. It runs from USB through a
single-cell LiPo charger with power path and three buck regulators (3.3 V,
1.8 V and 1.0 V). The PCB is a 69.85 x 25.40 mm, six-layer HDI board.

The main design is the Altium Designer project in `Zulu_Altium_VS_Code/`.
Its fabrication and turnkey-assembly packages for PCBWay are dated
2026-10-07. Build and test results are not recorded in this repository.

## Board facts

- **FPGA**: U1 XC7A35T-2CPG236I, CPG236 BGA, 10 x 10 mm, 0.5 mm pitch.
- **USB**: U2 FTDI FT2232HL (LQFP-64). Channel A is MPSSE JTAG plus
  PROG#/DONE, channel B is the UART. U10 93LC46B configuration EEPROM.
  X1 Molex 105017-0001 micro-USB-B.
- **Memory**: U3 Alliance Memory AS4C32M16SB-7TCN, 512 Mbit (64 MB) SDRAM;
  the memory controller must use 10 column bits (A0-A9). U4 Winbond
  W25Q128JVSIQ, 128 Mbit quad SPI; the 17,536,096-bit bitstream leaves about
  14 MB for user data.
- **Clock**: Q1 ECS-3225SMV-120-FP-TR, 12.000 MHz, +-10 ppm HCMOS
  oscillator, driving the FT2232HL and the FPGA through 33 ohm each.
- **Power**: U8 TI BQ24232 single-cell LiPo charger with power path. Its
  output VU, the system rail that feeds the three bucks, is 4.4 V from USB
  and VBAT - 60 mV on battery; 495 mA input limit, 244 mA charge current.
  Battery on X4, a JST PH 2-pin header (pin 1 = battery +); the BOM has no
  battery. U5, U6 and U7 are Semtech SC189 bucks for 3.3 V, 1.8 V and 1.0 V
  (FPGA core).
- **I/O**: X2 40-pin breadboard header, 2.54 mm pitch, rows 22.86 mm apart,
  mounted from the underside; GND on pins 1, 17 and 21, +3.3 V on 18,
  +1.8 V on 19, +1.0 V on 20, VU on 22. J1 2x6 Pmod host header. X3 Hirose
  DM3D-SF microSD socket with card detect. JP3/JP4 unpopulated 1x3 JTAG
  holes. User button BTN, RGB LED LD0 and five 0603 LEDs (LD1-LD5).
- **PCB**: 69.85 x 25.40 mm, six layers (Top / L2 GND / L3 / L4 / L5 VCC3V3 /
  Bottom). Two-step HDI 1+1+N+1+1 with 0.15 mm laser microvias, 0.15 mm
  L3-L4 buried vias and 0.20 mm through vias. 3.0 / 3.5 mil minimum
  track / space. USB pair 90 ohm differential.
- **Status**: fully routed. Altium DRC on the final saved board (2026-10-07
  16:53) reports 0 violations; the report is
  `Zulu_Altium_VS_Code/Imported zulu_a7.PrjPcb/Design Rule Check - zulu_a7.drc`.
  The release packages identify the board by its PcbDoc SHA-256,
  `89a421b9060195d66bed82f7a4e7d80121bd0e9d679a3fee32289e8f541f4bde`.
- **Assembly**: 172 fitted designators (32 top, 140 bottom), 76 parts in
  0201. ENIG finish recommended. No fiducials on the board.

Known caveats, from `Zulu_Altium_VS_Code/docs/power_budget.md` and the
assembly notes:

- The worst-case draw (about 697 mA) exceeds the 495 mA input limit and needs
  the battery; with no battery the board browns out at that load. The board
  draws more than 100 mA before the FT2232HL enumerates.
- Every rail has more output capacitance than the SC189 datasheet's 30 uF
  start-up limit. Scope the three rails at power-on on the first board.
- LD0 green and blue are sunk from 3.3 V through 33 ohm and may be dim or
  dark; only red has margin.
- U5 and U7 look alike; swapping them puts 3.3 V on the FPGA core.

## Repository layout

| Entry | Status | Contents |
|---|---|---|
| `Zulu_Altium_VS_Code/` | **Current, authoritative** | Main Altium project: `Imported zulu_a7.PrjPcb/` (7 SchDocs, PcbDoc, PcbLib, released Gerber and NC-drill files, DRC report), `fabrication/`, `assembly/`, `docs/` (stage and decision records), `tools/`, `board/` (outline DXF; `JLCPCB-HDI-ENQUIRY.md` is superseded). The Stage-13 route plan is `tools/stage13/plan.json`; the root `plan.json` is a small XADC-knot plan. Its root `zulu_a7.sch` is the stale EAGLE import source. |
| `Zulu_Altium_VS_Code_HDI_Optimized/` | Derivative | Same-outline copy of the main board with 13 HDI sites turned into through vias, with its own fab zips and assembly release. |
| `Zulu_kicad/` | Derivative | KiCad 10 conversion of the main project, netlist-proven. Design rules were not translated, so KiCad DRC is not meaningful; do not refill zones. Altium stays the fabrication master. |
| `Zulu_Altrium/` | Superseded | Earlier Altium working copy: the EAGLE import, the September schematic work, routing placed through Stage 8 and the Stage 9-12 records (plans, never placed). Its PcbDoc is an intermediate Stage-13 Phase II board. |
| `Altium_backup/` | Snapshot | Backup of the Altium project taken during the September routing stages. |
| `Claude_Fable/` | Legacy | EAGLE/Fusion-era 8-layer HDI working copy, its board variants and tools. |
| `zulu_a7.sch` | Legacy | EAGLE schematic from the fork. It predates the released design (no BQ24232, no SC189) and is not the Altium import source, which is the later `Zulu_Altrium/zulu_a7.sch`. |
| `zulu_a7.brd` | Legacy | EAGLE board from the fork. |
| `tools/` | Legacy | EAGLE-era Python tools that read or write the root `zulu_a7.sch` / `zulu_a7.brd` (for example `make_board.py`, `validate.py`, `change_record.py`). |
| `board/` | Legacy | EAGLE/Fusion-era fab planning: `STACKUP.md`, EAGLE `.dru` rule files, DFM enquiry drafts, `pcbway/README.md`. Superseded by `Zulu_Altium_VS_Code/fabrication/PCBWAY_FAB_NOTES.txt`. |
| `docs/` | Mixed | `zulu_a7-bom.csv` is the current master BOM. `Zulu_A7-Design-Change-Record.html` is an EAGLE-era record. |
| `vivado/` | Mixed | `zulu_a7_pins.xdc` is current (Stage-13 pin permutation). `zulu_a7_io.rpt`, `zulu_a7_io.csv` and `zulu_a7_clocks.rpt` come from the 2026-09-10 Vivado run and show pre-swap balls; `zulu_a7_top.v` is the HDL top module used for that run. |
| `Zulu A7 Board Plan.html` | Legacy | Generated by `tools/board_plan.py`; shows the old 60.96 x 25.40 mm board. |
| `fix_sheet_names.cmd` | Legacy | EAGLE-era helper, run after exporting `zulu_a7.sch` from Fusion. |
| `W*P1.pdf`, `W*P2.pdf` | Vendor documents | PCBWay order-page printouts. They are not the fabrication spec; see `PCBWAY_FAB_NOTES.txt`. |
| `.gitignore` | | Ignores EAGLE and Vivado scratch files, `Datasheet/`, `board/*.pdf` and `archives/`. |

`archives/` and `Datasheet/` are ignored and are not part of the repository.

## Where to start

1. Open `Zulu_Altium_VS_Code/Imported zulu_a7.PrjPcb/zulu_a7.PrjPcb` in
   Altium Designer. The folder name comes from the EAGLE Import Wizard.
2. `Zulu_Altium_VS_Code/fabrication/PCBWAY_FAB_NOTES.txt`: what the current
   board is (stack, vias, impedance, outline, file map, final DRC).
3. `Zulu_Altium_VS_Code/assembly/Zulu_A7_Assembly_Notes.txt` and
   `Zulu_Altium_VS_Code/docs/pcbway_assembly_release.md`: the assembly
   release. To regenerate it, run
   `python tools/generate_jlcpcb_assembly.py --release-date 2026-10-07` from
   `Zulu_Altium_VS_Code/`.
4. `docs/zulu_a7-bom.csv`: the master BOM. Regenerate it only with
   `Zulu_Altium_VS_Code/tools/master_bom.py`; the copies in `Zulu_Altrium/`
   and `Altium_backup/` read stale sheets.
5. `Zulu_Altium_VS_Code/docs/power_budget.md`: power path, current budget
   and the caveats above.
   `Zulu_Altium_VS_Code/docs/stackup_impedance.md` gives the layer stack and the
   impedance of every routed trace width (`tools/stackup_impedance.py`).
6. `Zulu_Altium_VS_Code/docs/stage13_route_plan.md`, section "Final
   implementation closeout": how routing was finished. Later board changes
   are in `x1_slot_fix.md`, `x2_power_pins.md`, `x2_pin_labels.md` and
   `btn_move.md` in the same folder.
7. For FPGA work: `vivado/zulu_a7_pins.xdc` is the current pin map (the
   SDRAM ports need DRIVE 8, as set there). This repository has no
   programming instructions, FT2232H EEPROM image or example bitstream.
8. `Zulu_Altium_VS_Code_HDI_Optimized/HDI_OPTIMIZATION_NOTES.md` (the
   derivative board) and `Zulu_kicad/CONVERSION.md` (the KiCad copy).

Notes:

- No current schematic PDF is tracked. The `zulu_a7.pdf` files in
  `Zulu_Altrium/` and `Altium_backup/` are 2026-09-10 prints and are out of
  date.
- `Zulu_Altium_VS_Code/docs/` is a dated record of stages and decisions, and
  older entries describe superseded states. For example,
  `Zulu_Altium_VS_Code/docs/hdi_spec.md` and `board/pcbway/README.md` name
  JLCPCB as the fab. Where they disagree with the release files, the release
  files are current.
- `Zulu_Altium_VS_Code/tools/README.md` covers the import, schematic-edit and
  audit scripts (`pip install olefile pywin32`). It does not cover the
  routing toolkits or the assembly generator, which also needs `pymupdf` and
  `altium-monkey` (`pip install olefile pymupdf altium-monkey`).
- Vendor datasheets are not tracked. After a fresh clone, put AMD's package
  pinout file for the XC7A35T-CPG236 back as
  `Datasheet/xc7a35tcpg236pkg_pinout.txt`. Without it, `tools/validate.py`,
  `tools/vivado_io_check.py`, `tools/escape/rings.py` and
  `tools/change_record.py`, and the Altium copy's `tools/bom_audit.py`,
  `tools/connectivity_check.py` and `tools/stage13/xdc_check.py`, lose their
  ball checks or fail.
- The vendors' simulation models (`*.ibs`) are not tracked either. The
  signal-integrity scripts in `Zulu_A7_no_pmod/Rev_2/si/` and
  `Asar_feather/Rev_2/si/` need two of them:
  - FPGA: run `Zulu_A7_no_pmod/Rev_2/si/vivado/ibis.tcl` in Vivado and copy
    `zulu_a7_no_pmod_u1.ibs` to `Asar_feather/Rev_2/si/ibis/` as well.
  - SDRAM: get `Alliance-Memory_AS4C32M16SB-7TCN_Ibis.ibs` from Alliance
    Memory and put it in `Asar_feather/Rev_2/si/ibis/` and
    `Zulu_A7_no_pmod/Rev_2/si/ibis/as4c32m16sb/`.
## Licence

See [LICENSE](LICENSE). Except for the third-party material listed there,
this repository, scripts included, is licensed under
[CC BY-SA 3.0 Unported](https://creativecommons.org/licenses/by-sa/3.0/legalcode).
LICENSE also carries the credit and notice for the original work this
design is adapted from; keep it with any copy of the design.

Design references, not files: some circuit choices follow Digilent's Cmod
A7. The SC189 bucks are "Cmod A7 style", the XADC input network is the one
Digilent uses on the Cmod A7, and the SDRAM, microSD and GPIO ball
assignments were first checked against the Cmod A7-35T. No Digilent file is
in this repository, and this licence grants nothing on Digilent's behalf.

Vendor datasheets, vendor simulation models and the AMD/Xilinx pinout file
are not in this repository (`Datasheet/` and `*.ibs` are ignored).
