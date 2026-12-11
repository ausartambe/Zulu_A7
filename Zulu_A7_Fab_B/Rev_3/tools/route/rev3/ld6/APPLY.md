# Fab B Rev 3: apply the LD6 move (prepared 2026-12-10, NOT run)

**What this applies:** `final/final_plan.json` (planner C, md5 `39a5951b`) plus the LD6/R136 placement and LD6 silk,
on `Zulu_A7_Fab_B/Rev_3/Imported zulu_a7.PrjPcb/zulu_a7_fab_b.PcbDoc`. The reasons are in `DECISION.md`.

- **Owner's request:** "LD6 only, keep U2". U2, the schematic and the netlist do not change.
- **Path guard:** every Altium script below refuses unless the focused document's path ends with
  `\Zulu_A7_Fab_B\Rev_3\Imported zulu_a7.PrjPcb\zulu_a7_fab_b.PcbDoc` (case-insensitive).
- **Preconditions first:** each script checks all of its preconditions before it changes anything. "Refusing" means
  nothing changed.
- **DO NOT SAVE:** if a check fails after a change, the script shows **DO NOT SAVE**. Close the PcbDoc without saving,
  reopen it, and start again at step 1.
- **New names:** all script file and procedure names are new, because Altium caches compiled `.pas` by file name.
- **Commands:** run from `Zulu_A7_Fab_B/Rev_3`. Always pass `-B` to python.

## 0. Before Altium

1. **Check the board** is the released one.
   `md5sum "Imported zulu_a7.PrjPcb/zulu_a7_fab_b.PcbDoc"` must print **`5482fda227a01d7fcce53c3bcf4cffd1`**.
   `python -B tools/mark_microvias.py "Imported zulu_a7.PrjPcb/zulu_a7_fab_b.PcbDoc" --laser 0.30/0.15 --expect 1337 --verify`
   must print "verified 1337". Both were measured on 2026-12-10.
2. **Clear the backup name.** If `Imported zulu_a7.PrjPcb/zulu_a7_fab_b.PcbDoc.pre-microvia` exists, rename it to
   `zulu_a7_fab_b.PcbDoc.pre-microvia-pre-ld6`.
   - This plan adds 2 microvias, so mark_microvias will write, and it refuses while a `.pre-microvia` exists.
   - No `.pre-microvia` existed on 2026-12-10. `.pre-microvia-rev3a` is a different name and stays.
3. **Back up the board.** Copy the PcbDoc to `backups/zulu_a7_fab_b.PcbDoc.pre-ld6`. That name is new.
4. **Back up the fab facts.** Copy `tools/fab_facts.json` (the 5482fda2 report) to
   `backups/fab_facts.json.rev3-5482fda2`. `fab_facts.py` overwrites it in step 5.
5. **Optional: confirm the scripts are current.** Regenerate them; neither command touches the board.
   ```
   python -B tools/route/rev3/ld6/final/emit_ld6_copper.py --force    # "read back: 5 RT + 6 RV keys, 4 V + 24 T calls == final_plan.json; guard ENDS-WITH; 0 undeclared routines"
   python -B tools/route/rev3/ld6/final/emit_ld6_scripts.py --force   # "read-back: OK, 0 problems"
   ```
   Expected md5s:

   | file | md5 |
   |---|---|
   | `FabB3_LD6Place.pas` | `ef68ebff64e6f9c38dd163b5159c6893` |
   | `FabBCopper_LD6.pas` | `75670515698f90d463d3bd355e1b8822` |
   | `FabB3_LD6Silk.pas` | `99dc69a4077d01fb2a6af1b19b82933a` |
   | `FabB3_LD6Conn.pas` | `85e7260beb23c77afa62207ff46300c1` |
   | `FabB3_LD6Check.pas` | `7a227b3ea4dd107ce54eb6f5b2105229` |

## 1. Altium, one session, board focused, nothing saved until step 7

Run each script with *File > Run Script*, then *Browse* to `tools/<name>.PrjScr` and pick the procedure named in the table (in FabBCopper_LD6 pick only **CopperLD6**, never a helper such as AddAll). Follow this table, not the next-step text in the scripts' closing messages.

| Step | Script > procedure | Expected dialog |
|---|---|---|
| 1 | `FabB3_LD6Place.PrjScr` > **PlaceLD6L** | "PlaceLD6L OK: LD6 at (27.8750, 20.5250) rot 0 and R136 at (27.3000, 21.4200) rot 0 (Top); 4 of 4 pads within 0.001 mm; LD6 rotation 0; R136 rotation 0; LD6 dot rode with LD6 to (29.6500, 20.5500) r 0.100 w 0.200; Next: FabBCopper_LD6 > CopperLD6." |
| 2 | `FabBCopper_LD6.PrjScr` > **CopperLD6** | "Removed 5 tracks and 6 vias, placed 4 vias and 24 tracks. Missing nets:. Next: ..." |
| 3 | `FabB3_LD6Silk.PrjScr` > **SilkLD6** | "SilkLD6 OK: LD6 label at (24.0700, 20.9200) rot 0; label box x 23.99x..26.2xx y 20.84x..21.7xx (planned ink x 23.9950..26.2783 y 20.8450..21.7950); LD6 dot (28.6750, 21.4750) r 0.100 w 0.200; ..." |
| 4 | Tools > Polygon Pours > **Repour All** | Both planes repoured (L2_GND_PLANE, L5_VCC3V3_PLANE). |
| 5 | `FabB3_LD6Conn.PrjScr` > **RebuildConnLD6** | "RebuildConn: removed n connection objects; **0 remain** after re-analysis." The log goes to `tools/route/rev3/ld6/final/connections_after_ld6.txt` and must end its first line with "0 after second". |
| 6 | `FabB3_LD6Check.PrjScr` > **CheckLD6** | "CheckLD6 PASS: LD6 + R136 4 of 4 pads in place, label + dot placed, dot nearest LD6-K, SolderMaskExpansion_LD6 dominant on LD6, controls unchanged, 4 new vias / 2 removed sites / 6 kept vias as planned." This step is read-only. A mask cache may read "not yet recomputed" here. |
| 7 | File > **Save** (the PCB only) | Note the time. |
| 8 | **Close** the PcbDoc | mark_microvias edits the closed file. |

Notes on the steps:

- **PlaceLD6L.** This is the FabB3_Place PlaceR pattern with named pads: it sets the rotation, then the origin, and
  accepts only when K/A (and R136's 1/2) land within 0.001 mm.
  - LD6 turns from rot 180 to rot 0, so K (the cathode), which was the west pad, becomes the east pad and faces X1.
  - **"LD6 dot stayed at"** or **"LD6 dot is ... expected (29.6500, 20.5500)"** means Altium did not carry the owned
    arc through the rotation. That behaviour is unproven on this board. **DO NOT SAVE**, and report it.
- **CopperLD6.** It refuses with "found n of 5 tracks and m of 6 vias" when the released copper is not exactly there.
  If it does, stop. **Run it only after PlaceLD6L:** its microvia stack lands inside the moved LD6-K pad at
  (28.6751, 20.525).
- **SilkLD6.** It refuses unless exactly one free "LD6" text sits at (37.14, 19.60) at 0.8 / 0.15 mm, and the dot
  sits where it rode.
  - A **label box mismatch** (left/bottom off by more than 0.10, or right/top by more than 0.30) says DO NOT SAVE. The
    Altium box readback is the unmeasured part. Check on screen that the label sits west of LD6-A and reads "LD6".
- **Repour All is required.**
  - The new Top-L2 + L2-L3 microvia stack puts an FT-RXTX-LED land on L2 at (28.6751, 20.525). It needs its antipad.
  - The removed vias leave stale voids or connections on L2 at (34.45, 19.70) and (35.575, 19.60), and a stale
    VCC3V3 plane connection on L5 at (35.575, 19.60).
- **RebuildConnLD6.** Any survivor is a real open. Read the log and do not save.

## 2. Laser vias (Python, board closed)

```
python -B tools/mark_microvias.py "Imported zulu_a7.PrjPcb/zulu_a7_fab_b.PcbDoc" --laser 0.30/0.15 --expect 1334
python -B tools/mark_microvias.py "Imported zulu_a7.PrjPcb/zulu_a7_fab_b.PcbDoc" --laser 0.30/0.15 --expect 1334 --verify
```

- The first command marks the 2 new microvias of 1334 and writes `.pre-microvia`. It should list Top -> L2-GND 362,
  L2-GND -> L3-SIG 316, L4-SIG -> L5-VCC3V3 319, L5-VCC3V3 -> Bottom 337.
- The second must print **"verified 1334 Altium microvia record(s)"**.
- Then rename `.pre-microvia` to `zulu_a7_fab_b.PcbDoc.pre-microvia-ld6`, so the next run starts clean.

**Why 1334:**

- The base 1337 was measured read-only with `--verify` on 5482fda2. Per pair: Top-L2 363, L2-L3 317, L4-L5 320,
  L5-Bot 337.
- The plan removes 5 lasers and adds 2:
  - removed: FT Top-L2 and L2-L3 at (34.45, 19.70); VCC3V3 Top-L2, L2-L3 and L4-L5 at (35.575, 19.60);
  - added: FT Top-L2 and L2-L3 at (28.6751, 20.525).
- So 1337 - 5 + 2 = 1334.
- The buried L3-L4 0.27/0.15 vias go +2 -1 and are not candidates.
- No placement, silk or ratsnest script adds or removes a via.

**If it says "REFUSED: found N",** do not force it. Find which via class differs.

## 3. Reopen and DRC

1. Reopen the PcbDoc. Do not repour; the planes were poured in step 4. Run **CheckLD6** again and expect PASS.
2. Tools > Design Rule Check: run it in Batch with **Component Clearance ticked**, using the same 32 rules as
   `docs/drc_rev3_eco.drc` (= `docs/drc_j1_dot.drc`).
3. **Expect 0 violations and 0 warnings.** This is a prediction from the model gates, not a measurement:
   - official route_check, edge 0.30: 0;
   - in-process route_check, edge 0.40, SDRAM-D rules: 0;
   - drc_sdram: 31 -> 31, new 0;
   - Component Clearance LD6-R136 0.345 against the 0.254 rule;
   - sliver 0 under 0.10.

   Save the report as **`docs/drc_rev3_ld6.drc`**.
4. If the DRC is not 0, do not release. These are the measured tight spots in `DECISION.md`:
   - the new buried via at (31.90, 21.90) is 0.1269 from CHAN9 on L4;
   - FT on L3 is 0.1338 from LED2;
   - the LD6 pads are 0.150 from USB_D_P;
   - the label is 0.319 from the C7/C8 texts.
5. Save the board after the DRC only if Altium marked it modified. Then run mark_microvias `--verify` (1334) again.

## 4. Saved board == plan

```
FABB_PCB="Imported zulu_a7.PrjPcb/zulu_a7_fab_b.PcbDoc" FABB_MODEL=tools/route/rev3/ld6/final/model_saved_ld6.json \
  "C:/Program Files/KiCad/10.0/bin/python.exe" -B tools/route_model.py
python -B tools/route/led_port/compare_saved.py tools/route/rev3/ld6/final/base_moved.json tools/route/rev3/ld6/final/final_plan.json tools/route/rev3/ld6/final/model_saved_ld6.json
python -B tools/prune_stubs.py tools/route/rev3/ld6/final/model_saved_ld6.json
python -B tools/route_conn.py tools/route/rev3/ld6/final/model_saved_ld6.json
python -B tools/route/rev3/fix1/sliver.py tools/route/rev3/ld6/final/model_saved_ld6.json
```

Expected results:

- **compare_saved:** `MATCH` with **pads 902, tracks 5696, vias 2074**. That is 5677 - 5 + 24 tracks and
  2076 - 6 + 4 vias, the same as the gate's `final/gates/final/result_model.json`.
  - `base_moved.json` already holds LD6 and R136 at their new pads, which is why the plan has `moves: []`.
  - The unmoved board prints DIFFER on LD6-K/A and R136-1/2, so the check discriminates.
- **prune_stubs:** 0 tracks and 0 vias dead; open 0.
- **route_conn:** open connections 0.
- **sliver:** run with no `--rules`, because the mask rules are in Rules6. Expect **0 webs < 0.10** and
  **27 < 0.11**, the same rows as the current board (gate: 0 new or changed).
- Write the model to `tools/route/rev3/ld6/final/`, not the default `tools/route/model.json`.

## 5. Release gates and fab facts

```
python -B tools/release_body_gate.py     # expect PASS, 0 fail; warnings = the same 15 pairs (body_check 15 -> 15, 0 new, 0 gone)
python -B tools/mating_gate.py           # expect PASS
```

The mating result was already measured on the model. `final/mating/mating_ld6.py` runs mating_gate's `judge()` on the
board dump with LD6/R136 moved, and gets PASS, 0 fails, 0 warns, X1 0 hits. The mated-plug overmold starts at
y >= 26.1085, which is off the board.

Regenerate the Gerbers and NC drill (G85 tick), then run `python -B tools/fab_facts.py`. Compare the result with
`backups/fab_facts.json.rev3-5482fda2`. These are the model's numbers, computed with fab_facts' own set logic and
calibrated on the current board:

| fact | 5482fda2 | after LD6 |
|---|---|---|
| through 0.35/0.20 | 324 | **324** (no new through via) |
| Top-L2 0.30/0.15 | 363 | **362** |
| L2-L3 0.30/0.15 | 317 | **316** |
| L3-L4 buried 0.27/0.15 | 415 | **416** |
| L4-L5 0.30/0.15 | 320 | **319** |
| L5-Bottom 0.30/0.15 | 337 | **337** |
| via_total | 2076 | **2074** |
| via_in_pad_summary entries | 151 | **151** (the old microvia in LD6-K goes and a new one lands in the moved K pad) |
| through_vias_in_smd_pads | [] | **[]** |
| stacked_L2_L5_sites (full Top-Bottom) | 53 (30) | **52 (30)** |
| physical_hdi_sites | 901 | **902** |
| via_stacks top_l2_on_l2_l3 / l2_l3_on_l3_l4_buried / l3_l4_buried_with_l4_l5 / l4_l5_under_l5_bottom | 300 / 115 / 127 / 308 | **299 / 114 / 126 / 308** |

- In GTS, LD6 must still flash **0.9000 x 0.9000**: SolderMaskExpansion_LD6 is 1:1. R136 flashes 0.40 x 0.40.
- Then rebuild the PCBWay packages.
- The CPL changes only on LD6 (27.875, 20.525, rot 0) and R136 (27.30, 21.42, rot 0).
- The assembly notes need no change, because LD6 keeps its footprint and polarity mark.

## 6. Re-generating the inputs (all read-only on the board)

```
python -B tools/route/rev3/ld6/place_ld6.py tools/route/rev3/ld6/final/spec.json tools/route/rev3/fix2/model_saved_eco.json tools/route/rev3/ld6/final
python -B tools/route/rev3/ld6/gate_ld6.py final tools/route/rev3/ld6/final/base_moved.json tools/route/rev3/ld6/final/final_plan.json tools/route/rev3/ld6/final/gates/final --spots tools/route/rev3/ld6/final/spots.json
python -B tools/route/rev3/ld6/final/indep_check.py final tools/route/rev3/ld6/final/base_moved.json tools/route/rev3/ld6/final/final_plan.json tools/route/rev3/ld6/final/spots.json tools/route/rev3/ld6/final/gates/final
"C:/Program Files/KiCad/10.0/bin/python.exe" -B tools/mating_gate.py --read "Imported zulu_a7.PrjPcb/zulu_a7_fab_b.PcbDoc" tools/route/rev3/ld6/final/mating/board_cur.json
python -B tools/route/rev3/ld6/final/mating/mating_ld6.py
python -B tools/route/rev3/ld6/final/emit_ld6_copper.py --force
python -B tools/route/rev3/ld6/final/emit_ld6_scripts.py --force
```
