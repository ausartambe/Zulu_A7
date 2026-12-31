"""indep_jtag.py -- judge stage 2026-12-11 (Fab B Rev 4 JTAG row): an INDEPENDENT geometry check of a JTAG-row plan,
written apart from gate_jtag.py (own composition, own distance functions, own union-find, own branch-length graph, own
mask-opening model, own out-of-row census).  Read-only on the project; writes <out_dir>/indep.json and indep.txt.

    python -B tools/route/rev4/jtag/final/indep_jtag.py <tag> <base_moved.json> <twin_plan.json> <out_dir>

Shared with the gate (data only): the CURRENT route model (tools/route/illustration/base.json, bb513e6c) and the
PcbDoc's Rules6 (read here with olefile, own parser) for the mask expansions.  JP3 / JP4 pads are measured per layer:
1.30 on Bottom ("layer_wh"), 1.524 elsewhere.
Checks:
  compose     base_moved == CURRENT except the 22 mover pads; every removal key (span-aware, 0.1 um) selects exactly ONE
              base_moved object (emit_delta refuses otherwise); no added key already exists
  clearance   moved pads (per layer) / new tracks / new vias against other-net copper on each shared layer: min, < 0.10
              listed, FAIL < 0.09
  connect     own union-find per touched net (L2 = GND plane, L5 = VCC3V3 plane for vias / TH pads of that net): every
              pad of the net in ONE island (FAIL otherwise); new track ends that touch nothing (FAIL)
  edge        new tracks / vias >= 0.40 from the 69.85 x 25.40 outline (FAIL)
  untouched   USB_D_P / USB_D_N and every SDRAM net (nets of U3 + R119..R134) identical as multisets (FAIL)
  vias        new via classes (only the 5 allowed), new through vias listed, laser / buried / through totals; new holes
              and moved TH holes vs every hole sharing a layer >= 0.24 (FAIL); through-via lands vs SMD pads (FAIL on
              overlap); microvias in SMD pads and how far inside
  mask        moved pads' openings (pad + Rules6 expansion; vias tented) vs every other opening on the same side: min
              web (FAIL < 0.10), merged openings of different pads (FAIL)
  jtag        own Dijkstra over the result copper: header pin -> nearest pre-existing copper of the net (branch),
              header pin -> U2 pin, net track length before / after, vias on the net
  census      changed objects outside the row area (W: x <= 17.5, y >= 15.0; E: within 3.0 of the old JP3 / JP4 holes):
              per net, removed / added counts and lengths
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
TOOLS = os.path.abspath(os.path.join(HERE, '..', '..', '..', '..'))
CURRENT = os.path.join(TOOLS, 'route', 'illustration', 'base.json')
CURRENT_MD5 = 'bb513e6c222d8b51413f0078f785af78'
PCB = os.path.join(os.path.dirname(TOOLS), 'Imported zulu_a7.PrjPcb', 'zulu_a7_fab_b.PcbDoc')
STACK = ['Top Layer', 'L2-GND', 'L3-SIG', 'L4-SIG', 'L5-VCC3V3', 'Bottom Layer']
PLANE = {'L2-GND': 'GND', 'L5-VCC3V3': 'VCC3V3'}
W, H = 69.85, 25.4
MOVERS = {'JP3', 'JP4', 'C11', 'C12', 'C13', 'R34', 'R35'}
CLEAR, AIM, EDGE, HOLE, WEB = 0.09, 0.10, 0.40, 0.24, 0.10
JTAG = {'TCK': ('JP3', '1', 'U2', '16'), 'TMS': ('JP3', '2', 'U2', '19'), 'TDI': ('JP4', '1', 'U2', '17'),
        'TDO': ('JP4', '2', 'U2', '18')}
OLD_HOLES = [(61.76, 3.72), (64.30, 3.72), (66.84, 3.72), (61.76, 21.68), (64.30, 21.68), (66.84, 21.68)]
ROW_W = (0.0, 15.0, 17.5, 25.4)
LASER = {('Top Layer', 'L2-GND'), ('L2-GND', 'L3-SIG'), ('L4-SIG', 'L5-VCC3V3'), ('L5-VCC3V3', 'Bottom Layer')}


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
    f = olefile.OleFileIO(PCB)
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


# ------------------------------------------------------------------------------------------------ main
def main():
    tag, bm_path, tw_path, out = sys.argv[1:5]
    os.makedirs(out, exist_ok=True)
    rep = {'tag': tag, 'md5': {'current': md5(CURRENT), 'base_moved': md5(bm_path), 'twin': md5(tw_path), 'pcb': md5(PCB)}}
    fails, lines = [], []
    assert rep['md5']['current'] == CURRENT_MD5
    Mc, Mb, P = (json.load(open(p)) for p in (CURRENT, bm_path, tw_path))
    Mb['pads'] = [p for p in Mb['pads'] if p['ref'] != 'KO']

    # ---------------------------------------------------------------- compose
    pc = Counter(pkey(p) for p in Mc['pads'] if p['ref'] not in MOVERS)
    pb = Counter(pkey(p) for p in Mb['pads'] if p['ref'] not in MOVERS)
    if pc != pb or Counter(tkey(t) for t in Mc['tracks']) != Counter(tkey(t) for t in Mb['tracks']) or \
            Counter(vkey(v) for v in Mc['vias']) != Counter(vkey(v) for v in Mb['vias']):
        fails.append('base_moved differs from CURRENT outside the mover pads')
    nmov = sum(1 for p in Mb['pads'] if p['ref'] in MOVERS)
    moved = [p for p in Mb['pads'] if p['ref'] in MOVERS]
    if P.get('moves'):
        fails.append('plan has moves')
    tc = Counter(tkey(t) for t in Mb['tracks'])
    vc = Counter(vkey(v) for v in Mb['vias'])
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
    if len(set(tkey(t) for t in P['tracks'])) != len(P['tracks']) or len(set(vkey(v) for v in P['vias'])) != len(P['vias']):
        fails.append('duplicate added keys in the plan')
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
    new_t = [dict(t) for t in P['tracks']]
    new_v = [dict(v, span=span(v)) for v in P['vias']]
    kept_ids = {id(o) for o in tracks + vias}
    tracks += new_t
    vias += new_v
    pads = Mb['pads']
    rep['counts'] = {'pads': len(pads), 'moved_pads': nmov, 'tracks': len(tracks), 'vias': len(vias),
                     'removed_tracks': len(P['remove']), 'removed_vias': len(P['remove_vias']),
                     'added_tracks': len(new_t), 'added_vias': len(new_v)}
    lines.append('compose: pads %d (%d moved), tracks %d -> %d (-%d +%d), vias %d -> %d (-%d +%d); removal keys unique: %s'
                 % (len(pads), nmov, len(Mc['tracks']), len(tracks), len(P['remove']), len(new_t), len(Mc['vias']),
                    len(vias), len(P['remove_vias']), len(new_v), not any('matches' in f for f in fails)))

    objs = [('p', p) for p in pads] + [('t', t) for t in tracks] + [('v', v) for v in vias]
    geo = {}
    for k, o in objs:
        geo[id(o)] = {ly: shape(k, o, ly) for ly in olayers(k, o)}
    bb = {id(o): bbox(next(iter(geo[id(o)].values()))) for _, o in objs}
    for _, o in objs:          # bbox over every layer's shape (TH pads: the largest land)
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
    rep['clearance'] = {'items': len(items), 'min': allg[0][0] if allg else None, 'tightest': allg[:10],
                        'below_0.10': below_aim}
    lines.append('clearance: %d moved-pad / new items, min %.4f; < 0.10: %d; < 0.09: %d' % (
        len(items), allg[0][0], len(below_aim), len(below_rule)))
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
            fails.append('net %s: pads in %d islands: %s' % (net, n_isl, sorted(groups.values())))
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

    # ---------------------------------------------------------------- edge
    eg = []
    for kk, o in [('t', t) for t in new_t] + [('v', v) for v in new_v]:
        s = bb[id(o)]
        eg.append((round(min(s[0], s[1], W - s[2], H - s[3]), 4), desc(kk, o)))
    eg.sort()
    pe = sorted((round(min(bb[id(p)][0], bb[id(p)][1], W - bb[id(p)][2], H - bb[id(p)][3]), 4), desc('p', p)) for p in moved)
    rep['edge'] = {'new_min': eg[0] if eg else None, 'moved_pad_min': pe[0]}
    if eg and eg[0][0] < EDGE - 1e-4:
        fails.append('new copper %.4f from the edge: %s' % eg[0])
    lines.append('edge: new tracks / vias min %s (rule 0.40); moved pads min %s' % (eg[0] if eg else None, pe[0]))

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
    hsh = hashlib.md5(json.dumps(sorted(str(x) for x in sig(usbn, tracks, vias, pads)[0].elements())).encode()).hexdigest()
    if not usb_same:
        fails.append('USB pair copper changed')
    if not sd_same:
        fails.append('SDRAM copper changed')
    rep['untouched'] = {'usb_identical': usb_same, 'sdram_nets': len(sdram), 'sdram_identical': sd_same, 'usb_track_hash_own': hsh}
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
                continue                  # the same stack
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
    lines.append('   holes: shared-layer min %s; disjoint-span < 0.24: %d (min %s)' % (
        hh_sh[:1], len(rep['vias']['hole_disjoint_below_0.24']), hh_dis[:1]))
    lines.append('   through-via land over an SMD pad: %d; microvia / SMD pad overlaps (new vias or moved pads): %s' % (len(thr_smd), vip))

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
    lines.append('mask (moved pads, pad + Rules6 expansion; JP Bottom 1.30): min web %.4f; merged %s; tightest %s' % (wmin, merged, tight))

    # ---------------------------------------------------------------- JTAG branches (own Dijkstra)
    jt = {}
    for net, (hr, hp, ur, up) in JTAG.items():
        mem = byn[net]
        nodes = {}
        adj = defaultdict(list)

        def node(key):
            if key not in nodes:
                nodes[key] = len(nodes)
            return nodes[key]

        def edge(a, b, w):
            adj[a].append((b, w))
            adj[b].append((a, w))
        pts = defaultdict(set)            # layer -> points
        for k, o in mem:
            if k == 't':
                pts[o['layer']].add((round(o['x1'], 5), round(o['y1'], 5)))
                pts[o['layer']].add((round(o['x2'], 5), round(o['y2'], 5)))
        old_nodes = set()
        for k, o in mem:
            if k == 't':
                ly = o['layer']
                a, b = (o['x1'], o['y1']), (o['x2'], o['y2'])
                L = tlen(o)
                on = []
                for pt in pts[ly]:
                    if d_pt_seg(pt[0], pt[1], a[0], a[1], b[0], b[1]) <= o['w'] / 2 + 1e-6:
                        tpar = 0.0 if L == 0 else ((pt[0] - a[0]) * (b[0] - a[0]) + (pt[1] - a[1]) * (b[1] - a[1])) / L
                        on.append((max(0.0, min(L, tpar)), pt))
                on.sort()
                for (t1, p1), (t2, p2) in zip(on, on[1:]):
                    edge(node((ly, p1)), node((ly, p2)), t2 - t1)
                if id(o) in kept_ids:
                    old_nodes |= {node((ly, pt)) for _, pt in on}
            else:
                c = node(('obj', id(o)))
                if k == 'v' and id(o) in kept_ids:
                    old_nodes.add(c)
                if k == 'p' and not (o['ref'] == hr and o['pad'] == hp):
                    old_nodes.add(c)
                for ly in olayers(k, o):
                    s = geo[id(o)][ly]
                    for pt in pts[ly]:
                        if dist(('cap', pt, pt, 0.0), s) <= 1e-6:
                            edge(c, node((ly, pt)), math.hypot(pt[0] - o['x'], pt[1] - o['y']))
        src = None
        dst = None
        for k, o in mem:
            if k == 'p' and o['ref'] == hr and o['pad'] == hp:
                src = nodes.get(('obj', id(o)))
            if k == 'p' and o['ref'] == ur and o['pad'] == up:
                dst = nodes.get(('obj', id(o)))
        # same-net objects touching each other without a shared track point (via on pad, via in via): join centres
        objn = [(k, o) for k, o in mem if k != 't']
        for i, (ka, a) in enumerate(objn):
            for kb, b in objn[i + 1:]:
                if not near(bb[id(a)], bb[id(b)], 0.01):
                    continue
                for ly in set(geo[id(a)]) & set(geo[id(b)]):
                    if dist(geo[id(a)][ly], geo[id(b)][ly]) <= 1e-4:
                        edge(node(('obj', id(a))), node(('obj', id(b))), math.hypot(a['x'] - b['x'], a['y'] - b['y']))
                        break
        dd = {src: 0.0}
        hq = [(0.0, src)]
        while hq:
            d, n = heapq.heappop(hq)
            if d > dd.get(n, 1e18):
                continue
            for m, w in adj[n]:
                if d + w < dd.get(m, 1e18):
                    dd[m] = d + w
                    heapq.heappush(hq, (d + w, m))
        br = min((dd[n] for n in old_nodes if n in dd), default=None)
        to_u2 = dd.get(dst)
        nl_c = sum(tlen(t) for t in Mc['tracks'] if t['net'] == net)
        nl_r = sum(tlen(t) for t in tracks if t['net'] == net)
        nv_c = sum(1 for v in Mc['vias'] if v['net'] == net)
        nv_r = sum(1 for v in vias if v['net'] == net)
        jt[net] = {'header': '%s-%s' % (hr, hp), 'branch_mm': None if br is None else round(br, 3),
                   'to_U2_pin_mm': None if to_u2 is None else round(to_u2, 3), 'net_len_before': round(nl_c, 2),
                   'net_len_after': round(nl_r, 2), 'delta': round(nl_r - nl_c, 2), 'vias_before': nv_c, 'vias_after': nv_r}
        if br is None or to_u2 is None:
            fails.append('JTAG %s: header pin not connected (branch %s, to U2 %s)' % (net, br, to_u2))
    rep['jtag'] = jt
    rep['jtag_total_delta'] = round(sum(v['delta'] for v in jt.values()), 2)
    for net in ('TCK', 'TMS', 'TDI', 'TDO'):
        j = jt[net]
        lines.append('jtag %s %s: branch %s mm, header -> U2 pin %s mm, net %.2f -> %.2f (%+.2f), vias %d -> %d' % (
            net, j['header'], j['branch_mm'], j['to_U2_pin_mm'], j['net_len_before'], j['net_len_after'], j['delta'],
            j['vias_before'], j['vias_after']))
    lines.append('jtag total net length change %+.2f mm' % rep['jtag_total_delta'])

    # ---------------------------------------------------------------- census outside the row area
    def in_row(b):
        if b[0] >= ROW_W[0] and b[1] >= ROW_W[1] and b[2] <= ROW_W[2] and b[3] <= ROW_W[3]:
            return True
        cx, cy = (b[0] + b[2]) / 2, (b[1] + b[3]) / 2
        return any(math.hypot(cx - x, cy - y) <= 3.0 for x, y in OLD_HOLES)
    cen = defaultdict(lambda: {'rem_t': 0, 'add_t': 0, 'rem_v': 0, 'add_v': 0, 'rem_len': 0.0, 'add_len': 0.0})
    for t in rem_t:
        if not in_row(bbox(shape('t', t))):
            cen[t['net']]['rem_t'] += 1
            cen[t['net']]['rem_len'] += tlen(t)
    for t in new_t:
        if not in_row(bbox(shape('t', t))):
            cen[t['net']]['add_t'] += 1
            cen[t['net']]['add_len'] += tlen(t)
    for v in rem_v:
        if not in_row(bbox(shape('v', v))):
            cen[v['net']]['rem_v'] += 1
    for v in new_v:
        if not in_row(bbox(shape('v', v))):
            cen[v['net']]['add_v'] += 1
    cen = {k: dict(v, rem_len=round(v['rem_len'], 2), add_len=round(v['add_len'], 2)) for k, v in sorted(cen.items())}
    non_jtag_out = sorted(k for k in cen if k not in JTAG)
    rep['census'] = {'touched_nets': touched, 'outside_row': cen, 'non_jtag_nets_outside_row': non_jtag_out,
                     'outside_vias': [desc('v', v) for v in new_v if not in_row(bbox(shape('v', v)))]}
    lines.append('census: %d nets touched %s' % (len(touched), touched))
    lines.append('   outside the row area (W x<=17.5 y>=15.0, E 3.0 around the old JP holes): %s' % cen)
    lines.append('   non-JTAG nets changed outside the row area: %d %s' % (len(non_jtag_out), non_jtag_out))
    lines.append('   new vias outside the row area: %s' % rep['census']['outside_vias'])

    rep['fails'] = fails
    rep['result'] = 'FAIL' if fails else 'PASS'
    lines.insert(0, 'indep_jtag %s: %s  (base_moved %s, twin %s, current %s, pcb %s)' % (
        tag, rep['result'], rep['md5']['base_moved'][:8], rep['md5']['twin'][:8], rep['md5']['current'][:8], rep['md5']['pcb'][:8]))
    for f in fails:
        lines.append('FAIL ' + f)
    json.dump(rep, open(os.path.join(out, 'indep.json'), 'w', newline='\n'), indent=1, default=str)
    open(os.path.join(out, 'indep.txt'), 'w', newline='\n').write('\n'.join(lines) + '\n')
    print('\n'.join(lines))
    sys.exit(1 if fails else 0)


if __name__ == '__main__':
    main()
