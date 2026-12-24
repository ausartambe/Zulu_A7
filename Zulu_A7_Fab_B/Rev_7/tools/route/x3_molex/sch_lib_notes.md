# X3 = Molex 503398-1892: schematic, library and gate tables (Fab B Rev 6, 2026-12-16)

Written before the change was applied. Applied to the live folder on 2026-12-16; the result is in `docs/rev6_layout.md`.

## Order of use
Altium closed. From `Rev_6`:

    python -B tools/x3_molex_sch.py --dir "Imported zulu_a7.PrjPcb" --dry-run
    python -B tools/x3_molex_sch.py --dir "Imported zulu_a7.PrjPcb"
    python -B tools/x3_molex_lib.py --dir "Imported zulu_a7.PrjPcb"
    python -B tools/x3_molex_sch_proof.py --before backups --after "Imported zulu_a7.PrjPcb"
    python -B tools/x3_molex_lib.py --dir "Imported zulu_a7.PrjPcb" --check

On the live folder the old files go to `backups/<name>.pre-x3-molex`; a second run is refused. Run the proof before Altium saves
the sheets again: it expects the Rev 5 sheets in `--before` and the tool's own output in `--after`. The MD5 of the written files
differs from run to run (OLE time stamps), the streams do not; compare with the proof, not by MD5.

## What changes
| file | change |
|---|---|
| `zulu_a7_3.SchDoc` | X3: description, AllPinCount 12 -> 14, DeviceName, MANF, MANF#, MOUSER#, Comment, SPEC, footprint model MOLEX-503398-1892. Pins A (DET_SW) and B (DET_LEVER) back at their places of before 2026-12-03, No-ERC cross on A, wire + GND port on B. The 4-line note. 13 records changed (one is the header count), 5 inserted, none deleted |
| `zulu_a7_4.SchDoc` | JP3 and JP4, description and NOTE: "a strip would sit on X3's shell" was true for the 3M only. A strip (2.54 wide) ends at y 19.73, the Molex housing at YC + 6.55. The advice stays (no strip, flying leads or pogo pins): over JP4 its body would reach x = -0.01, the V-scored edge. 4 records changed |
| `zulu_a7.PcbLib` | footprint MOLEX-503398-1892 added (34 -> 35), byte for byte Asar Rev 3's, with its 3D body. All other footprints byte-identical; of the library's own streams only the name list and the description list grew |

`MICROSD_CONDM3D-SF` stays as the name of X3's schematic symbol (LibReference, DesignItemId), as on the Asar. Sheets 0, 1, 2, 5, 6
need no change. The SPEC text after ` -- ` (side, second source, drawing) does not reach PCBWay's BOM: `buyer_spec()` gives
"microSD push-push, 1.28 mm high, 0.5 A, 10,000 cycles; shell G1-G4 + detect lever B on GND; detect switch A open (not used)".

## ECO (Design > Update PCB Document): rows to expect
Predicted by comparing the new sheets with the Rev 5 PcbDoc (all 211 parts: footprint, description, parameters, comment, pin nets);
the old sheets give no row in the same comparison.

| group | rows |
|---|---|
| Change Component Footprint | X3: 3M-2908-05WB-MG -> MOLEX-503398-1892 |
| Change Component Comment | X3 |
| Change Component Description | X3, JP3, JP4 |
| Change Component Parameters | X3 DeviceName, MANF, MANF#, MOUSER#, SPEC; JP3 NOTE; JP4 NOTE |
| Add Pins To Nets | X3-B to GND. Altium may list the other X3 pins too, because their pads are new. X3-A must get no net |

Untick, as on Rev 5 (seen before on this project, not caused by this change): Remove Net Classes (10), Remove Differential Pair USB, the
15 design-item ID rows (C78, C80, C160-C167, R113-R118), the 4 supply-net voltage rows and any other rule row, class members of U7, LD5,
LD6, R135, R136, whole component classes, rooms, and any footprint change other than X3's, above all JP3 / JP4.
Stop if the ECO wants to remove a component or cannot find MOLEX-503398-1892.

## Position and rotation: the ECO leaves X3 facing the wrong way
The ECO keeps the old origin (8.90, 12.70) and rotation 90. The 3M footprint has its mouth at +Y, the Molex one at -Y, so right after the
ECO **the card mouth points EAST into the board**. This is the fault of the first HDI boards; `mating_gate.py` with the proposed table
fails this state, as it should. The place script must set

    rotation 270, origin (XF + 7.025, YC), Top

After the ECO save, close and reopen the PcbDoc, then check that X3-B is on GND and X3-A has no net (a pad net set by an ECO was once
lost on save here; the place script should set B again with Net.AddPCBObject, as `AsarX3Place_MX1.pas` does).
The 3D body is in the library footprint, so do not also run an X3Body script (the Asar did, its library had no body yet). Count 1 body on X3.

Limits found for YC (the board frame: local x -> y = YC - x, local y -> x = XF + 7.025 + y):

| limit | reason |
|---|---|
| **YC <= 12.938** | `mating_gate.py`: the reversed-card strip (Molex note 9, 0.50 + 0.25 margin) reaches pad JP4-3. SPEC.md now allows 11.10 to 12.93. `gates_mx.py` uses the 0.50 without the margin and only warns about a land in it, from YC 13.19 on, so a plan at 12.94 .. 13.2 passes the harness and the release then stops |
| YC <= 13.02 | silk line north of the housing, 0.254 to the JP3-1 / JP4 mask openings |
| YC >= 11.09 | pin-1 dot, 0.254 to the silk text AI1 |

## Where the final XF / YC goes
One place: the token `<<X3-POS>>` in the `_note` of `body_mech.proposed.json`.

    sed -i 's/<<X3-POS>>/(7.825, 12.700)/' tools/body_mech.json        (example: XF 0.80, YC 12.70)

No sheet text, no footprint and no number in the three tables depends on XF or YC.

## Proposed gate tables (whole files, not installed)
`mating.proposed.json`, `body_mech.proposed.json`, `body_heights.proposed.json` replace `tools/mating.json`, `tools/body_mech.json`,
`tools/body_heights.json` once the board carries the Molex. Installed earlier, the body gate fails X3 on the Rev 5 board by design.
* mating: new entry from the Asar's table, face_out -1.00 .. 0.00 (V-scored edge), housing height 1.40 (maximum, the assembly notes
  print it beside the V-cut; the Asar has the nominal 1.28). The Asar's `pad_edge_min` is a feature of its gate only and is not used.
* body_mech: X3 replaced (keyed by designator). `offs_max` is for information, this board's `body_check.py` does not read it.
* body_heights: 1.40 and the part's source entry. The 3M and DM3D-SF entries stay in mating and body_heights, as in the last swap.

Tested with the project's gates on the Rev 5 board data with X3's pads replaced: both gates pass at XF 0.50 and 0.80 for YC 11.0 .. 12.938
(card ends 5.70 / 5.40 mm past the edge when ejected); they fail for YC 12.95, 13.0, 13.2, for the state right after the ECO, a mirrored
land, rotation 0, XF -0.20 and 1.10, and for the Molex board with the old tables.

## Still naming the 3M, for the release step (not touched here)
* `tools/fab_notes.py`: `X3_PATTERN`.
* `tools/generate_jlcpcb_assembly.py`: the two LCSC tables, `STALE_MPNS` (add 2908-05WB-MG), the package name table, `EDGE_LINE_NOTES`
  (its text also says "lock pads"), `REFLOW_LIMITS` (3M rating; the Asar's `PROCESS_SPEC` has the Molex limits), `DESCRIPTION_OVERRIDES`.
* `tools/board_illustration.py` draws X3 as a plain shell with the signal pads at its back; the Molex has them at the card mouth (picture only).
* The schematic PDF must be exported again.

## Second check (another worker, 2026-12-16, own readers)
Both gates were run from their command lines on whole scratch PcbDocs: the Rev 5 board with X3 replaced by the new library footprint
(916 pads). Body and mating gate PASS at (XF, YC) = (0.80, 12.70), (0.50, 11.00) and (0.80, 12.938), pad fit residual 0.0000 mm, rotation 270.
The mating gate FAILS at YC 12.95, right after the ECO, with a mirrored land and with the front 0.20 mm over the edge; the body gate does not see
those four states. The proposed table also fits the saved Asar Rev 3 board (Bottom, residual 0.0000), where only face_out differs.

## Not checked
* Nothing was opened in Altium: the sheets, the library, the ECO rows and the body's arrival are predictions from the files.
* Mouser number 538-503398-1892 is the Asar's, built from Mouser's Molex prefix; no record of a lookup.
* GCT MEM2080-00-128-00-A as second source is named in the texts as not approved; its drawing was not read here.
* In the sheet picture the pin names DAT0/DOUT and DET_SW stand 0.3 units apart (no overlap), the same as on Asar sheet 3.
