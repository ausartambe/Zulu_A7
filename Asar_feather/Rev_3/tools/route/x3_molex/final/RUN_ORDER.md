# Rev 3, X3 = Molex 503398-1892: run order

Stop rule: on any report other than the one named, on a script error box or on no message at all, close the document
WITHOUT saving and go back to the board saved in step 4 (or to backups/). Never run a later script on a half-done board.
The scripts are in `Rev_3/tools/`. Work only in the Rev_3 project; Rev_2 has files of the same names (every script refuses them).

0. Rev_3 project closed in Altium. Back up `asar_feather.PcbDoc` (9f45232b) and `asar_feather.PcbLib` (9cc2ac8e) to
   `backups/` as `.pre-x3-molex`. No `asar_feather.PcbDoc.pre-microvia` may exist.
1. `python -B sch/x3_sch_molex.py --apply`, then `--verify` (it makes its own backup of sheet 3).
2. Open the PcbLib alone. `DrawMolexMX1` (AsarLibMolex_MX1): SAVE, 14 pads, 2 arcs. Save and close the PcbLib.
   `python -B altium/check_lib_mx.py final` must name one fault only, "0 3D bodies, expected 1" (the checker expects the
   final library since 2026-12-16). Do not add the body yet: with it, the update in step 3 would bring it to the board and
   step 5b would refuse. Add it after the last step: Tools > Manage 3D Bodies for Current Component, the polygon of
   Mechanical 3, height 1.40 mm, layer Mechanical 13, save; then the checker must PASS. If the arcs fail: close without saving and draw the dot as a short
   0.40 mm wide track (change emit_lib.spec()).
3. Open the project. Design > Update PCB. Disable All, then enable only: X3 footprint, comment, description and
   parameters; pin X3-B to GND; the parameter rows of JP3, JP4 (NOTE) and U1 (GATE), old text drift.
   Leave off: design-item IDs, net-class and component-class rows, the USB differential pair, rooms, supply-net rules.
   Stop if a part would be removed or X3's pads cannot be matched.
4. Execute, save, close, reopen. Until step 5c the new pads lie on eight objects of other nets (VCC3V3 laser 49.425,11.555;
   N$LD0B via 40.075,4.550; GNDADC via 38.175,18.300; GND vias 37.200,10.980 and 37.295,11.385 with their track;
   two CHAN-CLK tracks from 36.950,8.100 to 38.900,7.500). Those online DRC marks are expected.
5. On the PcbDoc, in this order, without saving between them:
   a. `PlaceX3MolexMX1` (AsarX3Place_MX1): 6 of 6 parts, 24 of 24 pads, REV3.
   b. `X3BodyMX1` (AsarX3Body_MX1): one body, 1.40 mm high.
   c. `CopperX3MolexMX1` (FeatherCopper_X3Molex_MX1): -114 tracks -46 vias +55 tracks +56 vias = 4744 tracks, 1809 vias.
   d. `X3KeepoutMX1` (AsarX3Keepout_MX1): 2 old fills gone, 13 of 13 in.
6. Repour All. `RebuildConnMX1`: 0 open connections. DRC with Component Clearance: only hole-size violations on the new
   lasers, which are not yet marked as microvias (22 on 2026-12-16: 21 blind, 1 on L4-L5), nothing else. Save, close.
7. `python -B tools/mark_microvias.py Asar_feather.PrjPcb/asar_feather.PcbDoc --expect 1386`, again with `--verify`.
   Move the `.pre-microvia` file to backups/.
8. Reopen, DRC 0/0, save, close, `--verify` again.
9. KiCad python: `ASAR_MODEL=<model.json> tools/route_model.py`, then
   `tools/comps_from_board.py <comps.json> tools/route/x3_molex/final/body_mech_x3.json`; then
   `altium/post_apply_mx.py final <model.json> <comps.json> <PcbDoc>`: POST_APPLY_MX: PASS. `tools/param_sync_gate.py`: PASS.

Run on 2026-12-16, 09:20 to 09:30: every step gave the expected report. Record: `docs/x3_molex.md`.
