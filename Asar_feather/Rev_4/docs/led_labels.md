# Asar Feather: LED silkscreen labels DONE and RXTX (2026-11-28)

The owner asked whether LED labels (LD0, LD1, LD2, ...) could be added to the top silkscreen. After the feasibility
study below they chose **DONE + RXTX only**.

## Size

0.8 mm height, 0.15 mm stroke, Altium stroke font: PCBWay's published minimum (capabilities page: character height
0.8 mm, line width 0.15 mm; their help centre refused 0.5/0.1). It is the size of no-PMOD Rev 4's LED labels. 0.6/0.12
is below the minimum and was not used.

## Feasibility (`tools/route/led_labels/find_spots.py`, port of no-PMOD's)

Rules: 0.26 mm from every Top / through pad (Silk To Solder Mask 0.254 mm, pads) and every printing Top Overlay object
(Silk to Silk 0.254 mm); 0.3 mm inside the board edge; off every Top part body; nearer its own LED than any other by
0.3 mm. Silk may cross vias (all tented or plugged). Picture: `docs/led_labels_candidates.png`.

| LED | Label | Result |
|---|---|---|
| LD5 | DONE | Legal, directly above LD5 (0.275 mm from its pads) -- **placed** |
| LD6 | RXTX | Legal, rotation 90 at the west edge beside LD6, clear of the micro-B shell (starts y 7.68) -- **placed** |
| LD0 | LD0 | Legal, but on BTN's body edge and on the "BTN" text's baseline 0.39 mm away: reads as "LD0 BTN" -- not used |
| LD1 | LD1 | The script's spot sits on U1's pin-1 corner; an in-row spot (28.47,4.22)-(30.49,5.17) exists at the 0.26 mm floor -- not used |
| LD2 | LD2 | No spot (R83/R84 0.20 mm north, the MO text 0.31 mm south); needs R83 moved ~1.7 mm + reroute |
| LD3 | PWR | No spot (X2 mounting hole, X2 pin 1, LD4 at 1.3 mm pitch, U2); needs a relayout of the LD3/LD4 cluster |
| LD4 | CHRG | No spot; one opens if R136 moves 0.20 mm north (zero slack to the X2 hole, via stub needed) |

Independent check (workflow wf_35e18286-f56): a refuter re-extracted every obstacle from the PcbDoc and searched all
rotations at a 0.01 mm grid without finding a spot for LD2/LD3/LD4; a verifier measured the four legal spots and
recommended DONE and RXTX only. Script note from the refuter: the search window is applied to the text anchor, not
the box, so boxes west/south of an LED are under-sampled (LD1 has far more legal boxes than the script lists); it does
not change the LD2/LD3/LD4 result.

## Applied

- `tools/AsarLedLabels.pas` / `.PrjScr`: free Top Overlay texts, stroke font, 0.8 / 0.15 mm:
  - `DONE` anchor (4.955, 7.560), rotation 0; ink (4.88, 7.485)-(7.963, 8.435)
  - `RXTX` anchor (1.180, 4.335), rotation 90; ink (0.305, 4.26)-(1.255, 7.343), 0.305 mm from the west edge
  (Altium's BoundingRectangle reports half a stroke more per side: 4.805..8.037 / 0.230..1.330.)
- Board saved 2026-11-28 09:10:42, MD5 `6169774b`, SHA-256 `6A294CC7...9C7B8C5B`; backup
  `backups/asar_feather.PcbDoc.pre-led-labels` (MD5 5692230e). DRC 09:10:57: 0 violations, 0 warnings, 36 rules
  (`docs/drc_led_labels.drc`).
- Read back from the saved file: free Top texts 27 -> 29, exactly DONE and RXTX at the planned anchors, size and
  rotation; `route_model.py` of the saved board equals that of 5692230e (copper identical).
- Gerbers 09:12, NC drill 09:13 (the dialog had reset after the board reopened: "separate plated / non-plated" and G85
  re-ticked). Against the 2026-11-27 package: GTO gains only the two labels' strokes (x 0.38-7.35, y 4.34-8.36 mm);
  every other Gerber differs only in its `TF.SameCoordinates` UUID; all drill files are byte-identical.
- Release date 2026-11-28 (`package_fabrication_release.py`, `generate_pcbway_assembly.py`; pre-edit copies
  `backups/*.pre_led_labels`); the FAB notes now open with a paragraph saying only the top silkscreen changed.
  - `fabrication/Asar_Feather_PCBWay_Fabrication_2026-11-28_PROVISIONAL.zip` PASS, SHA-256 `F4CA5F17...DD081162`
  - `assembly/Asar_Feather_PCBWay_Assembly_2026-11-28_PROVISIONAL.zip` PASS, SHA-256 `C4E7A6F4...3F4BD43D`;
    BOM and CPL byte-identical to 2026-11-27.
  - The 2026-11-27 zips are in `backups/*_led-labels_superseded.zip`.
- Board pictures re-rendered (`picture_dump.py`, `board_pictures.py`; the picture's bold font draws the labels larger
  than they print).
