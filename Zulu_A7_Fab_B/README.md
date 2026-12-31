# Zulu A7 Fab B

FPGA board with a Pmod connector, six layers, HDI. `Rev_1`, `Rev_1_1` and `Rev_1_2` are 69.85 x 25.40 mm, `Rev_1_3` and later 68.58 x 25.40 mm (2.70 x 1.00 in).
Each folder is a complete Altium project: schematics, PCB, library, documents and tools. Work on the newest folder, `Rev_2`; the older ones stay
as they were released.

**The folders were renamed on 2026-12-30.** Documents and scripts inside them still use the old numbers, so "Rev 2" in an older text is the
folder `Rev_1_1`. The PCBWay files of `Rev_2` are named Rev_2 as well; those of the older folders keep their old number.

**Two sets of PCBWay files are named Rev_2. Look at the date:** `Zulu_A7_Fab_B_Rev_2_PCBWay_..._2026-12-30.zip` in `Rev_2` is the newest board,
`Zulu_A7_Fab_B_Rev_2_PCBWay_..._2026-12-07.zip` in `Rev_1_1` is an old one (ZULU A7 2.2).

| Folder | Old name | Printed on the board | What is new | PCBWay files |
|---|---|---|---|---|
| `Rev_1` | same | ZULU A7 2.0 | LTC3556 power supply and charger | 2026-11-11. Do not order: the microSD opening faces into the board |
| `Rev_1_1` | Rev_2 | ZULU A7 2.2 | FT2232HQ, series resistors on the SDRAM data lines, DONE and UART LEDs, 3M microSD, Pmod pin order as on the schematic | 2026-12-07 |
| `Rev_1_2` | Rev_3 | ZULU A7 / REV 2.6 | USB connector between header pins 9 and 10, battery connector between 29 and 30. Only here: all other revisions from `Rev_1_1` on have them between 10 and 11, 30 and 31 | 2026-12-10 |
| `Rev_1_3` | Rev_4 | ZULU A7 / REV 2.7 | Based on `Rev_1_1`. JTAG row above the microSD, 2.70 in outline | 2026-12-11 |
| `Rev_1_4` | Rev_5 | ZULU A7 / REV 2.8 | STEMMA QT connector X5 | none |
| `Rev_1_5` | Rev_6 | ZULU A7 / REV 2.9 | lower microSD socket (Molex 503398-1892), blue DONE LED | none |
| `Rev_2` | Rev_7 | ZULU A7 / REV 2.0 | routing redrawn on a 45-degree grid, ground fill, wider supply copper, connector names, dimensions on the layout, six fiducials, schematic sheets redrawn | 2026-12-30, not ordered yet |

The files here hold no test result from a built board of any revision. `docs/revN_layout.md` (N is the old number) in `Rev_1_1` and
later says what changed and what was checked; for `Rev_1` see `Rev_1/docs/ltc3556.md`.

The printed revisions are not in order of time. Do not mix up `Rev_2` (ZULU A7 on Top, REV 2.0 on the Bottom) and `Rev_1` (ZULU A7 2.0 in one line on Top).

**Open point of `Rev_1_1` to `Rev_1_5`:** two rows of 0603 capacitors stand 0.10 mm apart with no solder mask between them, a 3.3 V row beside a
1.0 V row. Ask the assembler to inspect that place, or use `Rev_2`.
