"""indep_j1.py -- judge stage 2026-12-11 (Fab B Rev 4: J1 1.27 mm west + outline 2.75 -> 2.70 in): an INDEPENDENT
geometry check of a J1-step plan, written apart from gate_j1.py (own composition, own distance functions, own
union-find, own octagon hand-gap, own relief-spoke model, own edge / outline census).  Geometry helpers are copied from
tools/route/rev4/jtag/final/indep_jtag.py (themselves written apart from the gates).  Read-only on the project; writes
<out_dir>/indep.json and indep.txt.

    python -B tools/route/rev4/j1/final/indep_j1.py <tag> <base_moved.json> <twin_plan.json> <out_dir>

Shared with the gate (data only): CURRENT = the JTAG step's result model (jtag/final/gates/final3/result_model.json,
md5 024ff3fc) and the Rules6 stream of the SCRATCH copy j1/scratch/pre_jtag.PcbDoc (md5 e7c1957d; Rules6 is not
touched by the JTAG step) for the mask expansions.  The live PcbDoc is never opened.
Checks (FAIL rule):
  compose     base_moved == CURRENT except the mover pads (J1 R26 R29 R32 R90 R93) and board.w; every removal key selects
              exactly ONE base_moved object; no added key already exists
  j1          J1's 12 pads == CURRENT's shifted by exactly (-1.27, 0), same pin -> net map; outer column (7-12) centre to
              the new east edge 2.18 +- 0.001
  clearance   moved pads (per layer) / new tracks / new vias against other-net copper on each shared layer: < 0.09 FAIL
  connect     own union-find per touched net (L2 = GND plane, L5 = VCC3V3 plane for vias / TH pads of that net): every
              pad of the net in ONE island; new track ends touching nothing (FAIL)
  edge        new tracks / vias >= 0.40 from every edge of the 68.58 x 25.40 outline; EVERY copper object inside the
              outline and >= 0.40 from the new east edge (FAIL); per-edge minima reported
  untouched   USB_D_P / USB_D_N and every SDRAM net (nets of U3 + R119..R134) identical as multisets (FAIL)
  vias        new via classes (only the 5 allowed), new through vias, laser / buried / through totals; new holes and
              moved TH holes vs every hole sharing a layer >= 0.24 (FAIL); through-via lands vs SMD pads (FAIL on
              overlap); microvias in SMD pads (FAIL if another net's)
  mask        moved pads' openings (pad + Rules6 expansion; vias tented) vs every other opening on the same side: min
              web (FAIL < 0.10), merged openings of different pads (FAIL)
  hand_gap    J1 copper (pin 1 square, pins 2-12 Altium octagons, chamfer min(w,h)/4) to every SMD pad on the same side:
              < 0.50 FAIL; per side minimum and the five re-placed parts' own minimum
  relief      J1-5 / J1-11 (GND, L2) and J1-6 / J1-12 (VCC3V3, L5): 4 spokes (+-x, +-y), 0.15 wide from the land edge to
              the land edge + 0.20 air gap + 0.05 into the pour; a spoke is cut when another-net object on that layer is
              closer than 0.09 (0.175 for a through via): 0 spokes FAIL, < 4 WARN
  pmod        per Pmod / JA / JTAG net: copper length and via count CURRENT -> result (info)
  census      changed objects with any part west of x 55.0 (outside the east end): listed (WARN if any)
"""
import hashlib
import heapq
import json
import math
import os
import re
import sys
from collections import Counter, defaultdict

sys.dont_write_bytecode = True
HERE = os.path.dirname(os.path.abspath(__file__))
J1DIR = os.path.dirname(HERE)
TOOLS = os.path.abspath(os.path.join(J1DIR, '..', '..', '..'))
CURRENT = os.path.join(TOOLS, 'route', 'rev4', 'jtag', 'final', 'gates', 'final3', 'result_model.json')
CURRENT_MD5 = '024ff3fce62585df47be5ccb7775f362'
PCB_SCRATCH = os.path.join(J1DIR, 'scratch', 'pre_jtag.PcbDoc')
PCB_SCRATCH_MD5 = 'e7c1957dae58028baa9ffde699cb468b'
STACK = ['Top Layer', 'L2-GND', 'L3-SIG', 'L4-SIG', 'L5-VCC3V3', 'Bottom Layer']
PLANE = {'L2-GND': 'GND', 'L5-VCC3V3': 'VCC3V3'}
W_OLD, W, H = 69.85, 68.58, 25.4
MOVERS = {'J1', 'R26', 'R29', 'R32', 'R90', 'R93'}
CLEAR, AIM, EDGE, HOLE, WEB, HAND = 0.09, 0.10, 0.40, 0.24, 0.10, 0.50
J1_DX = -1.27
LASER = {('Top Layer', 'L2-GND'), ('L2-GND', 'L3-SIG'), ('L4-SIG', 'L5-VCC3V3'), ('L5-VCC3V3', 'Bottom Layer')}
AIR, SPOKE_W, INTO, CLR_THRU = 0.20, 0.15, 0.05, 0.175
EAST_END_X = 55.0
NETS_INFO = ['PMOD-%d' % k for k in (1, 2, 3, 4, 7, 8, 9, 10)] + ['JA%d' % k for k in (1, 2, 3, 4, 7, 8, 9, 10)] + \
    ['TDI', 'TDO', 'TCK', 'TMS', 'UART_FT_CTS#']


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
    lw = tuple(sorted((k, tuple(q4(x) for x in v)) for k, v in (p.get('layer_wh') or {}).items()))
    return (p['ref'], p['pad'], p['net'], q4(p['x']), q4(p['y']), q4(p['w']), q4(p['h']), tuple(p['layers']),
            q4(p['drill']), lw)


def tlen(t):
    return math.hypot(t['x2'] - t['x1'], t['y2'] - t['y1'])


# ------------------------------------------------------------------------------------------------ geometry (own)
def d_pt_seg(px, py, ax, ay, bx, by):
    dx, dy = bx - ax, by - ay
    L2 = dx * dx + dy * dy
    t = 0.0 if L2 == 0 else max(0.0, min(1.0, ((px - ax) * dx + (py - ay) * dy) / L2))
    return math.hypot(px - ax - t * dx, py - ay - t * dy)


def _cr(o, a, b):
    return (a[0] - o[0]) * (b[1] - o[1]) - (a[1] - o[1]) * (b[0] - o[0])


def d_seg_seg(a, b, c, d):
    d1, d2, d3, d4 = _cr(c, d, a), _cr(c, d, b), _cr(a, b, c), _cr(a, b, d)
    if d1 * d2 < 0 and d3 * d4 < 0:
        return 0.0
    return min(d_pt_seg(a[0], a[1], c[0], c[1], d[0], d[1]), d_pt_seg(b[0], b[1], c[0], c[1], d[0], d[1]),
               d_pt_seg(c[0], c[1], a[0], a[1], b[0], b[1]), d_pt_seg(d[0], d[1], a[0], a[1], b[0], b[1]))


def d_seg_rect(a, b, r):
    if r[0] <= a[0] <= r[2] and r[1] <= a[1] <= r[3]:
        return -1.0
    if r[0] <= b[0] <= r[2] and r[1] <= b[1] <= r[3]:
        return -1.0
    cs = [(r[0], r[1]), (r[2], r[1]), (r[2], r[3]), (r[0], r[3])]
    return min(d_seg_seg(a, b, cs[i], cs[(i + 1) % 4]) for i in range(4))


def d_rect_rect(r, s):
    dx = max(r[0] - s[2], s[0] - r[2], 0.0)
    dy = max(r[1] - s[3], s[1] - r[3], 0.0)
    if dx == 0 and dy == 0:
        return -min(r[2] - s[0], s[2] - r[0], r[3] - s[1], s[3] - r[1])
    return math.hypot(dx, dy)


def pad_wh(p, layer):
    lw = (p.get('layer_wh') or {}).get(layer)
    return (lw[0], lw[1]) if lw else (p['w'], p['h'])


def pad_shape(p, layer):
    w, h = pad_wh(p, layer)
    if p['shape'] == 'circle':
        r = min(w, h) / 2
        if abs(w - h) < 1e-3:
            return ('cap', (p['x'], p['y']), (p['x'], p['y']), r)
        if w > h:
            return ('cap', (p['x'] - w / 2 + r, p['y']), (p['x'] + w / 2 - r, p['y']), r)
        return ('cap', (p['x'], p['y'] - h / 2 + r), (p['x'], p['y'] + h / 2 - r), r)
    return ('rect', (p['x'] - w / 2, p['y'] - h / 2, p['x'] + w / 2, p['y'] + h / 2))


def shape(kind, o, layer=None):
    if kind == 't':
        return ('cap', (o['x1'], o['y1']), (o['x2'], o['y2']), o['w'] / 2)
    if kind == 'v':
        return ('cap', (o['x'], o['y']), (o['x'], o['y']), o['size'] / 2)
    return pad_shape(o, layer)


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
    d = d_seg_rect(s[1], s[2], t[1])
    if d < 0:          # a capsule end inside the rect: penetration (approximate, negative)
        r = t[1]
        return -min(min(p[0] - r[0], r[2] - p[0], p[1] - r[1], r[3] - p[1]) for p in (s[1], s[2])
                    if r[0] <= p[0] <= r[2] and r[1] <= p[1] <= r[3]) - s[3]
    return d - s[3]


def bbox(s):
    if s[0] == 'rect':
        return s[1]
    (ax, ay), (bx, by), r = s[1], s[2], s[3]
    return (min(ax, bx) - r, min(ay, by) - r, max(ax, bx) + r, max(ay, by) + r)


def near(a, b, d):
    return a[0] - d <= b[2] and b[0] - d <= a[2] and a[1] - d <= b[3] and b[1] - d <= a[3]


def olayers(kind, o):
    if kind == 't':
        return [o['layer']]
    if kind == 'v':
        return span(o)
    return list(o['layers'] or STACK)


def desc(kind, o):
    if kind == 't':
        return 'track %s %s w%.4g (%.4f,%.4f)-(%.4f,%.4f)' % (o['net'], o['layer'], o['w'], o['x1'], o['y1'], o['x2'], o['y2'])
    if kind == 'v':
        s = span(o)
        return 'via %s (%.4f,%.4f) %.2f/%.2f %s..%s' % (o['net'], o['x'], o['y'], o['size'], o['hole'], s[0], s[-1])
    return 'pad %s-%s (%s)' % (o['ref'], o['pad'], o['net'])


# ------------------------------------------------------------------------------------------------ Rules6 (own parser)
def mil(v):
    v = v.strip()
    return float(v[:-3]) * 0.0254 if v.endswith('mil') else float(v[:-2]) if v.endswith('mm') else float(v) * 0.0254


def mask_rules():
    import olefile
    f = olefile.OleFileIO(PCB_SCRATCH)
    d = f.openstream('Rules6/Data').read().decode('latin-1', 'replace')
    f.close()
    out = []
    for r in d.split(chr(0)):
        if 'RULEKIND=SolderMaskExpansion' not in r:
            continue
        kv = dict(x.split('=', 1) for x in r.strip('|').split('|') if '=' in x)
        if kv.get('ENABLED') == 'TRUE':
            out.append(kv)
    out.sort(key=lambda k: int(k.get('PRIORITY', '999')))
    return out


def expansion(rules, ref):
    for r in rules:
        s1 = r.get('SCOPE1EXPRESSION', '')
        m = re.fullmatch(r"InComponent\('([^']*)'\)", s1)
        if s1 == 'All' or (m and m.group(1) == ref):
            return mil(r['EXPANSION']), r['NAME']
    return None, None


# ------------------------------------------------------------------------------------------------ own J1 / SMD polygons
def j1_poly(p):
    """J1 pad copper: pin 1 square, the others Altium octagons (chamfer min(w, h) / 4)"""
    x, y, w, h = p['x'], p['y'], p['w'], p['h']
    hw, hh = w / 2, h / 2
    if p['pad'] == '1':
        return [(x - hw, y - hh), (x + hw, y - hh), (x + hw, y + hh), (x - hw, y + hh)]
    c = min(w, h) / 4
    return [(x - hw + c, y - hh), (x + hw - c, y - hh), (x + hw, y - hh + c), (x + hw, y + hh - c),
            (x + hw - c, y + hh), (x - hw + c, y + hh), (x - hw, y + hh - c), (x - hw, y - hh + c)]


def in_convex(pt, poly):
    sg = 0
    for i in range(len(poly)):
        a, b = poly[i], poly[(i + 1) % len(poly)]
        c = (b[0] - a[0]) * (pt[1] - a[1]) - (b[1] - a[1]) * (pt[0] - a[0])
        if abs(c) < 1e-12:
            continue
        s = 1 if c > 0 else -1
        if sg and s != sg:
            return False
        sg = s
    return True


def poly_poly(A, B):
    if any(in_convex(p, B) for p in A) or any(in_convex(p, A) for p in B):
        return 0.0
    d = 1e9
    for P_, Q_ in ((A, B), (B, A)):
        for i in range(len(P_)):
            a, b = P_[i], P_[(i + 1) % len(P_)]
            for q in Q_:
                d = min(d, d_pt_seg(q[0], q[1], a[0], a[1], b[0], b[1]))
    return d


def rect_poly(p):
    hw, hh = p['w'] / 2, p['h'] / 2
    return [(p['x'] - hw, p['y'] - hh), (p['x'] + hw, p['y'] - hh), (p['x'] + hw, p['y'] + hh), (p['x'] - hw, p['y'] + hh)]


def compose(Mb, P):
    tc = Counter(tkey(t) for t in Mb['tracks'])
    vc = Counter(vkey(v) for v in Mb['vias'])
    errs = []
    for t in P['remove']:
        if tc[tkey(t)] != 1:
            errs.append('removal %s matches %d objects' % (desc('t', t), tc[tkey(t)]))
    for v in P['remove_vias']:
        if vc[vkey(v)] != 1:
            errs.append('via removal %s matches %d objects' % (desc('v', v), vc[vkey(v)]))
    for t in P['tracks']:
        if tc[tkey(t)]:
            errs.append('added track already exists: %s' % desc('t', t))
    for v in P['vias']:
        if vc[vkey(v)]:
            errs.append('added via already exists: %s' % desc('v', v))
    if len(set(tkey(t) for t in P['tracks'])) != len(P['tracks']) or len(set(vkey(v) for v in P['vias'])) != len(P['vias']):
        errs.append('duplicate added keys in the plan')
    rk_t, rk_v = Counter(tkey(t) for t in P['remove']), Counter(vkey(v) for v in P['remove_vias'])
    tracks, vias, rem_t, rem_v = [], [], [], []
    for t in Mb['tracks']:
        if rk_t[tkey(t)] > 0:
            rk_t[tkey(t)] -= 1
            rem_t.append(t)
        else:
            tracks.append(t)
    for v in Mb['vias']:
        if rk_v[vkey(v)] > 0:
            rk_v[vkey(v)] -= 1
            rem_v.append(v)
        else:
            vias.append(v)
    return tracks, vias, rem_t, rem_v, errs


def main():
    tag, bm_path, tw_path, out = sys.argv[1:5]
    os.makedirs(out, exist_ok=True)
    rep = {'tag': tag, 'md5': {'current': md5(CURRENT), 'base_moved': md5(bm_path), 'twin': md5(tw_path),
                               'pcb_scratch': md5(PCB_SCRATCH)}}
    fails, warns, lines = [], [], []
    assert rep['md5']['current'] == CURRENT_MD5, 'CURRENT changed'
    assert rep['md5']['pcb_scratch'] == PCB_SCRATCH_MD5, 'scratch PcbDoc changed'
    Mc, Mb, P = (json.load(open(p)) for p in (CURRENT, bm_path, tw_path))
    Mb['pads'] = [p for p in Mb['pads'] if p['ref'] != 'KO']
    if abs(Mb['board']['w'] - W) > 1e-6 or abs(Mb['board']['h'] - H) > 1e-6:
        fails.append('base_moved board %s, expected %.2f x %.2f' % (Mb['board'], W, H))

    # ---------------------------------------------------------------- compose
    pc = Counter(pkey(p) for p in Mc['pads'] if p['ref'] not in MOVERS)
    pb = Counter(pkey(p) for p in Mb['pads'] if p['ref'] not in MOVERS)
    if pc != pb or Counter(tkey(t) for t in Mc['tracks']) != Counter(tkey(t) for t in Mb['tracks']) or \
            Counter(vkey(v) for v in Mc['vias']) != Counter(vkey(v) for v in Mb['vias']):
        fails.append('base_moved differs from CURRENT outside the mover pads')
    if P.get('moves'):
        fails.append('plan has moves')
    moved = [p for p in Mb['pads'] if p['ref'] in MOVERS]
    cur_mov = {(p['ref'], p['pad']): p for p in Mc['pads'] if p['ref'] in MOVERS}
    really = sorted({p['ref'] for p in moved if pkey(p) != pkey(cur_mov[(p['ref'], p['pad'])])})
    tracks, vias, rem_t, rem_v, errs = compose(Mb, P)
    fails += errs
    new_t = [dict(t) for t in P['tracks']]
    new_v = [dict(v, span=span(v)) for v in P['vias']]
    kept_ids = {id(o) for o in tracks + vias}
    tracks += new_t
    vias += new_v
    pads = Mb['pads']
    rep['counts'] = {'pads': len(pads), 'moved_pads': len(moved), 'parts_moved': really, 'tracks': len(tracks), 'vias': len(vias),
                     'removed_tracks': len(P['remove']), 'removed_vias': len(P['remove_vias']),
                     'added_tracks': len(new_t), 'added_vias': len(new_v)}
    lines.append('compose: pads %d (%d mover pads, parts moved %s), tracks %d -> %d (-%d +%d), vias %d -> %d (-%d +%d); '
                 'removal keys unique: %s' % (len(pads), len(moved), really, len(Mc['tracks']), len(tracks), len(P['remove']),
                                              len(new_t), len(Mc['vias']), len(vias), len(P['remove_vias']), len(new_v), not errs))

    # ---------------------------------------------------------------- J1 relation
    j1c = {p['pad']: p for p in Mc['pads'] if p['ref'] == 'J1'}
    j1n = {p['pad']: p for p in pads if p['ref'] == 'J1'}
    bad = []
    for k, p in j1c.items():
        q = j1n.get(k)
        if q is None or q['net'] != p['net'] or abs(q['x'] - (p['x'] + J1_DX)) > 1e-4 or abs(q['y'] - p['y']) > 1e-4 or \
                abs(q['w'] - p['w']) > 1e-6 or abs(q['h'] - p['h']) > 1e-6 or abs(q['drill'] - p['drill']) > 1e-6:
            bad.append(k)
    outer = sorted({round(j1n[k]['x'], 4) for k in ('7', '8', '9', '10', '11', '12')})
    inner = sorted({round(j1n[k]['x'], 4) for k in ('1', '2', '3', '4', '5', '6')})
    rel = round(W - outer[0], 4) if len(outer) == 1 else None
    pin_net = {k: j1n[k]['net'] for k in sorted(j1n, key=int)}
    rep['j1'] = {'pads_shifted_exactly': not bad, 'bad': bad, 'outer_x': outer, 'inner_x': inner, 'outer_to_east_edge': rel,
                 'pin_net': pin_net, 'copper_to_east_edge': round(W - max(q['x'] + q['w'] / 2 for q in j1n.values()), 4)}
    if bad or len(j1n) != 12:
        fails.append('J1 pads not CURRENT shifted by (-1.27, 0) with the same nets: %s' % bad)
    if rel is None or abs(rel - 2.18) > 0.001:
        fails.append('J1 outer column to the east edge %s (Rev 2 2.18)' % rel)
    lines.append('j1: 12 pads = CURRENT shifted (-1.27, 0), same pin -> net map: %s; columns x %s / %s; outer column to the '
                 'east edge %s (Rev 2 2.18); pad copper to the edge %s' % (not bad, inner, outer, rel, rep['j1']['copper_to_east_edge']))

    objs = [('p', p) for p in pads] + [('t', t) for t in tracks] + [('v', v) for v in vias]
    geo = {}
    for k, o in objs:
        geo[id(o)] = {ly: shape(k, o, ly) for ly in olayers(k, o)}
    bb = {}
    for _, o in objs:
        b = [bbox(s) for s in geo[id(o)].values()]
        bb[id(o)] = (min(x[0] for x in b), min(x[1] for x in b), max(x[2] for x in b), max(x[3] for x in b))

    # ---------------------------------------------------------------- clearance
    items = [('p', p) for p in moved] + [('t', t) for t in new_t] + [('v', v) for v in new_v]
    allg = []
    for ka, a in items:
        best = None
        for kb, b in objs:
            if b is a or (a.get('net') and b.get('net') == a.get('net')):
                continue
            if ka == 'p' and kb == 'p' and a['ref'] == b['ref'] and a['pad'] == b['pad']:
                continue
            if not near(bb[id(a)], bb[id(b)], 0.6):
                continue
            for ly, sa in geo[id(a)].items():
                sb = geo[id(b)].get(ly)
                if sb is None:
                    continue
                g = dist(sa, sb)
                if best is None or g < best[0]:
                    best = (round(g, 4), desc(ka, a), desc(kb, b), ly)
        if best:
            allg.append(best)
    allg.sort()
    below_rule = [g for g in allg if g[0] < CLEAR - 1e-4]
    below_aim = [g for g in allg if g[0] < AIM - 1e-4]
    if below_rule:
        fails.append('copper below 0.09: %s' % below_rule[:5])
    rep['clearance'] = {'items': len(items), 'min': allg[0][0] if allg else None, 'tightest': allg[:10], 'below_0.10': below_aim}
    lines.append('clearance: %d moved-pad / new items, min %.4f; < 0.10: %d; < 0.09: %d (J1 pads as their 1.8796 squares: '
                 'conservative)' % (len(items), allg[0][0], len(below_aim), len(below_rule)))
    for g in allg[:6]:
        lines.append('   %.4f  %s  <->  %s  [%s]' % g)

    # ---------------------------------------------------------------- connectivity
    touched = sorted({t['net'] for t in P['remove'] + P['tracks']} | {v['net'] for v in P['remove_vias'] + P['vias']} |
                     {p['net'] for p in moved})
    byn = defaultdict(list)
    for k, o in objs:
        byn[o.get('net') or ''].append((k, o))

    def islands(net, objlist):
        par = {}

        def f(x):
            while par[x] != x:
                par[x] = par[par[x]]
                x = par[x]
            return x

        def u(a, b):
            par[f(a)] = f(b)
        for k, o in objlist:
            par[id(o)] = id(o)
        pl = [ly for ly, n in PLANE.items() if n == net]
        for ly in pl:
            par[ly] = ly
        for i, (ka, a) in enumerate(objlist):
            la = geo[id(a)]
            for ly in pl:
                if ly in la and ka != 't':
                    u(id(a), ly)
            for kb, b in objlist[i + 1:]:
                if not near(bb[id(a)], bb[id(b)], 0.01):
                    continue
                lb = geo[id(b)]
                for ly in set(la) & set(lb):
                    if dist(la[ly], lb[ly]) <= 1e-4:
                        u(id(a), id(b))
                        break
        roots = Counter(f(id(o)) for k, o in objlist if k == 'p')
        return len(roots), {('%s-%s' % (o['ref'], o['pad'])): f(id(o)) for k, o in objlist if k == 'p'}
    conn = {}
    for net in touched:
        n_isl, pr = islands(net, byn[net])
        conn[net] = n_isl
        if n_isl != 1:
            groups = defaultdict(list)
            for k, r in pr.items():
                groups[r].append(k)
            fails.append('net %s: pads in %d islands: %s' % (net, n_isl, sorted(groups.values())[:4]))
    hang = []
    for t in new_t:
        for end in ((t['x1'], t['y1']), (t['x2'], t['y2'])):
            pt = ('cap', end, end, 0.0)
            ok = False
            for k, o in byn[t['net']]:
                if o is t:
                    continue
                s = geo[id(o)].get(t['layer'])
                if s is not None and near(bb[id(o)], (end[0], end[1], end[0], end[1]), 0.01) and dist(pt, s) <= 1e-4:
                    ok = True
                    break
            if not ok:
                hang.append((desc('t', t), end))
    if hang:
        fails.append('hanging new track ends: %s' % hang[:5])
    rep['connect'] = {'pad_islands': conn, 'hanging_ends': hang}
    lines.append('connect: pad islands per touched net %s; hanging new track ends %d' % (conn, len(hang)))

    # ---------------------------------------------------------------- edge (new outline)
    def edge_gaps(b):
        return {'W': b[0], 'S': b[1], 'E': W - b[2], 'N': H - b[3]}
    eg = []
    for kk, o in [('t', t) for t in new_t] + [('v', v) for v in new_v] + [('p', p) for p in moved]:
        g = edge_gaps(bb[id(o)])
        e = min(g, key=g.get)
        eg.append((round(g[e], 4), e, desc(kk, o)))
    eg.sort()
    per_edge = {}
    outside = []
    for kk, o in objs:
        g = edge_gaps(bb[id(o)])
        for e, v in g.items():
            if e not in per_edge or v < per_edge[e][0]:
                per_edge[e] = (round(v, 4), desc(kk, o))
        if min(g.values()) < 0:
            outside.append(desc(kk, o))
    rep['edge'] = {'new_or_moved_min': eg[:3], 'all_copper_per_edge': per_edge, 'outside': outside}
    if eg and eg[0][0] < EDGE - 1e-4:
        fails.append('new / moved copper %.4f from the %s edge: %s' % eg[0])
    if per_edge['E'][0] < EDGE - 1e-4:
        fails.append('copper %.4f from the new east edge: %s' % per_edge['E'])
    if outside:
        fails.append('copper outside the outline: %s' % outside[:5])
    lines.append('edge (68.58 x 25.40): new / moved copper min %s; all copper per edge %s; outside %d'
                 % (eg[0], {k: v[0] for k, v in per_edge.items()}, len(outside)))
    lines.append('   east-edge nearest: %.4f %s' % per_edge['E'])

    # ---------------------------------------------------------------- untouched nets
    sdram = {p['net'] for p in pads if p['ref'] == 'U3' and p['net']} | \
            {p['net'] for p in pads if re.fullmatch(r'R(1(19|2\d|3[0-4]))', p['ref']) and p['net']}
    sdram -= {'GND', 'VCC3V3', 'VCC1V8', 'VCC1V0', ''}
    usbn = {'USB_D_P', 'USB_D_N'}

    def sig(nets, T, V, Pp):
        return (Counter(tkey(t) for t in T if t['net'] in nets), Counter(vkey(v) for v in V if v['net'] in nets),
                Counter(pkey(p) for p in Pp if p['net'] in nets))
    usb_same = sig(usbn, Mc['tracks'], Mc['vias'], Mc['pads']) == sig(usbn, tracks, vias, pads)
    sd_same = sig(sdram, Mc['tracks'], Mc['vias'], Mc['pads']) == sig(sdram, tracks, vias, pads)
    if not usb_same:
        fails.append('USB pair copper changed')
    if not sd_same:
        fails.append('SDRAM copper changed')
    if set(touched) & (sdram | usbn):
        fails.append('touched nets include SDRAM / USB: %s' % sorted(set(touched) & (sdram | usbn)))
    rep['untouched'] = {'usb_identical': usb_same, 'sdram_nets': len(sdram), 'sdram_identical': sd_same}
    lines.append('untouched: USB pair identical %s; %d SDRAM nets identical %s' % (usb_same, len(sdram), sd_same))

    # ---------------------------------------------------------------- vias
    def vclass(v):
        s = span(v)
        if (s[0], s[-1]) in LASER and abs(v['size'] - 0.30) < 1e-6 and abs(v['hole'] - 0.15) < 1e-6:
            return 'laser %s..%s' % (s[0], s[-1])
        if (s[0], s[-1]) == ('L3-SIG', 'L4-SIG') and abs(v['size'] - 0.27) < 1e-6 and abs(v['hole'] - 0.15) < 1e-6:
            return 'buried'
        if s == STACK and abs(v['size'] - 0.35) < 1e-6 and abs(v['hole'] - 0.20) < 1e-6:
            return 'through'
        return 'OTHER %s..%s %.3f/%.3f' % (s[0], s[-1], v['size'], v['hole'])

    def tally(V):
        c = Counter(vclass(v) for v in V)
        c['lasers'] = sum(n for k, n in c.items() if k.startswith('laser'))
        c['all'] = len(V)
        return dict(sorted(c.items()))
    add_cls = Counter(vclass(v) for v in new_v)
    rem_cls = Counter(vclass(v) for v in rem_v)
    if any(k.startswith('OTHER') for k in add_cls):
        fails.append('new via of a disallowed class: %s' % add_cls)
    new_thr = [desc('v', v) for v in new_v if vclass(v) == 'through']
    rem_thr = [desc('v', v) for v in rem_v if vclass(v) == 'through']
    holes = [('v', v) for v in vias] + [('p', p) for p in pads if p['drill'] > 0]
    hh_sh, hh_dis = [], []
    probes = [('v', v) for v in new_v] + [('p', p) for p in moved if p['drill'] > 0]
    for ka, a in probes:
        ra = a['hole'] / 2 if ka == 'v' else a['drill'] / 2
        la = set(span(a)) if ka == 'v' else set(STACK)
        for k, o in holes:
            if o is a or abs(o['x'] - a['x']) > 2.0 or abs(o['y'] - a['y']) > 2.0:
                continue
            if k == 'v' and ka == 'v' and abs(o['x'] - a['x']) < 1e-6 and abs(o['y'] - a['y']) < 1e-6:
                continue
            r = o['hole'] / 2 if k == 'v' else o['drill'] / 2
            g = math.hypot(o['x'] - a['x'], o['y'] - a['y']) - r - ra
            shared = (k == 'p' or ka == 'p') or bool(set(span(o)) & la)
            (hh_sh if shared else hh_dis).append((round(g, 4), desc(ka, a), desc(k, o)))
    hh_sh.sort()
    hh_dis.sort()
    if hh_sh and hh_sh[0][0] < HOLE - 1e-4:
        fails.append('hole gap on a shared layer %s' % (hh_sh[0],))
    smd = [p for p in pads if not p['drill']]
    thr_smd, vip = [], []
    for v in vias:
        cls = vclass(v)
        isnew = id(v) not in kept_ids
        for p in smd:
            if not near(bb[id(v)], bb[id(p)], 0.0):
                continue
            ly = p['layers'][0]
            if ly not in span(v):
                continue
            g = dist(geo[id(v)][ly], geo[id(p)][ly])
            if cls == 'through' and g < -1e-6:
                thr_smd.append((desc('v', v), '%s-%s' % (p['ref'], p['pad']), round(g, 4), 'new' if isnew else 'kept'))
            if cls != 'through' and g < -1e-6 and (isnew or p['ref'] in MOVERS):
                w, h = pad_wh(p, ly)
                m = min(w / 2 - abs(v['x'] - p['x']), h / 2 - abs(v['y'] - p['y'])) - v['size'] / 2
                vip.append((desc('v', v), '%s-%s' % (p['ref'], p['pad']), round(m, 4), 'new via' if isnew else 'kept via / moved pad',
                            'same net' if v['net'] == p['net'] else 'OTHER NET'))
    if thr_smd:
        fails.append('through-via land overlapping an SMD pad: %s' % thr_smd)
    if any(x[4] != 'same net' for x in vip):
        fails.append('microvia in another net\'s SMD pad: %s' % vip)
    rep['vias'] = {'added_by_class': dict(add_cls), 'removed_by_class': dict(rem_cls), 'new_through': new_thr,
                   'removed_through': rem_thr, 'current': tally(Mc['vias']), 'result': tally(vias),
                   'hole_shared_min': hh_sh[:3], 'hole_disjoint_below_0.24': [x for x in hh_dis if x[0] < HOLE],
                   'through_over_smd': thr_smd, 'microvia_in_smd': vip}
    cu, rs = rep['vias']['current'], rep['vias']['result']
    lines.append('vias: added %s; removed %s' % (dict(add_cls), dict(rem_cls)))
    lines.append('   new through %d %s; removed through %d' % (len(new_thr), new_thr, len(rem_thr)))
    lines.append('   totals: all %d -> %d, lasers %d -> %d (mark_microvias --expect %d), buried %d -> %d, through %d -> %d'
                 % (cu['all'], rs['all'], cu['lasers'], rs['lasers'], rs['lasers'], cu.get('buried', 0), rs.get('buried', 0),
                    cu.get('through', 0), rs.get('through', 0)))
    lines.append('   per pair: %s' % {k: (cu.get(k, 0), rs.get(k, 0)) for k in sorted(set(cu) | set(rs)) if k.startswith('laser ')})
    lines.append('   holes: shared-layer min %s; disjoint-span < 0.24: %d' % (hh_sh[:1], len(rep['vias']['hole_disjoint_below_0.24'])))
    lines.append('   through-via land over an SMD pad: %d; microvia / SMD pad overlaps (new vias or moved pads): %d %s'
                 % (len(thr_smd), len(vip), [(x[1], x[2], x[4]) for x in vip]))

    # ---------------------------------------------------------------- mask
    rules = mask_rules()

    def openings(side):
        lyr = 'Top Layer' if side == 'Top' else 'Bottom Layer'
        res = []
        for p in pads:
            if lyr not in (p['layers'] or STACK):
                continue
            e, rn = expansion(rules, p['ref'])
            res.append((p, grow(geo[id(p)][lyr], e), e, rn))
        return res
    mrows, merged = [], []
    for side in ('Top', 'Bottom'):
        O = openings(side)
        for p, s, e, rn in O:
            if p['ref'] not in MOVERS:
                continue
            best = []
            for q, t, e2, rn2 in O:
                if q is p or not near(bbox(s), bbox(t), 0.6):
                    continue
                g = dist(s, t)
                if g <= 1e-4:
                    if not (q['ref'] == p['ref'] and q['pad'] == p['pad']):
                        merged.append(('%s-%s' % (p['ref'], p['pad']), '%s-%s' % (q['ref'], q['pad']), round(g, 4)))
                    continue
                best.append((round(g, 4), '%s-%s' % (q['ref'], q['pad'])))
            best.sort()
            mrows.append(('%s-%s' % (p['ref'], p['pad']), side, round(e, 4), best[:2]))
    wmin = min(r[3][0][0] for r in mrows if r[3])
    if wmin < WEB - 1e-5:
        fails.append('mask web %.4f < 0.10' % wmin)
    if merged:
        fails.append('merged openings %s' % merged)
    tight = sorted((r[3][0][0], r[0], r[1], r[3][0][1]) for r in mrows if r[3])[:6]
    rep['mask'] = {'min_web': wmin, 'merged': merged, 'tightest': tight}
    lines.append('mask (moved pads, pad + Rules6 expansion; J1 lands as 1.8796 squares): min web %.4f; merged %s; tightest %s'
                 % (wmin, merged, tight))

    # ---------------------------------------------------------------- hand gap (own octagons)
    j1p = [p for p in pads if p['ref'] == 'J1']
    hg = {'Top Layer': [], 'Bottom Layer': []}
    for q in smd:
        ly = q['layers'][0]
        if ly not in hg or abs(q['x'] - 65.13) > 6 or abs(q['y'] - 12.7) > 12:
            continue
        B = rect_poly(q)
        for p in j1p:
            hg[ly].append((round(poly_poly(j1_poly(p), B), 4), 'J1-%s' % p['pad'], '%s-%s' % (q['ref'], q['pad'])))
    for ly in hg:
        hg[ly].sort()
    mover_hg = {}
    for g, a, b in hg['Bottom Layer']:
        r = b.split('-')[0]
        if r in MOVERS and r not in mover_hg:
            mover_hg[r] = (g, a, b)
    rep['hand_gap'] = {'Top': hg['Top Layer'][:4], 'Bottom': hg['Bottom Layer'][:6], 'movers': mover_hg}
    for ly in hg:
        if hg[ly] and hg[ly][0][0] < HAND - 1e-4:
            fails.append('hand gap %s %s < 0.50' % (ly, hg[ly][0]))
    lines.append('hand_gap (own octagons): Bottom min %s; Top min %s; re-placed parts %s' % (
        hg['Bottom Layer'][0], hg['Top Layer'][0], {k: v[0] for k, v in sorted(mover_hg.items())}))

    # ---------------------------------------------------------------- relief (own spoke model)
    def spoke_margin(pad, ly, net, dx, dy):
        hw = pad['w'] / 2
        a = (pad['x'] + dx * hw, pad['y'] + dy * hw)
        b = (pad['x'] + dx * (hw + AIR + INTO), pad['y'] + dy * (hw + AIR + INTO))
        sp = ('cap', a, b, SPOKE_W / 2)
        best = (9.0, '')
        for k, o in objs:
            if o.get('net') == net or o is pad:
                continue
            s = geo[id(o)].get(ly)
            if s is None or not near(bbox(sp), bb[id(o)], 0.5):
                continue
            c = CLR_THRU if (k == 'v' and span(o) == STACK) else CLEAR
            m = dist(sp, s) - c
            if m < best[0]:
                best = (round(m, 4), desc(k, o))
        return best
    rel = {}
    for pn, ly, net in (('5', 'L2-GND', 'GND'), ('11', 'L2-GND', 'GND'), ('6', 'L5-VCC3V3', 'VCC3V3'), ('12', 'L5-VCC3V3', 'VCC3V3')):
        pad = [p for p in j1p if p['pad'] == pn][0]
        d = {nm: spoke_margin(pad, ly, net, dx, dy) for nm, dx, dy in (('+x', 1, 0), ('-x', -1, 0), ('+y', 0, 1), ('-y', 0, -1))}
        n_ok = sum(1 for v in d.values() if v[0] >= 0)
        rel['J1-' + pn] = {'spokes': n_ok, 'worst': min(d.values()), 'by_dir': d}
        if n_ok == 0:
            fails.append('J1-%s: no relief spoke on %s' % (pn, ly))
        elif n_ok < 4:
            warns.append('J1-%s: %d of 4 spokes on %s (own model), cut: %s' % (pn, n_ok, ly, {k: v for k, v in d.items() if v[0] < 0}))
    rep['relief'] = rel
    lines.append('relief (own spoke model, 0.15 wide, gap 0.20 + 0.05, clearance 0.09 / thru 0.175): %s' % {
        k: (v['spokes'], v['worst'][0]) for k, v in rel.items()})

    # ---------------------------------------------------------------- per-net info
    info = {}
    for net in NETS_INFO:
        lc = sum(tlen(t) for t in Mc['tracks'] if t['net'] == net)
        lr = sum(tlen(t) for t in tracks if t['net'] == net)
        vc_ = sum(1 for v in Mc['vias'] if v['net'] == net)
        vr = sum(1 for v in vias if v['net'] == net)
        if abs(lc - lr) > 1e-6 or vc_ != vr:
            info[net] = {'len': [round(lc, 2), round(lr, 2), round(lr - lc, 2)], 'vias': [vc_, vr]}
    rep['nets'] = info
    lines.append('nets (length mm before / after / delta, vias before / after): %s' % info)

    # ---------------------------------------------------------------- census outside the east end
    def west_of(b):
        return b[0] < EAST_END_X
    cen = []
    for kind, lst in (('removed track', rem_t), ('added track', new_t)):
        for t in lst:
            if west_of(bbox(shape('t', t))):
                cen.append('%s %s' % (kind, desc('t', t)))
    for kind, lst in (('removed via', rem_v), ('added via', new_v)):
        for v in lst:
            if west_of(bbox(shape('v', v))):
                cen.append('%s %s' % (kind, desc('v', v)))
    for p in moved:
        if west_of(bb[id(p)]) and p['ref'] in really:
            cen.append('moved pad %s' % desc('p', p))
    rep['census'] = {'touched_nets': touched, 'west_of_x55': cen}
    if cen:
        warns.append('%d changed objects reach west of x %.1f' % (len(cen), EAST_END_X))
    lines.append('census: %d nets touched %s; changed objects west of x %.1f: %d %s' % (len(touched), touched, EAST_END_X, len(cen), cen[:6]))

    rep['fails'] = fails
    rep['warns'] = warns
    rep['result'] = 'FAIL' if fails else ('WARN' if warns else 'PASS')
    lines.insert(0, 'indep_j1 %s: %s  (base_moved %s, twin %s, current %s, scratch pcb %s)' % (
        tag, rep['result'], rep['md5']['base_moved'][:8], rep['md5']['twin'][:8], rep['md5']['current'][:8], rep['md5']['pcb_scratch'][:8]))
    for f in fails:
        lines.append('FAIL ' + f)
    for w in warns:
        lines.append('WARN ' + w)
    json.dump(rep, open(os.path.join(out, 'indep.json'), 'w', newline='\n'), indent=1, default=str)
    open(os.path.join(out, 'indep.txt'), 'w', newline='\n').write('\n'.join(lines) + '\n')
    print('\n'.join(lines))
    sys.exit(1 if fails else 0)


if __name__ == '__main__':
    main()
