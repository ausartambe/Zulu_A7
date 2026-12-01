# r3_final: what was changed at apply time (2026-11-30)

- `silk_edits.json` / `silk.json` keep a 0.15 mm NW tick of U3's north outline. The board DELETES the north segment
  entirely (owner accepted the review advice): the applied silk is `apply/silk_final.json`. Do not re-run merge3.py or
  build silk from silk_edits.json without that change.
- Mask: the board carries rule `SolderMaskExpansion_SeriesR` 0.035 mm on R130 + R133 (tools/AsarSeriesRMask*.pas),
  added after Altium DRC found two diagonal mask slivers that pad_gate.py's corner model missed (see
  docs/dq_series_resistors.md section 5 and apply/review2_gates/).
- Final board MD5 267a1388 (2026-11-30 18:46:59), DRC 0/0, apply/post_apply.py PASS.
