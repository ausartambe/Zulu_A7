# Fab B Rev 2: LED silkscreen labels CHRG, LD0, LD6 (2026-11-28)

Owner: "is there room to add LED silkscreens on Fab b?" -> after the study below, "CHRG, LD0, LD6".

## Size and rules

0.8 mm height, 0.15 mm stroke, stroke font (PCBWay's published minimum; as the Asar Feather and no-PMOD labels).
Each label >= 0.26 mm from pad copper (Silk To Solder Mask 0.254, measured to copper) and printing silk (Silk to Silk
0.254), off part bodies, nearer its own LED than any other by 0.3 mm. Silk may cross vias (all tented).

## Study (`tools/route/led_labels/find_spots.py`, picture `docs/led_labels_candidates.png`)

| LED | Result at 0.8 mm |
|---|---|
| LD4 | "CHRG" north-west of LD4 or "LD4" west of it -- **CHRG placed** (tells the two red LEDs apart: power good / charging) |
| LD0 | "LD0" west of LD0, 1.7 mm east of the "BTN" text so they do not read as one -- **placed** |
| LD6 | "LD6" east of LD6 in its row -- **placed**; "RXTX" only fits below the row and reads as R136's / Q1's label (not used) |
| LD3, LD5, LD2, LD1 | no legal spot: 2.25 mm clear east (to U2's pins) and 1.35 mm west (to BTN's body) against ~2.5 mm needed; vertical text is longer than the 1.6 mm pitch and cannot say which LED it names. Only a relayout (~1.9 mm pitch or U2 ~0.3 mm east) would help |

Independent check (workflow wf_55c5f900-1b3): the refuter re-extracted every obstacle and searched all orientations at
0.01 mm -- 0 spots for LD1/LD2/LD3/LD5, no small move unlocks one (single characters "1"/"2"/"P" would fit west of the
anodes; not used). The verifier confirmed the three spots against the Gerbers: the ink box is Altium's DRC box on
this board, gaps 0.267-0.282 mm (exact anchors required).

## Applied

- `tools/FabBLedLabels.pas`: free Top Overlay texts, 0.8 / 0.15 mm, rotation 0 -- CHRG (17.925, 18.185), LD0
  (18.625, 7.835), LD6 (36.800, 20.000).
- Board saved 18:23:41, MD5 `f3a2a8a8`, SHA-256 `20A754C7...B7D0F05C`; backup `backups/zulu_a7_fab_b.PcbDoc.pre-led-labels`
  (a30f7951). DRC 18:23:57: 0 / 0 (`docs/drc_led_labels.drc`). Read back: free Top texts 37 -> 40, exactly the three at
  the planned anchors; copper identical; 1309 microvias.
- Gerbers 18:25:08, NC drill 18:25:56 (G85). Against the first 2026-11-28 build only the GTO changed (the three
  labels' strokes), aperture-resolved.
- Release rebuilt (still 2026-11-28; `fab_notes.py` THIS ISSUE / LED-port paragraphs name the labels, SILK_LABELS checks
  them): fabrication ZIP SHA-256 `4E4BDC6A...44F63A4FD` PASS, assembly ZIP `624B2D4A...490084FF3` PASS (BOM / CPL unchanged).
