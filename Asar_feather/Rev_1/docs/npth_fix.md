# Asar Feather Rev 1: NPTH clearance to PCBWay's limits (2026-12-01)

Port of the Rev 2 fix (`../Rev_2/docs/npth_fix.md`, board f1e83dd5) to Rev 1. PCBWay's answers to the remaining Asar
questions (received 2026-11-30) set the non-plated hole limits at **>= 0.25 mm to traces and >= 0.4 mm to copper
pours**. The board rules were 0.127 mm (Clearance_NPTH_Track, from the 2026-11-16 fix) and 0.25 mm (Clearance_Plane_NPTH).
The only NPTH on the board are X2's four 2.5 mm mounting holes.

Board: `Asar_feather.PrjPcb/asar_feather.PcbDoc` MD5 `f1c7daee6882f0a92b1ccd700c1a60a3`, saved 2026-12-01 13:48:28.
Batch DRC 13:47:45: 0 violations, 0 warnings, 36 rules (`docs/drc_npth_fix.drc`). 1369 microvias verified.
Start: `backups/asar_feather.PcbDoc.pre-npth-0.25` (MD5 `6169774b`, the 2026-11-28 board).

## Why the Rev 2 plan applies unchanged

Rev 1's board 6169774b is the board Rev 2 was copied from before the SDRAM series resistors (`../Rev_2/backups/
asar_feather.PcbDoc.pre-series-r` has the same MD5), and the series-R work did not touch either X2 corner. The plan built
from Rev 1's own extraction (`tools/route/npth_fix/build.py` on `model_base.json`) is identical, field for field, to
Rev 2's `plan.json`; `build.py` asserts that every track and via it removes exists exactly once.

## Findings on the start board (`tools/route/npth_fix/npth_gate.py`)

| Hole | Copper | Gap (mm) |
|---|---|---|
| (48.26, 2.54) | N$LD0G Top track, 3 segments between the hole and R80-1 | 0.240-0.247 |
| (2.54, 20.32) | C168-1 GND pad (Bottom C0603) | 0.232 |
| all four | L2/L5 pours | 0.25 (rule) |

## Change (same as Rev 2)

- R80 (Top, rot 180) +0.04 mm in y; its 4-via VCC3V3 stack from (47.775, 4.30) to the pad centre (48.05, 4.69).
- N$LD0G re-laid: (46.85, 4.025) -> (47.75, 4.025) -> (47.835, 4.11) -> (48.45, 4.11) -> (48.525, 4.185) -> (48.525, 4.75).
- C168 (Bottom C0603) -0.04 mm in y.
- Rules (`tools/AsarNpthRules.pas`, Rev 1 guard): Clearance_NPTH_Track 0.25 mm, scope1 `(IsTrack Or IsVia Or IsArc Or
  IsPad)`; Clearance_Plane_NPTH 0.40 mm. Repour All.

Gates on the plan (`tools/route/npth_fix/gates.sh` -> `gates.txt`, Rev 2's corrected gate tools of 2026-11-30): NPTH gate
min 0.271 mm (C168-1), N$LD0G 0.282 mm; route_check 0.0762 0 violations / 0 open; hole_gate PASS (34 drilled pads);
vip_check / vip_tight PASS; pad_gate PASS (R80/R81 web 0.110, L9-2/C168-2 0.100 same-net); float_gate 0.

## Apply (Altium, 2026-12-01)

`tools/FeatherCopper_NpthFix.pas` (Rev 1 guard; message: moved 2 parts, removed 5 tracks + 4 vias, placed 4 vias + 5
tracks, no missing nets), `tools/AsarNpthRules.pas`, Repour All, `AsarRebuildConn.pas` (159 nets, 0 connections), save
13:46:37, close, `mark_microvias.py --expect 1369` (3 marked; the 2026-11-27 `.pre-microvia` backup moved to
`backups/asar_feather.PcbDoc.pre-microvia_2026-11-27_led-labels`), reopen, DRC 13:47:45 0/0, save 13:48:28.

## Verified on the saved board

| Check | Result |
|---|---|
| DRC (36 rules: NPTH 0.25 incl. pads, pour 0.40, Component Clearance) | 0 / 0 |
| Saved copper vs `npth_fix/model_placed.json` (`compare_saved.py`) | MATCH: 848 pads, 4913 tracks, 1794 vias |
| NPTH gate on the saved board | PASS, min 0.271 mm |
| Floating copper (`float_gate.py`) | 0 |
| Microvias | 1369 verified |
| Release body gate | PASS (0 fail, the 5 pre-existing U7/X2 warnings) |
| Independent check (workflow wf_69e944d9-ed4, three reviewers with their own OLE decoders, read-only) | PASS on all three: (records) every changed record is intended -- 5 N$LD0G tracks, the 4-via stack, R80/C168 pads, texts, mechanical primitives and bodies moved 0.04, the L2/L5 repour, index caches and save metadata; only the two NPTH rules changed; Connections6 empty, no violation streams; microvia flags on all 1201 lasers. (geometry) NPTH minima: track 0.2819, pad 0.2713 (C168-1), via 0.4428, pour 0.4000 on all 8 hole/layer cases; changed copper >= 0.0762 to other nets (R80-1 0.0869); moved-via hole gap 0.658; via land centred in R80-1 with 0.200 to the pad edge; mask webs R80/R81 0.110, C168-2/L9-2 0.100 (unchanged); 159 nets, one island each. (rules) DRC ran on the Rev 1 file after the copper and microvia marking and before the final save; the final save changed no copper or rules; the two corners match the Rev 2 board exactly (copper, pours, rules) |

Reviewer notes (none blocking): the pour cut-outs sit at exactly 0.400 mm, so there is no margin over PCBWay's 0.40 mm.
On L2 the larger NPTH void at (48.26, 2.54) merges with the antipad of the VCC3V3 via at (49.20, 4.125). This leaves no
sliver: the sharpest copper angle is 114.9 deg. Two findings predate this change: 17 VU tracks are stored twice, and the
`Name = 'X1-'` term in the NPTH rules' scope2 matches nothing (X1's holes are the plated MH1/MH2). On the re-save,
Altium re-keyed MODELID/MODEL.CHECKSUM on all 182 bodies; the body geometry is unchanged.

## Not done

- PCBWay release for Rev 1 (Gerbers, NC drill, fab_facts, BOM/CPL with R80's and C168's new XY). The 2026-11-28
  PROVISIONAL packages in `fabrication/` and `assembly/` predate this change and are superseded.
  - Done since: this fix was never released on its own. The 2026-12-02 PROVISIONAL release carries it as change (1),
    together with the mounting-hole keepout (board 8a6e6844, which moved R80 and C168 again): `docs/release_2026-12-02.md`.
