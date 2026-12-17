# Fab B Rev 5: apply plan D (STEMMA QT X5, REV 2.8) in Altium

Prepared 2026-12-15 from `docs/stemma_study.md`, plan D. **APPLIED 2026-12-16: every step run gave
the expected result; board e4569773, DRC 0 / 0, record `docs/rev5_layout.md`.** Step 17, the second CheckRev5D, was not run;
the file comparison of step 20 covers it.
**Added the same day:** `FabB5_TckFix` > **TckFixRev5** (two L3 tracks at JP3-1), save, DRC 0 / 0; board now a904386f. `compare_rev5.py --stage final`
expects these two tracks, 5616 in all, so after a repeat of the recipe run TckFixRev5 before steps 14-15. The text below is the recipe as it was before the run. All commands run from `Zulu_A7_Fab_B/Rev_5`. Positions are in mm from the SW corner, y north.

**The order is fixed: remove copper, ECO, place, add copper.** FT-PWREN#, UART_FT_DTR# and LED2 lose all their copper
first, because the ECO deletes the first two nets and moves LED2 to another ball. Old copper left in place would stay on
pads that then belong to other nets.

## 0. Inputs (check before anything else)

| file | md5 |
|---|---|
| `Imported zulu_a7.PrjPcb/zulu_a7_fab_b.PcbDoc` | `4ab7ce28cb7ca568449b1161e50ce5f9` |
| `tools/route/rev5/stemma/D/plan.json` / `D/spec.json` / `base.json` | `d29641ac` / `06cfc2ac` / `d0cc6615` |

Scripts (ASCII, LF, each with its own `.PrjScr`):

| script | procedure | md5 `.pas` | md5 `.PrjScr` |
|---|---|---|---|
| `tools/FabB5_Remove` | RemoveRev5D | `c8a509ae541b45b288f0aa4cc83c6fbf` | `2dd49b3a` |
| `tools/FabB5_Place` | PlaceRev5D | `e7d873a56cb9de347adf33ba759b5645` | `23958497` |
| `tools/FabBCopper_Rev5D` | CopperRev5D | `7f599119fd9c14aa67878c985a0ebbee` | `70ffe3c1` |
| `tools/FabB5_Title` | TitleRev5 | `a1c2332f02730de628bebe53b6620450` | `c6da6e52` |
| `tools/FabB5_Conn` | RebuildConnRev5 | `d0fb1fbd2276f1c373b2b1d782eeb96e` | `fcc70bde` |
| `tools/FabB5_Check` | CheckRev5D | `17689f70b989451728054300ce1686a3` | `6a2d544a` |

If one md5 differs, do not run that file. Re-create all with `python -B tools/route/rev5/apply/emit_rev5.py --force`.
Altium compiles a `.pas` once per session, so a changed file needs a new name or an Altium restart.

## 1. Altium closed or project closed: install the files

1. **Close the project in Altium** and answer No to any save question. Keep exactly one `X2.EXE`.
2. **Back up the board.**
   ```
   mkdir -p backups
   cp -n "Imported zulu_a7.PrjPcb/zulu_a7_fab_b.PcbDoc" backups/zulu_a7_fab_b.PcbDoc.pre-rev5
   cp -n "Imported zulu_a7.PrjPcb/zulu_a7_fab_b.PrjPcb" backups/zulu_a7_fab_b.PrjPcb.pre-rev5
   python -B tools/route/rev5/apply/compare_rev5.py --stage base --marked
   ```
   Expect `MATCH`: 5725 tracks, 2055 vias, 902 pads, laser 1328 all marked.
3. **Schematic:** `python -B tools/stemma5_sch.py --dir "Imported zulu_a7.PrjPcb" --dry-run`, then the same without
   `--dry-run`. It rewrites sheets 2, 4 and 5 (13383, 2495, 159798 records) and puts the old ones in
   `backups/<sheet>.pre-stemma5`.
4. **Library:** `python -B tools/stemma5_lib.py --dir "Imported zulu_a7.PrjPcb" --dry-run`, then without `--dry-run`. It adds
   the footprint JST-SM04B-SRSS-TB (33 -> 34 footprints) and keeps `backups/zulu_a7.PcbLib.pre-stemma5`.

   Check both: `python -B tools/stemma5_pins_check.py` gives `Rev 5 netlist, used as it is` and `PASS`.
   `python -B tools/param_sync_gate.py` must now **fail** with exactly 6 lines (X5, R137, R138, C169 "schematic only"; JP3 NOTE;
   JP4 NOTE): that is what the ECO has to carry over.
5. **Optional, 1 minute: repeat the offline proof on what is now installed.**
   ```
   cp "Imported zulu_a7.PrjPcb/zulu_a7_fab_b.PcbDoc" "Imported zulu_a7.PrjPcb/zulu_a7.PcbLib" <scratch>/
   python -B tools/route/rev5/apply/prove_rev5.py --pcb <scratch>/zulu_a7_fab_b.PcbDoc --lib <scratch>/zulu_a7.PcbLib --x5lib <scratch>/zulu_a7.PcbLib
   ```
   Expect `PROVE PASS` with 0 failed. (`--model <gate result_model.json>` adds the three comparisons with the gate.)

## 2. Altium, part A: validate, remove copper, ECO

Run scripts with *File > Run Script > Browse > From file*, pick `tools/<name>.PrjScr`, then the procedure named here, never a
helper. Each script refuses unless the focused document is this board. Every dialog starts with one of four forms:

- `<Proc> OK` - go on.
- `Refusing (<Proc>): ... NOTHING was changed` - find the cause in the list. The board is untouched.
- `DO NOT SAVE (<Proc>)` - close the PcbDoc without saving and reopen it.
- `CheckRev5D PASS` / `CheckRev5D FAIL` - read-only.

| # | do | expect |
|---|---|---|
| 1 | Open the project `zulu_a7_fab_b.PrjPcb` and the PcbDoc. **Project > Validate PCB Project** | Messages: no errors. Compare the warnings with the last Rev 4 run; none may name X5, R137, R138, C169, U2-43, U2-60 or a changed net. Look at sheet zulu_a7_2 (X5 group above J1), zulu_a7_4 (red crosses on U2-43 and U2-60) and zulu_a7_5 (M18 = LED2, P19 = I2C-SDA, M19 = I2C-SCL). |
| 2 | Focus the PcbDoc. `FabB5_Remove` > **RemoveRev5D** | `RemoveRev5D OK: removed 243 tracks and 58 vias.` / `before: 5725 tracks, 2055 vias` / `after: 5482 tracks, 1997 vias` |
| 3 | **Design > Import Changes From zulu_a7_fab_b.PrjPcb.** If a dialog says some nets or components could not be matched, let it continue with automatic ECOs. | the ECO window |
| 4 | Tick and untick as in the table below. **Validate Changes**, then **Execute Changes** | a green check on every ticked row, in both columns |
| 5 | **File > Save** (PCB). Save the project if it asks. **Close the PcbDoc.** | |
| 6 | `python -B tools/route/rev5/apply/compare_rev5.py --stage eco --before backups/zulu_a7_fab_b.PcbDoc.pre-rev5` | `MATCH`: 5482 tracks, 1997 vias, 914 pads, 211 components, 209 3D bodies. **A note `n connection objects (rats) saved, normal at this stage` is right here**, see below |
| 7 | `python -B tools/param_sync_gate.py` | `PARAM_SYNC PASS` |

**The ratsnest at step 6.** The board is open on purpose between RemoveRev5D and CopperRev5D, and Altium saves the open
connections in the file (the same save of the Rev 2 ECO on 2026-11-20 held 50). Their nets can only be those whose copper
was removed or that got new pads: BTN, CHAN-CLK, JA1, LED2, PMOD-1 to -4, PMOD-7 to -10, I2C-SDA, I2C-SCL, GND, VCC3V3. Any other
net in that note means that something else is open: stop and look. At `--stage base` and `--stage final` a single
connection object is an error.

**ECO rows to leave ticked**

| group | rows |
|---|---|
| Add Components | X5, R137, R138, C169 (4) |
| Add Nets / Remove Nets | add I2C-SDA, I2C-SCL; remove FT-PWREN#, UART_FT_DTR# |
| Remove Pins From Nets | U1-P19 and U2-60 from FT-PWREN#; U1-M18 and U2-43 from UART_FT_DTR#; U1-M19 from LED2 |
| Add Pins To Nets | U1-P19 to I2C-SDA; U1-M19 to I2C-SCL; U1-M18 to LED2; X5 (6 pins), R137 (2), R138 (2), C169 (2) |
| Add Component Class Members | X5, R137, R138, C169 to class **zulu_a7_2** (4 rows, only these) |
| Change Component Description | U2, JP3, JP4 |
| Change Component Parameters | JP3 NOTE, JP4 NOTE. A GATE or GateName_121 / 122 / 138 row of U1 may appear: tick it. Rows of the four new parts: tick them. |
| Change Net Names | Altium may offer a rename (for example FT-PWREN# -> I2C-SDA) in place of an add plus a remove. That gives the same result. Accept it if the final nets agree; step 6 decides. |

**ECO rows to untick** (seen on this project before):

- Remove Net Classes (10: CFG_FLASH, CLOCKS, JTAG, PWR_RAILS, PWR_SWITCH, SDCARD, SDRAM_ADDR, SDRAM_CTRL, SDRAM_DATA,
  USB_DATA). The width and clearance rules use them.
- Remove Differential Pair USB.
- The 15 design-item ID rows (the old drift: C78, C80, C160-C167, R113-R118), the 4 supply-net voltage rows and any other
  rule row.
- Add Component Class Members of the **old** parts U7, LD5, LD6, R135, R136 (5 rows; these parts are in no sheet class on the
  live board). Ticking one is harmless electrically, but step 6 then reports a class mismatch.
- Adding or removing a whole component class, and any room row.
- **Any footprint change**, above all JP3 / JP4. Never run Tools > Update From PCB Libraries on JP3 / JP4: the pads on the
  board differ from the library pattern.

**Stop, execute nothing,** if the ECO wants to remove a component, change the net of BTN or of any PMOD-* / JA* pin, or cannot
find the footprint JST-SM04B-SRSS-TB.

**If step 6 reports a pad without its net** (this happened once on this project: the ECO said executed, the file kept
"no net"): reopen the PcbDoc, run the ECO again with the same ticks, save, close, compare again. Do not go on until
`MATCH` (notes are not errors). If `--before` reports a lost class, rule or pair: roll back (section 4) and repeat the ECO.
If a second ECO still leaves a pad without its net, do not loop: set it with a small new script (`P.BeginModify; P.Net := N;
N.AddPCBObject(P); P.EndModify`, the pattern of `X2PowerPins.pas`), save, close, reopen and compare again.

## 3. Altium, part B: place, copper, title, repour, check

Reopen the PcbDoc. Do not save before step 14.

| # | do | expect |
|---|---|---|
| 8 | `FabB5_Place` > **PlaceRev5D** | `PlaceRev5D OK: 6 parts placed; 31 of 31 pads within 0.001 mm with their nets; dots J1 (62.1300, 21.5900), X5 (62.1050, 2.4500); designators and comments hidden; one 3D body each; X5 rotation 90; R137 rotation 90; R138 rotation 0; C169 rotation 90; J1 rotation 90; R26 rotation 0; after: 5482 tracks, 1997 vias` |
| 9 | `FabBCopper_Rev5D` > **CopperRev5D** | `CopperRev5D OK: placed 29 vias and 132 tracks on 16 nets.` / `copper: 132 of 132 added tracks and 29 of 29 added vias found; 243 + 58 removal keys checked absent` / `after: 5614 tracks, 2026 vias` |
| 10 | `FabB5_Title` > **TitleRev5** | `TitleRev5 OK.` / `before REV 2.7: x 42.352..49.150 y 14.975..16.275` / `after REV 2.8:` the same box, within 0.03 |
| 11 | **Tools > Polygon Pours > Repour All** | both planes; new antipads at J1's 12 holes and the changed vias |
| 12 | `FabB5_Conn` > **RebuildConnRev5** | `RebuildConn: removed n connection objects; 0 remain after re-analysis.` Log: `tools/route/rev5/apply/connections_after_rev5.txt`. A survivor is a real open: do not save. |
| 13 | `FabB5_Check` > **CheckRev5D** | `CheckRev5D PASS: 6 parts placed, 32 of 32 pads in place ... ZULU A7 and REV 2.8; 132 added tracks + 29 added vias present once, 243 + 58 removed absent, 52 via sites as planned; 5614 tracks, 2026 vias.` |
| 14 | **File > Save**, **close** the PcbDoc | |
| 15 | `python -B tools/route/rev5/apply/compare_rev5.py --stage final --before backups/zulu_a7_fab_b.PcbDoc.pre-rev5` | `MATCH`: 5614 tracks, 2026 vias, 914 pads, 211 components, 209 3D bodies; marks below 1312 are normal here |
| 16 | mark the lasers (below) | `marked n of 1312 ...`, then `verified 1312 Altium microvia record(s)` |
| 17 | Reopen. **CheckRev5D** again | PASS |
| 18 | **Tools > Design Rule Check**, Batch, **Component Clearance ticked**, the same 32 rules as `docs/drc_rev4_j1.drc` | 0 violations, 0 warnings. Copy the report to `docs/drc_rev5.drc`. |
| 19 | Close. If Altium offers to save, save and repeat the `--verify` line below | |
| 20 | `python -B tools/route/rev5/apply/compare_rev5.py --stage final --marked --before backups/zulu_a7_fab_b.PcbDoc.pre-rev5` | `MATCH`, microvia marks 1312 |

**Step 16**

```
python -B tools/mark_microvias.py "Imported zulu_a7.PrjPcb/zulu_a7_fab_b.PcbDoc" --laser 0.30/0.15 --expect 1312
python -B tools/mark_microvias.py "Imported zulu_a7.PrjPcb/zulu_a7_fab_b.PcbDoc" --laser 0.30/0.15 --expect 1312 --verify
mv "Imported zulu_a7.PrjPcb/zulu_a7_fab_b.PcbDoc.pre-microvia" backups/zulu_a7_fab_b.PcbDoc.pre-microvia-rev5
```

It should mark 20 new lasers. If it says `REFUSED: found N`, do not force it.

| type | base | removed | added | Rev 5 |
|---|---|---|---|---|
| laser Top - L2-GND | 358 | 10 | 8 | **356** |
| laser L2-GND - L3-SIG | 316 | 10 | 8 | **314** |
| laser L4-SIG - L5-VCC3V3 | 319 | 8 | 2 | **313** |
| laser L5-VCC3V3 - Bottom | 335 | 8 | 2 | **329** |
| all laser 0.30/0.15 | 1328 | 36 | 20 | **1312** |
| buried L3 - L4 0.27/0.15 | 406 | 18 | 2 | **390** |
| through 0.35/0.20 | 321 | 4 | 7 | **324** |

**DRC: the tight spots of this step** (gate, not yet Altium)

| spot | value | rule |
|---|---|---|
| I2C-SCL L2-L3 laser (52.00, 11.15) to CHAN11 on L3; I2C-SCL laser (55.70, 13.30) to CHAN-CLK on L3 | 0.0947 | 0.09 |
| BTN to I2C-SDA / I2C-SCL on L3 near (53, 12) | 0.0974 | 0.09 |
| X5 tab pads to the east edge | 0.40 | 0.40 is the study's own limit; the board has no Altium rule for it |
| new hole to hole | 0.257 | 0.24 |
| R138 body to J1 body | 0.34 | 0.254 |
| X5 pin-1 dot and silk lines to the mask openings of X5's own pads (0.05 expansion) | 0.275 | 0.254 |

If the DRC is not 0, do not release.

**After the DRC, still outside Altium**

1. Merge the X5 entries of the three `*.proposed.json` files in this folder into `tools/body_heights.json`,
   `tools/body_mech.json` and `tools/mating.json`. Only do this now: before the board carries X5 the body gate fails on
   "body_mech.json X5 is not on the board".
2. `python -B tools/release_body_gate.py`: expect 0 fail, 18 warn (as Rev 4). `python -B tools/mating_gate.py`: expect 0 fail,
   0 warn; X5 mates east, its face 0.60 inside the edge. Both results were predicted with the proposed tables.
3. The release tools (notes, BOM, CPL, title texts, fab facts) are not part of this recipe.

## 4. Rollback

**Nothing saved yet:** close the PcbDoc without saving.

**After a save:** close the project, then
```
cp backups/zulu_a7_fab_b.PcbDoc.pre-rev5 "Imported zulu_a7.PrjPcb/zulu_a7_fab_b.PcbDoc"
for n in 2 4 5; do cp backups/zulu_a7_$n.SchDoc.pre-stemma5 "Imported zulu_a7.PrjPcb/zulu_a7_$n.SchDoc"; done
cp backups/zulu_a7.PcbLib.pre-stemma5 "Imported zulu_a7.PrjPcb/zulu_a7.PcbLib"
python -B tools/route/rev5/apply/compare_rev5.py --stage base --marked
```
Expect `MATCH` and md5 `4ab7ce28`. Restore the board alone if only the PCB part failed. A second run of `stemma5_sch.py` or
`stemma5_lib.py` after a full rollback stops on its existing backup files; move those away first.

## 5. What is proven, and what is not

`prove_rev5.py` (result: `prove_rev5.json`) without Altium:

- The tables read back from the `.pas` files equal `plan.json`, as multisets.
- On a byte copy of the live PcbDoc each of the 243 + 58 removal keys selects exactly one object, and no added key exists.
  Removed and added together give the gate's result model: every track, via and pad.
- The six files parse completely and use no API name that an earlier `.pas` of this repository does not use.
- `sim_altium.py` runs the scripts on a mock board filled from the PcbDoc: the whole sequence ends in PASS, and 16 wrong
  situations (wrong board, wrong order, run twice, incomplete ECO, missing net, duplicate key, lost via, missing 3D
  body) are refused or reported. It was calibrated with `FabB4_J1Check`, which gives the same PASS on the mock as in
  Altium.
- `compare_rev5.py` is run on the simulated board at every stage: `MATCH` at base, removed, eco and final, also with the saved
  ratsnest at removed and eco and with the four class rows ticked; `MISMATCH` with one open connection at base or final, and
  with U7 added to its class. Its ratsnest reader and its `--before` comparison were also run on real saves of earlier ECOs
  (Rev 2 on 2026-11-20 and 2026-11-28, no-PMOD Rev 4 on 2026-11-25 and -26).

**Only Altium can show:** the ECO itself and which rows it offers; that the ECO brings the library 3D bodies (it did for
the four LED parts on 2026-11-28, and PlaceRev5D checks it); the REV 2.8 text box (the '8' and '7' strokes have the same
width and height on the Rev 4 Gerbers); the repour; and the DRC.

**3D bodies need no script.** R0201 (0.26 mm high), C0201 (0.33 mm) and JST-SM04B-SRSS-TB (2.95 mm) each carry one extruded
body in the library.
