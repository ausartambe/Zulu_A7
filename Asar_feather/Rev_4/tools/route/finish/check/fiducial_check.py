"""fiducial_check.py [PcbDoc] [--before OLD.PcbDoc]   -- Asar Rev 4: the six fiducials of the finishing pass, read from the saved file (read-only).

Port of Zulu_A7_Fab_B/Rev_7/tools/fiducial_check.py (2026-12-24).  The sites, sides and opening radii come from parts/c_fid.json; the clearance
values from the saved Rules6 (cross-checked against emit_finish.py's formulas and the generated AsarR4X_FidRule.pas).
Each FD1-FD6: free round pad 1.0 mm, no hole, no net, mask opening 2 x (0.5 + expansion) = c_fid.json 2 x mask, no paste.
Around it (same side):
  copper  every track (poured or not), via land, pad (any shape, as its box: the safe side), copper arc (as a full ring), fill and region
          (poured areas, teardrops, free copper; cut-outs and keep-outs are not copper) keeps the applicable rule from the dot:
          the Clearance_FIDUCIAL_FILL_* gap to the pieces of GND_TOP / GND_BOTTOM, the Clearance_FIDUCIAL_COPPER_* gap to everything else
  mask    every other opening (pads with their own expansion, Multi-layer pads on both sides, regions/tracks/arcs/fills on the solder layers;
          vias as tented when the via rule tents that side, their 'if open' distance is printed as well) >= 0.10 mm from the opening
  silk    every printed object (shown texts as stroke-font boxes, overlay tracks, arcs as full rings, fills, regions) >= 0.10 mm from the
          opening (task limit) and against the board rule SilkToSolderMaskClearance (read from the file)
  bodies  part bodies of tools/body_check.py (datasheet boxes / body_mech outlines) and pad boxes of the same side >= 0.10 mm from the opening
  edge    dot copper >= cfg1 'edge' from the outline (the fill's own edge rule), centre >= 1.5 mm (fid.py), outside the panel tab windows of
          package_fabrication_release.py grown by the opening, mounting-hole centres >= 3.5 mm (fid.py)
Per side: the three form a triangle that is not collinear, not symmetric (no 180-degree turn or mirror of the board maps the set onto itself
within 0.5 mm) and spread over the board.
With --before: the backup has no FD pads and none of the FidRule rules; the components other than C38 are unchanged; the free pads of the backup
are all still there; the texts differ only by 'A7' and C38's two texts; no pre-existing rule changed anything but its priority.
Exit 1 on a failure.  Run: python -B fiducial_check.py [--before ...]
"""
import argparse
import collections
import json
import math
import os
import re
import struct
import sys

sys.dont_write_bytecode = True
HERE = os.path.dirname(os.path.abspath(__file__)).replace(chr(92), '/')
FIN = os.path.abspath(HERE + '/..').replace(chr(92), '/')
TOOLS = os.path.abspath(HERE + '/../../..').replace(chr(92), '/')
ROOT = os.path.abspath(TOOLS + '/..').replace(chr(92), '/')
sys.path[:0] = [FIN, TOOLS]
import olefile                       # noqa: E402
import regions                       # noqa: E402  (finish/regions.py: the Asar copy)
import fab_facts as ff               # noqa: E402  (Asar tools/fab_facts.py)
import body_check as BC              # noqa: E402

PCB = ROOT + '/Asar_feather.PrjPcb/asar_feather.PcbDoc'
U = 2.54e-6
LAY = {1: 'Top', 32: 'Bottom', 74: 'Multi'}
SOLDER = {'Top': 37, 'Bottom': 38}
OVER = {'Top': 33, 'Bottom': 34}
CF = json.load(open(FIN + '/parts/c_fid.json'))
CFG = json.load(open(FIN + '/cfg1.json'))
FID = {p['pad']: dict(side=p['layers'][0].split()[0], x=p['x'], y=p['y'], R=p['mask']) for p in CF['pads']}
for f in CF['fids']:
    FID[f['name']].update(copper=f['copper'], keep=f['keep'])
# panel tab windows (package_fabrication_release.py ~line 862 and cfg1 'keepout'; the N-W window runs to 6.0 in cfg1)
TABS = [(2.6, 0.0, 5.2, 1.0, 'tab S-W'), (45.6, 0.0, 48.2, 1.0, 'tab S-E'), (2.6, 21.86, 6.0, 22.86, 'tab N-W'),
        (45.6, 21.86, 48.2, 22.86, 'tab N-E'), (0.0, 2.6, 1.0, 5.2, 'tab W')]
GAP_MASK, GAP_SILK, GAP_BODY, CENTRE_EDGE, HOLE_C = 0.10, 0.10, 0.10, 1.5, 3.5


# ------------------------------------------------------------------ file readers
def comps_of(o):
    c6 = o.openstream('Components6/Data').read(); out = []; i = 0
    while i < len(c6):
        n = struct.unpack('<I', c6[i:i + 4])[0] & 0xffffff
        out.append(dict(x.split('=', 1) for x in c6[i + 4:i + 4 + n].decode('latin1').strip('\0|').split('|') if '=' in x)); i += 4 + n
    return out


def pads(o):
    """every pad record: name, owner, layer, net index, geometry per layer, mask / paste expansion and their 'manual' flags, raw blocks"""
    d = o.openstream('Pads6/Data').read(); i = 0; comps = [c.get('SOURCEDESIGNATOR', '') for c in comps_of(o)]
    while i < len(d):
        n = struct.unpack_from('<I', d, i + 1)[0]; name = d[i + 6:i + 6 + d[i + 5]].decode('latin1'); i += 5 + n; bl = []
        for k in range(5):
            n = struct.unpack_from('<I', d, i)[0]; bl.append(d[i + 4:i + 4 + n]); i += 4 + n
        b = bl[3]
        I = lambda z: struct.unpack_from('<i', b, z)[0] * U
        c = struct.unpack_from('<H', b, 7)[0]
        yield dict(name=name, ref=None if c == 0xFFFF else comps[c], layer=LAY.get(b[0], b[0]), net=struct.unpack_from('<H', b, 3)[0],
                   x=I(13), y=I(17), top=(I(21), I(25), b[49]), mid=(I(29), I(33), b[50]), bot=(I(37), I(41), b[51]), hole=I(45),
                   rot=struct.unpack_from('<d', b, 52)[0], paste=I(86), mask=I(90), flags=(b[101], b[102]), raw=b, blocks=bl)


def board_props(o):
    b = {}
    for r in regions.recs(o.openstream('Board6/Data').read()):
        for k, v in regions.props(r).items():
            b.setdefault(k, v)
    return b


def mil(s):
    return float(s.replace('mil', '')) * .0254


def outline(o):
    """board outline as a closed point list (arcs at 1 degree), origin-shifted"""
    b = board_props(o); ox, oy = mil(b['ORIGINX']), mil(b['ORIGINY']); n = 0
    while 'VX%d' % n in b:
        n += 1
    pts = []
    for k in range(n):
        x, y = mil(b['VX%d' % k]) - ox, mil(b['VY%d' % k]) - oy
        pts.append((x, y))
        if b.get('KIND%d' % k, '0') == '1':
            cx, cy, r = mil(b['CX%d' % k]) - ox, mil(b['CY%d' % k]) - oy, mil(b['R%d' % k])
            sa, ea = float(b['SA%d' % k]), float(b['EA%d' % k])
            q = regions.arc_pts((cx, cy), r, sa, ea)
            nxt = (mil(b['VX%d' % ((k + 1) % n)]) - ox, mil(b['VY%d' % ((k + 1) % n)]) - oy)
            if math.dist(q[0], (x, y)) > math.dist(q[-1], (x, y)):
                q.reverse()
            pts += q[1:-1] if math.dist(q[-1], nxt) < .01 else q
    return pts, (ox, oy)


def rules(o):
    d = o.openstream('Rules6/Data').read(); i = 0; R = []
    while i < len(d):
        n = struct.unpack_from('<I', d, i + 2)[0]; R.append(regions.props(d[i + 6:i + 6 + n])); i += 6 + n
    return R


def trecs(o, s):
    """typed records; text records (type 5) carry a second block, the text"""
    d, i, out = o.openstream(s + '/Data').read(), 0, []
    while i < len(d):
        t, n = d[i], struct.unpack('<I', d[i + 1:i + 5])[0]; b = [d[i + 5:i + 5 + n]]; i += 5 + n
        if t == 5:
            m = struct.unpack('<I', d[i:i + 4])[0]; b.append(d[i + 4:i + 4 + m]); i += 4 + m
        out.append((t, b))
    return out


def texts(o, org):
    """overlay texts: layer, text, x, y, h, stroke width, rotation, mirror, owner, shown"""
    comps = comps_of(o); out = []
    for t, r in trecs(o, 'Texts6'):
        b = r[0]
        if b[0] not in (33, 34):
            continue
        c = struct.unpack('<H', b[7:9])[0]; c = None if c == 0xffff else comps[c]; s = r[1][1:].decode('latin1')
        x, y, h = [v * U for v in struct.unpack('<3i', b[13:25])]
        q = dict(layer=b[0], text=s, x=x - org[0], y=y - org[1], h=h, w=struct.unpack('<i', b[36:40])[0] * U, rot=round(struct.unpack('<d', b[27:35])[0]) % 360,
                 mirror=bool(b[35]), ref=c and c['SOURCEDESIGNATOR'], tt=b[43], font=struct.unpack('<H', b[25:27])[0], raw=b)
        q['shown'] = c is None or (c.get('NAMEON') != 'FALSE' and s == c['SOURCEDESIGNATOR']) or (c.get('COMMENTON') == 'TRUE' and s != c['SOURCEDESIGNATOR'])
        out.append(q)
    return out


# ------------------------------------------------------------------ geometry
def seg(p, a, b):
    vx, vy = b[0] - a[0], b[1] - a[1]; L = vx * vx + vy * vy
    t = 0 if L == 0 else max(0, min(1, ((p[0] - a[0]) * vx + (p[1] - a[1]) * vy) / L))
    return math.hypot(p[0] - a[0] - t * vx, p[1] - a[1] - t * vy)


def poly(p, rings):
    """distance from p to a polygon with holes; 0 inside the copper"""
    ins = False; m = 99.
    for q in rings:
        for a, b in zip(q, q[1:] + q[:1]):
            m = min(m, seg(p, a, b))
            if (a[1] > p[1]) != (b[1] > p[1]) and p[0] < a[0] + (p[1] - a[1]) * (b[0] - a[0]) / (b[1] - a[1]):
                ins = not ins
    return 0.0 if ins else m


def pad_shape(z, side):
    """(sx, sy, shape) of a pad on Top / Bottom"""
    if z['layer'] == 'Multi':
        return z['top'] if side == 'Top' else z['bot']
    return z['top']


def pad_dist(z, side, p, grow=0.0):
    """distance from point p to pad z on that side, the pad grown by grow; round (1) as obround, every other shape as its rectangle"""
    sx, sy, sh = pad_shape(z, side); ro = math.radians(z['rot'])
    dx, dy = p[0] - z['x'], p[1] - z['y']
    u, w = dx * math.cos(ro) + dy * math.sin(ro), -dx * math.sin(ro) + dy * math.cos(ro)
    if sh == 1:
        m = min(sx, sy) / 2
        return max(math.hypot(max(abs(u) - sx / 2 + m, 0), max(abs(w) - sy / 2 + m, 0)) - m - grow, 0.)
    return math.hypot(max(abs(u) - sx / 2 - grow, 0), max(abs(w) - sy / 2 - grow, 0))


def adv(c, h):
    return (5 / 6 if c in '1I' else 1) * h


def inkw(t, h):
    """ink width of the Altium stroke font (Fab B tools/route/expert/silk/sk.py)"""
    return sum(adv(c, h) for c in t[:-1]) + (1 / 3 if t[-1] in '1I' else 2 / 3) * h


def text_poly(t):
    """the text's ink box grown by half the stroke, mirrored and turned about its anchor"""
    e = t['w'] / 2; w = inkw(t['text'], t['h']); h = t['h']
    if t['tt']:
        w, h = 0.9 * t['h'] * len(t['text']), 1.25 * t['h']      # TrueType: a generous box (none on this board, counted)
    P = [(-e, -e), (w + e, -e), (w + e, h + e), (-e, h + e)]
    if t['mirror']:
        P = [(-x, y) for x, y in P]
    a = math.radians(t['rot'])
    return [(t['x'] + x * math.cos(a) - y * math.sin(a), t['y'] + x * math.sin(a) + y * math.cos(a)) for x, y in P]


def simple(data):
    i = 0
    while i + 5 <= len(data):
        t = data[i]; ln = struct.unpack('<I', data[i + 1:i + 5])[0]; yield t, data[i + 5:i + 5 + ln]; i += 5 + ln


def area3(a, b, c):
    return abs((b[0] - a[0]) * (c[1] - a[1]) - (c[0] - a[0]) * (b[1] - a[1])) / 2


# ------------------------------------------------------------------ the check
def fid_rules(Q):
    """for each FD: the clearance rules whose first scope names it -> (name, priority, gap, scope 2)"""
    out = collections.defaultdict(list)
    for r in Q:
        if r.get('RULEKIND') != 'Clearance' or r.get('ENABLED') != 'TRUE':
            continue
        for n in set(re.findall(r"Name\s*(?:=|Like)\s*'(?:Free-|\*)?(FD\d)'", r.get('SCOPE1EXPRESSION', ''))):
            out[n].append((r['NAME'], int(r['PRIORITY']), mil(r['GAP']), r.get('SCOPE2EXPRESSION', ''), r.get('NETSCOPE'), r.get('LAYERKIND')))
    return out


def pas_rules():
    """the gaps the generated AsarR4X_FidRule.pas asks for (emit_finish.py output)"""
    s = open(TOOLS + '/AsarR4X_FidRule.pas', encoding='ascii').read()
    out = {}
    for m in re.finditer(r"OneRule\('(\w+)', '([FD0-9,]+)', (\d+), (.+?), ([\d.]+)\);", s):
        out[m.group(1)] = dict(fds=[x for x in m.group(2).split(',') if x], s2=m.group(4).strip("'").replace("''", "'"), gap=float(m.group(5)))
    return out


def main():
    a = argparse.ArgumentParser(); a.add_argument('pcb', nargs='?', default=PCB); a.add_argument('--before'); a.add_argument('--json'); a = a.parse_args()
    o = olefile.OleFileIO(a.pcb); P = list(pads(o)); bad = []; out = collections.OrderedDict()
    OL, org = outline(o)

    def ok(c, t):
        print('%-4s %s' % ('ok' if c else 'FAIL', t)); c or bad.append(t)

    free = [p for p in P if p['ref'] is None]
    fd = {p['name']: p for p in free if p['name'].startswith('FD')}
    ok(sorted(fd) == sorted(FID) and sum(p['name'].startswith('FD') for p in free) == 6, 'six free pads FD1 to FD6 (free pads in the file: %s)' % sorted(p['name'] for p in free))
    W = max(x for x, y in OL) - min(x for x, y in OL); H = max(y for x, y in OL) - min(y for x, y in OL)
    print('     outline %d points, %.3f x %.3f mm (origin %.4f, %.4f)' % (len(OL), W, H, *org))

    # rules: file values against emit_finish.py's formulas and the generated script
    Q = rules(o); FR = fid_rules(Q); PR = pas_rules(); prio = {r['NAME']: int(r['PRIORITY']) for r in Q if r.get('RULEKIND') == 'Clearance'}
    fill_top = min(v for k, v in prio.items() if k.startswith('Clearance_GND_FILL'))
    for n in sorted(FID):
        f = FID[n]; want_cu = round(f['R'] - .5 + .05, 3); want_fill = round(f['keep'] - .5, 3)
        cu = [r for r in FR[n] if r[3] == 'All']; fl = [r for r in FR[n] if 'InNamedPolygon' in r[3]]
        pas_cu = [v['gap'] for k, v in PR.items() if n in v['fds'] and v['s2'] == 'All']; pas_fl = [v['gap'] for k, v in PR.items() if n in v['fds'] and 'InNamedPolygon' in v['s2']]
        f['rule_cu'] = cu[0][2] if len(cu) == 1 else None; f['rule_fill'] = fl[0][2] if len(fl) == 1 else None
        f['fill_poly'] = re.findall(r"InNamedPolygon\('(\w+)'\)", fl[0][3])[0] if len(fl) == 1 else None
        ok(len(cu) == 1 and len(fl) == 1 and abs(cu[0][2] - want_cu) < .002 and abs(fl[0][2] - want_fill) < .002 and pas_cu == [round(want_cu, 3)] and pas_fl == [round(want_fill, 3)]
           and cu[0][4] == fl[0][4] == 'AnyNet' and cu[0][5] == fl[0][5] == 'SameLayer' and f['fill_poly'] == ('GND_TOP' if f['side'] == 'Top' else 'GND_BOTTOM'),
           '%s rules: copper %s, fill %s (emit_finish formula: copper %.3f = opening r %.2f - 0.5 + 0.05, fill %.3f = keep %.2f - 0.5; .pas copper %s fill %s)'
           % (n, [(r[0], r[1], round(r[2], 4)) for r in cu], [(r[0], r[1], round(r[2], 4), f['fill_poly']) for r in fl], want_cu, f['R'], want_fill, f['keep'], pas_cu, pas_fl))
        ok(all(r[1] < fill_top for r in FR[n]), '%s rules stand above every Clearance_GND_FILL* rule (priorities %s < %d)' % (n, [r[1] for r in FR[n]], fill_top))

    G = ff.read_board(a.pcb); R, PL, nets = regions.load(a.pcb)
    T = texts(o, org); stm = [r for r in Q if r.get('RULEKIND') == 'SilkToSolderMaskClearance' and r.get('ENABLED') == 'TRUE']
    silk_rule = min(mil(r['MINSILKSCREENTOMASKGAP']) for r in stm) if stm else None
    tent = {s: False for s in ('Top', 'Bottom')}
    for r in Q:
        if r.get('RULEKIND') == 'SolderMaskExpansion' and r.get('SCOPE1EXPRESSION') == 'IsVia' and r.get('ENABLED') == 'TRUE':
            tent = {'Top': r.get('ISTENTINGTOP') == 'TRUE', 'Bottom': r.get('ISTENTINGBOTTOM', r.get('ISTENTINGTOP')) == 'TRUE'}
    print('     vias tented by rule: %s; SilkToSolderMaskClearance %.3f mm; TrueType overlay texts shown: %d' % (tent, silk_rule, sum(1 for t in T if t['shown'] and t['tt'])))
    arcs = list(simple(o.openstream('Arcs6/Data').read())); fills = list(simple(o.openstream('Fills6/Data').read())); trks = list(simple(o.openstream('Tracks6/Data').read()))
    D_body = BC.build(json.load(open(FIN + '/after/saved_model.json')), json.load(open(TOOLS + '/route/body_gate/comps.json')))
    cmp_file = {c['SOURCEDESIGNATOR']: c for c in comps_of(o)}
    cj = json.load(open(TOOLS + '/route/body_gate/comps.json'))['comps']
    stale = [c['ref'] for c in cj if c['ref'] in cmp_file and (c['layer'] != cmp_file[c['ref']]['LAYER'] or abs(float(cmp_file[c['ref']]['ROTATION']) - c['rot']) > .01)]
    ok(not stale and len(cj) == len(cmp_file), 'body model comps.json matches the saved Components6 (%d parts, side/rotation mismatches %s)' % (len(cj), stale))

    for n in sorted(FID):
        f = FID[n]; side = f['side']; full = side + ' Layer'; p = fd.get(n)
        if not p:
            ok(False, n + ' missing'); continue
        px, py = p['x'] - org[0], p['y'] - org[1]; q = (px, py); sx, sy, sh = p['top']
        ok(p['layer'] == side and math.hypot(px - f['x'], py - f['y']) < .003 and abs(sx - 1) < .002 and abs(sy - 1) < .002 and sh == 1 and p['hole'] == 0 and p['net'] == 0xFFFF,
           '%s %s at (%.3f, %.3f) [plan (%.2f, %.2f)], round %.4f x %.4f, shape %d, hole %.3f, net index %s' % (n, p['layer'], px, py, f['x'], f['y'], sx, sy, sh, p['hole'], 'none' if p['net'] == 0xFFFF else p['net']))
        Ro = .5 + p['mask']
        ok(p['flags'] == (2, 2) and abs(Ro - f['R']) < .002 and p['paste'] <= -.5,
           '%s mask expansion %+.4f -> opening %.3f mm (c_fid.json %.1f), paste %+.4f -> no paste, both set by hand: %s' % (n, p['mask'], 2 * Ro, 2 * f['R'], p['paste'], p['flags'] == (2, 2)))
        # --- copper
        D = []
        for v in G['vias']:
            if ff.span_has(v['span'], side):
                D.append((math.hypot(v['x'] - p['x'], v['y'] - p['y']) - v['size'] / 2, 'via %s %s at (%.3f, %.3f)' % (v['net'], '-'.join(v['span']), v['x'], v['y']), 'cu'))
        for t in G['tracks']:
            if t['layer'] == side:
                D.append((seg((p['x'], p['y']), (t['x1'], t['y1']), (t['x2'], t['y2'])) - t['width'] / 2, 'track %s w %.3f%s' % (t['net'], t['width'], ' (poured)' if t['poly'] != -1 else ''), 'cu'))
        for z in P:
            if z is p or z['layer'] not in (side, 'Multi'):
                continue
            D.append((pad_dist(z, side, (p['x'], p['y'])), 'pad %s-%s' % (z['ref'], z['name']), 'cu'))
        for r in R:
            if r['layer'] == full and not r['keepout'] and r['kind'] == '0':
                nm = (PL[r['poly']]['name'] if r['poly'] is not None and r['poly'] < len(PL) else '') or ('component region ' + r['comp'] if r['comp'] else 'teardrop/free region')
                D.append((poly(q, [r['pts']] + r['holes']), 'region %s %s (%s)' % (nm, r['net'], r['stream']), 'fill' if nm == f['fill_poly'] else 'cu'))
        for t, b in arcs:
            if t == 1 and LAY.get(b[0]) == side:
                I = lambda z: struct.unpack_from('<i', b, z)[0] * U
                D.append((abs(math.hypot(I(13) - p['x'], I(17) - p['y']) - I(21)) - I(41) / 2, 'arc', 'cu'))
        for t, b in fills:
            if t == 6 and LAY.get(b[0]) == side:
                x1, y1, x2, y2 = [v * U for v in struct.unpack_from('<4i', b, 13)]
                D.append((math.hypot(max(min(x1, x2) - p['x'], 0, p['x'] - max(x1, x2)), max(min(y1, y2) - p['y'], 0, p['y'] - max(y1, y2))), 'fill (%.2f,%.2f)-(%.2f,%.2f)' % (x1, y1, x2, y2), 'cu'))
        for kind, lim in (('cu', f['rule_cu']), ('fill', f['rule_fill'])):
            E = sorted((d - .5, w) for d, w, k in D if k == kind)
            e = E[0] if E else (9., 'nothing')
            out.setdefault(n, {})['copper_' + kind] = (round(e[0], 4), e[1], lim)
            ok(lim is not None and e[0] >= lim - .002, '%s nearest %s %.4f mm from the dot edge (rule %s): %s%s' % (
                n, 'copper other than the fill' if kind == 'cu' else 'piece of ' + str(f['fill_poly']), e[0], lim, e[1],
                '' if kind == 'fill' else '; next: ' + '; '.join('%.3f %s' % z for z in E[1:3])))
        allE = sorted((d - .5, w) for d, w, k in D)
        print('     %s nearest copper of any kind: %.4f mm, %s; dot copper beyond the opening edge: copper %.3f mm, fill %.3f mm' % (
            n, allE[0][0], allE[0][1], out[n]['copper_cu'][0] + .5 - Ro, out[n]['copper_fill'][0] + .5 - Ro))
        # --- mask openings
        M = []
        for z in P:
            if z is p or z['layer'] not in (side, 'Multi'):
                continue
            M.append((pad_dist(z, side, (p['x'], p['y']), z['mask']) - Ro, 'pad %s-%s (expansion %.3f)' % (z['ref'] or 'free', z['name'], z['mask'])))
        VO = []
        for v in G['vias']:
            if ff.span_has(v['span'], side) and side in v['span']:
                VO.append((math.hypot(v['x'] - p['x'], v['y'] - p['y']) - v['size'] / 2 - Ro, 'via %s %s' % (v['net'], '-'.join(v['span']))))
        if not tent[side]:
            M += VO
        for r in R:
            if r['layer'] == SOLDER[side]:
                M.append((poly(q, [r['pts']] + r['holes']) - Ro, 'solder-layer region'))
        for t, b in trks:
            if t == 4 and b[0] == SOLDER[side]:
                x1, y1, x2, y2, w = [v * U for v in struct.unpack('<5i', b[13:33])]
                M.append((seg((p['x'], p['y']), (x1, y1), (x2, y2)) - w / 2 - Ro, 'solder-layer track'))
        for t, b in arcs:
            if t == 1 and b[0] == SOLDER[side]:
                I = lambda z: struct.unpack_from('<i', b, z)[0] * U
                M.append((abs(math.hypot(I(13) - p['x'], I(17) - p['y']) - I(21)) - I(41) / 2 - Ro, 'solder-layer arc'))
        for t, b in fills:
            if t == 6 and b[0] == SOLDER[side]:
                x1, y1, x2, y2 = [v * U for v in struct.unpack_from('<4i', b, 13)]
                M.append((math.hypot(max(min(x1, x2) - p['x'], 0, p['x'] - max(x1, x2)), max(min(y1, y2) - p['y'], 0, p['y'] - max(y1, y2))) - Ro, 'solder-layer fill'))
        m = min(M); vo = min(VO) if VO else (9., '')
        out[n]['mask'] = (round(m[0], 4), m[1])
        ok(m[0] >= GAP_MASK, '%s nearest other mask opening %.4f mm from its opening: %s (vias tented on %s: %s; nearest via land if it were open %.4f, %s)' % (n, m[0], m[1], side, tent[side], vo[0], vo[1]))
        # --- silk
        S = []
        for t in T:
            if t['layer'] == OVER[side] and t['shown']:
                S.append((poly(q, [text_poly(t)]) - Ro, "text '%s'%s" % (t['text'], ' of ' + t['ref'] if t['ref'] else '')))
        for t, b in trks:
            if t == 4 and b[0] == OVER[side]:
                x1, y1, x2, y2, w = [v * U for v in struct.unpack('<5i', b[13:33])]
                S.append((seg(q, (x1 - org[0], y1 - org[1]), (x2 - org[0], y2 - org[1])) - w / 2 - Ro, 'overlay line (%.2f,%.2f)-(%.2f,%.2f)' % (x1, y1, x2, y2)))
        for t, b in arcs:
            if t == 1 and b[0] == OVER[side]:
                I = lambda z: struct.unpack_from('<i', b, z)[0] * U
                S.append((abs(math.hypot(I(13) - org[0] - px, I(17) - org[1] - py) - I(21)) - I(41) / 2 - Ro, 'overlay arc at (%.2f,%.2f) r %.2f' % (I(13), I(17), I(21))))
        for t, b in fills:
            if t == 6 and b[0] == OVER[side]:
                x1, y1, x2, y2 = [v * U for v in struct.unpack_from('<4i', b, 13)]
                S.append((math.hypot(max(min(x1, x2) - p['x'], 0, p['x'] - max(x1, x2)), max(min(y1, y2) - p['y'], 0, p['y'] - max(y1, y2))) - Ro, 'overlay fill'))
        for r in R:
            if r['layer'] == OVER[side]:
                S.append((poly(q, [r['pts']] + r['holes']) - Ro, 'overlay region'))
        s = min(S, default=(9., 'no print on this side'))
        out[n]['silk'] = (round(s[0], 4), s[1])
        ok(s[0] >= GAP_SILK, '%s nearest print %.4f mm from the opening (task limit %.2f): %s' % (n, s[0], GAP_SILK, s[1]))
        ok(silk_rule is None or s[0] >= silk_rule - .002, '%s print against the board rule SilkToSolderMaskClearance %.3f: margin %+.4f' % (n, silk_rule, s[0] - silk_rule))
        # --- bodies and pad boxes of parts on the same side
        B, BX = [], []
        for ref, part in D_body[side].items():
            for bx in part['body']:
                e = (poly(q, [[(bx[0], bx[1]), (bx[2], bx[1]), (bx[2], bx[3]), (bx[0], bx[3])]]) - Ro, 'body of %s' % ref)
                (BX if ref.startswith('X2') else B).append(e)     # X2: Feather headers, shipped loose, fitted after SMT (fid.py leaves them out too)
        b0 = min(B, default=(9., 'no body')); bx0 = min(BX, default=(9., 'no X2 housing on this side'))
        out[n]['body'] = (round(b0[0], 4), b0[1]); out[n]['x2_housing'] = (round(bx0[0], 4), bx0[1])
        ok(b0[0] >= GAP_BODY, '%s nearest part body placed by the assembler %.4f mm from the opening: %s' % (n, b0[0], b0[1]))
        print('     %s loose X2 header housing (fitted by the user after assembly) %.4f mm from the opening: %s%s' % (
            n, bx0[0], bx0[1], '  <-- covers the opening once fitted (no effect on SMT)' if bx0[0] < 0 else ''))
        # --- edge, tab windows, mounting holes
        e_out = poly(q, [OL]); ins = poly(q, [OL]) == 0.0
        de = min(seg(q, a_, b_) for a_, b_ in zip(OL, OL[1:] + OL[:1]))
        tabd = min((math.hypot(max(z[0] - px, 0, px - z[2]), max(z[1] - py, 0, py - z[3])) - Ro, z[4]) for z in TABS)
        holes = [(z['x'] - org[0], z['y'] - org[1]) for z in P if z['hole'] > 2.0]
        hd = min(math.hypot(px - x, py - y) for x, y in holes) if holes else 9.
        out[n]['edge'] = dict(centre=round(de, 4), dot=round(de - .5, 4), opening=round(de - Ro, 4), tab=(round(tabd[0], 4), tabd[1]), hole_centre=round(hd, 4))
        ok(e_out == 0.0 and de - .5 >= CFG['edge'] and de >= CENTRE_EDGE,
           '%s inside the outline; centre %.4f mm from the edge (fid.py >= %.1f), dot copper %.4f (cfg1 edge %.2f), opening %.4f' % (n, de, CENTRE_EDGE, de - .5, CFG['edge'], de - Ro))
        ok(tabd[0] > 0, '%s opening %.4f mm outside the nearest panel tab window (%s)' % (n, tabd[0], tabd[1]))
        ok(hd >= HOLE_C, '%s %.4f mm from the nearest 2.5 mm mounting-hole centre (fid.py >= %.1f)' % (n, hd, HOLE_C))

    # --- triangles
    cx, cy = (min(x for x, y in OL) + max(x for x, y in OL)) / 2, (min(y for x, y in OL) + max(y for x, y in OL)) / 2
    for side in ('Top', 'Bottom'):
        S = sorted((n, (fd[n]['x'] - org[0], fd[n]['y'] - org[1])) for n in FID if FID[n]['side'] == side and n in fd)
        if len(S) != 3:
            ok(False, side + ': not three fiducials'); continue
        A, Bp, C = [v for _, v in S]; ar = area3(A, Bp, C); L = sorted([math.dist(A, Bp), math.dist(Bp, C), math.dist(A, C)])
        hmin = 2 * ar / L[2]                                   # the lowest height of the triangle
        ang = sorted(math.degrees(math.acos(max(-1, min(1, (x * x + y * y - z * z) / (2 * x * y))))) for x, y, z in ((L[0], L[1], L[2]), (L[1], L[2], L[0]), (L[0], L[2], L[1])))
        pts = [A, Bp, C]
        def maps(f_):
            img = [f_(v) for v in pts]
            return max(min(math.dist(i, v) for v in pts) for i in img)
        rot180 = maps(lambda v: (2 * cx - v[0], 2 * cy - v[1])); mx = maps(lambda v: (2 * cx - v[0], v[1])); my = maps(lambda v: (v[0], 2 * cy - v[1]))
        span = (max(v[0] for v in pts) - min(v[0] for v in pts), max(v[1] for v in pts) - min(v[1] for v in pts))
        out['triangle_' + side] = dict(sides=[round(z, 3) for z in L], area=round(ar, 3), min_height=round(hmin, 3), angles=[round(z, 1) for z in ang],
                                       rot180_miss=round(rot180, 3), mirror_x_miss=round(mx, 3), mirror_y_miss=round(my, 3), span=[round(z, 3) for z in span])
        ok(hmin >= 3.0 and ang[0] >= 10, '%s %s: sides %s mm, area %.2f mm2, lowest height %.2f mm, angles %s deg (not collinear: height >= 3.0, smallest angle >= 10)' % (
            side, [n for n, _ in S], [round(z, 2) for z in L], ar, hmin, [round(z, 1) for z in ang]))
        ok(min(L[1] - L[0], L[2] - L[1]) >= 1.0 and rot180 >= .5,
           '%s asymmetric: side-length steps %.2f / %.2f mm (>= 1.0); the board turned 180 degrees about its centre puts the nearest fiducial %.2f mm off a site (>= 0.5); mirror in x %.2f, in y %.2f (information)' % (
               side, L[1] - L[0], L[2] - L[1], rot180, mx, my))
        dg = math.hypot(W, H)
        ok(L[2] >= .5 * dg and span[0] >= .5 * W and span[1] >= .3 * H,
           '%s spread: longest baseline %.2f mm = %.0f%% of the %.2f mm diagonal (>= 50%%); spans %.2f x %.2f mm = %.0f%% x %.0f%% of the %.2f x %.2f board (>= 50%% x 30%%)' % (
               side, L[2], 100 * L[2] / dg, dg, span[0], span[1], 100 * span[0] / W, 100 * span[1] / H, W, H))

    # --- against the backup
    if a.before:
        b = olefile.OleFileIO(a.before); B = list(pads(b))
        ok(not [z for z in B if z['ref'] is None and z['name'].startswith('FD')], 'the backup has no FD pads')
        QB = rules(b); NB = {r['NAME'] for r in QB}
        ok(not [r for r in NB if 'FIDUCIAL' in r], 'the backup has no Clearance_FIDUCIAL rules')
        key = lambda z: (z['ref'], z['name'], z['layer'], z['raw'])
        kP = collections.Counter(key(z) for z in P if z['ref'] != 'C38' and not (z['ref'] is None and z['name'] in FID))
        kB = collections.Counter(key(z) for z in B if z['ref'] != 'C38')
        diff = sorted('%s-%s' % (k[0], k[1]) for k in (kP - kB) + (kB - kP))
        ok(not diff, 'pads other than C38 and FD1-FD6: %d after, %d before, byte-identical main records (differences: %s)' % (sum(kP.values()), sum(kB.values()), diff[:12]))
        cA = {c['SOURCEDESIGNATOR']: c for c in comps_of(o)}; cB = {c['SOURCEDESIGNATOR']: c for c in comps_of(b)}
        ch = sorted(k for k in set(cA) | set(cB) if cA.get(k) != cB.get(k))
        ok(ch == ['C38'], 'components changed: %s' % ch)
        tk = lambda t: (t['layer'], t['text'], round(t['x'], 4), round(t['y'], 4), t['rot'], round(t['h'], 4), round(t['w'], 4), t['mirror'], t['ref'], t['shown'])
        TA = collections.Counter(tk(t) for t in T); TB = collections.Counter(tk(t) for t in texts(b, outline(b)[1]))
        new, old = sorted((TA - TB).elements()), sorted((TB - TA).elements())
        print('     texts only after : %s' % new); print('     texts only before: %s' % old)
        ok(all(z[8] == 'C38' or z[1] == 'A7' for z in new + old) and len([z for z in new if z[1] == 'A7']) == 1,
           'texts differ only by A7 and the two texts of C38 (%d after-only, %d before-only)' % (len(new), len(old)))
        a7 = [z for z in new if z[1] == 'A7'], [z for z in old if z[1] == 'A7']
        if a7[0] and a7[1]:
            ok(abs(a7[0][0][2] - a7[1][0][2] - .90) < .002 and a7[0][0][3] == a7[1][0][3], "'A7' moved %+.4f mm in x, %+.4f in y" % (a7[0][0][2] - a7[1][0][2], a7[0][0][3] - a7[1][0][3]))
        vA = {r['NAME']: {k: v for k, v in r.items() if k not in ('PRIORITY', 'UNIQUEID')} for r in Q}
        vB = {r['NAME']: {k: v for k, v in r.items() if k not in ('PRIORITY', 'UNIQUEID')} for r in QB}
        chg = sorted(k for k in vB if vA.get(k) != vB[k])
        ok(not chg and set(vB) <= set(vA), 'all %d rules of the backup are still there and unchanged but for the priority (changed: %s)' % (len(vB), chg))
    if a.json:
        json.dump(out, open(a.json, 'w'), indent=1)
    print('PASS' if not bad else 'FAIL %d' % len(bad)); sys.exit(bool(bad))


if __name__ == '__main__':
    main()
