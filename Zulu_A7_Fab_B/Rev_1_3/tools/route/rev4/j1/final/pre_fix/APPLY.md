# Fab B Rev 4: apply the J1 move, the 2.70 in board cut and the title change (prepared 2026-12-11, NOT run)

**What this applies.** `final/final_plan.json` (plan B v6, md5 `3fb3ee95`), the six-part placement in
`final/placement.json`, the new outline (68.58 x 25.40 mm), and the title change.

- **Board:** `Zulu_A7_Fab_B/Rev_4/Imported zulu_a7.PrjPcb/zulu_a7_fab_b.PcbDoc`.
- **Reasons and score table:** `DECISION.md`.
- **Order:** this step runs **after** the JTAG step (`../jtag/APPLY.md`), on the saved post-JTAG board.

**The parts that move:**

| part | from (post-JTAG) | to |
|---|---|---|
| J1 (Pmod 2x6 socket, Top) | (66.40, 12.70) r90 | (65.13, 12.70) r90: exactly 1.27 mm west, same pin order; its pin-1 dot rides along to (62.13, 19.05) |
| R26 (JA1 / PMOD-1) | (63.15, 5.65) r0 Bottom | (63.1501, 22.59) r0 Bottom |
| R29 (JA4 / PMOD-4) | (63.15, 8.49) r0 Bottom | (61.10, 9.85) r180 Bottom |
| R32 (PMOD-9 / JA9) | (63.15, 11.33) r0 Bottom | (59.05, 9.85) r180 Bottom |
| R90 (TDI pull-up) | (63.15, 14.17) r0 Bottom | (61.10, 2.81) r180 Bottom |
| R93 (UART_FT_CTS# pull-up) | (63.15, 17.01) r0 Bottom | (61.10, 22.59) r180 Bottom |

**What else changes:**

- **Outline.**
  - The board goes from 69.85 x 25.40 mm (2.75 x 1.00 in) to **68.58 x 25.40 mm (2.70 x 1.00 in)**: the Mechanical 1
    edges and the board shape (Board6 outline and layer-stack region).
  - The L2_GND_PLANE / L5_VCC3V3_PLANE east vertices move from x 69.60 to 68.33, keeping the 0.25 mm pullback.
- **Copper.** 78 tracks and 23 vias are removed, and 70 tracks and 8 vias are added, on 16 nets, all east of x 55.
  Every added track is at 0 / 45 / 90 deg.
- **Silk.**
  - Top "ZULU A7 2.2" at (37.70, 3.77) becomes "ZULU A7" at (40.30, 3.77), keeping 1.30 / 0.18 and the old centre.
  - A new Bottom Overlay text "REV 2.7" is added: mirrored, 1.00 / 0.15, anchor (49.00, 15.20), rot 0.
- **Unchanged.** The schematic, the netlist, USB_D_P/N (hash `8e4660cf`), every SDRAM net, all JTAG-step copper (no
  JTAG-added key is removed) and every designator's visibility (all six movers already hide theirs).

**Rules for every Altium script below:**

- **Path guard.** Each script refuses unless the focused document's path ends with
  `\Zulu_A7_Fab_B\Rev_4\Imported zulu_a7.PrjPcb\zulu_a7_fab_b.PcbDoc` (case-insensitive).
- **Preconditions first.** Each checks every precondition before it changes anything. "Refusing" means nothing changed.
- **DO NOT SAVE.** If a post-check fails, the script says **DO NOT SAVE**. Close the PcbDoc without saving, reopen it,
  and start again at step 1.
- **New names.** All file and procedure names are new, because Altium caches compiled `.pas` files by name.
- **Order matters.** The scripts pin each other: Outline, Title and Copper refuse unless J1 is already moved.

**Commands** run from `Zulu_A7_Fab_B/Rev_4`. Always pass `-B` to python, with `PYTHONDONTWRITEBYTECODE=1` set.

## 0. Before Altium

1. **Check the JTAG step is on the board and saved.**
   - `tools/route/rev4/jtag/final/APPLIED.txt` exists.
   - `md5sum "Imported zulu_a7.PrjPcb/zulu_a7_fab_b.PcbDoc"` must print **`<post-JTAG md5 from jtag/final/APPLIED.txt>`**.
     APPLIED.txt did not exist when this was prepared, so the value cannot be written here. It must NOT be `e7c1957d`,
     which is the pre-JTAG board.
   - `python -B tools/mark_microvias.py "Imported zulu_a7.PrjPcb/zulu_a7_fab_b.PcbDoc" --laser 0.30/0.15 --expect 1334 --verify`
     must print **"verified 1334"**:

     | pair | count |
     |---|---|
     | Top -> L2 | 361 |
     | L2 -> L3 | 319 |
     | L4 -> L5 | 320 |
     | L5 -> Bottom | 334 |

2. **Clear the backup name.**
   - If `Imported zulu_a7.PrjPcb/zulu_a7_fab_b.PcbDoc.pre-microvia` exists, rename it to
     `zulu_a7_fab_b.PcbDoc.pre-microvia-pre-j1`. The JTAG step should already have renamed its own to `...-jtag`.
   - This plan adds 6 lasers, so mark_microvias will write, and it refuses while a `.pre-microvia` exists.
3. **Back up the board.**
   - Copy the PcbDoc to **`backups/zulu_a7_fab_b.PcbDoc.pre-j1`**.
   - That is the rollback: close Altium, copy it back, and check the post-JTAG md5.
4. **Back up the fab facts.** Copy `tools/fab_facts.json` (the post-JTAG report, if the JTAG step regenerated it) to
   `backups/fab_facts.json.rev4-<first 8 of the post-JTAG md5>`.
5. **Recommended: prove the scripts against the saved post-JTAG board.** None of these commands opens the live file.
   `prove_scripts.py --pcb` reads only the copy you give it.

   ```
   python -B tools/route/rev4/j1/final/emit_j1_copper.py --force    # "removal keys ... 78 tracks + 23 vias", read-back OK
   python -B tools/route/rev4/j1/final/emit_j1_scripts.py --force   # "read-back: OK, 0 problems"
   cp "Imported zulu_a7.PrjPcb/zulu_a7_fab_b.PcbDoc" <scratch dir>/post_jtag.PcbDoc
   python -B tools/route/rev4/j1/final/prove_scripts.py <scratch dir> <scratch dir>/prove.json --pcb <scratch dir>/post_jtag.PcbDoc
   ```

   - **Expected result:** "prove_scripts: PASS", with native copper equal to the post-JTAG model (5733 tracks,
     2070 vias), every J1 removal key found exactly once, and Components6 holding the JTAG movers at their new sites
     (mode `saved`).
   - **Without `--pcb`:** it proves the same thing on a copy of `backups/zulu_a7_fab_b.PcbDoc.pre-jtag` with the
     JTAG plan composed on it. That is how it passed on 2026-12-11 (`final/prove_scripts.json`).

   **Expected md5s (2026-12-11):**

   | file | md5 | procedure | `.PrjScr` md5 |
   |---|---|---|---|
   | `tools/FabB4_J1Place.pas` | `9526a2acc9f237556409b624be8a9815` | PlaceJ1Rev4 | `78e6fdd5` |
   | `tools/FabB4_Outline.pas` | `96c4f9c190c82aec9b36924fd8d9e7a3` | OutlineRev4 | `22695183` |
   | `tools/FabBCopper_Rev4J1.pas` | `9c0c0a94cdeace52a4bffb7d8f0f1b2e` | CopperRev4J1 | `0f7e7f19` |
   | `tools/FabB4_Title.pas` | `b911318cac21ee07829065a7fd6b5d17` | TitleRev4 | `19ee2bfe` |
   | `tools/FabB4_J1Conn.pas` | `062f0c60d1e670e65e8cb2011249c962` | RebuildConnRev4J1 | `9a2943e8` |
   | `tools/FabB4_J1Check.pas` | `07e2316c7dcf1d5c4318fe3b3c65f52a` | CheckRev4J1 (read-only) | `a5e3c54d` |

## 1. Altium, one session, board focused, nothing saved until step 8

Run each script with *File > Run Script*. *Browse* to `tools/<name>.PrjScr` and pick the procedure named here, never
a helper. The scripts' closing "Next:" texts give the same order.

| Step | Script > procedure | Expected dialog |
|---|---|---|
| 1 | `FabB4_J1Place.PrjScr` > **PlaceJ1Rev4** | "PlaceJ1Rev4 OK: 6 parts placed; 22 of 22 pads within 0.001 mm; J1 dot (62.1300, 19.0500); designators and comments hidden; ... Next: FabB4_Outline > OutlineRev4." |
| 2 | `FabB4_Outline.PrjScr` > **OutlineRev4** | "OutlineRev4 OK: board 68.58 x 25.40 mm (Mechanical 1 edges, board outline), planes pulled back to x 68.33." Then the outline vertices (x 0 / 68.58, box 0..68.58 x 0..25.40), "L2_GND_PLANE: 2 vertices moved of n" (likewise L5), "Next: FabBCopper_Rev4J1 > CopperRev4J1." |
| 3 | `FabBCopper_Rev4J1.PrjScr` > **CopperRev4J1** | "Removed 78 tracks and 23 vias, placed 8 vias and 70 tracks. Missing nets:. Next: FabB4_Title > TitleRev4, Repour All, FabB4_J1Conn > RebuildConnRev4J1, FabB4_J1Check > CheckRev4J1, then save the PCB and mark microvias (tools/route/rev4/j1/APPLY.md)." |
| 4 | `FabB4_Title.PrjScr` > **TitleRev4** | "TitleRev4 OK." Then "title before: x ..; offsets L .. B .. R .. T ..", "title after: ...", "REV 2.7 (Bottom, mirrored): ...", "Next: Tools > Polygon Pours > Repour All, ...". Write down the offsets. |
| 5 | Tools > Polygon Pours > **Repour All** | Both planes repour on the new 68.33 east line, with new antipads around the moved J1 holes and the 8 new / 23 removed vias. |
| 6 | `FabB4_J1Conn.PrjScr` > **RebuildConnRev4J1** | "... **0 remain** ...". The log goes to `tools/route/rev4/j1/final/connections_after_j1.txt`; its first line must end with "0 after second". |
| 7 | `FabB4_J1Check.PrjScr` > **CheckRev4J1** | "CheckRev4J1 PASS: JTAG movers in place; 6 parts placed, 22 of 22 pads in place with their nets, J1 dot (62.1300, 19.0500); board 68.58 x 25.40; planes to 68.33; title ZULU A7 and REV 2.7 as planned; 70 added tracks + 8 added vias present once, 78 + 23 removed absent, 19 via sites as planned." Read-only. |
| 8 | File > **Save** (the PCB only) | Note the time. |
| 9 | **Close** the PcbDoc | mark_microvias edits the closed file. |

Do **not** run the JTAG step's `CheckRev4` after this step. It requires "ZULU A7 2.2" and will report that one title
check as failing. Everything else it checks is still true: no JTAG-added key is removed here. CheckRev4J1 re-checks the
seven JTAG movers itself.

### PlaceJ1Rev4

**Checks before any change:**

- The seven JTAG-step parts (JP3, JP4, C11, C12, C13, R34, R35) are at their post-JTAG sites. If they are not, it
  refuses with "JTAG step not applied?".
- J1, R26, R29, R32, R90 and R93 have their footprint (2X06 / R0201), side, origin (0.002 mm) and rotation.
- Their designators and comments are hidden, and their pad counts are right.
- All 22 pads have the right name, net and place.
- J1 owns exactly one Top Overlay arc, at (63.40, 19.05), r 0.10, w 0.20 (its pin-1 dot).
- If J1 already sits at (65.13, 12.70), the script says so and changes nothing.

**What it does:** the proven PlaceRN pattern: rotation, then origin. It accepts only when both named anchor pads land
within 0.001 mm.

**After it:** origins, the 22 pads with their nets, the hidden texts, and the dot at (62.13, 19.05) within 0.001 mm.

### OutlineRev4

This is the no-PMOD `NoPmod_Board.pas` method, which ran on no-PMOD Rev_1, Rev_2 and Rev_4. `Edge()` is copied
verbatim. Writing `Board.BoardOutline` directly does not stick.

**Refuses unless:**

- J1 is placed;
- Mechanical 1 holds exactly four tracks: the 69.85 x 25.40 edges, 0.10 wide, free;
- the board outline has 4 or 5 vertices, all on x 0 / 69.85 (two on 69.85), with box 0,0..69.85,25.40;
- there are exactly two polygons, the planes, on their layers and nets, each with two vertices on x 69.60 and the
  rest on 0.25.

**What it does:**

1. Removes the 4 old edges and draws 4 new ones, selected.
2. Runs `PCB:PlaceBoardOutline` (Mode `BOARDOUTLINE_FROM_SEL_PRIMS`), then DeSelect.
3. Sets `PolygonRepour := eAlwaysRepour`, moves the planes' east vertices, then `Rebuild`.

**Notes:**

- **Repour preference.** The script leaves Altium's polygon-repour preference at "Always", as the no-PMOD scripts did.
  Reset it in Preferences > PCB Editor > General if you want your old setting.
- **Dialog (guess).** No dialog is expected. If Altium shows one that this file does not describe, cancel it, close
  without saving, and stop.
- **Board region.** The layer-stack board region is not visible to the API. `final/saved_outline.py` checks it after
  the save (section 4).

### CopperRev4J1

**Refusals:**

- "run FabB4_J1Place > PlaceJ1Rev4 first", unless all six parts sit at the new origins.
- "found n of 78 tracks and m of 23 vias", if the post-JTAG copper is not exactly there.

**Tables.** `final/prove_scripts.py` read the RT / RV / T / V tables back and found them equal to `final_plan.json` as
multisets (78 / 23 / 70 / 8). Each removal key selects exactly one object in both of these:

- `final/base_moved.json`;
- an olefile parse of the pre-JTAG backup with the JTAG plan composed on it (5733 tracks, 2070 vias), which equals the
  post-JTAG model key for key.

No added key exists already.

### TitleRev4

**Refuses unless:**

- J1 is placed.
- Exactly one free Top "ZULU A7 2.2" sits at (37.70, 3.77), 1.30 / 0.18, stroke font, not mirrored.
- Its **measured** box is inside the envelope of the model box [37.61, 3.68, 51.6567, 5.16]:
  - Left within 0.15;
  - Right within 0.40;
  - Bottom from -0.125 to +0.15;
  - Top from -0.15 to +0.13.
- No free "ZULU A7" exists, and no free "REV 2.7" exists on either overlay.
- The four neighbours that bound the margins are in place: text C19 (38.3032, 2.4110), text U1 (45.867, 5.630),
  pad R134-2 (D15) and pad C123-2 (GNDADC).

**What it does:** it builds the mirrored REV text completely (MirrorFlag first) before touching the board. Then it adds
it and re-letters / moves the title, which is Rev 3's FabB3_Silk sequence.

**After it:**

- **Title, relative check.** The new box must keep the offsets Altium showed on the old box: Left / Bottom / Top
  within 0.02, Right within 0.15. Rev 3 saw a 0.085 offset, so the check is relative.
- **Title, absolute limits:** x >= 39.81, y >= 3.555, x <= 49.4567, y <= 5.29.
- **REV, absolute limits:**
  - Left 41.8583..42.6583;
  - Bottom >= 14.975;
  - Right 48.925..49.225;
  - Top <= 16.335 (R134-2's mask opening is to the north; margin 0.07).

### Repour All

This step is required:

- The planes must re-pour on the new east line.
- J1's 12 holes moved 1.27 mm, so they need new antipads; J1-5 / -11 (GND) need relief on L2 and J1-6 / -12 (VCC3V3)
  on L5. The gate measured 4 / 4 spokes on all four.
- The 8 new and 23 removed vias change the antipads.

## 2. Laser vias (Python, board closed)

```
python -B tools/mark_microvias.py "Imported zulu_a7.PrjPcb/zulu_a7_fab_b.PcbDoc" --laser 0.30/0.15 --expect 1328
python -B tools/mark_microvias.py "Imported zulu_a7.PrjPcb/zulu_a7_fab_b.PcbDoc" --laser 0.30/0.15 --expect 1328 --verify
```

**The first command** marks the 6 new lasers and writes `.pre-microvia`. It should list:

| pair | count |
|---|---|
| Top -> L2-GND | 358 |
| L2-GND -> L3-SIG | 316 |
| L4-SIG -> L5-VCC3V3 | 319 |
| L5-VCC3V3 -> Bottom | 335 |

**The second command** must print **"verified 1328 Altium microvia record(s)"**. Then rename `.pre-microvia` to
`zulu_a7_fab_b.PcbDoc.pre-microvia-j1`.

**Why 1328:**

| type | added | removed | net |
|---|---|---|---|
| Top-L2 | 0 | 3 | -3 |
| L2-L3 | 0 | 3 | -3 |
| L4-L5 | 2 | 3 | -1 |
| L5-Bot | 4 | 3 | +1 |
| buried 0.27/0.15 | 0 | 3 | -3 |
| through 0.35/0.20 | 2: JA4 (62.45, 9.85), PMOD-2 (62.475, 10.875) | 8 | -6 |

So the lasers go 1334 - 3 - 3 - 1 + 1 = **1328**, and the total goes 2070 -> 2055. This matches the gate's `lasers`
check and `final/fab_predict.json`. If mark_microvias says "REFUSED: found N", do not force it; find which via class
differs.

## 3. Reopen, check and DRC

1. **Reopen the PcbDoc.** Do not repour. Run **CheckRev4J1** again and expect PASS.
2. **Run Tools > Design Rule Check** in Batch with **Component Clearance ticked**. Use the same rule set as the
   JTAG step's `docs/drc_rev4_jtag.drc` (the 32 rules of `docs/drc_j1_dot.drc`):
   - Clearance 0.09;
   - Hole To Hole 0.24;
   - Minimum Solder Mask Sliver 0.1;
   - Silk To Solder Mask 0.254;
   - Silk to Silk 0.254;
   - Component Clearance 0.254, and 0.05 for X2;
   - Un-Routed;
   - Net Antennae.
3. **Expect 0 violations and 0 warnings.** Save the report as **`docs/drc_rev4_j1.drc`**. The 0 is a prediction from
   gate B (35 checks: route_check edge 0.40 PASS, judge new 0, sliver 0 new, silk 0 new findings, body 18 -> 18,
   comp_clearance 0 new), not a measurement.
4. **If the DRC is not 0, do not release.** These are the measured tight spots of this step:

   | spot | measured | rule | margin |
   |---|---|---|---|
   | R90 / R93 bodies to the X2[21-30] / X2[1-10] housings (Component Clearance) | 0.12 | 0.05 | 0.07 |
   | "REV 2.7" box to R134-2's mask opening (Silk To Solder Mask; copper 0.375) | 0.325 | 0.254 | 0.071 |
   | "ZULU A7" box to the C19 designator (Silk to Silk) | 0.394 | 0.254 | 0.14 |
   | PMOD-7 Bottom track to the CHAN19 L5-Bot via (Clearance) | 0.1124 | 0.09 | 0.022 |
   | R32-2 (JA9) pad to the VCC1V8 through via (Clearance) | 0.1252 | 0.09 | 0.035 |
   | copper to the new east edge (J1-12 pad) | 1.2402 | 0.40 | 0.84 |

   The JTAG step's spots (the U7 dot at 0.255, X2[11-20] at 0.070) are untouched by this step.
5. **Save again only if needed.** Save after the DRC only if Altium marked the board modified. Then re-run
   mark_microvias `--verify` (1328).

## 4. Saved board == plan

```
FABB_PCB="Imported zulu_a7.PrjPcb/zulu_a7_fab_b.PcbDoc" FABB_MODEL=tools/route/rev4/j1/final/model_saved_j1.json \
  "C:/Program Files/KiCad/10.0/bin/python.exe" -B tools/route_model.py
python -B tools/route/led_port/compare_saved.py tools/route/rev4/j1/final/base_moved.json tools/route/rev4/j1/final/final_plan.json tools/route/rev4/j1/final/model_saved_j1.json
python -B tools/route/rev4/j1/final/saved_outline.py "Imported zulu_a7.PrjPcb/zulu_a7_fab_b.PcbDoc" <scratch dir>
python -B tools/prune_stubs.py tools/route/rev4/j1/final/model_saved_j1.json
python -B tools/route_conn.py tools/route/rev4/j1/final/model_saved_j1.json
python -B tools/route/rev4/jtag/harness/sliver.py tools/route/rev4/j1/final/model_saved_j1.json
```

**Expected results:**

- **compare_saved:** **MATCH**, with pads 902, tracks 5725, vias 2055. That is 5733 - 78 + 70 tracks and
  2070 - 23 + 8 vias: gate B's `final/gates/B/result_model.json` (md5 `06e4dc73`). `base_moved.json` already holds the
  six parts on their new pads, so the plan has `moves: []`.
  - compare_saved does not read the board size.
  - `route_model.py` still writes `board.w = 69.85` until it is updated (section 6). The model's copper is unaffected.
- **saved_outline:** **MATCH** on every record:
  - Board6 outline 0,0 / 68.58,0 / 68.58,25.40 / 0,25.40;
  - board region "Layer Stack Region 1" with the same four corners;
  - the four Mechanical 1 edges, 0.10 wide;
  - L2_GND_PLANE and L5_VCC3V3_PLANE at (0.25, 0.25)-(68.33, 25.15).

  It copies the PcbDoc to `<scratch dir>` and reads only the copy. On the pre-JTAG backup it printed DIFFER on every
  record (2026-12-11), so it discriminates.
- **prune_stubs:** 0 tracks and 0 vias dead; open 0.
- **route_conn:** open connections 0 on 0 nets.
- **sliver:** 0 webs < 0.10, 27 < 0.11, the same rows as the current board (gate B: 0 new or changed). Moved-pad mask
  webs are at least 0.200.

## 5. Release gates and fab facts

```
python -B tools/release_body_gate.py     # expect PASS, 0 fail; warnings unchanged from the post-JTAG board (gate B body_check 18 -> 18, 0 new or worse)
python -B tools/mating_gate.py           # expect PASS, 0 fail
```

**mating_gate.** Already measured on the model: gate B ran mating_gate's `judge()` with the JTAG and J1-step movers and
the outline [68.58, 25.4] and got 0 fails, 0 warns. J1 mates up (+Z). Its outer column is 2.18 from the east edge
(Rev 2: 2.18), and its body ends at x 67.67, 0.91 inside the edge.

**Fab facts.** Regenerate the Gerbers (the GM profile now 68.58 x 25.40) and the NC drill (G85 tick), run
`python -B tools/fab_facts.py`, and compare. The expected values come from `final/fab_predict.py`
(`final/fab_predict.json`, md5 `ba06d9bf`, from `gates/B/result_model.json`). It uses fab_facts' own set logic, which
reproduced all 16 facts of `tools/fab_facts.json` on the pre-JTAG board and equals the JTAG step's own prediction on
the post-JTAG model.

| fact | post-JTAG (predicted) | after J1 (predicted) |
|---|---|---|
| board_outline size_mm | 69.85 x 25.40 | **68.58 x 25.40** (area 1774.2 -> 1741.9 mm2, -1.82 %) |
| through 0.35/0.20 (TXT vias) | 327 | **321** |
| Top-L2 0.30/0.15 (TX6) | 361 | **358** |
| L2-L3 0.30/0.15 (TX7) | 319 | **316** |
| L3-L4 buried 0.27/0.15 (TX3) | 409 | **406** |
| L4-L5 0.30/0.15 (TX9) | 320 | **319** |
| L5-Bottom 0.30/0.15 (TX10) | 334 | **335** |
| via_total | 2070 | **2055** |
| physical_hdi_sites | 891 | **890** |
| stacked_L2_L5_sites (full Top-Bottom) | 53 (31) | **52 (30)** |
| via_stacks: top_l2_on_l2_l3 / l2_l3_on_l3_l4 / l3_l4_with_l4_l5 / l4_l5_under_l5_bottom | 303 / 115 / 125 / 308 | **300 / 113 / 123 / 307** |
| via_in_pad entries (L5-Bottom) | 138 (70) | **141 (73)** |
| through_vias_in_smd_pads | [] | **[]** |
| different-net projected hole overlaps | 6 | **6** (the same six rows) |
| J1 pad holes | 12 | **12** (moved 1.27 mm west) |

- **hole_touches_pad (uncalibrated).** fab_predict counts this fact one higher than fab_facts, so it gives no
  prediction for it.
- **TXT drill-file counts.** TXT in the drill file includes the 60 pad holes as well as the vias.

## 6. Release-tool constants that change

I did not edit these: they are outside this stage's write scope. Update them before rebuilding the PCBWay packages.
Every one holds the old 69.85 width or the old title:

| file | line | now | after |
|---|---|---|---|
| `tools/fab_notes.py` | 100 | `TITLE = 'ZULU A7 2.2'` | `'ZULU A7'` (and, if fab_notes should check it, the Bottom `'REV 2.7'`) |
| `tools/fab_notes.py` | 137 | `BOARD_W, BOARD_H = 69.85, 25.40` | `68.58, 25.40` (docstring line 21 too) |
| `tools/generate_jlcpcb_assembly.py` | 170 | `BOARD_WIDTH = 69.85` | `68.58`. `check_outline()` refuses the new board until this changes. Review the drawing detail windows at about lines 2176-2181 and the docstring at line 29. |
| `tools/package_fabrication_release.py` | 130 | `OUTLINE = (0.0, 0.0, 69.85, 25.40)` | `(0.0, 0.0, 68.58, 25.40)` (docstring line 15) |
| `tools/route_inputs.py` | 52, 77 | `REGION x1=69.85`, `OUTLINE x1=69.85` | `68.58` |
| `tools/route_model.py` | 65 | `'board': {'w': 69.85, ...}` | `68.58` |
| `tools/sync_altium_emit.py` | 67, 298 | `BOARD_W = 69.85` and its message | `68.58` (`sync_altium_verify.py` docstring line 12) |
| `tools/board_illustration.py` | 145 | `'ZULU A7 2.2'` at (37.7, 3.77) | `'ZULU A7'` at (40.30, 3.77); add `'REV 2.7'` if it draws Bottom silk (docstring lines 7, 25, 27) |
| `tools/fab_facts.json` | -- | board_outline 69.85 | regenerated by `fab_facts.py` (section 5) |

`mating.json` has no outline constant; mating_gate reads the outline from the board.

Outside tools/, the PCBWay order text, the release notes and the assembly drawing should say **68.58 x 25.40 mm
(2.70 x 1.00 in)**.

**Then:**

- Rebuild the PCBWay packages.
- The **CPL** changes on the six parts. J1 is through-hole and hand-soldered from the Bottom; the gate's Bottom hand gap
  is 1.37 mm against 0.59 on Rev 2.

## 7. Rollback

Close Altium. Copy `backups/zulu_a7_fab_b.PcbDoc.pre-j1` back over the PcbDoc, then check the post-JTAG md5 and run
`mark_microvias --expect 1334 --verify`.

## 8. Re-generating the inputs (all read-only on the board)

```
python -B tools/route/rev4/j1/gate_j1.py B tools/route/rev4/j1/final/base_moved.json tools/route/rev4/j1/final/final_plan.json tools/route/rev4/j1/final/spots.json tools/route/rev4/j1/final/gates/B
python -B tools/route/rev4/j1/final/indep_j1.py B tools/route/rev4/j1/final/base_moved.json tools/route/rev4/j1/final/final_plan.json tools/route/rev4/j1/final/gates/B/indep
python -B tools/route/rev4/j1/final/fab_predict.py tools/route/rev4/j1/final/gates/B/result_model.json tools/route/rev4/j1/final/fab_predict.json
python -B tools/route/rev4/j1/final/title_margins.py tools/route/rev4/j1/final/title_margins.json
python -B tools/route/rev4/j1/final/emit_j1_copper.py --force
python -B tools/route/rev4/j1/final/emit_j1_scripts.py --force
python -B tools/route/rev4/j1/final/prove_scripts.py <scratch dir> tools/route/rev4/j1/final/prove_scripts.json
```

The input md5s are in `final/MD5SUMS.txt`.
