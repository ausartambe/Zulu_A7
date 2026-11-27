# Zulu_a7_no_pmod Rev 4: routing clean-up (2026-11-27)

The owner asked why the UART_FT_CTS# / UART_FT_DTR# routes near U2 formed a sharp V between vias, and asked for that
and "everything else that needs cleaning" to be cleaned up. The V was autorouter output. It was electrically harmless,
but it was not how the board should look. The same router left about 1,500 off-45° segments and 1,500 segments shorter
than their own width across the board.

This was done before the Rev 4 package went out. The Rev 4 release was then rebuilt on the cleaned board
(`docs/rev4_release.md`).

## What changed

| Measure (signal layers) | Before (board 1214130c) | After (board 64aee8b3) |
|---|---|---|
| Track segments | 6,274 | 4,902 |
| Off-45° segments | 1,466 | 485 (about 87 on the excluded USB/XADC pairs, 15 on VU) |
| Segments shorter than their width | 1,504 | 376 |
| Bends under 90° | 13 | 5 (unchanged originals: VU power, FPGA-TCK) |
| Collinear joints | 109 | 73 |
| Exact duplicate tracks | 41 | 0 |
| Via objects | 2,050 | 1,986 |
| Laser microvias | 1,329 | 1,290 |
| Via-in-pad sites | 163 | 162 |

Nets, connectivity, widths, layer use and design rules are unchanged. The BOM and CPL are byte-identical. A
whole-board connectivity check finds 0 opens and 0 dead copper.

## How

All the tools are in `tools/route/gloss/`, and every step was checked against the exact rule checker (`tools/route_check.py`).

1. **Gloss (`gloss.py`).** It finds runs of track on one net, layer and width whose joints are free: no pad, via
   or T-junction. Each run is rebuilt as octilinear doglegs over its own vertices, with every bend at least 90° and no
   inner segment shorter than the track width. Each rebuilt run may grow by at most 10% or 0.5 mm. Each candidate is
   checked against the exact clearances and the board edge.
   - The USB pair and the AIN15/AIN16 XADC pairs are excluded, because their coupling is deliberate.
   - The L2/L5 plane layers are skipped.
   - Result: 974 runs rebuilt.
2. **CTS#/DTR#.** The two nets must cross: CTS# leaves U2 below DTR# and turns north-east, while DTR# turns
   south-east. A crossing-free reroute does not fit, because the Bottom layer has a wide power track there and L3/L4
   carry the SDRAM bus.
   - `cts_dtr.py` searched both options (moving DTR#'s via, and putting CTS# on L3) and found no solution.
   - Instead, CTS# got a clean 45/90° detour around the end of DTR#'s via (`cts_plan.json`, 6.08 mm, was 5.68 mm).
   - Picture: `docs/cleanup_cts_dtr.png`.
3. **Fewer layer changes (`reroute_par.py`).** The 31 nets with the most via sites per connection were each ripped
   and re-routed with vias priced six times higher. A result was kept only if it had fewer via sites, its length
   was at most 1.05 times the old length plus 0.5 mm, it had 0 opens, and it passed the exact check.
   - Kept, 8 nets: LED0_B 15→8 sites, FPGA-TMS 14→8, FPGA-TDI 12→5, N$LD1A 11→6, N$LD0R 8→4, FT-RESETN 8→4,
     CLK-12M-FT 12→9, UART_FT_TXD 8→7. Across these nets, 88 via sites became 51.
   - The other 23 nets found no shorter or cleaner path. The worst of them, CHAN27 and LED0_R, are boxed in by U1's
     ball field and the SDRAM bus. Reducing their vias needs the floorplan re-layout in `docs/` (commit 75b88ba),
     not more routing.
4. **Hand fixes.**
   - CHAN11 on L4: an original knot at X1's MH1 mounting hole was replaced by one 45° entry, with a flat run at
     y 22.125 to clear MH1.
5. **Post-apply fixes from fab_facts** (`patch_led0.py`, `patch_plan.json`). These are the two problems a pure
   clearance check cannot see:
   - **LED0_B.** The new through via sat 0.015 mm from LD0 pad 2, inside its solder-mask opening. That lets solder
     wick down the via of a small LED. The via was moved to (21.80, 10.10), clear of the opening. The orphaned in-pad
     Top-L2 microvia at (21.70, 9.60) was removed.
   - **N$LD0R.** Its L4-L5/L5-Bottom stack had a hole projecting 0.009 mm onto U2 pad 13's GND microvia. The stack
     was moved to (26.30, 12.40), 0.246 mm from that hole.
   - Picture: `docs/cleanup_led0.png`.

## Apply and verify

| Step | Result |
|---|---|
| `FabBCopper_Gloss.pas` (from `final_plan.json`) | removed 3,213 tracks + 134 vias, placed 1,841 tracks + 71 vias, no missing nets |
| `mark_microvias.py --expect 1291` | 56 marked, 1,291 verified |
| `FabBCopper_Led0Fix.pas` (from `patch_plan.json`) | removed 6 tracks + 4 vias, placed 6 tracks + 3 vias |
| `mark_microvias.py --expect 1290` | 2 marked, 1,290 verified |
| `NoPmod_Repour`, `FabB_RebuildConnR2` | 2 polygons repoured; 0 connections remain |
| Save | 12:29:40, MD5 `64aee8b3`, SHA-256 `C0CB80CA...` |
| DRC | 12:29:50: 0 violations, 0 warnings, Component Clearance included |
| Saved board re-extracted (`route_model.py`) | equals the planned model exactly: tracks, vias and pads; 0 opens, 0 dead copper |
| `fab_facts.py` | 0 missing / 0 extra drills; only U2-EP and X4-2 through vias in pads; no new mask-to-via contact; no new projected hole overlap |

Mask cover over tracks next to other nets' openings: the minimum is unchanged at 0.0198 mm (AIN16_N at C113-1). The
count under 0.044 mm went from 37 to 42, but the count under 0.05 mm went from 68 to 61.

## Left as is

- About 380 off-45° and short segments remain. They sit where the neighbouring copper leaves no room for a 45°
  rebuild at the board's clearances. An example is SDRAM-D8 on L4 under U3: a 0.7 mm staircase, with the 0.10 mm
  SDRAM clearance on both sides. They are harmless at these lengths and edge rates.
- The USB D+/D- and AIN15/AIN16 pairs keep their coupled geometry on purpose.
- Layer-hopping on the remaining dense nets is set by placement (see step 3).

## Traps

- **The re-route keeps pin escapes** (RR_KEEP 1.5 mm). That can leave an in-pad microvia whose continuation the
  new route no longer uses: LED0_B here. The prune treats it as live because it touches the pad. After any re-route,
  check fab_facts' via-in-pad and mask-reach lists against the previous release.
- **The exact checker cannot see mask-opening or projected-hole problems.** Run fab_facts before calling a routing
  change done.
- **Run Script shows four "Cannot open file" errors** for the deleted BTN2/Rev_5 scripts still in its history. Dismiss
  each one before the picker appears. A board that is still loading takes those clicks on its canvas. They were only
  selection clicks; the residual diff proved nothing moved.
