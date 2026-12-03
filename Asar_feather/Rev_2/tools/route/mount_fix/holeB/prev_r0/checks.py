"""Hole B own checks (2026-12-02): the things the standard gates do not measure.

    python -B checks.py            (run from this folder; writes keepout.txt, prints the check report)

  K  keepout around hole B (2.54, 20.32): every outer copper object and body within r 2.9, per side, base and after
  I  inner-layer copper around hole B (pullback 0.25 for tracks/vias, measured from the 2.5 mm hole edge)
  E  moved pads to the board edge (U10 >= 0.50), moved bodies to the outline (U10 >= 0.25, nominal and max)
  T  moved bodies to connector shells / tabs (X1 MP1-MP4, MH1-MH2) and X4 legs (>= 0.25 nominal; max reported)
  S  silk: X1 legend + U10 pin-1 tick vs exposed copper (>= 0.254), vs other silk (>= 0.254), vs bodies, vs edge;
     Bottom silk vs the new Bottom mask openings
  V  via types and laser-in-pad precedent; track widths per net vs rules and vs widths the net already uses
  F  PWR_FB3 / PWR_FB1 distance to switch-node copper (PWR_SW*), per layer, and FB3 length before / after
Exit 1 on any hard failure."""
import collections
import json
import math
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
TOOLS = os.path.normpath(os.path.join(HERE, '..', '..', '..'))
sys.path.insert(0, TOOLS)
import body_check  # noqa: E402
import board_pictures  # noqa: E402

HX, HY, HR = 2.54, 20.32, 1.25
SPAN = ['Top Layer', 'L2-GND', 'L3-SIG', 'L4-SIG', 'L5-VCC3V3', 'Bottom Layer']
BASE = json.load(open(os.path.join(HERE, '..', 'model_base.json')))
PLACED = json.load(open(os.path.join(HERE, 'model_placed.json')))
PLAN = json.load(open(os.path.join(HERE, 'plan.json')))
COMPS0 = json.load(open(os.path.join(TOOLS, 'route', 'body_gate', 'comps.json')))
COMPS1 = json.load(open(os.path.join(HERE, 'comps_after.json')))
SILK = json.load(open(os.path.join(HERE, 'silk.json')))
SILK0 = json.load(open(os.path.join(HERE, 'work', 'silk_base.json')))
MOVED = ['U10', 'C168', 'C161']
W, H = BASE['board']['w'], BASE['board']['h']
fails = []


def vspan(v):
    if v.get('from'):
        a, b = SPAN.index(v['from']), SPAN.index(v['to'])
        return SPAN[min(a, b):max(a, b) + 1]
    a, b = SPAN.index(v['span'][0]), SPAN.index(v['span'][-1])
    return SPAN[min(a, b):max(a, b) + 1]


def segd(px, py, x1, y1, x2, y2):
    vx, vy = x2 - x1, y2 - y1
    L = vx * vx + vy * vy
    t = 0 if L == 0 else max(0, min(1, ((px - x1) * vx + (py - y1) * vy) / L))
    return math.hypot(px - x1 - t * vx, py - y1 - t * vy)


def seg_seg(a, b):
    (ax1, ay1, ax2, ay2), (bx1, by1, bx2, by2) = a, b
    # segments do not cross in this use unless distance is 0; check crossing too
    def ccw(px, py, qx, qy, rx, ry):
        return (qx - px) * (ry - py) - (qy - py) * (rx - px)
    d1, d2 = ccw(ax1, ay1, ax2, ay2, bx1, by1), ccw(ax1, ay1, ax2, ay2, bx2, by2)
    d3, d4 = ccw(bx1, by1, bx2, by2, ax1, ay1), ccw(bx1, by1, bx2, by2, ax2, ay2)
    if d1 * d2 < 0 and d3 * d4 < 0:
        return 0.0
    return min(segd(ax1, ay1, bx1, by1, bx2, by2), segd(ax2, ay2, bx1, by1, bx2, by2),
               segd(bx1, by1, ax1, ay1, ax2, ay2), segd(bx2, by2, ax1, ay1, ax2, ay2))


def rect_pt(r, x, y):
    """distance from point to rect (x0, y0, x1, y1); 0 inside"""
    return math.hypot(max(r[0] - x, 0, x - r[2]), max(r[1] - y, 0, y - r[3]))


def rect_rect(a, b):
    dx = max(a[0] - b[2], b[0] - a[2])
    dy = max(a[1] - b[3], b[1] - a[3])
    if dx < 0 and dy < 0:
        return max(dx, dy)
    return math.hypot(max(dx, 0), max(dy, 0))


def seg_rect(x1, y1, x2, y2, r):
    if r[0] <= x1 <= r[2] and r[1] <= y1 <= r[3]:
        return 0.0
    edges = [(r[0], r[1], r[2], r[1]), (r[2], r[1], r[2], r[3]), (r[2], r[3], r[0], r[3]), (r[0], r[3], r[0], r[1])]
    return min(seg_seg((x1, y1, x2, y2), e) for e in edges)


def pad_rect(p, grow=0.0):
    return (p['x'] - p['w'] / 2 - grow, p['y'] - p['h'] / 2 - grow, p['x'] + p['w'] / 2 + grow, p['y'] + p['h'] / 2 + grow)


def pad_dist(p, x, y):
    if p.get('shape') == 'circle':
        return max(math.hypot(p['x'] - x, p['y'] - y) - min(p['w'], p['h']) / 2, 0)
    return rect_pt(pad_rect(p), x, y)


def is_hole(p):
    return p.get('drill') and not p.get('plated')


def outer_objects(m, side):
    L = 'Top Layer' if side == 'Top' else 'Bottom Layer'
    out = []
    for t in m['tracks']:
        if t['layer'] == L:
            d = segd(HX, HY, t['x1'], t['y1'], t['x2'], t['y2']) - t['w'] / 2
            out.append((d, 'track %-12s w%.3f (%.3f,%.3f)-(%.3f,%.3f)' % (t['net'], t['w'], t['x1'], t['y1'], t['x2'], t['y2'])))
    for v in m['vias']:
        if L in vspan(v):
            d = math.hypot(v['x'] - HX, v['y'] - HY) - v['size'] / 2
            sp = vspan(v)
            out.append((d, 'via   %-12s %.2f/%.2f %s-%s (%.3f,%.3f)' % (v['net'], v['size'], v['hole'], sp[0][:3], sp[-1][:3], v['x'], v['y'])))
    for p in m['pads']:
        if is_hole(p):
            continue
        if L in (p['layers'] or SPAN):
            out.append((pad_dist(p, HX, HY), 'pad   %s-%s [%s] (%.3f,%.3f) %.2fx%.2f' % (p['ref'], p['pad'], p['net'], p['x'], p['y'], p['w'], p['h'])))
    return sorted(out)


def bodies(m, comps):
    return body_check.build(m, comps)


def report_keepout(m, comps, title, lines):
    P = bodies(m, comps)
    res = {}
    for side in ('Top', 'Bottom'):
        objs = outer_objects(m, side)
        cu = objs[0][0] if objs else 99
        bn, bt = 99, 99
        blist = []
        for ref, d in P[side].items():
            for b in d['body']:
                bn = min(bn, rect_pt(b, HX, HY))
            for b in d['bodyt']:
                bt = min(bt, rect_pt(b, HX, HY))
            dn = min([rect_pt(b, HX, HY) for b in d['body']] or [99])
            dt = min([rect_pt(b, HX, HY) for b in d['bodyt']] or [99])
            if min(dn, dt) < 2.9:
                blist.append((dn, dt, ref))
        res[side] = dict(cu=cu, body_nom=min([b[0] for b in blist] or [99]), body_max=min([b[1] for b in blist] or [99]))
        lines.append('%s -- %s side: outer copper min r %.3f, body min r %.3f nominal / %.3f max (all bodies: %.3f / %.3f)'
                     % (title, side, cu, res[side]['body_nom'], res[side]['body_max'], bn, bt))
        lines.append('  outer copper within r 2.9 (r from the hole centre to the nearest copper point; hole edge r 1.25):')
        n = 0
        for d, s in objs:
            if d < 2.9:
                n += 1
                lines.append('    r %.3f %s %s' % (d, '<2.50 ' if d < 2.5 else ('<2.60 ' if d < 2.6 else '      '), s))
        if not n:
            lines.append('    (none)')
        lines.append('  bodies within r 2.9 (nominal / maximum tolerance):')
        for dn, dt, ref in sorted(blist):
            c = {x['ref']: x for x in comps['comps']}.get(ref, {})
            lines.append('    r %.3f / %.3f %s %s %s' % (dn, dt, ref, c.get('pattern', ''), '<2.50' if min(dn, dt) < 2.5 else ''))
        if not blist:
            lines.append('    (none)')
    return res


out = []
# ---------------------------------------------------------------- K
kl = ['Hole B keepout measurement (own script checks.py, 2026-12-02). Hole B: NPTH 2.50 mm at (2.540, 20.320).',
      'Target: no outer copper and no body within r 2.50 of the centre (preferred >= 2.60), at nominal and maximum body.',
      '']
k0 = report_keepout(BASE, COMPS0, 'BEFORE (model_base.json, comps.json)', kl)
kl.append('')
k1 = report_keepout(PLACED, COMPS1, 'AFTER  (model_placed.json, comps_after.json)', kl)
open(os.path.join(HERE, 'keepout.txt'), 'w', newline='\n').write('\n'.join(kl) + '\n')
out.append('== K keepout (details in keepout.txt)')
for s in ('Top', 'Bottom'):
    out.append('  %-6s before: copper %.3f body %.3f/%.3f   after: copper %.3f body %.3f/%.3f'
               % (s, k0[s]['cu'], k0[s]['body_nom'], k0[s]['body_max'], k1[s]['cu'], k1[s]['body_nom'], k1[s]['body_max']))
    for key in ('cu', 'body_nom', 'body_max'):
        if k1[s][key] < 2.5:
            fails.append('K %s %s r %.3f < 2.50' % (s, key, k1[s][key]))
KEEP = k1

# ---------------------------------------------------------------- I
out.append('== I inner copper around hole B (from the hole edge; tracks/vias >= 0.25, pours 0.40 unchanged)')
for L in SPAN[1:5]:
    best = (99, '')
    for t in PLACED['tracks']:
        if t['layer'] == L:
            d = segd(HX, HY, t['x1'], t['y1'], t['x2'], t['y2']) - t['w'] / 2 - HR
            best = min(best, (d, 'track %s' % t['net']))
    for v in PLACED['vias']:
        if L in vspan(v):
            d = math.hypot(v['x'] - HX, v['y'] - HY) - v['size'] / 2 - HR
            best = min(best, (d, 'via %s %.2f/%.2f' % (v['net'], v['size'], v['hole'])))
    for p in PLACED['pads']:
        if not is_hole(p) and L in (p['layers'] or SPAN) and p['layers']:
            best = min(best, (pad_dist(p, HX, HY) - HR, 'pad %s-%s' % (p['ref'], p['pad'])))
    new = [t for t in PLAN['tracks'] if t['layer'] == L]
    newv = [v for v in PLAN['vias'] if L in vspan(v)]
    nd = min([segd(HX, HY, t['x1'], t['y1'], t['x2'], t['y2']) - t['w'] / 2 - HR for t in new] +
             [math.hypot(v['x'] - HX, v['y'] - HY) - v['size'] / 2 - HR for v in newv] or [99])
    out.append('  %-10s nearest copper %.3f (%s); nearest NEW copper %.3f' % (L, best[0], best[1], nd))
    if best[0] < 0.25:
        fails.append('I %s %.3f' % (L, best[0]))

# ---------------------------------------------------------------- E / T
P1 = bodies(PLACED, COMPS1)
P0 = bodies(BASE, COMPS0)
out.append('== E moved pads to board edge (U10 >= 0.50; others report), bodies to outline (U10 >= 0.25)')
for ref in MOVED:
    ps = [p for p in PLACED['pads'] if p['ref'] == ref]
    de = min(min(r[0], r[1], W - r[2], H - r[3]) for r in (pad_rect(p) for p in ps))
    side = 'Top' if {c['ref']: c for c in COMPS1['comps']}[ref]['layer'] == 'TOP' else 'Bottom'
    bn = min(min(b[0], b[1], W - b[2], H - b[3]) for b in P1[side][ref]['body'])
    bt = min(min(b[0], b[1], W - b[2], H - b[3]) for b in P1[side][ref]['bodyt'])
    out.append('  %-5s pads to edge %.3f   body to edge %.3f nominal / %.3f max' % (ref, de, bn, bt))
    if ref == 'U10' and (de < 0.5 or bn < 0.25 or bt < 0.25):
        fails.append('E U10 edge pads %.3f body %.3f/%.3f' % (de, bn, bt))
    if de < 0.3:
        fails.append('E %s pads %.3f from the edge' % (ref, de))

out.append('== T moved bodies to connector shells / tabs (X1 MP*, MH*), X4 legs and X1 body (>= 0.25 nominal)')
shell = [p for p in PLACED['pads'] if p['ref'] == 'X1' and p['pad'].startswith(('MP', 'MH'))]
for ref in MOVED:
    side = 'Top' if {c['ref']: c for c in COMPS1['comps']}[ref]['layer'] == 'TOP' else 'Bottom'
    L = 'Top Layer' if side == 'Top' else 'Bottom Layer'
    rows = []
    for p in shell:
        if L in p['layers']:
            r = pad_rect(p)
            rows.append((min(rect_rect(b, r) for b in P1[side][ref]['body']), min(rect_rect(b, r) for b in P1[side][ref]['bodyt']), 'X1-' + p['pad']))
    for other in ('X1', 'X4', 'X5'):
        if other in P1[side] and P1[side][other]['body']:
            rows.append((min(rect_rect(a, b) for a in P1[side][ref]['body'] for b in P1[side][other]['body']),
                         min(rect_rect(a, b) for a in P1[side][ref]['bodyt'] for b in P1[side][other]['bodyt']), other + ' body'))
    for dn, dt, what in sorted(rows)[:3]:
        out.append('  %-5s -> %-9s %.3f nominal / %.3f max' % (ref, what, dn, dt))
        if dn < 0.25:
            fails.append('T %s to %s %.3f' % (ref, what, dn))
    # nearest other body / pad at nominal for the moved part
    near = []
    for o, d in P1[side].items():
        if o == ref:
            continue
        for a in P1[side][ref]['body']:
            for b in d['body']:
                near.append((rect_rect(a, b), o + ' body'))
            for r, p in d['pads']:
                near.append((rect_rect(a, r), '%s-%s pad' % (o, p['pad'])))
    near.sort()
    out.append('  %-5s nearest other body/pad: %s' % (ref, ', '.join('%s %.3f' % (w, d) for d, w in near[:3])))
    if ref == 'U10' and near[0][0] < 0.25:
        fails.append('T U10 to %s %.3f' % (near[0][1], near[0][0]))

# ---------------------------------------------------------------- S
EXP = {'U2': 0.035, 'R130': 0.035, 'R133': 0.035, 'C3': 0.02, 'U1': 0.0, 'X3': 0.04}


def openings(m, L):
    return [(pad_rect(p, EXP.get(p['ref'], 0.05)), '%s-%s' % (p['ref'], p['pad'])) for p in m['pads']
            if not is_hole(p) and L in (p['layers'] or SPAN)] + \
           [((p['x'] - p['drill'] / 2, p['y'] - p['drill'] / 2, p['x'] + p['drill'] / 2, p['y'] + p['drill'] / 2), 'NPTH %.2f,%.2f' % (p['x'], p['y']))
            for p in m['pads'] if is_hole(p)]


def text_box(t):
    x0, x1, y0, y1 = board_pictures.ink_box(dict(text=t['text'], x=t['x'], y=t['y'], h=t['h'], stroke=t['stroke'], rot=int(t['rot'])))
    return (x0, y0, x1, y1)


out.append('== S silk (>= 0.254 to exposed copper and to other silk; on no body; edge)')
newtext = [s for s in SILK if s['op'] == 'move'][0]['new']
tick = [s for s in SILK if s['op'] == 'follows_part'][0]['new']
tb = text_box(dict(newtext))
items = [('X1 legend', 'box', tb), ('U10 tick', 'seg', (tick['x1'], tick['y1'], tick['x2'], tick['y2'], tick['w']))]
ops = openings(PLACED, 'Top Layer')
others = []
for s in SILK0:
    if s['layer'] != 33:
        continue
    if s['kind'] == 'track' and s['owner'] != 'U10':
        others.append(('%s silk track' % s['owner'], 'seg', (s['x1'], s['y1'], s['x2'], s['y2'], s['w'])))
    if s['kind'] == 'text' and s['shown'] and not (s['owner'] == '-' and s['text'] == 'X1'):
        others.append(('%s text' % s['owner'], 'box', text_box(s)))


def gap_item(a, r):
    kind, g = a
    if kind == 'box':
        return rect_rect(g, r)
    return seg_rect(g[0], g[1], g[2], g[3], r) - g[4] / 2


for name, kind, g in items:
    m = min((gap_item((kind, g), r), w) for r, w in ops)
    out.append('  %-9s nearest Top mask opening %.3f (%s)' % (name, m[0], m[1]))
    if m[0] < 0.254:
        fails.append('S %s to opening %s %.3f' % (name, m[1], m[0]))
    so = []
    for n2, k2, g2 in others + [it for it in items if it[0] != name]:
        if k2 == 'box':
            so.append((gap_item((kind, g), g2), n2))
        else:
            r2 = (min(g2[0], g2[2]), min(g2[1], g2[3]), max(g2[0], g2[2]), max(g2[1], g2[3]))
            so.append((gap_item((kind, g), r2) - g2[4] / 2, n2))
    so.sort()
    out.append('  %-9s nearest other silk %.3f (%s)' % (name, so[0][0], so[0][1]))
    if so[0][0] < 0.254:
        fails.append('S %s to silk %s %.3f' % (name, so[0][1], so[0][0]))
    bod = []
    for ref, d in P1['Top'].items():
        if name == 'U10 tick' and ref == 'U10':
            continue
        for b in d['bodyt']:
            bod.append((gap_item((kind, g), b), ref))
    bod.sort()
    out.append('  %-9s nearest Top body (max tolerance) %.3f (%s)%s' % (name, bod[0][0], bod[0][1], '' if bod[0][0] > 0 else '  ON A BODY'))
    if kind == 'box':
        de = min(g[0], g[1], W - g[2], H - g[3])
    else:
        de = min(min(g[0], g[2]), min(g[1], g[3]), W - max(g[0], g[2]), H - max(g[1], g[3])) - g[4] / 2
    out.append('  %-9s to board edge %.3f' % (name, de))
    if de < 0.254:
        fails.append('S %s edge %.3f' % (name, de))
out.append('  X1 legend ink box x %.3f..%.3f y %.3f..%.3f (old spot x 2.175..3.392 y 17.275..18.225)' % (tb[0], tb[2], tb[1], tb[3]))
# Bottom: new Bottom openings vs Bottom silk
bops = [(pad_rect(p, 0.05), '%s-%s' % (p['ref'], p['pad'])) for p in PLACED['pads'] if p['ref'] in ('C168', 'C161')]
bs = []
for s in SILK0:
    if s['layer'] == 34 and s['kind'] == 'track':
        bs.append(min(seg_rect(s['x1'], s['y1'], s['x2'], s['y2'], r) - s['w'] / 2 for r, _ in bops))
    if s['layer'] == 34 and s['kind'] == 'arc':
        bs.append(min(rect_pt(r, s['x'], s['y']) - s['r'] - s['w'] / 2 for r, _ in bops))
    if s['layer'] == 34 and s['kind'] == 'text' and s['shown']:
        bs.append(min(rect_rect(text_box(s), r) for r, _ in bops))
out.append('  Bottom: C168/C161 mask openings to nearest Bottom silk %.3f' % min(bs))
if min(bs) < 0.254:
    fails.append('S bottom silk %.3f' % min(bs))
# moved parts' own silk / hidden texts
own = [s for s in SILK0 if s['owner'] in MOVED and (s['kind'] != 'text' or s['shown'])]
out.append('  printing silk owned by the moved parts: %s' % (', '.join('%s %s' % (s['owner'], s['kind']) for s in own) or 'none'))

# ---------------------------------------------------------------- V
out.append('== V via types, laser via-in-pad precedent, widths')


def vtype(v):
    sp = vspan(v)
    return (v['size'], v['hole'], sp[0], sp[-1])


base_types = collections.Counter(vtype(v) for v in BASE['vias'])
for v in PLAN['vias']:
    if vtype(v) not in base_types:
        fails.append('V new via type %s' % (vtype(v),))
smd = [p for p in BASE['pads'] if not p.get('drill')]


def in_pad(v, pads, L):
    return [p for p in pads if L in (p['layers'] or []) and rect_pt(pad_rect(p), v['x'], v['y']) == 0]


prec = collections.Counter()
for v in BASE['vias']:
    for L in ('Top Layer', 'Bottom Layer'):
        if L in vspan(v) and in_pad(v, smd, L):
            prec[vtype(v)] += 1
psmd = [p for p in PLACED['pads'] if not p.get('drill')]
for v in PLAN['vias']:
    for L in ('Top Layer', 'Bottom Layer'):
        if L in vspan(v):
            hit = in_pad(v, psmd, L)
            if hit:
                t = vtype(v)
                ok = prec[t] > 0 and t[2:] != ('Top Layer', 'Bottom Layer')
                out.append('  in-pad %-10s %.2f/%.2f %s-%s in %s: base has %d of this type in pads -> %s'
                           % (v['net'], t[0], t[1], t[2][:3], t[3][:3], ','.join('%s-%s' % (p['ref'], p['pad']) for p in hit), prec[t], 'OK' if ok else 'FAIL'))
                if not ok:
                    fails.append('V in-pad %s' % (t,))
out.append('  all %d new vias are existing types: %s' % (len(PLAN['vias']), 'yes' if all(vtype(v) in base_types for v in PLAN['vias']) else 'NO'))
RULE = {'VU': 0.2, 'USB5V0': 0.2, 'VBATT': 0.2, 'VCC1V0': 0.15, 'VCC1V8': 0.15, 'VCC3V3': 0.15, 'VCCADC': 0.15}
widths = collections.defaultdict(set)
for t in BASE['tracks']:
    widths[t['net']].add(round(t['w'], 4))
for t in PLAN['tracks']:
    mn = RULE.get(t['net'], 0.15 if t['net'].startswith('FT-') else 0.0762)
    used = round(t['w'], 4) in widths[t['net']]
    if t['w'] < mn - 1e-6:
        fails.append('V width %s %.3f < %.3f' % (t['net'], t['w'], mn))
    if not used:
        out.append('  width note: %s %.4f not used by this net before (uses %s)' % (t['net'], t['w'], sorted(widths[t['net']])))
out.append('  widths: every new track >= its net rule minimum: %s' % ('yes' if not [f for f in fails if f.startswith('V width')] else 'NO'))


def kinds(vs):
    c = collections.Counter()
    for v in vs:
        sp = vspan(v)
        c['through' if len(sp) == 6 else ('buried' if sp == ['L3-SIG', 'L4-SIG'] else 'laser')] += 1
    return c


ca, cr = kinds(PLAN['vias']), kinds(PLAN['remove_vias'])
out.append('  vias added %s removed %s -> through %+d laser %+d buried %+d; tracks +%d -%d'
           % (dict(ca), dict(cr), ca['through'] - cr['through'], ca['laser'] - cr['laser'], ca['buried'] - cr['buried'],
              len(PLAN['tracks']), len(PLAN['remove'])))

# ---------------------------------------------------------------- F
out.append('== F feedback nodes vs switch nodes (min edge gap per layer; PWR_SW*)')


def net_geom(m, net):
    g = collections.defaultdict(list)
    for t in m['tracks']:
        if t['net'] == net:
            g[t['layer']].append(('seg', (t['x1'], t['y1'], t['x2'], t['y2']), t['w'] / 2))
    for v in m['vias']:
        if v['net'] == net:
            for L in vspan(v):
                g[L].append(('seg', (v['x'], v['y'], v['x'], v['y']), v['size'] / 2))
    for p in m['pads']:
        if p['net'] == net:
            for L in (p['layers'] or SPAN):
                g[L].append(('rect', pad_rect(p), 0))
    return g


def gg(a, b):
    (ka, ga, ra), (kb, gb, rb) = a, b
    if ka == 'seg' and kb == 'seg':
        return seg_seg(ga, gb) - ra - rb
    if ka == 'rect' and kb == 'rect':
        return rect_rect(ga, gb)
    if ka == 'rect':
        ga, gb, ra, rb = gb, ga, rb, ra
    return seg_rect(ga[0], ga[1], ga[2], ga[3], gb) - ra


sw = [n for n in {p['net'] for p in PLACED['pads']} if n.startswith('PWR_SW')]
for fb in ('PWR_FB3', 'PWR_FB1'):
    for title, m in (('before', BASE), ('after', PLACED)):
        g = net_geom(m, fb)
        row = []
        for L in SPAN:
            best = (99, '')
            for s in sw:
                h = net_geom(m, s)
                for a in g.get(L, []):
                    for b in h.get(L, []):
                        best = min(best, (gg(a, b), s))
            if best[0] < 99:
                row.append('%s %.2f %s' % (L.split('-')[0][:3], best[0], best[1]))
        out.append('  %-8s %-6s same-layer nearest switch copper: %s' % (fb, title, '; '.join(row) or 'none on shared layers'))


def length(m, net):
    return sum(math.hypot(t['x2'] - t['x1'], t['y2'] - t['y1']) for t in m['tracks'] if t['net'] == net)


for n in ('PWR_FB3', 'PWR_FB1', 'PWR_CLPROG', 'VU', 'EE-CS', 'EE-CLK', 'EE-DATA', 'EE-DATA-DO'):
    vb = sum(1 for v in BASE['vias'] if v['net'] == n)
    va = sum(1 for v in PLACED['vias'] if v['net'] == n)
    out.append('  %-11s track length %.2f -> %.2f mm, vias %d -> %d' % (n, length(BASE, n), length(PLACED, n), vb, va))

# FB3 on L4: what runs on L3 directly above, and the L5 plane below
fb3_l4 = [t for t in PLAN['tracks'] if t['net'] == 'PWR_FB3' and t['layer'] == 'L4-SIG']
cross = collections.Counter()
for t in PLACED['tracks']:
    if t['layer'] == 'L3-SIG':
        for f in fb3_l4:
            if seg_seg((t['x1'], t['y1'], t['x2'], t['y2']), (f['x1'], f['y1'], f['x2'], f['y2'])) < 0.2:
                cross[t['net']] += 1
out.append('  FB3 L4 section: L3 nets within 0.2 mm above it: %s (none switching)' % dict(cross))
if any(n.startswith('PWR_SW') for n in cross):
    fails.append('F FB3 under a switch node on L3')

print('\n'.join(out))
print('OWN CHECKS: %d failures%s' % (len(fails), (': ' + '; '.join(fails)) if fails else ''))
print('PASS' if not fails else 'FAIL')
sys.exit(1 if fails else 0)
