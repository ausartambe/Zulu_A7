"""indep_check.py -- judge stage (2026-12-10): an INDEPENDENT geometry check of an LD6-move plan, written apart from
gate_ld6.py (own result composition, own distance functions, own connectivity, own mask / silk / body measurements).
Read-only on the project; writes only <out_dir>/indep.json and <out_dir>/indep.txt.

    python -B tools/route/rev3/ld6/final/indep_check.py <tag> <base_moved.json> <twin_plan.json> <spots.json> <out_dir>

What it shares with the gate (data, not logic): the CURRENT route model (fix2/model_saved_eco.json), the PcbDoc's
Rules6 (read here with olefile, own parser) for mask expansions, the PcbDoc overlay as dumped by geom.py into the gate's
geom_cur.json (other texts' ink boxes; the label's own box uses the stroke-font offsets Silk3 printed for the same
"LD6" text, (-0.075, -0.075, +2.2086, +0.875) from the anchor), body sizes (LED0603 1.60 x 0.80 nominal / 1.70 x 0.90
max, R0201 0.60 x 0.30) and X1's shell / plug envelope from tools/mating.json (the datasheet frame).

Checks (all measured on the composed result):
  compose     base_moved == CURRENT except LD6-K/A and R136-1/2; every removal matches exactly ONE CURRENT object; no
              added object already exists
  clearance   every moved pad / new track / new via against every other-net copper object on each shared copper layer
              (rect pads, round pads, capsule tracks, via discs): min, list < 0.10, FAIL < 0.09
  connect     own union-find per net (L2 = GND plane, L5 = VCC3V3 plane): FT-RXTX-LED one island holding U2-54, U2-55,
              LD6-K; NetLD6_A one island holding LD6-A, R136-2; R136-1 reaches the VCC3V3 plane; no new track end hangs
  edge        new copper >= 0.40 from the 69.85 x 25.40 outline
  usb         USB_D_P / USB_D_N pads, tracks, vias identical as multisets; lengths; every new via through L2 (non-GND):
              plan-view land edge to pair copper (antipad = land + 0.09 must keep >= 0.10 to the pair)
  vias        new via classes, through count, laser / buried totals (mark_microvias --expect), new holes to every hole
              on a shared layer >= 0.24 (disjoint pairs listed), microvias in SMD pads fully inside
  mask        openings (pad + Rules6 expansion; tented vias have none) of the moved pads against every other opening on
              the same side: min web, merged openings
  silk        dot (outer r 0.20) and label ink box against pad copper and openings (0.254), other overlay primitives and
              visible text boxes (0.254), bodies (not over); dot nearest pad = LD6-K with its lead
  body        LD6 / R136 nominal and max bodies against every other body on their side (Component Clearance 0.254), X1
              shell to the LD6 pads, the mated micro-B plug overmold envelope to LD6
"""
import hashlib
import json
import math
import os
import re
import struct
import sys
from collections import Counter, defaultdict

sys.dont_write_bytecode = True
TOOLS = 'C:/Users/tambe/Documents/Electronics/Zulu_A7/Zulu_A7_Fab_B/Rev_3/tools'
CURRENT = TOOLS + '/route/rev3/fix2/model_saved_eco.json'
CURRENT_MD5 = '4fbc32e511e9fcb16f60b62488991d9f'
PCB = TOOLS + '/../Imported zulu_a7.PrjPcb/zulu_a7_fab_b.PcbDoc'
STACK = ['Top Layer', 'L2-GND', 'L3-SIG', 'L4-SIG', 'L5-VCC3V3', 'Bottom Layer']
W, H = 69.85, 25.4
MOVERS = {('LD6', 'K'), ('LD6', 'A'), ('R136', '1'), ('R136', '2')}
NETS3 = ('FT-RXTX-LED', 'NetLD6_A', 'VCC3V3')
CLEAR, AIM, EDGE, HOLE, SILK = 0.09, 0.10, 0.40, 0.24, 0.254
LABEL_OFF = (-0.075, -0.075, 2.2086, 0.875)        # Silk3's "LD6" ink box minus its anchor (37.14, 19.60)
DOT_OUTER = 0.20
BODY = {'LED0603': (1.60, 0.80, 1.70, 0.90), 'R0201': (0.60, 0.30, 0.63, 0.33)}


def md5(p):
    return hashlib.md5(open(p, 'rb').read()).hexdigest()


def span(v):
    return list(v['span']) if 'span' in v else STACK[STACK.index(v['from']):STACK.index(v['to']) + 1]


def q4(x):
    return int(round(x * 10000))


def tkey(t):
    a, b = (q4(t['x1']), q4(t['y1'])), (q4(t['x2']), q4(t['y2']))
    return (t['net'], t['layer'], q4(t['w'])) + tuple(sorted((a, b)))


def vkey(v):
    s = span(v)
    return (v['net'], q4(v['x']), q4(v['y']), q4(v['size']), q4(v['hole']), s[0], s[-1])


def pkey(p):
    return (p['ref'], p['pad'], p['net'], q4(p['x']), q4(p['y']), q4(p['w']), q4(p['h']), tuple(p['layers']), q4(p['drill']))


# ------------------------------------------------------------------------------------------------ geometry (own)
def d_pt_seg(px, py, ax, ay, bx, by):
    dx, dy = bx - ax, by - ay
    L2 = dx * dx + dy * dy
    t = 0.0 if L2 == 0 else max(0.0, min(1.0, ((px - ax) * dx + (py - ay) * dy) / L2))
    return math.hypot(px - ax - t * dx, py - ay - t * dy)


def _cross(o, a, b):
    return (a[0] - o[0]) * (b[1] - o[1]) - (a[1] - o[1]) * (b[0] - o[0])


def segs_cross(a, b, c, d):
    d1, d2, d3, d4 = _cross(c, d, a), _cross(c, d, b), _cross(a, b, c), _cross(a, b, d)
    return ((d1 > 0) != (d2 > 0)) and ((d3 > 0) != (d4 > 0)) and d1 * d2 < 0 and d3 * d4 < 0


def d_seg_seg(a, b, c, d):
    if segs_cross(a, b, c, d):
        return 0.0
    return min(d_pt_seg(a[0], a[1], c[0], c[1], d[0], d[1]), d_pt_seg(b[0], b[1], c[0], c[1], d[0], d[1]),
               d_pt_seg(c[0], c[1], a[0], a[1], b[0], b[1]), d_pt_seg(d[0], d[1], a[0], a[1], b[0], b[1]))


def in_rect(p, r):
    return r[0] <= p[0] <= r[2] and r[1] <= p[1] <= r[3]


def d_seg_rect(a, b, r):
    if in_rect(a, r) or in_rect(b, r):
        return 0.0
    cs = [(r[0], r[1]), (r[2], r[1]), (r[2], r[3]), (r[0], r[3])]
    return min(d_seg_seg(a, b, cs[i], cs[(i + 1) % 4]) for i in range(4))


def d_rect_rect(r, s):
    dx = max(r[0] - s[2], s[0] - r[2], 0.0)
    dy = max(r[1] - s[3], s[1] - r[3], 0.0)
    if dx == 0 and dy == 0:
        return -min(r[2] - s[0], s[2] - r[0], r[3] - s[1], s[3] - r[1])   # overlap depth (negative)
    return math.hypot(dx, dy)


def shape_of(kind, o):
    """('cap', a, b, r) or ('rect', box) -- copper outline of a pad / track / via"""
    if kind == 't':
        return ('cap', (o['x1'], o['y1']), (o['x2'], o['y2']), o['w'] / 2)
    if kind == 'v':
        return ('cap', (o['x'], o['y']), (o['x'], o['y']), o['size'] / 2)
    if o['shape'] == 'circle':
        r = min(o['w'], o['h']) / 2
        if abs(o['w'] - o['h']) < 1e-3:
            return ('cap', (o['x'], o['y']), (o['x'], o['y']), r)
        if o['w'] > o['h']:
            return ('cap', (o['x'] - o['w'] / 2 + r, o['y']), (o['x'] + o['w'] / 2 - r, o['y']), r)
        return ('cap', (o['x'], o['y'] - o['h'] / 2 + r), (o['x'], o['y'] + o['h'] / 2 - r), r)
    return ('rect', (o['x'] - o['w'] / 2, o['y'] - o['h'] / 2, o['x'] + o['w'] / 2, o['y'] + o['h'] / 2))


def grow(s, e):
    if s[0] == 'cap':
        return ('cap', s[1], s[2], s[3] + e)
    b = s[1]
    return ('rect', (b[0] - e, b[1] - e, b[2] + e, b[3] + e))


def dist(s, t):
    if s[0] == 'cap' and t[0] == 'cap':
        return d_seg_seg(s[1], s[2], t[1], t[2]) - s[3] - t[3]
    if s[0] == 'rect' and t[0] == 'rect':
        return d_rect_rect(s[1], t[1])
    if s[0] == 'rect':
        s, t = t, s
    return d_seg_rect(s[1], s[2], t[1]) - s[3]


def bbox(s):
    if s[0] == 'rect':
        return s[1]
    (ax, ay), (bx, by), r = s[1], s[2], s[3]
    return (min(ax, bx) - r, min(ay, by) - r, max(ax, bx) + r, max(ay, by) + r)


def near(a, b, d):
    return a[0] - d <= b[2] and b[0] - d <= a[2] and a[1] - d <= b[3] and b[1] - d <= a[3]


def layers(kind, o):
    if kind == 't':
        return {o['layer']}
    if kind == 'v':
        return set(span(o))
    return set(o['layers'] or STACK)


def desc(kind, o):
    if kind == 't':
        return 'track %s %s w%.4g (%.4f,%.4f)-(%.4f,%.4f)' % (o['net'], o['layer'], o['w'], o['x1'], o['y1'], o['x2'], o['y2'])
    if kind == 'v':
        s = span(o)
        return 'via %s (%.4f,%.4f) %.2f/%.2f %s..%s' % (o['net'], o['x'], o['y'], o['size'], o['hole'], s[0], s[-1])
    return 'pad %s-%s (%s)' % (o['ref'], o['pad'], o['net'])


# ------------------------------------------------------------------------------------------------ PcbDoc Rules6 (own parser)
def mask_rules():
    import olefile
    f = olefile.OleFileIO(PCB)
    d = f.openstream('Rules6/Data').read().decode('latin-1', 'replace')
    f.close()
    out = []
    for r in d.split(chr(0)):
        if 'RULEKIND=SolderMaskExpansion' not in r:
            continue
        kv = dict(x.split('=', 1) for x in r.strip('|').split('|') if '=' in x)
        if kv.get('ENABLED') != 'TRUE':
            continue
        out.append(kv)
    out.sort(key=lambda k: int(k.get('PRIORITY', '999')))
    return out


def mil(v):
    v = v.strip()
    return float(v[:-3]) * 0.0254 if v.endswith('mil') else float(v[:-2]) if v.endswith('mm') else float(v) * 0.0254


def expansion(rules, ref):
    for r in rules:
        s1 = r.get('SCOPE1EXPRESSION', '')
        m = re.fullmatch(r"InComponent\('([^']*)'\)", s1)
        if s1 == 'All' or (m and m.group(1) == ref):
            return mil(r['EXPANSION']), r['NAME']
    return None, None


def vias_tented(rules):
    for r in rules:
        if r.get('SCOPE1EXPRESSION') in ('IsVia', 'All'):
            return r.get('ISTENTINGTOP') == 'TRUE' and r.get('ISTENTINGBOTTOM') == 'TRUE', r['NAME']
    return False, None


# ------------------------------------------------------------------------------------------------ main
def main():
    tag, bm_path, tw_path, sp_path, out = sys.argv[1:6]
    os.makedirs(out, exist_ok=True)
    rep = {'tag': tag, 'md5': {'current': md5(CURRENT), 'base_moved': md5(bm_path), 'twin': md5(tw_path),
                               'spots': md5(sp_path), 'pcb': md5(PCB)}}
    fails, lines = [], []
    assert rep['md5']['current'] == CURRENT_MD5
    Mc, Mb, P, SP = (json.load(open(p)) for p in (CURRENT, bm_path, tw_path, sp_path))

    # ---------------------------------------------------------------- compose
    pc = Counter(pkey(p) for p in Mc['pads'] if (p['ref'], p['pad']) not in MOVERS)
    pb = Counter(pkey(p) for p in Mb['pads'] if (p['ref'], p['pad']) not in MOVERS)
    if pc != pb or Counter(tkey(t) for t in Mc['tracks']) != Counter(tkey(t) for t in Mb['tracks']) or \
            Counter(vkey(v) for v in Mc['vias']) != Counter(vkey(v) for v in Mb['vias']):
        fails.append('base_moved differs from CURRENT outside the four mover pads')
    if P.get('moves'):
        fails.append('plan has moves')
    tc = Counter(tkey(t) for t in Mc['tracks'])
    vc = Counter(vkey(v) for v in Mc['vias'])
    for t in P['remove']:
        if tc[tkey(t)] != 1:
            fails.append('removal %s matches %d objects' % (desc('t', t), tc[tkey(t)]))
    for v in P['remove_vias']:
        if vc[vkey(v)] != 1:
            fails.append('via removal %s matches %d objects' % (desc('v', v), vc[vkey(v)]))
    for t in P['tracks']:
        if tc[tkey(t)]:
            fails.append('added track already exists: %s' % desc('t', t))
    for v in P['vias']:
        if vc[vkey(v)]:
            fails.append('added via already exists: %s' % desc('v', v))
    rk_t, rk_v = Counter(tkey(t) for t in P['remove']), Counter(vkey(v) for v in P['remove_vias'])
    tracks, vias = [], []
    for t in Mc['tracks']:
        if rk_t[tkey(t)] > 0:
            rk_t[tkey(t)] -= 1
        else:
            tracks.append(t)
    for v in Mc['vias']:
        if rk_v[vkey(v)] > 0:
            rk_v[vkey(v)] -= 1
        else:
            vias.append(v)
    new_t = [dict(t) for t in P['tracks']]
    new_v = [dict(v, span=span(v)) for v in P['vias']]
    tracks += new_t
    vias += new_v
    pads = Mb['pads']
    moved = [p for p in pads if (p['ref'], p['pad']) in MOVERS]
    rep['counts'] = {'pads': len(pads), 'tracks': len(tracks), 'vias': len(vias), 'removed_tracks': len(P['remove']),
                     'removed_vias': len(P['remove_vias']), 'added_tracks': len(new_t), 'added_vias': len(new_v)}
    lines.append('compose: pads %d, tracks %d -> %d (-%d +%d), vias %d -> %d (-%d +%d)' % (
        len(pads), len(Mc['tracks']), len(tracks), len(P['remove']), len(new_t), len(Mc['vias']), len(vias),
        len(P['remove_vias']), len(new_v)))

    objs = [('p', p) for p in pads] + [('t', t) for t in tracks] + [('v', v) for v in vias]
    geo = {id(o): (shape_of(k, o), layers(k, o)) for k, o in objs}
    bb = {id(o): bbox(geo[id(o)][0]) for _, o in objs}
    newids = {id(o) for o in moved + new_t + new_v}

    # ---------------------------------------------------------------- clearance of new / moved copper
    items = [('p', p) for p in moved] + [('t', t) for t in new_t] + [('v', v) for v in new_v]
    rows = []
    for ka, a in items:
        sa, la = geo[id(a)]
        best = []
        for kb, b in objs:
            if b is a or (b.get('net') or '') == (a.get('net') or '') and a.get('net'):
                continue
            if ka == 'p' and kb == 'p' and a['ref'] == b['ref']:
                continue
            sb, lb = geo[id(b)]
            sh = la & lb
            if not sh or not near(bb[id(a)], bb[id(b)], 0.8):
                continue
            best.append((round(dist(sa, sb), 4), desc(kb, b), sorted(sh, key=STACK.index)[0]))
        best.sort()
        rows.append({'item': desc(ka, a), 'nearest': best[:3]})
    allg = sorted((r['nearest'][0][0], r['item'], r['nearest'][0][1]) for r in rows if r['nearest'])
    below_rule = [g for g in allg if g[0] < CLEAR - 1e-4]
    below_aim = [g for g in allg if g[0] < AIM - 1e-4]
    if below_rule:
        fails.append('copper below 0.09: %s' % below_rule)
    rep['clearance'] = {'min': allg[0][0] if allg else None, 'tightest': allg[:8], 'below_0.10': below_aim, 'rows': rows}
    lines.append('clearance: %d new/moved items, min %.4f; < 0.10: %d; < 0.09: %d' % (len(items), allg[0][0], len(below_aim), len(below_rule)))
    for g in allg[:6]:
        lines.append('   %.4f  %s  <->  %s' % g)

    # ---------------------------------------------------------------- connectivity (own union-find)
    par = {}

    def f(x):
        while par[x] != x:
            par[x] = par[par[x]]
            x = par[x]
        return x

    def u(a, b):
        par[f(a)] = f(b)
    conn = {}
    for net in NETS3:
        mem = [(k, o) for k, o in objs if o.get('net') == net]
        for k, o in mem:
            par[id(o)] = id(o)
        plane = {'VCC3V3': 'L5-VCC3V3'}.get(net)
        if plane:
            par['plane'] = 'plane'
        for i, (ka, a) in enumerate(mem):
            sa, la = geo[id(a)]
            if plane and plane in la and ka != 't':
                u(id(a), 'plane')
            for kb, b in mem[i + 1:]:
                sb, lb = geo[id(b)]
                if la & lb and near(bb[id(a)], bb[id(b)], 0.01) and dist(sa, sb) <= 1e-4:
                    u(id(a), id(b))
        isl = Counter(f(id(o)) for _, o in mem)
        padroot = {'%s-%s' % (o['ref'], o['pad']): f(id(o)) for k, o in mem if k == 'p'}
        if plane:
            proot = f('plane')
            padroot = {k: ('plane' if v == proot else v) for k, v in padroot.items()}
        conn[net] = {'objects': len(mem), 'islands': len(isl), 'pads': padroot}
        par.clear()
    ft = conn['FT-RXTX-LED']['pads']
    if conn['FT-RXTX-LED']['islands'] != 1 or not (ft['U2-54'] == ft['U2-55'] == ft['LD6-K']):
        fails.append('FT-RXTX-LED not one island with U2-54/55 and LD6-K: %d islands' % conn['FT-RXTX-LED']['islands'])
    na = conn['NetLD6_A']['pads']
    if conn['NetLD6_A']['islands'] != 1 or na['LD6-A'] != na['R136-2']:
        fails.append('NetLD6_A not one island: %d' % conn['NetLD6_A']['islands'])
    if conn['VCC3V3']['pads']['R136-1'] != 'plane':
        fails.append('R136-1 does not reach the VCC3V3 plane')
    # dangling new track ends
    hang = []
    for t in new_t:
        for end in ((t['x1'], t['y1']), (t['x2'], t['y2'])):
            pt = ('cap', end, end, 0.0)
            ok = False
            for k, o in objs:
                if o is t or o.get('net') != t['net']:
                    continue
                s, ly = geo[id(o)]
                if t['layer'] in ly and near(bb[id(o)], (end[0], end[1], end[0], end[1]), 0.5) and dist(pt, s) <= 1e-4:
                    ok = True
                    break
            if not ok:
                hang.append((desc('t', t), end))
    if hang:
        fails.append('hanging new track ends: %s' % hang)
    rep['connect'] = {k: {'objects': v['objects'], 'islands': v['islands']} for k, v in conn.items()}
    rep['connect']['R136-1_to_plane'] = conn['VCC3V3']['pads']['R136-1'] == 'plane'
    rep['connect']['hanging_ends'] = hang
    lines.append('connect: FT-RXTX-LED %d island(s) (U2-54/55 + LD6-K together: %s), NetLD6_A %d island(s), R136-1 -> L5 plane: %s, '
                 'hanging new ends %d' % (conn['FT-RXTX-LED']['islands'], ft['U2-54'] == ft['U2-55'] == ft['LD6-K'],
                                         conn['NetLD6_A']['islands'], rep['connect']['R136-1_to_plane'], len(hang)))
    lens = defaultdict(float)
    for t in new_t:
        lens[(t['net'], t['layer'])] += math.hypot(t['x2'] - t['x1'], t['y2'] - t['y1'])
    rep['added_length'] = {'%s %s' % k: round(v, 3) for k, v in sorted(lens.items())}
    rep['added_length_total'] = round(sum(lens.values()), 3)

    # ---------------------------------------------------------------- edge
    em = min([min(x, y, W - x, H - y) for kk, o in items for (x, y) in
              ([(o['x1'], o['y1']), (o['x2'], o['y2'])] if kk == 't' else [(o['x'], o['y'])])] or [99])
    eg = []
    for kk, o in items:
        s = bbox(geo[id(o)][0])
        eg.append(min(s[0], s[1], W - s[2], H - s[3]))
    rep['edge_min'] = round(min(eg), 4)
    if min(eg) < EDGE - 1e-4:
        fails.append('new copper %.4f from the edge' % min(eg))
    lines.append('edge: new / moved copper min %.4f from the outline (rule 0.40)' % min(eg))

    # ---------------------------------------------------------------- USB
    def usb(Mt, Mv, Mp):
        return (Counter(tkey(t) for t in Mt if t['net'] in ('USB_D_P', 'USB_D_N')),
                Counter(vkey(v) for v in Mv if v['net'] in ('USB_D_P', 'USB_D_N')),
                Counter(pkey(p) for p in Mp if p['net'] in ('USB_D_P', 'USB_D_N')))
    same = usb(Mc['tracks'], Mc['vias'], Mc['pads']) == usb(tracks, vias, pads)
    Lp = sum(math.hypot(t['x2'] - t['x1'], t['y2'] - t['y1']) for t in tracks if t['net'] == 'USB_D_P')
    Ln = sum(math.hypot(t['x2'] - t['x1'], t['y2'] - t['y1']) for t in tracks if t['net'] == 'USB_D_N')
    pair = [t for t in tracks if t['net'] in ('USB_D_P', 'USB_D_N') and t['layer'] == 'Top Layer']
    l2 = []
    for v in new_v:
        if v['net'] != 'GND' and 'L2-GND' in span(v):
            g = min(dist(geo[id(v)][0], shape_of('t', t)) for t in pair)
            l2.append((desc('v', v), round(g, 4), round(g - 0.09, 4)))
    usb_pad = []
    for p in moved:
        if 'Top Layer' in p['layers']:
            usb_pad.append(('%s-%s' % (p['ref'], p['pad']), round(min(dist(geo[id(p)][0], shape_of('t', t)) for t in pair), 4)))
    rep['usb'] = {'identical_multisets': same, 'P_mm': round(Lp, 4), 'N_mm': round(Ln, 4), 'new_vias_through_L2': l2,
                  'moved_top_pads_to_pair': usb_pad}
    if not same:
        fails.append('USB pair copper changed')
    if any(x[2] < AIM - 1e-4 for x in l2):
        fails.append('new L2 antipad within 0.10 of the pair: %s' % l2)
    lines.append('usb: pair pads/tracks/vias identical: %s; P %.4f N %.4f; new L2 vias (land gap, antipad gap at 0.09): %s; '
                 'moved Top pads to the pair: %s' % (same, Lp, Ln, l2, usb_pad))

    # ---------------------------------------------------------------- vias
    def vclass(v):
        s = span(v)
        return '%s..%s %.2f/%.2f' % (s[0], s[-1], v['size'], v['hole'])
    LASER = {('Top Layer', 'L2-GND'), ('L2-GND', 'L3-SIG'), ('L4-SIG', 'L5-VCC3V3'), ('L5-VCC3V3', 'Bottom Layer')}

    def tally(V):
        c = Counter()
        for v in V:
            s = span(v)
            if (s[0], s[-1]) in LASER and abs(v['size'] - 0.30) < 1e-6 and abs(v['hole'] - 0.15) < 1e-6:
                c['laser ' + s[0] + '..' + s[-1]] += 1
                c['lasers'] += 1
            elif (s[0], s[-1]) == ('L3-SIG', 'L4-SIG'):
                c['buried'] += 1
            elif s == STACK:
                c['through'] += 1
            else:
                c['other ' + vclass(v)] += 1
        return dict(sorted(c.items()))
    holes = [('v', v) for v in vias] + [('p', p) for p in pads if p['drill'] > 0]
    hh_sh, hh_dis = [], []
    for v in new_v:
        for k, o in holes:
            if o is v or abs(o['x'] - v['x']) > 1.5 or abs(o['y'] - v['y']) > 1.5:
                continue
            if k == 'v' and abs(o['x'] - v['x']) < 1e-6 and abs(o['y'] - v['y']) < 1e-6:
                continue           # the same stack
            if k == 'p' and o['ref'] == 'X1' and o['pad'] in ('MS1', 'MS2'):
                yy = min(max(v['y'], o['y'] - 0.35), o['y'] + 0.35)
                g = math.hypot(o['x'] - v['x'], yy - v['y']) - 0.30 - v['hole'] / 2
                shared = True
            else:
                r = o['hole'] / 2 if k == 'v' else o['drill'] / 2
                g = math.hypot(o['x'] - v['x'], o['y'] - v['y']) - r - v['hole'] / 2
                shared = k == 'p' or bool(set(span(o)) & set(span(v)))
            (hh_sh if shared else hh_dis).append((round(g, 4), desc('v', v), desc(k, o)))
    hh_sh.sort()
    hh_dis.sort()
    if hh_sh and hh_sh[0][0] < HOLE - 1e-4:
        fails.append('hole gap on a shared layer %s' % hh_sh[0])
    smd = [p for p in pads if not p['drill']]
    vip = []
    for v in new_v:
        if span(v) == STACK:
            continue
        for p in smd:
            if not set(p['layers']) & set(span(v)):
                continue
            s = geo[id(p)][0]
            if dist(geo[id(v)][0], s) < -1e-6:
                m = min(p['w'] / 2 - abs(v['x'] - p['x']), p['h'] / 2 - abs(v['y'] - p['y'])) - v['size'] / 2
                vip.append((desc('v', v), '%s-%s' % (p['ref'], p['pad']), round(m, 4)))
    if any(x[2] < -1e-4 for x in vip):
        fails.append('microvia partly outside its pad: %s' % vip)
    nthr = sum(1 for v in new_v if span(v) == STACK)
    if nthr:
        fails.append('%d new through vias' % nthr)
    rep['vias'] = {'added_by_class': dict(Counter(vclass(v) for v in new_v)), 'current': tally(Mc['vias']),
                   'result': tally(vias), 'new_through': nthr, 'hole_shared_min': hh_sh[:3], 'hole_disjoint_below_0.24':
                   [x for x in hh_dis if x[0] < HOLE], 'via_in_pad_new': vip}
    lines.append('vias: added %s; through added %d; lasers %d -> %d (expect), buried %d -> %d, through %d -> %d' % (
        rep['vias']['added_by_class'], nthr, rep['vias']['current'].get('lasers', 0), rep['vias']['result'].get('lasers', 0),
        rep['vias']['current'].get('buried', 0), rep['vias']['result'].get('buried', 0), rep['vias']['current'].get('through', 0),
        rep['vias']['result'].get('through', 0)))
    lines.append('   per laser pair: %s' % {k: v for k, v in rep['vias']['result'].items() if k.startswith('laser ')})
    lines.append('   holes: shared-layer min %s; disjoint < 0.24: %s; microvia in SMD pad (inside margin): %s' % (
        hh_sh[:1], rep['vias']['hole_disjoint_below_0.24'], vip))

    # ---------------------------------------------------------------- mask
    rules = mask_rules()
    tent, tname = vias_tented(rules)
    if not tent:
        fails.append('vias are not tented by %s: via openings not modelled' % tname)

    def openings(side):
        out = []
        for p in pads:
            on = (p['layers'] or STACK)
            if ('Top Layer' if side == 'Top' else 'Bottom Layer') not in on:
                continue
            e, rn = expansion(rules, p['ref'])
            out.append((p, grow(geo[id(p)][0], e), e, rn))
        return out
    mrows, merged = [], []
    for side in ('Top', 'Bottom'):
        O = openings(side)
        for p, s, e, rn in O:
            if (p['ref'], p['pad']) not in MOVERS:
                continue
            best = []
            for q, t, e2, rn2 in O:
                if q is p or not near(bbox(s), bbox(t), 0.6):
                    continue
                g = dist(s, t)
                if g <= 1e-4:
                    if q['net'] != p['net'] or q['ref'] != p['ref']:
                        merged.append(('%s-%s' % (p['ref'], p['pad']), '%s-%s' % (q['ref'], q['pad']), round(g, 4)))
                    continue
                best.append((round(g, 4), '%s-%s' % (q['ref'], q['pad']), round(e2, 4)))
            best.sort()
            mrows.append({'pad': '%s-%s' % (p['ref'], p['pad']), 'side': side, 'e': round(e, 4), 'rule': rn, 'webs': best[:3]})
    wmin = min(r['webs'][0][0] for r in mrows if r['webs'])
    if wmin < 0.10 - 1e-5:
        fails.append('mask web %.4f < 0.10' % wmin)
    if merged:
        fails.append('merged openings %s' % merged)
    rep['mask'] = {'vias_tented_by': tname, 'movers': mrows, 'min_web': wmin, 'merged': merged}
    lines.append('mask: vias tented (%s); mover openings: %s; min web %.4f; merged %s' % (
        tname, ', '.join('%s %s e%.3f' % (r['pad'], r['rule'], r['e']) for r in mrows), wmin, merged))
    for r in mrows:
        lines.append('   %s %s: %s' % (r['pad'], r['side'], r['webs']))

    # ---------------------------------------------------------------- bodies
    sys.path.insert(0, TOOLS)
    import body_check as BC                                     # other parts' bodies only (data)
    comps = json.load(open(os.path.join(out, 'comps_ld6.json')))        # written by gate_ld6.py into the same folder
    parts = BC.build({'pads': pads}, comps)
    cside = {c['ref']: ('Top' if c['layer'] == 'TOP' else 'Bottom') for c in comps['comps']}
    crot = {c['ref']: c['rot'] for c in comps['comps']}

    def own_body(ref, pat, mx=False):
        ps = [p for p in moved if p['ref'] == ref]
        ex = (min(p['x'] - p['w'] / 2 for p in ps), min(p['y'] - p['h'] / 2 for p in ps),
              max(p['x'] + p['w'] / 2 for p in ps), max(p['y'] + p['h'] / 2 for p in ps))
        L_, W_ = BODY[pat][2:] if mx else BODY[pat][:2]
        if round(crot[ref]) % 180 == 90:
            L_, W_ = W_, L_
        cx, cy = (ex[0] + ex[2]) / 2, (ex[1] + ex[3]) / 2
        return (cx - L_ / 2, cy - W_ / 2, cx + L_ / 2, cy + W_ / 2)
    bodies = {'LD6': own_body('LD6', 'LED0603'), 'R136': own_body('R136', 'R0201')}
    bodies_max = {'LD6': own_body('LD6', 'LED0603', True), 'R136': own_body('R136', 'R0201', True)}
    brows = {}
    for ref in ('LD6', 'R136'):
        s = cside[ref]
        lst = []
        for other, v in parts[s].items():
            if other.split('[')[0] in ('LD6', 'R136') and other.split('[')[0] == ref:
                continue
            ob = v['body']
            if other == ('R136' if ref == 'LD6' else 'LD6'):
                ob = [bodies[other]]
            for b in ob:
                lst.append((round(d_rect_rect(bodies[ref], b), 4), other))
        lst.sort()
        brows[ref] = {'side': s, 'body': [round(x, 4) for x in bodies[ref]], 'nearest': lst[:4]}
        if lst and lst[0][0] < SILK - 1e-4:
            fails.append('%s body %.4f from %s (Component Clearance 0.254)' % (ref, lst[0][0], lst[0][1]))
    T = json.load(open(TOOLS + '/mating.json'))['footprints']['MOLEX-105017-0001']
    x1 = [p for p in pads if p['ref'] == 'X1']
    ox, oy = [p['x'] for p in x1 if p['pad'] == '3'][0], [p['y'] for p in x1 if p['pad'] == '3'][0]
    shell = (ox + T['body'][0][0], oy + T['body'][0][1], ox + T['body'][0][2], oy + T['body'][0][3])
    env = T['envelope'][0]['box']
    overm = (ox + env[0], oy + env[1], ox + env[2], oy + env[3])
    x1mech = parts['Top']['X1']['body'][0]
    ld6p = [p for p in moved if p['ref'] == 'LD6']
    rep['body'] = {'nominal': brows, 'LD6_max_body_to_X1_mech': round(min(d_rect_rect(bodies_max['LD6'], x1mech), 9), 4),
                   'X1_mech_body_to_LD6_pads': round(min(d_rect_rect(geo[id(p)][0][1], x1mech) for p in ld6p), 4),
                   'X1_datasheet_shell_to_LD6_pads': round(min(d_rect_rect(geo[id(p)][0][1], shell) for p in ld6p), 4),
                   'X1_datasheet_shell_to_LD6_body': round(d_rect_rect(bodies['LD6'], shell), 4),
                   'plug_overmold_to_LD6_body': round(d_rect_rect(bodies['LD6'], overm), 4),
                   'overmold_box': [round(x, 4) for x in overm], 'board_edge_y': H,
                   'LD6_side': cside['LD6']}
    if cside['LD6'] != 'Top':
        fails.append('LD6 not on Top')
    lines.append('body: LD6 %s nearest %s; R136 %s nearest %s' % (brows['LD6']['side'], brows['LD6']['nearest'][:2],
                                                                  brows['R136']['side'], brows['R136']['nearest'][:2]))
    lines.append('   X1 mech body -> LD6 pads %.4f, LD6 max body -> X1 mech body %.4f; datasheet shell -> LD6 pads %.4f / body %.4f; '
                 'mated plug overmold (y >= %.4f, off-board) -> LD6 body %.4f' % (
                     rep['body']['X1_mech_body_to_LD6_pads'], rep['body']['LD6_max_body_to_X1_mech'],
                     rep['body']['X1_datasheet_shell_to_LD6_pads'], rep['body']['X1_datasheet_shell_to_LD6_body'], overm[1],
                     rep['body']['plug_overmold_to_LD6_body']))

    # ---------------------------------------------------------------- silk
    G = json.load(open(os.path.join(out, 'geom_cur.json')))
    ax, ay = SP['label']['x'], SP['label']['y']
    if SP['label'].get('rot', 0) != 0 or abs(SP['label'].get('height', 0.8) - 0.8) > 1e-6 or abs(SP['label'].get('width', 0.15) - 0.15) > 1e-6:
        fails.append('label not rot 0 / 0.80 / 0.15 (the ink offsets assume that)')
    lab = ('rect', (ax + LABEL_OFF[0], ay + LABEL_OFF[1], ax + LABEL_OFF[2], ay + LABEL_OFF[3]))
    dot = ('cap', (SP['dot']['x'], SP['dot']['y']), (SP['dot']['x'], SP['dot']['y']), DOT_OUTER)
    O = openings('Top')
    srows = {}
    for nm, s in (('label', lab), ('dot', dot)):
        cu = sorted((round(dist(s, geo[id(p)][0]), 4), '%s-%s' % (p['ref'], p['pad'])) for p, _, _, _ in O)
        op = sorted((round(dist(s, t), 4), '%s-%s' % (p['ref'], p['pad'])) for p, t, _, _ in O)
        ov = []
        for tr in G['tracks']:
            if tr['layer'] != 33:
                continue
            ov.append((round(dist(s, ('cap', (tr['x1'], tr['y1']), (tr['x2'], tr['y2']), tr['w'] / 2)), 4), 'overlay track %s' % tr['ref']))
        for a in G['arcs']:
            if a['layer'] != 33 or a['ref'] == 'LD6':
                continue
            ov.append((round(dist(s, ('cap', (a['cx'], a['cy']), (a['cx'], a['cy']), a['r'] + a['w'] / 2)), 4),
                       'overlay arc %s (as full circle)' % a['ref']))
        for t in G['texts']:
            if t['layer'] != 33 or not t['shown'] or (t['kind'] == 'free' and t['text'] == 'LD6'):
                continue
            ov.append((round(dist(s, ('rect', tuple(t['box']))), 4), 'text %s' % t['text']))
        other = dot if nm == 'label' else lab
        ov.append((round(dist(s, other), 4), 'the new ' + ('dot' if nm == 'label' else 'label')))
        ov.sort()
        bod = []
        for ref, v in parts['Top'].items():
            for b in (v['body'] if ref not in bodies else [bodies[ref]]):
                bod.append((round(dist(s, ('rect', b)), 4), ref))
        bod.sort()
        srows[nm] = {'copper': cu[:3], 'opening': op[:3], 'silk': ov[:3], 'bodies': bod[:3]}
        if cu[0][0] < SILK - 1e-4 or op[0][0] < SILK - 1e-4:
            fails.append('%s silk to pad %s / opening %s' % (nm, cu[0], op[0]))
        if ov[0][0] < SILK - 1e-4:
            fails.append('%s silk to silk %s' % (nm, ov[0]))
        if bod[0][0] < 0:
            fails.append('%s over a body %s' % (nm, bod[0]))
    cu = srows['dot']['copper']
    srows['dot']['k_nearest'] = cu[0][1] == 'LD6-K'
    srows['dot']['lead'] = round(cu[1][0] - cu[0][0], 4)
    if not srows['dot']['k_nearest'] or srows['dot']['lead'] < 0.05:
        fails.append('dot nearest pad %s, lead %.4f' % (cu[0][1], srows['dot']['lead']))
    srows['label']['to_LD6_body'] = round(dist(lab, ('rect', bodies['LD6'])), 4)
    srows['label']['ink_box'] = [round(x, 4) for x in lab[1]]
    rep['silk'] = srows
    lines.append('silk: dot (%.4f, %.4f): copper %s, opening %s, silk %s, bodies %s; K nearest %s, lead %.4f' % (
        SP['dot']['x'], SP['dot']['y'], srows['dot']['copper'][0], srows['dot']['opening'][0], srows['dot']['silk'][0],
        srows['dot']['bodies'][0], srows['dot']['k_nearest'], srows['dot']['lead']))
    lines.append('      label (%.4f, %.4f) ink %s: copper %s, opening %s, silk %s, bodies %s, to the LD6 body %.4f' % (
        ax, ay, srows['label']['ink_box'], srows['label']['copper'][0], srows['label']['opening'][0], srows['label']['silk'][0],
        srows['label']['bodies'][0], srows['label']['to_LD6_body']))

    rep['fails'] = fails
    rep['verdict'] = 'FAIL' if fails else 'PASS'
    lines.insert(0, 'indep_check %s: %s%s' % (tag, rep['verdict'], ''.join('\n   FAIL: ' + x for x in fails)))
    json.dump(rep, open(os.path.join(out, 'indep.json'), 'w', newline='\n'), indent=1, default=str)
    open(os.path.join(out, 'indep.txt'), 'w', newline='\n').write('\n'.join(lines) + '\n')
    print('\n'.join(lines))
    return 1 if fails else 0


if __name__ == '__main__':
    sys.exit(main())
