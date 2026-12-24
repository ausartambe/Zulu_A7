# -*- coding: utf-8 -*-
"""Generate and validate a Zulu A7 assembly release.

The BOM is read from the current Altium schematics. Component locations,
rotations, layers, and pad geometry are read from the current PcbDoc.

    python tools/generate_jlcpcb_assembly.py                      (PCBWay, the default since 2026-10-07)
    python tools/generate_jlcpcb_assembly.py --assembler jlcpcb   (the old JLCPCB release files)
    python tools/generate_jlcpcb_assembly.py --pcb <PcbDoc> \
        --assembly-dir <output-dir> --release-prefix <filename-prefix> \
        --release-name <drawing-title> --assembler-neutral

PCBWay mode writes <RELEASE_PREFIX>_PCBWay_BOM.csv in PCBWay's BOM template columns (MPN identities, DNS
rows, X2 as its header-strip part number(s) from X2_STRIPS, J1 and X2 as "Ship loose" lines, per-line
instructions), <RELEASE_PREFIX>_PCBWay_CPL.csv with the SMT parts only (PCBWay's centroid rule), and
PCBWay-specific assembly notes.

FAB B COPY (2026-11-11): copied from Zulu_Altium_VS_Code/tools/generate_jlcpcb_assembly.py and
retargeted to Zulu_A7_Fab_B (zulu_a7_fab_b.PcbDoc + its zulu_a7_0..6 schematics). Changes from the
original: the board-specific constants below, the LTC3556 (U8) + SC189A (U7) power block in the
per-MPN tables and the notes (the bq24232 and the three-SC189 text are gone), the PCBWay panel basis
(1x4, 5 mm V-cut rails at the short ends), MPN_MANUFACTURER (corrects schematic MANF fields that do
not match the MPN's maker), STALE_MPNS (parts removed from the design, checked absent) and the
assembly ZIP. Run it with no arguments:

    python tools/generate_jlcpcb_assembly.py

FAB B REV 2 (2026-11-11): copied from Rev_1/tools (Rev 1's constants) and retargeted to the Rev 2 board,
Rev_2/Imported zulu_a7.PrjPcb/zulu_a7_fab_b.PcbDoc (md5 33023787, saved 2026-11-12 00:16 with the silkscreen title ZULU A7 2.2; the layout
change is in docs/rev2_layout.md: X1 and X4 2.54 mm west, X2 pads 10 and 30 to x 36.83, U10/R96/R84/R86
moved off X1's mounting holes). Changed from Rev 1:
- the release names (RELEASE_PREFIX, RELEASE_NAME, FAB_ARCHIVE, FAB_NOTES, ASSEMBLY_ARCHIVE): the Rev 2
  release names; RELEASE_DATE, the board size, panel and thickness are unchanged;
- X2_STRIPS: Rev 1's 2 x PRPC009SAAN-RC + 2 x PRPC011SAAN-RC became 4 x PRPC010SAAN-RC (Rev 2 schematic
  X2 MANF# "4x PRPC010SAAN-RC" and SPEC, zulu_a7_2.SchDoc). check_x2() now holds the table to the
  schematic MANF# AND to the strip runs found in the board's X2 pads (Rev 1 trusted the table), and the
  notes' X2 text is generated from the table instead of being written out;
- x2_housing_neighbours() takes the strips from the board's pad runs instead of splitting at x 33.0;
- source_line() says when the PCB is untracked (Rev_2 was not in git when this release was made).
Every check Rev 1 made is still made.

FAB B REV 2 SYNC (2026-11-20): the board now carries the no-PMOD Rev 2 changes (docs/sync_altium_steps.md): U2 is
the FT2232HQ-REEL (QFN-64, exposed pad EP on GND with in-pad laser microvias), X4 the side-entry SMD
S2B-PH-SM4-TB(LF)(SN), U10 the 93LC46BT-I/MS (MSOP-8), the 16 SDRAM DQ series resistors R119-R134 (Yageo
RC0201FR-0722RL) were added, and U4, R34, C87, C88, C94, C99, C106 and R1 moved off other parts' bodies. The general
changes the no-PMOD copy (Zulu_A7_no_pmod/Rev_2/tools/generate_jlcpcb_assembly.py, 427960e) made are brought over:
- U2 / X4 / U10: LCSC codes, package names, BOM line notes and every notes paragraph that named the LQFP, the B2B or
  the SOIC; the FT2232HL-REEL, the B2B/S2B-PH-K-S variants and 93LC46BT-I/SN are STALE_MPNS now;
- R119-R134: a BOM line note, a notes paragraph saying they are SI-critical and must be placed exactly per the CPL,
  check_series_r() (one Yageo RC0201FR-0722RL line; every part on the board at the no-PMOD pose: side, rotation,
  pad-extent centre within 5 um) and the same check on the written BOM/CPL in validate(). The poses come from
  tools/route/sync_altium/sync_data.json (md5-checked; the no-PMOD board at 427960e) instead of the no-PMOD plan;
  the in-pad via sites on them are MEASURED (tools/fab_facts.json) instead of read from the plan;
- check_outline() (Board6 outline = BOARD_WIDTH x BOARD_HEIGHT) and check_footprints() (schematic footprint =
  PcbDoc pattern);
- board_vippo(): the whole-board via-in-pad paragraph, from tools/fab_facts.json, which must have measured this
  PcbDoc; Fab B accepts NO through via in an SMD pad (tools/fab_notes.py through_in_pad_problem);
- the release body gate (tools/release_body_gate.py) runs before anything is written;
- short_edge_parts() breaks distance ties by designator and the drawings are saved without PyMuPDF's random /ID,
  so a rerun writes byte-identical files; the drawing detail windows are computed from BOARD_WIDTH (the same
  36.5 / 33.35 mm on the 69.85 mm Rev 2 board; 35.87 / 32.72 mm on the 68.58 mm Rev 4 board).
Fab B keeps: J1 (Sullins PPTC062LFBN-RC) and R26-R33 (RC0201FR-07200RL) with their LCSC codes and notes, the
through-hole parts J1 + the four X2 strips, the agreed 1x4 panel (PCBWay approved it for the 69.85 mm board; Rev 4
is 68.58 mm), JP3/JP4 (at the east end on Rev 2, above X3 on Rev 4). New here: validate() refuses an order number in any output name or in the notes, and
RELEASE_DATE (2026-11-20; None makes configure() refuse) dates the archives.

HEADERS SHIPPED LOOSE (2026-11-21, the board owner: "let's also have the headers be shipped loose on all boards"; the
Asar Feather's pattern, Asar_feather/Rev_1/tools/generate_pcbway_assembly.py LOOSE_PARTS): in PCBWay mode the two
through-hole headers, J1 (Sullins PPTC062LFBN-RC, 2x6 female Pmod socket) and X2 (4 x Sullins PRPC010SAAN-RC), are
still BOUGHT by PCBWay, same MPNs and quantities per board, but NOT soldered: they are packed loose with each board.
- LOOSE_PARTS / LOOSE_TYPE / loose_note(): the BOM keeps their two lines in place (same Item #, MPN, maker, Qty,
  description) with Type "Ship loose", the package marked "(not placed: shipped loose)" and the instruction "SHIP
  LOOSE - do not solder, pack with each board ..." in place of the old hand/selective-solder notes (X2_NOTE and J1's
  PCBWAY_LINE_NOTES entry are gone). check_loose() holds LOOSE_PARTS to the schematic MANF#/MANF and to X2_STRIPS,
  and requires every fitted part without SMD pads to be loose (so the through-hole count stays 0).
- fitted_refs() / loose_refs() / dns_refs(): "fitted" (placed by PCBWay) no longer includes J1 and X2. The CPL never
  held them (no SMD pads) and is unchanged; the notes' counts and the scope lines now exclude them; Number of
  Through-Hole Parts = 0; the only hand soldering left is X1's shell stakes; the X2 housing fit check left the notes
  (x2_housing_neighbours() is gone; the release body gate still checks the housings for us). Their bare plated holes
  stay on the board, so the short-edge list still names them, marked LOOSE_EDGE_MARK.
- Drawings: X2's labels (bottom; red text in a white box, no outline) and J1's (top; the same red text inside a dashed
  grey outline) read "holes left empty - shipped loose"; neither gets pin-1 dots; the footer (LOOSE_LEGEND) says the
  dots mark PLACED multi-pin parts, that a dashed grey outline with a red "DNP" label is not placed and that a red
  "holes left empty" label is a header shipped loose.
- validate(): the loose lines must be exactly LOOSE_PARTS (designator, MPN, maker, Qty) with the instruction, absent
  from the CPL, and no placed line may be through-hole; the X2 checks now expect Type "Ship loose"; the notes must name
  every loose line and say Number of Through-Hole Parts = 0 without any selective soldering; each drawing must label
  its loose designators' holes as left empty; the fabrication ZIP the notes name must exist in fabrication/, carry
  the current FAB_NOTES, and that FAB_NOTES must describe this PcbDoc (SHA-256).
- RELEASE_DATE 2026-11-21 dates this assembly release; FAB_RELEASE_DATE (2026-11-20) keeps naming the unchanged
  fabrication ZIP, which this change does not touch.
The JLCPCB and neutral modes are unchanged (loose_refs() is empty there): they still list J1 and X2 as fitted THT.

REVIEW FIXES (2026-11-21, same release day):
- validate() reads the notes through loose_notes_problems(): no item (bullet or paragraph) outside the SHIPPED LOOSE
  paragraphs and the "Loose parts" form line may name a loose designator (J1, X2) and contain solder / fit / mount /
  populate / depanel wording (FIT_WORDS), and inside those controlled items such wording may only be
  LOOSE_NOTE_PHRASES ("do NOT solder them", "we solder it ourselves", ...). So the old "Then hand-solder J1, X2 and
  ...", "Depanel before fitting J1 and X2", "leave it unpopulated" and order-review lines cannot come back. The
  scope, reflow, panel ("V-cut separating tool" for "depanelizer"), legend ("not placed (DNS)") and order-review
  lines were reworded so that no other item pairs J1/X2 with such a word.
- The short-edge list names the loose parts again (J1 and X2 keep their plated holes 0.51 / 1.24 mm from the V-cut
  edges), each marked LOOSE_EDGE_MARK; validate() requires every such entry.
- Drawing footer and notes legend now say what is drawn (LOOSE_LEGEND); validate() requires it on both drawings and
  refuses the old "dashed red label" wording in the drawings and the notes.

SILKSCREEN RE-ISSUE (2026-11-24): the board (md5 d75b482a, was 14a06f6d) changed on the top silkscreen only (X2 pin
names into the pin-number row, pin numbers removed, title 1.23 mm down, free 'U1' / 'U4' labels), so the fabrication
package was re-issued as ..._Fabrication_2026-11-24.zip: RELEASE_DATE and FAB_RELEASE_DATE are both 2026-11-24. No
code changed; the BOM and CPL are expected byte-identical to the 2026-11-21 release.

MATING GATE (2026-12-03, docs/x3_3m.md "Mating gate"): the Hirose DM3D-SF at X3 was released with its card mouth
facing EAST into the board while these notes said "the card opening faces the left board edge" -- the sentence was
typed, not computed. main() now runs tools/mating_gate.py right after the body gate (FAIL stops the release before
anything is written) and keeps its per-connector result in MATING; every "opens toward / faces the ... edge" word in
the notes (X1, X3, X4 in the PCBWay notes; X1, X3 in the JLCPCB/neutral notes) comes from mating_edge(), and the X3
sentence (part, side, opening, edge) is built whole by x3_card_note(). mating_edge() refuses unless the gate found
that connector's mating face at a board edge, pointing out of the board. With the computed words equal to the old
typed ones the notes are byte-identical. Not changed: the X4 BOM line note in PCBWAY_LINE_NOTES still types
"the plug opening faces the bottom board edge" (the gate checks X4 physically; the notes' X4 word is computed).

X3 SWAP (2026-12-03, docs/x3_3m.md): X3 is the 3M 2908-05WB-MG push-push microSD socket (LCSC C3177012, as no-PMOD
Rev 4), card opening at the west edge; DM3D-SF joined STALE_MPNS. The BOM line notes of the edge connectors X3 and X4
moved from PCBWAY_LINE_NOTES to EDGE_LINE_NOTES, whose edge words come from mating_edge() like the notes' (the X4
line is byte-identical to the typed one). Both packages are re-issued: RELEASE_DATE = FAB_RELEASE_DATE = 2026-12-03.

X3 REVIEW (2026-12-03, docs/x3_3m.md "Review"): REFLOW_LIMITS carries the 3M socket's process rating (peak 250 C, at
most 40 s above 230 C, TS-2197-02 sheet 1; check_reflow_limits() re-reads it when Datasheet/ is present) into the
sensitive-parts box, the reflow paragraph, X3's BOM line and REQUIRED ORDER REVIEW. The panel form line names the
approved route process again (1x4 hybrid panel, 2 mm routed separators between boards, V-cut rails at the short ends;
X1's overhang past the north edge, from the mating gate, is why), and edge_body_text() lists the BODIES beside the
short edges (X3's 1.85 mm lock housing 0.80 mm from the left V-cut, C78's MLCC body), not only the pad copper.

PMOD ORDER (2026-12-07, docs/pmod_order.md): J1's footprint was mirrored so pin 1 is at the north end of the inner
column (Pmod host order, as the schematic); the fabrication data changed, so both packages are re-issued with
RELEASE_DATE = FAB_RELEASE_DATE = 2026-12-07. J1 ships loose: the BOM and CPL are expected byte-identical.

FAB B REV 4 (2026-12-11, docs/rev4_layout.md; copy of Rev 2 at e7c1957d): JP3 / JP4 moved into a row above X3 with
C11, C12, C13, R34 and R35 (JTAG step), then J1 1.27 mm west with R26, R29, R32, R90 and R93 and the board cut to
68.58 x 25.40 mm (J1 step). Changed here: RELEASE_PREFIX / RELEASE_NAME / FAB_NOTES (the Rev 4 names),
RELEASE_DATE = FAB_RELEASE_DATE = 2026-12-11, BOARD_WIDTH 69.85 -> 68.58 (check_outline() holds it to the PcbDoc; the
drawing windows, the short-edge lists and the panel line follow it), the panel line now says the panel was approved
for the 69.85 mm board. J1, JP3 and JP4 are still not placed (J1 ships loose, JP3 / JP4 are DNS): the CPL may change
only on the ten moved bottom-side parts (C11, C12, C13, R34, R35, R26, R29, R32, R90, R93), and the BOM only where
the moved parts change a computed note. X2 stays
Rev 2's four PRPC010SAAN-RC strips; LD6 keeps Rev 2's rot 180 (the 'turned 180 degrees' texts stay true). Ported from
Rev 3 (2026-12-10 review): the PARAMETER SYNC GATE (tools/param_sync_gate.py, in main() before any output) and the
DRAWING CLASHES machinery (keep_out, text_keep_out, outer_dot_spot, x2_label_spot, drawing_clash_problems() in
validate()). Not ported: Rev 3's X2_STRIPS / LOOSE_PARTS (Rev 3's X2 split) and its LD6 polarity changes
(LD0_OPPOSITE_SIDE, led_span, the led_k_text grouping), which describe the Rev 3 board only.

INDEPENDENT REVIEW RE-ISSUE (2026-12-11, same day, workflow wf_f5461d16-e1a, owner's decisions; docs/rev4_layout.md
"Independent review (2026-12-11)"); no layout change, the fabrication ZIP was re-issued first (its FAB NOTES changed):
- assembly-2: flex_caps() finds the MLCCs whose pad copper is within 1 mm of a V-cut edge with their pad axis
  perpendicular to it (the long axis perpendicular to the score line, along the bending strain of the break): C13 (10 uF 0603,
  0.75 mm from the left V-cut). The short-edge list marks it and the "Do not flex the board near ..." sentence names it
  beside C78; validate() requires both. "Depanel with a supported cutter, not by hand-snapping" stays.
- assembly-1 (nit): ONE_SIDED_VIP (R90, R93, new beside J1 on Rev 4) are 0201s with a filled via in one pad only;
  one_sided_vippo() measures that on tools/fab_facts.json (refuses otherwise) and the whole-board via-in-pad bullet
  asks PCBWay to check them for tombstoning at AOI and on the first article.

RECHECK NITS (2026-12-11, same day, third issue; docs/rev4_layout.md "Recheck nits (2026-12-11)"), N3: "C13 lies
across the left score line" could be read as C13 straddling the V-cut. flex_edge_mark() and flex_reason() now write
"(10 uF 0603 MLCC, its long axis perpendicular to the score line)" in the short-edge list and "C13's long axis is
perpendicular to the left score line, its pads 0.75 mm inboard of it" in the do-not-flex sentence (values from
flex_caps()); validate() requires both from the same functions and refuses any "across the ... score line" left.
"""

import argparse
import csv
import hashlib
import os
import re
import struct
import subprocess
import sys
import textwrap
from collections import defaultdict

import olefile
import pymupdf as fitz

# ---- Fab B board-specific constants (Rev 2 2026-11-11; Rev 4 names 2026-12-11) ----
# Names: the Rev 4 release names (Rev 2: "Zulu_A7_Fab_B_Rev_2" / "Zulu A7 Fab B Rev 2"; Rev 1: "Zulu_A7_Fab_B" /
# "Zulu A7 Fab B" / Zulu_A7_Fab_B_PCBWay_*). FAB_ARCHIVE and FAB_NOTES are the names the Rev 4 fabrication release
# (tools/package_fabrication_release.py, tools/fab_notes.py) writes into Rev_4/fabrication/; these notes point PCBWay
# at them.
RELEASE_PREFIX = "Zulu_A7_Fab_B_Rev_4"
RELEASE_NAME = "Zulu A7 Fab B Rev 4"
# the assembly release day, YYYY-MM-DD; None makes configure() refuse. ASSEMBLY_ARCHIVE is dated from it
# (2026-11-11 release: ..._2026-11-11.zip). 2026-11-21: the headers-shipped-loose release; the fabrication data did not
# change, so its date (FAB_RELEASE_DATE, as in tools/fab_notes.py and tools/package_fabrication_release.py) stays.
# 2026-11-24: the silkscreen re-issue; the fabrication ZIP was re-issued the same day, so both dates are 2026-11-24.
# 2026-11-28: the LED port (LD5/R135 DONE LED, LD6/R136 UART LED, LD1-LD4 colour swap; docs/led_port.md): new
# copper, so both packages are re-issued and both dates are 2026-11-28.
# 2026-12-03: the X3 swap (3M 2908-05WB-MG, card opening at the board edge; docs/x3_3m.md): new copper, both re-issued.
# 2026-12-07: the Pmod order (J1 2X06 mirrored to the Pmod host pin order, Pmod I/O re-routed; docs/pmod_order.md):
# new copper, so both are re-issued; J1 ships loose, so the BOM and CPL rows do not change.
# Fab B Rev 4 (2026-12-11): the first Rev 4 release, both packages new (docs/rev4_layout.md).
RELEASE_DATE = "2026-12-11"
FAB_RELEASE_DATE = "2026-12-11"
BOARD_WIDTH = 68.58            # Board6 VX/VY outline 2700 x 1000 mil (Rev 2: 69.85, 2750 mil); check_outline() holds it
# to the PcbDoc
BOARD_HEIGHT = 25.40
FAB_ARCHIVE = None             # f"{RELEASE_PREFIX}_PCBWay_Fabrication_{FAB_RELEASE_DATE}.zip", set in configure()
FAB_NOTES = "Zulu_A7_Fab_B_Rev_4_PCBWay_FAB_NOTES.txt"
ASSEMBLY_ARCHIVE = None        # f"{RELEASE_PREFIX}_PCBWay_Assembly_{RELEASE_DATE}.zip", set in configure()
FINISHED_THICKNESS = "1.60 +/- 0.16 mm"   # PCBWay's agreed stack (Shengyi S1000-2M), see FAB_NOTES
PANEL = "1x4"                              # agreed with PCBWay: 5 mm V-cut rails at the two short ends
PANEL_APPROVED_WIDTH = 69.85               # the board length PCBWay approved that panel for (Fab B Rev 2)
RAIL_MM = 5.0
# The SDRAM DQ series resistors R119-R134 (no-PMOD docs/dq_series_resistors.md): their poses on the no-PMOD board
# at 427960e, which FabB_SyncPlace reproduces, kept in tools/route/sync_altium/sync_data.json (md5 below).
SYNC_DATA = os.path.join(os.path.dirname(os.path.abspath(__file__)), "route", "sync_altium", "sync_data.json")
SYNC_DATA_MD5 = "0a30a65812c6737469ae91a2193479d4"
SERIES_R_MPN = "RC0201FR-0722RL"
SERIES_R_REFS = [f"R{i}" for i in range(119, 135)]

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
PROJECT = os.path.join(ROOT, "Imported zulu_a7.PrjPcb")
PCB = os.path.join(PROJECT, "zulu_a7_fab_b.PcbDoc")
ASSEMBLY = os.path.join(ROOT, "assembly")
BOM_FILENAME = f"{RELEASE_PREFIX}_PCBWay_BOM.csv"
CPL_FILENAME = f"{RELEASE_PREFIX}_PCBWay_CPL.csv"
NOTES_FILENAME = f"{RELEASE_PREFIX}_PCBWay_Assembly_Notes.txt"
DRAWING_FILENAME = f"{RELEASE_PREFIX}_PCBWay_Assembly_Drawing_{{side}}.pdf"
ASSEMBLER = "pcbway"
ASSEMBLER_NEUTRAL = False
# Connector mating directions (tools/mating_gate.py, 2026-12-03): main() runs the gate on PCB before anything is written
# and keeps its per-connector result here; the notes take their connector-opening words from it (mating_edge()).
MATING = {}

sys.path.insert(0, HERE)
import bom_audit
from route_inputs import LAYER, U, kvs
ARTWORK_REFS = {"U$2", "U$3", "U$4", "U$5"}
NON_PART_LIBS = {"DOCFIELD", "CC_BY", "CC_CC", "CC_SA", "CC_COPYRIGHT"}
# X2's housings sit on the bottom: its drawing labels go on the bottom drawing (since 2026-11-21 we fit the strips)
ASSEMBLY_LAYER_OVERRIDES = {"X2": "Bottom"}

# Exact MPN-to-LCSC identities recorded in the project's September 2026
# sourcing audit, plus later additions whose source LCSC_SOURCES names.
# Stock status is intentionally not asserted here.
# Fab B: entries for parts no longer on the board (2N7002LT1G, RC0402FR-07100KL, SC189ZSKTRT,
# SC189LSKTRT, BQ24232RGTR) removed. The LTC3556-block parts have NO verified LCSC code and none is
# invented here; PCBWay buys by manufacturer + MPN, so the PCBWay release does not need one.
LCSC_CODES = {
    "PTS810SJM250SMTR LFS": "C116501",
    "GRM155R71C104KA88D": "C71629",
    "GRM188R60J106ME47D": "C77041",
    "GRM155R71H102KA01D": "C77018",
    "GRM033R71E103KE14D": "C85930",
    "MSASJ105BB5475MFNA01": "C7235186",
    "GRM033R61A104KE15D": "C76934",
    "CL21A106KPFNNNG": "C307523",
    "GRM21BR61A226ME44L": "C441864",
    "CL10A226MP8NUNE": "C86295",
    "GRM188R61C475KE11D": "C77045",
    "GRM033R60J474KE90D": "C85926",
    "PPTC062LFBN-RC": "C3321957",
    "BLM18KG601SN1D": "C85833",
    "LTST-C191KRKT": "C125099",
    "LTST-C191KGKT": "C125098",
    "LTST-C191KFKT": "C160478",   # LD5 DONE LED until 2026-12-18 (orange 605 nm); blue LTST-C191TBKT-5A since, no code verified
    "LTST-C191KSKT": "C125100",   # LD6 UART activity LED, yellow 591 nm (as no-PMOD Rev 4)
    "ECS-3225SMV-120-FP-TR": "C17218076",
    "RC0201FR-075K1L": "C274341",
    "RC0201FR-071KL": "C138165",
    "RC0201FR-07845RL": "C474846",
    "RC0402FR-0712KL": "C114760",
    "RC0201FR-0710KL": "C106225",
    "RC0402FR-071KL": "C106235",
    "RC0201FR-0733RL": "C295794",
    "RC0201FR-07200RL": "C274337",
    "742C083472JP": "C2961927",
    "RC0402FR-074K7L": "C105871",
    "RC0402FR-07680RL": "C137948",
    "RC0402FR-0733RL": "C138002",
    "RC0402FR-07330RL": "C105875",
    "RC0402FR-0710KL": "C60490",
    "19-337/R6GHBHC-A01/2T": "C264519",
    "XC7A35T-2CPG236I": "C1552335",
    "W25Q128JVSIQ": "C97521",
    "93LC46BT-I/SN": "C16253",
    "105017-0001": "C136000",
    "2908-05WB-MG": "C3177012",   # X3 since 2026-12-03 (as no-PMOD Rev 4); was DM3D-SF C719027
    "S2B-PH-SM4-TB(LF)(SN)": "C295747",
}
# U2 is the FT2232HQ-REEL: FTDI-authorized distributors only, so no LCSC code is claimed for it (the FT2232HL's
# C27882 is gone with the LQFP). RC0201FR-0722RL (R119-R134) and 93LC46BT-I/MS (U10) have no verified LCSC code and
# none is invented here; PCBWay buys by manufacturer + MPN.

# Where an LCSC code was checked, for codes added after the September 2026 audit.
LCSC_SOURCES = {
    "2908-05WB-MG": "C3177012 from its JLCPCB/LCSC part pages (no-PMOD Rev 4, search 2026-11-24); LCSC showed it out of stock, Mouser lists 517-2908-05WB-MG",
    "19-337/R6GHBHC-A01/2T": "checked 2026-10-23 on its LCSC part page",
    "S2B-PH-SM4-TB(LF)(SN)": "checked 2026-11-19 on its LCSC part page (MPN, 2 mm pitch, SMD right angle)",
}

# Fab B: the maker each MPN prefix belongs to. The LTC3556-block edit (2026-11-10) wrote MANF=Samsung on
# Murata GRM parts and MANF=Yageo on the Panasonic ERA part; the BOM takes the maker from the MPN and
# prints every correction, so the schematic fields can be fixed at the next schematic edit.
MPN_MANUFACTURER = {
    "GRM": "Murata",
    "DFE": "Murata",
    "BLM": "Murata",
    "CL05": "Samsung",
    "CL10": "Samsung",
    "CL21": "Samsung",
    "RC0201": "Yageo",
    "RC0402": "Yageo",
    "ERA-": "Panasonic",
}
MANUFACTURER_FIXES = []        # (refs, schematic MANF, MPN, maker used), filled by make_bom

# Parts removed from the design (bq24232, TPS63802, the three SC189 bucks but U7, their inductors and
# programming resistors, LD5/R78): validate() fails if any of these MPNs reaches the BOM.
STALE_MPNS = {
    "BQ24232RGTR", "TPS63802DLAR", "SC189ZSKTRT", "SC189LSKTRT", "DFE252010F-R47M=P2",
    "DFE201610E-2R2M=P2", "RC0201FR-07511KL", "RC0201FR-0791KL", "RC0402FR-0756K2L",
    "RC0402FR-074K32L", "RC0402FR-073K01L", "RC0201FR-07100KL", "RC0201FR-07402KL", "RC0201FR-07105KL",
    # the no-PMOD sync (2026-11-20): U2 is the FT2232HQ-REEL, X4 the side-entry SMD S2B-PH-SM4-TB, U10 the MSOP-8
    "FT2232HL-REEL", "B2B-PH-SM4-TB(LF)(SN)", "B2B-PH-K-S(LF)(SN)", "S2B-PH-K-S(LF)(SN)", "93LC46BT-I/SN",
    # the X3 swap (2026-12-03): the Hirose socket whose card opening faced into the board
    "DM3D-SF",
}
# The designator LD5 was reused on 2026-11-28 for the DONE LED (LTST-C191KFKT, docs/led_port.md), so it left STALE_REFS.
# 2026-12-18 (Rev 6, docs/ld5_blue.md): LD5 is the blue LTST-C191TBKT-5A and R135 the 140R RC0201FR-07140RL (R12/R16's line).
STALE_REFS = {"U5", "U6", "R78", "R104", "R105", "R106", "R109", "R110", "R111", "R112", "C162"}

# LD0 parts whose datasheet numbers the pins differently from the footprint
# (anodes 1/3/5, cathodes 2/4/6 on the board).
LD0_NUMBERING = {
    "19-337/R6GHBHC-A01/2T": [
        "  Its datasheet's pin numbers depend on the revision: Rev.4 (DSE-0002657)",
        "  numbers the cathodes 1-3 and the anodes 4-6, Rev.6 numbers them like the",
        "  footprint. Follow the cathode mark, not the pad numbers.",
    ],
}


def ld0_numbering_lines(mpn):
    return LD0_NUMBERING.get(mpn, [])


def clean(value):
    return " ".join((value or "").split())


def sha256(path):
    digest = hashlib.sha256()
    with open(path, "rb") as handle:
        for block in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest().upper()


def git_commit():
    result = subprocess.run(
        ["git", "-C", ROOT, "rev-parse", "HEAD"],
        check=True,
        capture_output=True,
        text=True,
    )
    return result.stdout.strip()


def source_line():
    """'Source commit: <HEAD>' when the PCB is committed as is, otherwise say it is a working copy after HEAD."""
    dirty = subprocess.run(
        ["git", "-C", os.path.dirname(PCB), "status", "--porcelain", "--", os.path.basename(PCB)],
        check=True, capture_output=True, text=True,
    ).stdout.strip()
    if dirty.startswith("??"):    # Rev 2: the PCB is not in git at all, so no commit describes it
        return "Source: untracked working copy, not yet in git (the PCB SHA-256 below identifies it)"
    if dirty:
        return f"Source: working copy after commit {git_commit()[:7]} (the PCB SHA-256 below identifies it)"
    return f"Source commit: {git_commit()}"


def configure():
    global PCB
    global ASSEMBLY
    global BOM_FILENAME
    global CPL_FILENAME
    global NOTES_FILENAME
    global DRAWING_FILENAME
    global RELEASE_NAME
    global ASSEMBLER_NEUTRAL
    global ASSEMBLER
    global RELEASE_DATE
    global FAB_ARCHIVE
    global FAB_NOTES
    global ASSEMBLY_ARCHIVE

    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--pcb", default=PCB, help="PcbDoc used for placement data")
    parser.add_argument(
        "--assembly-dir", default=ASSEMBLY, help="directory for generated outputs"
    )
    parser.add_argument(
        "--release-prefix",
        help="filename prefix; omitted to preserve the production release names",
    )
    parser.add_argument("--release-name", default=RELEASE_NAME)
    parser.add_argument("--release-date", default=RELEASE_DATE)
    parser.add_argument(
        "--assembler",
        choices=("pcbway", "jlcpcb", "neutral"),
        default="pcbway",
        help="assembler the release is written for (default pcbway)",
    )
    parser.add_argument(
        "--assembler-neutral",
        action="store_true",
        help="same as --assembler neutral: a separate HDI-capable assembler",
    )
    parser.add_argument("--fab-archive", default=FAB_ARCHIVE,
                        help="fabrication ZIP the PCBWay notes point to")
    parser.add_argument("--fab-notes", default=FAB_NOTES,
                        help="fabrication notes file (inside the ZIP) the PCBWay notes point to")
    args = parser.parse_args()
    FAB_NOTES = args.fab_notes
    if not (isinstance(args.release_date, str) and re.fullmatch(r"[0-9]{4}-[0-9]{2}-[0-9]{2}", args.release_date)):
        parser.error("TODO(release): set RELEASE_DATE (YYYY-MM-DD) in this file, or pass --release-date")
    # the fabrication ZIP keeps its own date (FAB_RELEASE_DATE, the date tools/package_fabrication_release.py wrote
    # it with): an assembly-only re-issue must not point PCBWay at a fabrication ZIP that does not exist
    FAB_ARCHIVE = args.fab_archive or f"{RELEASE_PREFIX}_PCBWay_Fabrication_{FAB_RELEASE_DATE}.zip"
    ASSEMBLY_ARCHIVE = f"{RELEASE_PREFIX}_PCBWay_Assembly_{args.release_date}.zip"

    PCB = os.path.abspath(args.pcb)
    ASSEMBLY = os.path.abspath(args.assembly_dir)
    RELEASE_NAME = args.release_name
    RELEASE_DATE = args.release_date
    ASSEMBLER = "neutral" if args.assembler_neutral else args.assembler
    ASSEMBLER_NEUTRAL = ASSEMBLER == "neutral"
    if ASSEMBLER != "pcbway":
        BOM_FILENAME = f"{RELEASE_PREFIX}_JLCPCB_BOM.csv"
        CPL_FILENAME = f"{RELEASE_PREFIX}_JLCPCB_CPL.csv"
    if args.release_prefix:
        BOM_FILENAME = f"{args.release_prefix}_BOM.csv"
        CPL_FILENAME = f"{args.release_prefix}_CPL.csv"
        NOTES_FILENAME = f"{args.release_prefix}_Assembly_Notes.txt"
        DRAWING_FILENAME = f"{args.release_prefix}_Assembly_Drawing_{{side}}.pdf"
    if not os.path.isfile(PCB):
        parser.error(f"PCB does not exist: {PCB}")


def read_board():
    board_file = olefile.OleFileIO(PCB)
    indexed_components = {
        index: record
        for index, record in kvs(
            board_file, "Components6/Data", "SOURCEDESIGNATOR="
        ).items()
    }
    components = {
        record["SOURCEDESIGNATOR"]: record for record in indexed_components.values()
    }

    data = board_file.openstream("Pads6/Data").read()
    pads = []
    offset = 0
    while offset + 5 <= len(data):
        record_type = data[offset]
        record_length = struct.unpack("<I", data[offset + 1 : offset + 5])[0]
        if record_type != 2:
            break
        name = data[offset + 6 : offset + 6 + data[offset + 5]].decode("latin-1")
        offset += 5 + record_length
        for _ in range(3):
            block_length = struct.unpack("<I", data[offset : offset + 4])[0]
            offset += 4 + block_length
        block_length = struct.unpack("<I", data[offset : offset + 4])[0]
        body = data[offset + 4 : offset + 4 + block_length]
        offset += 4 + block_length
        block_length = struct.unpack("<I", data[offset : offset + 4])[0]
        offset += 4 + block_length
        if len(body) < 60:
            continue

        component_index = struct.unpack("<h", body[7:9])[0]
        component = indexed_components.get(component_index, {})
        ref = component.get("SOURCEDESIGNATOR")
        if not ref:
            continue
        x = struct.unpack("<i", body[13:17])[0] * U
        y = struct.unpack("<i", body[17:21])[0] * U
        size_x = struct.unpack("<i", body[21:25])[0] * U
        size_y = struct.unpack("<i", body[25:29])[0] * U
        hole = struct.unpack("<i", body[45:49])[0] * U
        rotation = struct.unpack("<d", body[52:60])[0]
        if round(rotation) % 180 == 90:
            size_x, size_y = size_y, size_x
        round_pad = body[49] == body[50] == body[51] == 1
        pads.append(
            {
                "ref": ref,
                "pad": name,
                "layer": LAYER.get(body[0], str(body[0])),
                "x": x,
                "y": y,
                "sx": size_x,
                "sy": size_y,
                "hole": hole,
                "round": round_pad,
            }
        )
    board_file.close()
    return components, pads


def component_geometry(components, pads):
    grouped = defaultdict(list)
    for pad in pads:
        grouped[pad["ref"]].append(pad)

    geometry = {}
    for ref, component in components.items():
        if ref in ARTWORK_REFS:
            continue
        component_pads = grouped.get(ref, [])
        if not component_pads:
            raise ValueError(f"{ref} has no PCB pads")
        x0 = min(pad["x"] - pad["sx"] / 2 for pad in component_pads)
        x1 = max(pad["x"] + pad["sx"] / 2 for pad in component_pads)
        y0 = min(pad["y"] - pad["sy"] / 2 for pad in component_pads)
        y1 = max(pad["y"] + pad["sy"] / 2 for pad in component_pads)
        pcb_layer = "Bottom" if component.get("LAYER") == "BOTTOM" else "Top"
        geometry[ref] = {
            "ref": ref,
            "footprint": component.get("PATTERN", ""),
            "layer": ASSEMBLY_LAYER_OVERRIDES.get(ref, pcb_layer),
            "pcb_layer": pcb_layer,
            "rotation": int(round(float(component.get("ROTATION", "0")))) % 360,
            "x": (x0 + x1) / 2,
            "y": (y0 + y1) / 2,
            "bbox": (x0, y0, x1, y1),
            "pads": component_pads,
            "has_smd": any(pad["hole"] <= 1e-6 for pad in component_pads),
            "has_th": any(pad["hole"] > 1e-6 for pad in component_pads),
        }
    return geometry


def schematic_parts():
    return {
        ref: component
        for ref, component in bom_audit.load_components().items()
        if component["lib"] not in NON_PART_LIBS
    }


def make_bom(parts, geometry):
    groups = {}
    for ref, component in parts.items():
        params = component["params"]
        if params.get("DNS") == "Yes":
            continue
        mpn = clean(params.get("MANF#")) or clean(params.get("Comment"))
        manufacturer = clean(params.get("MANF"))
        maker = next((m for prefix, m in MPN_MANUFACTURER.items() if mpn.startswith(prefix)), None)
        if maker and maker != manufacturer:
            MANUFACTURER_FIXES.append((ref, manufacturer, mpn, maker))
            manufacturer = maker
        footprint = component["fp"] or geometry[ref]["footprint"]
        key = (mpn, manufacturer, footprint)
        groups.setdefault(key, []).append(ref)

    rows = []
    for (mpn, manufacturer, footprint), refs in groups.items():
        refs = sorted(refs, key=bom_audit.natkey)
        comments = sorted(
            {
                clean(parts[ref]["params"].get("Comment"))
                for ref in refs
                if clean(parts[ref]["params"].get("Comment"))
            }
        )
        assembly_types = {
            "Mixed"
            if geometry[ref]["has_smd"] and geometry[ref]["has_th"]
            else "THT"
            if geometry[ref]["has_th"]
            else "SMT"
            for ref in refs
        }
        if len(assembly_types) != 1:
            raise ValueError(f"mixed assembly types in BOM group {refs}")
        lcsc = LCSC_CODES.get(mpn, "")
        physical_quantity = x2_strip_count() if refs == ["X2"] else len(refs)
        if refs == ["X2"]:
            sourcing_note = (
                "MANUAL REVIEW: one PCB designator represents "
                + " and ".join(f"{NUMBER_WORDS[len(runs)]} {ways}-pin"
                               for _, ways, _, _, runs in X2_STRIPS)
                + " underside THT header strips"
            )
        elif lcsc:
            sourcing_note = (
                f"Exact LCSC identity {LCSC_SOURCES.get(mpn, 'from the 2026-09 sourcing audit')}; "
                "revalidate identity, stock, and lifecycle before ordering"
            )
        else:
            sourcing_note = (
                "No exact LCSC code verified; resolve an exact approved part or "
                "consign before ordering"
            )
        rows.append(
            {
                "Comment": " / ".join(comments) or mpn,
                "Designator": ",".join(refs),
                "Footprint": footprint,
                "LCSC Part #": lcsc,
                "Manufacturer": manufacturer,
                "Manufacturer Part Number": mpn,
                "Qty per PCB": str(physical_quantity),
                "Assembly Type": next(iter(assembly_types)),
                "Sourcing Note": sourcing_note,
                "_refs": refs,
            }
        )
    rows.sort(key=lambda row: bom_audit.natkey(row["_refs"][0]))
    return rows


PCBWAY_COLUMNS = [
    "Item #",
    "Designator",
    "Qty",
    "Manufacturer",
    "Mfg Part #",
    "Description / Value",
    "Package/Footprint",
    "Type",
    "Your Instructions / Notes",
]

# Footprint names that are not package names, spelled out for PCBWay's buyers.
PACKAGE_NAMES = {
    "742C043": "CTS 742C043: 2-element concave resistor array, 1.6 x 1.6 mm, 0.8 mm pitch",
    "742C083": "CTS 742C083: 4-element concave resistor array, 3.2 x 1.6 mm, 0.8 mm pitch",
    "742C163": "CTS 742C163: 8-element concave resistor array, 6.4 x 1.6 mm, 0.8 mm pitch",
    "32X25": "3.2 x 2.5 mm SMD oscillator",
    "IND2520": "2520 SMD inductor, 2.5 x 2.0 mm",
    "IND0603": "0603 SMD ferrite bead",
    "LED0603": "0603 SMD LED",
    "EVERLIGHT-19-337": "1.6 x 1.6 mm SMD RGB LED (Everlight 19-337 land)",
    "XC7A35T-CPG236": "CPG236 BGA, 10 x 10 mm, 0.5 mm pitch",
    "FT2232HQ-QFN64": "QFN-64, 9 x 9 mm body, 0.5 mm pitch, 4.20 mm exposed pad (pad EP)",
    "TSOPII-54": "TSOP-II-54, 400 mil, 0.8 mm pitch",
    "SOIC-8_208MIL": "SOIC-8, 208 mil (5.3 mm) body",
    "SPI-8_SOIC_150": "SOIC-8, 150 mil (3.9 mm) body",
    "MSOP-8_3X3_P0.65": "MSOP-8, 3 x 3 mm body, 0.65 mm pitch",
    "QFN28-UFD-4X5": "QFN-28 (ADI UFD), 4 x 5 mm, 0.5 mm pitch, exposed pad (pin 29)",
    "SOT23-5": "SOT-23-5",
    "MOLEX-105017-0001": "Molex 105017 micro-USB-B, SMT with plated slots and holes",
    "JST-S2B-PH-SM4-TB": "JST PH 2-pin side-entry SMT header, 2.0 mm pitch",
    "3M-2908-05WB-MG": "3M 2908-05WB-MG microSD push-push socket, SMT, 14.0 x 14.2 x 1.85 mm",
    "2X06": "2x6 2.54 mm female header, through-hole",
    "PTS810": "C&K PTS810 SMT tactile switch, 4.2 x 3.2 mm",
}

# Per-MPN instructions written into the BOM line itself, where PCBWay's buyer reads them.
PCBWAY_LINE_NOTES = {
    "XC7A35T-2CPG236I": (
        "Speed grade -2, industrial temperature: the approved substitute for XC7A35T-1CPG236C "
        "(same die, package and pinout). Buy only from an AMD-authorized distributor (e.g. Digi-Key, Mouser, Avnet); "
        "no local, broker or open-market stock. 0.5 mm BGA: X-ray every board. "
        "Moisture sensitive: follow the MSL label."
    ),
    "FT2232HQ-REEL": (
        "Buy only from an FTDI-authorized distributor (FTDI clones exist); no broker "
        "stock. QFN-64: exposed pad EP is GND with filled and capped vias (via-in-pad, see notes): "
        "use a windowpane paste aperture on EP. Moisture sensitive: follow the MSL label."
    ),
    "AS4C32M16SB-7TCN": "Moisture sensitive: follow the MSL label.",
    "W25Q128JVSIQ": "Moisture sensitive: follow the MSL label.",
    "LTC3556EUFD#PBF": (
        "Bottom side. Exposed pad (pin 29) is GND: reduced, windowpane paste. The tape-and-reel "
        "ordering code LTC3556EUFD#TRPBF is the same part. Follow the MSL label."
    ),
    "SC189ASKTRT": "U7 = 1.0 V FPGA core (the only SOT-23-5 on the board).",
    "DFE252012F-2R2M=P2": (
        "L1, L2, L9 = 2.2 uH. Look-alike 2520 bodies: L3 is 1.5 uH (DFE252010P-1R5M=P2) and L8 "
        "3.3 uH (DFE252012F-3R3M=P2). Load each position from its own reel."
    ),
    "DFE252010P-1R5M=P2": "L3 = 1.5 uH (U7 buck). Look-alike of L1/L2/L8/L9: load from its own reel.",
    "DFE252012F-3R3M=P2": "L8 = 3.3 uH (U8 PowerPath). Look-alike of L1/L2/L3/L9: load from its own reel.",
    "19-337/R6GHBHC-A01/2T": (
        "Water-clear lens. Polarity: cathodes on the WEST side, the cathode-mark column (board footprint "
        "pads 2, 4, 6; datasheet Rev.4 numbers them 1, 2, 3, Rev.6 like the footprint); anodes on the east "
        "side (opposite to LD1-LD5; LD6, turned 180 degrees, faces the same way as LD0). "
        "The drawing's red bar and the silkscreen dot mark the cathode column."
    ),
    "105017-0001": (
        "Rated for ONE reflow: place in the last (top) reflow. Shell stakes in plated "
        "slots MS1/MS2: hand-solder from the bottom after reflow (see notes)."
    ),
    # PPTC062LFBN-RC (J1): no entry since 2026-11-21, J1 is shipped loose and its line carries loose_note()
    # 2908-05WB-MG (X3) and S2B-PH-SM4-TB(LF)(SN) (X4): see EDGE_LINE_NOTES (edge words from the mating gate)
    SERIES_R_MPN: (
        "SI-critical 22 ohm series resistors on the SDRAM data bus (11 bottom, 5 top). Place each exactly at its "
        "CPL position, side and rotation; no other value, size or position. R127, R129-R132 sit in a tight "
        "column beside U1 on top. Some pads carry filled and capped vias (see notes)."
    ),
}

# Edge connectors (2026-12-03): (designator, BOM line note) whose {edge} / {compass} / {span} / {side} come from the
# mating gate's result for that designator (mating_edge(); it refuses unless the opening is at a board edge).
EDGE_LINE_NOTES = {
    "2908-05WB-MG": ("X3", (
        "microSD push-push socket, {side} side: the card slot faces the {edge} ({compass}) {span} board edge. "
        "Lock pads G1/G2 at the slot corners, shell tabs G3/G4 at the rear; all four are GND and soldered."
    )),
    "S2B-PH-SM4-TB(LF)(SN)": ("X4", (
        "Side-entry SMT, {side} side: the plug opening faces the {edge} board edge, no hand soldering. "
        "Polarity: pin 1 (the WEST contact, red dot on the drawing, silkscreen dot) is battery +, pin 2 is GND."
    )),
}


def edge_line_note(mpn):
    """The BOM line note of an edge connector, its edge words from the mating gate; '' for other MPNs."""
    if mpn not in EDGE_LINE_NOTES:
        return ""
    ref, text = EDGE_LINE_NOTES[mpn]
    word, r = mating_edge(ref)
    note = text.format(edge=word, compass=r["edge_compass"], span=r["edge_span"], side=r["side"].lower())
    if mpn in REFLOW_LIMITS:
        note += f" Reflow: {REFLOW_LIMITS[mpn][1]} (datasheet process rating), one reflow (top side, last)."
    return note


# Reflow limits stricter than the J-STD-020 260 C class (2026-12-03 review): MPN -> (designator, limit, datasheet file in
# the repository's Datasheet/ folder, regex its page-1 text must match). They go into the sensitive-parts box, the
# reflow paragraph, the part's BOM line and REQUIRED ORDER REVIEW; check_reflow_limits() re-reads the datasheet.
DATASHEETS = os.path.normpath(os.path.join(HERE, "..", "..", "..", "Datasheet"))
REFLOW_LIMITS = {
    "2908-05WB-MG": ("X3", "peak 250 C maximum, at most 40 s above 230 C", "3M_2900_sd_card_socket_ts2197.pdf",
                     r"Process Rating: Maximum 250\W*C, with 40 seconds over 230\W*C"),
}


def check_reflow_limits(bom_rows, geometry):
    """Fail unless every REFLOW_LIMITS part is on the BOM under its designator, sits on the top side (the notes say
    "top side, last" for it), and its datasheet (when the folder is present: Datasheet/ is not in git) still states
    the limit."""
    for mpn, (ref, _, pdf, rx) in REFLOW_LIMITS.items():
        refs = next((row["_refs"] for row in bom_rows if row["Manufacturer Part Number"] == mpn), None)
        if refs is None or ref not in refs:
            raise ValueError(f"REFLOW_LIMITS: {mpn} is not on the BOM as {ref} (refs {refs})")
        if geometry[ref]["layer"] != "Top":
            raise ValueError(f"REFLOW_LIMITS: {ref} is on the {geometry[ref]['layer']} side; the notes assume the top "
                             "side (reflowed last) -- rewrite the reflow sentences before releasing")
        path = os.path.join(DATASHEETS, pdf)
        if not os.path.exists(path):
            print(f"WARNING: {path} not found; {mpn}'s reflow limit not re-read from the datasheet")
            continue
        with fitz.open(path) as doc:
            if not re.search(rx, doc[0].get_text()):
                raise ValueError(f"REFLOW_LIMITS: {pdf} page 1 no longer matches {rx!r}")


# Buyer-facing descriptions where the schematic SPEC is mostly design commentary.
DESCRIPTION_OVERRIDES = {
    "2908-05WB-MG": "3M microSD card socket, push-push, normal polarization, 8 contacts, SMT, 1.85 mm",
    "ECS-3225SMV-120-FP-TR": "12 MHz HCMOS SMD oscillator, +-10 ppm, 1.62-3.63 V, 3.2 x 2.5 mm",
    "LTC3556EUFD#PBF": ("USB power manager with PowerPath, 4.2 V Li-ion charger, two 400 mA buck "
                        "regulators and a 1 A buck-boost, QFN-28 4 x 5 mm (UFD), exposed pad"),
    "SC189ASKTRT": "1.5 A synchronous buck regulator, fixed 1.0 V output, SOT-23-5",
    "LTST-C191KGKT": "green 0603 SMD indicator LED",
    "LTST-C191KFKT": "orange 0603 SMD indicator LED",
    "LTST-C191TBKT-5A": "blue 0603 SMD indicator LED, 470-475 nm, VF 2.65-3.05 V at 5 mA; order the -5A grade, ESD 300 V HBM",
    "LTST-C191KSKT": "yellow 0603 SMD indicator LED",
    "LTST-C191KRKT": "red 0603 SMD indicator LED",
    "742C163101JP": "8 x 100 ohm +-5% isolated concave resistor array, 6.4 x 1.6 mm, 0.8 mm pitch",
    "MSASJ105BB5475MFNA01": "4.7uF X5R 6.3V +-20% 0402 MLCC, 0.65 mm max",
}

# X2's header strips: (MPN, pins per strip, description, package, the X2 pin runs it fills, one strip each).
# Rev 2 (2026-11-11): both landings moved one pin west, so each row of X2 splits 10 + 10 and all four strips
# are one part number. Sources: the Rev 2 schematic's X2 (zulu_a7_2.SchDoc) MANF "Sullins", MANF#
# "4x PRPC010SAAN-RC", SPEC "PRPC010SAAN-RC 1x10 for pins 1-10, 11-20, 21-30 and 31-40"; the Rev 2 board's
# X2 pads (pins 1-10 and 21-30 at x 59.69..36.83, pins 11-20 and 31-40 at x 24.13..1.27, rows y 24.13 and
# 1.27). Rev 1 was 2 x PRPC009SAAN-RC (pins 1-9, 21-29) + 2 x PRPC011SAAN-RC (pins 10-20, 30-40).
# check_x2() fails the release unless the schematic MANF#/MANF list exactly these (quantity, MPN) pairs and
# the board's X2 pads split into exactly these pin runs.
X2_MAKER = "Sullins"
X2_STRIPS = [
    ("PRPC010SAAN-RC", 10,
     "1x10 male breakaway header strip, 2.54 mm pitch, 0.64 mm square pins, gold flash",
     "1x10 through-hole strip", [(1, 10), (11, 20), (21, 30), (31, 40)]),
]
NUMBER_WORDS = {1: "one", 2: "two", 3: "three", 4: "four"}

# Parts PCBWay buys but does NOT solder: packed loose with each board (board owner, 2026-11-21: "let's also have the
# headers be shipped loose on all boards"; the Asar Feather's LOOSE_PARTS pattern). Each entry is one BOM purchase
# line: (MPN, maker, qty per board). The designator is not placed, not in the CPL and not DNS; its plated holes stay
# empty. check_loose() holds this table to the schematic MANF#/MANF and X2's line to X2_STRIPS; validate() holds the
# written BOM, CPL, notes and drawings to it. PCBWay mode only (loose_refs() is empty in the JLCPCB/neutral modes).
LOOSE_PARTS = {
    "J1": [("PPTC062LFBN-RC", "Sullins", 1)],     # 2x6 female Pmod socket, top side
    "X2": [("PRPC010SAAN-RC", "Sullins", 4)],     # four 1x10 strips, housings on the bottom side
}
LOOSE_TYPE = "Ship loose"          # BOM Type of a loose line: bought, not placed
LOOSE_INSTRUCTION = "SHIP LOOSE - do not solder, pack with each board."   # validate() requires it on every loose line
LOOSE_WHAT = {"J1": "header", "X2": "strips"}
# 2026-11-21 review: the notes must never ask PCBWay to solder (by hand or selectively), fit, mount, populate (or leave
# unpopulated), or depanel before fitting, a loose designator. FIT_WORDS is that wording; LOOSE_NOTE_PHRASES are the
# only places it may appear inside the SHIPPED LOOSE paragraphs and the "Loose parts" form line (loose_notes_problems).
FIT_WORDS = re.compile(r"solder|\bfit|\bmount|populat|depanel|\binstall|\binsert", re.I)
LOOSE_NOTE_PHRASES = ("do NOT solder them", "do NOT solder it", "do not solder", "NOT soldered", "no solder",
                      "we fit the strips on the underside and solder them ourselves", "we solder it ourselves")
# a loose part's plated holes stay on the board: the short-edge list names them with this mark (like JP3/JP4's DNS)
LOOSE_EDGE_MARK = "(bare plated holes, header shipped loose)"
# Fab B Rev 4 (2026-12-11): a DNS through-hole part (JP3 / JP4) near a short edge is listed with this mark
DNS_EDGE_MARK = "(bare plated holes, DNS)"
# what the drawings draw: DNP = dashed grey outline + red "DNP <ref>" label; a loose header = red "holes left empty"
# label in a white box (X2: no outline; J1: inside a dashed grey outline). The PCBWay footer says so, word for word.
LOOSE_LEGEND = ('Dashed grey outline + red "DNP" label = not placed (DNS); red "holes left empty" label = header '
                'shipped loose.')


def loose_note(ref, qty, holes, extra=""):
    """The BOM instruction of a ship-loose line (Asar's LOOSE_NOTE, with the designator's own hole count)."""
    return (f"{LOOSE_INSTRUCTION} Buy {qty} per board and pack {qty} with each finished board{extra}; "
            f"{ref}'s {holes} plated holes stay EMPTY at assembly (no paste, no solder; we fit the "
            f"{LOOSE_WHAT[ref]} ourselves). Not in the CPL.")


def loose_refs(parts):
    """PCBWay mode: the designators PCBWay buys and ships loose (LOOSE_PARTS, not DNS). None in the other modes."""
    if ASSEMBLER != "pcbway":
        return set()
    return {ref for ref in LOOSE_PARTS if ref in parts and parts[ref]["params"].get("DNS") != "Yes"}


def dns_refs(parts):
    return {ref for ref, component in parts.items() if component["params"].get("DNS") == "Yes"}


def fitted_refs(parts):
    """Placed (soldered) by the assembler: not DNS and not shipped loose."""
    return set(parts) - dns_refs(parts) - loose_refs(parts)


def loose_notes_problems(notes, loose):
    """2026-11-21 review: the items of the PCBWay notes that ask for a loose designator to be soldered, fitted,
    mounted, populated or depanelled first ([] when there are none). The notes are read as items: a line at column 0
    (a "- " bullet or a paragraph line) with its indented continuation lines; an unindented line that starts in lower
    case or with a digit continues the item above. The SHIPPED LOOSE paragraph of each loose designator and the
    "Loose parts" form line are ours: in them FIT_WORDS may appear only inside LOOSE_NOTE_PHRASES. No other item may
    name a loose designator and contain FIT_WORDS anywhere (a whole bullet, not a sentence, so "- X2 ... Solder
    after reflow." with an implied subject is caught too)."""
    if not loose:
        return []
    alternation = "|".join(re.escape(ref) for ref in sorted(loose))
    names_loose = re.compile(rf"(?<![A-Za-z0-9$])(?:{alternation})(?![A-Za-z0-9])")
    items = []
    for line in notes.splitlines():
        if not line.strip():
            items.append([])
        elif items and items[-1] and (line[0] == " " or (not line.startswith("- ") and re.match(r"[a-z0-9(]", line))):
            items[-1].append(line)
        else:
            items.append([line])
    problems = []
    for item in filter(None, items):
        text = " ".join(line.strip() for line in item)
        if re.match(rf"- (?:{alternation})\b[^.]*SHIPPED LOOSE", text) or text.startswith("- Loose parts ("):
            rest = text
            for phrase in LOOSE_NOTE_PHRASES:
                rest = rest.replace(phrase, " ")
            if FIT_WORDS.search(rest):
                problems.append(text)
            continue
        if names_loose.search(text) and FIT_WORDS.search(text):
            problems.append(text)
    return problems


def x2_strip_count():
    return sum(len(runs) for _, _, _, _, runs in X2_STRIPS)


def x2_runs_text(runs):
    """'1-10, 11-20, 21-30 and 31-40'."""
    spans = [f"{a}-{b}" for a, b in runs]
    return spans[0] if len(spans) == 1 else ", ".join(spans[:-1]) + " and " + spans[-1]


def x2_strip_text():
    """'4 x Sullins PRPC010SAAN-RC, 1x10 (X2 pins 1-10, 11-20, 21-30 and 31-40)', from X2_STRIPS."""
    return " + ".join(f"{len(runs)} x {X2_MAKER} {mpn}, 1x{ways} (X2 pins {x2_runs_text(runs)})"
                      for mpn, ways, _, _, runs in X2_STRIPS)


def wrap_x2(text, width):
    """textwrap.wrap for the X2 paragraphs, never breaking inside '4 x Sullins' (a line ending '4')."""
    return [line.replace("\0", " ") for line in
            textwrap.wrap(re.sub(r"(\d) x ", "\\1\0x\0", text), width, subsequent_indent="  ")]


def x2_pin_runs(geometry):
    """X2's strips as the board has them: each row of pads split where a landing interrupts the 2.54 mm
    pitch. Returns [(first pin, last pin, row y, [pad x ...])], pins consecutive within each run."""
    rows = defaultdict(list)
    for pad in geometry["X2"]["pads"]:
        rows[round(pad["y"], 2)].append(pad)
    runs = []
    for y, pads in rows.items():
        pads.sort(key=lambda p: p["x"])
        run = [pads[0]]
        for pad in pads[1:]:
            if pad["x"] - run[-1]["x"] > 2.54 * 1.5:     # a landing, not the next pin
                runs.append(run)
                run = []
            run.append(pad)
        runs.append(run)
    out = []
    for run in runs:
        pins = sorted(int(pad["pad"]) for pad in run)
        if pins != list(range(pins[0], pins[-1] + 1)):
            raise ValueError(f"X2 strip pins are not consecutive: {pins}")
        out.append((pins[0], pins[-1], round(run[0]["y"], 2), [pad["x"] for pad in run]))
    return sorted(out)


def check_x2(parts, geometry):
    """Fail unless X2_STRIPS matches the schematic (MANF, 'Nx MPN [+ Nx MPN]' MANF#) and the board's pad runs."""
    params = parts["X2"]["params"]
    manf = clean(params.get("MANF#"))
    listed = []
    for term in manf.split(" + "):
        match = re.fullmatch(r"(\d+)x (\S+)", term)
        if not match:
            raise ValueError(f"X2 MANF# is not 'Nx MPN [+ Nx MPN]': {manf!r}")
        listed.append((match.group(2), int(match.group(1))))
    table = [(mpn, len(runs)) for mpn, _, _, _, runs in X2_STRIPS]
    if sorted(listed) != sorted(table):
        raise ValueError(f"X2_STRIPS {table} != schematic X2 MANF# {manf!r}")
    if clean(params.get("MANF")) != X2_MAKER:
        raise ValueError(f"X2 MANF {params.get('MANF')!r} != {X2_MAKER}")
    board = [(a, b) for a, b, _, _ in x2_pin_runs(geometry)]
    declared = sorted(run for _, _, _, _, runs in X2_STRIPS for run in runs)
    if board != declared:
        raise ValueError(f"board X2 strip runs {board} != X2_STRIPS runs {declared}")
    for mpn, ways, _, _, runs in X2_STRIPS:
        if any(b - a + 1 != ways for a, b in runs):
            raise ValueError(f"{mpn} is 1x{ways} but fills X2 runs {runs}")
    pins = sum(b - a + 1 for a, b in board)
    if pins != len(geometry["X2"]["pads"]) or pins != 40:
        raise ValueError(f"X2 strips cover {pins} pins, board X2 has {len(geometry['X2']['pads'])} pads")


def check_loose(parts, geometry):
    """PCBWay mode (2026-11-21): LOOSE_PARTS must be what the schematic buys (MANF# 'MPN' or 'Nx MPN [+ Nx MPN]',
    MANF the maker), X2's line must be X2_STRIPS, every loose part must be through-hole only and not DNS, and every
    fitted part without SMD pads must be loose, so nothing is left for through-hole assembly."""
    for ref, lines in LOOSE_PARTS.items():
        if ref not in parts or parts[ref]["params"].get("DNS") == "Yes":
            raise ValueError(f"loose part {ref} is not a populated schematic part")
        params = parts[ref]["params"]
        manf = clean(params.get("MANF#"))
        if len(lines) == 1 and lines[0][2] == 1:
            want = lines[0][0]
        else:
            want = " + ".join(f"{qty}x {mpn}" for mpn, _, qty in lines)
        if manf != want:
            raise ValueError(f"{ref} schematic MANF# {manf!r} != loose lines {want!r}")
        makers = {maker for _, maker, _ in lines}
        if makers != {clean(params.get("MANF"))}:
            raise ValueError(f"{ref} schematic MANF {params.get('MANF')!r} != loose makers {sorted(makers)}")
        if geometry[ref]["has_smd"] or not geometry[ref]["has_th"]:
            raise ValueError(f"loose part {ref} is not a through-hole-only part")
    x2_table = sorted((mpn, X2_MAKER, len(runs)) for mpn, _, _, _, runs in X2_STRIPS)
    if sorted(LOOSE_PARTS["X2"]) != x2_table:
        raise ValueError(f"LOOSE_PARTS X2 {sorted(LOOSE_PARTS['X2'])} != X2_STRIPS {x2_table}")
    tht_placed = sorted(ref for ref in fitted_refs(parts) if not geometry[ref]["has_smd"])
    if tht_placed:
        raise ValueError(f"through-hole parts {tht_placed} would be placed: ship them loose (LOOSE_PARTS) or DNS them")


def check_outline():
    """Fail unless the PcbDoc's Board6 outline is the BOARD_WIDTH x BOARD_HEIGHT rectangle at 0,0 (no-PMOD copy)."""
    board_file = olefile.OleFileIO(PCB)
    record = next(iter(kvs(board_file, "Board6/Data", "VX0=").values()))
    board_file.close()
    xs, ys, k = [], [], 0
    while f"VX{k}" in record:
        xs.append(float(record[f"VX{k}"].removesuffix("mil")) * 0.0254)
        ys.append(float(record[f"VY{k}"].removesuffix("mil")) * 0.0254)
        k += 1
    got = (min(xs), min(ys), max(xs), max(ys))
    want = (0.0, 0.0, BOARD_WIDTH, BOARD_HEIGHT)
    if k < 4 or any(abs(a - b) > 0.001 for a, b in zip(got, want)) \
            or any(round(x, 3) not in (0.0, round(BOARD_WIDTH, 3)) for x in xs) \
            or any(round(y, 3) not in (0.0, round(BOARD_HEIGHT, 3)) for y in ys):
        raise ValueError(f"PcbDoc outline {got} ({k} vertices) is not the {BOARD_WIDTH} x {BOARD_HEIGHT} mm rectangle")


def check_footprints(parts, geometry):
    """Every schematic footprint (the BOM's Package/Footprint source) is the PcbDoc component's PATTERN (no-PMOD copy:
    it caught SI model names standing in for footprints, fixed in bom_audit.load_components)."""
    bad = [(ref, c["fp"], geometry[ref]["footprint"]) for ref, c in parts.items()
           if (c["fp"] or "") != geometry[ref]["footprint"]]
    if bad:
        raise ValueError(f"schematic footprint != PcbDoc pattern: {bad}")


SERIES_R_TOP = {"R127", "R129", "R130", "R131", "R132"}   # named in the BOM line note; check_series_r holds it to the data


def series_r_poses():
    """{ref: dict(side, rot, x, y)} of R119-R134 on the no-PMOD board (pad-extent centre), md5-checked."""
    import json
    with open(SYNC_DATA, "rb") as handle:
        raw = handle.read()
    if hashlib.md5(raw).hexdigest() != SYNC_DATA_MD5:
        raise ValueError(f"{SYNC_DATA} md5 {hashlib.md5(raw).hexdigest()} != {SYNC_DATA_MD5}")
    parts = json.loads(raw)["parts"]
    out = {}
    for ref in SERIES_R_REFS:
        src = parts[ref]["src"]
        xs0 = min(p[1] - p[4] / 2 for p in src["pads"])
        xs1 = max(p[1] + p[4] / 2 for p in src["pads"])
        ys0 = min(p[2] - p[5] / 2 for p in src["pads"])
        ys1 = max(p[2] + p[5] / 2 for p in src["pads"])
        out[ref] = dict(side=src["side"], rot=int(round(src["rot"])) % 360, x=(xs0 + xs1) / 2, y=(ys0 + ys1) / 2)
    return out


def check_series_r(parts, geometry):
    """R119-R134 are exactly the 16 DQ series resistors, all one RC0201FR-0722RL / Yageo / R0201 group, each on the
    board on the no-PMOD side and rotation with its pad-extent centre within 5 um of the no-PMOD one."""
    poses = series_r_poses()
    refs = {ref for ref, c in parts.items() if clean(c["params"].get("MANF#")) == SERIES_R_MPN}
    if refs != set(poses) or len(poses) != 16:
        raise ValueError(f"{SERIES_R_MPN} parts {sorted(refs, key=bom_audit.natkey)} != {SERIES_R_REFS}")
    for ref, p in poses.items():
        params, item = parts[ref]["params"], geometry[ref]
        if clean(params.get("MANF")) != "Yageo" or parts[ref]["fp"] != "R0201" or params.get("DNS") == "Yes":
            raise ValueError(f"{ref}: MANF {params.get('MANF')!r}, footprint {parts[ref]['fp']!r}, DNS {params.get('DNS')!r}")
        if item["layer"] != p["side"] or item["rotation"] != p["rot"] \
                or abs(item["x"] - p["x"]) > 0.005 or abs(item["y"] - p["y"]) > 0.005:
            raise ValueError(f"{ref} on the board ({item['layer']}, {item['rotation']}, {item['x']:.4f}, "
                             f"{item['y']:.4f}) != no-PMOD ({p['side']}, {p['rot']}, {p['x']:.4f}, {p['y']:.4f})")
    top = {ref for ref, p in poses.items() if p["side"] == "Top"}
    if top != SERIES_R_TOP or len(poses) - len(top) != 11:
        raise ValueError(f"series R top side {sorted(top)} != SERIES_R_TOP {sorted(SERIES_R_TOP)}")


def board_facts():
    """tools/fab_facts.json, which must have measured this PcbDoc; Fab B accepts no through via in an SMD pad."""
    import json
    import fab_notes
    facts = json.load(open(os.path.join(HERE, "fab_facts.json"), encoding="utf-8"))
    md5 = hashlib.md5(open(PCB, "rb").read()).hexdigest()
    if facts.get("source", {}).get("md5") != md5:
        raise ValueError(f"fab_facts.json measured {facts.get('source', {}).get('md5')}, the board is {md5}: "
                         "run tools/fab_facts.py")
    problem = fab_notes.through_in_pad_problem(facts)
    if problem:
        raise ValueError(problem)
    return facts


def series_r_vippo():
    """Pads of R119-R134 that carry a via, MEASURED on the board (fab_facts via_in_pad), e.g. ['R128-1', ...]."""
    sites = {(e["ref"], e["pad"]) for e in board_facts()["via_in_pad"] if e["ref"] in SERIES_R_REFS}
    return [f"{ref}-{pad}" for ref, pad in sorted(sites, key=lambda rp: (bom_audit.natkey(rp[0]), rp[1]))]


# 2026-12-11 independent review (assembly-1, owner's nit): the two 0201s Rev 4 gave a via in ONE pad only (VCC3V3 laser
# into the L5 plane on pad 2, a 0.0762 mm track on pad 1): a one-sided heat sink, the classic 0201 tombstoning case
ONE_SIDED_VIP = ("R90", "R93")


def one_sided_vippo(geometry):
    """[(ref, pad with the via(s), via net)] for ONE_SIDED_VIP, MEASURED on the board (fab_facts via_in_pad): each must
    be a two-pad R0201 with via-in-pad sites on exactly one pad, else ValueError."""
    facts = board_facts()
    out = []
    for ref in ONE_SIDED_VIP:
        sites = [e for e in facts["via_in_pad"] if e["ref"] == ref]
        pads = {e["pad"] for e in sites}
        nets = {e["via_net"] for e in sites}
        if geometry[ref]["footprint"] != "R0201" or len(geometry[ref]["pads"]) != 2 or len(pads) != 1 or len(nets) != 1:
            raise ValueError(f"{ref}: {geometry[ref]['footprint']}, via-in-pad on pads {sorted(pads)} nets {sorted(nets)}; "
                             "the notes say an 0201 with a via in one pad only")
        out.append((ref, pads.pop(), nets.pop()))
    return out


def flex_caps(parts, geometry, fitted, limit=1.0):
    """2026-12-11 independent review (assembly-2): the two-pad SMD capacitors (MLCCs) whose pad copper comes within
    `limit` mm of a short (V-cut) edge with their pad axis PERPENDICULAR to that edge, i.e. the long axis perpendicular
    to the score line, along the bending strain of a V-cut break: {ref: (edge, pad distance mm, value, size)}."""
    out = {}
    for ref in sorted(fitted, key=bom_audit.natkey):
        g = geometry[ref]
        if not ref.startswith("C") or len(g["pads"]) != 2 or not g["has_smd"] or g["has_th"]:
            continue
        a, b = g["pads"]
        if abs(a["x"] - b["x"]) <= abs(a["y"] - b["y"]):
            continue                   # pad axis along the short edge: the favourable orientation (C78, C147)
        x0, _, x1, _ = g["bbox"]
        for edge, dist in (("left", x0), ("right", BOARD_WIDTH - x1)):
            if dist <= limit:
                value = re.sub(r"(\d)([A-Za-z])", r"\1 \2", clean(parts[ref]["params"].get("Comment")))  # 10 uF
                out[ref] = (edge, dist, value, g["footprint"].lstrip("C"))
    return out


# 2026-12-11 recheck (N3): the flex_caps() wording, shared by the notes and validate(). "Across the score line" could be
# read as the part straddling the V-cut; these say the long axis is perpendicular to it and the pads are inboard.
def flex_edge_mark(value, size):
    """The short-edge list mark of a flex_caps() MLCC."""
    return f"({value} {size} MLCC, its long axis perpendicular to the score line)"


def flex_reason(ref, edge, dist):
    """The do-not-flex sentence's clause for a flex_caps() MLCC."""
    return f"{ref}'s long axis is perpendicular to the {edge} score line, its pads {dist:.2f} mm inboard of it"


def board_vippo():
    """Via-in-pad sites of the whole board: (sites, pads, parts, through vias in pads (0 on Fab B), multi-via pads)."""
    facts = board_facts()
    parts = sorted({e["ref"] for e in facts["via_in_pad"]},
                   key=lambda r: (re.sub(r"\d+", "", r), int(re.sub(r"\D", "", r) or 0)))
    per_pad = defaultdict(int)
    for e in facts["via_in_pad"]:
        per_pad[(e["ref"], e["pad"])] += 1
    multi = sorted((ref, pad, n) for (ref, pad), n in per_pad.items() if n > 1)
    return (facts["via_in_pad_summary"]["via_sites"], len(per_pad), parts,
            len(facts["through_vias_in_smd_pads"]), multi)


def led_k_text(leds, refs):
    """Fab B: 'X 23.00 mm' when the cathodes share one column, else 'LD1 K at X ..., LD2 K at X ...'."""
    xs = {round(leds[ref][1], 2) for ref in refs}
    if len(xs) == 1:
        return f"X {xs.pop():.2f} mm"
    return ", ".join(f"{ref} K at X {leds[ref][1]:.2f} mm" for ref in refs)


def led_polarity_notes(geometry):
    """For the two-pad A/K LEDs: (side of pad K, X of K, X of A), from the PCB."""
    notes = {}
    for ref, item in geometry.items():
        names = {pad["pad"]: pad for pad in item["pads"]}
        if set(names) == {"A", "K"}:
            side = "EAST" if names["K"]["x"] > names["A"]["x"] else "WEST"
            notes[ref] = (side, names["K"]["x"], names["A"]["x"])
    return notes


def buyer_spec(spec):
    """The schematic SPEC without the design commentary some parts carry (calculations after ' -- ',
    sourcing history, datasheet page references), capped near 160 characters at a clause boundary."""
    spec = clean(spec).split(" -- ")[0]
    kept = []
    for clause in spec.split("; "):
        if re.search(r"replace|flagged|sheet p\d|section \d|DS_|same die|typo|alias|successor|"
                     r"obsolete|catalog|on 20\d\d-\d\d", clause):
            continue
        if kept and len("; ".join(kept + [clause])) > 160:
            break
        kept.append(clause)
    return "; ".join(kept)


def pcbway_rows(rows, parts, geometry):
    leds = led_polarity_notes(geometry)
    loose = loose_refs(parts)
    out = []
    for row in rows:
        refs = row["_refs"]
        mpn = row["Manufacturer Part Number"]
        spec = buyer_spec(parts[refs[0]]["params"].get("SPEC"))
        comment = row["Comment"]
        description = DESCRIPTION_OVERRIDES.get(mpn) or (
            f"{comment}: {spec}" if spec and comment != mpn else (spec or comment))
        package = PACKAGE_NAMES.get(row["Footprint"], row["Footprint"])
        kind = {"SMT": "SMD", "THT": "thru-hole", "Mixed": "SMD"}[row["Assembly Type"]]
        if refs == ["X2"]:
            # 2026-11-21: shipped loose (check_loose holds X2 in LOOSE_PARTS), the line keeps its MPN, Qty and text
            for strip, _, desc, pkg, runs in X2_STRIPS:
                qty = len(runs)
                pins = f" (one strip each for X2 pins {x2_runs_text(runs)})" if qty > 1 else \
                    f" (X2 pins {x2_runs_text(runs)})"
                out.append({
                    "Designator": "X2", "Qty": str(qty), "Manufacturer": X2_MAKER, "Mfg Part #": strip,
                    "Description / Value": desc, "Package/Footprint": f"{pkg} (not placed: shipped loose)",
                    "Type": LOOSE_TYPE, "Your Instructions / Notes":
                        loose_note("X2", qty, len(geometry["X2"]["pads"]), pins),
                    "_refs": refs, "_qty": qty,
                })
            continue
        if set(refs) <= loose:
            # J1 (2026-11-21): bought, shipped loose, its line otherwise as before
            if len(refs) != 1 or int(row["Qty per PCB"]) != 1:
                raise ValueError(f"a loose BOM group must be one designator, one part: {refs}")
            out.append({
                "Designator": row["Designator"], "Qty": row["Qty per PCB"], "Manufacturer": row["Manufacturer"],
                "Mfg Part #": mpn, "Description / Value": description,
                "Package/Footprint": f"{package} (not placed: shipped loose)", "Type": LOOSE_TYPE,
                "Your Instructions / Notes": loose_note(refs[0], 1, len(geometry[refs[0]]["pads"])),
                "_refs": refs, "_qty": 1,
            })
            continue
        if set(refs) & loose:
            raise ValueError(f"a BOM group mixes loose and placed designators: {refs}")
        note = PCBWAY_LINE_NOTES.get(mpn, "") or edge_line_note(mpn)
        led = [leds[ref] for ref in refs if ref in leds]
        if led:
            sides = {side for side, _, _ in led}
            assert len(sides) == 1, refs
            side = sides.pop()
            where = led_k_text(leds, [ref for ref in refs if ref in leds])
            uniform = len({s for s, _, _ in leds.values()}) == 1
            note = (f"Polarity: cathode = pad K on the {side} side ({where}); anode = pad A. "
                    + ("All LEDs face the same way." if uniform else
                       "Not all LEDs face the same way (LD6 is turned 180 degrees): follow the drawing per designator."))
        out.append({
            "Designator": row["Designator"], "Qty": row["Qty per PCB"], "Manufacturer": row["Manufacturer"],
            "Mfg Part #": mpn, "Description / Value": description, "Package/Footprint": package, "Type": kind,
            "Your Instructions / Notes": note, "_refs": refs, "_qty": int(row["Qty per PCB"]),
        })
    for ref, component in sorted(parts.items(), key=lambda kv: bom_audit.natkey(kv[0])):
        if component["params"].get("DNS") != "Yes":
            continue
        out.append({
            "Designator": ref, "Qty": "0", "Manufacturer": "", "Mfg Part #": "none (do not populate)",
            "Description / Value": buyer_spec(component["params"].get("SPEC")) or clean(component["params"].get("Comment")),
            "Package/Footprint": component["fp"] or geometry[ref]["footprint"], "Type": "DNS",
            "Your Instructions / Notes": "DNS - do not populate, do not buy. Bare plated holes: no paste, no solder.",
            "_refs": [ref], "_qty": 0,
        })
    for item, row in enumerate(out, 1):
        row["Item #"] = str(item)
    return out


def write_bom(rows, parts=None, geometry=None):
    if ASSEMBLER == "pcbway":
        path = os.path.join(ASSEMBLY, BOM_FILENAME)
        with open(path, "w", newline="", encoding="utf-8-sig") as handle:
            writer = csv.DictWriter(handle, fieldnames=PCBWAY_COLUMNS, extrasaction="ignore")
            writer.writeheader()
            writer.writerows(pcbway_rows(rows, parts, geometry))
        return path
    path = os.path.join(ASSEMBLY, BOM_FILENAME)
    columns = [
        "Comment",
        "Designator",
        "Footprint",
        "LCSC Part #",
        "Manufacturer",
        "Manufacturer Part Number",
        "Qty per PCB",
        "Assembly Type",
        "Sourcing Note",
    ]
    with open(path, "w", newline="", encoding="utf-8-sig") as handle:
        writer = csv.DictWriter(handle, fieldnames=columns, extrasaction="ignore")
        writer.writeheader()
        writer.writerows(rows)
    return path


def write_cpl(parts, geometry):
    path = os.path.join(ASSEMBLY, CPL_FILENAME)
    columns = ["Designator", "Mid X", "Mid Y", "Layer", "Rotation"]
    placed = fitted_refs(parts)                                   # 2026-11-21: never a ship-loose part
    fitted = [
        ref
        for ref in parts
        if ref in placed
        and (ASSEMBLER != "pcbway" or geometry[ref]["has_smd"])   # PCBWay: SMT parts only
    ]
    with open(path, "w", newline="", encoding="utf-8-sig") as handle:
        writer = csv.DictWriter(handle, fieldnames=columns)
        writer.writeheader()
        for ref in sorted(fitted, key=bom_audit.natkey):
            item = geometry[ref]
            writer.writerow(
                {
                    "Designator": ref,
                    "Mid X": f'{item["x"]:.4f}mm',
                    "Mid Y": f'{item["y"]:.4f}mm',
                    "Layer": item["layer"],
                    "Rotation": item["rotation"],
                }
            )
    return path


def assembly_counts(parts, geometry):
    fitted = fitted_refs(parts)
    return {
        side: sum(geometry[ref]["layer"] == side for ref in fitted)
        for side in ("Top", "Bottom")
    }


def u1_via_census(geometry):
    """Top-side vias in U1's land field: (through at ball sites, through other, laser interstitial,
    laser at ball sites, laser other, vias in a land). Read with altium_monkey from the same PcbDoc."""
    import math
    from altium_monkey import AltiumPcbDoc
    lands = [(p["x"], p["y"]) for p in geometry["U1"]["pads"]]
    land_r = {(p["x"], p["y"]): max(p["sx"], p.get("sy", p["sx"])) / 2 for p in geometry["U1"]["pads"]}
    pitch = 0.5
    gx0 = min(x for x, _ in lands); gy0 = min(y for _, y in lands)
    x0 = gx0 - 0.3; x1 = max(x for x, _ in lands) + 0.3
    y0 = gy0 - 0.3; y1 = max(y for _, y in lands) + 0.3
    land_cells = {(round((x - gx0) / pitch), round((y - gy0) / pitch)) for x, y in lands}

    def frac(v):
        return v - math.floor(v)

    board = AltiumPcbDoc.from_file(PCB)
    census = defaultdict(int)
    for via in board.vias:
        x, y = via.x_mils * 0.0254, via.y_mils * 0.0254
        if via.layer_start != 1 or not (x0 <= x <= x1 and y0 <= y <= y1):
            continue
        fx, fy = (x - gx0) / pitch, (y - gy0) / pitch
        on_grid = min(frac(fx), 1 - frac(fx)) < 0.04 and min(frac(fy), 1 - frac(fy)) < 0.04
        half = abs(frac(fx) - 0.5) < 0.04 and abs(frac(fy) - 0.5) < 0.04
        kind = "through" if via.layer_end == 32 else "laser"
        via_r = via.diameter_mils * 0.0254 / 2
        if any(math.hypot(x - lx, y - ly) < r + via_r - 1e-6 for (lx, ly), r in land_r.items()):
            census[(kind, "land")] += 1   # the via land overlaps a U1 ball land (via-in-pad), whatever the grid
            continue
        if on_grid:   # a grid site: a land if U1 has a ball there, otherwise a depopulated ball site
            where = "land" if (round(fx), round(fy)) in land_cells else "ball site"
        else:
            where = "interstitial" if half else "other"
        census[(kind, where)] += 1
    return census


def via_phrase(census, kind, noun):
    """'59 plated 0.20 mm through vias (all at depopulated ball sites)' style text from u1_via_census."""
    total = sum(v for (k, _), v in census.items() if k == kind)
    parts = [(census[(kind, w)], label) for w, label in
             (("ball site", "at depopulated ball sites"), ("interstitial", "interstitial"),
              ("other", "elsewhere in the field"), ("land", "in lands")) if census[(kind, w)]]
    if len(parts) == 1:
        return f"{total} {noun} (all {parts[0][1]})"
    return f"{total} {noun} (" + ", ".join(f"{n} {label}" for n, label in parts) + ")"


# x2_housing_neighbours() (the X2 housing fit check written into the notes) was removed on 2026-11-21: PCBWay no
# longer fits X2. The release body gate (tools/release_body_gate.py) still checks the four housings against the
# bottom-side parts for us.


def short_edge_parts(geometry, fitted, limit=1.5):
    """Fab B: the given parts (the notes pass the fitted ones plus the loose headers, whose bare plated holes stay on
    the board) whose pad copper comes within `limit` mm of the short (V-cut) edges x=0 / x=W, as (ref, edge,
    distance mm), nearest first."""
    best = {}
    for ref in fitted:
        for pad in geometry[ref]["pads"]:
            for edge, dist in (("left", pad["x"] - pad["sx"] / 2),
                               ("right", BOARD_WIDTH - pad["x"] - pad["sx"] / 2)):
                if dist < limit and dist < best.get((ref, edge), 99.0):
                    best[(ref, edge)] = dist
    # ties are broken by designator, so reruns write the same notes (`fitted` is a set, whose order changes
    # with the string hash seed); from the no-PMOD copy
    return sorted(((r, e, d) for (r, e), d in best.items()), key=lambda t: (round(t[2], 4), bom_audit.natkey(t[0]), t[1]))


# LEDs with several dies whose cathodes share one column: the drawings bar the column instead of dotting pad 1 (an
# anode), matching the silkscreen dot (tools/route/pin1_dots, 2026-11-20).
LED_CATHODE_PADS = {"EVERLIGHT-19-337": ("2", "4", "6")}


def pin_one_parts(parts, geometry, fitted):
    """Fab B: the polarised multi-pin parts the drawings mark with a red dot (pad 1 / A1): ICs, Q1, X4."""
    return [ref for ref in sorted(fitted, key=bom_audit.natkey)
            if re.match(r"(U|Q)[0-9]", ref) or ref == "X4"]


def mating_edge(ref):
    """(edge word, gate result) for an edge connector, from tools/mating_gate.py's result on this PcbDoc (MATING,
    filled by main()). Refuses (ValueError) unless the gate found ref's mating face at a board edge, pointing out of
    the board: no connector-opening sentence is ever typed."""
    import mating_gate
    try:
        return mating_gate.opening_edge(MATING, ref)
    except RuntimeError as exc:
        raise ValueError(str(exc)) from None


def edge_body_text(parts, geometry, fitted, limit=1.0):
    """(text, connector refs, chip refs). 2026-12-03 review: what a V-cut wheel or support fixture meets at the short
    edges is the part BODIES, which the pad-copper list does not show. Edge connectors on a short edge come from the
    mating gate's result (face distance) and tools/mating.json (body heights, each body's set-back from the face);
    two-pad chip parts whose body comes within `limit` mm of a short edge come from tools/body_heights.json (body
    across the pad axis, maximum height)."""
    import json
    table = json.load(open(os.path.join(HERE, "mating.json"), encoding="utf-8"))["footprints"]
    items, connectors, chips = [], [], []
    for _, r in sorted(MATING.items(), key=lambda t: bom_audit.natkey(t[0])):   # dict by designator
        if r["kind"] != "edge" or r["edge_span"] != "short":
            continue
        fp = table[r["pattern"]]
        dist = -max(r["face_out"])
        if dist > limit:
            continue
        if dist < 0:   # fix check 2026-12-03: an overhang is the worst case for the V-cut wheel, never drop it
            items.append(f"{r['ref']} ({r['side'].lower()}): face {-dist:.2f} mm PAST the {r['edge_word']} V-cut -- "
                         "the wheel would hit it")
            connectors.append(r["ref"])
            continue
        axis = 0 if abs(fp["dir"][0]) > 0.5 else 1
        sign = 1 if fp["dir"][axis] > 0 else -1
        ext = [(sign * b[axis], sign * b[axis + 2]) for b in fp["body"]]
        front = max(max(e) for e in ext)
        span_axis = 1 if r["edge_compass"] in ("west", "east") else 0
        lo, hi = sorted(p[span_axis] for p in r["face"])
        what = fp.get("body_what", ["body"] * len(fp["body"]))
        bodies = []
        for name, e, b in sorted(zip(what, ext, fp["body"]), key=lambda t: front - max(t[1])):
            back = front - max(e)
            bodies.append(f"{name} {b[5]:.2f} mm tall " + (f"with its face {dist:.2f} mm from the {r['edge_word']} "
                                                          f"V-cut ({'Y' if span_axis else 'X'} {lo:.2f}-{hi:.2f} mm)"
                                                          if back < 1e-6 else f"from {dist + back:.2f} mm"))
        items.append(f"{r['ref']} ({r['side'].lower()}): " + ", ".join(bodies))
        connectors.append(r["ref"])
    bh = json.load(open(os.path.join(HERE, "body_heights.json"), encoding="utf-8"))
    heights, fp_height = bh["parts"], bh["height_max_mm"]
    for ref in sorted(fitted, key=bom_audit.natkey):
        g = geometry[ref]
        if len(g["pads"]) != 2 or not g["has_smd"]:
            continue
        mpn = clean(parts[ref]["params"].get("MANF#"))
        entry = next((p for p in heights if p["pattern"] == g["footprint"] and mpn and p["mpn"].endswith(mpn)), None)
        a, b = g["pads"]
        along_x = abs(a["x"] - b["x"]) > abs(a["y"] - b["y"])
        if entry is not None:
            # fix check 2026-12-03: the MAXIMUM body size (nominal + tolerance), to sit beside the maximum height
            size = (entry.get("body_length_max_mm", entry["body_length_mm"]) if along_x
                    else entry.get("body_width_max_mm", entry["body_width_mm"]))
            half, height, basis = size / 2, entry["height_max_mm"], "body"
        else:   # no researched body: the pad extent and the footprint's tallest part (body_heights.json)
            x0, _, x1, _ = g["bbox"]
            if min(x0, BOARD_WIDTH - x1) > limit:
                continue
            if g["footprint"] not in fp_height:
                raise ValueError(f"edge_body_text: {ref} ({g['footprint']}) is within {limit} mm of a V-cut and has no "
                                 "height in body_heights.json")
            half, height, basis = (x1 - x0) / 2, fp_height[g["footprint"]], "pads"
        for edge, dist in (("left", g["x"] - half), ("right", BOARD_WIDTH - g["x"] - half)):
            if dist <= limit:
                items.append(f"{ref} ({g['layer'].lower()}, {g['footprint']} {mpn}): {basis} up to {height:.2f} "
                             f"mm tall, {dist:.2f} mm from the {edge} V-cut, its "
                             f"{'short' if along_x else 'long'} side facing it")
                chips.append(ref)
    return "; ".join(items), connectors, chips


def x3_card_note(width):
    """The X3 sentence of the notes, built from the mating gate's result: part (tools/mating.json), side and edge."""
    word, r = mating_edge("X3")
    return textwrap.wrap(f"- X3 ({r['part']}, {r['side'].lower()} side): the {r['opening']} faces the {word} "
                         "board edge.", width, subsequent_indent="  ")


def write_notes_pcbway(parts, geometry, bom_rows):
    fitted = fitted_refs(parts)
    dnp = sorted(dns_refs(parts), key=bom_audit.natkey)
    counts = assembly_counts(parts, geometry)
    rows = pcbway_rows(bom_rows, parts, geometry)
    buy_rows = [row for row in rows if row["Type"] != "DNS"]
    placed_rows = [row for row in buy_rows if row["Type"] != LOOSE_TYPE]
    loose_rows = [row for row in buy_rows if row["Type"] == LOOSE_TYPE]
    loose_text = ", ".join(f"{row['Designator']} = {row['Mfg Part #']} x{row['Qty']}" for row in loose_rows)
    smd = sorted((ref for ref in fitted if geometry[ref]["has_smd"]), key=bom_audit.natkey)
    tht_parts = sum(row["_qty"] for row in placed_rows if row["Type"] == "thru-hole")
    # 2026-11-21: J1 and X2's strips, the only through-hole parts (X4 is the SMD S2B-PH-SM4-TB since the sync), are
    # shipped loose, so nothing is through-hole assembled; the notes below are written for exactly that
    loose_refs_seen = {ref for row in loose_rows for ref in row["_refs"]}
    if tht_parts or loose_refs_seen != {"J1", "X2"}:
        raise ValueError(f"{tht_parts} through-hole parts placed, loose {sorted(loose_refs_seen)}: "
                         "the notes are written for 0 placed and J1 + X2 shipped loose")
    tht_text = f"J1 and the {NUMBER_WORDS[x2_strip_count()]} X2 strips"
    j1_mpn, j1_maker, _ = LOOSE_PARTS["J1"][0]
    series_refs = next(row["_refs"] for row in bom_rows if row["Manufacturer Part Number"] == SERIES_R_MPN)
    series_top = [ref for ref in series_refs if geometry[ref]["layer"] == "Top"]
    series_bottom = [ref for ref in series_refs if geometry[ref]["layer"] == "Bottom"]
    vippo = series_r_vippo()
    vip_sites, vip_pads, vip_parts, vip_thru, vip_multi = board_vippo()
    if vip_thru:
        raise ValueError(f"{vip_thru} through vias in SMD pads")
    n0201 = sum(len(row["_refs"]) for row in bom_rows if row["Footprint"] in ("C0201", "R0201"))
    top0201 = sum(1 for row in bom_rows if row["Footprint"] in ("C0201", "R0201")
                  for ref in row["_refs"] if geometry[ref]["layer"] == "Top")
    u1 = geometry["U1"]["pads"]
    u1_land = max(pad["sx"] for pad in u1)
    u1_mpn = parts["U1"]["params"].get("MANF#")
    ld0_mpn = parts["LD0"]["params"].get("MANF#")
    ld0_manf = parts["LD0"]["params"].get("MANF")
    vias = u1_via_census(geometry)
    leds = led_polarity_notes(geometry)
    led_refs = ", ".join(sorted(leds, key=bom_audit.natkey))
    # 2026-11-28 LED port: LD6 sits rotated 180 (cathode WEST) while LD1-LD5 face EAST, so the note lists one line per
    # facing (as the Asar Feather generator does) instead of asserting that all 0603 LEDs face the same way.
    led_groups = []
    for side in ("EAST", "WEST"):
        refs = sorted((r for r in leds if leds[r][0] == side), key=bom_audit.natkey)
        if refs:
            led_groups.append(f"{', '.join(refs)}: pad K on the {side} side ({led_k_text(leds, refs)})")
    assert led_groups
    # 2026-11-21 review: the loose headers' plated holes stay on the board, so they stay in the short-edge list, marked
    loose = loose_refs(parts)
    # Fab B Rev 4 (2026-12-11): the DNS headers JP3 / JP4 moved from the east end (over 4 mm from the right edge) to the
    # north-west corner, JP4 pin 1's land 0.50 mm from the left edge: their bare plated holes are listed too, marked
    dns_th = {ref for ref in dns_refs(parts) if geometry[ref]["has_th"] and not geometry[ref]["has_smd"]}
    edge_parts = short_edge_parts(geometry, fitted | loose | dns_th)
    # 2026-12-11 independent review (assembly-2): MLCCs with their long axis perpendicular to a V-cut score line are marked
    flex = flex_caps(parts, geometry, fitted)
    edge_text = "; ".join(f"{ref} {dist:.2f} mm from the {edge} edge"
                          + (f" {LOOSE_EDGE_MARK}" if ref in loose else f" {DNS_EDGE_MARK}" if ref in dns_th else
                             " " + flex_edge_mark(flex[ref][2], flex[ref][3])
                             if ref in flex and flex[ref][0] == edge else "")
                          for ref, edge, dist in edge_parts) or "none"
    pin1 = pin_one_parts(parts, geometry, fitted)
    # 2026-12-03: the connector-opening words come from tools/mating_gate.py (mating_edge refuses a non-edge result)
    x1_edge, x1_mating = mating_edge("X1")
    # X1's overhanging face span along its edge (fix check 2026-12-03: the order review asks for no tab under it)
    x1_axis = 0 if x1_mating["edge_compass"] in ("north", "south") else 1
    x1_face_lo, x1_face_hi = sorted(p[x1_axis] for p in x1_mating["face"])
    x4_edge, x4_mating = mating_edge("X4")
    pin1_text = ", ".join(pin1[:-1]) + " and " + pin1[-1]
    x1 = geometry["X1"]["bbox"]
    x4 = geometry["X4"]["bbox"]
    u8_mpn = parts["U8"]["params"].get("MANF#")
    edge_bodies, edge_connectors, edge_chips = edge_body_text(parts, geometry, fitted)
    # the parts the depaneling operator must not flex: the chips beside the V-cuts, then the MLCCs perpendicular to a score line
    flex_refs = edge_chips + [ref for ref in flex if ref not in edge_chips]
    flex_why = "".join("; " + flex_reason(ref, e, d) for ref, (e, d, _, _) in flex.items())
    one_sided = one_sided_vippo(geometry)

    lines = [
        f"{RELEASE_NAME.upper()} - PCBWAY ASSEMBLY NOTES",
        f"Release date: {RELEASE_DATE}",
        source_line(),
        f"PCB SHA-256: {sha256(PCB)}",
        "",
        "UPLOAD SET",
        "PCBWay fabricates the HDI board and assembles it, Turnkey: PCBWay buys every part.",
        f"- PCB: {FAB_ARCHIVE}",
        f"  (Gerbers incl. the GTP/GBP paste layers, drill files and {FAB_NOTES}),",
        f"  ordered as \"HDI (Buried/blind vias)\" per {FAB_NOTES}.",
        f"- BOM: {BOM_FILENAME} (PCBWay's BOM template columns). Centroid:",
        f"  {CPL_FILENAME} (SMT parts only, both sides in one file).",
        f"- Drawings: {DRAWING_FILENAME.format(side='Top')},",
        f"  {DRAWING_FILENAME.format(side='Bottom')}. These notes.",
        "- Preferred: tick Assembly Service on the HDI quote, so it is one order.",
        "  Alternative: once the HDI PCB order exists and before it ships, open a",
        "  separate assembly quote and link it with \"Select PCBWay's PCB Order#\".",
        "Copy every critical item below into \"Detailed information of assembly\" and",
        "email this file to Service@pcbway.com with the order number.",
        "",
        "RECOMMENDED FORM SETTINGS (adjust if you decide otherwise)",
        "- Assembly: Service = Turnkey; Assembly side(s) = Both sides.",
        f"- Number of Unique Parts = {len({row['Mfg Part #'] for row in buy_rows})}; "
        f"Number of SMD Parts = {len(smd)};",
        f"  Number of BGA/QFP Parts = 3 (U1 BGA, U2 QFN-64, U8 QFN-28); Number of Through-Hole",
        f"  Parts = {tht_parts} (no through-hole part is placed: the headers are shipped loose, see",
        "  the next line; X1's two shell stakes in plated slots are hand-soldered, see below).",
        f"- Loose parts (bought, NOT soldered, packed with each board): {len(loose_rows)} BOM lines, "
        f"{loose_text}. Put \"J1 and X2 headers ({loose_text}): buy, do not solder, pack one set with each "
        "board\" in \"Detailed information of assembly\"; they are counted in Number of Unique Parts above.",
        "- Contains sensitive components/parts = Yes. Paste into its box:",
        f"  \"{u1_mpn}, FT2232HQ-REEL, AS4C32M16SB-7TCN, W25Q128JVSIQ,",
        f"  {u8_mpn}: moisture sensitive, follow the MSL label, bake if floor life",
        f"  is exceeded. {u1_mpn}: 0.5 mm BGA, X-ray every board. 105017-0001:",
        "  one reflow cycle maximum." + "".join(f" {mpn} ({ref}): {limit}." for mpn, (ref, limit, _, _)
                                                in REFLOW_LIMITS.items()) + "\"",
        "- Do you accept alternatives/substitutes made in China = No.",
        "- Number of X-ray test = the number of boards ordered (one X-ray of U1 per",
        "  board); please confirm what this field counts.",
        f"- PCB: surface finish ENIG recommended ({u1_land:.3f} mm BGA lands, 0201 pads).",
        f"- Panel (the board is only {BOARD_WIDTH:.2f} x {BOARD_HEIGHT:.2f} mm): PCB Board type = Panel by",
        f"  Supplier; Break-away rail = Yes; Route Process = PCBWay {PANEL} hybrid panel with",
        f"  2 mm routed separators between boards and {RAIL_MM:.0f} mm V-cut rails at the two short",
        "  ends, the panel already approved for this board family (approved for the",
        f"  {PANEL_APPROVED_WIDTH:.2f} mm Rev 2 board; this one is {PANEL_APPROVED_WIDTH - BOARD_WIDTH:.2f} mm shorter);",
        "  X-out Allowance = Accept (as on the previous build; mark every X-out and",
        "  skip its placement). Assembly Board type = Panelized PCBs;",
        "  Depanel the boards to delivery = Yes.",
        "",
        "ASSEMBLY SCOPE",
        f"Fitted PCB designators: {len(fitted)}",
        f"Top-side fitted designators: {counts['Top']}",
        f"Bottom-side fitted designators: {counts['Bottom']}",
        f"Physical parts placed per board: {sum(row['_qty'] for row in placed_rows)}; plus "
        f"{sum(row['_qty'] for row in loose_rows)} shipped loose ({tht_text})",
        f"BOM purchase lines: {len(buy_rows)} ({len(placed_rows)} placed + {len(loose_rows)} ship-loose); "
        f"DNS lines: {len(rows) - len(buy_rows)} ({', '.join(dnp)})",
        "Assembly is required on both sides: SMT bottom, SMT top, then hand soldering of X1's shell stakes.",
        f"BGA: U1 only, {u1_mpn}, 0.5 mm pitch, {len(u1)} round lands of",
        f"{u1_land:.3f} mm. Other 0.5 mm pitch: U2 QFN-64 (top, 4.20 mm exposed pad), U8 {u8_mpn}",
        "QFN-28 4 x 5 mm with exposed pad (bottom).",
        f"Smallest package 0201: {n0201} parts ({top0201} on top).",
        f"Board: {BOARD_WIDTH:.2f} x {BOARD_HEIGHT:.2f} mm, six-layer two-step sequential HDI,",
        f"finished {FINISHED_THICKNESS} on your agreed stack ({FAB_NOTES}).",
        "",
        "HDI AND U1 ORDER GATE",
        "The bare board is a 1+1+N+1+1 HDI build with stacked, copper-filled laser",
        "microvias and an L3-L4 buried-via stage, quoted manually after engineering",
        f"review ({FAB_NOTES}). Before payment, please confirm in writing:",
        "- turnkey assembly is accepted on this HDI build within the same order;",
        f"- U1's {u1_land:.3f} mm round lands (0.5 mm pitch) are within your fabrication",
        "  line and the assembly process you quote;",
        "- U1's top-side land field holds "
        + via_phrase(vias, "through", "plated 0.20 mm through vias")
        + " and " + via_phrase(vias, "laser", "Top-L2 laser microvias") + ". "
        + ("No via is in a land." if vias[('through', 'land')] + vias[('laser', 'land')] == 0
           else f"{vias[('laser', 'land')]} of the laser microvias overlap a U1 land (filled and capped "
                "via-in-pad, see the VIA-IN-PAD table in the fabrication notes); "
                + ("no through via is in a land." if vias[('through', 'land')] == 0
                   else f"{vias[('through', 'land')]} through vias are in lands.")),
        "  The fabrication notes ask for ALL through vias to be plugged (IPC-4761",
        "  type VI or VII); please confirm the method covers the vias in U1's field.",
        "PANEL: please send the panel drawing for approval before production.",
        f"- {PANEL} panel: 2 mm routed separators between the boards and {RAIL_MM:.0f} mm V-cut rails at the two "
        f"short ends (left and right). Do not V-score between boards: X1 stands {max(x1_mating['face_out']):.2f} mm "
        f"past the {x1_mating['edge_compass']} edge and would hit the next board.",
        f"  Parts nearest the short edges (pad copper): {edge_text}.",
        f"  Bodies beside the short edges: {edge_bodies or 'none within 1 mm'}.",
        "  Confirm the V-cut separating tool and support fixture cannot touch them"
        + (f"; if the wheel cannot clear {' / '.join(edge_connectors)} at full height, separate that rail by routing "
           "instead" if edge_connectors else "")
        + ((f". Do not flex the board near {' or '.join(flex_refs)} (ceramic capacitors crack when the board bends"
            f"{flex_why})" if len(flex_refs) > 1 else
            f". Do not flex the board near {flex_refs[0]} (a ceramic capacitor cracks when the board bends{flex_why})")
           if any(ref.startswith("C") for ref in flex_refs) else "") + ".",
        f"- X1 sits at the top long edge (X {x1[0]:.1f}-{x1[2]:.1f} mm) and X4 near the bottom",
        f"  long edge (X {x4[0]:.1f}-{x4[2]:.1f} mm; its pad copper is {x4[1]:.2f} mm from the edge and its plug",
        "  opening faces it, so the battery cable leaves the board there). X2's holes run along both long "
        "edges and we seat its housings there later: no separation residue where a housing seats.",
        "- Depanel with a supported cutter, not by hand-snapping.",
        "- The board has three fiducials per side: a round 1.0 mm copper dot in a 2.0 mm mask",
        "  opening, no paste. Millimetres from the board's lower-left corner, as in the CPL:",
        "  Top: X 17.20 Y 7.65, X 62.10 Y 1.50, X 37.55 Y 22.30.",
        "  Bottom (X not mirrored): X 2.05 Y 3.20, X 62.15 Y 1.50, X 66.40 Y 23.00.",
        "  Bottom: please use all three. The first and the last alone almost match a board",
        "  turned by 180 degrees (0.8 mm off).",
        "  Please put global fiducials on the rails as well (top and bottom), placed so that",
        "  a turned panel does not match.",
        "",
        "CPL AND ORIENTATION",
        f"{CPL_FILENAME}: Designator, Mid X, Mid Y, Layer (Top/Bottom), Rotation.",
        "It lists the SMT parts only (X4 included); J1 and X2 are shipped loose, not placed, and are not in it.",
        "If your line needs one file per side, please split it by the Layer column.",
        "- Units are millimetres (\"mm\" suffix). Origin: the board's lower-left",
        f"  corner; the outline runs from 0,0 to {BOARD_WIDTH:.2f},{BOARD_HEIGHT:.2f}.",
        "- Coordinates on both sides are as viewed from the top. Bottom-side X",
        "  values are NOT mirrored.",
        "- Mid X/Y is the centre of each part's pad extents, not the footprint",
        "  origin. For connectors (X1, X3, X4) align the part to its pads in CAM.",
        "- Rotations are the values stored in the final Altium PCB, in degrees",
        "  (0/90/180/270), not converted for bottom-side parts. Please confirm your",
        "  bottom-side convention against the bottom drawing before programming.",
        "- The top drawing is viewed from the top; the bottom drawing is mirrored,",
        "  viewed from the bottom. Red dots = pin 1/A1 of every placed multi-pin part",
        "  (one on the pad, a larger one just outside the outline beside it; 2-pin",
        "  R/C/L carry none); red bar = LED cathode (K, LD0's cathode column);",
        "  dashed grey outline + red \"DNP\" label = not placed (DNS); red \"holes left",
        "  empty\" label = header shipped loose. X2's label is in a white box with no",
        "  outline, J1's inside a dashed grey outline.",
        "  The silkscreen also marks polarity: a dot beside pin 1 (A1 on U1) of U1,",
        "  U2, U3, U4, U7, U8, Q1, BTN and X4, a dot beside each LED's cathode, and",
        "  U10's tick beside pin 1 (X1 and X3 are keyed; J1 and X2 are shipped",
        "  loose). The drawings and this file remain the orientation reference.",
        "If the CPL and a drawing disagree, please send an engineering query.",
        "",
        "SPECIAL COMPONENT INSTRUCTIONS",
        "- Reflow order: bottom side FIRST, top side LAST. X1 is rated for one",
        "  reflow cycle and U1 should see only one. Then hand-solder X1's shell",
        "  stakes; nothing else is soldered by hand.",
        *[f"- {ref} ({mpn}) is rated {limit} (datasheet process rating). It is on the top side: set the top-side "
          f"profile for it as well as for U1, measured at {ref}." for mpn, (ref, limit, _, _) in REFLOW_LIMITS.items()],
        *wrap_x2(
            f"- X2 is SHIPPED LOOSE: {NUMBER_WORDS[x2_strip_count()]} single-row 2.54 mm header strips, "
            f"{x2_strip_text()}. "
            + ("The BOM has one line for them (designator X2, Qty "
               f"{x2_strip_count()}, Type {LOOSE_TYPE}): " if len(X2_STRIPS) == 1 else
               f"The BOM has one {LOOSE_TYPE} line per strip part number with designator X2 on each: ")
            + f"buy them, do NOT solder them, and pack one set of {NUMBER_WORDS[x2_strip_count()]} with each "
            f"finished board. Leave X2's {len(geometry['X2']['pads'])} plated holes empty (no paste, no solder, "
            "no masking residue in the holes): we fit the strips on the underside and solder them ourselves.",
            78),
        *wrap_x2(
            f"- J1 ({j1_maker} {j1_mpn}, vertical 2x6 female Pmod header, top side) is SHIPPED LOOSE: buy one "
            "per board per the BOM, do NOT solder it, and pack one with each finished board. Leave J1's "
            f"{len(geometry['J1']['pads'])} plated holes empty: we solder it ourselves.",
            78),
        "- JP3 and JP4 are intentional DNS flying-lead/pogo positions (DNS rows in",
        "  the BOM): bare plated holes, no paste, leave empty.",
        *textwrap.wrap(
            f"- {series_refs[0]}-{series_refs[-1]} "
            f"({SERIES_R_MPN}, 22 ohm 0201, {len(series_bottom)} bottom: {', '.join(series_bottom)}; "
            f"{len(series_top)} top: {', '.join(series_top)}) are SI-critical series resistors on the "
            "SDRAM data lines. Place each one exactly per the CPL (position, side and rotation); do not "
            f"move, substitute or omit any of them. The {len(series_top)} top ones sit in a tight column beside U1 "
            "(0.10-0.16 mm solder-mask webs). "
            + (f"Pads {', '.join(vippo)} carry vias that the fabrication notes ask to be filled and capped "
               "(via-in-pad): if they are not, please tell us before assembly (solder wicking and "
               "tombstoning risk)." if vippo else "None of their pads carries a via."),
            78, subsequent_indent="  "),
        *textwrap.wrap(
            f"- Via-in-pad, whole board: {vip_sites} sites on {vip_pads} pads of {len(vip_parts)} parts, all "
            "laser microvias (no through via is in any pad); pads with more than one: "
            f"{', '.join(f'{ref} pad {pad} x{n}' for ref, pad, n in vip_multi) or 'none'} "
            f"({', '.join(vip_parts)}); the fabrication notes (VIA-IN-PAD table) ask for every one to be "
            "copper-filled and capped flat. If any arrive unfilled, please tell us before assembly. "
            f"{' and '.join(r for r, _, _ in one_sided)} (0201) carry a via in one pad only "
            f"({', '.join(f'{r}-{pd}' for r, pd, _ in one_sided)}, "
            f"{'/'.join(sorted({n for _, _, n in one_sided}))}; the other pad has none): a one-sided heat sink, so "
            "please check them for tombstoning at AOI and on the first article.",
            78, subsequent_indent="  "),
        f"- X1 (Molex 105017-0001 micro-USB-B, {x1_mating['side'].lower()} side) opens toward the {x1_edge}",
        "  board edge. Its shell stakes go into the plated 0.60 x 1.30 mm slots",
        "  MS1/MS2 at the mating-face end, beside the board edge. The MP1/MP4",
        "  paste only tacks them: please hand-solder MS1/MS2 from the bottom side",
        "  after reflow to",
        "  full barrel fill. Please confirm from the Molex drawing whether the",
        "  MH1/MH2 locating pegs are to be soldered.",
        *x3_card_note(78),
        "- X4 (JST S2B-PH-SM4-TB, side-entry SMT, top side, in the CPL and reflowed with",
        f"  the top side): its plug opening faces the {x4_edge} {x4_mating['edge_span']} edge and the housing",
        "  stays inside the board outline. Pin 1 (the WEST contact, red dot) is battery",
        "  positive, pin 2 is GND. Nothing is hand-soldered; the mounting pads MP1/MP2 are",
        "  paste lands too.",
        f"- U8 ({u8_mpn}, Analog Devices, bottom side): QFN-28 4 x 5 mm, 0.5 mm",
        "  pitch, exposed pad (pin 29) to GND. Pin 1 per the drawing's red dot and",
        "  the silkscreen dot.",
        "- U7 (Semtech SC189ASKTRT, SOT-23-5, bottom side): 1.0 V FPGA core buck.",
        "- Inductors L1, L2, L3, L8, L9 (bottom side) share one 2.5 x 2.0 mm body and",
        "  are usually unmarked: L1, L2, L9 = DFE252012F-2R2M=P2 (2.2 uH), L3 =",
        "  DFE252010P-1R5M=P2 (1.5 uH), L8 = DFE252012F-3R3M=P2 (3.3 uH). Load each",
        "  position from its own reel and check the reels on the first article.",
        f"- 0603 LEDs {led_refs} (cathode = pad K, anode = pad A):",
        *[f"  {g};" for g in led_groups[:-1]], f"  {led_groups[-1]}.",
        ("  The two groups face opposite ways. " if len(led_groups) > 1 else "  All face the same way. ")
        + "The drawings mark each cathode",
        "  with a red bar, the silkscreen with a dot beside pad K.",
        f"- LD0 ({ld0_manf} {ld0_mpn}, 1.6 x 1.6 mm): cathodes are on the WEST side,",
        "  the cathode-mark column (board footprint pads 2, 4, 6), anodes on the east",
        "  side (pads 1, 3, 5). The drawing's red bar and",
        "  the silkscreen dot mark that cathode column. The land is symmetric, so a",
        "  part turned 180 degrees fits but stays dark.",
        *ld0_numbering_lines(ld0_mpn),
        f"- Verify pin 1/A1 against the drawings on {pin1_text}.",
        "- Stencil from the GTP/GBP layers. Their apertures are 1:1 with copper",
        "  EXCEPT U2's 4.20 mm exposed pad EP, which already carries a 3 x 3",
        "  windowpane in GTP (nine 1.0 mm windows on a 1.25 mm pitch, 51 % of the",
        "  pad; its vias are filled and capped): do not reduce it further.",
        "  Please apply your house reductions elsewhere, in particular: U2 QFN-64",
        "  0.5 mm pitch perimeter pads; U8 exposed pad (about 85 % area,",
        "  windowpane);",
        f"  U1 {u1_land:.3f} mm round",
        "  apertures need a thin stencil (0.08 mm or thinner suggested) and a",
        "  paste that releases them reliably.",
        "",
        "SOURCING",
        "Please buy by the Manufacturer and Mfg Part # columns; every purchase line",
        "carries an exact manufacturer part number. Nothing is consigned.",
        "- Make no substitution without our written approval. Report any line with",
        "  no stock, a lifecycle problem or an ambiguous MPN as an engineering query.",
        f"- U1 {u1_mpn}: AMD-authorized distributors only (e.g. Digi-Key,",
        "  Mouser, Avnet); no local, broker or open-market stock. Ask us first if",
        "  none can supply it.",
        "- U2 FT2232HQ-REEL: FTDI-authorized distributors only (FTDI clones exist).",
        "- The BOM's last column carries per-line instructions; please follow them.",
        "",
        "QUALITY AND TEST",
        "- Lead-free (SAC) solder process.",
        "- Moisture-sensitive parts: U1, U2, U3, U4 and U8. Follow their MSL labels",
        "  for storage, floor life and bake.",
        "- X-ray U1 on every board and include it in the quotation.",
        "- AOI on both sides; workmanship to IPC-A-610 Class 2.",
        "- No firmware programming or functional test is included unless separately",
        "  quoted and supplied with a test procedure and programming image.",
        "- First article: please send photos of BOTH sides and the U1 X-ray images,",
        "  and wait for our approval before building the rest.",
        "",
        "REQUIRED ORDER REVIEW",
        "Before releasing the order, please confirm in writing:",
        "- the HDI fabrication quote, with turnkey assembly on the same order;",
        "- U1 land acceptance, and the plugging or filling of the vias near U1;",
        *textwrap.wrap(
            f"- the panel drawing ({PANEL} hybrid: 2 mm routed separators between the boards, V-cut rails at the "
            f"short ends), the break-away tab positions (no tab within 1 mm of X1, which overhangs the "
            f"{x1_mating['edge_compass']} edge at X {min(x1_face_lo, x1[0]):.1f}-{max(x1_face_hi, x1[2]):.1f} mm, "
            "and no tab residue where "
            "X2's housings seat along the long edges) and rail fiducials;",
            78, subsequent_indent="  "),
        "- your bottom-side CPL rotation convention;",
        "- authorized sourcing for U1 and U2, and any lines with no stock;",
        "- hand soldering of X1's stakes;",
        *[f"- that the top-side reflow profile, measured at {ref}, stays within {ref}'s rating ({limit});"
          for mpn, (ref, limit, _, _) in REFLOW_LIMITS.items()],
        "- J1 and X2's four strips bought, not placed, packed loose with each board,",
        "  their holes left empty;",
        f"- placement of {series_refs[0]}-{series_refs[-1]} exactly per the CPL, and that all {vip_sites}",
        "  via-in-pad sites (FAB NOTES table) arrive filled and capped;",
        "- the stencil apertures for U1, U2 and U8, and X-ray of U1 (and what the",
        "  Number of X-ray test field counts);",
        "- polarity and pin 1 against both drawings, then first-article approval.",
    ]
    wrapped = []
    for line in lines:                       # computed lines can run long: wrap them, keeping the indent
        if len(line) <= 86:
            wrapped.append(line)
            continue
        lead = len(line) - len(line.lstrip(" "))
        follow = " " * (lead + 2 if line.lstrip().startswith("- ") else lead)
        wrapped += textwrap.wrap(line, 86, initial_indent="", subsequent_indent=follow,
                                 break_on_hyphens=False)
    lines = wrapped
    path = os.path.join(ASSEMBLY, NOTES_FILENAME)
    with open(path, "w", encoding="utf-8", newline="\n") as handle:
        handle.write("\n".join(lines) + "\n")
    return path


def write_notes(parts, geometry, bom_rows):
    if ASSEMBLER == "pcbway":
        return write_notes_pcbway(parts, geometry, bom_rows)
    fitted = {
        ref
        for ref, component in parts.items()
        if component["params"].get("DNS") != "Yes"
    }
    dnp = sorted(
        (
            ref
            for ref, component in parts.items()
            if component["params"].get("DNS") == "Yes"
        ),
        key=bom_audit.natkey,
    )
    counts = assembly_counts(parts, geometry)
    unresolved = [
        row
        for row in bom_rows
        if not row["LCSC Part #"]
    ]
    if ASSEMBLER_NEUTRAL:
        title = f"{RELEASE_NAME.upper()} - ASSEMBLY NOTES"
        upload_lines = [
            "Provide the fabrication ZIP to the PCB fabricator and provide this BOM,",
            "CPL, both drawings, and these notes separately to the assembly provider.",
            "Copy all critical instructions into the quotation/order remarks.",
        ]
        gate_lines = [
            "ASSEMBLER QUALIFICATION",
            "JLCPCB does not support assembly of this HDI board. Use a separate",
            "assembler qualified for six-layer two-step sequential HDI, stacked",
            "laser microvias, an L3-L4 buried-via stage, 0201 parts, two-sided SMT,",
            "mixed SMT/THT assembly, and X-ray inspection of the CPG236 BGA.",
        ]
        placement_preview = "the assembly provider's placement preview"
        x2_provider = "the assembler"
        sourcing_lines = [
            "manufacturer, MPN, package, lifecycle, authenticity, and stock using",
            "the selected supplier's live parts system. Do not make substitutions",
            "without written approval.",
        ]
        review_lines = [
            "Confirm HDI-capable two-sided SMT/THT assembly, BGA X-ray inspection,",
            "X2's four-piece manual installation, unresolved/consigned parts,",
            "polarity, and placement preview before releasing the order.",
        ]
    else:
        title = "ZULU A7 - JLCPCB ASSEMBLY NOTES"
        upload_lines = [
            "Upload the fabrication ZIP, BOM CSV, and CPL CSV in their separate",
            "JLCPCB order fields. Copy all critical instructions from this file into",
            "the online order remarks; do not rely on this file being read automatically.",
        ]
        gate_lines = [
            "HDI ORDER GATE",
            "This is a six-layer, two-step sequential HDI board with stacked laser",
            "microvias and an L3-L4 buried-via stage. Obtain written confirmation that",
            "JLCPCB PCBA can be attached to the manually reviewed HDI fabrication quote",
            "before relying on turnkey assembly.",
        ]
        placement_preview = "JLCPCB's placement preview"
        x2_provider = "JLCPCB"
        sourcing_lines = [
            "manufacturer, MPN, package, lifecycle, authenticity, and stock in the live",
            "JLCPCB parts selector. Do not make substitutions without written approval.",
        ]
        review_lines = [
            "Confirm HDI fabrication plus two-sided SMT/THT assembly, X2's four-piece",
            "manual installation, unresolved/consigned parts, polarity, and placement",
            "preview before releasing the order.",
        ]
    lines = [
        title,
        f"Release date: {RELEASE_DATE}",
        source_line(),
        f"PCB SHA-256: {sha256(PCB)}",
        "",
        "UPLOAD SET",
        *upload_lines,
        "",
        "ASSEMBLY SCOPE",
        f"Fitted PCB designators: {len(fitted)}",
        f"Top-side fitted designators: {counts['Top']}",
        f"Bottom-side fitted designators: {counts['Bottom']}",
        f"Do not populate: {', '.join(dnp)}",
        "Assembly is required on both sides.",
        "",
        *gate_lines,
        "",
        "CPL AND ORIENTATION",
        "CPL units are millimetres from the board lower-left origin. The top drawing",
        "is viewed from the top; the bottom drawing is mirrored and viewed from the",
        "bottom. CPL rotations are the rotations stored in the final Altium PCB.",
        f"Review every polarized part and all rotations in {placement_preview}.",
        "Do not approve the order if the preview disagrees with either assembly drawing.",
        "",
        "SPECIAL COMPONENT INSTRUCTIONS",
        *wrap_x2(
            f"- X2 is not one 40-pin component. It is {NUMBER_WORDS[x2_strip_count()]} underside-mounted "
            f"THT strips: {x2_strip_text()}. The BOM therefore reports physical quantity "
            f"{x2_strip_count()} for the single PCB designator X2.",
            76),
        f"  Quote this as manual THT work. If {x2_provider} cannot process that exception,",
        "  leave X2 unpopulated for post-assembly installation.",
        "- J1 is a vertical 2x6 female through-hole Pmod header on the top side.",
        "- JP3 and JP4 are intentional DNP flying-lead/pogo positions.",
        f"- R119-R134 ({SERIES_R_MPN}) are SI-critical SDRAM series resistors: place",
        "  each exactly per the CPL.",
        "- X4 pin 1 is battery positive.",
        f"- X3's microSD card opening faces the {mating_edge('X3')[0]} board edge.",
        f"- X1's micro-USB opening faces the {mating_edge('X1')[0]} board edge.",
        "- X1-MS1/MS2 are plated 0.60 x 1.30 mm front shell-stake slots. Confirm",
        "  that both connector shell stakes seat fully before soldering.",
        "- Verify pin 1/A1 on U1, U2, U3, U4, U8, U10, Q1, and every polarized LED.",
        "- LD0 cathodes are pads 2, 4, and 6, on the WEST side under the part's",
        "  cathode mark; its anodes are pads 1, 3, and 5. The drawings' red bar and",
        "  the silkscreen dot mark the cathode column.",
        *ld0_numbering_lines(parts["LD0"]["params"].get("MANF#")),
        "",
        "SOURCING",
        "The LCSC codes in the BOM are exact identities captured by the project's",
        "September 2026 sourcing audit (the BOM's sourcing column dates any later",
        "addition), not a claim of current stock. Revalidate",
        *sourcing_lines,
        f"BOM lines without a verified exact LCSC code: {len(unresolved)}",
    ]
    for row in unresolved:
        lines.append(
            f"  {row['Designator']}: {row['Manufacturer Part Number']} "
            f"({row['Footprint']})"
        )
    lines.extend(
        [
            "",
            "QUALITY AND TEST",
            "- Inspect all BGA joints for U1 with the process controls appropriate to",
            "  an Artix-7 CPG236 package; follow MSL storage/bake requirements.",
            "- No firmware programming or functional test is included unless separately",
            "  quoted and supplied with a test procedure and programming image.",
            "- Request first-article inspection and placement-photo approval before the",
            "  remainder of the build.",
            "",
            "REQUIRED ORDER REVIEW",
            *review_lines,
        ]
    )
    path = os.path.join(ASSEMBLY, NOTES_FILENAME)
    with open(path, "w", encoding="utf-8", newline="\n") as handle:
        handle.write("\n".join(lines) + "\n")
    return path


def board_to_page(x, y, region, plot, side):
    x0, y0, x1, y1 = region
    scale = min(plot.width / (x1 - x0), plot.height / (y1 - y0))
    drawn_width = (x1 - x0) * scale
    drawn_height = (y1 - y0) * scale
    left = plot.x0 + (plot.width - drawn_width) / 2
    top = plot.y0 + (plot.height - drawn_height) / 2
    source_x = x1 - (x - x0) if side == "Bottom" else x
    page_x = left + (source_x - x0) * scale
    page_y = top + (y1 - y) * scale
    return page_x, page_y, scale


# 2026-12-10 (Rev 3 review): two things the drawings put BESIDE a part went to fixed spots: the upper X2 label at X2's
# centre and each larger pin-1 dot on the outline side nearest pad 1. Rev 3 moved R86 under that label and LD6 under
# X1's dot (and U7's / U8's dots sat on C149 / C167). Both are now placed on each page where they touch no other
# part's outline, pads or label (draw_assembly_page records those in keep_out as it draws them).
DOT_CLEARANCE = 1.0      # pt, an outer pin-1 dot to anything of another part (both strokes are 0.6 pt or less)
LABEL_CLEARANCE = (2.0, 0.5)   # pt (sideways, up/down), an X2 label's area to any pad, outline or label: the
                               # overview's upper label sits 0.64 pt under the hole pads by design (strokes 0.35 pt)
X2_LABEL_STEP = 0.25     # mm, the X2 labels' search step along their hole row
HELV = fitz.Font("helv")


def text_keep_out(centre_x, centre_y, text, font_size):
    """2026-12-10: the page area a label centred on (centre_x, centre_y) covers: its white box and its words as text
    extraction boxes them (ascender to descender), so placement and validate() measure the same thing."""
    half = fitz.get_text_length(text, fontname="helv", fontsize=font_size) / 2 + 1.2
    baseline = centre_y + font_size * 0.30
    return fitz.Rect(centre_x - half, min(centre_y - font_size * 0.75, baseline - HELV.ascender * font_size),
                     centre_x + half, max(centre_y + font_size * 0.55, baseline - HELV.descender * font_size))


def disc_gap(cx, cy, rect):
    """distance from (cx, cy) to the nearest point of rect (0 inside it)"""
    dx = max(rect.x0 - cx, 0.0, cx - rect.x1)
    dy = max(rect.y0 - cy, 0.0, cy - rect.y1)
    return (dx * dx + dy * dy) ** 0.5


def outer_dot_spot(ref, marker, box, gap, radius, keep_out):
    """2026-12-10: where ref's larger pin-1 dot goes: just outside its outline `box`, level with pad 1 (`marker`), on
    the nearest side whose spot is DOT_CLEARANCE from everything of another part in keep_out ((owner, page rect):
    outlines, pads, labels, the X2 labels, the marks placed so far). The nearest side is the one the drawings always
    used, so a dot that was clear stays where it was. None when no side is clear."""
    to_edge = {"west": marker[0] - box.x0, "east": box.x1 - marker[0],
               "north": marker[1] - box.y0, "south": box.y1 - marker[1]}
    outside = {"west": (box.x0 - gap, marker[1]), "east": (box.x1 + gap, marker[1]),
               "north": (marker[0], box.y0 - gap), "south": (marker[0], box.y1 + gap)}
    for edge in sorted(to_edge, key=lambda k: (round(to_edge[k], 3), k)):
        x, y = outside[edge]
        if all(owner == ref or disc_gap(x, y, rect) >= radius + DOT_CLEARANCE for owner, rect in keep_out):
            return x, y
    return None


def x2_label_spot(item, text, label_y, font_size, region, plot, side, board_rect, keep_out):
    """2026-12-10: the page point an X2 label is centred on: on its row's line label_y, at X2's centre when that is
    clear, else the nearest clear point X2_LABEL_STEP mm steps east / west along the row (east first on a tie).
    Clear = on the board and LABEL_CLEARANCE (sideways, up/down) from every pad (X2's own holes too), outline and
    label in keep_out.
    None when the row has no clear point."""
    cx, cy = LABEL_CLEARANCE
    for k in [0] + [s * n for n in range(1, int(BOARD_WIDTH / X2_LABEL_STEP) + 1) for s in (1, -1)]:
        x = item["x"] + k * X2_LABEL_STEP
        if not region[0] <= x <= region[2]:
            continue
        px, py, _ = board_to_page(x, label_y, region, plot, side)
        area = text_keep_out(px, py, text, font_size)
        area = fitz.Rect(area.x0 - cx, area.y0 - cy, area.x1 + cx, area.y1 + cy)
        if board_rect.contains(area) and not any(area.intersects(rect) for _, rect in keep_out):
            return px, py
    return None


def draw_assembly_page(doc, side, region, label, parts, geometry):
    page = doc.new_page(width=1190.55, height=841.89)
    page.insert_text(
        (42, 37),
        f"{RELEASE_NAME} - {side} Assembly Drawing - {label}",
        fontsize=18,
        fontname="hebo",
        color=(0.08, 0.10, 0.14),
    )
    view_note = (
        "MIRRORED - viewed from bottom"
        if side == "Bottom"
        else "Viewed from top"
    )
    page.insert_text(
        (42, 57),
        f"{view_note}; dimensions and coordinate grid in millimetres",
        fontsize=9,
        color=(0.25, 0.28, 0.32),
    )
    plot = fitz.Rect(52, 78, page.rect.width - 42, page.rect.height - 58)
    x0, y0, x1, y1 = region

    p0 = board_to_page(x0, y0, region, plot, side)
    p1 = board_to_page(x1, y1, region, plot, side)
    board_rect = fitz.Rect(
        min(p0[0], p1[0]), min(p0[1], p1[1]), max(p0[0], p1[0]), max(p0[1], p1[1])
    )
    page.draw_rect(
        board_rect,
        color=(0.08, 0.10, 0.14),
        fill=(0.97, 0.98, 0.98),
        width=1.2,
    )

    for grid_x in range(int(x0 // 5) * 5, int(x1) + 1, 5):
        if grid_x < x0:
            continue
        a = board_to_page(grid_x, y0, region, plot, side)
        b = board_to_page(grid_x, y1, region, plot, side)
        page.draw_line((a[0], a[1]), (b[0], b[1]), color=(0.87, 0.88, 0.89), width=0.35)
        page.insert_text((a[0] - 7, board_rect.y1 + 13), str(grid_x), fontsize=6.5)
    for grid_y in range(int(y0 // 5) * 5, int(y1) + 1, 5):
        if grid_y < y0:
            continue
        a = board_to_page(x0, grid_y, region, plot, side)
        b = board_to_page(x1, grid_y, region, plot, side)
        page.draw_line((a[0], a[1]), (b[0], b[1]), color=(0.87, 0.88, 0.89), width=0.35)
        page.insert_text((board_rect.x0 - 23, a[1] + 2), str(grid_y), fontsize=6.5)

    side_refs = [
        ref
        for ref, component in parts.items()
        if geometry[ref]["layer"] == side
        and x0 <= geometry[ref]["x"] <= x1
        and y0 <= geometry[ref]["y"] <= y1
    ]
    side_ref_set = set(side_refs)
    # 2026-12-10 (Rev 3 review): (owner ref, page rect) of every pad, outline and label drawn on this page; the X2
    # labels and the outer pin-1 dots are placed clear of them (x2_label_spot, outer_dot_spot)
    keep_out = []

    for item in geometry.values():
        for pad in item["pads"]:
            through_hole = pad["hole"] > 1e-6
            if not through_hole and item["ref"] not in side_ref_set:
                continue
            if not through_hole and pad["layer"] != side:
                continue
            if not (x0 <= pad["x"] <= x1 and y0 <= pad["y"] <= y1):
                continue
            center = board_to_page(pad["x"], pad["y"], region, plot, side)
            scale = center[2]
            width = max(pad["sx"] * scale, 0.8)
            height = max(pad["sy"] * scale, 0.8)
            pad_rect = fitz.Rect(
                center[0] - width / 2,
                center[1] - height / 2,
                center[0] + width / 2,
                center[1] + height / 2,
            )
            keep_out.append((item["ref"], pad_rect))
            fill = (0.72, 0.77, 0.82) if through_hole else (0.42, 0.62, 0.78)
            if pad["round"] and abs(width - height) < 0.25:
                page.draw_circle(
                    (center[0], center[1]),
                    width / 2,
                    color=(0.22, 0.30, 0.38),
                    fill=fill,
                    width=0.35,
                )
            else:
                page.draw_rect(
                    pad_rect,
                    color=(0.22, 0.30, 0.38),
                    fill=fill,
                    width=0.35,
                )
            if through_hole:
                page.draw_circle(
                    (center[0], center[1]),
                    max(pad["hole"] * scale / 2, 0.45),
                    color=(0.2, 0.2, 0.2),
                    fill=(1, 1, 1),
                    width=0.3,
                )

    detail = (x1 - x0) < BOARD_WIDTH - 1
    font_size = 7.0 if detail else 4.6
    loose = loose_refs(parts)
    # polarity marks are collected here and drawn after every part, so no later outline or label box covers them
    marks = []
    x2_item = None
    for ref in sorted(side_refs, key=bom_audit.natkey):
        item = geometry[ref]
        bx0, by0, bx1, by1 = item["bbox"]
        c0 = board_to_page(bx0, by0, region, plot, side)
        c1 = board_to_page(bx1, by1, region, plot, side)
        box = fitz.Rect(
            min(c0[0], c1[0]), min(c0[1], c1[1]), max(c0[0], c1[0]), max(c0[1], c1[1])
        )
        dnp = parts[ref]["params"].get("DNS") == "Yes"
        if ref in loose and ref != "X2":
            # 2026-11-21: a header shipped loose (J1): dashed outline, its holes labelled as left empty, no pin-1 marks
            page.draw_rect(box, color=(0.60, 0.60, 0.60), width=0.55, dashes="[2 2]")
            keep_out.append((ref, box))
            centre_x = (box.x0 + box.x1) / 2
            centre_y = (box.y0 + box.y1) / 2
            for k, label_text in enumerate((f"{ref} holes left empty", "header shipped loose")):
                text_width = fitz.get_text_length(label_text, fontname="helv", fontsize=font_size)
                line_y = centre_y + (k - 0.5) * font_size * 1.45
                keep_out.append((ref, text_keep_out(centre_x, line_y, label_text, font_size)))
                page.draw_rect(
                    fitz.Rect(centre_x - text_width / 2 - 1.2, line_y - font_size * 0.75,
                              centre_x + text_width / 2 + 1.2, line_y + font_size * 0.55),
                    color=None, fill=(1, 1, 1), fill_opacity=0.86,
                )
                page.insert_text((centre_x - text_width / 2, line_y + font_size * 0.30), label_text,
                                 fontsize=font_size, fontname="helv", color=(0.55, 0.12, 0.10))
            continue
        if ref == "X2":
            # 2026-12-10 (Rev 3 review): its labels are drawn after this loop, where every other part's outline, label
            # and pads on the page are known (X2 is the last bottom part, so the drawing order is unchanged)
            x2_item = item
            if ref in loose:
                continue          # not placed: no pin-1 dot on its holes
        else:
            page.draw_rect(
                box,
                color=(0.60, 0.60, 0.60) if dnp else (0.10, 0.40, 0.24),
                width=0.55,
                dashes="[2 2]" if dnp else None,
            )
            keep_out.append((ref, box))
            label_text = f"DNP {ref}" if dnp else ref
            text_width = fitz.get_text_length(
                label_text, fontname="helv", fontsize=font_size
            )
            center_x = (box.x0 + box.x1) / 2
            center_y = (box.y0 + box.y1) / 2
            keep_out.append((ref, text_keep_out(center_x, center_y, label_text, font_size)))
            text_box = fitz.Rect(
                center_x - text_width / 2 - 1.2,
                center_y - font_size * 0.75,
                center_x + text_width / 2 + 1.2,
                center_y + font_size * 0.55,
            )
            page.draw_rect(
                text_box,
                color=None,
                fill=(1, 1, 1),
                fill_opacity=0.82,
            )
            page.insert_text(
                (center_x - text_width / 2, center_y + font_size * 0.30),
                label_text,
                fontsize=font_size,
                fontname="helv",
                color=(0.55, 0.12, 0.10) if dnp else (0.05, 0.07, 0.09),
            )

        cathode_column = [pad for pad in item["pads"] if pad["pad"] in LED_CATHODE_PADS.get(item["footprint"], ())]
        if cathode_column:
            # multi-die LED (LD0): a red bar over the cathode column, where the silkscreen dot is (2026-11-20),
            # instead of the pin-1 dots (its pad 1 is an anode)
            corners = [board_to_page(pad["x"] + sx * pad["sx"] / 2, pad["y"] + sy * pad["sy"] / 2, region, plot, side)
                       for pad in cathode_column for sx in (-1, 1) for sy in (-1, 1)]
            xs, ys = [c[0] for c in corners], [c[1] for c in corners]
            marks.append(("bar", sum(xs) / len(xs), (min(ys) + max(ys)) / 2,
                          (1.0 if detail else 0.7, (max(ys) - min(ys)) / 2), ref))
            continue
        pin_one = next(
            (pad for pad in item["pads"] if pad["pad"] == "1"),
            next((pad for pad in item["pads"] if pad["pad"] == "A1"), None),
        )
        # 2026-11-20: pin 1 is marked only on multi-pin parts (ICs, Q1, connectors, arrays, BTN, J1, JP3/JP4; LD0 has the bar above);
        # a dot on one end of a 2-pin resistor, capacitor or inductor implied a polarity it does not have and
        # buried the marks that matter. Each multi-pin part gets the dot on pad 1/A1 AND a larger dot just
        # outside its outline beside that pad, so the orientation reads at a glance on the overview pages.
        multi_pin = len({pad["pad"] for pad in item["pads"]}) > 2
        if pin_one is not None and multi_pin:
            marker = board_to_page(pin_one["x"], pin_one["y"], region, plot, side)
            marks.append(("pad", marker[0], marker[1], 2.1 if detail else 1.35, ref))
            if ref != "X2":   # X2's outline is the whole header field; its strips are hand-placed, pin 1 is the pad dot
                radius = 3.8 if detail else 2.9
                gap = radius + (1.0 if detail else 0.7)
                # 2026-12-10 (Rev 3 review): the side is chosen below, once every part is drawn (outer_dot_spot); the
                # nearest side alone put X1's dot on LD6
                marks.append(("body", marker, (box, gap), radius, ref))
        cathode = next((pad for pad in item["pads"] if pad["pad"] == "K"), None)
        if pin_one is None and cathode is not None:
            # two-pad LEDs (pads A/K): a red bar across the cathode pad
            marker = board_to_page(cathode["x"], cathode["y"], region, plot, side)
            half_w = (1.0 if detail else 0.7)
            half_h = max(cathode["sy"] * marker[2] / 2, 2.0 if detail else 1.3)
            marks.append(("bar", marker[0], marker[1], (half_w, half_h), ref))

    if x2_item is not None:
        # 2026-12-10 (Rev 3 review): X2's row labels, each where it touches no pad, outline or label (x2_label_spot);
        # at X2's centre the upper one sat on R86
        x2_loose = "X2" in loose     # PCBWay mode since 2026-11-21: the strips are shipped loose
        for label_text, label_y in (
            ("X2 holes left empty - upper strips shipped loose" if x2_loose
             else "X2 - two upper-row header strips", 23.1),
            ("X2 holes left empty - lower strips shipped loose" if x2_loose
             else "X2 - two lower-row header strips", 2.3),
        ):
            anchor = x2_label_spot(x2_item, label_text, label_y, font_size, region, plot, side, board_rect, keep_out)
            if anchor is None:
                raise ValueError(f"{side} drawing, {label}: no clear place on its row for '{label_text}'")
            keep_out.append(("X2", text_keep_out(anchor[0], anchor[1], label_text, font_size)))
            text_width = fitz.get_text_length(
                label_text, fontname="helv", fontsize=font_size
            )
            text_box = fitz.Rect(
                anchor[0] - text_width / 2 - 1.2,
                anchor[1] - font_size * 0.75,
                anchor[0] + text_width / 2 + 1.2,
                anchor[1] + font_size * 0.55,
            )
            page.draw_rect(
                text_box,
                color=None,
                fill=(1, 1, 1),
                fill_opacity=0.86,
            )
            page.insert_text(
                (anchor[0] - text_width / 2, anchor[1] + font_size * 0.30),
                label_text,
                fontsize=font_size,
                fontname="helv",
                color=(0.55, 0.12, 0.10) if x2_loose else (0.05, 0.07, 0.09),
            )

    # 2026-12-10 (Rev 3 review): each outer pin-1 dot on the nearest side of its outline that is clear of every other
    # part's outline, pads and label, the X2 labels, the bars and pad dots, and the outer dots placed before it
    placed = [(ref, fitz.Rect(mx - sx, my - sy, mx + sx, my + sy))
              for kind, mx, my, size, ref in marks if kind != "body"
              for sx, sy in [size if kind == "bar" else (size, size)]]
    for i, (kind, marker, request, radius, ref) in enumerate(marks):
        if kind != "body":
            continue
        spot = outer_dot_spot(ref, marker, *request, radius, keep_out + placed)
        if spot is None:
            raise ValueError(f"{side} drawing, {label}: no side of {ref}'s outline has room for its pin-1 dot")
        marks[i] = ("body", spot[0], spot[1], radius, ref)
        placed.append((ref, fitz.Rect(spot[0] - radius, spot[1] - radius, spot[0] + radius, spot[1] + radius)))

    for kind, mx, my, size, _ in marks:
        if kind == "bar":
            half_w, half_h = size
            page.draw_rect(
                fitz.Rect(mx - half_w, my - half_h, mx + half_w, my + half_h),
                color=(0.78, 0.08, 0.08),
                fill=(0.92, 0.15, 0.12),
                width=0.3,
            )
        else:
            page.draw_circle(
                (mx, my),
                size,
                color=(0.78, 0.08, 0.08) if kind == "pad" else (0.55, 0.04, 0.04),
                fill=(0.92, 0.15, 0.12),
                width=0.4 if kind == "pad" else 0.6,
            )

    preview_text = {
        "neutral": "the assembler's placement preview",
        "pcbway": "PCBWay's engineering review",
    }.get(ASSEMBLER, "JLCPCB's placement preview")
    if loose:
        # 2026-11-21 review: the footer says what is drawn (LOOSE_LEGEND); it no longer fits on one line, so it takes
        # a second line below the first
        footer = [("Red dots = pin 1/A1 of every placed multi-pin part: one on the pad, a larger one just outside the "
                   "outline beside it (2-pin R/C/L carry none). Red bar = LED cathode (pad K; LD0's cathode column).",
                   page.rect.height - 28),
                  (f"{LOOSE_LEGEND} Verify every rotation and polarity in {preview_text}.", page.rect.height - 17)]
    else:
        footer = [("Red dots = pin 1/A1 of every multi-pin part: one on the pad, a larger one just outside the outline "
                   "beside it (2-pin R/C/L carry none). Red bar = LED cathode (pad K; LD0's cathode column). Dashed red "
                   f"label = DNP. Verify every rotation and polarity in {preview_text}.", page.rect.height - 28)]
    for footer_text, footer_y in footer:
        page.insert_text(
            (52, footer_y),
            footer_text,
            fontsize=8,
            color=(0.24, 0.27, 0.31),
        )
    return set(side_refs)


def write_drawing(side, parts, geometry):
    output = os.path.join(ASSEMBLY, DRAWING_FILENAME.format(side=side))
    document = fitz.open()
    # the detail windows are the two halves with 1.575 mm overlap each side of the centre line (36.5 / 33.35 mm on
    # the 69.85 mm Rev 2 board; 35.865 / 32.715 mm on this 68.58 mm Rev 4 board; the no-PMOD copy computed them)
    half = BOARD_WIDTH / 2
    regions = [
        ((0.0, 0.0, BOARD_WIDTH, BOARD_HEIGHT), "Overview"),
        ((0.0, 0.0, round(half + 1.575, 2), BOARD_HEIGHT), "West Detail"),
        ((round(half - 1.575, 2), 0.0, BOARD_WIDTH, BOARD_HEIGHT), "East Detail"),
    ]
    shown = set()
    for region, label in regions:
        shown.update(draw_assembly_page(document, side, region, label, parts, geometry))
    document.set_metadata(
        {
            "title": f"{RELEASE_NAME} {side} Assembly Drawing",
            "author": "Zulu A7 project",
            "subject": {
                "neutral": "assembly reference",
                "pcbway": "PCBWay assembly reference",
            }.get(ASSEMBLER, "JLCPCB assembly reference"),
            "keywords": {
                "neutral": "Zulu A7, assembly, pick and place",
                "pcbway": "Zulu A7, PCBWay, assembly, pick and place",
            }.get(ASSEMBLER, "Zulu A7, JLCPCB, assembly, pick and place"),
            "creator": ("tools/generate_jlcpcb_assembly.py" if ASSEMBLER == "jlcpcb"
                        else "Zulu A7 assembly generator"),
            "producer": "PyMuPDF",
            "creationDate": f"D:{RELEASE_DATE.replace('-', '')}000000-07'00'",
        }
    )
    document.save(output, garbage=4, deflate=True, no_new_id=True)   # no random /ID: reruns give the same bytes
    document.close()
    return output, shown


def read_csv(path):
    with open(path, newline="", encoding="utf-8-sig") as handle:
        return list(csv.DictReader(handle))


# 2026-12-10 (Rev 3 review): how drawing_clash_problems() tells the drawn objects apart, by draw_assembly_page's
# colours: pin-1 dots and cathode bars share the red fill; the dot on pad 1 is stroked PAD_DOT_STROKE (the outer dot
# darker); part outlines are stroke-only rectangles (green placed, grey DNP / shipped loose); pads are stroked PAD_STROKE.
RED_MARK_FILL = (0.92, 0.15, 0.12)
PAD_DOT_STROKE = (0.78, 0.08, 0.08)
OUTLINE_STROKES = {(0.10, 0.40, 0.24), (0.60, 0.60, 0.60)}
PAD_STROKE = (0.22, 0.30, 0.38)
WORD_OVERLAP = 0.05      # pt, word boxes sharing less than this in x or y only touch


def drawing_clash_problems(path):
    """2026-12-10 (Rev 3 review): read a written drawing back and list what is drawn over something else, per page:
    - two words whose boxes overlap. All pairs are compared: the words of one inserted text never overlap each other,
      so an overlap is always between two texts (the Rev 3 release had R86 under the bottom X2 label);
    - a red pin-1 dot on another part's outline or on a cathode bar. The dot on pad 1 may touch only the outline it
      sits in (the smallest one around its centre); the larger outer dot, just outside its own outline, may touch no
      outline, bar, pad, word or other dot (the Rev 3 release had X1's on LD6, U7's on C149, U8's on C167).
    A touched outline is named by the word nearest its centre (its designator label)."""
    def colour(value):
        return tuple(round(c, 2) for c in value or ())

    def grown(rect, by):
        return fitz.Rect(rect.x0 - by, rect.y0 - by, rect.x1 + by, rect.y1 + by)

    problems = []
    with fitz.open(path) as document:
        for number, page in enumerate(document, 1):
            where = f"{os.path.basename(path)} page {number}"
            words = page.get_text("words")
            boxes = [fitz.Rect(word[:4]) for word in words]
            for i, a in enumerate(boxes):
                for j in range(i + 1, len(boxes)):
                    b = boxes[j]
                    if min(a.x1, b.x1) - max(a.x0, b.x0) > WORD_OVERLAP and \
                            min(a.y1, b.y1) - max(a.y0, b.y0) > WORD_OVERLAP:
                        problems.append(f"{where}: words '{words[i][4]}' {tuple(round(v, 1) for v in a)} and "
                                        f"'{words[j][4]}' {tuple(round(v, 1) for v in b)} overlap")

            def name(rect):
                inside = [(abs((b.x0 + b.x1 - rect.x0 - rect.x1) / 2) + abs((b.y0 + b.y1 - rect.y0 - rect.y1) / 2),
                           words[k][4]) for k, b in enumerate(boxes)
                          if rect.contains(fitz.Point((b.x0 + b.x1) / 2, (b.y0 + b.y1) / 2))]
                return min(inside)[1] if inside else "?"

            outlines, bars, pads, dots = [], [], [], []
            for drawing in page.get_drawings():
                kinds = {item[0] for item in drawing["items"]}
                half = (drawing.get("width") or 0) / 2
                if colour(drawing.get("fill")) == RED_MARK_FILL:
                    if kinds == {"re"}:
                        bars.append(grown(drawing["rect"], half))
                    elif "c" in kinds:
                        r = drawing["rect"]
                        dots.append((colour(drawing.get("color")) != PAD_DOT_STROKE, (r.x0 + r.x1) / 2,
                                     (r.y0 + r.y1) / 2, r.width / 2 + half))
                elif drawing["type"] == "s" and kinds == {"re"} and colour(drawing.get("color")) in OUTLINE_STROKES:
                    outlines.append(grown(drawing["rect"], half))
                elif colour(drawing.get("color")) == PAD_STROKE:
                    pads.append(grown(drawing["rect"], half))
            for k, (outer, cx, cy, r) in enumerate(dots):
                around = sorted((o for o in outlines if o.contains(fitz.Point(cx, cy))), key=lambda o: o.width * o.height)
                own = None if outer or not around else around[0]
                # whose dot: the outline it sits in (pad dot), else the nearest outline it does not touch (outer dot)
                clear = [o for o in outlines if disc_gap(cx, cy, o) >= r]
                owner = own or (min(clear, key=lambda o: disc_gap(cx, cy, o)) if clear else None)
                at = (f"{where}: {name(owner) if owner else '?'}'s {'outer ' if outer else ''}pin-1 dot at "
                      f"({cx:.1f}, {cy:.1f}) pt")
                for o in outlines:
                    if o is not own and disc_gap(cx, cy, o) < r:
                        problems.append(f"{at} touches {name(o)}'s outline")
                if any(disc_gap(cx, cy, b) < r for b in bars):
                    problems.append(f"{at} touches a cathode bar")
                if not outer:
                    continue
                if any(disc_gap(cx, cy, p) < r for p in pads):
                    problems.append(f"{at} touches a pad")
                hit = [words[n][4] for n, b in enumerate(boxes) if disc_gap(cx, cy, b) < r]
                if hit:
                    problems.append(f"{at} touches the text {' '.join(hit)!r}")
                if any(n != k and ((cx - ox) ** 2 + (cy - oy) ** 2) ** 0.5 < r + orad
                       for n, (_, ox, oy, orad) in enumerate(dots)):
                    problems.append(f"{at} touches another dot")
    return problems


def validate(outputs, parts, geometry, bom_rows, drawing_refs):
    fitted = fitted_refs(parts)        # placed by the assembler: 2026-11-21, ship-loose parts are not fitted
    loose = loose_refs(parts)          # empty outside PCBWay mode
    dnp = dns_refs(parts)
    if fitted & loose or dnp & loose or fitted & dnp or fitted | loose | dnp != set(parts):
        raise ValueError("fitted / loose / DNS sets overlap or miss a part")
    bom_csv = read_csv(outputs["bom"])
    if ASSEMBLER == "pcbway":
        if list(bom_csv[0].keys()) != PCBWAY_COLUMNS:
            raise ValueError(f"PCBWay BOM columns changed: {list(bom_csv[0].keys())}")
        buy = [row for row in bom_csv if row["Type"] not in ("DNS", LOOSE_TYPE)]   # placed purchase lines
        loose_rows = [row for row in bom_csv if row["Type"] == LOOSE_TYPE]
        dns_refs_seen = {row["Designator"] for row in bom_csv if row["Type"] == "DNS"}
        if dns_refs_seen != dnp:
            raise ValueError(f"BOM DNS rows {sorted(dns_refs_seen)} != DNP parts {sorted(dnp)}")
        # 2026-11-21: the ship-loose lines are exactly LOOSE_PARTS (designator, MPN, maker, Qty), bought with the
        # instruction, and cover exactly the loose designators
        want_loose = sorted((ref, mpn, maker, str(qty)) for ref, lines in LOOSE_PARTS.items() if ref in loose
                            for mpn, maker, qty in lines)
        got_loose = sorted((row["Designator"], row["Mfg Part #"], row["Manufacturer"], row["Qty"])
                           for row in loose_rows)
        if got_loose != want_loose or {row["Designator"] for row in loose_rows} != loose:
            raise ValueError(f"ship-loose BOM lines {got_loose} != LOOSE_PARTS {want_loose}")
        for row in loose_rows:
            note = row["Your Instructions / Notes"]
            if int(row["Qty"]) < 1 or not note.startswith(LOOSE_INSTRUCTION) or "Not in the CPL." not in note \
                    or "holes stay EMPTY" not in note or "shipped loose" not in row["Package/Footprint"]:
                raise ValueError(f"ship-loose line without quantity or instruction: {row}")
        for row in buy:
            refs = row["Designator"].split(",")
            if not row["Mfg Part #"] or not row["Manufacturer"]:
                raise ValueError(f"PCBWay BOM line without manufacturer or MPN: {row}")
            if row["Type"] not in ("SMD", "thru-hole"):
                raise ValueError(f"invalid PCBWay Type: {row}")
            if row["Type"] == "thru-hole":   # 2026-11-21: Number of Through-Hole Parts = 0 in the notes
                raise ValueError(f"a through-hole part is placed (the notes say none is): {row}")
            if refs != ["X2"] and int(row["Qty"]) != len(refs):
                raise ValueError(f"PCBWay BOM quantity != designator count: {row}")
            if set(refs) & loose:
                raise ValueError(f"a ship-loose designator is on a placed line: {row}")
        if sum(int(row["Qty"]) for row in bom_csv if row["Designator"] == "X2") != 4:
            raise ValueError("X2 must be four strips in the PCBWay BOM")
        # Rev 2: the X2 lines must be exactly X2_STRIPS (held to the schematic and board by check_x2); since
        # 2026-11-21 bought as Ship loose lines, not placed
        x2_lines = sorted((row["Mfg Part #"], int(row["Qty"]), row["Manufacturer"], row["Type"])
                          for row in bom_csv if row["Designator"] == "X2")
        x2_table = sorted((mpn, len(runs), X2_MAKER, LOOSE_TYPE) for mpn, _, _, _, runs in X2_STRIPS)
        if x2_lines != x2_table:
            raise ValueError(f"PCBWay BOM X2 lines {x2_lines} != X2_STRIPS {x2_table}")
        bom_csv = buy
        cpl_expected = {ref for ref in fitted if geometry[ref]["has_smd"]}
    else:
        cpl_expected = fitted
    bom_refs = {
        ref
        for row in bom_csv
        for ref in row["Designator"].split(",")
        if ref
    }
    cpl_rows = read_csv(outputs["cpl"])
    cpl_refs = {row["Designator"] for row in cpl_rows}
    if bom_refs != fitted:
        raise ValueError(
            f"BOM designator mismatch: missing={sorted(fitted - bom_refs)} "
            f"extra={sorted(bom_refs - fitted)}"
        )
    if cpl_refs != cpl_expected:
        raise ValueError(
            f"CPL designator mismatch: missing={sorted(cpl_expected - cpl_refs)} "
            f"extra={sorted(cpl_refs - cpl_expected)}"
        )
    if dnp & bom_refs or dnp & cpl_refs:
        raise ValueError("DNP designators leaked into BOM or CPL")
    if loose & bom_refs or loose & cpl_refs:
        raise ValueError("ship-loose designators leaked into a placed BOM line or the CPL")
    if len(cpl_rows) != len(cpl_refs):
        raise ValueError("duplicate CPL designators")
    for row in cpl_rows:
        x = float(row["Mid X"].removesuffix("mm"))
        y = float(row["Mid Y"].removesuffix("mm"))
        if not (0 <= x <= BOARD_WIDTH and 0 <= y <= BOARD_HEIGHT):
            raise ValueError(f"CPL coordinate is outside the board: {row}")
        if row["Layer"] not in {"Top", "Bottom"}:
            raise ValueError(f"invalid CPL layer: {row}")
        if int(row["Rotation"]) not in {0, 90, 180, 270}:
            raise ValueError(f"invalid CPL rotation: {row}")

    expected_by_side = {
        side: {ref for ref in parts if geometry[ref]["layer"] == side}
        for side in ("Top", "Bottom")
    }
    for side in ("Top", "Bottom"):
        if drawing_refs[side] != expected_by_side[side]:
            raise ValueError(
                f"{side} drawing coverage mismatch: "
                f"missing={sorted(expected_by_side[side] - drawing_refs[side])}"
            )
        document = fitz.open(outputs[side.lower()])
        if document.page_count != 3:
            raise ValueError(f"{side} drawing has {document.page_count} pages, expected 3")
        text = "\n".join(page.get_text() for page in document)
        document.close()
        for ref in expected_by_side[side]:
            if re.search(rf"(?<![A-Za-z0-9$]){re.escape(ref)}(?![A-Za-z0-9])", text) is None:
                raise ValueError(f"{ref} is missing from {side} drawing text")
        # 2026-11-21: every ship-loose designator on this side is labelled as holes left empty, on every page
        # that shows its label, and the footer says what is drawn (LOOSE_LEGEND, not the old "dashed red label")
        for ref in loose & expected_by_side[side]:
            if f"{ref} holes left empty" not in text or "shipped loose" not in text:
                raise ValueError(f"{side} drawing does not label {ref}'s holes as left empty / shipped loose")
        flat_text = " ".join(text.split())
        if loose and (flat_text.count(LOOSE_LEGEND) != 3 or "dashed red label" in flat_text.lower()):
            raise ValueError(f"{side} drawing footer does not explain the DNP and ship-loose labels as drawn")
        # 2026-12-10 (Rev 3 review): no text on other text and no pin-1 dot on another part, read back from the PDF
        clashes = drawing_clash_problems(outputs[side.lower()])
        if clashes:
            raise ValueError(f"{side} drawing has {len(clashes)} overlap(s): " + "; ".join(clashes[:8]))

    # Fab B: no removed part may come back, and BOM line quantities must equal their CPL rows.
    stale = {row["Mfg Part #"] if ASSEMBLER == "pcbway" else row["Manufacturer Part Number"]
             for row in read_csv(outputs["bom"])} & STALE_MPNS
    if stale or STALE_REFS & set(parts):
        raise ValueError(f"removed parts reached the release: {sorted(stale)} {sorted(STALE_REFS & set(parts))}")
    if ASSEMBLER == "pcbway":
        cpl_count = {row["Designator"] for row in cpl_rows}
        for row in bom_csv:
            refs = row["Designator"].split(",")
            if row["Type"] == "SMD" and (len(refs) != int(row["Qty"]) or not set(refs) <= cpl_count):
                raise ValueError(f"BOM line does not match its CPL rows: {row}")
            if row["Type"] == "thru-hole" and set(refs) & cpl_count:
                raise ValueError(f"through-hole part in the CPL: {row}")
        for row in cpl_rows:
            ref = row["Designator"]
            if row["Layer"] != geometry[ref]["layer"] or int(row["Rotation"]) != geometry[ref]["rotation"]:
                raise ValueError(f"CPL row differs from the PcbDoc: {row}")
        # R119-R134 are one BOM line and their CPL rows are the no-PMOD poses (side, rotation, centre)
        poses = series_r_poses()
        lines = [row for row in bom_csv if row["Mfg Part #"] == SERIES_R_MPN]
        if len(lines) != 1 or set(lines[0]["Designator"].split(",")) != set(poses) or int(lines[0]["Qty"]) != 16 \
                or lines[0]["Manufacturer"] != "Yageo":
            raise ValueError(f"{SERIES_R_MPN} BOM lines {lines} != one Yageo line for {sorted(poses)}")
        rows = {row["Designator"]: row for row in cpl_rows if row["Designator"] in poses}
        for ref, p in poses.items():
            row = rows.get(ref)
            if row is None or row["Layer"] != p["side"] or int(row["Rotation"]) != p["rot"] \
                    or abs(float(row["Mid X"].removesuffix("mm")) - p["x"]) > 0.005 \
                    or abs(float(row["Mid Y"].removesuffix("mm")) - p["y"]) > 0.005:
                raise ValueError(f"CPL row for {ref} {row} != no-PMOD {p['side']} {p['rot']} ({p['x']:.4f}, {p['y']:.4f})")

    expected_rows = len(pcbway_rows(bom_rows, parts, geometry)) if ASSEMBLER == "pcbway" else len(bom_rows)
    if expected_rows != len(read_csv(outputs["bom"])):
        raise ValueError("BOM row count changed during serialization")
    with open(outputs["notes"], encoding="utf-8") as handle:
        notes = handle.read()
    if ASSEMBLER == "pcbway" and ("JLCPCB" in notes or "LCSC" in notes or max(map(len, notes.splitlines())) > 88):
        raise ValueError("PCBWay notes mention JLCPCB/LCSC or have a line over 88 characters")
    if ASSEMBLER == "pcbway":
        # 2026-11-21: the notes ask for no through-hole assembly, name every ship-loose line, say each loose
        # designator is SHIPPED LOOSE, and no longer ask for selective soldering
        flat = " ".join(notes.split())
        if "Number of Through-Hole Parts = 0 (" not in flat:
            raise ValueError("the PCBWay notes do not say Number of Through-Hole Parts = 0")
        for ref, lines in LOOSE_PARTS.items():
            for mpn, _, qty in lines:
                if f"{ref} = {mpn} x{qty}" not in flat:
                    raise ValueError(f"the PCBWay notes do not name the ship-loose line {ref} = {mpn} x{qty}")
            if not re.search(rf"- {re.escape(ref)}\b[^.]*SHIPPED LOOSE", flat):
                raise ValueError(f"the PCBWay notes have no SHIPPED LOOSE paragraph for {ref}")
        if re.search(r"selective", flat, re.I):
            raise ValueError("the PCBWay notes still ask for selective soldering")
        # 2026-11-21 review: nothing asks PCBWay to solder, fit, mount, populate or depanel-before-fitting a loose
        # designator (outside the controlled SHIPPED LOOSE / Loose parts wording), the Loose parts line is there, the
        # loose headers' plated holes are in the short-edge list, and the legend says what the drawings draw
        problems = loose_notes_problems(notes, loose)
        if problems:
            raise ValueError(f"the PCBWay notes ask for a ship-loose part to be fitted: {problems[0][:160]!r}")
        if loose and "- Loose parts (" not in notes:
            raise ValueError("the PCBWay notes have no Loose parts line")
        for ref, edge, dist in short_edge_parts(geometry, loose):
            if f"{ref} {dist:.2f} mm from the {edge} edge {LOOSE_EDGE_MARK}" not in flat:
                raise ValueError(f"the short-edge list does not name {ref} {dist:.2f} mm from the {edge} edge "
                                 f"{LOOSE_EDGE_MARK}")
        # 2026-12-11 independent review: every MLCC perpendicular to a score line is marked in the short-edge list and named in
        # the do-not-flex sentence (assembly-2); R90 / R93's one-sided via-in-pad is in the notes (assembly-1)
        for ref, (edge, dist, value, size) in flex_caps(parts, geometry, fitted).items():
            if f"{ref} {dist:.2f} mm from the {edge} edge {flex_edge_mark(value, size)}" not in flat \
                    or not re.search(rf"Do not flex the board near [^.(]*\b{ref}\b", flat) \
                    or flex_reason(ref, edge, dist) not in flat or re.search(r"across the (?:\w+ )?score line", flat):
                raise ValueError(f"the PCBWay notes do not warn about {ref} perpendicular to the {edge} score line, "
                                 "or still say 'across the ... score line'")
        if "Depanel with a supported cutter, not by hand-snapping." not in flat:
            raise ValueError("the PCBWay notes lost 'Depanel with a supported cutter, not by hand-snapping.'")
        for ref, pad, _ in one_sided_vippo(geometry):
            if f"{ref}-{pad}" not in flat or "check them for tombstoning" not in flat:
                raise ValueError(f"the PCBWay notes do not ask for a tombstoning check of {ref}")
        if loose and ('dashed grey outline + red "DNP" label = not placed (DNS)' not in flat
                      or "dashed red label" in flat.lower()):
            raise ValueError("the PCBWay notes' drawing legend does not say what the drawings draw")
        # the fabrication ZIP the notes name: it must exist, carry the current FAB_NOTES, and FAB_NOTES must describe
        # this PcbDoc (the assembly release is re-dated, the fabrication release is not)
        import zipfile
        fab_dir = os.path.join(ROOT, "fabrication")
        fab_zip, fab_txt = os.path.join(fab_dir, FAB_ARCHIVE), os.path.join(fab_dir, FAB_NOTES)
        if f"- PCB: {FAB_ARCHIVE}" not in notes:
            raise ValueError(f"the notes do not name {FAB_ARCHIVE}")
        if not os.path.isfile(fab_zip) or not os.path.isfile(fab_txt):
            raise ValueError(f"the notes name {FAB_ARCHIVE} / {FAB_NOTES}, which are not in {fab_dir}")
        with zipfile.ZipFile(fab_zip) as archive, open(fab_txt, "rb") as handle:
            if archive.read(FAB_NOTES) != handle.read():
                raise ValueError(f"{FAB_ARCHIVE} does not carry the current {FAB_NOTES}")
        with open(fab_txt, encoding="ascii") as handle:
            m = re.search(r"PCB SHA-256: ([0-9A-F]{64})", handle.read())
        if not m or m.group(1) != sha256(PCB):
            raise ValueError(f"{FAB_NOTES} describes a different PcbDoc")
    for path in outputs.values():
        if not os.path.isfile(path) or os.path.getsize(path) == 0:
            raise ValueError(f"missing or empty output: {path}")
    # order numbers never go into a release file name or the notes (public repository)
    import fab_notes
    if fab_notes.names_order(notes) or any(fab_notes.names_order(os.path.basename(p)) for p in outputs.values()) \
            or fab_notes.names_order(FAB_ARCHIVE) or fab_notes.names_order(ASSEMBLY_ARCHIVE):
        raise ValueError("an output name or the notes name an order number")


def write_zip(outputs):
    """Fab B: the five release files in one ZIP, fixed timestamps so a rerun gives the same bytes."""
    import zipfile
    path = os.path.join(ASSEMBLY, ASSEMBLY_ARCHIVE)
    stamp = tuple(int(v) for v in RELEASE_DATE.split("-")) + (0, 0, 0)
    with zipfile.ZipFile(path, "w", zipfile.ZIP_DEFLATED) as archive:
        for key in ("bom", "cpl", "notes", "top", "bottom"):
            info = zipfile.ZipInfo(os.path.basename(outputs[key]), date_time=stamp)
            info.compress_type = zipfile.ZIP_DEFLATED
            with open(outputs[key], "rb") as handle:
                archive.writestr(info, handle.read())
    with zipfile.ZipFile(path) as archive:
        if archive.testzip() is not None or len(archive.namelist()) != 5:
            raise ValueError(f"bad assembly ZIP: {path}")
    return path


def main():
    configure()
    # release gate: no component body may sit on another part or its pads; the DRC does not check this
    import release_body_gate
    try:
        release_body_gate.gate(PCB)
    except RuntimeError as exc:
        raise ValueError(str(exc)) from None
    # release gate (2026-12-03): every connector mates out of the board at an edge (or straight up/down) and its
    # card/plug envelope is clear of other parts; the notes take the connector-opening words from this result
    import mating_gate
    try:
        MATING.clear()
        MATING.update(mating_gate.gate(PCB))
    except RuntimeError as exc:
        raise ValueError(str(exc)) from None
    os.makedirs(ASSEMBLY, exist_ok=True)
    board_components, pads = read_board()
    board_refs = set(board_components) - ARTWORK_REFS
    parts = schematic_parts()
    if board_refs != set(parts):
        raise ValueError(
            f"schematic/PCB mismatch: missing PCB={sorted(set(parts) - board_refs)}, "
            f"extra PCB={sorted(board_refs - set(parts))}"
        )
    geometry = component_geometry(board_components, pads)
    check_outline()
    check_footprints(parts, geometry)
    # 2026-12-10 review: the board's own component parameters and comments must be the schematic's (the Rev 3 release
    # went out with X2/X4 text still Rev 2's on the PcbDoc); the same message as tools/fab_notes.py
    import param_sync_gate
    unsynced = param_sync_gate.refusal(PROJECT, PCB)
    if unsynced:
        raise ValueError(unsynced)
    check_x2(parts, geometry)
    check_series_r(parts, geometry)
    if ASSEMBLER == "pcbway":
        check_loose(parts, geometry)     # 2026-11-21: J1 and X2 are bought and shipped loose
    bom_rows = make_bom(parts, geometry)
    check_reflow_limits(bom_rows, geometry)

    outputs = {
        "bom": write_bom(bom_rows, parts, geometry),
        "cpl": write_cpl(parts, geometry),
        "notes": write_notes(parts, geometry, bom_rows),
    }
    outputs["top"], top_refs = write_drawing("Top", parts, geometry)
    outputs["bottom"], bottom_refs = write_drawing("Bottom", parts, geometry)
    drawing_refs = {"Top": top_refs, "Bottom": bottom_refs}
    validate(outputs, parts, geometry, bom_rows, drawing_refs)
    if ASSEMBLER == "pcbway":
        outputs["zip"] = write_zip(outputs)

    fitted = len(fitted_refs(parts))
    counts = assembly_counts(parts, geometry)
    unresolved = sum(not row["LCSC Part #"] for row in bom_rows)
    print("ASSEMBLY_RELEASE PASS")
    if ASSEMBLER == "pcbway":
        written = read_csv(outputs["bom"])
        loose = [r for r in written if r["Type"] == LOOSE_TYPE]
        buy = [r for r in written if r["Type"] != "DNS"]
        print(f"{len(buy)} BOM purchase lines ({len(buy) - len(loose)} placed + {len(loose)} ship-loose: "
              f"{', '.join(r['Designator'] + ' ' + r['Mfg Part #'] + ' x' + r['Qty'] for r in loose)}), "
              f"{len(written) - len(buy)} DNS, {fitted} fitted designators "
              f"({counts['Top']} top / {counts['Bottom']} bottom), {len(read_csv(outputs['cpl']))} CPL rows, "
              "PCBWay buys by MPN")
    else:
        print(
            f"{len(bom_rows)} BOM lines, {fitted} fitted designators "
            f"({counts['Top']} top / {counts['Bottom']} bottom), "
            + f"{unresolved} BOM lines need sourcing resolution"
        )
    for refs, was, mpn, maker in sorted(MANUFACTURER_FIXES, key=lambda t: bom_audit.natkey(t[0])):
        print(f"MANF corrected from the MPN: {refs} {mpn}: schematic '{was}' -> '{maker}'")
    for key in ("bom", "cpl", "notes", "top", "bottom", "zip"):
        if key not in outputs:
            continue
        path = outputs[key]
        print(
            f"{os.path.basename(path)} | {os.path.getsize(path)} bytes | "
            f"SHA256 {sha256(path)}"
        )
    return 0


if __name__ == "__main__":
    sys.exit(main())
