"""sliver.py -- solder-mask sliver (web) checker for a Fab B route model (fix1 stage, 2026-12-10). Read-only.

    python -B sliver.py <model.json> [--pcb <PcbDoc>] [--limit 0.11] [--near X0,Y0,X1,Y1] [--rules <plan.json>]
      --rules: model the plan's 'mask_rules' (not yet on the board) as new SolderMaskExpansion rules ABOVE every
               existing one (a script-created rule lands at priority 1: FabB_SyncRules.pas header, U2 precedent)
    python -B sliver.py --calibrate                 (the three proofs below, printed as a table)

Mask openings are built the way Altium writes them to GTS/GBS (proven by --calibrate against the released Gerbers):
  * pad positions come from the MODEL (so a plan's moves are seen); the pad's shape, size, rotation and corner radius
    come from the PcbDoc's Pads6 record of the same (ref, pad) -- per side for a multi-layer pad (Top / Bottom size and
    shape), incl. subrecord 6 alternative shapes (rounded rectangle, corner radius % of the smaller half-size);
  * expansion e from the PcbDoc's Rules6 SolderMaskExpansion rules, enabled, highest priority first, scope All or
    InComponent('<ref>') (any other pad scope is refused, not guessed); a pad whose Pads6 mask mode is MANUAL uses its
    own value; a pad with a tent flag has no opening on that side;
  * opening = copper shape grown by e: rect -> rect (sx+2e, sy+2e) with square corners; rounded rect -> (sx+2e, sy+2e)
    with corner radius rc+e; round -> circle / obround of radius r+e; octagon -> octagon of size (sx+2e, sy+2e),
    chamfer = half the smaller half-size (Altium's octagon, as its Gerber macro);
  * vias: no opening when the dominant via rule tents that side (SolderMaskExpansion_Vias: ISTENTINGTOP/BOTTOM TRUE on
    this board); an untented via would be refused here (not modelled), not ignored.
A web (sliver) is the gap between two openings on the same mask layer, 0 < gap.  Overlapping openings merge (no web).
Altium flags gap < MinimumSolderMaskSliver (0.10 mm here, read from Rules6).  Every opening is a convex core (point,
segment or polygon) plus a radius, so gap = core distance - r1 - r2 exactly.
"""
import json
import math
import os
import re
import struct
import sys

import olefile

HERE = os.path.dirname(os.path.abspath(__file__))
REV3 = os.path.abspath(os.path.join(HERE, '..', '..', '..', '..'))
TOOLS = os.path.join(REV3, 'tools')
PCB = os.path.join(REV3, 'Imported zulu_a7.PrjPcb', 'zulu_a7_fab_b.PcbDoc')
PCB_RELEASED = os.path.join(REV3, 'backups', 'zulu_a7_fab_b.PcbDoc.pre-rev3')          # e7c1957d, the Rev 2 release
OUTPUTS = os.path.join(REV3, 'Imported zulu_a7.PrjPcb', 'Project Outputs for zulu_a7_fab_b')
U = 2.54e-6
SUBRECS = {1: 1, 2: 6, 3: 1, 4: 1, 5: 2, 6: 1, 11: 1, 12: 1}
SIDES = ('Top', 'Bottom')
TOUCH = 1e-4      # openings closer than this are one merged opening (Altium flags none: 10 such pairs at 2.2 nm, DRC 0)
EPS = 1e-5        # a web counts as below a limit only if it is below it by more than this (Altium passes 0.0999994)


def i32(b, o):
    return struct.unpack('<i', b[o:o + 4])[0]


def records(data):
    i = 0
    while i + 5 <= len(data):
        t = data[i]
        n = SUBRECS[t]
        i += 1
        subs = []
        for _ in range(n):
            ln = struct.unpack('<I', data[i:i + 4])[0]
            subs.append(data[i + 4:i + 4 + ln])
            i += 4 + ln
        yield t, subs


def kvs(f, stream, key):
    d = f.openstream(stream).read().decode('latin-1', 'replace')
    out = []
    for r in d.split(chr(0)):
        if key in r:
            out.append(dict(x.split('=', 1) for x in r.strip('|').split('|') if '=' in x))
    return out


def mil(v):
    v = (v or '0mil').strip()
    if v.endswith('mil'):
        return float(v[:-3]) * 0.0254
    if v.endswith('mm'):
        return float(v[:-2])
    return float(v) * 0.0254


# ------------------------------------------------------------------------------------------------ PcbDoc reading
def read_pcb(path):
    """{(ref, pad): pad record}, mask rules, sliver minimum -- olefile, read-only."""
    f = olefile.OleFileIO(path)
    comps = [kv.get('SOURCEDESIGNATOR') for kv in kvs(f, 'Components6/Data', 'SOURCEDESIGNATOR=')]
    pads = {}
    for t, subs in records(f.openstream('Pads6/Data').read()):
        if t != 2:
            continue
        name = subs[0][1:1 + subs[0][0]].decode('latin-1')
        b = subs[4]
        ci = struct.unpack('<H', b[7:9])[0]
        ref = comps[ci] if ci < len(comps) else None
        s6 = subs[5]
        alt, cr = None, None
        if len(s6) >= 596:            # KiCad altium_parser_pcb.cpp APAD6 size-and-shape block
            o = 29 * 4 * 2 + 29 + 1 + 1 + 4 + 8 + 32 * 4 * 2 + 1
            alt, cr = s6[o], s6[o + 32]          # index 0 = Top layer (top == bottom on every pad of this board)
            assert (s6[o], s6[o + 32]) == (s6[o + 31], s6[o + 63]), ('top/bottom alt shape differ', ref, name)
        rot = struct.unpack('<d', b[52:60])[0] % 360.0
        per = {}
        for side, so, sh in (('Top', 21, 49), ('Bottom', 37, 51)):
            per[side] = dict(sx=i32(b, so) * U, sy=i32(b, so + 4) * U, shape=b[sh])
        layer = b[0]
        on = ('Top', 'Bottom') if layer == 74 else ('Top',) if layer == 1 else ('Bottom',) if layer == 32 else ()
        key = (ref, name)
        assert key not in pads, ('duplicate pad', key)
        pads[key] = dict(ref=ref, pad=name, x=i32(b, 13) * U, y=i32(b, 17) * U, rot=rot, on=on, per=per,
                         hole=i32(b, 45) * U, alt=alt, cr=cr, tent_top=bool(b[1] & 0x20), tent_bottom=bool(b[1] & 0x40),
                         mask_mode=b[102], mask_manual=i32(b, 90) * U)
    rules = kvs(f, 'Rules6/Data', 'RULEKIND=')
    f.close()
    mrules = sorted([r for r in rules if r.get('RULEKIND') == 'SolderMaskExpansion' and r.get('ENABLED') == 'TRUE'],
                    key=lambda r: int(r.get('PRIORITY', '99')))
    sl = [r for r in rules if r.get('RULEKIND') == 'MinimumSolderMaskSliver' and r.get('ENABLED') == 'TRUE']
    assert len(sl) == 1 and sl[0]['SCOPE1EXPRESSION'] == 'All' and sl[0]['SCOPE2EXPRESSION'] == 'All', sl
    return dict(pads=pads, mask_rules=mrules, sliver_min=mil(sl[0]['MINSOLDERMASKWIDTH']), path=path)


def pad_expansion(P, ref):
    """dominant SolderMaskExpansion rule for a pad of component ref -> (e_top, e_bottom, rule name)"""
    for r in P['mask_rules']:
        s1 = r.get('SCOPE1EXPRESSION', '')
        if s1 == 'IsVia':
            continue
        m = re.fullmatch(r"InComponent\('([^']*)'\)", s1)
        if s1 == 'All' or (m and m.group(1) == ref):
            assert r.get('SCOPE2EXPRESSION', 'All') == 'All'
            et = mil(r.get('EXPANSION'))
            eb = mil(r.get('EXPANSIONBOTTOM')) if r.get('USESEPARATEEXPANSIONS') == 'TRUE' else et
            return et, eb, r['NAME']
        if not m:
            raise SystemExit('mask rule scope not modelled: %r' % s1)
    raise SystemExit('no mask rule for pads of %s' % ref)


def via_tented(P):
    for r in P['mask_rules']:
        s1 = r.get('SCOPE1EXPRESSION', '')
        if s1 in ('IsVia', 'All'):
            return r.get('ISTENTINGTOP') == 'TRUE' and r.get('ISTENTINGBOTTOM') == 'TRUE', r['NAME']
    return False, None


# ------------------------------------------------------------------------------------------------ geometry
def rot_pts(pts, a, x, y):
    c, s = math.cos(math.radians(a)), math.sin(math.radians(a))
    return [(x + px * c - py * s, y + px * s + py * c) for px, py in pts]


def rect_pts(hx, hy):
    return [(hx, hy), (-hx, hy), (-hx, -hy), (hx, -hy)]


def opening(rec, side, x, y, e):
    """(core points, radius, kind) of the mask opening of pad rec on side, centred at (x, y)"""
    q = rec['per'][side]
    sx, sy, sh = q['sx'], q['sy'], q['shape']
    if sh == 1 and rec['alt'] == 9:                       # rounded rectangle (subrecord 6)
        rc = rec['cr'] / 100.0 * min(sx, sy) / 2
        core, r, kind = rect_pts(sx / 2 - rc, sy / 2 - rc), rc + e, 'roundrect %d%%' % rec['cr']
    elif sh == 1:                                         # round: circle or obround
        r = min(sx, sy) / 2
        if abs(sx - sy) < 1e-9:
            core, kind = [(0.0, 0.0)], 'circle'
        elif sx > sy:
            core, kind = [(-(sx - sy) / 2, 0.0), ((sx - sy) / 2, 0.0)], 'obround'
        else:
            core, kind = [(0.0, -(sy - sx) / 2), (0.0, (sy - sx) / 2)], 'obround'
        r += e
    elif sh == 2:
        core, r, kind = rect_pts(sx / 2 + e, sy / 2 + e), 0.0, 'rect'
    elif sh == 3:
        a, b = sx / 2 + e, sy / 2 + e
        c = min(a, b) / 2
        core = [(a, b - c), (a - c, b), (-(a - c), b), (-a, b - c), (-a, -(b - c)), (-(a - c), -b), (a - c, -b), (a, -(b - c))]
        r, kind = 0.0, 'octagon'
    else:
        raise SystemExit('pad shape %d not modelled (%s-%s)' % (sh, rec['ref'], rec['pad']))
    return rot_pts(core, rec['rot'], x, y), r, kind


def pt_seg(p, a, b):
    vx, vy = b[0] - a[0], b[1] - a[1]
    L = vx * vx + vy * vy
    t = 0.0 if L == 0 else max(0.0, min(1.0, ((p[0] - a[0]) * vx + (p[1] - a[1]) * vy) / L))
    return math.hypot(a[0] + t * vx - p[0], a[1] + t * vy - p[1])


def seg_seg(a, b, c, d):
    def o(p, q, r):
        return (q[0] - p[0]) * (r[1] - p[1]) - (q[1] - p[1]) * (r[0] - p[0])
    d1, d2, d3, d4 = o(c, d, a), o(c, d, b), o(a, b, c), o(a, b, d)
    if d1 * d2 < 0 and d3 * d4 < 0:
        return 0.0
    return min(pt_seg(a, c, d), pt_seg(b, c, d), pt_seg(c, a, b), pt_seg(d, a, b))


def edges(pts):
    if len(pts) == 1:
        return [(pts[0], pts[0])]
    if len(pts) == 2:
        return [(pts[0], pts[1])]
    return [(pts[i], pts[(i + 1) % len(pts)]) for i in range(len(pts))]


def inside(p, poly):
    """point in convex polygon (either winding), boundary counts"""
    if len(poly) < 3:
        return False
    sgn = 0
    for a, b in edges(poly):
        cr = (b[0] - a[0]) * (p[1] - a[1]) - (b[1] - a[1]) * (p[0] - a[0])
        if abs(cr) < 1e-12:
            continue
        s = 1 if cr > 0 else -1
        if sgn and s != sgn:
            return False
        sgn = s
    return True


def core_dist(A, B):
    if any(inside(p, B) for p in A) or any(inside(p, A) for p in B):
        return 0.0
    return min(seg_seg(a, b, c, d) for a, b in edges(A) for c, d in edges(B))


def gap(o1, o2):
    return core_dist(o1['core'], o2['core']) - o1['r'] - o2['r']


# ------------------------------------------------------------------------------------------------ model -> openings
def build(model, P, check_sizes=True):
    """per side: list of openings {ref, pad, net, core, r, bbox, e, kind}; also a consistency report"""
    out = {s: [] for s in SIDES}
    warn = []
    for p in model['pads']:
        rec = P['pads'].get((p['ref'], p['pad']))
        if rec is None:
            raise SystemExit('pad %s-%s not in %s' % (p['ref'], p['pad'], P['path']))
        if check_sizes:
            q = rec['per']['Top' if 'Top' in rec['on'] else 'Bottom']
            c, s = abs(math.cos(math.radians(rec['rot']))), abs(math.sin(math.radians(rec['rot'])))
            w, h = q['sx'] * c + q['sy'] * s, q['sx'] * s + q['sy'] * c
            if abs(w - p['w']) > 2e-4 or abs(h - p['h']) > 2e-4:
                warn.append('%s-%s model %.4fx%.4f vs PcbDoc %.4fx%.4f' % (p['ref'], p['pad'], p['w'], p['h'], w, h))
        et, eb, rname = pad_expansion(P, p['ref'])
        if rec['mask_mode'] == 2:
            et = eb = rec['mask_manual']
            rname = 'pad manual'
        elif rec['mask_mode'] != 1:
            raise SystemExit('mask mode %d not modelled (%s-%s)' % (rec['mask_mode'], p['ref'], p['pad']))
        for side, e, tent in (('Top', et, rec['tent_top']), ('Bottom', eb, rec['tent_bottom'])):
            if side not in rec['on'] or tent:
                continue
            core, r, kind = opening(rec, side, p['x'], p['y'], e)
            xs, ys = [c[0] for c in core], [c[1] for c in core]
            out[side].append(dict(ref=p['ref'], pad=p['pad'], net=p['net'], x=p['x'], y=p['y'], core=core, r=r, e=e,
                                  kind=kind, rule=rname, bbox=(min(xs) - r, min(ys) - r, max(xs) + r, max(ys) + r)))
    tented, vrule = via_tented(P)
    vias_on_outer = sum(1 for v in model['vias'] if v['span'][0] == 'Top Layer' or v['span'][-1] == 'Bottom Layer')
    if not tented and vias_on_outer:
        raise SystemExit('vias are not tented by %s: via openings are not modelled' % vrule)
    return out, warn, (tented, vrule, vias_on_outer)


def webs(O, limit, near=None):
    """every pair of openings on one side with gap < limit -> sorted rows; overlapping pairs counted apart"""
    rows, overlaps = [], 0
    for side in SIDES:
        L = O[side]
        if near:
            L = [o for o in L if o['bbox'][2] >= near[0] - 1 and o['bbox'][0] <= near[2] + 1 and
                 o['bbox'][3] >= near[1] - 1 and o['bbox'][1] <= near[3] + 1]
        grid = {}
        for i, o in enumerate(L):
            b = o['bbox']
            for gx in range(int(math.floor(b[0] - limit)), int(math.floor(b[2] + limit)) + 1):
                for gy in range(int(math.floor(b[1] - limit)), int(math.floor(b[3] + limit)) + 1):
                    grid.setdefault((gx, gy), []).append(i)
        seen = set()
        for cell in grid.values():
            for ii, i in enumerate(cell):
                for j in cell[ii + 1:]:
                    k = (min(i, j), max(i, j))
                    if k in seen:
                        continue
                    seen.add(k)
                    a, b = L[k[0]], L[k[1]]
                    ba, bb = a['bbox'], b['bbox']
                    if ba[0] > bb[2] + limit or bb[0] > ba[2] + limit or ba[1] > bb[3] + limit or bb[1] > ba[3] + limit:
                        continue
                    g = gap(a, b)
                    if g < TOUCH:
                        overlaps += 1
                        continue
                    if g < limit - EPS:
                        rows.append((g, side, '%s-%s' % (a['ref'], a['pad']), a['net'], (round(a['x'], 4), round(a['y'], 4)),
                                     '%s-%s' % (b['ref'], b['pad']), b['net'], (round(b['x'], 4), round(b['y'], 4))))
    rows.sort()
    return rows, overlaps


def add_rules(P, rules):
    """plan rules [{name, scope, expansion_mm}] -> P with them on top of the priority list (new rules land at 1)"""
    new = [dict(NAME=r['name'], SCOPE1EXPRESSION=r['scope'], SCOPE2EXPRESSION='All', ENABLED='TRUE', PRIORITY='0',
                EXPANSION='%.6fmil' % (r['expansion_mm'] / 0.0254), RULEKIND='SolderMaskExpansion') for r in rules]
    names = {r['NAME'] for r in P['mask_rules']}
    for r in new:
        assert r['NAME'] not in names, ('rule already on the board', r['NAME'])
    return dict(P, mask_rules=new + P['mask_rules'])


def check(model_path, pcb=PCB, limit=0.11, near=None, quiet=False, rules=None):
    P = read_pcb(pcb)
    if rules:
        P = add_rules(P, rules)
    M = json.load(open(model_path))
    O, warn, via = build(M, P)
    rows, ov = webs(O, limit, near)
    if not quiet:
        print('model %s | shapes+rules %s%s' % (model_path, os.path.basename(pcb), (' + planned rules ' + ', '.join(
            '%s %s %.4f' % (r['name'], r['scope'], r['expansion_mm']) for r in rules)) if rules else ''))
        print('sliver rule %.4f mm; vias tented=%s by %s (%d vias reach Top/Bottom); openings Top %d Bottom %d; '
              'overlapping or touching (merged, gap < %.4f) pairs %d; size warnings %d' % (P['sliver_min'], via[0], via[1], via[2], len(O['Top']),
                                                                   len(O['Bottom']), TOUCH, ov, len(warn)))
        for w in warn[:10]:
            print('  size warning', w)
        print('webs < %.3f: %d (of which < rule %.3f: %d)' % (limit, len(rows), P['sliver_min'],
                                                              sum(1 for r in rows if r[0] < P['sliver_min'] - EPS)))
        for r in rows:
            print('  %.4f %-6s %-8s %-14s %-20s %-8s %-14s %s%s' % (r[0], r[1], r[2], r[3], r[4], r[5], r[6], r[7],
                                                                  '   < RULE' if r[0] < P['sliver_min'] - EPS else ''))
    return dict(rows=rows, overlaps=ov, warn=warn, rule=P['sliver_min'], via=via, O=O, P=P)


# ------------------------------------------------------------------------------------------------ calibration
def gerber_apertures_flashes(path):
    """[(x, y, aperture description)] -- RS-274X metric 4.4, flashes only (refuses draws / regions)"""
    text = open(path, encoding='ascii').read()
    assert '%MOMM*%' in text and '%FSLAX44Y44*%' in text
    assert 'G36' not in text and not re.search(r'D0?1\*', text) and '%LP' not in text, 'draws/regions present'
    params = {}
    for m in re.finditer(r'G04:AMPARAMS\|DCode=(\d+)\|XSize=([\d.]+)mm\|YSize=([\d.]+)mm\|CornerRadius=([\d.]+)mm\|'
                         r'.*?Rotation=([\d.]+)\|.*?Shape=(\w+)\|', text):
        params[int(m.group(1))] = ('macro', m.group(6), float(m.group(2)), float(m.group(3)), float(m.group(4)),
                                   float(m.group(5)))
    ap = {}
    for m in re.finditer(r'%ADD(\d+)([A-Z][A-Z0-9_]*?)(?:,([\d.X]+))?\*%', text):
        code, kind = int(m.group(1)), m.group(2)
        par = [float(v) for v in (m.group(3) or '').split('X') if v]
        ap[code] = params.get(code) or (kind,) + tuple(par)
    out, x, y, cur = [], 0, 0, None
    for line in text.splitlines():
        line = line.strip()
        s = re.fullmatch(r'(?:G54)?D(\d+)\*', line)
        if s and int(s.group(1)) >= 10:
            cur = int(s.group(1))
            continue
        op = re.fullmatch(r'(?:X(-?\d+))?(?:Y(-?\d+))?D0?([23])\*', line)
        if op:
            if op.group(1):
                x = int(op.group(1)) / 10000.0
            if op.group(2):
                y = int(op.group(2)) / 10000.0
            if op.group(3) == '3':
                out.append((x, y, ap[cur]))
    return out


def predicted_aperture(o, rec, side):
    """what the opening o should look like as a Gerber aperture (axis-aligned sizes after rotation)"""
    q = rec['per'][side]
    e = o['e']
    rot = round(rec['rot']) % 180
    sx, sy = (q['sx'], q['sy']) if rot == 0 else (q['sy'], q['sx'])
    if o['kind'].startswith('roundrect'):
        return ('RoundedRectangle', sx + 2 * e, sy + 2 * e, o['r'])
    if o['kind'] == 'circle':
        return ('C', sx + 2 * e)
    if o['kind'] == 'obround':
        return ('O', sx + 2 * e, sy + 2 * e)
    if o['kind'] == 'rect':
        return ('R', sx + 2 * e, sy + 2 * e)
    return ('Octagon', q['sx'] + 2 * e, q['sy'] + 2 * e)


def ap_norm(a):
    if a[0] == 'macro':
        _, shape, xs, ys, cr, rot = a
        if round(rot) % 180 == 90 and shape != 'Octagon':
            xs, ys = ys, xs
        return (shape, xs, ys, cr) if shape == 'RoundedRectangle' else (shape, xs, ys)
    return a


def same_ap(p, g, tol=0.00015):
    if p[0] != g[0] or len(p) != len(g):
        return False
    return all(abs(u - v) <= tol for u, v in zip(p[1:], g[1:]))


def parse_drc(path):
    rows = []
    for m in re.finditer(r'Minimum Solder Mask Sliver Constraint: \(([\d.]+)mm < [\d.]+mm\) Between Pad (\S+?)\(([\d.]+)mm,([\d.]+)mm\) '
                         r'on .*? And Pad (\S+?)\(([\d.]+)mm,([\d.]+)mm\) on .*?\[(Top|Bottom) Solder\]', open(path).read()):
        rows.append((float(m.group(1)), m.group(8), m.group(2), m.group(5)))
    return rows


def calibrate():
    print('=== CALIBRATION 1: released Gerbers (GTS/GBS 2026-12-07 of PcbDoc e7c1957d) vs openings built from '
          'prep/base_cur.json + the released PcbDoc\'s Pads6/Rules6')
    PR = read_pcb(PCB_RELEASED)
    for r in PR['mask_rules']:
        print('  rule %-26s prio %s scope %-22s exp %s%s tent top/bottom %s/%s' % (
            r['NAME'], r['PRIORITY'], r['SCOPE1EXPRESSION'], r.get('EXPANSION'),
            (' bottom ' + r['EXPANSIONBOTTOM']) if r.get('USESEPARATEEXPANSIONS') == 'TRUE' else '',
            r.get('ISTENTINGTOP'), r.get('ISTENTINGBOTTOM')))
    print('  MinimumSolderMaskSliver %.4f mm; pads with MANUAL mask %d, tented pads %d' % (
        PR['sliver_min'], sum(1 for p in PR['pads'].values() if p['mask_mode'] == 2),
        sum(1 for p in PR['pads'].values() if p['tent_top'] or p['tent_bottom'])))
    Mc = json.load(open(os.path.join(HERE, '..', 'prep', 'base_cur.json')))
    O, warn, via = build(Mc, PR)
    print('  base_cur pads %d, vias %d (%d reach Top or Bottom), size warnings %d' % (len(Mc['pads']), len(Mc['vias']), via[2], len(warn)))
    by_kind = {}
    for side, ext in (('Top', 'GTS'), ('Bottom', 'GBS')):
        fl = gerber_apertures_flashes(os.path.join(OUTPUTS, 'zulu_a7_fab_b.' + ext))
        used = set()
        bad = []
        for o in O[side]:
            rec = PR['pads'][(o['ref'], o['pad'])]
            hits = [k for k, f in enumerate(fl) if abs(f[0] - o['x']) < 0.00015 and abs(f[1] - o['y']) < 0.00015 and k not in used]
            pa = predicted_aperture(o, rec, side)
            ok = [k for k in hits if same_ap(pa, ap_norm(fl[k][2]))]
            key = '%s e=%.4f %s' % (o['kind'].split()[0], o['e'], o['rule'])
            d = by_kind.setdefault((side, key), [0, 0])
            if ok:
                used.add(ok[0])
                d[0] += 1
            else:
                d[1] += 1
                bad.append((o['ref'], o['pad'], pa, [ap_norm(fl[k][2]) for k in hits]))
        print('  %s (%s): %d flashes, %d openings predicted, %d matched exactly (position 0.15 um, aperture 0.15 um), '
              '%d flashes unexplained' % (side, ext, len(fl), len(O[side]), len(used), len(fl) - len(used)))
        for b in bad[:8]:
            print('    MISMATCH', b)
    print('  %-8s %-48s %8s %8s' % ('side', 'opening kind / expansion / rule', 'matched', 'missed'))
    for (side, key), (a, b) in sorted(by_kind.items()):
        print('  %-8s %-48s %8d %8d' % (side, key, a, b))
    print('  -> every via is tented: the flash count equals the pad-opening count on both sides (%d vias reach an '
          'outer layer and none has a flash).' % via[2])

    print('\n=== CALIBRATION 2: Altium DRC 2026-12-10 03:51 on the saved Rev 3 board (704a641b) vs this checker on '
          'final/model_saved.json')
    drc = parse_drc(os.path.join(OUTPUTS, 'Design Rule Check - zulu_a7_fab_b.drc'))
    R = check(os.path.join(HERE, '..', 'final', 'model_saved.json'), PCB, limit=0.10, quiet=True)
    mine = {(r[1], frozenset((r[2], r[5]))): r[0] for r in R['rows']}
    print('  %-8s %-10s %-10s %10s %10s %9s' % ('side', 'pad', 'pad', 'Altium', 'sliver.py', 'diff'))
    worst = 0
    for g, side, a, b in drc:
        m = mine.get((side, frozenset((a, b))))
        diff = None if m is None else m - g
        worst = max(worst, abs(diff) if diff is not None else 9)
        print('  %-8s %-10s %-10s %10.3f %10.4f %9s' % (side, a, b, g, m if m is not None else float('nan'),
                                                         '%+.4f' % diff if diff is not None else 'MISSING'))
    extra = [r for r in R['rows'] if (r[1], frozenset((r[2], r[5]))) not in {(s, frozenset((a, b))) for g, s, a, b in drc}]
    print('  Altium violations %d, reproduced %d, worst |diff| %.4f mm (Altium prints 3 decimals), extra pairs < 0.10 '
          'reported by sliver.py: %d' % (len(drc), sum(1 for g, s, a, b in drc if (s, frozenset((a, b))) in mine), worst, len(extra)))
    for r in extra:
        print('    EXTRA', r)

    print('\n=== CALIBRATION 3: the released board (prep/base_cur.json, DRC 0) -- nothing below the rule')
    R0 = check(os.path.join(HERE, '..', 'prep', 'base_cur.json'), PCB_RELEASED, limit=0.10, quiet=True)
    print('  webs < 0.10 on base_cur: %d   (overlapping pairs %d)' % (len(R0['rows']), R0['overlaps']))
    for r in R0['rows']:
        print('   ', r)
    return worst, len(extra), len(R0['rows'])


def main():
    if '--calibrate' in sys.argv:
        calibrate()
        return
    args = [a for a in sys.argv[1:]]
    pcb, limit, near, rules = PCB, 0.11, None, None
    if '--rules' in args:
        rules = json.load(open(args[args.index('--rules') + 1]))['mask_rules']
    if '--pcb' in args:
        pcb = args[args.index('--pcb') + 1]
    if '--limit' in args:
        limit = float(args[args.index('--limit') + 1])
    if '--near' in args:
        near = tuple(float(v) for v in args[args.index('--near') + 1].split(','))
    check(args[0], pcb, limit, near, rules=rules)


if __name__ == '__main__':
    main()
