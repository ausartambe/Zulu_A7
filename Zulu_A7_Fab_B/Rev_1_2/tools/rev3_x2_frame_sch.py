"""Fab B Rev 3 (2026-12-10): sheet 2's X2 note frame clips its last four lines; grow it and reflow 14 -> 12 lines.

WHY (review of the Rev 3 release, 2026-12-10): text frame UniqueID RQLMHDNL (RECORD=28, FontID 4 = Courier New 8,
WordWrap=T, ClipToRect=T) is 80 units high (Location.Y 1189, Corner.Y 1269) and holds 14 '~1' lines. Altium prints
only the lines that fit whole, so the exported schematic PDF (page 3) shows lines 1-10; lines 11-14 -- the landing
size, the THREE grounds / pin 18 / pin 22 VU facts and the Rev 3 strip split tools/rev3_x2_sch.py wrote -- never
print. Rev 2 clips the same way (same frame). tools/rev3_x2_sch_proof.py check 7 tested only the line width.

MEASURED on Imported zulu_a7.PrjPcb/zulu_a7_fab_b_schematic.pdf (exported 2026-12-10 04:52, page 3; --pdf repeats it):
  the sheet (1063 x 1343 units, portrait) is the page's filled rectangle: 0.44856 pt / unit across, 0.44847 down;
  the 10 printed lines sit 8.02 units apart (one gap 7.49, PDF rounding; mean 7.96). 10 lines need 79.6 <= 80 and
  print; an 11th needs 87.6 > 80 and is dropped, which is the clip. 14 lines need 14 x 8.02 = 112.3 units.
  Character advance 4.275 units (rev3_x2_sch.CHAR_UNITS: line 1, 86 characters over 367.5 units).

ROOM (record coordinates, every drawn object on sheet 2, clearance >= 10 units, X kept at 80..520.86):
  above: the drawing-frame line (sheet-level polyline Y 1304, LineWidth 1, ink to 1303.5): Corner.Y <= 1293.5;
  below: X2's Comment 'ZULU-CONN' (UniqueID GBWPYZQR at 245/1174, Courier New 8, top 1182): Location.Y >= 1192
  (today's 1189 is 7 units from it, pre-existing). That leaves at most 101.5 units: 12 lines (96.3), not 13 (104.3)
  and not 14 (112.3). The room check sizes texts larger than printed (TEXT_H), so it puts the bottom at 1194. The dry run re-checks this against every drawn object and lists the nearest ones.
So 14 lines cannot fit. The minimal alternative, done here: grow the frame to the 99 units there is room for
(Location.Y 1189 -> 1194, Corner.Y 1269 -> 1293; 12 lines take 96.3, 2.7 spare) and reflow the same text into 12
lines. Lines 1-7 (pin map, landing positions) stay verbatim. The landing paragraph goes from 5 lines to 4 and drops
the second 'lands'. The power facts and the Rev 3 strip split go from 3 lines to 2; 'external power is USB or the LiPo
on X4' becomes 'VOUT: USB or X4 LiPo', and 'as in Rev 1' is the one phrase dropped. Lines stay <= 100 characters
(the frame takes 103). The frame does not move sideways: the X extents stay as they are.

This script edits exactly one record: RQLMHDNL's Location.Y, Corner.Y and Text, in place (field order and every other
byte of the record and of the sheet kept). The record count, Weight, NULs, owners and the netlist cannot change.

    python -B tools/rev3_x2_frame_sch.py                    DRY RUN (default): plan, room check, PDF measure; writes nothing
    python -B tools/rev3_x2_frame_sch.py --preview PATH     the same, plus the would-be sheet written to a COPY at PATH
    python -B tools/rev3_x2_frame_sch.py --write            writes zulu_a7_2.SchDoc; backups/*.pre-rev3-x2-frame first
    python -B tools/rev3_x2_frame_sch.py --pdf PATH         measure / check another exported schematic PDF

Run after tools/rev3_x2_sch.py (it plans on that script's 14-line frame). Re-running rev3_x2_sch.py --write would put
the clipped frame back; tools/rev3_x2_sch_proof.py check 8 (frame height) then fails. --write refuses while X2.EXE
(Altium) is running at all, and when the sheet cannot be opened exclusively. Close Altium first; afterwards run
tools/rev3_x2_sch_proof.py, open the project, Validate, and re-export the schematic PDF (page 3 must show 12 lines).
"""
import argparse
import os
import shutil
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import rev3_x2_sch as W  # noqa: E402  (puts Asar_feather/Rev_1/tools on sys.path: schdoc)
from schdoc import field, join, owner, read_stream, set_field, split, write_stream  # noqa: E402
import sync_sch_common as C  # noqa: E402  (check_sheet, duplicate_uids, strip_field)

S2 = W.S2
SHEET = os.path.join(W.PRJ, S2)
PDF = os.path.join(W.PRJ, 'zulu_a7_fab_b_schematic.pdf')
SUFFIX = '.pre-rev3-x2-frame'
FRAME_UID = W.FRAME_UID

# measured on the 2026-12-10 PDF, page 3 (see the docstring); PITCH is the largest line-to-line gap, so a frame that
# passes N x PITCH <= height has margin over the mean (7.96)
PITCH = 8.02
CLEAR = 10.0                            # units kept free around the grown frame
MAX_CHARS = 100                         # per line; the frame takes 103 at 4.275 units / character
# 0.6 em per character and 1.15 em per line, with em = the font size in units: both above what the PDF shows
# (Courier New 8: 4.275 / 8 = 0.534, 8.02 / 8 = 1.0), so the room check errs towards a collision
TEXT_W, TEXT_H = 0.6, 1.15

OLD = {'Location.X': '80', 'Location.Y': '1189', 'Corner.X': '520', 'Corner.X_Frac': '85933', 'Corner.Y': '1269',
       'FontID': '4', 'WordWrap': 'T', 'ClipToRect': 'T', 'Alignment': '1'}
NEW = {'Location.Y': '1194', 'Corner.Y': '1293'}

# the 14 lines as tools/rev3_x2_sch.py left them (its FRAME edits applied to the Rev 2 text), matched in full
OLD_LINES = [
    'X2: 40 pins on a 2.54 mm grid, rows 22.86 mm (0.900 in) apart, numbered 1-40 straight ',
    'through from the right and skipping both landings.  The two rows are mirror images. ',
    'TOP ROW, x 59.69 down to 1.27: GND (pin 1), CHAN-CLK (2), CHAN0..CHAN6 (3-9), ',
    '  then CHAN7..CHAN13 (10-16), GND, +3.3V, +1.8V, +1.0V (17-20). ',
    'BOTTOM ROW, x 59.69 down to 1.27: GND, VU, RST# (pins 21-23), CHAN14..CHAN19 (24-29), ',
    '  then CHAN20..CHAN28 (30-38), ANALOG-IO0, ANALOG-IO1 (39, 40). ',
    'FOUR positions in each row -- x 36.83, 34.29, 31.75, 29.21, between pins 9 and 10 above ',
    '  and between pins 29 and 30 below -- are RESERVED, not spare: the edge-mounted ',
    '  micro-USB X1 lands on the top row, the side-entry LiPo header X4 ',
    '  (JST S2B-PH-SM4-TB, top-side SMT) lands on the bottom row opposite it. ',
    '  Each landing is 12.70 mm between the neighbouring pin centres, 11.176 mm clear. ',
    'THREE grounds: pins 1, 17, 21.  Pin 18 is the only +3.3V pin.  Pin 22 VU is the ',
    '  LTC3556 PowerPath output (VOUT): external power is USB or the LiPo on X4. ',
    '  Rev 3: a 1x9 and a 1x11 strip per row (pins 1-9, 10-20, 21-29, 30-40), as in Rev 1.',
]
NEW_LINES = OLD_LINES[:7] + [
    '  and between pins 29 and 30 below -- are RESERVED, not spare: the edge-mounted micro-USB X1 lands ',
    '  on the top row, the side-entry LiPo header X4 (JST S2B-PH-SM4-TB, top-side SMT) on the bottom row ',
    '  opposite it.  Each landing is 12.70 mm between the neighbouring pin centres, 11.176 mm clear. ',
    'THREE grounds: pins 1, 17, 21.  Pin 18 is the only +3.3V pin.  Pin 22 VU is the LTC3556 PowerPath ',
    '  output (VOUT: USB or X4 LiPo).  Rev 3 strips: 1x9 + 1x11 per row (pins 1-9, 10-20, 21-29, 30-40).',
]


def num(b, k):
    v, f = field(b, k), field(b, k + '_Frac')
    return None if v is None else int(v) + (int(f) if f else 0) / 1e5


def frame_box(b):
    """(x0, y0, x1, y1) of a text frame record"""
    return num(b, 'Location.X'), num(b, 'Location.Y'), num(b, 'Corner.X'), num(b, 'Corner.Y')


def need(lines):
    """units of frame height N lines take (measured pitch)"""
    return len(lines) * PITCH


def frame_index(recs):
    hits = [i for i, (h, b) in enumerate(recs) if field(b, 'UniqueID') == FRAME_UID]
    if len(hits) != 1 or field(recs[hits[0]][1], 'RECORD') != '28':
        raise SystemExit('Refusing: %d records with UniqueID %s, or not a text frame' % (len(hits), FRAME_UID))
    return hits[0]


# ---- what is drawn on the sheet, in record coordinates ----
def fonts(recs):
    """{FontID: size} from the sheet record (RECORD=31)"""
    s = next(b for h, b in recs if field(b, 'RECORD') == '31')
    return {str(k): int(field(s, 'Size%d' % k) or 10) for k in range(1, int(field(s, 'FontIdCount')) + 1)}


def text_box(x, y, text, size, orient, just):
    """bbox of a single-line text: Location (x, y) is the Justification point (0 bottom-left .. 8 top-right) of the
    unrotated text, turned by Orientation x 90 degrees about it"""
    w, h = len(text) * TEXT_W * size, TEXT_H * size
    u0, v0 = -w * (just % 3) / 2, -h * (just // 3) / 2
    pts = [(u0, v0), (u0 + w, v0), (u0, v0 + h), (u0 + w, v0 + h)]
    for _ in range(orient % 4):
        pts = [(-v, u) for u, v in pts]
    return (x + min(p[0] for p in pts), y + min(p[1] for p in pts), x + max(p[0] for p in pts), y + max(p[1] for p in pts))


def drawn(recs):
    """[(index, RECORD, (x0, y0, x1, y1), what)] of every object Altium draws on the sheet. Component children are
    drawn only for the component's current part (OwnerPartId -1 or CurrentPartId) and display mode; hidden
    designators / parameters / pins are not drawn. Text sizes err large (TEXT_W, TEXT_H)."""
    size = fonts(recs)
    vis, part, out = {}, {}, []
    for i, (h, b) in enumerate(recs):
        r, o = field(b, 'RECORD'), owner(b)
        if r == '1':
            part[i] = (field(b, 'CurrentPartId') or '1', field(b, 'DisplayMode') or '0')
        anc = o if o and o > 0 else None
        while anc is not None and anc not in part:
            a = owner(recs[anc][1])
            anc = a if a and a > 0 else None
        ok = vis.get(o, True) if o and o > 0 else True
        if anc is not None and r != '1':
            pid = field(b, 'OwnerPartId')
            ok &= pid in (None, '-1', '0', part[anc][0]) and (field(b, 'OwnerPartDisplayMode') or '0') == part[anc][1]
        if field(b, 'IsHidden') == 'T' or (r == '2' and int(field(b, 'PinConglomerate') or 0) & 4):
            ok = False
        vis[i] = ok
        if not ok or i == 0:
            continue
        lw = int(field(b, 'LineWidth') or 0) / 2 + 0.5
        x, y = num(b, 'Location.X'), num(b, 'Location.Y')
        x, y = x or 0.0, y or 0.0
        t = field(b, 'Text') or ''
        if r in ('4', '25', '34', '41'):
            if r == '41' and field(b, 'ShowName') == 'T':
                t = '%s: %s' % (field(b, 'Name'), t)
            if t:
                fs = size.get(field(b, 'FontID') or '1', 10)
                out.append((i, r, text_box(x, y, t, fs, int(field(b, 'Orientation') or 0),
                                           int(field(b, 'Justification') or 0)), t[:40]))
        elif r in ('6', '7', '27', '5'):
            n = int(field(b, 'LocationCount') or 0)
            xs = [num(b, 'X%d' % k) or 0.0 for k in range(1, n + 1)]
            ys = [num(b, 'Y%d' % k) or 0.0 for k in range(1, n + 1)]
            if n:
                out.append((i, r, (min(xs) - lw, min(ys) - lw, max(xs) + lw, max(ys) + lw), '%d points' % n))
        elif r in ('10', '14', '28', '30', '209'):
            x1, y1 = num(b, 'Corner.X'), num(b, 'Corner.Y')
            out.append((i, r, (min(x, x1) - lw, min(y, y1) - lw, max(x, x1) + lw, max(y, y1) + lw),
                        (t.split('~1')[0][:40] if r in ('28', '209') else 'box')))
        elif r in ('8', '11', '12'):
            rx, ry = num(b, 'Radius') or 0.0, num(b, 'SecondaryRadius') or num(b, 'Radius') or 0.0
            out.append((i, r, (x - rx - lw, y - ry - lw, x + rx + lw, y + ry + lw), 'r %.1f' % rx))
        elif r == '29':
            out.append((i, r, (x - 3, y - 3, x + 3, y + 3), 'junction'))
        elif r == '2':
            # the pin line runs PinLength from Location; the name / number texts sit along it. Both directions are
            # covered, plus the longer text, so the box holds the pin whichever end Location is
            ln = (num(b, 'PinLength') or 0.0) + max(len(field(b, 'Name') or ''), len(field(b, 'Designator') or '')) * 4.5
            out.append((i, r, (x - ln, y - 8, x + ln, y + 8) if int(field(b, 'PinConglomerate') or 0) % 2 == 0
                        else (x - 8, y - ln, x + 8, y + ln), 'pin %s' % field(b, 'Designator')))
        elif r == '17':
            ext = 25 + len(t) * TEXT_W * size.get(field(b, 'FontID') or '1', 10)
            out.append((i, r, (x - ext, y - ext, x + ext, y + ext), 'power %s' % t))
        elif r in ('1', '31', '44', '45', '46', '47', '48') or field(b, 'Location.X') is None:
            continue                                    # not drawn itself / no position
        else:
            out.append((i, r, (x - 25, y - 25, x + 25, y + 25), 'RECORD %s (not modelled: 25-unit box)' % r))
    return out


def gap(a, b):
    """clear distance between two boxes (0 if they touch or overlap)"""
    dx = max(b[0] - a[2], a[0] - b[2], 0.0)
    dy = max(b[1] - a[3], a[1] - b[3], 0.0)
    return (dx * dx + dy * dy) ** 0.5


def room(recs, box):
    """(objects closer than CLEAR to box, nearest objects whose X span meets the box's, above and below)"""
    fi = frame_index(recs)
    objs = [o for o in drawn(recs) if o[0] != fi]
    hit = sorted((gap(o[2], box), o) for o in objs if gap(o[2], box) < CLEAR)
    col = [o for o in objs if o[2][2] > box[0] and o[2][0] < box[2]]
    above = sorted((o[2][1] - box[3], o) for o in col if o[2][1] >= box[3])[:3]
    below = sorted((box[1] - o[2][3], o) for o in col if o[2][3] <= box[1])[:3]
    return hit, above, below


# ---- the edit ----
def apply_fix(recs):
    """sheet 2 records with rev3_x2_sch.py's 14-line frame -> the same records with the frame grown and reflowed.
    Refuses unless the frame is exactly OLD / OLD_LINES. Used by tools/rev3_x2_sch_proof.py too."""
    out = [list(r) for r in recs]
    i = frame_index(recs)
    b = recs[i][1]
    bad = ['%s=%s' % (k, field(b, k)) for k, v in OLD.items() if field(b, k) != v]
    if bad or field(b, 'Location.Y_Frac') or field(b, 'Corner.Y_Frac') or field(b, 'Location.X_Frac'):
        raise SystemExit('Refusing: frame %s geometry is not the expected %s: %s' % (FRAME_UID, OLD, bad or 'Y_Frac'))
    if W._text(b).split('~1') != OLD_LINES:
        raise SystemExit('Refusing: frame %s text is not the 14 lines tools/rev3_x2_sch.py wrote' % FRAME_UID)
    for k, v in NEW.items():
        b = set_field(b, k, v)
    out[i][1] = set_field(b, 'Text', '~1'.join(NEW_LINES))
    return out


def only_frame_fields_changed(a, b):
    """True when two bodies differ at most in the values of Text, Location.Y and Corner.Y (field order kept)"""
    for k in ('Text', 'Location.Y', 'Corner.Y'):
        a, b = C.strip_field(a, k), C.strip_field(b, k)
    return a == b


def checks(recs, out):
    """refuses unless out = recs with only the frame's three fields changed and the new frame fits and is clear"""
    i = frame_index(recs)
    changed = [k for k, ((_, a), (_, b)) in enumerate(zip(recs, out)) if a != b]
    if changed != [i] or len(out) != len(recs) or not only_frame_fields_changed(recs[i][1], out[i][1]):
        raise SystemExit('Refusing: the edit would change records %s, expected only %d (Text / Location.Y / Corner.Y)'
                         % (changed[:10], i))
    C.check_sheet(out, C.duplicate_uids(recs))
    if field(out[0][1], 'Weight') != field(recs[0][1], 'Weight'):
        raise SystemExit('Refusing: Weight would change')
    b = out[i][1]
    lines = W._text(b).split('~1')
    x0, y0, x1, y1 = frame_box(b)
    cap = (x1 - x0) / W.CHAR_UNITS
    if need(lines) > y1 - y0:
        raise SystemExit('Refusing: %d lines need %.1f units, the frame is %.1f' % (len(lines), need(lines), y1 - y0))
    longest = max(len(s.rstrip()) for s in lines)
    if longest > MAX_CHARS or longest > cap:
        raise SystemExit('Refusing: a line of %d characters (limit %d, frame takes %.0f)' % (longest, MAX_CHARS, cap))
    for s in lines:
        if not W.ascii_ok(s):
            raise SystemExit('Refusing: a | , ~1 or non-ASCII character in %r' % s)
    hit, _, _ = room(out, (x0, y0, x1, y1))
    if hit:
        raise SystemExit('Refusing: drawn objects within %.0f units of the new frame: %s'
                         % (CLEAR, ['#%d R%s %s %.1f' % (o[0], o[1], o[3], d) for d, o in hit[:8]]))
    if [bb for _, bb in split(join(out))] != [bb for _, bb in out]:
        raise SystemExit('Refusing: the sheet does not survive join / split')


def plan(path=SHEET):
    """read the sheet (and its backup, if --write ran before), apply the fix; returns what main() prints / writes"""
    cur = split(read_stream(path))
    bak = os.path.join(W.BAK, S2 + SUFFIX)
    have_bak = os.path.exists(bak)
    base = split(read_stream(bak)) if have_bak else cur
    fi = frame_index(base)
    if have_bak:
        stray = [i for i, ((_, a), (_, b)) in enumerate(zip(base, cur)) if a != b and i != fi]
        if len(base) != len(cur) or stray:
            raise SystemExit('Refusing: %s differs from its backup outside the frame (%d vs %d records, stray %s)'
                             % (S2, len(cur), len(base), stray[:10]))
    out = apply_fix(base)
    checks(base, out)
    return {'path': path, 'cur': cur, 'base': base, 'out': out, 'have_bak': have_bak, 'fi': fi}


# ---- the exported PDF ----
def pdf_report(pdf, recs):
    """(lines of the sheet's frame text found on the PDF page that carries them, page, facts) -- the scale comes
    from the sheet's filled page rectangle, the pitch from the printed frame lines"""
    import pymupdf
    b = recs[frame_index(recs)][1]
    want = [s.rstrip() for s in W._text(b).split('~1')]
    s = next(bb for h, bb in recs if field(bb, 'RECORD') == '31')
    sx, sy = int(field(s, 'CustomX')), int(field(s, 'CustomY'))
    if field(s, 'WorkspaceOrientation') == '1':
        sx, sy = sy, sx                                 # portrait: CustomX is the long side
    doc = pymupdf.open(pdf)
    for pno, page in enumerate(doc):
        spans = [(sp['text'].rstrip(), sp['origin']) for blk in page.get_text('dict')['blocks']
                 for ln in blk.get('lines', []) for sp in ln['spans']]
        if not any(t == want[0] for t, _ in spans):
            continue
        sheet = max((d['rect'] for d in page.get_drawings() if d.get('fill')), key=lambda r: r.width * r.height)
        kx, ky = sheet.width / sx, sheet.height / sy
        found = [(k, next(o for t, o in spans if t == w)) for k, w in enumerate(want) if any(t == w for t, _ in spans)]
        base = [(sheet.y1 - o[1]) / ky for _, o in found]
        gaps = [a - c for a, c in zip(base, base[1:])]
        facts = {'page': pno + 1, 'pt_per_unit': (round(kx, 5), round(ky, 5)), 'baselines': [round(v, 2) for v in base],
                 'pitch_mean': round(sum(gaps) / len(gaps), 3) if gaps else None,
                 'pitch_max': round(max(gaps), 3) if gaps else None, 'x0': round((found[0][1][0] - sheet.x0) / kx, 2)}
        doc.close()
        return [k for k, _ in found], len(want), facts
    doc.close()
    return [], len(want), {'page': None}


def main():
    ap = argparse.ArgumentParser(description=__doc__.split('\n')[0])
    ap.add_argument('--write', action='store_true', help='write zulu_a7_2.SchDoc (default: dry run)')
    ap.add_argument('--preview', metavar='PATH', help='also write the would-be sheet to a copy at PATH (outside the project)')
    ap.add_argument('--pdf', default=PDF, help='exported schematic PDF to measure / check (default: the project one)')
    ap.add_argument('--altium-not-on-rev3', action='store_true',
                    help='allow --write while X2.EXE runs, when it is known to hold no Rev_3 document (exclusive open still required)')
    args = ap.parse_args()

    P = plan()
    fi, base, out = P['fi'], P['base'], P['out']
    ob, nb = base[fi][1], out[fi][1]
    print('%s: %d records, Weight %s; backup %s; frame %s is record %d (RECORD=28)'
          % (S2, len(out), field(out[0][1], 'Weight'), 'exists' if P['have_bak'] else 'not yet', FRAME_UID, fi))
    for tag, b in (('BEFORE', ob), ('AFTER ', nb)):
        x0, y0, x1, y1 = frame_box(b)
        lines = W._text(b).split('~1')
        print('%s  Location %.0f/%.0f  Corner %.5f/%.0f  height %.0f  %d lines need %.1f (pitch %.2f)  longest %d chars'
              % (tag, x0, y0, x1, y1, y1 - y0, len(lines), need(lines), PITCH, max(len(s.rstrip()) for s in lines)))
    print('BEFORE record: %r' % ob)
    print('AFTER  record: %r' % nb)
    print('AFTER  lines:\n      ' + '\n      '.join(W._text(nb).split('~1')))
    box = frame_box(nb)
    hit, above, below = room(out, box)
    print('room: %d drawn objects within %.0f units of the new frame %s' % (len(hit), CLEAR, tuple(round(v, 2) for v in box)))
    for tag, lst in (('above', above), ('below', below)):
        for d, o in lst:
            print('  nearest %s: %.1f units  #%d RECORD=%s %s  box %s' % (tag, d, o[0], o[1], o[3],
                                                                       tuple(round(v, 1) for v in o[2])))
    if os.path.exists(args.pdf):
        try:
            got, n, f = pdf_report(args.pdf, P['cur'])
            print('PDF %s: page %s prints %d of the current frame text\'s %d lines %s; %s'
                  % (os.path.basename(args.pdf), f['page'], len(got), n, [k + 1 for k in got], f))
        except ImportError:
            print('PDF check skipped: pymupdf not installed')
    data = join(out)
    todo = [b for _, b in out] != [b for _, b in P['cur']]
    if args.preview:
        dst = os.path.abspath(args.preview)
        if os.path.commonpath([dst, os.path.abspath(W.REV)]) == os.path.abspath(W.REV):
            raise SystemExit('Refusing: --preview must be outside the Rev_3 folder')
        shutil.copy2(P['path'], dst)
        write_stream(dst, data)
        if read_stream(dst) != data:
            raise SystemExit('preview read-back mismatch')
        print('preview written: %s (a copy of %s with the new FileHeader stream)' % (dst, S2))
    if not args.write:
        print('DRY RUN: nothing written to the project (%s). --write to apply.'
              % ('%s would be written' % S2 if todo else '%s already = backup + fix' % S2))
        return
    running = W.x2exe_running()
    if running and args.altium_not_on_rev3:
        print('X2.EXE is running (%s); --altium-not-on-rev3 given, relying on the exclusive-open check' % running)
    elif running:
        raise SystemExit('Refusing: X2.EXE (Altium) is running (%s). Close it first; nothing written.' % running)
    if not todo:
        print('%s already = backup + fix; nothing written' % S2)
        return
    if not W.exclusive_ok(P['path']):
        raise SystemExit('Refusing: %s is open elsewhere (no exclusive access); nothing written.' % S2)
    os.makedirs(W.BAK, exist_ok=True)
    bak = os.path.join(W.BAK, S2 + SUFFIX)
    if not os.path.exists(bak):
        shutil.copy2(P['path'], bak)
        if [b for _, b in split(read_stream(bak))] != [b for _, b in base]:
            raise SystemExit('Refusing: backup %s does not match what was planned on' % bak)
    write_stream(P['path'], data)
    back = split(read_stream(P['path']))
    if join(back) != data or len(back) != len(base) or field(back[0][1], 'Weight') != field(base[0][1], 'Weight'):
        raise SystemExit('read-back mismatch on %s (restore it from backups/%s%s)' % (S2, S2, SUFFIX))
    print('wrote %s; backup backups/%s%s' % (S2, S2, SUFFIX))
    print('now: python -B tools/rev3_x2_sch_proof.py, open the project in Altium, Validate, re-export the schematic PDF')


if __name__ == '__main__':
    main()
