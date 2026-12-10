# Fab B Rev 3, fix 1: solder-mask slivers at LD6 and R84 (2026-12-10)

The saved Rev 3 board (PcbDoc `704a641b`, model `final/model_saved.json` `fe25541b`) has 4 Minimum Solder Mask
Sliver violations (rule 0.10 mm):

| Pair | Side | Altium | sliver.py |
|---|---|---|---|
| LD6-K / X1-1 | Top | 0.034 | 0.0335 |
| LD6-A / X1-MH2 | Top | 0.034 | 0.0335 |
| LD6-K / X1-MH2 | Top | 0.048 | 0.0483 |
| R84-2 / X1-MH1 | Bottom | 0.066 | 0.0657 |

A mask dam this thin either flakes off or gets removed by the fab's CAM, which then gangs the openings. LD6-K
(FT-RXTX-LED) would then share one opening with X1-1, which is USB VBUS. That is a solder-bridge path at reflow, right
beside the USB receptacle.

## 1. The change

**Verdict: a translation alone cannot fix this. The fix is two component mask rules plus a 30 um nudge of LD6. No
copper changes.**

### Why a translation does not work

LD6 sits in a vertical slot. U2-49, a QFN corner pin with mask +0.035, is on one side. X1-1 and the X1-MH2 tab ring
(+0.05) are on the other. With LD6 opened at +0.05, the two webs always add up to 0.1485 mm, wherever LD6 sits in y.

- Best LD6-only position: 0.0725 at dy -0.0425 (`explore.txt`).
- Full 2-D scan, dx +/-0.40 and dy -0.15..+0.07 (`explore2d.txt`): the best is 0.090, limited by R136.
- A geometric fix does exist: LD6 about +0.36 / -0.15. But it also needs:
  - R136 moved;
  - the UART_FT_RTS# laser stack moved, because LD6-A would land on it;
  - the VCC3V3 stack between the LD6 pads moved, because LD6-K would land on it;
  - the FT-RXTX-LED via-in-pad re-routed;
  - all of it next to the USB pair and U2.

  That is not a minimal change.

The first hand design (LD6 -0.10, R136 -0.05, R84 +0.10/+0.02, two via stacks moved) was rejected. sliver.py showed it
creates LD6-K / U2-49 at 0.015.

### What changes

| Item | Change |
|---|---|
| New rule `SolderMaskExpansion_LD6` | InComponent('LD6'), 0 mm |
| New rule `SolderMaskExpansion_R84` | InComponent('R84'), 0 mm |
| LD6 (Top, LED0603, rot 180) | Pure translation from (35.50, 20.00) to (35.50, 19.97), dy -0.03 |

Rule details:

- Both rules use scope 2 All, AnyNet and SameLayer, the same as `SolderMaskExpansion_U2`.
- The openings become 1:1 with the copper. `SolderMaskExpansion_U1` already does this for the BGA on this board, and
  the Rev 2 boards were built that way.
- A rule created by a script lands at priority 1 (FabB_SyncRules.pas header, U2 precedent), above
  `SolderMaskExpansion` (All, 0.05).

How the fix works physically:

- **LD6:** 1:1 openings add 0.10 to the slot sum, from 0.1485 to 0.2485. The 0.03 nudge then balances it (X1-1 0.1135,
  U2-49 0.135).
- **R84:** shrinking a rectangle's corner toward a circle gains 0.05 x sqrt 2. So R84-2 / X1-MH1 goes from 0.0657 to
  0.1364, and the R81/R82 webs go from 0.1001 to 0.1501. R84 does not move, so the CLK-12M-FT stack between its pads
  stays where it is.
- **X1 and U2 are not touched.** X1's land and mask are what was assembled on Rev 2. Its MH tab rings carry the
  receptacle's mechanical load, so they keep their +0.05 relief.

What does not change:

- No track or via changes, so there is **nothing to re-route** and **no Repour**. The polygons are on L2/L5 only, and
  LD6 is Top SMD.
- The LD6 track ends stay inside the moved pads:
  - the NetLD6_A end (35.9, 20.05) is inside LD6-A;
  - the FT-RXTX-LED via-in-pad land (34.45, 19.7) r 0.15 stays fully inside LD6-K, with 0.03 to the pad edge.
- The LD6 cathode dot is an LD6-owned arc. It rides along to (33.725, 19.945):
  - LD6-K is still the nearest pad (0.3249), 0.0701 ahead of U2-50 (0.395);
  - silk-to-mask is 0.3249 against the 0.254 rule.
- LD6's free "LD6" label at (37.14, 19.6) stays where it is (copper gap 0.3149).

## 2. Gates (all run on `model_fix1.json`; outputs in `gates/fix1/` and `*.txt` here)

### Mask webs, before and after

sliver.py first reproduced the 4 Altium pairs within 0.0005 and matched 964 of 964 released Gerber flashes
(`calibrate.txt`).

| Pair | Before | After |
|---|---|---|
| LD6-K / X1-1 | 0.0335 | **0.1135** |
| LD6-A / X1-MH2 | 0.0335 | 0.1261 |
| LD6-K / X1-MH2 | 0.0483 | 0.1416 |
| R84-2 / X1-MH1 (Bottom) | 0.0657 | 0.1364 |
| R84-1 / R81-2, R84-1 / R82-1, R84-2 / R81-1 (Bottom) | 0.1001 | 0.1501 |
| LD6-K / U2-49 | 0.115 | 0.1350 |

- Board webs < 0.10: 4 before, **0 after**.
- Board webs < 0.11: 34 before, 27 after. All 7 that disappear are LD6 or R84 pairs. No web is new or changed.
- The 27 that remain are pre-existing on the released board, all >= 0.1000, and untouched:
  - U8 / L8 / L9 / C147-C168 / R113-R117 / U7-C149 at 0.1000;
  - R24 / R1 at 0.1002;
  - R132 / R131 at 0.1035;
  - U8 corners at 0.1061;
  - C147 / C148 / C80 at 0.1099;
  - L9 / R103 at 0.1100.

### Every other gate

| Gate | Result |
|---|---|
| route_check | PASS, 0 violations, 0 open |
| SDRAM route_check, edge 0.30 / 0.40 | PASS / PASS |
| widthcheck | 0 |
| judge | drc_new 0 (31 = 31 = 31), emit_problems 0, open 0, no new via-in-SMD |
| prune_stubs | 0 dead |
| route_conn | 0 open |
| body_check | 15 findings, identical to saved (0 only-in-result, 0 only-in-saved) |
| USB | geom hash `5d6a7101e77d43830ff03f6fe53fffd4`; P = N = 14.7263, mismatch 0, min gap 0.15; L2 reference unchanged |
| Nets touched / SDRAM touched | none / none |
| Lasers | 1337 = 1337 |
| Hole-hole | no new holes; board disjoint pairs 163/44 = 163/44 |
| Planeweb | unchanged |
| Unchanged-board check | only LD6-K/A moved; tracks and vias identical |
| Silk (`silk_fix1.txt`) | copper metric 0 fails; opening metric 15 = the same 15 pre-existing; 0 new, with the new rules and with the old 0.05 openings |
| LD6 dot | K nearest, lead 0.0701 |

Copper margins of the moved LD6 pads (`copper_margin.txt`, rule 0.09):

| Pad | Before | After |
|---|---|---|
| LD6-A to the UART_FT_RTS# laser via (36.65, 19.275) | 0.125 | **0.095** |
| LD6-K to the VCC3V3 via (34.00, 19.70) | 0.0999 | 0.0999 (unchanged) |
| LD6-K to X1-1 | 0.1335 | 0.1635 |
| LD6-K to U2-49 | 0.20 | 0.17 |
| LD6-A to X1-MH2 | 0.1483 | 0.1761 |

Body gaps:

| Pair | Before | After |
|---|---|---|
| LD6 / R136 body | 0.35 | 0.32 (rule 0.254) |
| LD6 body to X1-MH2 pad | 0.134 | 0.164 |

## 3. Altium run order

Altium caches compiled scripts by file name. All three scripts have new file and procedure names.

1. **Check the file.** `md5sum "Imported zulu_a7.PrjPcb/zulu_a7_fab_b.PcbDoc"` must print `704a641bb742b2581d059ae0d5f79ad3`.
2. **Rename the old backup.** Rename `Imported zulu_a7.PrjPcb/zulu_a7_fab_b.PcbDoc.pre-microvia` to
   `zulu_a7_fab_b.PcbDoc.pre-microvia-rev3a`. This fix adds no via, so the marker should only verify. If it ever has to
   write, it refuses while a `.pre-microvia` exists.
3. **Back up.** Copy the PcbDoc to `backups/zulu_a7_fab_b.PcbDoc.pre-fix1`.
4. **Run the scripts.** Open the project and focus the Rev 3 PcbDoc.

| # | Script > procedure | Expect |
|---|---|---|
| a | `tools/FabB3_Fix1.PrjScr` > **Fix1** | "Fix1 OK: LD6 at (35.5000, 19.9700), pads 4 of 4 ... 4 pad mask caches invalidated; LD6 dot moved with LD6 to (33.7250, 19.9450) ..." |
| b | `tools/FabB3_Fix1Check.PrjScr` > **Fix1Check** | "Fix1Check PASS" |
| c | `tools/FabB3_Fix1Conn.PrjScr` > **RebuildConnF1** | "removed 0 ...; 0 remain". The log goes to `fix1/connections_after_fix1.txt`. |

Notes on the scripts:

- **Fix1:** "Refusing" means nothing changed. "DO NOT SAVE" means close without saving and reopen.
- **Fix1Check:** read-only. It checks:
  - the dominant rule of LD6-K/A and R84-1/2 is the new rule;
  - each cache reads 0 when computed;
  - the control pads X1-1, X1-MH1, X1-MH2, R81-1 and R136-1 still use `SolderMaskExpansion`, and U2-49 still uses
    `SolderMaskExpansion_U2`.
- **Fix1Conn:** optional, because no copper changed.
- **No Repour All.** No plane-connected copper changed.

5. **Save and close.**
6. **Check the microvia marks:**
   `python -B tools/mark_microvias.py "Imported zulu_a7.PrjPcb/zulu_a7_fab_b.PcbDoc" --laser 0.30/0.15 --expect 1337 --verify`

   Expect "verified 1337". The current file verifies 1337 now (read-only run, 2026-12-10).

   If it prints "VERIFY FAILED", Altium's save dropped the flags:
   1. Run the same command without `--verify`. It marks the vias and writes a new `.pre-microvia`.
   2. Run it again with `--verify`.

   **Expect stays 1337** because no via is added or removed.
7. **Reopen and DRC.**
   1. Run Fix1Check again. Expect PASS.
   2. Run Design Rule Check in Batch, with Component Clearance ticked, using the same 32 rules as
      `docs/drc_j1_dot.drc`.
   3. Expect 0 violations, in particular Minimum Solder Mask Sliver 0. Save the report as `docs/drc_rev3_fix1.drc`.
   4. If Altium marked the board modified, save it and repeat the `--verify` from step 6.
8. **Saved board == plan:**
   ```
   FABB_PCB="Imported zulu_a7.PrjPcb/zulu_a7_fab_b.PcbDoc" FABB_MODEL=tools/route/rev3/fix1/model_saved_fix1.json \
     "C:/Program Files/KiCad/10.0/bin/python.exe" -B tools/route_model.py
   python -B tools/route/led_port/compare_saved.py tools/route/rev3/fix1/base_moved.json tools/route/rev3/fix1/twin_plan.json tools/route/rev3/fix1/model_saved_fix1.json
   python -B tools/prune_stubs.py tools/route/rev3/fix1/model_saved_fix1.json     # 0 dead, open 0
   python -B tools/route_conn.py tools/route/rev3/fix1/model_saved_fix1.json      # open connections 0
   python -B tools/route/rev3/fix1/sliver.py tools/route/rev3/fix1/model_saved_fix1.json   # NO --rules: the rules are now in Rules6
   ```
   Expected results:
   - compare_saved: `MATCH` with **pads 902, tracks 5677, vias 2076**. That is the same as before; only the two LD6 pads
     move. The unfixed board prints DIFFER on LD6-K/A, so the check discriminates.
   - sliver: **0 < rule** and 27 < 0.11, the same rows as `sliver_fix1.txt`. This is the real check that the saved
     Rules6 carries both rules above `SolderMaskExpansion`.
9. **Release.** Run `release_body_gate.py` (expect the same 15 warning pairs) and `mating_gate.py` (expect PASS).
   Regenerate the Gerbers. In GTS/GBS, LD6 must flash 0.9000 x 0.9000 and R84 0.7000 x 0.9000, which is copper size.
   Then rebuild the PCBWay packages.

## 4. Measured versus guessed

| Measured (files, calibrated tools) | Guessed or inferred (confirmed only by the Altium steps above) |
|---|---|
| Every web number. sliver.py matches 964/964 released flashes and reproduces Altium's 4 pairs within 0.0005, with 0 extras. | Script-created rules land at priority 1. Inferred from FabB_SyncRules.pas and U2 sitting at priority 1 in Rules6. Fix1Check's dominant-rule test and sliver.py on the saved file prove it. |
| Copper clearances: judge drc_new 0; copper_margin LD6-A/UART via 0.095. | Invalidating the pad mask caches makes DRC and Gerbers use the new rule. Asar FeatherMaskCache precedent; the DRC in step 7 proves it. |
| Silk, dot and label gaps. | The cathode dot rides with LD6. It did for FabB3_Place on Rev 3; either position is legal and the script accepts both. |
| Body gaps (body_check model). | Altium keeps the microvia flags through a save. Step 6 `--verify` decides. |
| USB hash. | DelphiScript runs clean. Every API name comes from scripts that already ran on these boards, and every called routine is declared (emit_fix1 read-back). The scripts themselves have not been run. |
| Laser count: 1337 on the current file, read-only `--verify`. | Altium DRC 0. A prediction from the gates. |
| Pads/tracks/vias counts. | PCBWay builds 1:1 openings as drawn. U1 precedent on Rev 2. Their CAM could re-add a default expansion: see risks. |

## 5. Risks

1. **The fix depends on 1:1 openings.** If PCBWay CAM applies a blanket mask expansion, the LD6 and R84 webs drop back
   below 0.10 in their tooling. Expect an EQ, not silent damage. Answer it with "1:1 on LD6 and R84 as drawn, like
   U1". Mask misregistration of +/-0.025..0.05 can put mask up to 0.05 onto one edge of a 0.9 mm LED pad or a 0.7 x 0.9 mm
   0402 pad, which is harmless for these joints.
2. **The rules must survive.** Anyone who deletes or re-prioritises `SolderMaskExpansion_LD6` / `_R84`, or re-imports
   rules from another board, brings the slivers back. The DRC catches it.
3. **LD6-A to the UART laser via is 0.095 against the 0.09 rule.** That is thin but legal, and 0.02 above PCBWay's
   0.075 HDI capability. dy -0.035 would raise the X1-1 web to 0.1185 but bring this clearance to exactly 0.090, so it
   was not used.
4. **The 27 pre-existing webs at 0.1000 to 0.1100** on the Bottom power section (U8 / L8 / L9 / C147-C168) and
   R131/R132 are unchanged from the fabricated Rev 2. They are legal; this fix leaves them alone.
5. **Alternative, not taken.** Rules on LD6, R84 and X1 (all 0) with no move at all give a minimum of 0.1335 and leave
   copper byte-identical. It was not taken because it also opens the USB receptacle 1:1, which removes the mask relief
   on the X1 tab rings that carry the connector's mechanical load.
