# Asar Feather Rev 2: NPTH clearance to PCBWay's limits (2026-12-01)

PCBWay's answers to the remaining Asar questions (received 2026-11-30) set the non-plated hole limits at **>= 0.25 mm to
traces and >= 0.4 mm to copper pours**. The board rules were 0.127 mm (Clearance_NPTH_Track) and 0.25 mm
(Clearance_Plane_NPTH). The only NPTH on the board are X2's four 2.5 mm mounting holes.

Board: `Asar_feather.PrjPcb/asar_feather.PcbDoc` MD5 `f1e83dd55600e26e6374ad6813db6ab9`, saved 2026-12-01 11:02:05.
Batch DRC 11:01:02: 0 violations, 0 waived, 36 rules (`docs/drc_npth_fix.drc`). 1357 microvias verified; no violation
records in the file. Start: `backups/asar_feather.PcbDoc.pre-npth-fix` (MD5 `267a1388`, the series-R board).

## Findings on the start board (`tools/route/npth_fix/npth_gate.py`, every copper object vs every NPTH hole edge)

| Hole | Copper | Gap (mm) |
|---|---|---|
| (48.26, 2.54) | N$LD0G Top track, 3 segments between the hole and R80-1 | 0.240-0.247 |
| (2.54, 20.32) | C168-1 GND pad (Bottom C0603) | 0.232 |
| all four | L2/L5 pours | 0.25 (rule) |

The N$LD0G corridor between the hole (top edge y 3.79 at x 48.26) and R80-1's pad (bottom edge y 4.20) was 0.41 mm
wide against 0.4024 mm needed (0.25 + track 0.0762 + 0.0762 to the pad): 7.6 um of slack, and R80-1's in-pad VCC3V3 via
stack at (47.775, 4.30) poked 0.05 mm below the pad and narrowed it further. A re-lay alone could not get margin.

## Change (`tools/route/npth_fix/build.py`)

- R80 (0402, Top, rot 180) +0.04 mm in y. R80-1/R81-1 pad gap 0.25 -> 0.21 mm (mask web 0.11).
- R80-1's 4-via VCC3V3 stack (Top-L2, L2-L3, L3-L4, L4-L5) from (47.775, 4.30) to the moved pad's centre (48.05, 4.69):
  centred in the pad instead of overhanging its edge (better for the filled via-in-pad too).
- N$LD0G re-laid: (46.85, 4.025) -> (47.75, 4.025) -> 45 deg -> (47.835, 4.11) -> (48.45, 4.11) -> (48.525, 4.185) ->
  (48.525, 4.75). Hole gap 0.282 mm, 0.092 mm to R80-1, 0.087 mm (unchanged vertical) to R80-1's east edge.
- C168 (Bottom C0603) -0.04 mm in y: C168-1 to the hole 0.271 mm; its GND/PWR_FB1 tracks still end inside the pads.
- Rules (`tools/AsarNpthRules.pas`): Clearance_NPTH_Track 0.25 mm, scope1 `(IsTrack Or IsVia Or IsArc Or IsPad)` (pads
  added); Clearance_Plane_NPTH 0.40 mm. Repour All.

Gates on the plan (corrected gate set, 2026-11-30): route_check 0.0762 0 violations / 0 open; hole_gate PASS (34 drilled
pads included); vip_check / vip_tight PASS; pad_gate (sharp-corner, rule-based mask) PASS; float_gate 0; NPTH gate
min 0.271 mm (C168-1), N$LD0G 0.282 mm.

## Apply (Altium, 2026-12-01)

`tools/FeatherCopper_NpthFix.pas` (emit_copper output, Rev_2 guard: moved 2 parts with pad-1 checks, removed 5 tracks +
4 vias, placed 4 vias + 5 tracks), `tools/AsarNpthRules.pas`, Repour All, `AsarSeriesRConn.pas` (175 nets, 0
connections), DRC (only the not-yet-flagged moved Top-L2 laser), save 10:59, close, `mark_microvias.py --expect 1357` (3
marked; the 2026-11-30 `.pre-microvia` backup moved to `backups/asar_feather.PcbDoc.pre-microvia_2026-11-30_series-r`),
reopen, DRC 11:01:02 0/0, save 11:02:05 (clears the stale hole-size record of the 10:59 save).

## Verified on the saved board

| Check | Result |
|---|---|
| DRC (36 rules: NPTH 0.25 incl. pads, pour 0.40, Component Clearance) | 0 / 0 |
| Saved copper vs `npth_fix/model_placed.json` (`compare_saved.py`) | MATCH: 880 pads, 4763 tracks, 1781 vias |
| NPTH gate on the saved board | PASS, min 0.271 mm |
| Microvias | 1357 verified |
| Release body gate | PASS (0 fail, the 5 pre-existing U7/X2 warnings) |
| Independent check (own OLE decode, `tools/route/npth_fix/verify/`) | PASS: only the intended records changed (plus parts' mechanical primitives/bodies/texts moving with them, the repour, save metadata, and SolderMaskExpansion_SeriesR LAYER UNKNOWN -> TOP normalised by Altium); NPTH minimum tracks 0.2819, pads 0.2713 (C168-1), vias 0.4428, L2/L5 pour copper 0.4000 on all 8 hole/layer cases; changed copper >= 0.0762 to other nets; mask webs R80/R81 0.110, C168-2/L9-2 0.100 (unchanged); new via land fully inside R80-1; nets single islands |

## Not done

- PCBWay release (Gerbers, NC drill, fab_facts, via-in-pad table, BOM/CPL; CPL must carry R80's and C168's new XY).
  - Done since (noted 2026-12-02): the 2026-12-01 Rev 2 release shipped this fix as FAB NOTES change (2), with R80's
    and C168's new XY in its CPL (board 9909beed, `docs/release_2026-12-01.md`). The 2026-12-02 release carries it
    again as change (2), together with the mounting-hole keepout, which moved R80 and C168 once more (board d341acbe,
    `docs/release_2026-12-02.md`).
- The reply to PCBWay (draft in the 2026-11-30 conversation) should state the NPTH update.
  - Since (noted 2026-12-02): change (2) of both releases' FAB NOTES states it ("Your non-plated hole limits of
    2026-11-30"). Whether a separate reply was sent is not recorded here.
