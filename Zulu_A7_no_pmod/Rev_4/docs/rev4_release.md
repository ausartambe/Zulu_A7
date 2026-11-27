# Zulu_a7_no_pmod Rev 4: PCBWay release (2026-11-27)

Rev 4 is Rev 3 (released 2026-11-24, board MD5 66148256) plus these changes:

- the 3M 2908-05WB-MG microSD socket X3 (`docs/x3_3m.md`);
- the JTAG row under X2 (`docs/jtag_top.md`);
- the DONE LED LD5 and the UART LED LD6 (`docs/done_led.md`, `docs/rxtx_led.md`);
- the LD1-LD4 colour swap (`docs/led_colour_swap.md`);
- the LED labels (`docs/led_labels.md`);
- the routing clean-up (`docs/routing_cleanup.md`). The release was first built on board 1214130c, then rebuilt the
  same day on the cleaned board 64aee8b3. The figures below are those of the rebuilt release; the 1214130c figures are
  given in brackets.

## Title

The board title is now **ZULU A7 2.5**. Rev 4 had kept Rev 3's "2.4", so the two boards could not be told apart in
hand; the owner chose 2.5 before the release. `tools/NoPmodTitle25.pas` changes only the text, not its font, size or
position. Its guard refused to run when the focused board was Rev 3's, which happened while a second Altium instance
was open (see the traps below).

## Board state

| Check | Result |
|---|---|
| Board save | 2026-11-27 12:29:40 after the routing clean-up, MD5 `64aee8b3`, SHA-256 `C0CB80CA...` (title-only board: 08:49:18, MD5 `1214130c`) |
| DRC (12:29:50) | 0 violations, 0 warnings, Component Clearance included (title-only board: 08:57:27, `docs/drc_title_25.drc`) |
| Body gate | PASS: 0 fail, 18 warnings (the set recorded after the JTAG move) |
| Pin-1 / cathode dots | LD5 and LD6 carry their dots (component-owned overlay arcs) |

## Outputs

| Output | When | Notes |
|---|---|---|
| Gerbers | 12:31:11 (first 08:58:13) | Metric, 4:4 format |
| NC drill | 12:31:48 (first 08:58:52) | G85 was off at 08:58 and re-ticked; it was still on at 12:31. One combined set, not split into plated and non-plated |
| Protel netlist | 09:01:03 | 199 components; LD5, LD6, R135, R136 and net FT-RXTX-LED present |
| Schematic PDF | 09:03:11, `Imported zulu_a7.PrjPcb/Zulu_a7_no_pmod_schematic.pdf` | Smart PDF: 7 schematic sheets, no BOM, no OutJob saved |

`tools/fab_facts.py` on the saved board:

- every drill file: 0 missing / 0 extra;
- through vias in SMD pads: only the 2 accepted ones (U2-EP, X4-2);
- holes: JP3/JP4 6 x 1.016 mm and X2 40 x 1.016 mm; X1 has 2 x 0.85 mm holes and the 2 slots; X3 adds no holes;
- via counts:

| Via type | Rev 3 | Rev 4 (1214130c) | Rev 4 released |
|---|---|---|---|
| Through | 315 | 312 | 313 |
| Top-L2 | 351 | 363 | 350 |
| L2-L3 | 311 | 325 | 313 |
| L3-L4 buried | 402 | 409 | 383 |
| L4-L5 | 296 | 310 | 303 |
| L5-Bottom | 317 | 331 | 324 |
| **Total** | **1,992** | **2,050** | **1,986** |

- microvias: 1,290 (1,329);
- via-in-pad sites: 151 -> 162 (163);
- copper to the west edge: 0.498 mm on Top (X3 G1) and 0.508 mm inner/Bottom (JP4 lands).

## Packages

- **Fabrication.** `NO_PMOD_REV_4_PCBWAY_FABRICATION_RELEASE PASS`: 23 entries,
  `fabrication/Zulu_A7_no_pmod_Rev_4_PCBWay_Fabrication_2026-11-27.zip` (SHA-256 `EDC80CEB...`; first build
  `3206DE78...`). The CHANGES paragraph also mentions the routing clean-up.
  - The note (`tools/fab_notes.py`) gains a CHANGES FROM NO-PMOD REV 3 section.
  - The Rev 3 SUPERSEDES section and its only-the-GTO-changed gate were removed: Rev 4 is a new revision.
- **Assembly.** `tools/generate_jlcpcb_assembly.py --assembler pcbway`: `ASSEMBLY_RELEASE PASS`.
  - 70 BOM lines: 69 placed, plus X2 shipped loose.
  - 2 DNS, 192 fitted (36 top, 156 bottom).
  - Against Rev 3 the CPL gains exactly LD5, LD6, R135 and R136; no part was removed and none changed side.
  - ZIP: `assembly/Zulu_A7_no_pmod_Rev_4_PCBWay_Assembly_2026-11-27.zip` (SHA-256 `ADC9B2A5...`; first build
    `5776395C...`). The rebuild's BOM and CPL are byte-identical to the first build. Only the PCB SHA-256 line and
    the via-in-pad count (LD0 lost its orphan in-pad microvia) changed in the notes.

The Rev 3 release files that had been copied into Rev_4 (`assembly/`, `fabrication/`, the schematic PDF) were byte
copies of committed Rev_3 files and were deleted before the build. Rev 3 copies of the three release scripts are in
`backups/*.rev3`. The board illustrations were re-rendered with the 2.5 title.

## Review (2026-11-27)

A four-lens review covered the fab note, the CAM data against the board, the BOM/CPL against the design, and release
hygiene. Each finding was then checked again by a separate verifier. Five wording defects held up; none changes
copper, drills, BOM or CPL. All five are fixed in the generators, and the packages were rebuilt (both PASS):

- **Assembly notes.** They still called JP3/JP4 a "column along the west edge" (Rev 3 wording). They now say one row
  at Y 21.00 under X2 pins 15-20, and `jtag_edge_text()` detects a row.
- **Fab note, C158.** It listed C158 among the moved parts, but C158 is where it was on Rev 3.
- **Fab note, JTAG grid.** It said the JTAG row is "on the X2 2.54 mm grid". The holes are at 2.54 mm pitch, 0.01 mm
  west of the X2 columns, which is harmless; the wording now says so.
- **Fab note, USB pair.** It dated the Top-only USB pair rebuild to "this revision"; it dates from no-PMOD Rev 2.
- **Fab note, designators.** The Rev 4 silkscreen list now says the X3 and R34 designators are no longer printed.

The verifiers rejected two findings:

- The LDP header carries the local project path. Every earlier package has the same header, and it is not personal
  data beyond the account name.
- The PANEL west-edge figure is correct: 0.498 mm, the worst signal layer.

## Traps

- **`open_application` starts a second Altium.** It started a second instance, which restored the workspace with
  Rev 3's project open. Clicks landed in whichever window was on top. That instance also loaded Rev 4 with the old
  title in memory, so a save there would have reverted 2.5. The owner closed it. Before any Altium step, check
  `Get-Process X2`.
- **NC Drill G85 resets** in this project; tick it before every drill export.
- **Smart PDF output-name field.** The `type` action pastes long text through the clipboard, and that silently failed
  here. Type the path in chunks of 10 characters or fewer.
- **Netlist For Project submenu.** Clicking from a scaled screenshot hit "Racal" instead of "Protel". Read the item
  position from a full-resolution screenshot.
