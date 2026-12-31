# -*- coding: utf-8 -*-
raise SystemExit("tools/fab_notes.py belongs to Rev 4 and writes Rev 4's notes. Rev 7's fabrication notes are written by "
                 "tools/package_fabrication_release.py, with the limits of tools/release_constants.py")
"""Write the Zulu A7 Fab B Rev 4 PCBWay FAB NOTES from tools/fab_facts.json (Rev 2 history below; Rev 4 copy 2026-12-11).

    python tools/fab_facts.py      # measure the saved PcbDoc and the exported drill files first
    python tools/fab_notes.py      # -> fabrication/Zulu_A7_Fab_B_Rev_4_PCBWay_FAB_NOTES.txt

Ported from Zulu_A7_no_pmod/Rev_2/tools/fab_notes.py (427960e). Every board-derived number in the note (drill counts,
via-in-pad sites and their stacks, mask reach over through vias, hole sizes, slot centres, USB geometry, trace and
space minimums, outline, copper to the edges) is read from fab_facts.json, whose 'source' must match the PcbDoc on
disk. The prose that is not measured (stack, finish, engineering questions) is the 2026-11-11 Fab B Rev 2 note's and
the no-PMOD note's, edited for this board. What changed against the 2026-11-11 release is measured too: via counts and
via-in-pad sites against tools/fab_facts_rev2_2026-11-11.json (that release's report, kept byte for byte), moved parts
against tools/route/sync_altium/release_2026-11-11_components.json (that release's Components6). The export times of
the Gerbers, drills and DRC are read from the files in Project Outputs.

Fab B rules that the no-PMOD copy did not have (all REFUSE, nothing is written):
  * NO through via may have its land overlapping an SMD pad (user rule, 2026-11-11 Fab B release, restated for the
    sync): fab_facts' through_vias_in_smd_pads must be EMPTY (the no-PMOD board accepted two GND through vias in U2-EP
    and X4-2; on Fab B those ties are laser microvia stacks), and no through-via land may overlap an SMD pad by more
    than 0.5 um (tangent lands are listed, not refused);
  * the outline must be the 69.85 x 25.40 mm rectangle (Rev 4: 68.58 x 25.40 mm) and the silkscreen title
    'ZULU A7 2.2' (Rev 4: 'ZULU A7' on Top, 'REV 2.7' on Bottom) must be on its overlay exactly once;
  * tools/body_heights.json must hold no 'provisional' height (the note says every body is at its datasheet height,
    J1's from DigiKey's parametric data);
  * RELEASE_DATE must be set (2026-11-24 below; None refuses) and the note must not name an order number.
The DRC must be 0 and must have run Component Clearance, as on the no-PMOD board.

SILKSCREEN RE-ISSUE (2026-11-24): the board (md5 d75b482a, was 14a06f6d) changed on the Top Overlay only. The X2
header labels print each pin's signal name in the row next to the pins where the pin number was, and no pin number
('2 CLK', '21 GND', '30 C20' became 'CLK', 'GND', 'C20'); the title moved 1.23 mm down (y 5.00 -> 3.77) into the freed
row; free texts 'U1' (centred under the FPGA, whose own designator is hidden) and 'U4' (right of U4) were added; later the
same day R4's label left the pin-name row (it read as pin 1's name) for a free 'R4' under the R4 array, R4's designator
hidden (board 0fafba3d). The
note gains a THIS ISSUE paragraph saying it supersedes the 2026-11-20 package and that only the GTO changed, the
ORDER AND CAM GATE supersede sentence now names both 2026-11-20 packages, and CHANGES gets a 2026-11-24 silkscreen
line. New refusals: a free Top Overlay text that is or starts with a whole number ('21', '21 GND': a printed X2 pin
number; '1V0' is a name), a missing 'U1', 'U4' or 'R4'
label, or the title away from y 3.77 means the board is not the one that paragraph describes; and any exported Gerber
or drill file other than the GTO whose data differ from the superseded 2026-11-20 package's copy (G04 comments and
the DRR's date/run-time lines ignored; the package is looked for in fabrication/, then in backups/ under its
_silk-swap_superseded name).

X3 SWAP RE-ISSUE (2026-12-03, docs/x3_3m.md): the received HDI boards showed the Hirose DM3D-SF microSD socket placed
with its card opening facing into the board. X3 is now the 3M 2908-05WB-MG push-push socket at (8.90, 12.70) rotation
90 with its card opening at the board edge (as on no-PMOD Rev 4), BTN moved 0.475 mm east, and the SD / LED / button
copper west of x ~26 mm was re-routed (tools/route/x3_3m/final_plan.json). The THIS ISSUE paragraph is measured against
tools/fab_facts_rev2_2026-11-28.json (the 2026-11-28 package's facts, from git) and the 2026-11-28 package; the edge
X3's card opening faces is taken from tools/mating_gate.py, not typed. New refusals: X3 not the 3M part, or the mating
gate not finding X3's opening at a board edge.

X3 REVIEW (2026-12-03): THIS ISSUE is followed by the via-in-pad delta by SITE (pad + via position; the VIA-IN-PAD 'new
pads' sentence compares pad names only, so X3's moved and doubled sites did not show) and the tangent through-via
count. PANEL names the approved hybrid panel again (2 mm routed separators between boards, V-cut rails at the short
ends) and X1's overhang past the north edge, from the mating gate.

PMOD ORDER RE-ISSUE (2026-12-07, docs/pmod_order.md): J1's pads were numbered bottom to top (pin 1 at the bottom of
the inner column), the mirror of the schematic and of the Pmod host standard. The 2X06 footprint was mirrored so pin 1
is the square pad at the TOP of the inner column, 1-6 run down it and 7-12 down the edge column; the twelve hole
positions did not move. The eight Pmod I/O nets were re-routed (tools/route/pmod_order/plan.json). THIS ISSUE is
measured against tools/fab_facts_rev2_2026-12-03.json and the 2026-12-03 package; the re-routed nets come from the
plan. New refusal: J1's pads not in that order (pin n at the inner/edge column and row the note states), or a J1 pad
other than pin 1 square (review, same day).

J1 PIN-1 DOT (2026-12-07, same issue, owner's yes after the review): a 0.40 mm top-silkscreen dot owned by J1 at
(63.40, 19.05), west of pin 1 and outside the socket body (tools/FabBJ1Dot.pas). Exports now compare SEMANTICALLY
(tools/cam_semantic_diff.py), since the re-export renumbered D-codes in unchanged layers; the GTO delta must be that
one dot beside J1 pin 1, and the note takes its position and size from the GTO.

FAB B REV 4 (2026-12-11, docs/rev4_layout.md; ported from Rev_3/tools/fab_notes.py of 2026-12-10, the Rev 3 release
tool): a new revision of the Fab B Rev 2 board as released on 2026-12-07 (md5 e7c1957d), in two layout steps:
  * JTAG step (tools/route/rev4/jtag/APPLY.md): the DNS headers JP3 / JP4 moved from the east end into a row above X3
    (the no-PMOD arrangement), with a 1.30 mm Bottom land (local pad stack); C11, C12, C13, R34 and R35 re-packed
    beside them; the designators of X3, JP3, JP4 and R34 hidden; copper 62 tracks + 9 vias out, 104 tracks + 20 vias in.
  * J1 step (tools/route/rev4/j1/APPLY.md): J1 1.27 mm west, R26 / R29 / R32 / R90 / R93 re-packed, the board cut from
    69.85 x 25.40 mm (2.75 x 1.00 in) to 68.58 x 25.40 mm (2.70 x 1.00 in), the L2 / L5 planes pulled back to x 68.33,
    the top title 'ZULU A7 2.2' re-lettered 'ZULU A7' at (40.30, 3.77), 'REV 2.7' added on the bottom silkscreen
    (mirrored, anchor (49.00, 15.125)), J1's pin-1 dot moved with it to (62.13, 19.05); copper 78 tracks + 23 vias
    out, 70 tracks + 8 vias in.
The note is a FIRST issue: nothing of Rev 4 is superseded. Every change is measured against the Rev 2 2026-12-07
release: its fab_facts.json (tools/fab_facts_rev2_2026-12-07.json, byte for byte), its parts, pads, free texts and
shown designators (tools/route/rev4/release/release_rev2_2026-12-07_components.json, written by snapshot_rev2.py from
the released PcbDoc kept as backups/zulu_a7_fab_b.PcbDoc.pre-jtag), its copper (read from that same PcbDoc, md5
checked) and its fabrication package (semantic compare). Ported from Rev 3 (general mechanisms only): the parameter
sync gate, the composed copper delta held to a direct diff of the Rev 2 release copper and the PcbDoc's own copper,
the sliver model held to the PcbDoc's copper and its webs to the 0.10 mm rule, the LDP compare without its PCB-path
header, the free-text delta by (layer, text, position). Rev 3's X1 / X2 / X4 / LD6 / 1:1-mask parts are not here:
Rev 4 keeps the Rev 2 X1, X2, X4 and LD6 and has no 1:1 openings. Refusals: exactly the 13 moved parts (7 JTAG-step,
6 J1-step), no part added or removed, every pad of an unmoved part where the Rev 2 release had it, every moved pad on
its Rev 2 net, J1's pads in the Pmod host order 1.27 mm west of Rev 2's, JP3 / JP4 Bottom lands as the JTAG step made
them, the 68.58 x 25.40 mm outline, both titles exactly once on their layers, exactly X3 / JP3 / JP4 / R34 no longer
printing a designator, J1's pin-1 dot in the GTO at its new place only, the mask / drill rules and USB geometry equal
to Rev 2's, and the changed exports equal to EXPECTED_CHANGED (all but GTP, the X1 slot file and the LDP).

PARAMETER SYNC GATE (2026-12-10, review of the Rev 3 release; ported to Rev 4 2026-12-11): main() refuses, before
anything is written, while tools/param_sync_gate.py finds any component parameter or comment of the PcbDoc that
differs from the schematic (fix: Design > Update PCB Document, parameters only). Rev 4 changed no parameter; the gate
passes on the Rev 4 board as on the Rev 2 release board.

REVIEW RE-ISSUE (2026-12-11, same day, before any order): the mask paragraph now states that the JP3 / JP4 Bottom
openings shrank with the 1.30 mm Bottom land (measured on this GTS / GBS and the Rev 2 package's: one opening per pad
centre in the land's shape, Top as on Rev 2, the same expansion on both sides of both boards, else refuse), and the
east-edge copper is quoted per layer group (Top/Bottom nearest, L3/L4 farther; refuses if Top/Bottom stops being the
nearest) in CHANGES and PANEL instead of one 'Top/L3/L4/Bottom' figure that was only the group minimum.

INDEPENDENT REVIEW RE-ISSUE (2026-12-11, same day, workflow wf_f5461d16-e1a, owner's decisions; docs/rev4_layout.md
"Independent review (2026-12-11)"):
  * fab-1: ENGINEERING QUESTION 6 asks PCBWay to accept the JP3 / JP4 0.142 mm Bottom ring as drawn and NOT to enlarge
    the Bottom land or its opening. Everything it states is measured here, else refuse: the ring, the lands per layer
    and their shapes (pin 1 square), the Bottom opening, that no JP pin has a Bottom track (a Bottom breakout opens
    nothing), and (jp_bottom_neighbours(), on this GBS / GBL) the Bottom mask webs and copper gaps to the pads of other
    nets beside them, with the webs left by a pad-up to a PADUP_RING ring; the question names the pairs that pad-up
    would take below the mask-sliver rule and refuses if there are none (its reason would be gone).
  * fab-2: PANEL lets CAM pull the L2 / L5 plane edges back to 0.40-0.50 mm along the two V-scored short edges only.
    plane_short_edges() measures on this G1 / G4 that only the plane polygon lies within EDGE_ZONE of those edges
    (clearance voids reaching into the zone are named with the plane strip left outside them) and refuses otherwise.
  * netlist-6: the Rev 2 release board is read from Rev_2/Imported zulu_a7.PrjPcb (tracked on master) first, then from
    backups/ (not in git), each md5-checked (rev2_board()).

RECHECK NITS (2026-12-11, same day, third issue; docs/rev4_layout.md "Recheck nits (2026-12-11)"):
  * N1: PANEL computes, from the measured plane strips beside the clearance voids at the short edges, the strip left
    by a pull-back to PULLBACK_MIN and to EDGE_ZONE, and asks CAM to remove any plane sliver narrower than SLIVER_MIN
    that a pull-back leaves there.
  * N2: ENGINEERING QUESTION 6 adds the ring PCBWay's CAM computes on its drill size (finished hole + DRILL_ALLOWANCE)
    on the JP Bottom land, computed from JP_HOLE / JP_BOTTOM_LAND, and says that it is accepted too; the "do NOT
    enlarge" instruction is unchanged.
  * N6: the JP land comment says square on pin 1, round on pins 2-3; "tracked on master" above.
"""
import collections
import datetime
import hashlib
import json
import math
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, HERE)
import sync_altium_read as R  # noqa: E402

OUT = os.path.join(ROOT, 'Imported zulu_a7.PrjPcb', 'Project Outputs for zulu_a7_fab_b')
PCB = os.path.join(ROOT, 'Imported zulu_a7.PrjPcb', 'zulu_a7_fab_b.PcbDoc')
NOTE = os.path.join(ROOT, 'fabrication', 'Zulu_A7_Fab_B_Rev_4_PCBWay_FAB_NOTES.txt')
DRC = os.path.join(OUT, 'Design Rule Check - zulu_a7_fab_b.drc')
# Fab B Rev 4 is measured against the Fab B Rev 2 release of 2026-12-07 (board md5 e7c1957d): that release's
# fab_facts.json (copied byte for byte from Rev_4/tools/fab_facts.json before the Rev 4 regeneration, md5 b0595a87, =
# Rev_2/tools/fab_facts.json), its parts / pads / free silkscreen texts / shown designators (read from the released
# PcbDoc, Rev_4/backups/zulu_a7_fab_b.PcbDoc.pre-jtag), its copper (the same board, md5 e7c1957d, read from
# REV2_BOARDS below) and its package.
PREV_FACTS = os.path.join(HERE, 'fab_facts_rev2_2026-12-07.json')
PREV_COMPONENTS = os.path.join(HERE, 'route', 'rev4', 'release', 'release_rev2_2026-12-07_components.json')
PREV_RELEASE = 'Fab B Rev 2 2026-12-07'      # in the prose: "the Fab B Rev 2 2026-12-07 release"
PREV_DATE = '2026-12-07'
# the released Rev 2 PcbDoc, tried in this order (2026-12-11 review, netlist-6: the Rev_2 copy is in git, backups/ is
# not); rev2_board() takes the first whose md5 is REV2_MD5
REV2_BOARDS = [os.path.normpath(os.path.join(ROOT, '..', 'Rev_1_1', 'Imported zulu_a7.PrjPcb', 'zulu_a7_fab_b.PcbDoc')),
               os.path.join(ROOT, 'backups', 'zulu_a7_fab_b.PcbDoc.pre-jtag')]
REV2_MD5 = 'e7c1957dae58028baa9ffde699cb468b'
# the two copper plans applied on 2026-12-11, in this order (the J1 plan on the JTAG plan's result); the note composes
# them and main() requires the result to equal a direct diff of the Rev 2 board's copper and the PcbDoc's own copper
COPPER_PLANS = [('JTAG step', os.path.join(HERE, 'route', 'rev4', 'jtag', 'final', 'final_plan.json'),
                 '136bf03725683c330466db0c77f0d661'),
                ('J1 step', os.path.join(HERE, 'route', 'rev4', 'j1', 'final', 'final_plan.json'),
                 '3fb3ee95753735cbcd2aa928facd1db4')]
# the saved board's copper model (tools/route_model.py, extracted after the J1 step and checked MATCH by compare_saved
# against tools/route/rev4/j1/final/final_plan.json), for the Gerber-calibrated mask-web measurement of the Rev 4
# harness copy of sliver.py; main() refuses it unless it carries the PcbDoc's copper and pads
SLIVER_MODEL = os.path.join(HERE, 'route', 'rev4', 'j1', 'final', 'model_saved_j1.json')
SLIVER_DIR = os.path.join(HERE, 'route', 'rev4', 'jtag', 'harness')
HEIGHTS = os.path.join(HERE, 'body_heights.json')
BASE = 'zulu_a7_fab_b'
RELEASE_NAME = 'Zulu A7 Fab B Rev 4'
# the release day, YYYY-MM-DD, the same in tools/fab_notes.py, tools/package_fabrication_release.py
# and tools/generate_jlcpcb_assembly.py. None makes every release tool refuse.
RELEASE_DATE = '2026-12-11'
# Rev 4 silkscreen (owner's choice, as on Rev 3: no revision number on top): the top title and the bottom revision
TITLE = 'ZULU A7'
TITLE_XY = (40.30, 3.77)
OLD_TITLE, OLD_TITLE_XY = 'ZULU A7 2.2', (37.70, 3.77)
BOTTOM_TITLE = 'REV 2.7'
BOTTOM_TITLE_XY = (49.00, 15.125)
SILK_LABELS = ('U1', 'U4', 'R4', 'CHRG', 'LD0', 'LD6')   # the LED labels since the 2026-11-28 LED port
# the designators the Rev 2 release printed and Rev 4 no longer prints (the JTAG step hid them, as on no-PMOD)
DESIGNATORS_HIDDEN = ['JP3', 'JP4', 'R34', 'X3']
# the Fab B Rev 2 2026-12-07 fabrication package, to measure which exports changed (Rev 4 supersedes nothing: it is a
# different board; the copy in Rev_4/backups was moved there when Rev 4 was started)
SUPERSEDED_PACKAGE = PREV_RELEASE
SUPERSEDED_ZIPS = [os.path.normpath(os.path.join(ROOT, '..', 'Rev_1_1', 'fabrication',
                                                 'Zulu_A7_Fab_B_Rev_2_PCBWay_Fabrication_%s.zip' % PREV_DATE)),
                   os.path.join(ROOT, 'backups', 'rev2_release_%s' % PREV_DATE,
                                'Zulu_A7_Fab_B_Rev_2_PCBWay_Fabrication_%s.zip' % PREV_DATE)]
# the exports whose DATA differ from the Rev 2 2026-12-07 package (changed_since_superseded: Gerbers and drills
# compared semantically, the DRR without its date / run-time lines, the LDP without its PCB-path header), measured
# 2026-12-11: everything but the top paste (no Top SMD part moved), the X1 slot file (X1 did not move) and the
# drill-pair map. The GM changed: the outline is 1.27 mm shorter.
EXPECTED_CHANGED = sorted(['zulu_a7_fab_b.GTL', 'zulu_a7_fab_b.G1', 'zulu_a7_fab_b.G2', 'zulu_a7_fab_b.G3',
                           'zulu_a7_fab_b.G4', 'zulu_a7_fab_b.GBL', 'zulu_a7_fab_b.GTS', 'zulu_a7_fab_b.GBS',
                           'zulu_a7_fab_b.GTO', 'zulu_a7_fab_b.GBO', 'zulu_a7_fab_b.GBP', 'zulu_a7_fab_b.GM',
                           'zulu_a7_fab_b-RoundHoles.TXT', 'zulu_a7_fab_b-RoundHoles.TX3',
                           'zulu_a7_fab_b-RoundHoles.TX6', 'zulu_a7_fab_b-RoundHoles.TX7',
                           'zulu_a7_fab_b-RoundHoles.TX9', 'zulu_a7_fab_b-RoundHoles.TX10', 'zulu_a7_fab_b.DRR'])
UNCHANGED_WHAT = {'.GTP': 'the top paste', '-SlotHoles.TXT': 'the X1 slots', '.LDP': 'the drill-pair map'}
# the parts Rev 4 placed differently from the Rev 2 release, and nothing else (no part added or removed)
JTAG_MOVED = ['C11', 'C12', 'C13', 'JP3', 'JP4', 'R34', 'R35']
J1_MOVED = ['J1', 'R26', 'R29', 'R32', 'R90', 'R93']
REV4_MOVED = JTAG_MOVED + J1_MOVED
J1_SHIFT = -1.27                       # J1 moved exactly 1.27 mm west (x), same y, same rotation and pin order
X3_PATTERN = '3M-2908-05WB-MG'
# the 2026-12-07 Pmod order (docs/pmod_order.md), moved 1.27 mm west on Rev 4: J1 pin n sits in the inner column
# (x 63.86, nearer the board centre) for n = 1-6 and in the edge column (x 66.40) for n = 7-12, row
# y = 19.05 - 2.54 * ((n - 1) % 6): pin 1 top inner
J1_INNER_X, J1_EDGE_X, J1_TOP_Y, J1_PITCH = 63.86, 66.40, 19.05, 2.54
J1_NETS = {'5': 'GND', '11': 'GND', '6': 'VCC3V3', '12': 'VCC3V3'}   # the rest are PMOD-<n>
# J1's pin-1 dot (a J1-owned Top Overlay full circle, r 0.10 / w 0.20 = a 0.40 mm dot): Rev 2 (63.40, 19.05), Rev 4
# (62.13, 19.05), both 1.73 mm west of pin 1's centre
J1_DOT, J1_DOT_REV2 = (62.13, 19.05), (63.40, 19.05)
# JP3 / JP4 (DNS 1x3, 1.016 mm plated holes): the JTAG step gave them no-PMOD's local pad stack, a 1.30 mm Bottom
# land, square on pin 1 and round on pins 2-3 (Top and inner layers as on Rev 2)
JP_HOLE, JP_BOTTOM_LAND = 1.016, 1.30
# 2026-12-11 recheck (N2): PCBWay's CAM sizes the drill of a plated hole at the finished size plus this allowance
# (min, max mm) and computes the annular ring on that drill; EQ 6 quotes the ring it will see on the JP Bottom land
DRILL_ALLOWANCE = (0.10, 0.15)
# 2026-12-11 review (fab-1): the CAM pad-up ENGINEERING QUESTION 6 warns against, a Bottom land with an 8 mil
# (0.2032 mm) ring on the 1.016 mm hole (1.42 mm), with the same mask expansion
PADUP_RING = 0.2032
JP_EQ = 6          # its number in ENGINEERING QUESTIONS (main() refuses if the list puts it elsewhere)
# 2026-12-11 review (fab-2): the zone along the V-scored short edges in which PANEL lets CAM pull the planes back
EDGE_ZONE = 0.50
# 2026-12-11 recheck (N1): the pull-back PANEL permits is PULLBACK_MIN to EDGE_ZONE from the short edges; a plane strip
# left beside a clearance void narrower than SLIVER_MIN is to be removed by CAM
PULLBACK_MIN = 0.40
SLIVER_MIN = 0.10
BOARD_W, BOARD_H = 68.58, 25.40
PREV_BOARD_W = 69.85
SPAN_SHORT = {'Top-L2-GND': 'T-2', 'L2-GND-L3-SIG': '2-3', 'L3-SIG-L4-SIG': '3-4b', 'L4-SIG-L5-VCC3V3': '4-5',
              'L5-VCC3V3-Bottom': '5-B', 'Top-Bottom': 'thru'}
SPAN_ORDER = list(SPAN_SHORT)
VIA_NAME = {'Top-L2-GND': 'Top-L2 uvia', 'L5-VCC3V3-Bottom': 'L5-Bot uvia', 'Top-Bottom': 'thru via'}
# Fab B accepts NO through via in an SMD pad (the no-PMOD board accepted U2-EP and X4-2)
ACCEPTED_THROUGH_IN_PAD = set()
# the footprints the no-PMOD sync puts on this board (R119-R134 are R0201); the note's prose assumes them
SYNCED_PATTERNS = {'U2': 'FT2232HQ-QFN64', 'X4': 'JST-S2B-PH-SM4-TB', 'U10': 'MSOP-8_3X3_P0.65', 'J1': '2X06',
                   'X3': X3_PATTERN}
# order numbers never go into the note (public repository): SHA-256 of each order number, matched against every
# substring that looks like one (W + 7 digits + 4 to 6 letters/digits, every length tried, so trailing characters
# cannot hide it); the number itself stays out of this file
ORDER_SHA256 = {"4b77802bdde723a747a12d3526f308f0a84011df15acdd400fb8eeb3018f1674"}
ORDER_HEAD = re.compile(r"W\d{7}", re.I)


def names_order(data):
    if isinstance(data, bytes):
        data = data.decode('latin-1', 'replace')
    up = data.upper()
    for m in ORDER_HEAD.finditer(up):
        for n in range(4, 7):
            tail = up[m.end():m.end() + n]
            if len(tail) == n and tail.isalnum() and \
                    hashlib.sha256((m.group(0) + tail).encode('ascii', 'replace')).hexdigest() in ORDER_SHA256:
                return True
    return False


def release_date():
    """RELEASE_DATE, or SystemExit while it is still the TODO."""
    if not (isinstance(RELEASE_DATE, str) and re.fullmatch(r'\d{4}-\d{2}-\d{2}', RELEASE_DATE)):
        raise SystemExit('TODO: set RELEASE_DATE (YYYY-MM-DD) in tools/fab_notes.py, tools/package_fabrication_release.py '
                         'and tools/generate_jlcpcb_assembly.py before a release')
    return RELEASE_DATE


def through_in_pad_problem(facts):
    """None when fab_facts lists exactly the accepted through vias in SMD pads (none on Fab B), else a message."""
    got = {(e['pad'], round(e['via_x'], 3), round(e['via_y'], 3)) for e in facts['through_vias_in_smd_pads']}
    if got != ACCEPTED_THROUGH_IN_PAD:
        return 'through vias in SMD pads %s; Fab B accepts none (use laser microvia stacks)' % sorted(got)
    return None


def provisional_heights():
    return sorted(json.load(open(HEIGHTS)).get('provisional', {}))


def mtime(path):
    return datetime.datetime.fromtimestamp(os.path.getmtime(path)).strftime('%Y-%m-%d %H:%M:%S')


def wrap(text, width=76):
    out, line = [], ''
    for word in text.split():
        if line and len(line) + 1 + len(word) > width:
            out.append(line)
            line = word
        else:
            line = word if not line else line + ' ' + word
    if line:
        out.append(line)
    return out


def natkey(ref):
    return (re.sub(r'\d+', '', ref), int(re.sub(r'\D', '', ref) or 0))


def padkey(name):
    """'J1-7' before 'J1-10': natkey of the designator, then the pad number (or its name)."""
    ref, _, pad = name.partition('-')
    return natkey(ref) + ((0, int(pad), '') if pad.isdigit() else (1, 0, pad))


def md5_of(path):
    return hashlib.md5(open(path, 'rb').read()).hexdigest()


def changed_since_superseded():
    """(changed, gto, masks) -- the exported Gerber/drill files whose DATA differ from the superseded package's copies,
    the top-silkscreen delta (removed ops, added ops) and the superseded package's solder-mask ops ({'.GTS': ops,
    '.GBS': ops}, for the JP3 / JP4 mask-opening sentence). Gerbers and drill files compare semantically
    (tools/cam_semantic_diff.py: apertures by shape, drill hits by size and XY), because Altium renumbers D-codes and
    re-orders drill paths between exports (2026-12-07: a text compare flagged the unchanged GBO, GTP and GBP); other
    files compare as text without Gerber G04 comments, the DRR's date and run-time lines and the LDP's PCB-path
    header."""
    import cam_semantic_diff as CSD
    import io
    import subprocess
    import zipfile
    path = next((p for p in SUPERSEDED_ZIPS if os.path.isfile(p)), None)
    if path is None:
        # backups/ is not in git: on a clean checkout the superseded ZIP is only in history (2026-11-24 review).
        # The newest commit naming it may be the one that deleted it, so walk back to a commit that has a copy.
        rel = os.path.relpath(SUPERSEDED_ZIPS[0], ROOT).replace(os.sep, '/')
        try:
            shas = subprocess.run(['git', '-C', ROOT, 'log', '--all', '--format=%H', '--', rel],
                                  capture_output=True, text=True, check=True).stdout.split()
        except (OSError, subprocess.CalledProcessError):
            shas = []
        for sha in shas:
            got = subprocess.run(['git', '-C', ROOT, 'show', '%s:./%s' % (sha, rel)], capture_output=True)
            if got.returncode == 0:
                path = io.BytesIO(got.stdout)
                break
    if path is None:
        raise SystemExit('the superseded %s fabrication package is in neither fabrication/, backups/ nor git '
                         'history: the CHANGES section cannot be checked' % SUPERSEDED_PACKAGE)

    def data(name, raw):
        lines = raw.decode('latin-1').splitlines()
        if name.endswith('.DRR'):
            lines = [x for x in lines if not x.startswith(('NCDrill File Report For:', 'Total Processing Time'))]
        if name.endswith('.LDP'):   # its first line names the PcbDoc's folder (Rev_2 / Rev_4), not drill data
            lines = [x for x in lines if not x.startswith('Layer Pairs Export File for PCB:')]
        return [x for x in lines if not x.startswith('G04 ')]
    changed, gto, masks = [], None, {}
    with zipfile.ZipFile(path) as archive:
        for name in archive.namelist():
            if name.endswith('_FAB_NOTES.txt'):
                continue
            current = os.path.join(OUT, name)
            if not os.path.isfile(current):
                changed.append(name)
                continue
            old, new = archive.read(name), open(current, 'rb').read()
            if CSD.kind(name):
                a, b = CSD.ops(name, old), CSD.ops(name, new)
                if name.endswith('.GTO'):
                    gto = (a - b, b - a)
                if name.endswith(('.GTS', '.GBS')):
                    masks[name[-4:]] = a
                if a != b:
                    changed.append(name)
            elif data(name, old) != data(name, new):
                changed.append(name)
    return changed, gto, masks


def mask_openings(ops, pads):
    """The solder-mask flash at each pad centre (1 um): [(ref, pad, shape, size)] -- exactly one square (R) or round
    (C) flash per pad, else None for that pad."""
    out = []
    for p in pads:
        hit = [o[2] for o in ops if o[0] == 'flash' and o[1] == 'D' and abs(o[3] - p['x']) < 0.001
               and abs(o[4] - p['y']) < 0.001]
        size = None
        if len(hit) == 1 and hit[0][0] in ('C', 'R') and hit[0][2] is None:
            dims = [float(v) for v in hit[0][1].split('X')]
            if len(set(dims)) == 1:
                size = (hit[0][0], dims[0])
        out.append((p['ref'], p['pad'], size))
    return out


def copper_track_key(t):
    """A track as (net, layer, width, ends sorted), rounded to 0.1 um: plans and route_model extracts agree on it."""
    a, b = (round(t['x1'], 4), round(t['y1'], 4)), (round(t['x2'], 4), round(t['y2'], 4))
    return (t['net'], t['layer'], round(t['w'], 4)) + tuple(sorted([a, b]))


def copper_via_key(v):
    """A via as (net, x, y, land, hole, first layer, last layer): plan removals and route_model extracts list the
    whole span (a through via names all six layers), plan additions only 'from' / 'to', so the span is cut to its two
    ends."""
    ends = (v['span'][0], v['span'][-1]) if 'span' in v else (v['from'], v['to'])
    return (v['net'], round(v['x'], 4), round(v['y'], 4), round(v['size'], 4), round(v['hole'], 4)) + tuple(ends)


def board_copper(path, board=None):
    """The PcbDoc's free tracks and vias (tools/fab_facts.read_board) in route_model's naming, for the copper checks."""
    import fab_facts
    names = {'Top': 'Top Layer', 'Bottom': 'Bottom Layer'}
    b = board or fab_facts.read_board(path)
    if any(t['poly'] not in (-1, 65535) for t in b['tracks']):
        raise SystemExit('the PcbDoc has polygon-owned tracks; board_copper() compares free tracks only')
    return {'tracks': [dict(net=t['net'] or '', layer=names.get(t['layer'], t['layer']), w=t['width'], x1=t['x1'],
                            y1=t['y1'], x2=t['x2'], y2=t['y2']) for t in b['tracks']],
            'vias': [dict(net=v['net'] or '', x=v['x'], y=v['y'], size=v['size'], hole=v['hole'],
                          span=[names.get(v['span'][0], v['span'][0]), names.get(v['span'][-1], v['span'][-1])])
                     for v in b['vias']]}


def composed_copper_delta():
    """The copper change against the Rev 2 release: COPPER_PLANS applied in order, each on the result of the ones
    before (Rev 3's rev3_copper_delta(), generalised). A later removal of an earlier addition cancels it, and so does a
    later addition of an earlier removal (copper put back); any other removal was Rev 2 copper. Each plan file must
    have its recorded md5. Returns (removed tracks, added tracks, removed vias, added vias, nets, per-plan counts)."""
    tk, vk = copper_track_key, copper_via_key
    rem_t, add_t, rem_v, add_v, counts = [], [], [], [], []
    for name, path, want in COPPER_PLANS:
        if md5_of(path) != want:
            raise SystemExit('%s is md5 %s, not the applied %s plan %s' % (path, md5_of(path), name, want))
        plan = json.load(open(path))
        if plan.get('moves'):
            raise SystemExit('the %s copper plan carries part moves; the composition is copper only' % name)
        counts.append((name, len(plan['remove']), len(plan['remove_vias']), len(plan['tracks']), len(plan['vias'])))
        for gone, came, rem, add, key in ((plan['remove'], plan['tracks'], rem_t, add_t, tk),
                                          (plan['remove_vias'], plan['vias'], rem_v, add_v, vk)):
            for o in gone:
                k = key(o)
                if k in add:
                    add.remove(k)
                else:
                    rem.append(k)
            for o in came:
                k = key(o)
                if k in rem:
                    rem.remove(k)
                else:
                    add.append(k)
    if set(rem_t) & set(add_t) or set(rem_v) & set(add_v):
        raise SystemExit('the composed Rev 4 copper delta removes and adds the same object')
    nets = sorted({k[0] for k in rem_t + add_t + rem_v + add_v}, key=natkey)
    return rem_t, add_t, rem_v, add_v, nets, counts


def direct_copper_delta(before, after):
    """(removed tracks, added tracks, removed vias, added vias) between two copper sets (route_model extract paths or
    board_copper() dicts), as multisets."""
    a, b = [json.load(open(x)) if isinstance(x, str) else x for x in (before, after)]
    ta = collections.Counter(copper_track_key(t) for t in a['tracks'])
    tb = collections.Counter(copper_track_key(t) for t in b['tracks'])
    va = collections.Counter(copper_via_key(v) for v in a['vias'])
    vb = collections.Counter(copper_via_key(v) for v in b['vias'])
    return ta - tb, tb - ta, va - vb, vb - va


def relocated_parts(B):
    """Parts of the Rev 2 2026-12-07 release whose footprint, side, centre or rotation differs now, parts added and
    parts removed."""
    prev = json.load(open(PREV_COMPONENTS))['parts']
    now = {c['ref']: [c['pattern'], c['side'], round(c['rot'], 6), c['x'], c['y']] for c in B['comps']}
    moved = sorted((r for r in set(prev) & set(now)
                    if prev[r][:2] != now[r][:2] or abs(prev[r][2] - now[r][2]) > 0.001
                    or abs(prev[r][3] - now[r][3]) > 0.001 or abs(prev[r][4] - now[r][4]) > 0.001), key=natkey)
    return ([(r, prev[r], now[r]) for r in moved], sorted(set(now) - set(prev), key=natkey),
            sorted(set(prev) - set(now), key=natkey))


def gto_dots(ops, centre):
    """The GTO full circles (G03 draws that start and end at one point) centred within 1 um of centre:
    [(radius, stroke width)]."""
    out = []
    for o in ops:
        if o[0] == 'draw' and o[3] == 'G03' and o[4][0] == o[4][1] and o[5]:
            cx, cy = o[4][0][0] + o[5][0], o[4][0][1] + o[5][1]
            if abs(cx - centre[0]) < 0.001 and abs(cy - centre[1]) < 0.001:
                out.append((round((o[5][0] ** 2 + o[5][1] ** 2) ** 0.5, 4), float(o[2][1])))
    return out


def rev2_board():
    """The released Rev 2 PcbDoc: the first of REV2_BOARDS whose md5 is REV2_MD5 (2026-12-11 review, netlist-6)."""
    for path in REV2_BOARDS:
        if os.path.isfile(path) and md5_of(path) == REV2_MD5:
            return path
    raise SystemExit('none of %s is the Rev 2 release board (md5 %s)' % (REV2_BOARDS, REV2_MD5))


def flash_shape(op, grow=0.0):
    """A Gerber flash of a plain circle / rectangle aperture as ('C', x, y, r) or ('R', x, y, half w, half h), grown by
    grow per side; anything else refuses."""
    kind, size, extra = op[2]
    if kind not in ('C', 'R') or extra is not None or (kind == 'C' and 'X' in size):
        raise SystemExit('flash %s at (%.4f, %.4f) is not a plain circle or rectangle' % (op[2], op[3], op[4]))
    d = [float(v) for v in size.split('X')]
    if kind == 'C':
        return ('C', op[3], op[4], d[0] / 2 + grow)
    return ('R', op[3], op[4], d[0] / 2 + grow, d[1] / 2 + grow)


def shape_gap(s, t):
    """Edge-to-edge distance of two flash_shape()s (circles / axis-aligned rectangles); <= 0 when they touch."""
    if s[0] == 'R' and t[0] == 'C':
        s, t = t, s
    if s[0] == 'C' and t[0] == 'C':
        return math.hypot(s[1] - t[1], s[2] - t[2]) - s[3] - t[3]
    if s[0] == 'C':
        return math.hypot(max(0.0, abs(s[1] - t[1]) - t[3]), max(0.0, abs(s[2] - t[2]) - t[4])) - s[3]
    return math.hypot(max(0.0, abs(s[1] - t[1]) - s[3] - t[3]), max(0.0, abs(s[2] - t[2]) - s[4] - t[4]))


def jp_bottom_neighbours(B, jp, rule):
    """2026-12-11 review (fab-1), measured on this release's GBS and GBL: for each JP3 / JP4 pad, every other Bottom
    mask opening within 3 mm (each must be a pad's, identified by its centre), the mask web to it, the copper gap
    between the two lands and the web left if the JP Bottom land were enlarged to a PADUP_RING ring with the same
    expansion. Returns (pairs, smallest web, pad-up land): pairs = the different-net neighbours that pad-up would take
    below `rule`, as (jp ref-pad, jp net, ref-pad, net, web, copper gap, web after the pad-up), in pad order."""
    import cam_semantic_diff as CSD
    grow = (JP_HOLE + 2 * PADUP_RING - JP_BOTTOM_LAND) / 2
    layers = {e: CSD.gerber_ops(os.path.join(OUT, BASE + '.' + e)) for e in ('GBS', 'GBL', 'GBP')}
    near = lambda x, y: any(abs(x - p['x']) <= 3 and abs(y - p['y']) <= 3 for p in jp)  # noqa: E731
    for o in layers['GBS']:
        pts = [o[3:5]] if o[0] == 'flash' else list(o[4]) if o[0] == 'draw' else [q[:2] for q in o[2]]
        if o[0] != 'flash' and any(near(*q) for q in pts):
            raise SystemExit('the GBS has a %s near JP3 / JP4; jp_bottom_neighbours() measures flashed openings only'
                             % o[0])
    bottom = [p for p in B['pads'] if p['layer'] in ('Bottom', 'MultiLayer') or p.get('hole', 0) > 0]

    def at(ops, x, y):
        hit = [o for o in ops if o[0] == 'flash' and o[1] == 'D' and abs(o[3] - x) < 0.001 and abs(o[4] - y) < 0.001]
        if len(hit) != 1:
            raise SystemExit('%d flashes at (%.4f, %.4f), expected one' % (len(hit), x, y))
        return hit[0]
    pairs, smallest = [], None
    for p in sorted(jp, key=lambda p: (p['ref'], p['pad'])):
        mine = at(layers['GBS'], p['x'], p['y'])
        land = at(layers['GBL'], p['x'], p['y'])
        for o in layers['GBS']:
            if o is mine or o[0] != 'flash' or abs(o[3] - p['x']) > 3 or abs(o[4] - p['y']) > 3:
                continue
            web = shape_gap(flash_shape(mine), flash_shape(o))
            owner = [q for q in bottom if abs(q['x'] - o[3]) < 0.005 and abs(q['y'] - o[4]) < 0.005]
            if len(owner) != 1:
                raise SystemExit('Bottom mask opening at (%.4f, %.4f) beside %s-%s belongs to %d pads'
                                 % (o[3], o[4], p['ref'], p['pad'], len(owner)))
            q = owner[0]
            smallest = web if smallest is None else min(smallest, web)
            after = shape_gap(flash_shape(mine, grow), flash_shape(o))
            if q['net'] != p['net'] and after < rule - 1e-5:
                at(layers['GBP'], q['x'], q['y'])       # the note calls these pads pasted: one paste flash each
                cu = shape_gap(flash_shape(land), flash_shape(at(layers['GBL'], q['x'], q['y'])))
                pairs.append(('%s-%s' % (p['ref'], p['pad']), p['net'], '%s-%s' % (q['ref'], q['pad']), q['net'],
                              web, cu, after))
    return pairs, smallest, JP_BOTTOM_LAND + 2 * grow


def plane_short_edges(B):
    """2026-12-11 review (fab-2), measured on this release's G1 (L2) and G4 (L5): what lies within EDGE_ZONE of the two
    short (V-scored) edges x = 0 and x = BOARD_W. Refuses unless, on each layer, the only dark region is the plane
    polygon and no dark flash or draw comes within EDGE_ZONE of a short edge. Returns (plane margin to the short
    edges, {edge: (nearest other copper, [pads there])}, [(pad, edge, strip of plane left outside its clearance void)]
    for the voids that reach into the zone)."""
    import cam_semantic_diff as CSD

    def box(o):
        if o[0] == 'flash':
            d = [float(v) for v in o[2][1].split('X')] if o[2][0] in ('C', 'R', 'O') and o[2][2] is None else None
            if not d:
                raise SystemExit('plane_short_edges: flash %s is not a plain circle, rectangle or obround' % (o[2],))
            hx, hy = d[0] / 2, d[-1] / 2
            return (o[3] - hx, o[4] - hy, o[3] + hx, o[4] + hy)
        if o[0] == 'draw':
            if o[2][0] != 'C' or o[3] != 'G01':
                raise SystemExit('plane_short_edges: draw %s %s is not a round-aperture line' % (o[2], o[3]))
            w = float(o[2][1]) / 2
            return (min(o[4][0][0], o[4][1][0]) - w, min(o[4][0][1], o[4][1][1]) - w,
                    max(o[4][0][0], o[4][1][0]) + w, max(o[4][0][1], o[4][1][1]) + w)
        pts = [q[:2] for q in o[2]]
        if any(len(q) > 2 for q in o[2][1:]):
            raise SystemExit('plane_short_edges: a region with arcs is not modelled')
        return (min(q[0] for q in pts), min(q[1] for q in pts), max(q[0] for q in pts), max(q[1] for q in pts))

    def pads_at(x, y):
        return sorted('%s-%s' % (p['ref'], p['pad']) for p in B['pads'] if abs(p['x'] - x) < 0.01
                      and abs(p['y'] - y) < 0.01)
    margins, nearest, voids = set(), {}, {}
    for ext in ('G1', 'G4'):
        ops = CSD.gerber_ops(os.path.join(OUT, BASE + '.' + ext))
        planes = [box(o) for o in ops if o[0] == 'region' and o[1] == 'D']
        planes = [b for b in planes if b[2] - b[0] > 1e-6 and b[3] - b[1] > 1e-6]   # the parser's closing point
        if len(planes) != 1:
            raise SystemExit('%s has %d dark regions; plane_short_edges() expects the plane polygon only'
                             % (ext, len(planes)))
        west, east = planes[0][0], BOARD_W - planes[0][2]
        margins |= {round(west, 4), round(east, 4)}
        for o in ops:
            if o[0] == 'region' and o[1] == 'D':
                continue
            b = box(o)
            if o[0] == 'region' and b[2] - b[0] < 1e-6 and b[3] - b[1] < 1e-6:
                continue                               # the parser's one-point closing contour
            if o[0] == 'region':                       # a clear (LPC) void in the plane
                for edge, d, strip in (('west', b[0], b[0] - west), ('east', BOARD_W - b[2], planes[0][2] - b[2])):
                    if d < EDGE_ZONE:
                        names = pads_at((b[0] + b[2]) / 2, (b[1] + b[3]) / 2)
                        if len(names) != 1:
                            raise SystemExit('%s: a clearance void %s within %.2f mm of the %s edge is not one pad\'s'
                                             % (ext, ['%.4f' % v for v in b], EDGE_ZONE, edge))
                        voids.setdefault((names[0], edge), set()).add(round(strip, 4))
                continue
            if o[1] != 'D':
                raise SystemExit('%s: a clear %s is not modelled by plane_short_edges()' % (ext, o[0]))
            for edge, d in (('west', b[0]), ('east', BOARD_W - b[2])):
                if d < EDGE_ZONE:
                    raise SystemExit('%s: %s copper %.4f mm from the %s edge at %s: PANEL says only plane copper lies '
                                     'within %.2f mm of the short edges' % (ext, o[0], d, edge, o[3:5] if o[0] ==
                                                                            'flash' else o[4], EDGE_ZONE, ))
                key = round(d, 4)
                where = pads_at((b[0] + b[2]) / 2, (b[1] + b[3]) / 2) if o[0] == 'flash' else []
                if edge not in nearest or key < nearest[edge][0]:
                    nearest[edge] = (key, set(where))
                elif key == nearest[edge][0]:
                    nearest[edge][1].update(where)
    if len(margins) != 1:
        raise SystemExit('the L2 / L5 plane margins to the short edges differ: %s' % sorted(margins))
    return (margins.pop(), {e: (d, sorted(w, key=padkey)) for e, (d, w) in nearest.items()},
            sorted(((k[0], k[1], min(v)) for k, v in voids.items()), key=lambda t: (t[1], padkey(t[0]))))


def main():
    date = release_date()
    F = json.load(open(os.path.join(HERE, 'fab_facts.json')))
    P = json.load(open(PREV_FACTS))
    raw = open(PCB, 'rb').read()
    md5, sha = hashlib.md5(raw).hexdigest(), hashlib.sha256(raw).hexdigest().upper()
    if F['source']['md5'] != md5:
        raise SystemExit('fab_facts.json was measured on md5 %s, the board is %s: re-run fab_facts.py' % (F['source']['md5'], md5))
    if P['source']['md5'] != REV2_MD5:
        raise SystemExit('%s was measured on md5 %s, not the Rev 2 release board %s'
                         % (PREV_FACTS, P['source']['md5'], REV2_MD5))
    # 2026-12-10 review (Rev 3): the board must carry the schematic's parameters and comments
    import param_sync_gate
    unsynced = param_sync_gate.refusal(os.path.join(ROOT, 'Imported zulu_a7.PrjPcb'), PCB)
    if unsynced:
        raise SystemExit(unsynced)
    problem = through_in_pad_problem(F)
    if problem:
        raise SystemExit(problem)
    prov = provisional_heights()
    if prov:
        raise SystemExit('tools/body_heights.json still has provisional heights %s: verify them before a release' % prov)
    B = R.read(PCB)
    # the prose below describes the synced board: refuse on any other
    pats = {c['ref']: c['pattern'] for c in B['comps']}
    want = dict(SYNCED_PATTERNS, **{'R%d' % i: 'R0201' for i in range(119, 135)})
    wrong = {r: (pats.get(r), p) for r, p in want.items() if pats.get(r) != p}
    if wrong:
        raise SystemExit('not the synced board (part: footprint on the board, expected): %s' % wrong)
    prevc = json.load(open(PREV_COMPONENTS))
    if prevc['md5'] != REV2_MD5:
        raise SystemExit('%s is not the Rev 2 2026-12-07 release board (md5 %s)' % (PREV_COMPONENTS, prevc['md5']))
    # titles: the Rev 4 top title and the bottom revision, each exactly once, where the J1 step put them
    titles = [t for t in B['texts'] if t['comp'] is None and t['layer'] == 'TopOverlay' and t['text'] == TITLE]
    if len(titles) != 1 or abs(titles[0]['x'] - TITLE_XY[0]) > 0.001 or abs(titles[0]['y'] - TITLE_XY[1]) > 0.001 \
            or titles[0]['mirror']:
        raise SystemExit('free %r texts on Top Overlay %s; the note says one at %s, not mirrored'
                         % (TITLE, [(round(t['x'], 3), round(t['y'], 3), t['mirror']) for t in titles], TITLE_XY))
    # the revision is printed on the bottom silkscreen only, mirrored so that it reads from the bottom side
    btitles = [t for t in B['texts'] if t['comp'] is None and t['layer'] == 'BottomOverlay' and t['text'] == BOTTOM_TITLE]
    if len(btitles) != 1 or not btitles[0]['mirror'] or abs(btitles[0]['x'] - BOTTOM_TITLE_XY[0]) > 0.001 \
            or abs(btitles[0]['y'] - BOTTOM_TITLE_XY[1]) > 0.001:
        raise SystemExit('free %r texts on Bottom Overlay %s; the note says one at %s, mirrored'
                         % (BOTTOM_TITLE, [(round(t['x'], 3), round(t['y'], 3), t['mirror']) for t in btitles],
                            BOTTOM_TITLE_XY))
    stale = sorted(t['text'] for t in B['texts'] if t['comp'] is None and (
        re.match(r'ZULU A7 \d', t['text']) or (re.match(r'REV \d', t['text']) and t['text'] != BOTTOM_TITLE)))
    if stale:
        raise SystemExit('other revision-numbered titles %s are on the board; the note says top %r, bottom %r'
                         % (stale, TITLE, BOTTOM_TITLE))
    # the X2 labels print signal names only (2026-11-24 silkscreen): refuse a printed pin number
    free_top = [t for t in B['texts'] if t['comp'] is None and t['layer'] == 'TopOverlay']
    numbered = sorted(t['text'] for t in free_top if re.match(r'\d+(\s|$)', t['text']))   # '21', '21 GND'; not '1V0'
    if numbered:
        raise SystemExit('free Top Overlay texts start with a pin number %s; the note says none is printed' % numbered)
    missing = [s for s in SILK_LABELS if sum(1 for t in free_top if t['text'] == s) != 1]
    if missing:
        raise SystemExit('free Top Overlay labels %s are not on the board exactly once' % missing)
    # shown designators / comments: exactly X3, JP3, JP4 and R34 stopped printing theirs (JTAG step), none started
    shown = sorted(c['ref'] for c in B['comps'] if c['name_on'])
    cshown = sorted(c['ref'] for c in B['comps'] if c['comment_on'])
    hidden_now = sorted(set(prevc['designators_shown']) - set(shown), key=natkey)
    shown_new = sorted(set(shown) - set(prevc['designators_shown']), key=natkey)
    if hidden_now != sorted(DESIGNATORS_HIDDEN, key=natkey) or shown_new or cshown != prevc['comments_shown']:
        raise SystemExit('designators no longer shown %s, newly shown %s, comments shown %s (Rev 2 %s); the note says '
                         'exactly %s were hidden' % (hidden_now, shown_new, cshown, prevc['comments_shown'],
                                                     DESIGNATORS_HIDDEN))
    # J1 keeps the Pmod host order of the Rev 2 2026-12-07 release (docs/pmod_order.md), 1.27 mm west
    j1 = {p['pad']: p for p in B['pads'] if p['ref'] == 'J1'}
    j1_bad = []
    for k in range(1, 13):
        q = j1.get(str(k))
        want = (J1_INNER_X if k <= 6 else J1_EDGE_X, J1_TOP_Y - J1_PITCH * ((k - 1) % 6), J1_NETS.get(str(k), 'PMOD-%d' % k))
        was = prevc['pads'].get('J1-%d' % k)
        if q is None or abs(q['x'] - want[0]) > 0.005 or abs(q['y'] - want[1]) > 0.005 or q['net'] != want[2] \
                or was is None or abs(q['x'] - was[0] - J1_SHIFT) > 0.001 or abs(q['y'] - was[1]) > 0.001:
            j1_bad.append((k, None if q is None else (round(q['x'], 3), round(q['y'], 3), q['net']), want, was))
        elif (q.get('shape') == 2) != (k == 1):     # 2 = rectangle: pin 1, and only pin 1, is square
            j1_bad.append((k, 'shape %s' % q.get('shape'), 'square' if k == 1 else 'not square'))
    if j1_bad or len(j1) != 12:
        raise SystemExit('J1 pads are not the Rev 2 release Pmod host order moved %.2f mm in x (pad, board, expected, '
                         'Rev 2): %s' % (J1_SHIFT, j1_bad))
    changed, gto, old_masks = changed_since_superseded()
    if sorted(changed) != EXPECTED_CHANGED:
        raise SystemExit('against the %s package the changed exports are %s; the note describes %s'
                         % (SUPERSEDED_PACKAGE, sorted(changed), EXPECTED_CHANGED))
    unchanged = sorted(nm for nm in os.listdir(OUT) if nm.startswith(BASE) and nm.replace(BASE, '') in UNCHANGED_WHAT)
    if len(unchanged) != len(UNCHANGED_WHAT):
        raise SystemExit('exports %s missing from %s' % (sorted(UNCHANGED_WHAT), OUT))
    # J1's pin-1 dot: in the GTO at its new place, gone from the old one (the Rev 2 GTO had it at J1_DOT_REV2)
    import cam_semantic_diff as CSD
    gto_now = CSD.gerber_ops(os.path.join(OUT, BASE + '.GTO'))
    dot_now, dot_old = gto_dots(gto_now, J1_DOT), gto_dots(gto_now, J1_DOT_REV2)
    if dot_now != [(0.1, 0.2)] or dot_old or gto_dots(gto[0], J1_DOT_REV2) != [(0.1, 0.2)]:
        raise SystemExit('J1 pin-1 dot in the GTO: %s at %s, %s at the Rev 2 place %s; the note says one 0.40 mm dot, '
                         'moved' % (dot_now, J1_DOT, dot_old, J1_DOT_REV2))
    # pads: every pad of an unmoved part where the Rev 2 release had it, on its net; a moved part keeps its pads' nets
    now_pads = {'%s-%s' % (p['ref'], p['pad']): p for p in B['pads']}
    if sorted(now_pads) != sorted(prevc['pads']):
        raise SystemExit('pad set differs from the %s release: %s / %s' % (
            PREV_RELEASE, sorted(set(now_pads) - set(prevc['pads']))[:10], sorted(set(prevc['pads']) - set(now_pads))[:10]))
    pad_bad = [k for k, p in now_pads.items() if p['net'] != prevc['pads'][k][2] or (
        k.split('-')[0] not in REV4_MOVED and (abs(p['x'] - prevc['pads'][k][0]) > 0.001
                                              or abs(p['y'] - prevc['pads'][k][1]) > 0.001))]
    if pad_bad:
        raise SystemExit('pads changed net, or moved without their part moving: %s' % sorted(pad_bad)[:20])
    # the board's own pad stacks: JP3 / JP4 with the JTAG step's 1.30 mm Bottom land
    import fab_facts
    rev2 = rev2_board()
    if md5_of(rev2) != REV2_MD5:
        raise SystemExit('%s is not the Rev 2 release board (md5 %s)' % (rev2, REV2_MD5))
    FB, FB2 = fab_facts.read_board(PCB), fab_facts.read_board(rev2)
    jp = sorted((p for p in FB['pads'] if p['ref'] in ('JP3', 'JP4')), key=lambda p: (p['ref'], p['pad']))
    jp2 = {(p['ref'], p['pad']): p for p in FB2['pads'] if p['ref'] in ('JP3', 'JP4')}
    # Bottom land JP_BOTTOM_LAND (same shape as on Rev 2); Top and inner layers and the hole as on Rev 2, whose Bottom
    # land was its Top land
    jp_bad = [(p['ref'], p['pad'], p['size'], p['hole']) for p in jp
              if abs(p['size']['Bottom'][0] - JP_BOTTOM_LAND) > 0.0005
              or abs(p['size']['Bottom'][1] - JP_BOTTOM_LAND) > 0.0005 or abs(p['hole'] - JP_HOLE) > 0.0005
              or (p['ref'], p['pad']) not in jp2 or p['size']['Top'] != jp2[(p['ref'], p['pad'])]['size']['Top']
              or p['size']['Mid'] != jp2[(p['ref'], p['pad'])]['size']['Mid']
              or p['size']['Bottom'][2] != jp2[(p['ref'], p['pad'])]['size']['Bottom'][2]
              or jp2[(p['ref'], p['pad'])]['size']['Bottom'] != jp2[(p['ref'], p['pad'])]['size']['Top']
              or abs(jp2[(p['ref'], p['pad'])]['hole'] - p['hole']) > 1e-6]
    if len(jp) != 6 or jp_bad:
        raise SystemExit('JP3 / JP4 pads %s: the note says six %.3f mm holes with a %.2f mm Bottom land, the rest as '
                         'on Rev 2'
                         % (jp_bad or len(jp), JP_HOLE, JP_BOTTOM_LAND))
    jp_top = sorted({round(p['size']['Top'][0], 3) for p in jp})
    jp_ring = (JP_BOTTOM_LAND - JP_HOLE) / 2
    # 2026-12-11 review: the JP3 / JP4 Bottom mask openings shrank with the Bottom land (the expansion did not
    # change). Measured on the GTS / GBS of this release and of the Rev 2 package: one flash per pad centre, the
    # shape of the land (pin 1 square), opening - land the same expansion on both sides of both boards.
    jp_exp, jp_open = set(), {}
    for tag, side, ops, pads in (
            ('now', 'Top', CSD.gerber_ops(os.path.join(OUT, BASE + '.GTS')), jp),
            ('now', 'Bottom', CSD.gerber_ops(os.path.join(OUT, BASE + '.GBS')), jp),
            ('rev2', 'Top', old_masks.get('.GTS'), [jp2[k] for k in sorted(jp2)]),
            ('rev2', 'Bottom', old_masks.get('.GBS'), [jp2[k] for k in sorted(jp2)])):
        if ops is None:
            raise SystemExit('the %s package has no %s solder mask to compare' % (PREV_RELEASE, side))
        got = mask_openings(ops, pads)
        bad = [g for g, p in zip(got, pads) if g[2] is None or g[2][0] != ('R' if p['size'][side][2] == 2 else 'C')
               or p['size'][side][0] != p['size'][side][1]]
        if bad or len(got) != 6:
            raise SystemExit('JP3 / JP4 %s mask openings (%s): %s; the note says one opening per pad, the land\'s '
                             'shape' % (side, tag, bad or got))
        jp_open[(tag, side)] = sorted({round(g[2][1], 4) for g in got})
        jp_exp |= {round((g[2][1] - p['size'][side][0]) / 2, 4) for g, p in zip(got, pads)}
    if len(jp_exp) != 1 or any(len(v) != 1 for v in jp_open.values()) \
            or jp_open[('now', 'Top')] != jp_open[('rev2', 'Top')] \
            or abs(jp_open[('now', 'Bottom')][0] - JP_BOTTOM_LAND - 2 * min(jp_exp)) > 0.0005:
        raise SystemExit('JP3 / JP4 mask openings %s, expansions %s: the note says Top as on Rev 2 and Bottom the '
                         '%.2f mm land plus the unchanged expansion' % (jp_open, sorted(jp_exp), JP_BOTTOM_LAND))
    jp_exp = min(jp_exp)
    # the smallest ring of any round component hole on any layer (X1's MS slots are described on their own)
    rings = sorted((round((min(p['size'][lay][:2]) - p['hole']) / 2, 4), p['ref'], p['pad'], lay)
                   for p in FB['pads'] if p['hole'] > 0 and not (p['ref'] == 'X1' and p['pad'].startswith('MS'))
                   for lay in ('Top', 'Mid', 'Bottom'))
    if abs(rings[0][0] - jp_ring) > 0.0005 or rings[0][1] not in ('JP3', 'JP4'):
        raise SystemExit('the smallest component-hole ring is %s; the note says %.3f mm on JP3 / JP4' % (rings[0], jp_ring))
    ring_next = next(r for r in rings if r[1] not in ('JP3', 'JP4'))
    # the mask webs, from the Gerber-calibrated sliver model of the saved board (the Rev 4 harness copy of
    # Rev_3/tools/route/rev3/fix1/sliver.py); the model must carry the PcbDoc's pads (and, below, its copper)
    sys.path.insert(0, SLIVER_DIR)
    import sliver
    mpads = {(q['ref'], q['pad']): q for q in json.load(open(SLIVER_MODEL))['pads']}
    stale_model = [(p['ref'], p['pad']) for p in B['pads']
                   if (p['ref'], p['pad']) not in mpads or abs(mpads[(p['ref'], p['pad'])]['x'] - p['x']) > 0.001
                   or abs(mpads[(p['ref'], p['pad'])]['y'] - p['y']) > 0.001]
    if stale_model or len(mpads) != len(B['pads']):
        raise SystemExit('%s is not the saved board (pads %d vs %d, differ at %s): re-extract it'
                         % (SLIVER_MODEL, len(mpads), len(B['pads']), stale_model[:10]))
    SM = sliver.check(SLIVER_MODEL, pcb=PCB, limit=0.11, quiet=True)
    below = [r for r in SM['rows'] if r[0] < SM['rule'] - sliver.EPS]
    if below:
        raise SystemExit('mask webs below the %.2f mm sliver rule: %s' % (SM['rule'], below[:5]))
    # 2026-12-11 independent review (fab-1): ENGINEERING QUESTION 6, measured. The JP Bottom land shapes (pin 1 square,
    # pins 2-3 round), the inner lands, no JP pin with a Bottom-layer track (a breakout on the Bottom land opens no
    # connection), and the Bottom webs / copper gaps to the other nets' pads beside them, on this GBS / GBL
    jp_shapes = {'%s-%s' % (p['ref'], p['pad']): p['size']['Bottom'][2] for p in jp}
    if any(s not in (1, 2) or (s == 2) != k.endswith('-1') for k, s in jp_shapes.items()):
        raise SystemExit('JP3 / JP4 Bottom land shapes %s: the note says square on pin 1, round on pins 2-3' % jp_shapes)
    jp_mid = sorted({round(p['size']['Mid'][0], 3) for p in jp})

    def seg_dist(px, py, t):
        vx, vy = t['x2'] - t['x1'], t['y2'] - t['y1']
        ll = vx * vx + vy * vy
        u = 0.0 if ll == 0 else max(0.0, min(1.0, ((px - t['x1']) * vx + (py - t['y1']) * vy) / ll))
        return math.hypot(t['x1'] + u * vx - px, t['y1'] + u * vy - py)
    jp_btm = sorted('%s-%s' % (p['ref'], p['pad']) for p in jp for t in FB['tracks']
                    if t['layer'] == 'Bottom' and t['net'] == p['net']
                    and seg_dist(p['x'], p['y'], t) - t['width'] / 2 < JP_BOTTOM_LAND / 2 * math.sqrt(2))
    if jp_btm:
        raise SystemExit('JP pads %s have a Bottom-layer track: ENGINEERING QUESTION 6 says a Bottom breakout opens no '
                         'connection' % jp_btm)
    jp_pairs, jp_web_min, jp_padup = jp_bottom_neighbours(B, [p for p in B['pads'] if p['ref'] in ('JP3', 'JP4')],
                                                         SM['rule'])
    if not jp_pairs or jp_web_min < SM['rule'] - sliver.EPS:
        raise SystemExit('JP3 / JP4 Bottom webs: pairs a pad-up would break %s, smallest web %.4f mm; ENGINEERING '
                         'QUESTION 6 says the drawn webs pass the %.2f mm rule and a pad-up would not'
                         % (jp_pairs, jp_web_min, SM['rule']))
    dvb = F['drill_vs_board']
    if any(v.get('board_not_in_file') or v.get('file_not_on_board') for v in dvb.values()):
        raise SystemExit('drill files and board disagree: %s' % dvb)
    if F['drill_mask_rules'] != P['drill_mask_rules'] or F['clearance_rules'] != P['clearance_rules']:
        raise SystemExit('the drill / mask / clearance rules differ from the %s release; the note says they are '
                         'unchanged' % PREV_RELEASE)
    geo = {g['span']: g for g in F['via_geometry']}
    n = {s: geo[s]['count'] for s in geo}
    pgeo = {g['span']: g for g in P['via_geometry']}
    if sorted(geo) != sorted(pgeo) or any(
            {k: v for k, v in geo[s].items() if k != 'count'} != {k: v for k, v in pgeo[s].items() if k != 'count'}
            for s in geo):
        raise SystemExit('via types or sizes differ from the %s release: %s / %s' % (PREV_RELEASE, geo, pgeo))
    uvia = n['Top-L2-GND'] + n['L2-GND-L3-SIG'] + n['L4-SIG-L5-VCC3V3'] + n['L5-VCC3V3-Bottom']
    hits = F['drill_hits_per_tool']
    if hits['TXT']['02'] != n['Top-Bottom']:
        raise SystemExit('TXT T02 %s != through vias %s' % (hits['TXT']['02'], n['Top-Bottom']))
    out = F['board_outline']
    w, h = out['size_mm']
    if not out['gm_matches_pcb']:
        raise SystemExit('GM profile does not match the PcbDoc outline')
    if abs(w - BOARD_W) > 0.0005 or abs(h - BOARD_H) > 0.0005 or out['bbox_mm'][:2] != [0.0, 0.0] \
            or len(out['vertices_mm']) != 5:
        raise SystemExit('outline %s is not the %.2f x %.2f mm rectangle at 0,0' % (out['bbox_mm'], BOARD_W, BOARD_H))
    pw, ph = P['board_outline']['size_mm']
    if abs(pw - PREV_BOARD_W) > 0.0005 or abs(ph - BOARD_H) > 0.0005:
        raise SystemExit('the %s facts give a %.2f x %.2f mm board, the note says %.2f x %.2f'
                         % (PREV_RELEASE, pw, ph, PREV_BOARD_W, BOARD_H))
    holes = collections.defaultdict(list)
    for p in F['pad_holes']:
        holes[round(p['hole'], 3)].append(p)
    if F['pad_holes'] != P['pad_holes']:
        raise SystemExit('component hole sizes or counts differ from the %s release: %s' % (PREV_RELEASE, F['pad_holes']))
    x1 = {p['pad']: p for p in F['x1_hole_pads']}
    if F['x1_hole_pads'] != P['x1_hole_pads']:
        raise SystemExit('X1 holes / slots differ from the %s release; the note says X1 did not move' % PREV_RELEASE)
    vip, vs = F['via_in_pad'], F['via_in_pad_summary']
    cols = {(c['ref'], c['pad'], round(c['via_x'], 3), round(c['via_y'], 3)): c['spans_at_xy'] for c in F['via_in_pad_columns']}
    mask = F['mask_over_through_vias']
    reach = [(s, e) for s in ('Top', 'Bottom') for e in mask[s]['through_via_lands_reached']]
    if not mask['all_same_net'] or any(e['hole_margin'] < 0 for _, e in reach):
        raise SystemExit('a mask opening reaches a through-via hole or another net')
    usb = F['usb_track_length']
    coupled = F['usb_coupled_overlap_by_gap'].get('Top 0.1500', 0)
    other_gaps = [float(k.split()[1]) for k in F['usb_coupled_length_by_gap'] if not k.endswith(' 0.1500')]
    for k in ('usb_track_length', 'usb_coupled_overlap_by_gap', 'usb_coupled_length_by_gap', 'usb_widths', 'usb_vias'):
        if F[k] != P[k]:
            raise SystemExit('USB %s differs from the %s release (%s / %s); the note says the pair is unchanged'
                             % (k, PREV_RELEASE, F[k], P[k]))
    abut = F['through_via_lands_abutting_smd_pads']
    if any(e['land_to_pad_gap'] < -0.0005 for e in abut):
        raise SystemExit('a through-via land overlaps an SMD pad by more than 0.5 um: %s'
                         % [e for e in abut if e['land_to_pad_gap'] < -0.0005])
    mv = F['mask_over_microvias']
    if not mv['all_same_net'] or any(e['hole_reached'] for s in ('Top', 'Bottom') for e in mv[s]):
        raise SystemExit('a mask opening reaches a microvia hole or another net')
    uns = F['unstacked_outer_microvias']
    proj = F['different_net_projected_hole_overlaps']
    cte = F['copper_to_edge']
    prev_sites = {(e['ref'], e['pad']) for e in P['via_in_pad']}
    now_sites = {(e['ref'], e['pad']) for e in vip}
    new_sites = sorted(now_sites - prev_sites, key=lambda rp: (natkey(rp[0]), rp[1]))
    gone_sites = sorted(prev_sites - now_sites, key=lambda rp: (natkey(rp[0]), rp[1]))
    mc = F['mask_cover_different_net']
    moved, added, removed = relocated_parts(B)
    if added or removed or [m[0] for m in moved] != sorted(REV4_MOVED, key=natkey):
        raise SystemExit('against the %s release: moved %s, added %s, removed %s; the note says %s moved and nothing '
                         'was added or removed' % (PREV_RELEASE, [m[0] for m in moved], added, removed,
                                                   sorted(REV4_MOVED, key=natkey)))
    mv_by = {r: (a, b) for r, a, b in moved}
    j1a, j1b = mv_by['J1']
    if abs(j1b[3] - j1a[3] - J1_SHIFT) > 0.001 or abs(j1b[4] - j1a[4]) > 0.001 or abs(j1b[2] - j1a[2]) > 0.001:
        raise SystemExit('J1 did not move %.2f mm in x only: %s -> %s' % (J1_SHIFT, j1a, j1b))
    if any(mv_by[r][0][:2] != mv_by[r][1][:2] for r in REV4_MOVED):
        raise SystemExit('a moved part changed footprint or side: %s' % [(r, mv_by[r]) for r in REV4_MOVED])
    # X3's card-opening edge and X1's overhang, from the connector mating gate (never typed: docs/x3_3m.md)
    import mating_gate
    try:
        mating = mating_gate.gate(quiet=True)
        x3_edge = mating_gate.opening_edge(mating, 'X3')[1]
        x1_edge = mating_gate.opening_edge(mating, 'X1')[1]
    except RuntimeError as e:
        raise SystemExit('mating gate: %s' % e)
    x3_dir = x3_edge['edge_compass']
    # 2026-12-03 review: X1's front interface stands past the north edge (PANEL: no V-score between boards)
    x1_over, x1_dir = max(x1_edge['face_out']), x1_edge['edge_compass']
    if x1_over <= 0:
        raise SystemExit('X1 face %.3f mm: the PANEL note says it overhangs the edge' % x1_over)
    S24 = P   # Rev 4 measures every delta against the Rev 2 2026-12-07 release facts
    sgeo = {g['span']: g['count'] for g in S24['via_geometry']}
    suvia = sgeo['Top-L2-GND'] + sgeo['L2-GND-L3-SIG'] + sgeo['L4-SIG-L5-VCC3V3'] + sgeo['L5-VCC3V3-Bottom']
    drc = open(DRC, encoding='latin1').read()
    drc_v = re.search(r'Violations Detected : (\d+)', drc).group(1)
    drc_t = re.search(r'Date\s*:\s*(\S+)\s+Time\s*:\s*([\d:]+ [AP]M)', drc.replace('\n', ' '))
    drc_when = datetime.datetime.strptime(drc_t.group(1) + ' ' + drc_t.group(2), '%m/%d/%Y %I:%M:%S %p').strftime('%Y-%m-%d %H:%M:%S')
    drc_w = re.search(r'Warnings\s*:\s*(\d+)', drc)
    drc_hits, rule = collections.OrderedDict(), None
    for line in drc.splitlines():
        m = re.match(r'\s*Processing Rule : (.+?)\s*$', line)
        if m:
            rule = m.group(1).split(' (')[0]
        m = re.match(r'\s*Rule Violations :(\d+)', line)
        if m and int(m.group(1)):
            drc_hits[rule] = int(m.group(1))
    if drc_hits or int(drc_v) != 0:
        raise SystemExit('the DRC is not clean: %s violations %s' % (drc_v, dict(drc_hits)))
    if 'Processing Rule : Component Clearance' not in drc:
        raise SystemExit('the DRC did not run Component Clearance (tick it under Rules To Check > Placement > Batch)')
    gerb_t, drill_t = mtime(os.path.join(OUT, BASE + '.GTL')), mtime(os.path.join(OUT, BASE + '-RoundHoles.TXT'))
    pcb_t = mtime(PCB)
    # the DRC report and the exports must come after the board's last save (a release from an older export refuses)
    if not pcb_t < drc_when <= gerb_t <= drill_t:
        raise SystemExit('export order: PcbDoc %s, DRC %s, Gerbers %s, drill %s; the note says the DRC and the '
                         'exports were made from the saved board, in that order' % (pcb_t, drc_when, gerb_t, drill_t))
    ep = [e for e in vip if e['ref'] == 'U2' and e['pad'] == 'EP']

    crem_t, cadd_t, crem_v, cadd_v, rnets, plan_counts = composed_copper_delta()
    if S24['via_total'] - len(crem_v) + len(cadd_v) != F['via_total']:
        raise SystemExit('Rev 2 vias %d - %d + %d != %d on the board: the composed copper plans are not the board'
                         % (S24['via_total'], len(crem_v), len(cadd_v), F['via_total']))
    # the composed plans must be exactly what changed between the Rev 2 release copper (read from the released PcbDoc)
    # and the PcbDoc's own copper, and SLIVER_MODEL (the mask-web measurement above) must carry that same copper
    rev2_cu = board_copper(rev2, FB2)
    board_cu = board_copper(PCB, FB)
    if len(rev2_cu['vias']) != S24['via_total'] or len(board_cu['vias']) != F['via_total']:
        raise SystemExit('via counts of the boards %d / %d differ from the facts %d / %d'
                         % (len(rev2_cu['vias']), len(board_cu['vias']), S24['via_total'], F['via_total']))
    if any(sum(x.values()) for x in direct_copper_delta(SLIVER_MODEL, board_cu)):
        raise SystemExit('%s does not carry the PcbDoc\'s copper: re-extract it (tools/route_model.py)' % SLIVER_MODEL)
    direct = direct_copper_delta(rev2_cu, board_cu)
    composed = tuple(collections.Counter(x) for x in (crem_t, cadd_t, crem_v, cadd_v))
    if direct != composed:
        raise SystemExit('the composed copper plans differ from the Rev 2 -> saved board diff: %s'
                         % ['%s %d vs %d' % (nm, sum(d.values()), sum(c.values()))
                            for nm, d, c in zip(('removed tracks', 'added tracks', 'removed vias', 'added vias'),
                                                direct, composed) if d != c])
    andj = lambda xs: xs[0] if len(xs) == 1 else ', '.join(xs[:-1]) + ' and ' + xs[-1]  # noqa: E731
    fmtp = lambda a, b: '(%.2f, %.2f) -> (%.2f, %.2f)%s' % (  # noqa: E731
        a[3], a[4], b[3], b[4], '' if abs(a[2] - b[2]) < 0.001 else ', rot %g -> %g' % (a[2], b[2]))
    # free silkscreen texts by (layer, text, x, y): only the top title changed and the bottom revision was added
    tkey = lambda layer, text, x, y: (layer, text, round(x, 3), round(y, 3))  # noqa: E731
    pt = collections.Counter(tkey(*t[:4]) for t in prevc['free_texts'])
    nt = collections.Counter(tkey(t['layer'], t['text'], t['x'], t['y']) for t in B['texts'] if t['comp'] is None)
    left, came = pt - nt, nt - pt
    if sorted(left.elements()) != [tkey('TopOverlay', OLD_TITLE, *OLD_TITLE_XY)] or \
            sorted(came.elements()) != sorted([tkey('BottomOverlay', BOTTOM_TITLE, *BOTTOM_TITLE_XY),
                                               tkey('TopOverlay', TITLE, *TITLE_XY)]):
        raise SystemExit('free silkscreen texts removed %s, added %s; the note says only the title changed and %r '
                         'was added' % (sorted(left.elements()), sorted(came.elements()), BOTTOM_TITLE))
    pcte = P['copper_to_edge']
    sig = [layer for layer in cte if layer not in ('L2-GND', 'L5-VCC3V3')]
    east_now = min(cte[layer]['east'] for layer in sig)
    east_was = min(pcte[layer]['east'] for layer in sig)
    # 2026-12-11 review: Top/Bottom and L3/L4 are quoted separately (L3/L4 is farther from the east edge)
    if sorted(sig) != ['Bottom', 'L3-SIG', 'L4-SIG', 'Top'] or \
            min(cte[layer]['east'] for layer in ('Top', 'Bottom')) != east_now:
        raise SystemExit('signal layers %s, east-edge copper %s: the note quotes Top/Bottom as the nearest'
                         % (sig, {layer: cte[layer]['east'] for layer in sig}))
    east_in = min(cte[layer]['east'] for layer in ('L3-SIG', 'L4-SIG'))
    east_in_was = min(pcte[layer]['east'] for layer in ('L3-SIG', 'L4-SIG'))
    plane_edge = min(min(cte[layer].values()) for layer in ('L2-GND', 'L5-VCC3V3'))
    if abs(plane_edge - min(min(pcte[layer].values()) for layer in ('L2-GND', 'L5-VCC3V3'))) > 0.0005:
        raise SystemExit('the plane pull-back from the edge changed: %.3f mm' % plane_edge)
    # 2026-12-11 independent review (fab-2): what lies within EDGE_ZONE of the V-scored short edges on L2 / L5
    pz_margin, pz_near, pz_voids = plane_short_edges(B)
    if abs(pz_margin - plane_edge) > 0.0005 or sorted(pz_near) != ['east', 'west']:
        raise SystemExit('the G1 / G4 plane margin %.4f mm (fab_facts %.4f) or the nearest other copper %s: the PANEL '
                         'note quotes both short edges' % (pz_margin, plane_edge, pz_near))
    bottom_moved = [(r, a, b) for r, a, b in moved if r not in ('J1', 'JP3', 'JP4')]
    if any(a[1] != 'Bottom' for _, a, _ in bottom_moved):
        raise SystemExit('the note calls %s bottom-side parts' % [r for r, _, _ in bottom_moved])

    L = []
    A = L.append
    A('%s - PCBWAY FABRICATION NOTES' % RELEASE_NAME.upper())
    A('Revision: %s  (top silkscreen title "%s", bottom silkscreen "%s"; Fab B Rev 3 reads "ZULU A7" / '
      '"REV 2.6", Rev 2 "ZULU A7 2.2", Rev 1 "ZULU A7 2.0")' % (RELEASE_NAME, TITLE, BOTTOM_TITLE))
    A('Release date: %s' % date)
    A('PCB SHA-256: %s' % sha)
    A('Source: %s.PcbDoc (MD5 %s)' % (BASE, md5))
    A('')
    A('ORDER AND CAM GATE')
    L += wrap('This is a bare-board, six-layer, two-step sequential HDI release of the Zulu A7 Fab B Rev 4 board, '
              '%.2f x %.2f mm (%.2f x %.2f in). Fab B Rev 4 is a new revision of the Fab B Rev 2 board (the %s '
              'package): the same stack, layer use, via types and sizes and fabrication design rules, but the board '
              'is %.2f mm SHORTER (Rev 2 is %.2f x %.2f mm, %.2f x %.2f in): its east short edge moved %.2f mm west. '
              'This is the first Rev 4 issue; it supersedes no Rev 4 data. Do not mix its files with any Fab B Rev 3, '
              'Rev 2 or Rev 1 package: the boards look alike but are different (Rev 3 has the same top title; its '
              'bottom silkscreen reads "REV 2.6", this board\'s "%s"). What changed (see CHANGES FROM THE %s '
              'RELEASE): the outline; the Pmod header J1 and the DNS headers JP3 / JP4 (plated holes) and %d '
              'bottom-side parts moved; the copper around them was re-routed; the silkscreen title changed. The '
              'drill and via counts below are new. Microvias sit in SMD pads; NO through via sits in any SMD pad (see '
              'VIA-IN-PAD).'
              % (w, h, w / 25.4, h / 25.4, PREV_RELEASE, pw - w, pw, ph, pw / 25.4, ph / 25.4, pw - w,
                 BOTTOM_TITLE, PREV_RELEASE, len(bottom_moved)))
    L += wrap('Route it to PCBWay HDI engineering/CAM review. Do not release fabrication as a standard six-layer '
              'prototype without confirming every blind/buried drill pair, the via-in-pad list and the '
              'ENGINEERING QUESTIONS below.')
    A('')
    A('CHANGES FROM THE %s RELEASE' % PREV_RELEASE)
    L += wrap('Outline: %.2f x %.2f mm (%.2f x %.2f in), was %.2f x %.2f mm (%.2f x %.2f in); area %.1f -> %.1f mm2. '
              'The west, north and south edges are unchanged; the east edge is at x %.2f (was %.2f). The GM profile '
              'is the new rectangle. The L2 GND and L5 VCC3V3 plane polygons were cut back with it and stay %.3f mm '
              'inside every edge; the nearest copper to the east edge is %.3f mm away on Top/Bottom and %.3f mm on '
              'L3/L4 (was %.3f / %.3f).'
              % (w, h, w / 25.4, h / 25.4, pw, ph, pw / 25.4, ph / 25.4, pw * ph, w * h, w, pw, plane_edge,
                 east_now, east_in, east_was, east_in_was))
    L += wrap('J1 (Pmod 2x6 socket, 12 plated %.3f mm holes) moved %.2f mm west %s, pin order unchanged (pin 1, '
              'square pad, at (%.2f, %.2f)); its 0.40 mm top-silkscreen pin-1 dot moved with it, (%.2f, %.2f) -> '
              '(%.2f, %.2f). The DNS headers JP3 and JP4 (1x3 each, %.3f mm plated holes, left bare) moved from the '
              'east end to a row above X3 near the north-west corner: JP3 %s, JP4 %s. Their Top and inner-layer '
              'lands are as on Rev 2 (%s mm on Top); their Bottom lands are now %.2f mm, square on pin 1 and round '
              'on pins 2-3 (a %.3f mm ring, see ENGINEERING QUESTION %d; Rev 2: %s mm, as on Top), to clear the '
              'bottom-side parts beside them. Bottom-side parts placed differently '
              '(part centre, same footprint and side): %s. No part was added or removed; every other part and pad '
              'is where the %s release had it, and every pad keeps its net.'
              % (j1['1']['hole'], -J1_SHIFT, fmtp(j1a, j1b), j1['1']['x'], j1['1']['y'], J1_DOT_REV2[0],
                 J1_DOT_REV2[1], J1_DOT[0], J1_DOT[1], JP_HOLE, fmtp(*mv_by['JP3']), fmtp(*mv_by['JP4']),
                 '/'.join('%.3f' % x for x in jp_top), JP_BOTTOM_LAND, jp_ring, JP_EQ, '/'.join('%.3f' % x for x in jp_top),
                 '; '.join('%s %s' % (r, fmtp(a, b)) for r, a, b in bottom_moved), PREV_RELEASE))
    L += wrap('Copper: %d nets were re-routed locally around the moved parts (%s); %d track segments and %d vias '
              'were removed and %d track segments and %d vias added (in two steps: %s). Via objects %s -> %s: '
              'through vias %d -> %d, Top-L2 %d -> %d, L2-L3 %d -> %d, L3-L4 buried %d -> %d, L4-L5 %d -> %d, '
              'L5-Bottom %d -> %d (laser microvias %s -> %s); still no through via in any SMD pad. USB_D_P / '
              'USB_D_N are unchanged.'
              % (len(rnets), andj(rnets), len(crem_t), len(crem_v), len(cadd_t), len(cadd_v),
                 '; '.join('%s %d tracks + %d vias out, %d tracks + %d vias in' % c for c in plan_counts),
                 format(S24['via_total'], ','), format(F['via_total'], ','),
                 sgeo['Top-Bottom'], n['Top-Bottom'], sgeo['Top-L2-GND'], n['Top-L2-GND'],
                 sgeo['L2-GND-L3-SIG'], n['L2-GND-L3-SIG'], sgeo['L3-SIG-L4-SIG'], n['L3-SIG-L4-SIG'],
                 sgeo['L4-SIG-L5-VCC3V3'], n['L4-SIG-L5-VCC3V3'], sgeo['L5-VCC3V3-Bottom'], n['L5-VCC3V3-Bottom'],
                 format(suvia, ','), format(uvia, ',')))
    L += wrap('Solder mask and paste: the openings moved with their pads; no mask, drill or clearance rule changed. '
              'With the smaller Bottom land, the JP3 / JP4 Bottom mask openings are now %.3f mm (Rev 2: %.3f mm): '
              'the %.2f mm land plus the unchanged %.3f mm expansion per side; their Top openings stay %.3f mm. '
              'Every mask web is still at least the %.2f mm minimum (measured on the board).'
              % (jp_open[('now', 'Bottom')][0], jp_open[('rev2', 'Bottom')][0], JP_BOTTOM_LAND, jp_exp,
                 jp_open[('now', 'Top')][0], SM['rule']))
    L += wrap('Silkscreen: the top title "%s" at (%.2f, %.2f) is now "%s" at (%.2f, %.2f), and the bottom '
              'silkscreen carries "%s" at (%.2f, %.3f) (mirrored, so that it reads from the bottom side). The '
              'designators %s are no longer printed. J1\'s pin-1 dot moved with J1 (above).'
              % (OLD_TITLE, OLD_TITLE_XY[0], OLD_TITLE_XY[1], TITLE, TITLE_XY[0], TITLE_XY[1], BOTTOM_TITLE,
                 BOTTOM_TITLE_XY[0], BOTTOM_TITLE_XY[1], andj(sorted(DESIGNATORS_HIDDEN, key=natkey))))
    file_order = ['.GTL', '.G1', '.G2', '.G3', '.G4', '.GBL', '.GTS', '.GBS', '.GTO', '.GBO', '.GTP', '.GBP', '.GM',
                  '-RoundHoles.TXT', '-SlotHoles.TXT', '-RoundHoles.TX3', '-RoundHoles.TX6', '-RoundHoles.TX7',
                  '-RoundHoles.TX9', '-RoundHoles.TX10', '.LDP', '.DRR']
    in_order = lambda names: sorted((x.replace(BASE, '') for x in names), key=file_order.index)  # noqa: E731
    L += wrap('Changed against the %s package: %s. Unchanged: %s (%s), the stack-up and every hole size.'
              % (PREV_RELEASE, ', '.join(in_order(EXPECTED_CHANGED)), ', '.join(in_order(unchanged)),
                 ', '.join(UNCHANGED_WHAT[x] for x in in_order(unchanged))))
    L += wrap('Everything else is the %s board: U2 FT2232HQ in QFN-64 with its 0.035 mm mask rule, the micro-USB X1 '
              'with its plated slots, the X2 header holes, the side-entry X4, the push-push microSD X3 with its card '
              'opening at the %s edge, the 0201 SDRAM series resistors, the USB pair.' % (PREV_RELEASE, x3_dir))
    # via-in-pad delta by SITE (pad + via position): the VIA-IN-PAD 'new pads' sentence compares pad names only, so a
    # site that moved on a pad that already had one would not show as changed there
    vkey = lambda e: (e['ref'], e['pad'], round(e['via_x'], 3), round(e['via_y'], 3))  # noqa: E731
    vip_now, vip_was = {vkey(e) for e in F['via_in_pad']}, {vkey(e) for e in S24['via_in_pad']}
    cnt_now = collections.Counter(k[:2] for k in vip_now)
    cnt_was = collections.Counter(k[:2] for k in vip_was)
    vgroups = collections.OrderedDict()
    for rp in sorted({k[:2] for k in vip_now ^ vip_was}, key=lambda rp: (natkey(rp[0]), rp[1])):
        o, nw = cnt_was[rp], cnt_now[rp]
        vgroups.setdefault((rp[0], o, nw), []).append(rp[1])
    vparts = []
    for (ref, o, nw), pads in vgroups.items():
        name = '%s-%s' % (ref, '/'.join(pads))
        each = ' each' if len(pads) > 1 else ''
        vparts.append('%s %s' % (name, 'moved' if o == nw else
                                 'new, %d site%s%s' % (nw, 's' if nw > 1 else '', each) if o == 0 else
                                 'removed' if nw == 0 else '%d -> %d%s, at new positions' % (o, nw, each)))
    vflags = ('hole_centre_in_pad', 'land_inside_pad', 'hole_inside_pad', 'overlap')
    was_by = {vkey(e): e for e in S24['via_in_pad']}
    for e in F['via_in_pad']:
        o = was_by.get(vkey(e))
        if o and any(o[f] != e[f] for f in vflags):
            where = lambda x: 'in the pad' if x['hole_inside_pad'] else 'on the pad edge'  # noqa: E731
            vparts.append('%s-%s pad moved under its unchanged via (hole %s -> %s)'
                          % (e['ref'], e['pad'], where(o), where(e)))
    tang_was, tang_now = S24['through_via_lands_abutting_smd_pads'], F['through_via_lands_abutting_smd_pads']
    L += wrap('Via-in-pad against the %s release: %d -> %d sites (VIA-IN-PAD table): %s. Through-via lands tangent '
              'to a same-net SMD pad: %d -> %d vias (%d -> %d pad contacts). Please review every via-in-pad site of '
              'this board and do not reuse a review of a Fab B Rev 2 or Rev 3 package.'
              % (PREV_RELEASE, len(vip_was), len(vip_now),
                 '; '.join(vparts) or 'no site added, removed or moved',
                 len({(e['x'], e['y']) for e in tang_was}), len({(e['x'], e['y']) for e in tang_now}),
                 len(tang_was), len(tang_now)))
    A('')
    A('BOARD')
    A('Finished outline: %.2f mm x %.2f mm (%.2f x %.2f in; rectangle, from the GM profile)'
      % (w, h, w / 25.4, h / 25.4))
    A('Finished thickness: 1.60 mm +/-0.16 mm')
    A('Material: Shengyi S1000-2M, Tg 180')
    A('Surface finish: ENIG')
    A('Solder mask: green')
    A('Silkscreen: white')
    A('Layer order (PcbDoc layer names):')
    for i, (nm, use) in enumerate(zip(F['layer_order'], ['signal/components', 'GND plane polygon', 'signal', 'signal',
                                                         'VCC3V3 plane polygon', 'signal/components'])):
        A('  L%d  %-13s %s' % (i + 1, nm, use))
    A('')
    tw = F['track_min_width_by_layer']
    L += wrap('The L2 and L5 Gerbers are positive signal-layer polygon plots, not negative plane files. Minimum '
              'designed trace width is %.4f mm (3 mil), used on %s. Minimum designed copper spacing is 0.09 mm '
              '(global clearance rule; the measured minimum on the board is %.2f mm). Rule-specific clearances: '
              'SDRAM nets on L3/L4 0.10 mm, SDRAM-CLK on L3/L4 0.20 mm, L2/L5 planes to through vias 0.175 mm, '
              'X1 to the L5 plane 0.10 mm. Do not globally resize copper without approval.'
              % (F['track_min_width_routed'], ', '.join(k for k, v in tw.items() if v and abs(v - F['track_min_width_routed']) < 1e-4),
                 F['min_spacing_track_to_other_copper']['gap']))
    A('')
    A('STACK (AS AGREED WITH PCBWAY ENGINEERING FOR THE PREVIOUS HDI ZULU A7 BOARD)')
    A('Please build the same construction:')
    A('')
    for row in [('Layer/material', 'Thickness'), ('L1 copper', 'per PCBWay stack (outer foil + plating)'),
                ('3313 prepreg, L1-L2', '0.1015 mm'), ('L2 copper', '0.5 oz base, plated to 0.018 mm'),
                ('1080 prepreg, L2-L3', '0.0713 mm'), ('L3 copper', '0.5 oz'), ('Core, L3-L4', '1.065 mm'),
                ('L4 copper', '0.5 oz'), ('1080 prepreg, L4-L5', '0.0711 mm'),
                ('L5 copper', '0.5 oz base, plated to 0.018 mm'), ('3313 prepreg, L5-L6', '0.1015 mm'),
                ('L6 copper', 'per PCBWay stack (outer foil + plating)')]:
        A('  %-34s %s' % row)
    A('')
    L += wrap('Inner copper is 0.5 oz; do not substitute 1 oz without confirming that every 0.0762 mm trace and '
              '0.09 mm space remains manufacturable. If anything in the construction must change, return it for '
              'written approval first.')
    A('')
    A('HDI CONSTRUCTION')
    A('The drill data requires a symmetric two-step sequential buildup:')
    A('  Top -> L2       0.15 mm laser microvia')
    A('  L2 -> L3        0.15 mm laser microvia')
    A('  L3 -> L4        0.15 mm mechanically drilled buried via')
    A('  L4 -> L5        0.15 mm laser microvia')
    A('  L5 -> Bottom    0.15 mm laser microvia')
    A('  Top -> Bottom   0.20 mm plated through via')
    A('')
    L += wrap('Adjacent-layer laser microvias are stacked at common XY locations. Fill and planarize the receiving '
              'microvias and buried vias before the next buildup step. Confirm the complete lamination and '
              'fill/cap process in the CAM response.')
    A('')
    L += wrap('There is NO L2-L5 drill in this data. At %d XY sites an L2-L3 microvia, an L3-L4 buried via and an '
              'L4-L5 microvia coincide (%d of them also carry Top-L2 and L5-Bottom microvias, i.e. full '
              'Top-to-Bottom stacks). These are three separate drills (TX7, TX3, TX9) stacked on filled vias, '
              'exactly as drawn. Please keep them as separate drills; do not merge them into an L2-L5 drill.'
              % (F['stacked_L2_L5_sites'], F['stacked_L2_L5_full_top_bottom']))
    A('')
    A('VIA GEOMETRY AND DRILL COUNTS (PcbDoc and drill files agree)')
    A('All hole sizes in this note and in the drill files are FINISHED (plated) sizes.')
    A('Laser microvias: 0.15 mm hole / 0.30 mm land')
    A('L3-L4 buried vias: 0.15 mm hole / 0.27 mm land')
    A('Signal through vias: 0.20 mm hole / 0.35 mm land')
    A('')
    A('  Top -> Bottom signal through vias:   %d   (RoundHoles.TXT, T02)' % n['Top-Bottom'])
    A('  Top -> L2 microvias:                 %d   (RoundHoles.TX6)' % n['Top-L2-GND'])
    A('  L2 -> L3 microvias:                  %d   (RoundHoles.TX7)' % n['L2-GND-L3-SIG'])
    A('  L3 -> L4 buried vias:                %d   (RoundHoles.TX3)' % n['L3-SIG-L4-SIG'])
    A('  L4 -> L5 microvias:                  %d   (RoundHoles.TX9)' % n['L4-SIG-L5-VCC3V3'])
    A('  L5 -> Bottom microvias:              %d   (RoundHoles.TX10)' % n['L5-VCC3V3-Bottom'])
    A('  Total laser-microvia records:      %s' % format(uvia, ','))
    A('  Total via objects:                 %s' % format(F['via_total'], ','))
    A('  Physical blind/buried XY sites:      %d' % F['physical_hdi_sites'])
    A('')
    A('Plated component holes, all in RoundHoles.TXT (Top-Bottom):')
    for hole in sorted(holes):
        if abs(hole - 0.6) < 1e-3:
            continue
        ps = holes[hole]
        tot = sum(p['count'] for p in ps)
        what = ', '.join('%s (%d)' % (p['ref'], p['count']) for p in ps)
        if all(p['ref'] == 'X1' for p in ps):
            land = float(x1['MH1']['top'].split(' x ')[0])
            what = 'X1 MH1/MH2 (USB connector shell pegs, %.2f mm round lands)' % land
        A('  %-6s mm x%-3d %s' % (('%.3f' % hole).rstrip('0').rstrip('.'), tot, what))
    A('There are no non-plated holes.')
    A('')
    A('X1 MOLEX 105017-0001 PLATED SLOTS')
    L += wrap('X1-MS1 and X1-MS2 are two plated, vertical 0.60 mm x 1.30 mm full-radius front shell slots '
              '(mating-face end). Their centres are (%.4f, %.4f) mm and (%.4f, %.4f) mm (unchanged from the %s '
              'release). The dedicated SlotHoles file uses a 0.60 mm tool over a 0.70 mm G85 centreline route to '
              'produce the 1.30 mm overall length.'
              % (x1['MS1']['x'], x1['MS1']['y'], x1['MS2']['x'], x1['MS2']['y'], PREV_RELEASE))
    A('Do not convert these slots to round holes or treat them as non-plated.')
    A('Slot lands: 1.11 x 1.81 mm oblong on Top and Bottom (0.255 mm ring),')
    A('0.90 x 1.60 mm oblong on L2-L5.')
    A('')
    A('VIA-IN-PAD (VIPPO REQUIRED)')
    by_span = vs['by_span']
    L += wrap('NO THROUGH VIA SITS IN ANY SMD PAD. None of the %d Top-Bottom 0.20 mm through vias has its land '
              'overlapping an SMD pad on either side, and every one of their drilled holes is at least %.3f mm '
              'outside every pad. %d through vias (%d pad contacts) have a land that ENDS ON the edge of a '
              'same-net SMD pad (gap within %.4f mm of zero in the design data, i.e. tangent; listed below); they '
              'are not via-in-pad sites and are plugged with the other through vias. Only microvias are in pads. '
              'This board has %d via sites whose land overlaps an SMD pad (%d pad contacts). At %d sites the drilled '
              'hole is inside the pad or crosses its edge; at %d only the land touches the pad. By via type: %d '
              'L5-Bottom microvias, %d Top-L2 microvias, %d through vias. The U2 exposed pad carries %d of the '
              'sites. The %s release had %d such sites; new pads '
              'with a site: %s; pads that no longer have one: %s.'
              % (n['Top-Bottom'], min(e['hole_to_pad_gap'] for e in abut) if abut else 0.075,
                 len({(e['x'], e['y']) for e in abut}), len(abut),
                 max(abs(e['land_to_pad_gap']) for e in abut) if abut else 0, vs['via_sites'], vs['entries'],
                 vs['hole_touches_pad'], vs['land_only'], by_span.get('L5-VCC3V3-Bottom', 0),
                 by_span.get('Top-L2-GND', 0), by_span.get('Top-Bottom', 0), len(ep), PREV_RELEASE,
                 P['via_in_pad_summary']['via_sites'], ', '.join('%s-%s' % rp for rp in new_sites) or 'none',
                 ', '.join('%s-%s' % rp for rp in gone_sites) or 'none'))
    if by_span.get('Top-Bottom', 0):
        raise SystemExit('via_in_pad_summary counts %d through vias in pads' % by_span['Top-Bottom'])
    if abut:
        A('Through-via lands tangent to a same-net SMD pad (not in the pad):')
        for e in sorted(abut, key=lambda e: (e['side'], e['pad'])):
            A('  %-6s %-7s %-8s via (%7.3f, %7.3f), hole %.3f mm outside the pad'
              % (e['side'], e['pad'], e['via_net'], e['x'], e['y'], e['hole_to_pad_gap']))
    multi = [c for c in F['via_in_pad_columns'] if len(c['spans_at_xy']) > 1]
    L += wrap('%d of these pad sites sit on a STACKED COLUMN: separate drills at one XY, exactly as drawn (the '
              '"Stack at XY" column below lists every drill at the site; %d of them are L2-L5 columns, %d full '
              'Top-to-Bottom stacks). Every microvia and buried via of these columns must be copper-filled and the '
              'in-pad microvia capped flat; do not replace a column with a through via.'
              % (len(multi), F['via_in_pad_columns_summary']['l2_l5_column_sites'],
                 F['via_in_pad_columns_summary']['full_top_bottom_sites']))
    L += wrap('Every one of the %d sites must be copper-filled and capped flat by plating (VIPPO / POFV), so the '
              'pads take paste normally and no solder wicks into a hole. Please confirm in the CAM response that '
              'all %d sites are filled and capped.' % (vs['via_sites'], vs['via_sites']))
    A('Stack key: T-2 Top-L2, 2-3 L2-L3, 3-4b L3-L4 buried, 4-5 L4-L5, 5-B L5-Bottom.')
    A('')
    A('  %-5s %-4s %-6s %-12s %-14s %-12s %-17s %s' % ('Ref', 'Pad', 'Side', 'Via', 'Net', 'Hole vs pad', 'Via centre (mm)', 'Stack at XY'))
    for e in sorted(vip, key=lambda e: (natkey(e['ref']), e['pad'].zfill(3), e['via_x'])):
        rel = 'hole in pad' if e['hole_inside_pad'] else ('hole on edge' if e['hole_touches_pad'] else 'land only')
        spans = cols.get((e['ref'], e['pad'], round(e['via_x'], 3), round(e['via_y'], 3)), [e['span']])
        st = '+'.join(SPAN_SHORT[s] for s in sorted(spans, key=SPAN_ORDER.index))
        A('  %-5s %-4s %-6s %-12s %-14s %-12s (%7.3f, %7.3f) %s' % (e['ref'], e['pad'], e['layer'], VIA_NAME[e['span']],
                                                                  e['via_net'], rel, e['via_x'], e['via_y'], st))
    A('')
    A('VIA TENTING, RINGS AND SPACING')
    vias_reached = sorted({(round(e['x'], 3), round(e['y'], 3)) for s, e in reach})
    L += wrap('Every via that is not listed under VIA-IN-PAD is tented on both sides: no GTS/GBS opening is centred '
              'on a via and no mask opening reaches any via hole. However, the mask opening of a neighbouring '
              'same-net SMD pad overlaps or touches part of the land of %d through vias (%d via/opening contacts) '
              'and of %d microvias not in pads, so those lands are partly bare:'
              % (len(vias_reached), len(reach), len({(e['x'], e['y'], s) for s in ('Top', 'Bottom') for e in mv[s]})))
    A('Through vias:')
    for s, e in sorted(reach, key=lambda r: (r[1]['hole_margin'], r[0], r[1]['x'])):
        A('  %-6s via (%7.3f, %7.3f) %-15s opening %-7s hole margin %.3f mm, copper gap to it %.3f mm%s'
          % (s, e['x'], e['y'], e['via_net'], e['opening_pad'], e['hole_margin'], e['copper_gap'],
             '' if e['contact'] == 'overlap' else ' (%s)' % e['contact']))
    A('Microvias (not in a pad; "stacked" = an adjacent drill sits under it):')
    for s in ('Top', 'Bottom'):
        for e in mv[s]:
            A('  %-6s %-11s (%7.3f, %7.3f) %-9s opening %-7s hole margin %.3f mm, copper gap to it %.3f mm%s'
              % (s, VIA_NAME[e['span']], e['x'], e['y'], e['via_net'], e['opening_pad'], e['hole_margin'],
                 e['copper_gap'], ', stacked' if e['stacked'] else ''))
    L += wrap('PLEASE PLUG ALL %d THROUGH VIAS (resin- or copper-filled, IPC-4761 type VI or VII), so that mask '
              'registration cannot expose an open hole beside a pad, and state the method in the CAM response. '
              'PLEASE FILL AND CAP ALL %s MICROVIAS AND ALL %d BURIED VIAS. That includes the %d microvias that '
              'carry no stack (%d Top-L2, %d L5-Bottom, %d L2-L3, %d L4-L5; %d of them are not in a pad), which the '
              'stacking alone would not require to be filled.'
              % (n['Top-Bottom'], format(uvia, ','), n['L3-SIG-L4-SIG'],
                 uns['top_l2'] + uns['l5_bottom'] + uns['l2_l3'] + uns['l4_l5'], uns['top_l2'], uns['l5_bottom'],
                 uns['l2_l3'], uns['l4_l5'], uns['not_in_pads']))
    A('Annular rings as drawn: laser microvias 0.075 mm (0.15/0.30), L3-L4 buried')
    A('vias 0.06 mm (0.15/0.27), through vias 0.075 mm (0.20/0.35).')
    L += wrap('Component holes: the smallest ring is %.3f mm, on the Bottom lands of JP3 / JP4 (%.3f mm hole, %.2f mm '
              'land; DNS positions, no part is soldered there; accept as drawn, do not enlarge: ENGINEERING '
              'QUESTION %d); every other component hole has at least %.3f mm (%s-%s, %s).'
              % (jp_ring, JP_HOLE, JP_BOTTOM_LAND, JP_EQ, ring_next[0], ring_next[1], ring_next[2],
                 {'Mid': 'inner layers'}.get(ring_next[3], ring_next[3])))
    A('Minimum hole-to-hole spacing (DRC rule): 0.24 mm.')
    L += wrap('The L3-L4 buried via is a 0.15 mm mechanical drill through the 1.065 mm core, aspect ratio about '
              '7.1:1. Please confirm this is acceptable, as on the previous HDI Zulu A7 board.')
    vst = F['via_stacks']
    L += wrap('Stacks on buried vias: %d L2-L3 microvias sit directly on L3-L4 buried vias and %d buried vias carry '
              'an L4-L5 microvia, so the buried vias must be filled and capped before the L2/L5 lamination.'
              % (vst['l2_l3_on_l3_l4_buried'], vst['l3_l4_buried_with_l4_l5']))
    A('')
    A('BGA')
    u1v = sorted((e for e in vip if e['ref'] == 'U1'), key=lambda e: (e['pad'][0], int(e['pad'][1:])))
    L += wrap('U1 is an XC7A35T in CPG236 (0.5 mm pitch, 0.225 mm round lands) on the Top side. It is the '
              'finest-pitch feature on the board. The mask is as drawn in GTS; the minimum mask web (DRC '
              'mask-sliver rule) is 0.10 mm. Do not enlarge the mask openings at U1 without approval.'
              + (' %d U1 lands carry a 0.30/0.15 mm Top-L2 laser microvia (%s; the %s release had %d); at %d of '
                 'them the hole touches the land. They are listed under VIA-IN-PAD and must be copper-filled and '
                 'capped flat like every via-in-pad site.'
                 % (len(u1v), ', '.join(e['pad'] for e in u1v), PREV_RELEASE,
                    sum(1 for e in P['via_in_pad'] if e['ref'] == 'U1'),
                    sum(1 for e in u1v if e['hole_touches_pad'])) if u1v else ''))
    A('')
    A('CONTROLLED IMPEDANCE')
    A('USB_D_P / USB_D_N: 90 ohm differential, +/-10 percent, on the agreed stack')
    A("above, with PCBWay's etch compensation.")
    A('Layer/reference: L1 Top, referenced to L2 GND')
    L += wrap('Drawn geometry: 0.15 mm trace / 0.15 mm pair gap (measured on the board: both nets %s mm wide and '
              '%.2f / %.2f mm long, %.2f mm of parallel run at a 0.15 mm gap; the rest is the breakout at X1 and '
              'U2, where the other coupled gaps are %.4f-%.4f mm; %s; the parallel run is the overlap of facing '
              'segments at exactly 0.15 mm). The pair is unchanged from the %s release.'
              % ('/'.join('%.2f' % x for x in F['usb_widths']['Top']), usb['USB_D_P'], usb['USB_D_N'], coupled,
                 min(other_gaps), max(other_gaps),
                 'no vias on the pair' if not F['usb_vias'] else '%d vias on the pair' % len(F['usb_vias']),
                 PREV_RELEASE))
    if F['usb_vias'] or abs(usb['USB_D_P'] - usb['USB_D_N']) > 0.001:
        raise SystemExit('the USB sentence says no vias and matched lengths: %s %s' % (F['usb_vias'], usb))
    L += wrap('This is the ONLY impedance-controlled structure. The SDRAM nets on L3/L4 are not impedance '
              'controlled; do not adjust them. If the target cannot be met by etch compensation alone, stop and '
              'request approval before changing the drawn geometry. Provide the final impedance calculation and, '
              'if included in the quotation, coupon results.')
    A('')
    A('PANEL')
    L += wrap('1 x 4 hybrid panel as approved for the previous HDI Zulu A7 board (%.2f x %.2f mm; this board is '
              '%.2f x %.2f mm, %.2f mm shorter along its long edges): 2 mm routed separators between the boards '
              '(long edges) and 5 mm V-cut rails on the two short ends, unless PCBWay proposes otherwise for '
              'approval. Do not V-score between boards: the micro-USB X1 overhangs the %s edge by %.2f mm and would '
              'hit the next board. Copper to the board edge, measured on the copper Gerbers: the L2 and L5 plane '
              'polygons %.3f mm from every edge; Top/L3/L4/Bottom copper at least %.3f mm from the long (north and '
              'south) edges, %.3f mm from the west short edge and %.3f mm from the east short edge (Top/Bottom; '
              'L3/L4 %.3f mm).'
              % (pw, ph, w, h, pw - w, x1_dir, x1_over, plane_edge,
                 min(min(cte[layer]['north'], cte[layer]['south']) for layer in sig),
                 min(cte[layer]['west'] for layer in sig), east_now, east_in))
    # 2026-12-11 independent review (fab-2): the planes may be pulled back along the two V-scored short edges only
    void_txt = ''
    for edge in ('west', 'east'):
        vs = [(pd, s) for pd, e, s in pz_voids if e == edge]
        if vs:
            strips = sorted(s for _, s in vs)
            void_txt += (', and at the %s edge %s mm wide strips of plane outside the clearance voids of %s'
                         % (edge, '%.3f' % strips[0] if strips[0] == strips[-1] else '%.3f-%.3f' % (strips[0], strips[-1]),
                            andj([pd for pd, _ in vs])))
    # 2026-12-11 recheck (N1): the strip a pull-back to P leaves beside each void is the void's measured distance from
    # the edge (plane margin + strip) minus P; at or below 0 the void opens to the new plane edge
    def after_pullback(pull):
        groups = collections.OrderedDict()
        for pd, edge, strip in pz_voids:
            left = round(pz_margin + strip - pull, 3)
            groups.setdefault(left if left > 0 else None, []).append(
                pd + (' (%s edge)' % edge if len({e for _, e, _ in pz_voids}) > 1 else ''))
        kept = ['%.3f mm (%s)' % (w, andj(pds))
                for w, pds in sorted((k, v) for k, v in groups.items() if k is not None)]
        return kept, groups.get(None)
    pull_txt = ''
    if pz_voids:
        for pd, edge, strip in pz_voids:
            if pz_margin + strip >= EDGE_ZONE:
                raise SystemExit('the clearance void of %s is %.3f mm from the %s edge, outside EDGE_ZONE'
                                 % (pd, pz_margin + strip, edge))
        parts = []
        for pull in (PULLBACK_MIN, EDGE_ZONE):
            kept, gone = after_pullback(pull)
            parts.append('at %.2f mm %s' % (pull, ' and '.join(
                (['the strips are left %s wide' % andj(kept)] if kept else [])
                + (['the voids of %s reach the new plane edge and no strip is left' % andj(gone)] if gone else []))))
        pull_txt = (' A pull-back narrows the plane strips beside those clearance voids: %s. Please remove any plane '
                    'sliver narrower than %.2f mm that a pull-back leaves beside a clearance void (let the void open '
                    'to the board edge there); do not leave a copper sliver.' % ('; '.join(parts), SLIVER_MIN))
    L += wrap('Within %.2f mm of the two V-scored short edges, L2 and L5 carry plane copper only (measured on G1 / '
              'G4): the plane polygon edge %.3f mm from each short edge%s. The nearest other L2 / L5 copper is '
              '%.3f mm from the west edge (%s) and %.3f mm from the east edge (%s). CAM may pull the L2 and L5 plane '
              'polygon edges back to %.2f-%.2f mm from the two V-scored short edges only; leave the plane edges '
              'along the long edges and all other copper as drawn.%s'
              % (EDGE_ZONE, pz_margin, void_txt, pz_near['west'][0], andj(pz_near['west'][1]), pz_near['east'][0],
                 andj(pz_near['east'][1]), PULLBACK_MIN, EDGE_ZONE, pull_txt))
    A('')
    A('ENGINEERING QUESTIONS (PLEASE ANSWER IN THE EQ)')
    # 2026-12-11 independent review (fab-1): the JP3 / JP4 Bottom ring, accept as drawn, do not pad up (measured above)
    jp_webs = sorted({round(x[4], 3) for x in jp_pairs})
    jp_cus = sorted({round(x[5], 3) for x in jp_pairs})
    jp_after = sorted({round(x[6], 3) for x in jp_pairs})
    rng = lambda v: '%.3f' % v[0] if v[0] == v[-1] else '%.3f-%.3f' % (v[0], v[-1])  # noqa: E731
    jp_power = {'GND', 'VCC3V3'} in [{x[1], x[3]} for x in jp_pairs]
    # 2026-12-11 recheck (N2): the ring PCBWay's CAM sees on its drill (finished hole + DRILL_ALLOWANCE), smallest first
    jp_drill_ring = sorted((JP_BOTTOM_LAND - (JP_HOLE + a)) / 2 for a in DRILL_ALLOWANCE)
    if not 0 < jp_drill_ring[0] <= jp_drill_ring[1] < jp_ring:
        raise SystemExit('drill-size ring arithmetic: %s against %.3f mm' % (jp_drill_ring, jp_ring))
    jp_q = ('JP3 / JP4 Bottom ring, %.3f mm BY DESIGN - please accept it as drawn and do NOT enlarge the Bottom land '
            'or its mask opening. JP3 and JP4 are DNS positions for pogo pins or flying leads: PCBWay never wave- or '
            'reflow-solders them, and no paste or part goes there. Each %.3f mm finished hole has a %s mm land on '
            'Top, %s mm on the inner layers and a %.2f mm land on Bottom (square on pin 1, round on pins 2-3) with a '
            '%.3f mm Bottom mask opening. No JP pin has a Bottom-layer track, so tangency or breakout of the hole on '
            'the Bottom land is acceptable. The %.3f mm ring is measured on the finished hole; your CAM computes the '
            'ring on its drill size (finished hole + %.2f-%.2f mm, a %.3f-%.3f mm drill), which gives about %.3f-%.3f '
            'mm on the %.2f mm Bottom land: that is accepted as well. The Bottom land is small on purpose: the Bottom mask webs to the '
            'neighbouring pads of other nets are only %s mm (copper gaps %s mm): %s. A Bottom land enlarged to '
            '%.2f mm (a %.3f mm / 8 mil ring) with the same %.3f mm mask expansion would cut those webs to %s mm, '
            'under the %.2f mm minimum, and remove the mask dam between the bare DNS land and the pasted bottom-side '
            'pads: a solder-bridge risk in the bottom reflow%s. If you cannot build it as drawn, please tell us in '
            'the EQ instead of changing it.'
            % (jp_ring, JP_HOLE, '/'.join('%.3f' % x for x in jp_top), '/'.join('%.3f' % x for x in jp_mid),
               JP_BOTTOM_LAND, jp_open[('now', 'Bottom')][0], jp_ring, DRILL_ALLOWANCE[0], DRILL_ALLOWANCE[1],
               JP_HOLE + DRILL_ALLOWANCE[0], JP_HOLE + DRILL_ALLOWANCE[1], jp_drill_ring[0], jp_drill_ring[1],
               JP_BOTTOM_LAND, rng(jp_webs), rng(jp_cus),
               ', '.join('%s %s / %s %s %.3f mm' % x[:5] for x in jp_pairs), jp_padup, PADUP_RING, jp_exp,
               rng(jp_after), SM['rule'], ', VCC3V3 to GND included' if jp_power else ''))
    for i, q in enumerate([
        'Component spacing below the 0.254 mm design target, all 0201 22 ohm resistors next to the TSOP-II-54 '
        'SDRAM U3 and the FPGA U1: (a) the south resistors R119-R126 sit 0.195-0.25 mm from U3\'s leads and '
        'overlap its IPC-7351B nominal courtyard by about 0.19 mm; (b) R129 and R130 (Top) are 0.26 mm pad to '
        'pad, mask web 0.16 mm, nominal courtyards overlapping by 0.04-0.07 mm; (c) R131 and R132 (Top) are '
        '0.2035 mm pad to pad, mask web 0.1035 mm, nominal courtyards overlapping by 0.127 mm. '
        'Can these be built and placed as drawn?',
        'Solder-mask cover over different-net copper: measured on GTS/GBS, the smallest mask cover between a '
        'track and another net\'s pad opening is %.3f mm, and %d track/opening pairs have under 0.044 mm (the '
        'tightest are listed below). Does your mask registration hold these, or may openings be reduced or '
        'corner-clipped there? Please do not change them without approval.'
        % (mc['min'], mc['under_0p044']),
        'Solder-mask openings on U2 (FT2232HQ, QFN-64): its pads use a 0.035 mm mask expansion instead of the '
        'board\'s 0.05 mm, so the web between the end pads of adjacent sides at each QFN corner (pads 1/64, '
        '16/17, 32/33, 48/49) is 0.127 mm against a 0.10 mm minimum. Can this be held? Please do not enlarge '
        'the U2 openings without approval.',
        'Projected hole overlaps: at %d places, vias of two different nets that share no copper layer overlap '
        'in plan view (%d of them exactly coaxial). Each pair is listed below by the two drills that overlap, '
        'net span (x, y) / net span (x, y), hole overlap; the other drills of each column sit at the same XY. '
        'Please confirm the sequential build accepts these as drawn.' % (len(proj), sum(1 for e in proj if e['centre_distance'] == 0)),
        'Confirm the via plugging method (see VIA TENTING), the panel and whether you pull the L2 / L5 plane edges '
        'back along the V-scored short edges (see PANEL).',
        jp_q]):
        if q is jp_q and i + 1 != JP_EQ:
            raise SystemExit('the JP3 / JP4 question is number %d, the note points at %d' % (i + 1, JP_EQ))
        first = wrap('%d. %s' % (i + 1, q), 73)
        L += [first[0]] + ['   ' + x for x in first[1:]]
        if q.startswith('Solder-mask cover'):
            for c in mc['worst']:
                A('     %-6s %-14s track vs %-7s (%s) opening: %.3f mm' % (c['side'], c['track_net'], c['opening_pad'],
                                                                         c['opening_net'] or 'no net', c['cover']))
        if q.startswith('Projected hole overlaps'):
            for e in proj:
                A('     %s %s (%.3f, %.3f) / %s %s (%.3f, %.3f), %.3f mm'
                  % (e['a_net'], SPAN_SHORT[e['a_span']], e['a_xy'][0], e['a_xy'][1],
                     e['b_net'], SPAN_SHORT[e['b_span']], e['b_xy'][0], e['b_xy'][1], e['hole_overlap']))
    A('')
    A('FILE MAP')
    for ext, what in [('GTL', 'L1 Top copper'), ('G1', 'L2 GND'), ('G2', 'L3 signal'), ('G3', 'L4 signal'),
                      ('G4', 'L5 VCC3V3'), ('GBL', 'L6 Bottom copper'), ('GTS', 'Top solder mask'),
                      ('GBS', 'Bottom solder mask'), ('GTO', 'Top silkscreen'), ('GBO', 'Bottom silkscreen'),
                      ('GTP', 'Top paste'), ('GBP', 'Bottom paste'), ('GM', 'Board profile')]:
        A('  %-34s %s' % ('%s.%s' % (BASE, ext), what))
    for f, what in [('-RoundHoles.TXT', 'Top-Bottom plated round holes'), ('-SlotHoles.TXT', 'Top-Bottom plated X1 slots'),
                    ('-RoundHoles.TX3', 'L3-L4 buried vias'), ('-RoundHoles.TX6', 'Top-L2 microvias'),
                    ('-RoundHoles.TX7', 'L2-L3 microvias'), ('-RoundHoles.TX9', 'L4-L5 microvias'),
                    ('-RoundHoles.TX10', 'L5-Bottom microvias'), ('.LDP', 'Drill-pair layer map'),
                    ('.DRR', 'Drill sizes and counts')]:
        A('  %-34s %s' % (BASE + f, what))
    A('')
    A('FINAL VERIFICATION')
    L += wrap('Altium DRC %s: %s warnings, %s rule violations. Un-routed nets, short circuits, every clearance '
              'rule, silkscreen, solder-mask sliver, net-antenna and component-body clearance checks report 0 '
              '(every part carries a 3D body at its datasheet maximum height; J1\'s 8.51 mm is the insulator height from '
              'DigiKey\'s parametric data). The board was saved at %s with no '
              'edit between the DRC run and the save.'
              % (drc_when, drc_w.group(1) if drc_w else '0', drc_v, pcb_t))
    A('Source MD5 %s.' % md5[:8])
    A('Gerbers (exported %s): metric RS-274X, 0.0001 mm coordinate resolution' % gerb_t)
    A('NC Drill (exported %s): metric Excellon 4:4, separate round/slot files,' % drill_t)
    A('G85 plated slots')
    A('Every drill hit was matched one-to-one against the PcbDoc via and pad')
    A('positions (0 missing, 0 extra in every drill file).')
    A('')
    A('This ZIP intentionally contains fabrication data only. Assembly BOM, CPL,')
    A('drawings and assembly instructions are supplied separately if assembly is')
    A('quoted.')
    text = '\n'.join(L) + '\n'
    text.encode('ascii')
    if names_order(text):
        raise SystemExit('the note would name an order number')
    os.makedirs(os.path.dirname(NOTE), exist_ok=True)
    open(NOTE, 'w', encoding='ascii', newline='\n').write(text)
    print('wrote', NOTE, len(L), 'lines')


if __name__ == '__main__':
    main()
