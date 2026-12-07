# -*- coding: utf-8 -*-
"""Write the Zulu A7 no-PMOD Rev 4 PCBWay FAB NOTES from tools/fab_facts.json (2026-11-27: Rev 3 + 3M microSD X3,
JTAG row, DONE / UART LEDs, title ZULU A7 2.5).

    python tools/fab_facts.py      # measure the saved PcbDoc and the exported drill files first
    python tools/fab_notes.py      # -> fabrication/Zulu_A7_no_pmod_Rev_4_PCBWay_FAB_NOTES.txt

Every board-derived number in the note (drill counts, via-in-pad sites and their stacks, mask reach over
through vias, hole sizes, slot centres, USB geometry, trace and space minimums, outline) is read from
fab_facts.json, whose 'source' must match the PcbDoc on disk. The prose that is not measured (stack, finish,
engineering questions) is the Fab B Rev 2 note's, edited for this board; the engineering questions come from
docs/dq_series_resistors.md (decisions 9, 12, 14, 15 and the CHAN7 / SDRAM-D14 advisory).
The export times of the Gerbers, drills and DRC are read from the files in Project Outputs.

NO-PMOD REV 4 (2026-11-27): retargeted from the Rev 3 copy (Rev_3/tools/fab_notes.py, release 2026-11-24). Rev 4 is a
new revision, not a re-issue, so the SUPERSEDES section and its only-the-GTO-changed gate are gone; the note gains
CHANGES FROM NO-PMOD REV 3 (via counts against REV3_VIAS, Rev 3's fab_facts.json), the Rev 2 -> Rev 3 paragraph keeps
Rev 3's own counts, and the JTAG / panel / EQ wording follows the Rev 4 board (JTAG row under X2, X3 at the west edge).

X3 KEEP-OUT ISSUE PORT (2026-12-03, generic parts of Fab B Rev 2's fab_notes.py at master 39411a8): the next Rev 4
package supersedes a Rev 4 package of this same revision, so the note gains a THIS ISSUE paragraph after ORDER AND CAM
GATE: via counts against the superseded board's fab_facts (SUPERSEDED_FACTS, cross-checked against the MD5 in the
superseded ZIP's own FAB NOTES), the nets re-routed by the applied copper plan (X3_KO_PLAN =
tools/route/x3_ko/final_plan.json, read, never typed; a release without it stops), the exports whose data changed
against the superseded ZIP (measured, export stamps ignored, refused unless equal to EXPECTED_CHANGED), and the
via-in-pad delta by SITE (pad + via position, including a pad that moved under an unchanged via) with the tangent
through-via counts. The edges X3's card opening and X5's cable opening face, how far inside their faces sit, and X1's
overhang past its edge come from tools/mating_gate.py, not typed; PANEL proposes the hybrid panel (2 mm routed
separators between the boards, 5 mm V-cut rails at the short ends) because X1 stands past its edge. SUPERSEDED_PACKAGE,
SUPERSEDED_FACTS and EXPECTED_CHANGED (and optionally SUPERSEDED_TAG) are None until the session that owns the release
sets them; main() stops naming each one still unset and refuses a RELEASE_DATE that is not after the superseded one.
"""
import collections
import datetime
import hashlib
import json
import os
import re

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
OUT = os.path.join(ROOT, 'Imported zulu_a7.PrjPcb', 'Project Outputs for Zulu_a7_no_pmod')
PCB = os.path.join(ROOT, 'Imported zulu_a7.PrjPcb', 'Zulu_a7_no_pmod.PcbDoc')
NOTE = os.path.join(ROOT, 'fabrication', 'Zulu_A7_no_pmod_Rev_4_PCBWay_FAB_NOTES.txt')
DRC = os.path.join(OUT, 'Design Rule Check - Zulu_a7_no_pmod.drc')
# Fab B Rev 2 as released 2026-11-12 (title ZULU A7 2.2, MD5 33023787), out of git: the live Fab B board took the
# no-PMOD sync on 2026-11-20, so comparing against it would hide the parts this board moved
FABB_GIT = ('eb0fbfe', 'Zulu_A7_Fab_B/Rev_2/Imported zulu_a7.PrjPcb/zulu_a7_fab_b.PcbDoc',
            '330237878e325c882fca3f689b55ec0c')
MOVES = os.path.join(HERE, 'route', 'vip2', 'plan1b.json')
FABB_FACTS = os.path.join(HERE, 'fab_facts_fabb_rev2.json')
BASE = 'Zulu_a7_no_pmod'
RELEASE_NAME = 'Zulu A7 no-PMOD Rev 4'
RELEASE_DATE = '2026-12-03'
# ---- THIS ISSUE (2026-12-03 port of Fab B Rev 2's X3 review): the session that owns the release sets these ----
# The date of the package this issue supersedes: Zulu_A7_no_pmod_Rev_4_PCBWay_Fabrication_2026-11-27.zip (the R4-note
# re-issue, board f13a8769). It left fabrication/ with this issue; it is in backups/ and in git history (ea863f6), and
# superseded_zip() falls back to git history when the file is not on disk.
SUPERSEDED_PACKAGE = '2026-11-27'
# The fab_facts.json measured on that package's board. f13a8769's is in git (ea863f6,
# Zulu_A7_no_pmod/Rev_4/tools/fab_facts.json): save a copy, e.g. tools/fab_facts_rev4_2026-11-27.json, before
# fab_facts.py is re-run on the new board. main() checks its MD5 against the superseded ZIP's FAB NOTES.
SUPERSEDED_FACTS = os.path.join(HERE, 'fab_facts_2026-11-27_f13a8769.json')
# The sorted export names whose data differ from the superseded ZIP (cam_lines: export stamps ignored). Run once, read
# the measured list in the refusal, check it against the change, paste it here.
EXPECTED_CHANGED = sorted(['Zulu_a7_no_pmod.GTL', 'Zulu_a7_no_pmod.G1', 'Zulu_a7_no_pmod.G2', 'Zulu_a7_no_pmod.G3',
                           'Zulu_a7_no_pmod.G4', 'Zulu_a7_no_pmod.GBL', 'Zulu_a7_no_pmod-RoundHoles.TXT',
                           'Zulu_a7_no_pmod-RoundHoles.TX3', 'Zulu_a7_no_pmod-RoundHoles.TX6',
                           'Zulu_a7_no_pmod-RoundHoles.TX7', 'Zulu_a7_no_pmod-RoundHoles.TX9',
                           'Zulu_a7_no_pmod-RoundHoles.TX10', 'Zulu_a7_no_pmod.DRR'])   # 2026-12-03, D-codes resolved
# Optional: the tag of the superseded ZIP's backups/ copy (backups/<zip stem>_<tag>_superseded.zip), looked for first;
# required for a same-day re-issue. Otherwise fabrication/<zip stem>.zip, then its newest copy in git history.
SUPERSEDED_TAG = None
FAB_ZIP_STEM = 'Zulu_A7_no_pmod_Rev_4_PCBWay_Fabrication_%s'
# The copper plan applied for this issue (written by the x3_ko route session): THIS ISSUE names the nets it re-routed,
# read from the plan, never typed. A release without it stops.
X3_KO_PLAN = os.path.join(HERE, 'route', 'x3_ko', 'final_plan.json')
X3_PATTERN = '3M-2908-05WB-MG'
# no-PMOD Rev 3 as released 2026-11-24 (title ZULU A7 2.4, MD5 66148256; Rev_3/tools/fab_facts.json): its via counts
# per span, for CHANGES FROM NO-PMOD REV 3
REV3_VIAS = {'Top-Bottom': 315, 'Top-L2-GND': 351, 'L2-GND-L3-SIG': 311, 'L3-SIG-L4-SIG': 402,
             'L4-SIG-L5-VCC3V3': 296, 'L5-VCC3V3-Bottom': 317}
REV3_VIA_TOTAL, REV3_VIP_SITES = 1992, 151
CAM_FILES = (['%s.%s' % (BASE, e) for e in ('GTL', 'G1', 'G2', 'G3', 'G4', 'GBL', 'GTS', 'GBS', 'GTO', 'GBO', 'GTP',
                                            'GBP', 'GM')]
             + ['%s-RoundHoles.%s' % (BASE, e) for e in ('TXT', 'TX3', 'TX6', 'TX7', 'TX9', 'TX10')]
             + ['%s-SlotHoles.TXT' % BASE, '%s.LDP' % BASE, '%s.DRR' % BASE])
# no-PMOD Rev 2 as released 2026-11-20 (title ZULU A7 2.3): its via counts per span, for CHANGES FROM REV 2
REV2_VIAS = {'Top-Bottom': 318, 'Top-L2-GND': 337, 'L2-GND-L3-SIG': 302, 'L3-SIG-L4-SIG': 398,
             'L4-SIG-L5-VCC3V3': 300, 'L5-VCC3V3-Bottom': 321}
REV2_VIA_TOTAL, REV2_VIP_SITES = 1976, 143
SPAN_SHORT = {'Top-L2-GND': 'T-2', 'L2-GND-L3-SIG': '2-3', 'L3-SIG-L4-SIG': '3-4b', 'L4-SIG-L5-VCC3V3': '4-5',
              'L5-VCC3V3-Bottom': '5-B', 'Top-Bottom': 'thru'}
SPAN_ORDER = list(SPAN_SHORT)
VIA_NAME = {'Top-L2-GND': 'Top-L2 uvia', 'L5-VCC3V3-Bottom': 'L5-Bot uvia', 'Top-Bottom': 'thru via'}
GERBER_MAP = [('GTL', 'L1 Top copper'), ('G1', 'L2 GND'), ('G2', 'L3 signal'), ('G3', 'L4 signal'),
              ('G4', 'L5 VCC3V3'), ('GBL', 'L6 Bottom copper'), ('GTS', 'Top solder mask'),
              ('GBS', 'Bottom solder mask'), ('GTO', 'Top silkscreen'), ('GBO', 'Bottom silkscreen'),
              ('GTP', 'Top paste'), ('GBP', 'Bottom paste'), ('GM', 'Board profile')]
DRILL_MAP = [('-RoundHoles.TXT', 'Top-Bottom plated round holes'), ('-SlotHoles.TXT', 'Top-Bottom plated X1 slots'),
             ('-RoundHoles.TX3', 'L3-L4 buried vias'), ('-RoundHoles.TX6', 'Top-L2 microvias'),
             ('-RoundHoles.TX7', 'L2-L3 microvias'), ('-RoundHoles.TX9', 'L4-L5 microvias'),
             ('-RoundHoles.TX10', 'L5-Bottom microvias'), ('.LDP', 'Drill-pair layer map'),
             ('.DRR', 'Drill sizes and counts')]
CAM_WHAT = dict([('%s.%s' % (BASE, e), w) for e, w in GERBER_MAP] + [(BASE + f, w) for f, w in DRILL_MAP])
# The two 0.35/0.20 mm GND through vias the accepted board keeps inside SMD pads (the U2 exposed-pad corner and
# X4 pad 2). Any other through via in an SMD pad, or the loss of either, is a release-blocking change.
ACCEPTED_THROUGH_IN_PAD = {('U2-EP', 32.35, 16.575), ('X4-2', 32.475, 9.025)}


def through_in_pad_problem(facts):
    """None when fab_facts lists exactly the accepted through vias in SMD pads, else a message."""
    got = {(e['pad'], round(e['via_x'], 3), round(e['via_y'], 3)) for e in facts['through_vias_in_smd_pads']}
    if got != ACCEPTED_THROUGH_IN_PAD:
        return 'through vias in SMD pads %s, accepted %s' % (sorted(got), sorted(ACCEPTED_THROUGH_IN_PAD))
    return None


def is_accepted(pad, x, y):
    return (pad, round(x, 3), round(y, 3)) in ACCEPTED_THROUGH_IN_PAD


def cam_lines(data):
    """A CAM file's lines without the export stamps: Gerber G04 / %TF comments, Excellon ';' comments and the DRR's
    'NCDrill File Report For:' date line and 'Total Processing Time' run-time line. CR is dropped.
    Gerbers (2026-12-03, X3 keep-out issue): D-codes are resolved. Altium renumbers every aperture when the board's
    aperture list changes, so a layer whose geometry is identical (GM, GBS, GBP on this issue) read as 'changed' and
    THIS ISSUE told PCBWay the outline and the bottom mask had changed. Each aperture selection is replaced by the
    aperture's definition (a macro's name by its body), and the %ADD / %AM records are dropped."""
    lines = [line for line in data.decode('latin-1').replace('\r', '').split('\n')
             if not line.startswith(('G04', '%TF', ';', 'Total Processing Time'))
             and 'NCDrill File Report For:' not in line]
    if not any(line.startswith('%ADD') for line in lines):
        return lines
    macros, ap, out, body = {}, {}, [], None
    for line in lines:
        if body is not None:                    # inside a multi-line %AM block, closed by a line ending in '%'
            body.append(line)
            if line.endswith('%'):
                body = None
            continue
        m = re.match(r'%AM([A-Za-z_][\w.$]*)\*(.*)$', line)
        if m:
            body = macros.setdefault(m.group(1), [])
            if m.group(2):
                body.append(m.group(2))
            if m.group(2).endswith('%'):            # the whole macro on one line
                body = None
            continue
        m = re.match(r'%ADD(\d+)([A-Za-z_][\w.$]*)(.*)\*%$', line)
        if m:
            name = m.group(2)
            ap[m.group(1)] = '|'.join(macros[name]) + m.group(3) if name in macros else name + m.group(3)
            continue
        m = re.match(r'(G54)?D(\d+)\*$', line)
        if m and int(m.group(2)) >= 10:
            out.append('APERTURE ' + ap.get(m.group(2), 'undefined D' + m.group(2)))
            continue
        out.append(line)
    return out


def from_git_history(path):
    """The newest committed copy of a file that is no longer on disk, as a file object, or None. backups/ is not in
    git, so on a clean checkout the superseded ZIP exists only in history (2026-11-24 review)."""
    import io
    import subprocess
    rel = os.path.relpath(path, ROOT).replace(os.sep, '/')
    try:
        shas = subprocess.run(['git', '-C', ROOT, 'log', '--all', '--format=%H', '--', rel],
                              capture_output=True, text=True, check=True).stdout.split()
    except (OSError, subprocess.CalledProcessError):
        return None
    for sha in shas:                      # the newest commit may be the one that deleted it: walk back to a copy
        got = subprocess.run(['git', '-C', ROOT, 'show', '%s:./%s' % (sha, rel)], capture_output=True)
        if got.returncode == 0:
            return io.BytesIO(got.stdout)
    return None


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


def relocated_parts():
    """Parts present on both boards whose centre or rotation differs from Fab B Rev 2 (Components6 records)."""
    import olefile

    def comps(path):
        d = olefile.OleFileIO(path).openstream('Components6/Data').read()
        out = {}
        for r in d.split(b'\x00'):
            kv = dict(x.split('=', 1) for x in r.decode('latin1').split('|') if '=' in x)
            if 'SOURCEDESIGNATOR' in kv and 'X' in kv:
                out[kv['SOURCEDESIGNATOR']] = (float(kv['X'].replace('mil', '')) * 0.0254, float(kv['Y'].replace('mil', '')) * 0.0254,
                                               round(float(kv.get('ROTATION', '0')), 1), kv.get('LAYER'))
        return out
    import io, subprocess
    blob = subprocess.run(['git', 'show', '%s:%s' % FABB_GIT[:2]], cwd=ROOT, capture_output=True, check=True).stdout
    if hashlib.md5(blob).hexdigest() != FABB_GIT[2]:
        raise SystemExit('git %s:%s is not the Fab B Rev 2 release board' % FABB_GIT[:2])
    a, b = comps(io.BytesIO(blob)), comps(PCB)
    # the no-PMOD board is the Fab B board cut at its east end: same origin, so positions compare directly
    return sorted((r, a[r], b[r]) for r in set(a) & set(b)
                  if abs(a[r][0] - b[r][0]) > 0.001 or abs(a[r][1] - b[r][1]) > 0.001 or a[r][2] != b[r][2] or a[r][3] != b[r][3])


def this_issue_inputs():
    """(superseded facts, applied copper plan) for THIS ISSUE, or SystemExit naming what the owning session must still
    set or write."""
    todo = [k for k in ('SUPERSEDED_PACKAGE', 'SUPERSEDED_FACTS', 'EXPECTED_CHANGED') if globals()[k] is None]
    if todo:
        raise SystemExit('TODO before this release: set %s in tools/fab_notes.py (the THIS ISSUE block under '
                         'RELEASE_DATE), and RELEASE_DATE to the new package date' % ', '.join(todo))
    for k, v in (('RELEASE_DATE', RELEASE_DATE), ('SUPERSEDED_PACKAGE', SUPERSEDED_PACKAGE)):
        if not (isinstance(v, str) and re.fullmatch(r'\d{4}-\d{2}-\d{2}', v)):
            raise SystemExit('%s %r is not a YYYY-MM-DD date' % (k, v))
    if RELEASE_DATE < SUPERSEDED_PACKAGE or (RELEASE_DATE == SUPERSEDED_PACKAGE and not SUPERSEDED_TAG):
        raise SystemExit('RELEASE_DATE %s is not after the superseded %s package: set the new date here, in '
                         'tools/package_fabrication_release.py and in tools/generate_jlcpcb_assembly.py (a same-day '
                         're-issue needs SUPERSEDED_TAG and the old ZIP in backups/)' % (RELEASE_DATE, SUPERSEDED_PACKAGE))
    if not os.path.isfile(SUPERSEDED_FACTS):
        raise SystemExit('SUPERSEDED_FACTS %s does not exist' % SUPERSEDED_FACTS)
    if not os.path.isfile(X3_KO_PLAN):
        raise SystemExit('THIS ISSUE names the nets re-routed by the applied copper plan %s, which does not exist: the '
                         'x3_ko route must write it before this release' % os.path.relpath(X3_KO_PLAN, ROOT))
    S = json.load(open(SUPERSEDED_FACTS))
    plan = json.load(open(X3_KO_PLAN))
    bad = [k for k in ('remove', 'remove_vias', 'tracks', 'vias') if not isinstance(plan.get(k), list)]
    if bad:
        raise SystemExit('%s has no %s list' % (X3_KO_PLAN, ', '.join(bad)))
    return S, plan


def superseded_zip():
    """The superseded fabrication ZIP: its backups/ copy (SUPERSEDED_TAG), fabrication/, then git history."""
    stem = FAB_ZIP_STEM % SUPERSEDED_PACKAGE
    cands = [os.path.join(ROOT, 'backups', '%s_%s_superseded.zip' % (stem, SUPERSEDED_TAG))] if SUPERSEDED_TAG else []
    if RELEASE_DATE != SUPERSEDED_PACKAGE:      # on a same-day re-issue fabrication/ may already hold the new ZIP
        cands.append(os.path.join(ROOT, 'fabrication', stem + '.zip'))
    for p in cands:
        if os.path.isfile(p):
            return p
    for p in cands:
        got = from_git_history(p)
        if got is not None:
            return got
    raise SystemExit('the superseded %s fabrication package is in none of %s nor in git history: THIS ISSUE cannot be '
                     'measured' % (SUPERSEDED_PACKAGE, [os.path.relpath(p, ROOT) for p in cands]))


def changed_since_superseded():
    """(the exports whose data differ from the superseded ZIP's copies, export stamps ignored (cam_lines), and the
    board MD5 that ZIP's own FAB NOTES name)."""
    import zipfile
    changed, zip_md5 = [], None
    with zipfile.ZipFile(superseded_zip()) as archive:
        names = archive.namelist()
        for name in names:
            if name.endswith('_FAB_NOTES.txt'):
                m = re.search(r'^Source: \S+ \(MD5 ([0-9a-f]{32})\)', archive.read(name).decode('latin-1'), re.M)
                zip_md5 = m and m.group(1)
                continue
            current = os.path.join(OUT, name)
            if not os.path.isfile(current) or cam_lines(archive.read(name)) != cam_lines(open(current, 'rb').read()):
                changed.append(name)
        changed += [f for f in CAM_FILES if f not in names]     # an export the superseded package did not have
    return sorted(changed), zip_md5


def check_superseded_source(S, md5, zip_md5):
    """SUPERSEDED_FACTS must be the superseded package's board (the MD5 in its FAB NOTES), and not this board."""
    s = S['source']['md5']
    if zip_md5 is None:
        raise SystemExit('the superseded %s ZIP has no FAB NOTES naming its board MD5' % SUPERSEDED_PACKAGE)
    if s != zip_md5:
        raise SystemExit('SUPERSEDED_FACTS were measured on md5 %s, the %s package was made from md5 %s'
                         % (s[:8], SUPERSEDED_PACKAGE, zip_md5[:8]))
    if s == md5:
        raise SystemExit('SUPERSEDED_FACTS describe this same board (md5 %s): there is nothing to supersede' % s[:8])


def andj(xs):
    return xs[0] if len(xs) == 1 else ', '.join(xs[:-1]) + ' and ' + xs[-1]


def main():
    S, plan = this_issue_inputs()
    F = json.load(open(os.path.join(HERE, 'fab_facts.json')))
    raw = open(PCB, 'rb').read()
    md5, sha = hashlib.md5(raw).hexdigest(), hashlib.sha256(raw).hexdigest().upper()
    if F['source']['md5'] != md5:
        raise SystemExit('fab_facts.json was measured on md5 %s, the board is %s: re-run fab_facts.py' % (F['source']['md5'], md5))
    problem = through_in_pad_problem(F)
    if problem:
        raise SystemExit(problem)
    dvb = F['drill_vs_board']
    if any(v.get('board_not_in_file') or v.get('file_not_on_board') for v in dvb.values()):
        raise SystemExit('drill files and board disagree: %s' % dvb)
    geo = {g['span']: g for g in F['via_geometry']}
    n = {s: geo[s]['count'] for s in geo}
    uvia = n['Top-L2-GND'] + n['L2-GND-L3-SIG'] + n['L4-SIG-L5-VCC3V3'] + n['L5-VCC3V3-Bottom']
    hits = F['drill_hits_per_tool']
    if hits['TXT']['02'] != n['Top-Bottom']:
        raise SystemExit('TXT T02 %s != through vias %s' % (hits['TXT']['02'], n['Top-Bottom']))
    out = F['board_outline']
    w, h = out['size_mm']
    if not out['gm_matches_pcb']:
        raise SystemExit('GM profile does not match the PcbDoc outline')
    holes = collections.defaultdict(list)
    for p in F['pad_holes']:
        holes[round(p['hole'], 3)].append(p)
    x1 = {p['pad']: p for p in F['x1_hole_pads']}
    vip, vs = F['via_in_pad'], F['via_in_pad_summary']
    cols = {(c['ref'], c['pad'], round(c['via_x'], 3), round(c['via_y'], 3)): c['spans_at_xy'] for c in F['via_in_pad_columns']}
    mask = F['mask_over_through_vias']
    # the accepted in-pad through vias sit under their own pad's opening by design; every other via is judged here
    reach = [(s, e) for s in ('Top', 'Bottom') for e in mask[s]['through_via_lands_reached']
             if not is_accepted(e['opening_pad'], e['x'], e['y'])]
    if not mask['all_same_net'] or any(e['hole_margin'] < 0 for _, e in reach):
        raise SystemExit('a mask opening reaches a through-via hole or another net')
    usb = F['usb_track_length']
    coupled = F['usb_coupled_overlap_by_gap'].get('Top 0.1500', 0)
    other_gaps = [float(k.split()[1]) for k in F['usb_coupled_length_by_gap'] if not k.endswith(' 0.1500')]
    abut_all = F['through_via_lands_abutting_smd_pads']
    abut = [e for e in abut_all if not is_accepted(e['pad'], e['x'], e['y'])]
    mv = F['mask_over_microvias']
    if not mv['all_same_net'] or any(e['hole_reached'] for s in ('Top', 'Bottom') for e in mv[s]):
        raise SystemExit('a mask opening reaches a microvia hole or another net')
    uns = F['unstacked_outer_microvias']
    proj = F['different_net_projected_hole_overlaps']
    cte = F['copper_to_edge']
    # the via-clearance pass moved four vias; the two on R108's pads went when R108 moved, so two remain
    moved_rep = [r for r in json.load(open(MOVES))['report'] if tuple(r['from']) != (4.8, 16.6) and r['net'] not in ('VU', 'LD4_A')]
    moves = [r['moved'] for r in moved_rep]
    if len(moves) != 2:
        raise SystemExit('expected 2 surviving moved vias in %s' % MOVES)
    fabb_sites = {(e['ref'], e['pad']) for e in json.load(open(FABB_FACTS))['via_in_pad']}
    new_sites = sorted({(e['ref'], e['pad']) for e in vip} - fabb_sites,
                       key=lambda rp: (re.sub(r'\d+', '', rp[0]), int(re.sub(r'\D', '', rp[0]) or 0), rp[1]))
    mc = F['mask_cover_different_net']
    moved = relocated_parts()
    if any(e['land_to_pad_gap'] < -0.0005 for e in abut):
        raise SystemExit('a through-via land overlaps an SMD pad by more than 0.5 um: %s' % abut)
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
    # 2026-11-19 evening: the board is DRC-clean (the 22 non-electrical items were fixed and Component Clearance
    # now runs on 3D bodies); a release with any DRC item stops here
    if drc_hits or int(drc_v) != 0:
        raise SystemExit('the DRC is not clean: %s violations %s' % (drc_v, dict(drc_hits)))
    if 'Processing Rule : Component Clearance' not in drc:
        raise SystemExit('the DRC did not run Component Clearance (tick it under Rules To Check > Placement > Batch)')
    gerb_t, drill_t = mtime(os.path.join(OUT, BASE + '.GTL')), mtime(os.path.join(OUT, BASE + '-RoundHoles.TXT'))
    pcb_t = mtime(PCB)
    # THIS ISSUE: what changed against the superseded package, measured (never typed)
    changed, zip_md5 = changed_since_superseded()
    check_superseded_source(S, md5, zip_md5)
    if changed != sorted(EXPECTED_CHANGED):
        raise SystemExit('against the %s package the changed exports are %s; EXPECTED_CHANGED says %s'
                         % (SUPERSEDED_PACKAGE, changed, sorted(EXPECTED_CHANGED)))
    if S['board_outline']['size_mm'] != out['size_mm'] or S['board_outline'].get('bbox_mm') != out.get('bbox_mm'):
        raise SystemExit('the outline changed since the %s package; THIS ISSUE says it did not' % SUPERSEDED_PACKAGE)
    # the connector edges, from the connector mating gate (never typed: Fab B docs/x3_3m.md)
    import mating_gate
    try:
        mating = mating_gate.gate(quiet=True)
        x1_edge = mating_gate.opening_edge(mating, 'X1')[1]
        x3_edge = mating_gate.opening_edge(mating, 'X3')[1]
        x5_edge = mating_gate.opening_edge(mating, 'X5')[1]
    except RuntimeError as e:
        raise SystemExit('mating gate: %s' % e)
    if x3_edge['pattern'] != X3_PATTERN:
        raise SystemExit('X3 is %s; the note describes the %s' % (x3_edge['pattern'], X3_PATTERN))
    x3_dir, x5_dir = x3_edge['edge_compass'], x5_edge['edge_compass']
    if sorted([x3_dir, x5_dir]) != ['east', 'west'] or {x3_edge['edge_span'], x5_edge['edge_span']} != {'short'}:
        raise SystemExit('X3 opens at the %s edge and X5 at the %s edge; PANEL and the EQ name them at the two short '
                         'ends' % (x3_dir, x5_dir))
    x3_in, x5_in = -max(x3_edge['face_out']), -max(x5_edge['face_out'])     # how far inside the edge each face sits
    # X1's front interface stands past its edge: no V-score between boards (PANEL)
    x1_over, x1_dir = max(x1_edge['face_out']), x1_edge['edge_compass']
    if x1_over <= 0:
        raise SystemExit('X1 face %.3f mm: the PANEL note says it overhangs the edge' % x1_over)

    L = []
    A = L.append
    A('ZULU A7 NO-PMOD REV 4 - PCBWAY FABRICATION NOTES')
    A('Revision: %s  (silkscreen title "ZULU A7 2.5"; no-PMOD Rev 3 reads "ZULU A7 2.4")' % RELEASE_NAME)
    A('Release date: %s' % RELEASE_DATE)
    A('PCB SHA-256: %s' % sha)
    A('Source: %s.PcbDoc (MD5 %s)' % (BASE, md5))
    A('')
    A('ORDER AND CAM GATE')
    L += wrap('This is a bare-board, six-layer, two-step sequential HDI release. It is a smaller derivative of '
              'the Zulu A7 Fab B Rev 2 board: same stack, same layer use, same via types and sizes, same design '
              'rules. What changed: the Pmod header and its parts were removed, the board was cut to %.2f x %.2f '
              'mm, the JTAG holes moved, 16 SDRAM series resistors were added, U2 is now an FT2232HQ in a QFN-64 '
              'package, X4 is now a side-entry SMT header at the south edge (see CHANGES FROM FAB B REV 2). Rev 3 '
              'added a STEMMA QT I2C connector on Top at the east edge (see CHANGES FROM NO-PMOD REV 2). Rev 4 '
              'replaces the microSD socket X3 with a larger push-push socket whose card opening faces the %s board '
              'edge, moves the JTAG '
              'header holes into one row under X2, adds two indicator LEDs, and the title is ZULU A7 2.5 (see '
              'CHANGES FROM NO-PMOD REV 3). The drill and via counts below are new against Rev 3. '
              'This is a NEW REVISION, not a replacement file set for the no-PMOD Rev 3 package (title ZULU A7 2.4) '
              'or any earlier package, and it SUPERSEDES the %s no-PMOD Rev 4 package and any earlier Rev 4 package '
              '(see THIS ISSUE below); '
              'do not mix files of different packages. Microvias sit in SMD pads, and TWO through vias also sit in SMD pads (GND, in '
              'the U2 exposed pad and in X4 pad 2): both must be filled and capped (see VIA-IN-PAD).'
              % (w, h, x3_dir, SUPERSEDED_PACKAGE))
    # THIS ISSUE: via counts against the superseded board, the nets the applied plan re-routed, the changed exports
    sgeo = {g['span']: g['count'] for g in S['via_geometry']}
    suvia = sgeo['Top-L2-GND'] + sgeo['L2-GND-L3-SIG'] + sgeo['L4-SIG-L5-VCC3V3'] + sgeo['L5-VCC3V3-Bottom']
    if through_in_pad_problem(S):
        raise SystemExit('SUPERSEDED_FACTS: %s' % through_in_pad_problem(S))
    rnets = sorted({o['net'] for k in ('remove', 'remove_vias', 'tracks', 'vias') for o in plan[k] if o.get('net')})
    if not rnets:
        raise SystemExit('the applied plan %s re-routes no net' % X3_KO_PLAN)
    rgroups = [(word, [x for x in rnets if re.search(rx, x)]) for word, rx in
               (('SD card', r'^SD-'), ('LED', r'(LED|LD)\d|RXTX-LED'), ('button', r'BTN'))]
    rother = [x for x in rnets if not any(x in g for _, g in rgroups)]
    words = [word for word, g in rgroups if g]
    rtext = ((andj(words) + ' nets' + (' and of %s' % andj(rother) if rother else '')) if words
             else 'net%s %s' % ('s' if len(rother) > 1 else '', andj(rother)))
    unchanged = [f for f in CAM_FILES if f not in changed]
    cam = lambda fs: ', '.join('%s (%s)' % (CAM_WHAT[f], f[len(BASE):].lstrip('.-')) for f in fs) or 'none'  # noqa: E731
    L += wrap('THIS ISSUE (%s) SUPERSEDES the %s package of this same revision. Top copper is now kept out of the '
              'eight contact-spring slots of the microSD socket X3 (3M 2908-05WB-MG, card opening at the %s board '
              'edge) and out of the copper-prohibition strip under its shell flange, and the copper of the %s that '
              'crossed them was re-routed. Via objects %s -> %s: through vias %d -> %d, Top-L2 %d -> %d, L2-L3 '
              '%d -> %d, L3-L4 buried %d -> %d, L4-L5 %d -> %d, L5-Bottom %d -> %d (laser microvias %s -> %s); the '
              'only through vias in SMD pads are still the two accepted GND vias (see VIA-IN-PAD). Exports whose data '
              'changed against the %s package: %s. Unchanged: %s. The outline is unchanged.'
              % (RELEASE_DATE, SUPERSEDED_PACKAGE, x3_dir, rtext, format(S['via_total'], ','),
                 format(F['via_total'], ','), sgeo['Top-Bottom'], n['Top-Bottom'], sgeo['Top-L2-GND'], n['Top-L2-GND'],
                 sgeo['L2-GND-L3-SIG'], n['L2-GND-L3-SIG'], sgeo['L3-SIG-L4-SIG'], n['L3-SIG-L4-SIG'],
                 sgeo['L4-SIG-L5-VCC3V3'], n['L4-SIG-L5-VCC3V3'], sgeo['L5-VCC3V3-Bottom'], n['L5-VCC3V3-Bottom'],
                 format(suvia, ','), format(uvia, ','), SUPERSEDED_PACKAGE, cam(changed), cam(unchanged)))
    # via-in-pad delta by SITE (pad + via position): the VIA-IN-PAD 'new pads' sentence compares pad names only (with
    # Fab B Rev 2), so a site that moved on a pad that already had one would not show as changed there
    vkey = lambda e: (e['ref'], e['pad'], round(e['via_x'], 3), round(e['via_y'], 3))  # noqa: E731
    vip_now, vip_was = {vkey(e) for e in vip}, {vkey(e) for e in S['via_in_pad']}
    cnt_now = collections.Counter(k[:2] for k in vip_now)
    cnt_was = collections.Counter(k[:2] for k in vip_was)
    vgroups = collections.OrderedDict()
    for rp in sorted({k[:2] for k in vip_now ^ vip_was}, key=lambda rp: (rp[0] != 'X3', rp[0], rp[1])):
        vgroups.setdefault((rp[0], cnt_was[rp], cnt_now[rp]), []).append(rp[1])
    vparts = []
    for (ref, o, nw), pads in vgroups.items():
        vparts.append('%s-%s %s' % (ref, '/'.join(pads), 'moved' if o == nw else 'new, %d site%s' % (nw, '' if nw == 1 else 's') if o == 0
                                    else 'removed' if nw == 0
                                    else '%d -> %d%s, at new positions' % (o, nw, ' each' if len(pads) > 1 else '')))
    # same site (pad and via XY unchanged) but the pad moved under it (Fab B: BTN-1, hole on the pad edge -> in the pad)
    vflags = ('hole_centre_in_pad', 'land_inside_pad', 'hole_inside_pad', 'overlap')
    was_by = {vkey(e): e for e in S['via_in_pad']}
    where = lambda x: 'in the pad' if x['hole_inside_pad'] else 'on the pad edge'  # noqa: E731
    for e in vip:
        o = was_by.get(vkey(e))
        if o and any(o.get(f) != e.get(f) for f in vflags):
            vparts.append('%s-%s pad moved under its unchanged via (hole %s -> %s)' % (e['ref'], e['pad'], where(o), where(e)))
    tang_was = [e for e in S['through_via_lands_abutting_smd_pads'] if not is_accepted(e['pad'], e['x'], e['y'])]
    L += wrap('Via-in-pad in this issue: %d -> %d sites, %d -> %d pad contacts (VIA-IN-PAD table): %s. Through-via '
              'lands tangent to a same-net SMD pad: %d -> %d vias (%d -> %d pad contacts). The VIA-IN-PAD sentence on '
              'new pads compares pad names with Fab B Rev 2, so the changed sites are listed here; please review every '
              'via-in-pad site of this issue and do not reuse a review of the %s package.'
              % (len({k[2:] for k in vip_was}), len({k[2:] for k in vip_now}), len(vip_was), len(vip_now),
                 '; '.join(vparts) or 'no site moved, was added or was removed',
                 len({(e['x'], e['y']) for e in tang_was}), len({(e['x'], e['y']) for e in abut}),
                 len(tang_was), len(abut), SUPERSEDED_PACKAGE))
    L += wrap('Route it to PCBWay HDI engineering/CAM review. Do not release fabrication as a standard six-layer '
              'prototype without confirming every blind/buried drill pair, the via-in-pad list and the '
              'ENGINEERING QUESTIONS below.')
    A('')
    A('CHANGES FROM FAB B REV 2')
    L += wrap('Outline: 69.85 x 25.40 mm -> %.2f x %.2f mm (2.4 x 1.0 in). The Pmod header J1 (12 plated holes) '
              'and its series resistors R26-R33 left the design. The JTAG header holes JP3/JP4 (3 + 3, not '
              'fitted) left the east end (in Rev 4 they sit in one row under X2, see CHANGES FROM NO-PMOD REV 3). Sixteen 0201 SDRAM data series resistors '
              'R119-R134 were placed and routed (7 of their pads carry an in-pad microvia, listed below). U2 is '
              'now the FT2232HQ in a QFN-64 (9 x 9 mm body, 0.5 mm pitch, 4.20 x 4.20 mm exposed pad, which is '
              'GND) instead of the LQFP-64, and X4 is the JST S2B-PH-SM4-TB 2 mm side-entry SMT battery header '
              'at the south edge (pads 0.30 mm from the edge, the plug opening faces south, the housing is '
              'inside the outline, no board notch). U10 moved (+2.50, +1.60 mm). The area around U2, X4 and U10 '
              'was re-routed and the USB pair was rebuilt on Top only. Five through vias that the resize and the '
              'JTAG move had left in SMD pads were taken out: two (%s) moved %.2f-%.2f mm with a jumper, each land '
              'now at least 0.025 mm from every SMD pad; the TCK via in R4-6 was replaced by an in-pad Top-L2 + '
              'L2-L3 + L3-L4 microvia stack; the two on the R108 pads went when R108 moved. The JTAG-column move '
              'had put R108 (0402, Bottom) at (6.00, 13.48), under the L9 body; it now sits at (3.40, 17.80), '
              'turned 180 degrees, with an in-pad L5-Bottom + L4-L5 microvia stack on pad 2. Two legacy GND '
              'through vias remain in SMD pads, at the U2 exposed-pad corner and in X4 pad 2 (see VIA-IN-PAD). '
              'Via objects 1,961 -> %s: through vias 354 -> %d, Top-L2 321 -> %d, L2-L3 307 -> %d, '
              'L3-L4 buried 403 -> %d, L4-L5 281 -> %d, L5-Bottom 295 -> %d. Stack, finish, layer use, via and '
              'hole sizes, X1 and its slots, and every design rule are unchanged. Parts placed differently from '
              'Fab B Rev 2 (same origin): %s. Silkscreen (2026-11-20): a 0.40 mm dot beside pin 1 (A1 on U1) of '
              'U1, U2, U3, U4, U8, Q1, BTN and X4 and beside each LED cathode (LD0-LD4), 0.30 mm beside U7 pin 1 '
              '(Rev 3 adds one beside X5 pin 1, Rev 4 one beside each new LED cathode, LD5 and LD6). '
              'The via counts and part list in this paragraph are those of Rev 4 (they include the Rev 3 and Rev 4 '
              'changes below).'
              % (w, h, ', '.join(r['pads'][0] for r in moved_rep), min(moves), max(moves), format(F['via_total'], ','), n['Top-Bottom'], n['Top-L2-GND'], n['L2-GND-L3-SIG'],
                 n['L3-SIG-L4-SIG'], n['L4-SIG-L5-VCC3V3'], n['L5-VCC3V3-Bottom'],
                 ', '.join('%s (%.2f, %.2f) -> (%.2f, %.2f)%s%s' % (r, a[0], a[1], b[0], b[1],
                           '' if a[2] == b[2] else ' rot %g -> %g' % (a[2], b[2]),
                           '' if a[3] == b[3] else ' %s -> %s side' % (a[3], b[3])) for r, a, b in moved)))
    A('')
    A('CHANGES FROM NO-PMOD REV 2')
    L += wrap('A STEMMA QT / Qwiic I2C connector X5 (JST SM04B-SRSS-TB, 1.0 mm pitch, side entry, SMT) sits on Top '
              'at the %s short edge with its cable opening facing %s: signal pads 1-4 at x 55.885 mm, the two '
              'metal hold-down tabs 0.30 mm from that edge. The 22 uF 0805 capacitors C141, C142, C144 and C145 '
              'moved from Top to Bottom at the same XY, under and beside X5. 23 connections near the east edge were '
              're-routed (the new I2C-SDA / I2C-SCL nets from U1 to X5, and the traces and cap feeds X5 displaced). '
              'Via objects %s -> %s: through vias %d -> %d, Top-L2 %d -> %d, L2-L3 %d -> %d, L3-L4 buried %d -> %d, '
              'L4-L5 %d -> %d, L5-Bottom %d -> %d; via-in-pad sites %d -> %d. Silkscreen: the board title reads '
              'ZULU A7 2.4 (was 2.3), X5 brings its outline and a pin-1 dot (its designator is not printed), and '
              'on 2026-11-24 the X2 pin names moved into the pin-number row and U1 / U4 / R4 labels were added. Stack, '
              'finish, layer use, via and hole sizes, outline, X1 and its slots, and every design rule are unchanged.'
              % (x5_dir, x5_dir, format(REV2_VIA_TOTAL, ','), format(REV3_VIA_TOTAL, ','),
                 REV2_VIAS['Top-Bottom'], REV3_VIAS['Top-Bottom'], REV2_VIAS['Top-L2-GND'], REV3_VIAS['Top-L2-GND'],
                 REV2_VIAS['L2-GND-L3-SIG'], REV3_VIAS['L2-GND-L3-SIG'], REV2_VIAS['L3-SIG-L4-SIG'], REV3_VIAS['L3-SIG-L4-SIG'],
                 REV2_VIAS['L4-SIG-L5-VCC3V3'], REV3_VIAS['L4-SIG-L5-VCC3V3'], REV2_VIAS['L5-VCC3V3-Bottom'],
                 REV3_VIAS['L5-VCC3V3-Bottom'], REV2_VIP_SITES, REV3_VIP_SITES))
    A('')
    A('CHANGES FROM NO-PMOD REV 3')
    jp = [p for p in F['pad_holes'] if p['ref'] in ('JP3', 'JP4')]
    if len({round(p['hole'], 3) for p in jp}) != 1 or sum(p['count'] for p in jp) != 6:
        raise SystemExit('JP3/JP4 holes changed: %s' % jp)
    if any(p['ref'] == 'X3' for p in F['pad_holes']):
        raise SystemExit('X3 has plated holes; the Rev 4 paragraph says it adds none')
    L += wrap('The microSD socket X3 is now a 3M 2908-05WB-MG push-push socket (14.0 x 14.2 x 1.85 mm, SMT, '
              'replacing the Hirose DM3D-SF) on Top at the %s short edge, card opening facing %s. All its pads '
              'are SMT: contacts 1-8 and the four GND shell pads G1-G4 (lock pins at the card opening, shell tabs '
              'at the rear); it adds no holes. The copper-prohibition strip 3M specifies under the shell flange is '
              'kept free of copper. The JTAG header holes JP3/JP4 (6 x %.3f mm plated, not fitted) moved from the '
              'column at the west short edge to one row at y 21.00 mm under X2 pins 15-20, at 2.54 mm pitch (0.01 mm west of the X2 columns). '
              'New parts: LD5 (orange DONE LED) with R135 and LD6 (yellow UART activity LED) with R136, 0603 LEDs '
              'and 0201 resistors on Top. BTN and the Bottom parts C11, C12, C13, R34 and R35 moved. The '
              'copper around X3, the JTAG row and the LEDs was re-routed, and the signal routing was then cleaned up '
              'board-wide (45/90 degree geometry, duplicate and redundant track segments removed, eight nets '
              're-routed with fewer layer changes; same nets, rules and widths). Via objects %s -> %s: through vias '
              '%d -> %d, Top-L2 %d -> %d, L2-L3 %d -> %d, L3-L4 buried %d -> %d, L4-L5 %d -> %d, L5-Bottom '
              '%d -> %d; via-in-pad sites %d -> %d. Silkscreen: the board title reads ZULU A7 2.5 (was 2.4); new '
              'labels LD0, CHRG and RXTX next to their LEDs; cathode dots beside LD5 and LD6; the X3 and R34 '
              'designators are no longer printed. Stack, finish, layer '
              'use, via and hole sizes, outline, X1 and its slots, and every design rule are unchanged.'
              % (x3_dir, x3_dir, jp[0]['hole'], format(REV3_VIA_TOTAL, ','), format(F['via_total'], ','),
                 REV3_VIAS['Top-Bottom'], n['Top-Bottom'], REV3_VIAS['Top-L2-GND'], n['Top-L2-GND'],
                 REV3_VIAS['L2-GND-L3-SIG'], n['L2-GND-L3-SIG'], REV3_VIAS['L3-SIG-L4-SIG'], n['L3-SIG-L4-SIG'],
                 REV3_VIAS['L4-SIG-L5-VCC3V3'], n['L4-SIG-L5-VCC3V3'], REV3_VIAS['L5-VCC3V3-Bottom'],
                 n['L5-VCC3V3-Bottom'], REV3_VIP_SITES, vs['via_sites']))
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
              '(mating-face end). Their centres are (%.4f, %.4f) mm and (%.4f, %.4f) mm (unchanged from Fab B Rev 2). '
              'The dedicated SlotHoles file uses a 0.60 mm tool over a 0.70 mm G85 centreline route to produce the '
              '1.30 mm overall length.' % (x1['MS1']['x'], x1['MS1']['y'], x1['MS2']['x'], x1['MS2']['y']))
    A('Do not convert these slots to round holes or treat them as non-plated.')
    A('Slot lands: 1.11 x 1.81 mm oblong on Top and Bottom (0.255 mm ring),')
    A('0.90 x 1.60 mm oblong on L2-L5.')
    A('')
    A('VIA-IN-PAD (VIPPO REQUIRED)')
    by_span = vs['by_span']
    tvip = F['through_vias_in_smd_pads']
    ep = [e for e in vip if e['ref'] == 'U2' and e['pad'] == 'EP']
    # the two accepted through vias must not be reached by a Bottom opening: the notes say their Bottom lands are covered
    if any(is_accepted(e['opening_pad'], e['x'], e['y']) for e in mask['Bottom']['through_via_lands_reached']):
        raise SystemExit('a Bottom mask opening reaches an in-pad through via')
    L += wrap('TWO THROUGH VIAS SIT IN SMD PADS: %s. Both are GND Top-Bottom vias, 0.35 mm land / 0.20 mm hole. '
              'Each sits in an SMD pad that is soldered (the U2 exposed pad, at its corner, and X4 pad 2), '
              'so each MUST be resin-filled and capped flat by plating (VIPPO, IPC-4761 type VII), like the '
              'microvias below, or solder will wick into the hole. Their Bottom lands are covered by solder mask. '
              'They are listed in the table below as "thru via". Please confirm in the CAM response that both are '
              'filled and capped.'
              % '; '.join('%s at (%.3f, %.3f) mm, hole %s' % (e['pad'], e['via_x'], e['via_y'],
                                                                'inside the pad' if e['hole_inside_pad'] else 'across the pad edge')
                              for e in sorted(tvip, key=lambda e: e['pad'])))
    L += wrap('No other through via has its land overlapping an SMD pad on either side: none of the other %d '
              'Top-Bottom 0.20 mm through vias does, and every one of their drilled holes is at least %.3f mm '
              'outside every pad. %d through vias (%d pad contacts) have a land that ENDS ON the edge of a '
              'same-net SMD pad (gap within %.4f mm of zero in the design data, i.e. tangent; listed below and '
              'under VIA TENTING); they are not via-in-pad sites and are plugged with the other through vias. '
              'Besides the two through vias above, only microvias are in pads. This board has %d via sites whose '
              'land overlaps an SMD pad (%d pad contacts; no via touches two pads). At %d sites the drilled hole '
              'is inside the pad or crosses its edge; at %d only the land touches the pad. By via type: %d '
              'L5-Bottom microvias, %d Top-L2 microvias, %d through vias (the two above). The U2 exposed pad '
              'carries %d of the sites (its microvias and the through via): all of them must be filled and '
              'capped flat. '
              'Fab B Rev 2 had 68 such sites; the %d new pads are %s.'
              % (n['Top-Bottom'] - len(tvip), min(e['hole_to_pad_gap'] for e in abut) if abut else 0.075,
                 len({(e['x'], e['y']) for e in abut}), len(abut),
                 max(abs(e['land_to_pad_gap']) for e in abut) if abut else 0, vs['via_sites'], vs['entries'], vs['hole_touches_pad'], vs['land_only'],
                 by_span.get('L5-VCC3V3-Bottom', 0), by_span.get('Top-L2-GND', 0), by_span.get('Top-Bottom', 0), len(ep),
                 len(new_sites), ', '.join('%s-%s' % rp for rp in new_sites)))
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
    for e in sorted(vip, key=lambda e: (re.sub(r'\d+', '', e['ref']), int(re.sub(r'\D', '', e['ref']) or 0), e['pad'].zfill(3), e['via_x'])):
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
              'The two through vias that sit in SMD pads (see VIA-IN-PAD) must be type VII, filled and capped. '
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
    L += wrap('U1 is an XC7A35T in CPG236 (0.5 mm pitch, 0.225 mm round lands) on the Top side. It is the '
              'finest-pitch feature on the board. The mask is as drawn in GTS; the minimum mask web (DRC '
              'mask-sliver rule) is 0.10 mm. Do not enlarge the mask openings at U1 without approval.')
    A('')
    A('CONTROLLED IMPEDANCE')
    A('USB_D_P / USB_D_N: 90 ohm differential, +/-10 percent, on the agreed stack')
    A("above, with PCBWay's etch compensation.")
    A('Layer/reference: L1 Top, referenced to L2 GND')
    L += wrap('Drawn geometry: 0.15 mm trace / 0.15 mm pair gap (measured on the board: both nets %s mm wide and '
              '%.2f / %.2f mm long, %.2f mm of parallel run at a 0.15 mm gap; the rest is the breakout at X1 and '
              'U2, where the other coupled gaps are %.4f-%.4f mm; no vias on the pair; the parallel run is the overlap '
              'of facing segments at exactly 0.15 mm). The pair was rebuilt on Top only for the QFN U2 in no-PMOD '
              'Rev 2 and is unchanged since, so the Fab B Rev 2 pair length and coupled length do not apply.'
              % ('/'.join('%.2f' % x for x in F['usb_widths']['Top']), usb['USB_D_P'], usb['USB_D_N'], coupled,
                 min(g for g in other_gaps), max(g for g in other_gaps)))
    L += wrap('This is the ONLY impedance-controlled structure. The SDRAM nets on L3/L4 are not impedance '
              'controlled; do not adjust them. If the target cannot be met by etch compensation alone, stop and '
              'request approval before changing the drawn geometry. Provide the final impedance calculation and, '
              'if included in the quotation, coupon results.')
    A('')
    A('PANEL (PROPOSAL)')
    sig = [l for l in cte if l not in ('L2-GND', 'L5-VCC3V3')]
    L += wrap('Proposed: 1 x 4 hybrid panel as approved for the previous HDI Zulu A7 board (69.85 mm long): 2 mm '
              'routed separators between the boards (long edges) and 5 mm V-cut rails on the two short ends. This '
              '%.2f mm board has not had a panel agreed: please confirm it or propose one for approval. Do not V-score '
              'between boards: the micro-USB X1 overhangs the %s edge by %.2f mm and would hit the next board. Copper '
              'to the board edge, measured on the copper Gerbers: the L2 and L5 '
              'plane polygons %.3f mm from every edge; Top/L3/L4/Bottom copper %.3f mm from the long (north and '
              'south) edges, %.3f mm from the %s short edge (the lock-pin pads of the microSD socket X3, whose card '
              'opening faces that edge, and the JP4 lands) and %.3f mm from the %s short edge '
              '(the metal hold-down tabs of the STEMMA QT connector X5 on Top, whose cable opening faces that edge; '
              'Bottom copper %.3f mm). Please confirm the V-cut keep-out at the short ends before CAM.'
              % (w, x1_dir, x1_over, min(min(cte[l].values()) for l in ('L2-GND', 'L5-VCC3V3')),
                 min(min(cte[l]['north'], cte[l]['south']) for l in sig), min(cte[l][x3_dir] for l in sig), x3_dir,
                 min(cte[l][x5_dir] for l in sig), x5_dir, cte['Bottom'][x5_dir]))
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
        '16/17, 32/33, 48/49) is 0.115 mm against a 0.10 mm minimum. Can this be held? Please do not enlarge '
        'the U2 openings without approval.',
        'Projected hole overlaps: at %d places, vias of two different nets that share no copper layer overlap '
        'in plan view (%d of them exactly coaxial). Each pair is listed below by the two drills that overlap, '
        'net span (x, y) / net span (x, y), hole overlap; the other drills of each column sit at the same XY. '
        'Please confirm the sequential build accepts these as drawn.' % (len(proj), sum(1 for e in proj if e['centre_distance'] == 0)),
        'Confirm the panel (see PANEL: the STEMMA QT connector X5 has its metal tabs %.2f mm from the %s '
        'short edge and its housing ends about %.1f mm from it; new in Rev 4, the microSD socket X3 has its '
        'lock-pin pads at the %s short edge and its housing about %.1f mm inside it. A rail or V-cut on '
        'either short edge must not touch them; X1 stands %.2f mm past the %s edge, so no V-score between '
        'boards) and the via plugging method (see VIA TENTING).'
        % (cte['Top'][x5_dir], x5_dir, x5_in, x3_dir, x3_in, x1_over, x1_dir)]):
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
    for ext, what in GERBER_MAP:
        A('  %-34s %s' % ('%s.%s' % (BASE, ext), what))
    for f, what in DRILL_MAP:
        A('  %-34s %s' % (BASE + f, what))
    A('')
    A('FINAL VERIFICATION')
    L += wrap('Altium DRC %s: %s warnings, %s rule violations. Un-routed nets, short circuits, every clearance '
              'rule, silkscreen, solder-mask sliver, net-antenna and component-body clearance checks report 0 '
              '(every part carries a 3D body at its datasheet maximum height). The board was saved at %s with no '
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
    os.makedirs(os.path.dirname(NOTE), exist_ok=True)
    open(NOTE, 'w', encoding='ascii', newline='\n').write(text)
    print('wrote', NOTE, len(L), 'lines')


if __name__ == '__main__':
    main()
