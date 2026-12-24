# Fab B Rev 6, X3 = Molex 503398-1892: run order in Altium

Plan `{PLAN}` ({STAMP}). Names in curly brackets are filled in by `emit_all.py PLANDIR --run-order FILE`; the copy in `altium/` is the
template. All commands run from `Zulu_A7_Fab_B/Rev_6`. Positions in mm from the south-west corner.

**Stop rule.** On any box other than the one named here, on a script error box or on no box at all: close the PcbDoc WITHOUT saving and go
back to the board saved in step 4. Never run a later script on a half-done board. Nothing is saved from step 5 until the DRC of step 9 is clean.
- `<Proc> OK: ...` go on.
- `Refusing (<Proc>): ... NOTHING was changed.` the board is untouched; the list names the cause. Do not work around it by hand.
- `DO NOT SAVE (<Proc>): ...` the board was changed and is wrong: close without saving, reopen.

Work only in the Rev_6 project. Other revisions have files of the same names; every script refuses them by path. One `X2.EXE` only.
Altium compiles a `.pas` once per session: after a new emit, restart Altium.

## 0. Before Altium (project closed)

1. Plan ready: `gates.txt` of the plan folder says PASS. Then

       python -B tools/route/x3_molex/altium/emit_all.py tools/route/x3_molex/{PLAN}
       python -B tools/route/x3_molex/altium/prove_rev6.py tools/route/x3_molex/{PLAN}

   Expect 8 files in `tools/` and `PROOF PASS`.
2. Board still Rev 5: `python -B tools/route/x3_molex/altium/compare_rev6.py --stage base --plan tools/route/x3_molex/{PLAN}` -> MATCH.
   Copy `zulu_a7_fab_b.PcbDoc` (md5 5884f3b7...) and `zulu_a7_fab_b.PrjPcb` to `backups/` as `.pre-x3-molex`. No
   `zulu_a7_fab_b.PcbDoc.pre-microvia` may lie in the project folder.
3. Schematic and library (`sch_lib_notes.md`, they make their own backups):

       python -B tools/x3_molex_sch.py --dir "Imported zulu_a7.PrjPcb" --dry-run
       python -B tools/x3_molex_sch.py --dir "Imported zulu_a7.PrjPcb"
       python -B tools/x3_molex_lib.py --dir "Imported zulu_a7.PrjPcb"
       python -B tools/x3_molex_sch_proof.py --before backups --after "Imported zulu_a7.PrjPcb"
       python -B tools/x3_molex_lib.py --dir "Imported zulu_a7.PrjPcb" --check

## 1. ECO

4. Open the project and the PcbDoc. Project > Validate: no errors. Design > Import Changes. Disable all rows, then tick only:

   | group | rows |
   |---|---|
   | Change Component Footprint | X3: 3M-2908-05WB-MG -> MOLEX-503398-1892 |
   | Change Component Comment | X3 |
   | Change Component Description | X3, JP3, JP4 |
   | Change Component Parameters | X3 DeviceName, MANF, MANF#, MOUSER#, SPEC; JP3 NOTE; JP4 NOTE |
   | Add Pins To Nets | X3-B to GND, and any other X3 pin Altium lists (its pads are new) |

   Leave off: Remove Net Classes (10), Remove Differential Pair USB, the design-item ID rows (C78, C80, C160-C167, R113-R118), the supply-net
   voltage rows and any other rule row, class members of U7, LD5, LD6, R135, R136, component classes, rooms, every other footprint row (above
   all JP3 / JP4).
   **Stop** if a component would be removed or added, if MOLEX-503398-1892 is not found, or if a row gives X3-A a net.
   Validate, Execute: green on every ticked row. Save, close the PcbDoc.
   `python -B tools/route/x3_molex/altium/compare_rev6.py --stage eco --plan tools/route/x3_molex/{PLAN}` -> `STAGE eco MATCH`. Notes about X3-B
   without a net and about open connections are normal. `python -B tools/param_sync_gate.py` -> PASS.

   Now X3 sits at (8.90, 12.70) rotation 90 **with the card mouth EAST, into the board**, its pads on copper of other nets. Online DRC marks there are
   expected until step 6. This state must never go out: it is the fault of the first HDI boards.

## 2. Scripts (File > Run Script > Browse, pick the .PrjScr, then the procedure named here)

Reopen the PcbDoc and keep it focused. 5 to 8 in this order, nothing saved in between.

5. `FabB6_Place` > **PlaceRev6**

       PlaceRev6 OK: {PARTS} placed; {NPAD} of {NPAD} pads within 0.001 mm with their nets; X3-B on GND; card mouth WEST; dot and 3D body in place; {LABELS}silk REV 2.9.
       before / after: {T0} tracks, {V0} vias

   X3 goes to ({X3_X}, {X3_Y}) rotation 270. Bottom parts moved: {MOVES}. Look at the board: contacts 1-8 at the west edge.
   `0 3D bodies` in a refusal: the library footprint arrived without its body, so step 3 was not done on this library. Stop.
6. `FabB6_Copper` > **CopperRev6**

       CopperRev6 OK: removed {RT} tracks and {RV} vias, added {AT} tracks and {AV} vias on {NETS} nets.
       before: {T0} tracks, {V0} vias
       after: {T1} tracks, {V1} vias
7. `FabB6_Keepout` > **KeepoutRev6**

       KeepoutRev6 OK: the 9 keep-out fills of the 3M are gone, {FILLS} of {FILLS} Molex Top keep-out fills are in.

   Click one new fill: Properties must show a keep-out on the Top Layer with Via, Track, Copper, SMD Pad and TH Pad all ticked.
8. Tools > Polygon Pours > Repour All. `FabB6_Conn` > **ConnRev6**

       ConnRev6: removed n connection objects; 0 remain after re-analysis (expected 0). Next: DRC; save only when it is clean.

   Any survivor is a real open and is listed with its net: do not save.

## 3. DRC, save, microvia marks

9. Design Rule Check with Component Clearance ticked. Allowed here: hole-size violations on new lasers only (at most {NEWLASERS}), because a via made by a script is
   not marked as a microvia yet. Anything else: do not save. Save, close the PcbDoc.
10. `python -B tools/route/x3_molex/altium/compare_rev6.py --stage final --unmarked --plan tools/route/x3_molex/{PLAN}` -> `STAGE final MATCH`.
11. `python -B tools/mark_microvias.py "Imported zulu_a7.PrjPcb/zulu_a7_fab_b.PcbDoc" --laser 0.30/0.15 --expect {LASERS}`, then the same with `--verify`.
    {LASERS} is `counts.lasers` in the plan's `gates.json`. `REFUSED` means the board is not the plan. Move `zulu_a7_fab_b.PcbDoc.pre-microvia` to `backups/`.
12. Reopen, DRC: 0 violations, 0 warnings. Save, close, `--verify` again.
13. `python -B tools/route/x3_molex/altium/compare_rev6.py --stage final --plan tools/route/x3_molex/{PLAN}` -> `STAGE final MATCH`, vias {V1}, lasers and marked both {LASERS}.
    Then the harness on the saved board (its docstring: `harness.py PLANDIR --saved MODEL.json COMPS.json`), and the project gates with the new tables
    (`sch_lib_notes.md`): mating, body, param sync.
