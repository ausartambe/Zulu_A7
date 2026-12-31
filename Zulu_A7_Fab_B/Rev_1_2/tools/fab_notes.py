# -*- coding: utf-8 -*-
"""Write the Zulu A7 Fab B Rev 3 PCBWay FAB NOTES from tools/fab_facts.json (Rev 2 history below; Rev 3 copy 2026-12-09).

    python tools/fab_facts.py      # measure the saved PcbDoc and the exported drill files first
    python tools/fab_notes.py      # -> fabrication/Zulu_A7_Fab_B_Rev_3_PCBWay_FAB_NOTES.txt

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
  * the outline must be the 69.85 x 25.40 mm rectangle and the silkscreen title 'ZULU A7 2.2' must be on Top Overlay
    exactly once;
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

FAB B REV 3 (2026-12-10, docs/rev3_layout.md): a new revision of the Fab B Rev 2 board as released on 2026-12-07
(md5 e7c1957d). X2 pins 10 and 30 moved back to x 26.67 (the four reserved positions are again between pins 9/10 and
29/30), X1 +2.54 mm east (its MH pegs and MS slots with it), X4 +2.00 mm east, LD6/R136 (Top) and R84/R86 (Bottom)
moved, the copper around them re-routed (tools/route/rev3/final_plan.json), and LD6/R84 got 1:1 solder-mask openings
(rules SolderMaskExpansion_LD6 / _R84 = 0 mm, tools/route/rev3/fix1/FIX1.md) so the webs to X1's pads hold the 0.10 mm
sliver rule. Top silkscreen title 'ZULU A7' at (38.00, 3.77); bottom silkscreen 'REV 2.6'. The note is a FIRST issue:
nothing of Rev 3 is superseded. Every change is measured against the Rev 2 2026-12-07 release: its fab_facts.json
(tools/fab_facts_rev2_2026-12-07.json, byte for byte), its parts, X1/X2 pads and free texts
(tools/route/rev3/release_rev2_2026-12-07_components.json, read from the released PcbDoc) and its fabrication
package (semantic compare). The 2026-11-11 history paragraphs (U2 QFN, X4, U10, R119-R134, LED port, X3, J1) are no
longer in the note: they are the Rev 2 note's. Refusals: the six moved parts and only them, no part added or removed,
X2 pads 10/30 at x 26.67, the titles on their layers exactly once, the 1:1 LD6/R84 openings in GTS/GBS, and the
changed exports equal to EXPECTED_CHANGED.

PARAMETER SYNC GATE (2026-12-10, review of the Rev 3 release): tools/rev3_x2_sch.py changed X2's MANF#/SPEC/NOTE and
X4's NOTE in the SchDocs and no ECO carried them to the PcbDoc, which still held Rev 2's text; nothing compared the
two. main() now refuses, before anything is written, while tools/param_sync_gate.py finds any component parameter or
comment of the PcbDoc that differs from the schematic (fix: Design > Update PCB Document, parameters only).

LD6 MOVE (2026-12-10 evening, owner's choice "LD6 only, keep U2"; tools/route/rev3/ld6/APPLY.md): LD6 moved west of
X1 to (27.875, 20.525) rot 0 (cathode east), R136 to (27.30, 21.42), and the FT-RXTX-LED / NetLD6_A / VCC3V3
hook-up was re-routed (tools/route/rev3/ld6/final/final_plan.json: 5 tracks + 6 vias out, 24 tracks + 4 vias in).
Still a first issue against the Rev 2 2026-12-07 release: the copper delta is now the two plans composed
(rev3_copper_delta(); it equals a direct diff of the Rev 2 copper and the saved board: 138 tracks / 34 vias out,
143 tracks / 49 vias in, 24 nets), the sliver model is the LD6 one, and LD6's narrowest mask web is now to C155
(so EQ 4 names each 1:1 opening's neighbour instead of saying both sit next to X1).
"""
import collections
import datetime
import hashlib
import json
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, HERE)
import sync_altium_read as R  # noqa: E402

OUT = os.path.join(ROOT, 'Imported zulu_a7.PrjPcb', 'Project Outputs for zulu_a7_fab_b')
PCB = os.path.join(ROOT, 'Imported zulu_a7.PrjPcb', 'zulu_a7_fab_b.PcbDoc')
NOTE = os.path.join(ROOT, 'fabrication', 'Zulu_A7_Fab_B_Rev_3_PCBWay_FAB_NOTES.txt')
DRC = os.path.join(OUT, 'Design Rule Check - zulu_a7_fab_b.drc')
# Fab B Rev 3 is measured against the Fab B Rev 2 release of 2026-12-07 (board md5 e7c1957d): that release's
# fab_facts.json (copied byte for byte from Rev_2/tools/fab_facts.json, md5 b0595a87), its parts / X1 + X2 pads / free
# silkscreen texts (read from the released PcbDoc, Rev_3/backups/zulu_a7_fab_b.PcbDoc.pre-rev3) and its package.
PREV_FACTS = os.path.join(HERE, 'fab_facts_rev2_2026-12-07.json')
PREV_COMPONENTS = os.path.join(HERE, 'route', 'rev3', 'release_rev2_2026-12-07_components.json')
PREV_RELEASE = 'Fab B Rev 2 2026-12-07'      # in the prose: "the Fab B Rev 2 2026-12-07 release"
PREV_DATE = '2026-12-07'
REV3_PLAN = os.path.join(HERE, 'route', 'rev3', 'final_plan.json')         # the copper plan applied 2026-12-10
# the LD6 move applied after it the same evening (on top of REV3_PLAN's result); the note composes the two
LD6_PLAN = os.path.join(HERE, 'route', 'rev3', 'ld6', 'final', 'final_plan.json')
# the Rev 2 2026-12-07 release copper (route_model extract of the released PcbDoc e7c1957d): main() requires the composed
# delta to equal a direct diff of this and SLIVER_MODEL (the saved board), tracks and vias as multisets
REV2_COPPER = os.path.join(HERE, 'route', 'rev3', 'prep', 'base_cur.json')
REV2_COPPER_MD5 = 'bb513e6c222d8b51413f0078f785af78'
FIX1_PLAN = os.path.join(HERE, 'route', 'rev3', 'fix1', 'fix1_plan.json')  # the LD6/R84 mask rules + LD6 -0.03 mm
# the saved board's copper model (tools/route_model.py, extracted after the LD6 move and checked MATCH by compare_saved
# against tools/route/rev3/ld6/final/final_plan.json; was route/rev3/fix1/model_saved_fix1.json), for the
# Gerber-calibrated mask-web measurement of tools/route/rev3/fix1/sliver.py; main() refuses it if LD6/R84 differ
SLIVER_MODEL = os.path.join(HERE, 'route', 'rev3', 'ld6', 'final', 'model_saved_ld6.json')
HEIGHTS = os.path.join(HERE, 'body_heights.json')
BASE = 'zulu_a7_fab_b'
RELEASE_NAME = 'Zulu A7 Fab B Rev 3'
# the release day, YYYY-MM-DD, the same in tools/fab_notes.py, tools/package_fabrication_release.py
# and tools/generate_jlcpcb_assembly.py. None makes every release tool refuse.
RELEASE_DATE = '2026-12-10'
# Rev 3 silkscreen: the top title (owner's choice: no revision number on top) and the revision on the bottom side
TITLE = 'ZULU A7'
TITLE_Y = 3.77
BOTTOM_TITLE = 'REV 2.6'
SILK_LABELS = ('U1', 'U4', 'R4', 'CHRG', 'LD0', 'LD6')   # the LED labels since the 2026-11-28 LED port
# the Fab B Rev 2 2026-12-07 fabrication package, to measure which exports changed (Rev 3 supersedes nothing: it is
# a different board; the copy in Rev_3/backups was moved there from Rev_3/fabrication when Rev 3 was released)
SUPERSEDED_PACKAGE = PREV_RELEASE
SUPERSEDED_ZIPS = [os.path.normpath(os.path.join(ROOT, '..', 'Rev_1_1', 'fabrication',
                                                 'Zulu_A7_Fab_B_Rev_2_PCBWay_Fabrication_%s.zip' % PREV_DATE)),
                   os.path.join(ROOT, 'backups', 'rev2_release_%s' % PREV_DATE, 'fabrication',
                                'Zulu_A7_Fab_B_Rev_2_PCBWay_Fabrication_%s.zip' % PREV_DATE)]
# the exports whose DATA differ from the Rev 2 2026-12-07 package (changed_since_superseded: Gerbers and drills
# compared semantically, the DRR without its date / run-time lines, the LDP without its PCB-path header), measured
# 2026-12-10: everything but the board profile (GM) and the drill-pair map (LDP).
EXPECTED_CHANGED = sorted(['zulu_a7_fab_b.GTL', 'zulu_a7_fab_b.G1', 'zulu_a7_fab_b.G2', 'zulu_a7_fab_b.G3',
                           'zulu_a7_fab_b.G4', 'zulu_a7_fab_b.GBL', 'zulu_a7_fab_b.GTS', 'zulu_a7_fab_b.GBS',
                           'zulu_a7_fab_b.GTO', 'zulu_a7_fab_b.GBO', 'zulu_a7_fab_b.GTP', 'zulu_a7_fab_b.GBP',
                           'zulu_a7_fab_b-RoundHoles.TXT', 'zulu_a7_fab_b-SlotHoles.TXT',
                           'zulu_a7_fab_b-RoundHoles.TX3', 'zulu_a7_fab_b-RoundHoles.TX6',
                           'zulu_a7_fab_b-RoundHoles.TX7', 'zulu_a7_fab_b-RoundHoles.TX9',
                           'zulu_a7_fab_b-RoundHoles.TX10', 'zulu_a7_fab_b.DRR'])
# the parts Rev 3 placed differently from the Rev 2 release, and nothing else (no part added or removed)
REV3_MOVED = ['LD6', 'R84', 'R86', 'R136', 'X1', 'X4']
# X2 pins 10 (CHAN7, top row) and 30 (CHAN20, bottom row): x 36.83 on Rev 2, 26.67 on Rev 3 (the Rev 1 arrangement)
X2_MOVED_PADS = {'10': 26.67, '30': 26.67}
# the 1:1 solder-mask openings (expansion 0, rules SolderMaskExpansion_LD6 / _R84): checked in GTS / GBS
ONE_TO_ONE_MASK = {'LD6': 'GTS', 'R84': 'GBS'}
X3_PATTERN = '3M-2908-05WB-MG'
# the 2026-12-07 Pmod order (docs/pmod_order.md): J1 pin n sits in the inner column (x 65.13, nearer the board centre)
# for n = 1-6 and in the edge column (x 67.67) for n = 7-12, row y = 19.05 - 2.54 * ((n - 1) % 6): pin 1 top inner
J1_INNER_X, J1_EDGE_X, J1_TOP_Y, J1_PITCH = 65.13, 67.67, 19.05, 2.54
J1_NETS = {'5': 'GND', '11': 'GND', '6': 'VCC3V3', '12': 'VCC3V3'}   # the rest are PMOD-<n>
BOARD_W, BOARD_H = 69.85, 25.40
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


def changed_since_superseded():
    """(changed, gto) -- the exported Gerber/drill files whose DATA differ from the superseded package's copies, and
    the top-silkscreen delta (removed ops, added ops) for the THIS ISSUE paragraph. Gerbers and drill files compare
    semantically (tools/cam_semantic_diff.py: apertures by shape, drill hits by size and XY), because Altium renumbers
    D-codes and re-orders drill paths between exports (2026-12-07: a text compare flagged the unchanged GBO, GTP and
    GBP); other files compare as text without Gerber G04 comments and the DRR's date and run-time lines."""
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
                         'history: the THIS ISSUE paragraph cannot be checked' % SUPERSEDED_PACKAGE)

    def data(name, raw):
        lines = raw.decode('latin-1').splitlines()
        if name.endswith('.DRR'):
            lines = [x for x in lines if not x.startswith(('NCDrill File Report For:', 'Total Processing Time'))]
        if name.endswith('.LDP'):   # its first line names the PcbDoc's folder (Rev_2 / Rev_3), not drill data
            lines = [x for x in lines if not x.startswith('Layer Pairs Export File for PCB:')]
        return [x for x in lines if not x.startswith('G04 ')]
    changed, gto = [], None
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
                if a != b:
                    changed.append(name)
            elif data(name, old) != data(name, new):
                changed.append(name)
    return changed, gto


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


def board_copper(path):
    """The PcbDoc's free tracks and vias (tools/fab_facts.read_board) in route_model's naming, for the copper checks."""
    import fab_facts
    names = {'Top': 'Top Layer', 'Bottom': 'Bottom Layer'}
    b = fab_facts.read_board(path)
    if any(t['poly'] not in (-1, 65535) for t in b['tracks']):
        raise SystemExit('the PcbDoc has polygon-owned tracks; board_copper() compares free tracks only')
    return {'tracks': [dict(net=t['net'] or '', layer=names.get(t['layer'], t['layer']), w=t['width'], x1=t['x1'],
                            y1=t['y1'], x2=t['x2'], y2=t['y2']) for t in b['tracks']],
            'vias': [dict(net=v['net'] or '', x=v['x'], y=v['y'], size=v['size'], hole=v['hole'],
                          span=[names.get(v['span'][0], v['span'][0]), names.get(v['span'][-1], v['span'][-1])])
                     for v in b['vias']]}


def rev3_copper_delta():
    """The copper change against the Rev 2 release: REV3_PLAN, then LD6_PLAN applied to its result. A later removal
    of an earlier addition cancels it, and so does a later addition of an earlier removal (copper put back); any other
    removal was Rev 2 copper. Returns (removed tracks, added tracks, removed vias, added vias, nets) as key lists."""
    first, second = json.load(open(REV3_PLAN)), json.load(open(LD6_PLAN))
    if second.get('moves') or first.get('moves'):
        raise SystemExit('a copper plan carries part moves; rev3_copper_delta() composes copper only')
    tk, vk = copper_track_key, copper_via_key
    rem_t, add_t = [tk(t) for t in first['remove']], [tk(t) for t in first['tracks']]
    rem_v, add_v = [vk(v) for v in first['remove_vias']], [vk(v) for v in first['vias']]
    for gone, came, rem, add, key in ((second['remove'], second['tracks'], rem_t, add_t, tk),
                                      (second['remove_vias'], second['vias'], rem_v, add_v, vk)):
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
        raise SystemExit('the composed Rev 3 copper delta removes and adds the same object')
    nets = sorted({k[0] for k in rem_t + add_t + rem_v + add_v}, key=natkey)
    return rem_t, add_t, rem_v, add_v, nets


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


def main():
    date = release_date()
    F = json.load(open(os.path.join(HERE, 'fab_facts.json')))
    P = json.load(open(PREV_FACTS))
    raw = open(PCB, 'rb').read()
    md5, sha = hashlib.md5(raw).hexdigest(), hashlib.sha256(raw).hexdigest().upper()
    if F['source']['md5'] != md5:
        raise SystemExit('fab_facts.json was measured on md5 %s, the board is %s: re-run fab_facts.py' % (F['source']['md5'], md5))
    # 2026-12-10 review: the Rev 3 release went out with the PcbDoc's X2/X4 parameters still Rev 2's (the SchDocs were
    # edited, no ECO followed); the board must carry the schematic's parameters and comments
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
    titles = [t for t in B['texts'] if t['comp'] is None and t['layer'] == 'TopOverlay' and t['text'] == TITLE]
    if len(titles) != 1:
        raise SystemExit('%d free %r texts on Top Overlay, expected 1' % (len(titles), TITLE))
    if abs(titles[0]['y'] - TITLE_Y) > 0.001:
        raise SystemExit('the title is at y %.3f mm, the note says %.2f' % (titles[0]['y'], TITLE_Y))
    # Rev 3: the revision is printed on the bottom silkscreen only, mirrored so that it reads from the bottom side
    btitles = [t for t in B['texts'] if t['comp'] is None and t['layer'] == 'BottomOverlay' and t['text'] == BOTTOM_TITLE]
    if len(btitles) != 1 or not btitles[0]['mirror']:
        raise SystemExit('free %r texts on Bottom Overlay %s; the note says one, mirrored'
                         % (BOTTOM_TITLE, [(round(t['x'], 2), round(t['y'], 2), t['mirror']) for t in btitles]))
    stale = sorted(t['text'] for t in B['texts'] if t['comp'] is None and re.match(r'ZULU A7 \d', t['text']))
    if stale:
        raise SystemExit('revision-numbered titles %s are still on the board; the note says the top title is %r'
                         % (stale, TITLE))
    # the X2 labels print signal names only (2026-11-24 silkscreen): refuse a printed pin number
    free_top = [t for t in B['texts'] if t['comp'] is None and t['layer'] == 'TopOverlay']
    numbered = sorted(t['text'] for t in free_top if re.match(r'\d+(\s|$)', t['text']))   # '21', '21 GND'; not '1V0'
    if numbered:
        raise SystemExit('free Top Overlay texts start with a pin number %s; the note says none is printed' % numbered)
    missing = [s for s in SILK_LABELS if sum(1 for t in free_top if t['text'] == s) != 1]
    if missing:
        raise SystemExit('free Top Overlay labels %s are not on the board exactly once' % missing)
    # J1 keeps the Pmod host order of the Rev 2 2026-12-07 release (docs/pmod_order.md); the note says it is unchanged
    j1 = {p['pad']: p for p in B['pads'] if p['ref'] == 'J1'}
    j1_bad = []
    for k in range(1, 13):
        q = j1.get(str(k))
        want = (J1_INNER_X if k <= 6 else J1_EDGE_X, J1_TOP_Y - J1_PITCH * ((k - 1) % 6), J1_NETS.get(str(k), 'PMOD-%d' % k))
        if q is None or abs(q['x'] - want[0]) > 0.005 or abs(q['y'] - want[1]) > 0.005 or q['net'] != want[2]:
            j1_bad.append((k, None if q is None else (round(q['x'], 3), round(q['y'], 3), q['net']), want))
        elif (q.get('shape') == 2) != (k == 1):     # 2 = rectangle: pin 1, and only pin 1, is square
            j1_bad.append((k, 'shape %s' % q.get('shape'), 'square' if k == 1 else 'not square'))
    if j1_bad or len(j1) != 12:
        raise SystemExit('J1 pads are not in the Pmod host order of the Rev 2 release (pad, board, expected): %s' % j1_bad)
    changed, _gto = changed_since_superseded()
    if sorted(changed) != EXPECTED_CHANGED:
        raise SystemExit('against the %s package the changed exports are %s; the note describes %s'
                         % (SUPERSEDED_PACKAGE, sorted(changed), EXPECTED_CHANGED))
    unchanged = sorted(n for n in os.listdir(OUT) if n.startswith(BASE) and n.split('.')[-1] in ('GM', 'LDP'))
    # X2: pins 10 and 30, and only they, moved to x 26.67 in their rows, nets unchanged
    prevc = json.load(open(PREV_COMPONENTS))
    if prevc['md5'] != 'e7c1957dae58028baa9ffde699cb468b':
        raise SystemExit('%s is not the Rev 2 2026-12-07 release board (md5 %s)' % (PREV_COMPONENTS, prevc['md5']))
    x2 = {p['pad']: p for p in B['pads'] if p['ref'] == 'X2'}
    x2_prev = {k.split('-', 1)[1]: v for k, v in prevc['pads'].items() if k.startswith('X2-')}
    if sorted(x2) != sorted(x2_prev):
        raise SystemExit('X2 pads %s, the %s release had %s' % (sorted(x2), PREV_RELEASE, sorted(x2_prev)))
    x2_moved = sorted((k for k in x2 if abs(x2[k]['x'] - x2_prev[k][0]) > 0.001 or abs(x2[k]['y'] - x2_prev[k][1]) > 0.001
                       or x2[k]['net'] != x2_prev[k][2]), key=int)
    if x2_moved != sorted(X2_MOVED_PADS, key=int) or any(
            abs(x2[k]['x'] - X2_MOVED_PADS[k]) > 0.001 or abs(x2[k]['y'] - x2_prev[k][1]) > 0.001
            or x2[k]['net'] != x2_prev[k][2] for k in x2_moved):
        raise SystemExit('X2 pads changed since the %s release: %s; the note says pins %s moved to x %s in their rows'
                         % (PREV_RELEASE, [(k, x2_prev[k], (round(x2[k]['x'], 3), round(x2[k]['y'], 3), x2[k]['net']))
                                           for k in x2_moved], sorted(X2_MOVED_PADS, key=int), X2_MOVED_PADS))

    def free_grid(pads, y):
        """the 2.54 mm grid positions of the X2 row at y (x 1.27 .. 59.69) that carry no pin"""
        xs = [round(q['x'], 2) for q in pads.values() if abs(q['y'] - y) < 0.01]
        return [round(1.27 + 2.54 * i, 2) for i in range(24) if all(abs(1.27 + 2.54 * i - x) > 0.01 for x in xs)]
    x2_prev_pads = {k: dict(x=v[0], y=v[1]) for k, v in x2_prev.items()}
    gaps = {row: (free_grid(x2_prev_pads, y), free_grid(x2, y)) for row, y in (('top', 24.13), ('bottom', 1.27))}
    if any(len(g[1]) != 4 or g[1] != [round(g[1][0] + 2.54 * i, 2) for i in range(4)] for g in gaps.values()):
        raise SystemExit('the X2 rows do not have one gap of four free positions: %s' % gaps)
    # LD6 and R84: 1:1 openings (rules SolderMaskExpansion_LD6 / _R84 = 0 mm), checked in the exported GTS / GBS
    import cam_semantic_diff as CSD
    one_to_one = {}
    for ref, layer in sorted(ONE_TO_ONE_MASK.items()):
        flashes = [o for o in CSD.gerber_ops(os.path.join(OUT, '%s.%s' % (BASE, layer))) if o[0] == 'flash']
        pads = [p for p in B['pads'] if p['ref'] == ref]
        for p in pads:
            hit = [o for o in flashes if abs(o[3] - p['x']) < 0.002 and abs(o[4] - p['y']) < 0.002]
            size = (sorted(float(v) for v in hit[0][2][1].split('X'))
                    if len(hit) == 1 and hit[0][2][0] == 'R' else None)
            if size is None or abs(size[0] - min(p['sx'], p['sy'])) > 0.0005 \
                    or abs(size[1] - max(p['sx'], p['sy'])) > 0.0005:
                raise SystemExit('%s-%s: %s flashes %s at the pad; the note says a 1:1 %.4f x %.4f mm opening'
                                 % (ref, p['pad'], layer, [o[2] for o in hit], p['sx'], p['sy']))
        one_to_one[ref] = (layer, len(pads), min(pads[0]['sx'], pads[0]['sy']), max(pads[0]['sx'], pads[0]['sy']))
    # the webs those openings leave, from the Gerber-calibrated sliver model (tools/route/rev3/fix1/sliver.py) of the
    # saved board; the model must carry LD6 / R84 where the board has them
    sys.path.insert(0, os.path.join(HERE, 'route', 'rev3', 'fix1'))
    import sliver
    SM = sliver.check(SLIVER_MODEL, pcb=PCB, limit=0.15, quiet=True)
    mpads = {(q['ref'], q['pad']): q for q in json.load(open(SLIVER_MODEL))['pads']}
    stale_model = [(p['ref'], p['pad']) for p in B['pads'] if p['ref'] in ONE_TO_ONE_MASK
                   and ((p['ref'], p['pad']) not in mpads or abs(mpads[(p['ref'], p['pad'])]['x'] - p['x']) > 0.001
                        or abs(mpads[(p['ref'], p['pad'])]['y'] - p['y']) > 0.001)]
    if stale_model or len(mpads) != len(B['pads']):
        raise SystemExit('%s is not the saved board (pads %d vs %d, LD6/R84 differ at %s): re-extract it'
                         % (SLIVER_MODEL, len(mpads), len(B['pads']), stale_model))
    below = [r for r in SM['rows'] if r[0] < SM['rule'] - sliver.EPS]
    if below:
        raise SystemExit('mask webs below the %.2f mm sliver rule: %s' % (SM['rule'], below[:5]))
    webs121 = {}
    for r in SM['rows']:
        for me, other in ((r[2], r[5]), (r[5], r[2])):
            ref = me.split('-')[0]
            if ref in ONE_TO_ONE_MASK and (ref not in webs121 or r[0] < webs121[ref][0]):
                webs121[ref] = (r[0], other, r[1])
    if sorted(webs121) != sorted(ONE_TO_ONE_MASK):
        raise SystemExit('no web under 0.15 mm found next to %s; the note quotes one for each'
                         % sorted(set(ONE_TO_ONE_MASK) - set(webs121)))
    dvb = F['drill_vs_board']
    if any(v.get('board_not_in_file') or v.get('file_not_on_board') for v in dvb.values()):
        raise SystemExit('drill files and board disagree: %s' % dvb)
    geo = {g['span']: g for g in F['via_geometry']}
    n = {s: geo[s]['count'] for s in geo}
    pgeo = {g['span']: g['count'] for g in P['via_geometry']}
    uvia = n['Top-L2-GND'] + n['L2-GND-L3-SIG'] + n['L4-SIG-L5-VCC3V3'] + n['L5-VCC3V3-Bottom']
    puvia = pgeo['Top-L2-GND'] + pgeo['L2-GND-L3-SIG'] + pgeo['L4-SIG-L5-VCC3V3'] + pgeo['L5-VCC3V3-Bottom']
    hits = F['drill_hits_per_tool']
    if hits['TXT']['02'] != n['Top-Bottom']:
        raise SystemExit('TXT T02 %s != through vias %s' % (hits['TXT']['02'], n['Top-Bottom']))
    out = F['board_outline']
    w, h = out['size_mm']
    if not out['gm_matches_pcb']:
        raise SystemExit('GM profile does not match the PcbDoc outline')
    if abs(w - BOARD_W) > 0.0005 or abs(h - BOARD_H) > 0.0005 or out['bbox_mm'][:2] != [0.0, 0.0]:
        raise SystemExit('outline %s is not the %.2f x %.2f mm rectangle at 0,0' % (out['bbox_mm'], BOARD_W, BOARD_H))
    holes = collections.defaultdict(list)
    for p in F['pad_holes']:
        holes[round(p['hole'], 3)].append(p)
    x1 = {p['pad']: p for p in F['x1_hole_pads']}
    vip, vs = F['via_in_pad'], F['via_in_pad_summary']
    cols = {(c['ref'], c['pad'], round(c['via_x'], 3), round(c['via_y'], 3)): c['spans_at_xy'] for c in F['via_in_pad_columns']}
    mask = F['mask_over_through_vias']
    reach = [(s, e) for s in ('Top', 'Bottom') for e in mask[s]['through_via_lands_reached']]
    if not mask['all_same_net'] or any(e['hole_margin'] < 0 for _, e in reach):
        raise SystemExit('a mask opening reaches a through-via hole or another net')
    usb = F['usb_track_length']
    coupled = F['usb_coupled_overlap_by_gap'].get('Top 0.1500', 0)
    other_gaps = [float(k.split()[1]) for k in F['usb_coupled_length_by_gap'] if not k.endswith(' 0.1500')]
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
    if added or removed or [m[0] for m in moved] != sorted(REV3_MOVED, key=natkey):
        raise SystemExit('against the %s release: moved %s, added %s, removed %s; the note says %s moved and nothing '
                         'was added or removed' % (PREV_RELEASE, [m[0] for m in moved], added, removed, REV3_MOVED))
    mv_by = {r: (a, b) for r, a, b in moved}
    x1_dx = mv_by['X1'][1][3] - mv_by['X1'][0][3]
    x4_dx = mv_by['X4'][1][3] - mv_by['X4'][0][3]
    if abs(mv_by['X1'][1][4] - mv_by['X1'][0][4]) > 0.001 or abs(mv_by['X4'][1][4] - mv_by['X4'][0][4]) > 0.001 \
            or x1_dx <= 0 or x4_dx <= 0:
        raise SystemExit('X1 / X4 did not move east only: %s %s' % (mv_by['X1'], mv_by['X4']))
    # X3's card-opening edge, from the connector mating gate (never typed: docs/x3_3m.md)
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
    S24 = P   # Rev 3 measures every delta against the Rev 2 2026-12-07 release facts
    sgeo = {g['span']: g['count'] for g in S24['via_geometry']}
    suvia = sgeo['Top-L2-GND'] + sgeo['L2-GND-L3-SIG'] + sgeo['L4-SIG-L5-VCC3V3'] + sgeo['L5-VCC3V3-Bottom']
    scte = S24['copper_to_edge']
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
    ep = [e for e in vip if e['ref'] == 'U2' and e['pad'] == 'EP']
    x4_2 = [e for e in vip if e['ref'] == 'X4' and e['pad'] == '2']

    crem_t, cadd_t, crem_v, cadd_v, rnets = rev3_copper_delta()
    if S24['via_total'] - len(crem_v) + len(cadd_v) != F['via_total']:
        raise SystemExit('Rev 2 vias %d - %d + %d != %d on the board: the composed copper plans are not the board'
                         % (S24['via_total'], len(crem_v), len(cadd_v), F['via_total']))
    # the composed plans must be exactly what changed between the Rev 2 release copper and the PcbDoc's own copper,
    # and SLIVER_MODEL (the mask-web measurement above) must carry that same copper
    if hashlib.md5(open(REV2_COPPER, 'rb').read()).hexdigest() != REV2_COPPER_MD5:
        raise SystemExit('%s is not the Rev 2 release extract (md5 %s)' % (REV2_COPPER, REV2_COPPER_MD5))
    board_cu = board_copper(PCB)
    if any(sum(x.values()) for x in direct_copper_delta(SLIVER_MODEL, board_cu)):
        raise SystemExit('%s does not carry the PcbDoc\'s copper: re-extract it (tools/route_model.py)' % SLIVER_MODEL)
    direct = direct_copper_delta(REV2_COPPER, board_cu)
    composed = tuple(collections.Counter(x) for x in (crem_t, cadd_t, crem_v, cadd_v))
    if direct != composed:
        raise SystemExit('the composed copper plans differ from the Rev 2 -> saved board diff: %s'
                         % ['%s %d vs %d' % (n, sum(d.values()), sum(c.values()))
                            for n, d, c in zip(('removed tracks', 'added tracks', 'removed vias', 'added vias'),
                                               direct, composed) if d != c])
    andj = lambda xs: xs[0] if len(xs) == 1 else ', '.join(xs[:-1]) + ' and ' + xs[-1]  # noqa: E731
    fmtp = lambda a, b: '%s (%.2f, %.2f) -> (%.2f, %.2f)%s' % (  # noqa: E731
        '', a[3], a[4], b[3], b[4], '' if abs(a[2] - b[2]) < 0.001 else ', rot %g -> %g' % (a[2], b[2]))
    px1 = {p['pad']: p for p in P['x1_hole_pads']}
    # free silkscreen texts by (layer, text, x, y): X2 labels such as 'GND' repeat on one layer, so a text that left
    # one position and appears at another is a moved label; a text gone or new on its layer is a changed title
    tkey = lambda layer, text, x, y: (layer, text, round(x, 3), round(y, 3))  # noqa: E731
    pt = collections.Counter(tkey(*t) for t in prevc['free_texts'])
    nt = collections.Counter(tkey(t['layer'], t['text'], t['x'], t['y']) for t in B['texts'] if t['comp'] is None)
    left, came = pt - nt, nt - pt
    names_left = collections.Counter(k[:2] for k in left.elements())
    names_came = collections.Counter(k[:2] for k in came.elements())
    tmoved = sorted(set(names_left) & set(names_came))
    tgone, tnew = sorted((names_left - names_came).elements()), sorted((names_came - names_left).elements())
    if any(names_left[k] != names_came[k] for k in tmoved) or [t for _, t in tgone] != ['ZULU A7 2.2'] or \
            sorted(t for _, t in tnew) != sorted([TITLE, BOTTOM_TITLE]):
        raise SystemExit('free silkscreen texts removed %s, added %s, moved %s; the note says only the title changed '
                         'and %r was added' % (tgone, tnew, tmoved, BOTTOM_TITLE))
    oldt = next(k for k in left if k[:2] == tgone[0])
    newt = next(k for k in came if k[:2] == ('TopOverlay', TITLE))
    bt = next(k for k in came if k[:2] == ('BottomOverlay', BOTTOM_TITLE))
    pusb = P['usb_track_length']
    pcoupled = P['usb_coupled_overlap_by_gap'].get('Top 0.1500', 0)
    rules_new = json.load(open(FIX1_PLAN))['mask_rules']
    if sorted(r['name'] for r in rules_new) != ['SolderMaskExpansion_LD6', 'SolderMaskExpansion_R84'] or \
            any(abs(r['expansion_mm']) > 1e-9 for r in rules_new):
        raise SystemExit('the Fix1 plan adds mask rules %s; the note says LD6 and R84 at 0 mm' % rules_new)

    L = []
    A = L.append
    A('%s - PCBWAY FABRICATION NOTES' % RELEASE_NAME.upper())
    A('Revision: %s  (top silkscreen title "%s", bottom silkscreen "%s"; Fab B Rev 2 reads "ZULU A7 2.2", '
      'Rev 1 "ZULU A7 2.0")' % (RELEASE_NAME, TITLE, BOTTOM_TITLE))
    A('Release date: %s' % date)
    A('PCB SHA-256: %s' % sha)
    A('Source: %s.PcbDoc (MD5 %s)' % (BASE, md5))
    A('')
    A('ORDER AND CAM GATE')
    L += wrap('This is a bare-board, six-layer, two-step sequential HDI release of the Zulu A7 Fab B Rev 3 board, '
              '%.2f x %.2f mm. Fab B Rev 3 is a new revision of the Fab B Rev 2 board (the %s package): same '
              'outline, stack, layer use and via types and sizes, and the same fabrication design rules except two '
              'new solder-mask rules (the pads of LD6 and R84 have 1:1 mask openings, 0 mm expansion; see '
              'ENGINEERING QUESTIONS). This is the first Rev 3 issue; it supersedes no Rev 3 data. Do not mix its '
              'files with any Fab B Rev 2 or Rev 1 package: the boards look alike but are different. What changed '
              '(see CHANGES FROM THE %s RELEASE): two X2 header holes, the micro-USB connector X1 with its plated '
              'slots, the battery header X4 and %s moved, the copper around them was re-routed, two solder-mask '
              'openings became 1:1, and the silkscreen title changed. The drill and via counts below are new. '
              'Microvias sit in SMD pads; NO through via sits in any SMD pad (see VIA-IN-PAD).'
              % (w, h, PREV_RELEASE, PREV_RELEASE, andj([r for r, _, _ in moved if r not in ('X1', 'X4')])))
    L += wrap('Route it to PCBWay HDI engineering/CAM review. Do not release fabrication as a standard six-layer '
              'prototype without confirming every blind/buried drill pair, the via-in-pad list and the '
              'ENGINEERING QUESTIONS below.')
    A('')
    A('CHANGES FROM THE %s RELEASE' % PREV_RELEASE)
    L += wrap('X2 header (2 x 20 positions on a 2.54 mm grid, %.3f mm plated holes, rows at y %.2f and %.2f mm): '
              'pin %s (top row) and pin %s (bottom row) moved from x %.2f to x %.2f, nets unchanged. The four '
              'grid positions of each row that carry no hole are now x %s (were x %s). Hole count and sizes are '
              'unchanged.'
              % (x2['10']['hole'], x2['10']['y'], x2['30']['y'], '10', '30', x2_prev['10'][0], x2['10']['x'],
                 ', '.join('%.2f' % x for x in gaps['top'][1]), ', '.join('%.2f' % x for x in gaps['top'][0])))
    L += wrap('X1 (micro-USB, Molex 105017-0001) moved %.2f mm east%s: its two 0.85 mm shell-peg holes MH1/MH2 '
              '(%.4f, %.4f) / (%.4f, %.4f) -> (%.4f, %.4f) / (%.4f, %.4f) and its two plated slots MS1/MS2 (see X1 '
              'PLATED SLOTS) moved with it; the micro-USB still overhangs the north edge. X4 (battery header) moved '
              '%.2f mm east%s. Parts placed differently (part centre, same footprint and side): %s.'
              % (x1_dx, fmtp(*mv_by['X1']), px1['MH1']['x'], px1['MH1']['y'], px1['MH2']['x'], px1['MH2']['y'],
                 x1['MH1']['x'], x1['MH1']['y'], x1['MH2']['x'], x1['MH2']['y'], x4_dx, fmtp(*mv_by['X4']),
                 '; '.join('%s%s (%s)' % (r, fmtp(a, b), b[1]) for r, a, b in moved)))
    L += wrap('Copper: %d nets were re-routed locally around the moved parts (%s); %d track segments and %d vias '
              'were removed and %d track segments and %d vias added. USB_D_P / USB_D_N follow X1: %.3f / %.3f -> '
              '%.3f / %.3f mm long, the 0.15 mm parallel run %.3f -> %.3f mm, same 0.15 mm width and gap on Top, '
              'no vias. Via objects %s -> %s: through vias %d -> %d, Top-L2 %d -> %d, L2-L3 %d -> %d, L3-L4 buried '
              '%d -> %d, L4-L5 %d -> %d, L5-Bottom %d -> %d (laser microvias %s -> %s); still no through via in any '
              'SMD pad.'
              % (len(rnets), andj(rnets), len(crem_t), len(crem_v), len(cadd_t),
                 len(cadd_v), pusb['USB_D_P'], pusb['USB_D_N'], usb['USB_D_P'], usb['USB_D_N'], pcoupled,
                 coupled, format(S24['via_total'], ','), format(F['via_total'], ','),
                 sgeo['Top-Bottom'], n['Top-Bottom'], sgeo['Top-L2-GND'], n['Top-L2-GND'],
                 sgeo['L2-GND-L3-SIG'], n['L2-GND-L3-SIG'], sgeo['L3-SIG-L4-SIG'], n['L3-SIG-L4-SIG'],
                 sgeo['L4-SIG-L5-VCC3V3'], n['L4-SIG-L5-VCC3V3'], sgeo['L5-VCC3V3-Bottom'], n['L5-VCC3V3-Bottom'],
                 format(suvia, ','), format(uvia, ',')))
    L += wrap('Solder mask: the openings of LD6 (Top, %d pads) and R84 (Bottom, %d pads) are 1:1 with their copper '
              '(%.2f x %.2f mm and %.2f x %.2f mm in GTS / GBS) instead of the board\'s 0.05 mm expansion, so that the '
              'webs to the neighbouring pads keep the 0.10 mm minimum (see ENGINEERING QUESTIONS). The other openings moved '
              'with their pads.'
              % (one_to_one['LD6'][1], one_to_one['R84'][1], one_to_one['LD6'][2], one_to_one['LD6'][3],
                 one_to_one['R84'][2], one_to_one['R84'][3]))
    L += wrap('Silkscreen: the top title "%s" at (%.2f, %.2f) is now "%s" at (%.2f, %.2f), and the bottom '
              'silkscreen carries "%s" at (%.2f, %.2f) (mirrored, so that it reads from the bottom side). The labels '
              '%s moved with their pins or LED (the LD6 cathode dot too).'
              % (oldt[1], oldt[2], oldt[3], TITLE, newt[2], newt[3], BOTTOM_TITLE, bt[2], bt[3],
                 andj(['"%s"' % t for _, t in tmoved])))
    file_order = ['.GTL', '.G1', '.G2', '.G3', '.G4', '.GBL', '.GTS', '.GBS', '.GTO', '.GBO', '.GTP', '.GBP', '.GM',
                  '-RoundHoles.TXT', '-SlotHoles.TXT', '-RoundHoles.TX3', '-RoundHoles.TX6', '-RoundHoles.TX7',
                  '-RoundHoles.TX9', '-RoundHoles.TX10', '.LDP', '.DRR']
    in_order = lambda names: sorted((x.replace(BASE, '') for x in names), key=file_order.index)  # noqa: E731
    L += wrap('Changed against the %s package: %s. Unchanged: %s (the board profile and the drill-pair map), the '
              'stack-up and the outline.' % (PREV_RELEASE, ', '.join(in_order(EXPECTED_CHANGED)),
                                              ', '.join(in_order(unchanged))))
    L += wrap('Everything else is the %s board: U2 FT2232HQ in QFN-64 with its 0.035 mm mask rule, the side-entry '
              'X4, the push-push microSD X3 with its card opening at the %s edge, the Pmod header J1 in the host '
              'order with its pin-1 dot, the 0201 SDRAM series resistors.' % (PREV_RELEASE, x3_dir))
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
              'this board and do not reuse a review of a Fab B Rev 2 package.'
              % (PREV_RELEASE, len(vip_was), len(vip_now),
                 '; '.join(vparts) or 'no site added, removed or moved',
                 len({(e['x'], e['y']) for e in tang_was}), len({(e['x'], e['y']) for e in tang_now}),
                 len(tang_was), len(tang_now)))
    A('')
    A('BOARD')
    A('Finished outline: %.2f mm x %.2f mm (rectangle, from the GM profile)' % (w, h))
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
              '(mating-face end). Their centres are (%.4f, %.4f) mm and (%.4f, %.4f) mm (moved %.2f mm east with '
              'X1 from the %s release). The dedicated SlotHoles file uses a 0.60 mm tool over a 0.70 mm G85 '
              'centreline route to produce the 1.30 mm overall length.'
              % (x1['MS1']['x'], x1['MS1']['y'], x1['MS2']['x'], x1['MS2']['y'], x1['MS1']['x'] - px1['MS1']['x'],
                 PREV_RELEASE))
    if any(abs((x1[k]['x'] - px1[k]['x']) - x1_dx) > 0.001 or abs(x1[k]['y'] - px1[k]['y']) > 0.001
           for k in ('MS1', 'MS2', 'MH1', 'MH2')):
        raise SystemExit('the X1 holes did not move with X1 (%.3f mm east): %s -> %s' % (x1_dx, px1, x1))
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
              'segments at exactly 0.15 mm). X1 moved %.2f mm east, so the pair is %.3f mm longer than in the %s '
              'release (%.3f mm); width, gap, layer and reference are unchanged.'
              % ('/'.join('%.2f' % x for x in F['usb_widths']['Top']), usb['USB_D_P'], usb['USB_D_N'], coupled,
                 min(other_gaps), max(other_gaps),
                 'no vias on the pair' if not F['usb_vias'] else '%d vias on the pair' % len(F['usb_vias']),
                 x1_dx, usb['USB_D_P'] - pusb['USB_D_P'], PREV_RELEASE, pusb['USB_D_P']))
    if F['usb_widths'] != P['usb_widths'] or F['usb_vias'] or P['usb_vias'] or \
            abs(usb['USB_D_P'] - usb['USB_D_N']) > 0.001:
        raise SystemExit('the USB sentence says same width, no vias and matched lengths: %s %s %s'
                         % (F['usb_widths'], F['usb_vias'], usb))
    L += wrap('This is the ONLY impedance-controlled structure. The SDRAM nets on L3/L4 are not impedance '
              'controlled; do not adjust them. If the target cannot be met by etch compensation alone, stop and '
              'request approval before changing the drawn geometry. Provide the final impedance calculation and, '
              'if included in the quotation, coupon results.')
    A('')
    A('PANEL')
    sig = [l for l in cte if l not in ('L2-GND', 'L5-VCC3V3')]
    L += wrap('1 x 4 hybrid panel as approved for the previous HDI Zulu A7 board (the same %.2f mm outline): 2 mm '
              'routed separators between the boards (long edges) and 5 mm V-cut rails on the two short ends, unless '
              'PCBWay proposes otherwise for approval. Do not V-score between boards: the micro-USB X1 overhangs the '
              '%s edge by %.2f mm and would hit the next board. Copper to the board '
              'edge, measured on the copper Gerbers: the L2 and L5 plane polygons %.3f mm from every edge; '
              'Top/L3/L4/Bottom copper %.3f mm from the long (north and south) edges, %.3f mm from the west short '
              'edge and %.3f mm from the east short edge.'
              % (w, x1_dir, x1_over, min(min(cte[l].values()) for l in ('L2-GND', 'L5-VCC3V3')),
                 min(min(cte[l]['north'], cte[l]['south']) for l in sig), min(cte[l]['west'] for l in sig),
                 min(cte[l]['east'] for l in sig)))
    A('')
    A('ENGINEERING QUESTIONS (PLEASE ANSWER IN THE EQ)')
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
        'Solder-mask openings on LD6 (Top) and R84 (Bottom), new in Fab B Rev 3: their pads use a 0 mm mask '
        'expansion, i.e. the GTS/GBS openings are 1:1 with the copper (LD6 %.2f x %.2f mm, R84 %.2f x %.2f mm), '
        'because each sits next to another part\'s pads (LD6 by %s, R84 by %s), where the board\'s 0.05 mm '
        'expansion would leave a mask web under the 0.10 mm minimum. As drawn the narrowest web is %.4f mm at LD6 (to %s, %s) and %.4f mm at R84 (to %s, %s). '
        'Can these 1:1 openings and webs be held? Please do not enlarge the LD6 or R84 openings without approval, '
        'and do not remove the webs (no gang opening).'
        % (one_to_one['LD6'][2], one_to_one['LD6'][3], one_to_one['R84'][2], one_to_one['R84'][3],
           webs121['LD6'][1].split('-')[0], webs121['R84'][1].split('-')[0], webs121['LD6'][0], webs121['LD6'][1], webs121['LD6'][2], webs121['R84'][0], webs121['R84'][1],
           webs121['R84'][2]),
        'Projected hole overlaps: at %d places, vias of two different nets that share no copper layer overlap '
        'in plan view (%d of them exactly coaxial). Each pair is listed below by the two drills that overlap, '
        'net span (x, y) / net span (x, y), hole overlap; the other drills of each column sit at the same XY. '
        'Please confirm the sequential build accepts these as drawn.' % (len(proj), sum(1 for e in proj if e['centre_distance'] == 0)),
        'Confirm the via plugging method (see VIA TENTING) and the panel (see PANEL).']):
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
