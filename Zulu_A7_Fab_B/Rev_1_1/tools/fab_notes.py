# -*- coding: utf-8 -*-
"""Write the Zulu A7 Fab B Rev 2 PCBWay FAB NOTES from tools/fab_facts.json (2026-11-20, the no-PMOD sync).

    python tools/fab_facts.py      # measure the saved PcbDoc and the exported drill files first
    python tools/fab_notes.py      # -> fabrication/Zulu_A7_Fab_B_Rev_2_PCBWay_FAB_NOTES.txt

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
NOTE = os.path.join(ROOT, 'fabrication', 'Zulu_A7_Fab_B_Rev_2_PCBWay_FAB_NOTES.txt')
DRC = os.path.join(OUT, 'Design Rule Check - zulu_a7_fab_b.drc')
PREV_FACTS = os.path.join(HERE, 'fab_facts_rev2_2026-11-11.json')
# the facts of the board the 2026-12-03 package was built from (4731c5d2, tools/fab_facts.json at origin/master
# 39411a8), for the 2026-12-07 THIS ISSUE counts. Earlier: fab_facts_rev2_2026-11-28.json for the 2026-12-03 issue,
# fab_facts_rev2_2026-11-24.json for the 2026-11-28 issue.
SUPERSEDED_FACTS = os.path.join(HERE, 'fab_facts_rev2_2026-12-03.json')
X3_PLAN = os.path.join(HERE, 'route', 'x3_3m', 'final_plan.json')   # the copper plan applied on 2026-12-03
PMOD_PLAN = os.path.join(HERE, 'route', 'pmod_order', 'plan.json')   # the copper plan applied on 2026-12-07
PREV_COMPONENTS = os.path.join(HERE, 'route', 'sync_altium', 'release_2026-11-11_components.json')
HEIGHTS = os.path.join(HERE, 'body_heights.json')
BASE = 'zulu_a7_fab_b'
RELEASE_NAME = 'Zulu A7 Fab B Rev 2'
# the release day, YYYY-MM-DD, the same in tools/fab_notes.py, tools/package_fabrication_release.py
# and tools/generate_jlcpcb_assembly.py. None makes every release tool refuse.
RELEASE_DATE = '2026-12-07'
TITLE = 'ZULU A7 2.2'
# the 2026-11-24 silkscreen issue: the title's y (mm) and the free labels it added (main() checks them on the board)
TITLE_Y = 3.77
SILK_LABELS = ('U1', 'U4', 'R4', 'CHRG', 'LD0', 'LD6')   # the LED labels since the 2026-11-28 LED port
# the package this issue supersedes (2026-12-07 Pmod order: the 2026-12-03 X3 package): in fabrication/ until
# the release moves it to backups/ under the _pmod-order_superseded name (backups/ is not in git: restore it from git
# history). Earlier: the 2026-12-03 issue superseded the 2026-11-28 package (_x3-swap_superseded), which superseded
# the 2026-11-24 package (_led-port_superseded), which superseded the 2026-11-20 pin-1-dot package
# (_silk-swap_superseded).
SUPERSEDED_PACKAGE = '2026-12-03'
SUPERSEDED_ZIPS = [os.path.join(ROOT, 'fabrication', 'Zulu_A7_Fab_B_Rev_2_PCBWay_Fabrication_%s.zip'
                                % SUPERSEDED_PACKAGE),
                   os.path.join(ROOT, 'backups', 'Zulu_A7_Fab_B_Rev_2_PCBWay_Fabrication_%s_pmod-order_superseded.zip'
                                % SUPERSEDED_PACKAGE)]
# the exports whose DATA differ from the superseded package (changed_since_superseded: Gerbers and drills compared
# semantically, the DRR without its date / run-time lines). 2026-12-07 Pmod order, measured: all six copper layers,
# both solder masks (only J1's square pin-1 opening moved, 65.13/6.35 -> 65.13/19.05, docs/pmod_order.md), all six
# round-hole drill files and the DRR changed; with the J1 pin-1 dot added the same day after the review, the GTO too
# (one 0.40 mm dot, checked below). The bottom silkscreen, both pastes, GM, SlotHoles.TXT and the LDP did not.
# (2026-12-03 X3 swap: the copper, GTS, GBS, GTO, GTP, GBP, GM and the drill files.)
EXPECTED_CHANGED = sorted(['zulu_a7_fab_b.GTL', 'zulu_a7_fab_b.G1', 'zulu_a7_fab_b.G2', 'zulu_a7_fab_b.G3',
                           'zulu_a7_fab_b.G4', 'zulu_a7_fab_b.GBL', 'zulu_a7_fab_b.GTS', 'zulu_a7_fab_b.GBS',
                           'zulu_a7_fab_b-RoundHoles.TXT', 'zulu_a7_fab_b-RoundHoles.TX3',
                           'zulu_a7_fab_b-RoundHoles.TX6', 'zulu_a7_fab_b-RoundHoles.TX7',
                           'zulu_a7_fab_b-RoundHoles.TX9', 'zulu_a7_fab_b-RoundHoles.TX10', 'zulu_a7_fab_b.DRR',
                           'zulu_a7_fab_b.GTO'])
# the parts the 2026-11-28 LED port added (docs/led_port.md), on top of the SDRAM series resistors R119-R134
LED_PORT_PARTS = ['LD5', 'LD6', 'R135', 'R136']
LED_PORT_DATE = '2026-11-28'
# the 2026-12-03 X3 swap (docs/x3_3m.md): X3's new footprint and the parts it moved
X3_PATTERN = '3M-2908-05WB-MG'
X3_SWAP_MOVED = ['BTN', 'X3']
X3_SWAP_DATE = '2026-12-03'
# the 2026-12-07 Pmod order (docs/pmod_order.md): J1 pin n sits in the inner column (x 65.13, nearer the board centre)
# for n = 1-6 and in the edge column (x 67.67) for n = 7-12, row y = 19.05 - 2.54 * ((n - 1) % 6): pin 1 top inner
J1_INNER_X, J1_EDGE_X, J1_TOP_Y, J1_PITCH = 65.13, 67.67, 19.05, 2.54
J1_NETS = {'5': 'GND', '11': 'GND', '6': 'VCC3V3', '12': 'VCC3V3'}   # the rest are PMOD-<n>
BOARD_W, BOARD_H = 69.85, 25.40
PREV_RELEASE = '2026-11-11'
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


def relocated_parts(B):
    """Parts of the 2026-11-11 release whose footprint, side, centre or rotation differs now, and parts added."""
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
    # the THIS ISSUE paragraph describes the 2026-11-24 silkscreen: refuse a board that does not match it
    free_top = [t for t in B['texts'] if t['comp'] is None and t['layer'] == 'TopOverlay']
    numbered = sorted(t['text'] for t in free_top if re.match(r'\d+(\s|$)', t['text']))   # '21', '21 GND'; not '1V0'
    if numbered:
        raise SystemExit('free Top Overlay texts start with a pin number %s; the note says none is printed' % numbered)
    missing = [s for s in SILK_LABELS if sum(1 for t in free_top if t['text'] == s) != 1]
    if missing:
        raise SystemExit('free Top Overlay labels %s are not on the board exactly once' % missing)
    if abs(titles[0]['y'] - TITLE_Y) > 0.001:
        raise SystemExit('the title is at y %.3f mm, the note says %.2f' % (titles[0]['y'], TITLE_Y))
    # the THIS ISSUE paragraph says J1 follows the Pmod host order: refuse a board whose J1 pads do not
    j1 = {p['pad']: p for p in B['pads'] if p['ref'] == 'J1'}
    j1_bad = []
    for k in range(1, 13):
        q = j1.get(str(k))
        want = (J1_INNER_X if k <= 6 else J1_EDGE_X, J1_TOP_Y - J1_PITCH * ((k - 1) % 6), J1_NETS.get(str(k), 'PMOD-%d' % k))
        if q is None or abs(q['x'] - want[0]) > 0.005 or abs(q['y'] - want[1]) > 0.005 or q['net'] != want[2]:
            j1_bad.append((k, None if q is None else (round(q['x'], 3), round(q['y'], 3), q['net']), want))
        elif (q.get('shape') == 2) != (k == 1):     # 2 = rectangle: the note says pin 1, and only pin 1, is square
            j1_bad.append((k, 'shape %s' % q.get('shape'), 'square' if k == 1 else 'not square'))
    if j1_bad or len(j1) != 12:
        raise SystemExit('J1 pads are not in the Pmod host order the note states (pad, board, expected): %s' % j1_bad)
    changed, gto = changed_since_superseded()
    if sorted(changed) != EXPECTED_CHANGED:
        raise SystemExit('against the %s package the changed exports are %s; the note describes %s'
                         % (SUPERSEDED_PACKAGE, sorted(changed), EXPECTED_CHANGED))
    # 2026-12-07 J1 pin-1 dot (owner's yes after the Pmod-order review, docs/pmod_order.md): the top-silkscreen delta
    # must be exactly ONE filled dot (a full-circle draw with a round aperture) beside J1 pin 1, on its row and west of
    # it (outside the socket body); the note's sentence takes its position and size from the GTO, not from a typed value
    gto_gone, gto_added = gto
    gdots = [k for k, c in gto_added.items() for _ in range(c)]
    if gto_gone or len(gdots) != 1:
        raise SystemExit('the GTO lost %d and gained %d operations against the %s package; the note describes one '
                         'added J1 pin-1 dot' % (sum(gto_gone.values()), len(gdots), SUPERSEDED_PACKAGE))
    gd = gdots[0]
    if gd[0] != 'draw' or gd[2][0] != 'C' or gd[3] not in ('G02', 'G03') or gd[4][0] != gd[4][1]:
        raise SystemExit('the GTO gained %s, not a full-circle dot' % (gd,))
    dot_r = (gd[5][0] ** 2 + gd[5][1] ** 2) ** 0.5
    dot_x, dot_y = gd[4][0][0] + gd[5][0], gd[4][0][1] + gd[5][1]
    dot_d = 2 * dot_r + float(gd[2][1])
    if abs(dot_y - j1['1']['y']) > 0.01 or not 1.0 < j1['1']['x'] - dot_x < 2.5 or not 0.30 <= dot_d <= 0.50:
        raise SystemExit('the GTO dot (%.3f, %.3f), %.2f mm, is not the J1 pin-1 dot the note describes (beside '
                         'pin 1 at %.2f, %.2f)' % (dot_x, dot_y, dot_d, j1['1']['x'], j1['1']['y']))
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
    sdram = ['R%d' % i for i in range(119, 135)]
    if sorted(added) != sorted(sdram + LED_PORT_PARTS):
        raise SystemExit('parts added since the %s release: %s, expected R119-R134 and %s'
                         % (PREV_RELEASE, added, LED_PORT_PARTS))
    missing_moves = [r for r in X3_SWAP_MOVED if r not in {m[0] for m in moved}]
    if missing_moves:
        raise SystemExit('%s are not placed differently from the %s release; the note says the X3 swap moved them'
                         % (missing_moves, PREV_RELEASE))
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
    S24 = json.load(open(SUPERSEDED_FACTS))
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

    L = []
    A = L.append
    A('ZULU A7 FAB B REV 2 - PCBWAY FABRICATION NOTES')
    A('Revision: %s  (silkscreen title "%s"; Rev 1 reads "ZULU A7 2.0")' % (RELEASE_NAME, TITLE))
    A('Release date: %s' % date)
    A('PCB SHA-256: %s' % sha)
    A('Source: %s.PcbDoc (MD5 %s)' % (BASE, md5))
    A('')
    A('ORDER AND CAM GATE')
    L += wrap('This is a bare-board, six-layer, two-step sequential HDI release of the Zulu A7 Fab B Rev 2 board, '
              '%.2f x %.2f mm: same outline, stack, layer use and via types and sizes as the %s Fab B Rev 2 data, and '
              'the same fabrication design rules except one new solder-mask rule (U2\'s pads use a 0.035 mm mask '
              'expansion instead of the board\'s 0.05 mm, see ENGINEERING QUESTIONS); two new component-clearance '
              'rules (R131/R132 and X2) concern assembly only. It SUPERSEDES the %s Fab B Rev 2 data package, both '
              '2026-11-20 packages, the 2026-11-24 package, the 2026-11-28 package and the %s package (see THIS ISSUE '
              'below); do not mix '
              'files of different packages. What changed '
              '(see CHANGES FROM THE %s RELEASE): U2 is now an FT2232HQ in a QFN-64 package with a grounded exposed '
              'pad, X4 is now a side-entry SMT header at the south edge, U10 is now an MSOP-8, X3 is now a push-push '
              'microSD socket whose card opening is at the %s board edge, the Pmod header J1 is numbered in the Pmod '
              'host order, %d SDRAM series '
              'resistors and two indicator LEDs with their resistors were added, %d parts were placed differently, and '
              'the area around them was re-routed. The '
              'drill and via counts below are new. Microvias sit in SMD pads; NO through via sits in any SMD pad '
              '(see VIA-IN-PAD).' % (w, h, PREV_RELEASE, PREV_RELEASE, SUPERSEDED_PACKAGE, PREV_RELEASE, x3_dir,
                                     len(sdram), len(moved)))
    btn = next((a, b) for r, a, b in moved if r == 'BTN')
    btn_dx, btn_dy = btn[1][3] - btn[0][3], btn[1][4] - btn[0][4]
    if abs(btn_dy) > 0.001 or btn_dx <= 0:
        raise SystemExit('BTN moved (%.3f, %.3f) mm since the %s release; the note says east only'
                         % (btn_dx, btn_dy, PREV_RELEASE))
    # 2026-12-07 Pmod order (docs/pmod_order.md): the re-routed nets come from the applied plan, not typed; the
    # 2026-12-03 X3 paragraph (X3_PLAN, BTN, the west-edge copper) is in docs/x3_3m.md and git history
    plan = json.load(open(PMOD_PLAN))
    rnets = sorted({o['net'] for k in ('remove', 'remove_vias', 'tracks', 'vias') for o in plan[k]},
                   key=lambda x: int(re.sub(r'\D', '', x) or 0))
    if not rnets or any(not re.fullmatch(r'PMOD-\d+', x) for x in rnets):
        raise SystemExit('the Pmod plan re-routes %s; the note says only the Pmod I/O nets' % rnets)
    andj = lambda xs: xs[0] if len(xs) == 1 else ', '.join(xs[:-1]) + ' and ' + xs[-1]  # noqa: E731
    p1_was = (J1_INNER_X, J1_TOP_Y - 5 * J1_PITCH)   # the square pin-1 land of the superseded package (south end)
    L += wrap('THIS ISSUE (%s) SUPERSEDES the %s package of this same revision. The Pmod header J1 (2 x 6, 2.54 mm '
              'pitch, plated through holes at the east edge) is now numbered in the Pmod host order, the order of the '
              'schematic: pin 1 is the square pad at the north end of the column nearer the board centre (x %.2f, '
              'y %.2f mm), pins 1-6 run south down that column and pins 7-12 down the edge column (x %.2f); the %s '
              'package numbered both columns from the south end. The twelve J1 hole positions and sizes are '
              'unchanged. The square pin-1 land and its solder-mask opening moved from (%.2f, %.2f) to (%.2f, %.2f) '
              'on both sides, the GND (pins 5, 11) and VCC3V3 (pins 6, 12) holes connect to the L2-GND and '
              'L5-VCC3V3 planes in their new rows, and the copper of the %d Pmod I/O nets (%s) near J1 was '
              're-routed. Via objects %s -> %s: through vias %d -> %d, Top-L2 %d -> %d, L2-L3 %d -> %d, L3-L4 '
              'buried %d -> %d, L4-L5 %d -> %d, L5-Bottom %d -> %d (laser microvias %s -> %s); still no through via '
              'in any SMD pad. A %.2f mm dot on the top silkscreen at (%.2f, %.2f) marks J1 pin 1: %.2f mm west of the '
              'pin-1 hole, outside the socket body, so the pin-1 end stays visible with the socket fitted. Changed: '
              'copper on all six layers, both solder masks (the J1 pin-1 opening only), the top silkscreen (that dot '
              'only) and every round-hole drill file (RoundHoles.TXT and TX3, TX6, TX7, TX9, TX10). Unchanged: the '
              'bottom silkscreen, both pastes, the board outline, the X1 slot file (SlotHoles.TXT), the stack-up and '
              'the design rules. The X3 microSD socket change of the %s issue is kept (see CHANGES FROM THE %s '
              'RELEASE).'
              % (date, SUPERSEDED_PACKAGE, j1['1']['x'], j1['1']['y'], J1_EDGE_X, SUPERSEDED_PACKAGE,
                 p1_was[0], p1_was[1], j1['1']['x'], j1['1']['y'], len(rnets), andj(rnets),
                 format(S24['via_total'], ','), format(F['via_total'], ','),
                 sgeo['Top-Bottom'], n['Top-Bottom'], sgeo['Top-L2-GND'], n['Top-L2-GND'],
                 sgeo['L2-GND-L3-SIG'], n['L2-GND-L3-SIG'], sgeo['L3-SIG-L4-SIG'], n['L3-SIG-L4-SIG'],
                 sgeo['L4-SIG-L5-VCC3V3'], n['L4-SIG-L5-VCC3V3'], sgeo['L5-VCC3V3-Bottom'], n['L5-VCC3V3-Bottom'],
                 format(suvia, ','), format(uvia, ','), dot_d, dot_x, dot_y, j1['1']['x'] - dot_x,
                 SUPERSEDED_PACKAGE, PREV_RELEASE))
    # via-in-pad delta by SITE (pad + via position): the VIA-IN-PAD 'new pads' sentence compares pad names only, so a
    # site that moved on a pad that already had one (every X3 pad) would not show as changed there
    vkey = lambda e: (e['ref'], e['pad'], round(e['via_x'], 3), round(e['via_y'], 3))  # noqa: E731
    vip_now, vip_was = {vkey(e) for e in F['via_in_pad']}, {vkey(e) for e in S24['via_in_pad']}
    cnt_now = collections.Counter(k[:2] for k in vip_now)
    cnt_was = collections.Counter(k[:2] for k in vip_was)
    vgroups = collections.OrderedDict()
    for rp in sorted({k[:2] for k in vip_now ^ vip_was}, key=lambda rp: (rp[0] != 'X3', rp[0], rp[1])):
        o, nw = cnt_was[rp], cnt_now[rp]
        vgroups.setdefault((rp[0], o, nw), []).append(rp[1])
    vparts = []
    for (ref, o, nw), pads in vgroups.items():
        name = '%s-%s' % (ref, '/'.join(pads))
        vparts.append('%s %s' % (name, 'moved' if o == nw else 'new, %d sites' % nw if o == 0 else 'removed' if nw == 0
                                 else '%d -> %d%s, at new positions' % (o, nw, ' each' if len(pads) > 1 else '')))
    # same site (pad and via XY unchanged) but the pad moved under it: BTN-1 (hole on the pad edge -> in the pad)
    vflags = ('hole_centre_in_pad', 'land_inside_pad', 'hole_inside_pad', 'overlap')
    was_by = {vkey(e): e for e in S24['via_in_pad']}
    for e in F['via_in_pad']:
        o = was_by.get(vkey(e))
        if o and any(o[f] != e[f] for f in vflags):
            where = lambda x: 'in the pad' if x['hole_inside_pad'] else 'on the pad edge'  # noqa: E731
            vparts.append('%s-%s pad moved under its unchanged via (hole %s -> %s)'
                          % (e['ref'], e['pad'], where(o), where(e)))
    tang_was, tang_now = S24['through_via_lands_abutting_smd_pads'], F['through_via_lands_abutting_smd_pads']
    L += wrap('Via-in-pad in this issue: %d -> %d sites (VIA-IN-PAD table): %s. Through-via lands tangent to a same-net '
              'SMD pad: %d -> %d vias (%d -> %d pad contacts). The VIA-IN-PAD sentence on new pads compares pad names '
              'with the %s release, so site changes against the previous package are listed here; please review every '
              'via-in-pad site of this issue and do not reuse a review of the %s package.'
              % (len(vip_was), len(vip_now),
                 '; '.join(vparts) or 'no site added, removed or moved since the %s package' % SUPERSEDED_PACKAGE,
                 len({(e['x'], e['y']) for e in tang_was}), len({(e['x'], e['y']) for e in tang_now}),
                 len(tang_was), len(tang_now), PREV_RELEASE, SUPERSEDED_PACKAGE))
    L += wrap('Route it to PCBWay HDI engineering/CAM review. Do not release fabrication as a standard six-layer '
              'prototype without confirming every blind/buried drill pair, the via-in-pad list and the '
              'ENGINEERING QUESTIONS below.')
    A('')
    A('CHANGES FROM THE %s RELEASE' % PREV_RELEASE)
    def vias_in(rows):
        return ('no in-pad via' if not rows else '%d in-pad laser microvia%s' % (len(rows), 's' if len(rows) > 1 else ''))
    L += wrap('U2 is the FT2232HQ in a QFN-64 (9 x 9 mm body, 0.5 mm pitch, 4.20 x 4.20 mm exposed pad EP, which is '
              'GND and carries %s) instead of the LQFP-64. X4 is the JST S2B-PH-SM4-TB 2 mm side-entry SMT battery '
              'header at the south edge (the plug opening faces south, the housing is inside the outline, no board '
              'notch) instead of the top-entry B2B-PH-SM4-TB; its pad 2 (GND) carries %s. U10 is the 93LC46B in an '
              'MSOP-8 instead of a SOIC-8. The 0201 SDRAM data series resistors %s were placed and routed. No through '
              'via is in any SMD pad (the in-pad GND ties are laser microvias). Outline, stack, layer use, via and '
              'hole sizes, X1 and its slots, and the J1 and X2 hole positions are unchanged (J1\'s pin numbering now follows the '
              'Pmod host order, see THIS ISSUE). The fabrication design rules are unchanged except the '
              'new 0.035 mm solder-mask expansion on U2\'s pads and two component-clearance rules that concern '
              'assembly only (R131/R132 and X2). Via objects %s -> '
              '%s: through vias %d -> %d, Top-L2 %d -> %d, L2-L3 %d -> %d, L3-L4 buried %d -> %d, L4-L5 %d -> %d, '
              'L5-Bottom %d -> %d (laser microvias %s -> %s). Parts added: %s. Parts placed differently from the %s '
              'release (same origin): %s.'
              % (vias_in(ep), vias_in(x4_2), '%s-%s' % (sdram[0], sdram[-1]),
                 format(P['via_total'], ','), format(F['via_total'], ','), pgeo['Top-Bottom'],
                 n['Top-Bottom'], pgeo['Top-L2-GND'], n['Top-L2-GND'], pgeo['L2-GND-L3-SIG'], n['L2-GND-L3-SIG'],
                 pgeo['L3-SIG-L4-SIG'], n['L3-SIG-L4-SIG'], pgeo['L4-SIG-L5-VCC3V3'], n['L4-SIG-L5-VCC3V3'],
                 pgeo['L5-VCC3V3-Bottom'], n['L5-VCC3V3-Bottom'], format(puvia, ','), format(uvia, ','),
                 ', '.join(added) if added else 'none', PREV_RELEASE,
                 ', '.join('%s (%.2f, %.2f) -> (%.2f, %.2f)%s%s' % (
                     r, a[3], a[4], b[3], b[4], '' if abs(a[2] - b[2]) < 0.001 else ' rot %g -> %g' % (a[2], b[2]),
                     '' if a[0] == b[0] else ' (%s -> %s)' % (a[0], b[0])) for r, a, b in moved)))
    L += wrap('Silkscreen (2026-11-20): a 0.40 mm dot beside pin 1 (A1 on U1) of U1, U2, U3, U4, U8, Q1, BTN and X4 '
              'and beside each LED cathode (LD0-LD4), 0.30 mm beside U7 pin 1. Copper, solder mask, paste and drills '
              'are unchanged from the earlier 2026-11-20 package.')
    L += wrap('Silkscreen (2026-11-24): the X2 header labels no longer print pin numbers (each signal name sits in '
              'the row next to the pins where its number was), the board title moved 1.23 mm down, a "U1" label sits '
              'centred under the FPGA, a "U4" label to the right of U4, and the "R4" label just below the R4 '
              'resistor array. Copper, solder mask, paste and drills were unchanged from the 2026-11-20 packages.')
    L += wrap('LED port (%s): LD5 + R135 (DONE LED) and LD6 + R136 (UART activity LED) added, with a 0.40 mm '
              'silkscreen dot beside each new cathode, and the LED labels CHRG, LD0 and LD6 (0.8 mm text, 0.15 mm '
              'stroke) on the top silkscreen; the anode feed of LD2 was re-routed around LD5. Through vias, the '
              'bottom solder mask, paste and silkscreen and the outline were unchanged.' % LED_PORT_DATE)
    L += wrap('microSD socket (%s): X3 is the 3M 2908-05WB-MG push-push socket with its card opening at the %s '
              'board edge, BTN moved %.3f mm east, and the copper around them was re-routed.'
              % (X3_SWAP_DATE, x3_dir, btn_dx))
    L += wrap('Pmod header (%s): J1 is numbered in the Pmod host order (pin 1 the square pad at the north end of '
              'the inner column, 1-6 down that column, 7-12 down the edge column; same hole positions), a %.2f mm '
              'top-silkscreen dot beside it marks pin 1, and the Pmod I/O copper near J1 was re-routed (see THIS '
              'ISSUE above).' % (date, dot_d))
    if removed:
        raise SystemExit('parts of the %s release are gone from the board: %s' % (PREV_RELEASE, removed))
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
              + (' %d U1 lands carry a 0.30/0.15 mm Top-L2 laser microvia (%s; the %s release had none in U1 '
                 'lands); at %d of them the hole touches the land. They are listed under VIA-IN-PAD and must be '
                 'copper-filled and capped flat like every via-in-pad site.'
                 % (len(u1v), ', '.join(e['pad'] for e in u1v), PREV_RELEASE,
                    sum(1 for e in u1v if e['hole_touches_pad'])) if u1v else ''))
    A('')
    A('CONTROLLED IMPEDANCE')
    A('USB_D_P / USB_D_N: 90 ohm differential, +/-10 percent, on the agreed stack')
    A("above, with PCBWay's etch compensation.")
    A('Layer/reference: L1 Top, referenced to L2 GND')
    L += wrap('Drawn geometry: 0.15 mm trace / 0.15 mm pair gap (measured on the board: both nets %s mm wide and '
              '%.2f / %.2f mm long, %.2f mm of parallel run at a 0.15 mm gap; the rest is the breakout at X1 and '
              'U2, where the other coupled gaps are %.4f-%.4f mm; %s; the parallel run is the overlap of facing '
              'segments at exactly 0.15 mm). The pair was rebuilt on Top only for the QFN U2 in this release, so '
              'the %s pair length and coupled length do not apply.'
              % ('/'.join('%.2f' % x for x in F['usb_widths']['Top']), usb['USB_D_P'], usb['USB_D_N'], coupled,
                 min(other_gaps), max(other_gaps),
                 'no vias on the pair' if not F['usb_vias'] else '%d vias on the pair' % len(F['usb_vias']),
                 PREV_RELEASE))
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
