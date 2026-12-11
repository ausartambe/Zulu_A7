# Fab B Rev 2: X3 Hirose DM3D-SF -> 3M 2908-05WB-MG (card mouth WEST): placement, footprint, scripts, routing base

Prepared 2026-12-03. Nothing here touches a PcbDoc or PcbLib.

- **TARGET:** `Zulu_A7_Fab_B/Rev_2`, board `zulu_a7_fab_b.PcbDoc` md5 `f3a2a8a86630771a5fa425d7240db874`, the same as
  origin/master ef21493.
- **SOURCE:** `Zulu_A7_no_pmod/Rev_4`, final board md5 `f13a8769`, library `zulu_a7.PcbLib` md5 `9cf6d3d5`. It was
  read and never modified.

**The problem.** TARGET's X3 (DM3D-SF, at (8.80, 12.475), rotation 90) has its card mouth facing EAST, into BTN, the
LEDs and U2, with its contact tails on the mouth side.

**The fix (owner decision).** Use the 3M push-push socket exactly as on no-PMOD Rev 4, with the mouth at the west
edge. No extra decoupling capacitors.

## Placement (`../placement.json`, picture `docs/x3_3m_placement.png`)

| part | before | after | why |
|---|---|---|---|
| X3 | DM3D-SF (8.799998, 12.475007) rot 90 | **3M-2908-05WB-MG (8.900, 12.700) rot 90**, Top | This is the Rev 4 final placement: footprint +Y (mouth) becomes board -X. G1 copper sits 0.50 mm from the edge (the V-score rule is >= 0.40). The lock-housing face is at x 0.80, so a locked card stands 0.80 mm proud, an ejected one 4.60 mm, and the pushed-in end sits 0.10 mm inside the edge. Any further west breaks the 0.40 mm edge rule. |
| BTN | PTS810 (18.000030, 12.920025) rot 90 | **(18.475030, 12.920025)**, +0.475 mm x | Rev 4's resolution for this exact layout. TARGET's BTN/C158/LD0-LD5/R135 sit where Rev 4's sat before the owner asked for BTN to be centred. At 18.00 the BTN body would be 0.40 mm from the shell and 0.10 mm from G3 copper (the fillet would sit under the body edge). At 18.475 those gaps are 0.875 / 0.575 mm. |
| C158, R135, LD0-LD5, U2, X4, X2, bottom parts | unchanged | unchanged | all checked, see below |

- **X3 pads after the move.** Contacts 1-8 at x 5.10-5.70 (pin 1 SD-DAT2 at (5.30, 10.76), the SOUTH end; pin 8 at
  (5.30, 18.46)). G1 (1.45, 6.10), G2 (2.45, 19.25), G3 (15.60, 11.95), G4 (15.60, 17.65). All four G pads are GND.
- **Bodies.** The main body is x 1.80..16.00, y 5.70..19.70. The lock housing is x 0.80..1.80, y 5.70..10.10. Both
  are 1.85 mm high.
- **Nearest clearances (`placement.json` clearances):**
  - Top bodies and pads:
    - BTN body to R135: 0.305 mm, the same as Rev 4 (Component Clearance is 0.254).
    - BTN body to X3-G3: 0.575 mm.
    - BTN body to the LD anodes: 0.875 mm.
    - X3 body to BTN body: 0.875 mm.
    - X3 body to C158: 1.95 mm.
  - New pad copper to other Top pads: at least 0.505 mm (BTN-4 to R135-2).
  - The X2 rows (y <= 2.03 and >= 23.37) clear the X3 body (y 5.70..19.70) by more than 3.6 mm.
  - The west-edge VCC1V8 run is on L3 at y 23.05, north of the strip, and is untouched.
- **Designators.**
  - X3: visible, moved to (4.50, 20.20) rot 0, Rev 4's anchor. Left where it is, it would sit on G2. At the new spot it
    is 0.25 mm above the strip and about 0.8 mm below the X2 label row.
  - BTN: follows its part, (16.9335, 9.0678) -> (17.4085, 9.0678). Its vertical gap to the "LD0" label (0.28 mm) is
    unchanged. The two texts now start 1.2 mm apart instead of 1.7 mm, but they are on different rows.
- **Card.** It is 11.0 mm wide and occupies board y 8.45..19.45. Nothing else is in its path west of the mouth.

### Variant: BTN left at 18.00 (`prep.py --keep-btn`, scratch only)

This rips 41 tracks + 30 vias and leaves 26 opens on 12 nets. The default rips 49 + 36 and leaves 31 opens on 15 nets.
Centring BTN costs 5 connections: CHAN21, N$BTN x2, PWR_PGOODALL and the BTN-2 VCC3V3 tie.

## Footprint into TARGET's `zulu_a7.PcbLib`

`../lib_add_x3_3m.py` copies the `3M-2908-05WB-MG` storage verbatim from Rev 4's library. It uses the same OLE
storage-copy method as Rev 4's `tools/lib_add_x5.py`, which was used on no-PMOD Rev 3 for X5, whose ECO then placed
it.

**Safeguards:**
- It reads a temporary copy of Rev 4's library and checks that the copy's md5 is `9cf6d3d5`.
- It refuses if the footprint is already present or if the library is open in Altium.
- It writes `backups/zulu_a7.PcbLib.pre-x3-3m`.
- Afterwards it proves that the 8 copied streams are byte-identical to Rev 4's and that every other stream is
  unchanged.

**Dry run (scratch copy of TARGET's library):**
- Result: 33 footprints; every check True.
- Running it a second time is REFUSED.
- KiCad 10 reads the merged library and gives the same 12 pads, 6 overlay lines and 4 Mechanical 3 lines as Rev 4's
  library.
- TARGET's library is untouched (md5 `04247a33`).

**What the footprint does not carry:**
- No 3D body: PcbLib scripts cannot add one, so `tools/FabB_X3Body.pas` adds it on the board.
- No keepout: `tools/FabB_X3Keepout2.pas` adds board-level fills.

**Fallback (GUI):** File > Open a COPY of Rev 4's `zulu_a7.PcbLib`. In the PCB Library panel, right-click
3M-2908-05WB-MG > Copy. Then in TARGET's `zulu_a7.PcbLib` footprint list, right-click > Paste, and save.

## Altium order (owner GUI + Run Script; save/close/reopen where noted)

0. Back up the board to `backups/zulu_a7_fab_b.PcbDoc.pre-x3-3m`.
1. Close `zulu_a7.PcbLib` in Altium, then run `python tools/route/x3_3m/lib_add_x3_3m.py`. It must exit 0 with every
   check True. Reopen the library and check that the footprint is there with 12 pads.
2. **Schematic:** sheet 3 X3 to 3M, porting Rev 4's `x3_3m_sheet3.py` / `x3_3m_sheet3_notes.py`. Pins are 1-8 and
   G1-G4, with A/B gone. The footprint is `3M-2908-05WB-MG`. This is not part of this prep.
3. **ECO** (Design > Update PCB):
   1. Disable All.
   2. Enable only X3's rows: footprint change, comment/parameters and pin removals.
   3. Execute.
   4. Save, close and reopen.

   The swap keeps the Hirose origin (8.80, 12.475) and rotation 90.
4. Run `tools/FabB_X3Place.PrjScr`, procedure X3Place.
   - **Preconditions** (nothing moves unless all hold):
     - X3 = 3M with 12 pads, every net, every pad at its post-ECO place within 0.002 mm.
     - BTN with its 4 pads at its place.
     - C158 and R135 at their places.
   - **Changes:**
     - Moves X3 to (8.900, 12.700) and BTN to (18.475030, 12.920025).
     - X3 designator at (4.50, 20.20); comment hidden.
     - BTN designator +0.475 mm.
   - **Afterwards:** re-measures 16 pads (0.001 mm) and both designators. Any miss means DO NOT SAVE.
5. Run `tools/FabB_X3Body.PrjScr`, procedure X3Body.
   - Adds the main body (1.80..16.00 x 5.70..19.70) and the lock housing (0.80..1.80 x 5.70..10.10), 1.85 mm,
     Mechanical 13, Top.
   - If one leftover body exists, it replaces it. If both bodies are already there, it changes nothing.
   - Checks that BTN's body followed BTN (16.875..20.075 x 10.82..15.02).
6. The routers' copper script: `emit_delta.py <plan> <Name>` produces `FabBCopper_<Name>.pas`.
7. Run `tools/FabB_X3Keepout2.PrjScr`, procedure X3Keepout (the first FabB_X3Keepout refused on X3's own G2 pad; see docs/x3_3m.md).
   - Adds 9 Top keep-out fills: the strip and 8 slots (boxes below).
   - Refuses if any Top copper is within 0.09 mm of a box, or if the fills already exist.
   - Afterwards, check Via / Track / Copper / SMD Pad / TH Pad in the Properties panel.
8. Finish:
   1. Repour All.
   2. Run `FabB_RebuildConnR2.pas`.
   3. Save and close.
   4. Run `mark_microvias.py --expect N`.
   5. Reopen and run DRC with Component Clearance on.
   6. Run route_model and re-read checks.
   7. Run `release_body_gate.py`.

The three `.pas` files are GENERATED by `../emit_x3_scripts.py` from `../placement.json` and `keepouts.json`.
- They guard on the path built with Chr(92), `\Zulu_A7_Fab_B\Rev_2\Imported zulu_a7.PrjPcb\zulu_a7_fab_b.PcbDoc`, plus
  the board file name.
- They use only API names already proven on this board: FabB_SyncPlace / SyncBodies / DumpCopper / LedPlace, and
  Rev 4's NoPmodX3Body / Tab.
- There are no arrays, Sqrt or Trunc in them.
- None of them has been run: Altium was not driven.

## Bodies (task item 4)

`tools/body_mech.json`:
- X3 is now Rev 4's entry verbatim: `off` [1.3, 0.3, -0.3, -0.25], `extra` [[0.3, 0.3, 1.3, 4.7]] and its `_note`,
  plus `pattern: 3M-2908-05WB-MG`.
- The DM3D-SF entry is kept in `../body_mech.pre-x3-3m.json`.

`tools/body_heights.json`:
- Adds `3M-2908-05WB-MG: 1.85` and Rev 4's parts[] record.
- DM3D-SF is kept, as on Rev 4.
- The original formatting is preserved. The diff is only these additions plus the `_note` sentence.

**Gaps:**
- **body_check.py does not read `extra`.** TARGET's `tools/body_check.py` ignores `extra`, so it does not see the lock
  housing. Rev 4's 3-line addition is in `../body_check_extra.patch`. It was not applied, because body_check.py is not
  a file this task may change. Apply it so that the release gate checks the housing.
- **Until the board changes, the gate fails X3.** The gate now fails X3 on the CURRENT board (footprint DM3D-SF has no
  body model). That is intended: it can only pass after the swap.

**Gate results on the PREDICTED board** (`body_gate.json`: base_new pads plus predicted comps, `scripts/placement.py`):

| model | fail | warn | new warnings |
|---|---|---|---|
| current board | 0 | 15 | - |
| predicted, stock body_check | 0 | 15 | 0 |
| predicted, with the extra-box patch (scratch copy) | 0 | 15 | 0 |

The 15 warnings are the pre-existing bottom X2 / U7 ones. With the patch, X3's bodies are
[1.8, 5.7, 16.0, 19.7] and [0.8, 5.7, 1.8, 10.1].

## Routing base (`scripts/prep.py`)

| file | what |
|---|---|
| `base_cur.json` | TARGET now, from `tools/route_model.py` (KiCad 10) on a copy of the f3a2a8a8 board: 904 pads, 5684 tracks, 2042 vias. It equals the 2026-11-28 release_gate model. |
| `base_new.json` | The board after the ECO + FabB_X3Place, before any copper change: X3's 14 Hirose pads become the 12 3M pads (Rev 4's board pads verbatim, asserted against the footprint geometry and TARGET's nets) and BTN's pads move +0.475 mm. 902 pads; copper = base_cur. **Apply/compose plans against this.** |
| `conflicts.json` | Every existing object that must go, with its reasons. Also the partial-route copper left dangling after the rip, and the 67 pre-existing copper objects closer than 0.40 mm to the edge (X2 breakouts along the long edges, min 0.262 mm). Those are reported only; none is in the X3 zone. |
| `rip.json` | The minimal rip set, relative to the current board copper (emit keys): **49 tracks + 36 vias**, `tracks: [] vias: [] moves: []`. Placement is FabB_X3Place's job, so moves stay EMPTY: compose_plan would otherwise shift base_new's pads twice. |
| `after_rip_noko.json` | base_new - rip (pure board model) |
| **`after_rip.json`** | **ROUTER START MODEL** = after_rip_noko + 11 keepout pads (`ref 'KO'`, net ''): 913 pads. |
| `keepouts.json` | The keepout boxes. `board_keepout: true` marks the 9 boxes FabB_X3Keepout2 draws. |
| `opens.json` | Open connections after the rip: islands, pads, planar gaps. Also the opens of base_cur (0) and base_new (11). |
| `check_base.json` | Full-board exact DRC (rev2 judge, router rules + SDRAM-D0..15) and through-via-in-SMD-pad audit, below. |
| `body_gate.json`, `comps_cur.json`, `comps_new.json` | The body gate inputs and results. |

### Keepouts (board frame, mm)

| name | box | layer | rule |
|---|---|---|---|
| X3STRIP | 3.50..16.30 x 19.35..19.95 | Top | 3M prohibition area, x 3.40..16.30 (TS-2197-02 sheet 3). The fill starts 0.10 mm east of G2. |
| SLOT1..8 | x 9.45..12.95 (SLOT2 ..13.35), y = contact y +- 0.33 | Top | Open contact-spring slots, see the note below. |
| G1RING / G2RING | G1/G2 pads grown 0.54 | L5-VCC3V3 | Through vias >= 0.63 mm from G1/G2. This blocks through vias (and L5 microvias) only. Top-L2 lasers in or next to G pads stay allowed, so Top GND copper can reach the pads. |

**Slot geometry.** The slots are not dimensioned in the datasheet. They were measured on the sheet 2 bottom-view vector
drawing: 7.414 pt/mm from the 14.00 width and the 1.10 pitch. The outline is 0.60-0.62 wide and runs from footprint
Y -0.59 to -4.02 (pin 2 to -4.43), centred on each contact. About 0.03 mm is added for drawing tolerance.

**Correction (review and fix check, 2026-12-03):** the rear edge was taken at the 403.92 pt shell line; 3M's own
dimensions start at 405.06 pt. On that datum each slot's closed outline runs from its mouth line (355.80 pt) at board
x 9.356, not 9.45, to the apex of its rounded tip cap (380.94 pt) at x 12.75 (slot 2: 13.15), so the boxes are 0.09 mm
short at the mouth and over-cover the tip by about 0.20 mm. A re-route that starts the boxes at x 9.30 must also
re-route the Top copper of SD-CLK, LD4_A, SD-CMD, SD-DAT2 and SD-DAT3 near x 9.1-9.4 (8 objects inside the 0.09 mm
clearance), or FabB_X3Keepout2 refuses. prep.py writes the full text into `keepouts.json` (`_correction_2026_12_03`,
from `SLOT_CORRECTION`); see docs/x3_3m.md "Review". **Decided 2026-12-03: the owner accepted the board as released;
no re-route.**

Cross-check: Rev 4's review found "two VU through vias and a VU stub under the slots of pins 1-2". TARGET has the
same VU vias, at (11.075, 11.65) and (11.925, 10.825), and they fall in SLOT2 and SLOT1.

The rip criterion for the Top boxes is Altium's: copper within 0.09 mm (the Clearance rule) of a box.

### Rip: what and why (`conflicts.json` has every item)

| net | ripped | reason |
|---|---|---|
| USB5V0 | 5 Top tracks (0.20 mm) | It crossed the new contacts 1-6 and slots 6-8. |
| VU | 10 Top tracks (0.40 mm), 3 through vias, 1 five-via laser column (8 vias) | Contact 1 clearance, slots 1-2. These are Rev 4's "VU vias under the springs". |
| LD4_A | 7 Top tracks | Contacts 4-5, slot 6, G4. |
| PWR_CHRG | 3 Top tracks + 1 Top-L2/L2-L3 stack | Slots 1-3. |
| GND | 4 through vias, 5 Top-L2 lasers, 1 track | (0.575, 6.2) is in G1 and 0.40 from the edge. (4.80, 16.60) is a same-net through via in contact 6. (4.60, 18.425) and (6.05, 16.875) are other-net clearance to contacts 7/8. The other 5 are old Hirose G-pad lasers. These were the GND vias of C78, C161, C168 and C149 (bottom). |
| SD-CMD, SD-DAT0..3, SD-CLK | 15 tracks, 9 vias | Feeders of the old Hirose pads (x 14.15), G3 clearance, slot 1/4 lasers. |
| VCC3V3 | 1 track, 2 four-via stacks | The old X3-4 tie (in slot 2) and the old BTN-2 tie. |
| N$BTN, PWR_PGOODALL, CHAN21 | 3 + 3 + 1 tracks | BTN feeders and BTN-1/2 clearance. These come from the BTN centring. |

There are 7 through vias in the rip.

**After the rip:**
- No copper is left at a Top keepout or in a G ring.
- 0 through vias in any SMD pad. base_new had 4.
- Full-board DRC: 34 against 34 on base_cur, 0 NEW. base_new alone had 25 new. The 34 are model artefacts already on
  the DRC-clean board.
- The rip leaves 282 tracks + 88 vias as partial routes: dead-ended branches of the opened nets. compose_plan prunes
  whatever the routers do not reuse.

### Job: 31 open connections on 15 nets

TARGET needs 31 connections; Rev 4 re-routed 38. Gaps are planar mm between islands.

| net | opens | islands |
|---|---|---|
| GND | 9 | Plane / X3-6, G1, G2, G3, G4 (needs Top-L2 lasers, allowed in pad) / C168-1, C161-1, C149-1, C78-1 (bottom, need through vias) |
| VU | 3 | U7/U8/C149 group / L8-2, U8-24, C147, C78 group / C160, U8-11/18, X2-22 group / C148-2 |
| VCC3V3 | 2 | X3-4 / BTN-2 (both need a tie to the L5 pour) |
| SD-CMD, SD-DAT0, SD-DAT2, SD-DAT3 | 2 each | U1 side / R34 or R35 side / X3 contact |
| N$BTN | 2 | R85/R86 side / BTN-3 / BTN-4 |
| SD-CLK, SD-DAT1 | 1 each | U1 side / X3 contact (SD-CLK gap 11.8 mm) |
| USB5V0 | 1 | X1-1 side / U8-25 + C150 side (gap 10.9 mm) |
| LD4_A | 1 | R108-2 (bottom, x 3.2) / LD4-A (gap 18 mm) |
| PWR_CHRG | 1 | U8-21 / LD4-K |
| PWR_PGOODALL | 1 | U8-15 + R107 / LD3-A |
| CHAN21 | 1 | X2-31 / U1-U15 |

**Router settings** (in-process, as `tools/route/sync/A/router_a.py`):
- `R.SDRAM |= SDRAM-D0..15`.
- The through-via-in-SMD-pad mask. KO pads count as SMD pads there too, which is fine.
- The hole-to-hole blocker.
- **`R.EDGE = 0.40`.** router.py's default is 0.30.
- Power nets are Top/Bottom only, as in router.py.

**Widths and power integrity:**
- **VU:** the PowerPath output carries about 1 A (2 A inductor peak). Re-route it at >= 0.40 mm (`--widths`
  VU [0.40, ...]) with >= 2 through vias per layer change, as the ripped copper had.
- **USB5V0:** keep >= 0.20 mm; the ripped segments were all 0.20 mm Top, 15.6 mm of them.
- **Bottom GND vias:** put the new GND through vias of C149 (VIN1 bypass), C161, C168 and C78 (VU bulk) within about
  0.5 mm of their pads. They are in the LTC3556 input/output loops.
- **X3 G pads:** take two Top-L2 lasers per G pad. G1/G2 are the load-bearing lock joints.

**Judge after routing** (TARGET tools):
- `compose_plan.py base_new.json rip.json <route> <plan>`. Moves are empty.
- `route_check.py <plan> base_new.json`.
- rev2 judge: full DRC NEW = 0 against base_cur.
- No Top copper within 0.09 mm of a Top keepout box.
- No through via closer than 0.63 mm to G1/G2 (land edge).
- 0 through vias in SMD pads.
- New copper at least 0.40 mm from the edge.
- `prune_stubs` 0, `route_conn` 0, `widthcheck`.

## Not verified

- **Scripts not run.** None of the Altium scripts has been run; the ECO footprint swap's behaviour (origin kept) is
  taken from Rev 4's record. FabB_X3Place refuses if it differs.
- **Slot geometry is measured.** It comes from a drawing, not from a dimension. Uncertainty is about +-0.05 mm.
- **Pads modelled as boxes.** route_model reads every pad as its bounding box, so rounded or rotated pads are treated
  conservatively.
- **Lock housing not gated yet.** It is checked only with the body_check patch.
- **Out of scope:** the schematic change and the release (fab notes, BOM/CPL, Gerbers).
