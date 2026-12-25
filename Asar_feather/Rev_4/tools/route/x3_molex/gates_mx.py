"""Own gates of the Molex X3 plan (Asar Feather Rev 3). Read-only; exit 1 on any FAIL. Run by harness.py.

    python -B gates_mx.py PLANDIR                                  (PLANDIR/model_placed.json, comps_after.json)
    python -B gates_mx.py PLANDIR SAVED_MODEL.json SAVED_COMPS.json (post-apply: the saved board's extracts instead)

  K  holes A-D: no outer copper and no body within r 2.50 (Level 1). X3's own pads and body at C and D are the owner's
     accepted exception (the Molex is 13.1 mm wide; 2026-12-16): they must keep >= 2.00 and the largest screw head /
     washer that still clears them by 0.20 is printed. Everything else stays strict.
  O  Molex pattern prohibition areas: no Bottom track, via land or other part's pad closer than 0.05 mm.
  B  X3 body (nominal) to every other Bottom 3D body >= 0.254 (the board's ComponentClearance) and to foreign pads >= 0.10;
     the moved parts' bodies to every other same-side body >= 0.254 unless that pair was closer on the base board.
  E  edge: new via lands >= 0.40, new tracks >= 0.30, X3 pads >= 0.30 from the routed outline.
  A  SD objects >= 0.30 mm from ANALOG-IO0/1 copper on a shared layer when either is new or moved; no new SD-ANALOG
     broadside run > 0.5 mm on L3/L4.
  P  every through via's land >= 0.0762 from all SMD pad copper (no-plug rule).
  T  X3 GND pads: each of G1-G4, 6 and B has its own path to the L2 plane: a through via or laser stack within 2.0 mm of
     the pad copper, joined on the Bottom by a track >= 0.15 wide (or an in-pad laser).
  C  decoupling: every moved capacitor has an in-pad laser or a track <= 1.0 mm to a via on each pad.
  D  dangling ends and dead vias of every net the plan touches: placed vs base (no new one).
  S  U1-ball-to-card-pad copper path per SD net before/after (fail above 60 mm); total copper of other touched nets.
  N  no change on SDRAM_DATA/ADDR/CTRL, SDRAM-CLK, USB or XADC nets beyond those listed (report; > 1 mm change is listed).
  L  laser vias -> mark_microvias --expect N.
"""
import collections
import heapq
import json
import math
import os
import sys

sys.dont_write_bytecode = True
HERE = os.path.dirname(os.path.abspath(__file__))
TOOLS = os.path.normpath(os.path.join(HERE, '..', '..'))
sys.path.insert(0, TOOLS)
import body_check  # noqa: E402
import route_conn as C  # noqa: E402

STACK = ['Top Layer', 'L2-GND', 'L3-SIG', 'L4-SIG', 'L5-VCC3V3', 'Bottom Layer']
OUTER = ('Top Layer', 'Bottom Layer')
HOLES = {'A': (2.54, 2.54), 'B': (2.54, 20.32), 'C': (48.26, 2.54), 'D': (48.26, 20.32)}
KEEP = 2.50
W, H, CR = 50.8, 22.86, 2.54
SD = ('SD-DAT0', 'SD-DAT1', 'SD-DAT2', 'SD-DAT3', 'SD-CMD', 'SD-CLK')
SD_PAD = {'SD-DAT2': '1', 'SD-DAT3': '2', 'SD-CMD': '3', 'SD-CLK': '5', 'SD-DAT0': '7', 'SD-DAT1': '8'}
ANALOG = ('ANALOG-IO0', 'ANALOG-IO1')
LASER = [(0.30, 0.15), (0.25, 0.10)]
LASER_PAIRS = {('Top Layer', 'L2-GND'), ('L2-GND', 'L3-SIG'), ('L4-SIG', 'L5-VCC3V3'), ('L5-VCC3V3', 'Bottom Layer')}
FAIL = []


def fail(msg):
    FAIL.append(msg)
    print('  FAIL ' + msg)


def span(v):
    return v['span'] if 'span' in v else STACK[STACK.index(v['from']):STACK.index(v['to']) + 1]


def k(o):
    return json.dumps(o, sort_keys=True)


PD = os.path.abspath(sys.argv[1])


def load(n):
    return json.load(open(n if os.path.isabs(n) else os.path.join(PD, n)))


base = load(os.path.join(HERE, 'model_base.json'))
comps_base = load(os.path.join(HERE, 'comps_base.json'))
MP, plan, des, ko = load('model_parts.json'), load('plan.json'), load('design.json'), load('keepouts.json')
P = load(os.path.abspath(sys.argv[2])) if len(sys.argv) > 2 else load('model_placed.json')
comps_after = load(os.path.abspath(sys.argv[3])) if len(sys.argv) > 3 else load('comps_after.json')
moved = set(des['moves']) | {'X3'}
TOUCHED = {o['net'] for kk in ('remove', 'remove_vias', 'tracks', 'vias') for o in plan[kk]}


def tkey(t):
    """rounded, direction-free track key (compare_saved's rounding, so a saved-board extract matches the plan)"""
    a, b = (round(t['x1'], 3), round(t['y1'], 3)), (round(t['x2'], 3), round(t['y2'], 3))
    return (t['net'], t['layer'], round(t['w'], 3)) + tuple(sorted([a, b]))


new_t = {tkey(t) for t in plan['tracks']}
new_vkeys = {(v['net'], round(v['x'], 3), round(v['y'], 3), tuple(span(v))) for v in plan['vias']}


def is_new_t(t):
    return tkey(t) in new_t


def is_new_v(v):
    return (v['net'], round(v['x'], 3), round(v['y'], 3), tuple(v['span'])) in new_vkeys


def pad_layers(p):
    return p['layers'] or (STACK if p['drill'] > 0 else [])


def edge_dist(x, y):
    """distance from a point inside the outline to the routed edge (rounded rectangle, corner radius CR)"""
    cx = min(max(x, CR), W - CR)
    cy = min(max(y, CR), H - CR)
    if (x < CR or x > W - CR) and (y < CR or y > H - CR):
        return CR - math.hypot(x - cx, y - cy)
    return min(x, y, W - x, H - y)


def seg_box(s, b):
    """distance from a segment to an axis box (0 if they touch)"""
    lx, ly, hx, hy = b
    if lx <= s[0] <= hx and ly <= s[1] <= hy or lx <= s[2] <= hx and ly <= s[3] <= hy:
        return 0.0
    edges = [(lx, ly, hx, ly), (hx, ly, hx, hy), (hx, hy, lx, hy), (lx, hy, lx, ly)]
    return min(C.seg_seg(s, e) for e in edges)


def pt_box(x, y, b):
    return math.hypot(max(b[0] - x, 0, x - b[2]), max(b[1] - y, 0, y - b[3]))


def box_box(a, b):
    dx = max(a[0] - b[2], b[0] - a[2], 0)
    dy = max(a[1] - b[3], b[1] - a[3], 0)
    return math.hypot(dx, dy)


def obj_gap(a, b):
    """copper gap between two objects ('t', track) / ('v', via) / ('p', pad) on a shared layer"""
    ka, A = a
    kb, B = b
    if (ka == 'p' and kb != 'p') or (ka == 'v' and kb == 't'):
        return obj_gap(b, a)
    if ka == 't':
        s = (A['x1'], A['y1'], A['x2'], A['y2'])
        if kb == 't':
            return C.seg_seg(s, (B['x1'], B['y1'], B['x2'], B['y2'])) - A['w'] / 2 - B['w'] / 2
        if kb == 'v':
            return C.seg_dist(*s, B['x'], B['y']) - A['w'] / 2 - B['size'] / 2
        return C.pad_seg(B, s) - A['w'] / 2
    if ka == 'v':
        if kb == 'v':
            return math.hypot(A['x'] - B['x'], A['y'] - B['y']) - A['size'] / 2 - B['size'] / 2
        return C.pad_point(B, A['x'], A['y']) - A['size'] / 2
    pa = (A['x'] - A['w'] / 2, A['y'] - A['h'] / 2, A['x'] + A['w'] / 2, A['y'] + A['h'] / 2)
    pb = (B['x'] - B['w'] / 2, B['y'] - B['h'] / 2, B['x'] + B['w'] / 2, B['y'] + B['h'] / 2)
    return box_box(pa, pb)


def objs(M, layer, nets=None):
    for p in M['pads']:
        if layer in pad_layers(p) and (nets is None or p['net'] in nets):
            yield 'p', p
    for t in M['tracks']:
        if t['layer'] == layer and (nets is None or t['net'] in nets):
            yield 't', t
    for v in M['vias']:
        if layer in v['span'] and (nets is None or v['net'] in nets):
            yield 'v', v


def is_new(kind, o):
    if kind == 't':
        return is_new_t(o)
    if kind == 'v':
        return is_new_v(o)
    return o['ref'] in moved


def name(kind, o):
    if kind == 'p':
        return '%s-%s (%s)' % (o['ref'], o['pad'], o['net'])
    if kind == 'v':
        return 'via %s (%.3f,%.3f) %s-%s %.2f' % (o['net'], o['x'], o['y'], o['span'][0][:3], o['span'][-1][:3], o['size'])
    return 'track %s %s (%.3f,%.3f)-(%.3f,%.3f)' % (o['net'], o['layer'][:6], o['x1'], o['y1'], o['x2'], o['y2'])


def hole_dist(kind, o, hx, hy):
    if kind == 'p':
        return C.pad_point(o, hx, hy)
    if kind == 'v':
        return math.hypot(o['x'] - hx, o['y'] - hy) - o['size'] / 2
    return C.seg_dist(o['x1'], o['y1'], o['x2'], o['y2'], hx, hy) - o['w'] / 2


# ===================================================================================================== K Level 1
x3min = {}
print('== K  Level 1 keep-out r %.2f at holes A-D, outer copper and bodies' % KEEP)
for M, D, tag in ((base, comps_base, 'base'), (P, comps_after, 'placed')):
    bodies = body_check.build(M, D)
    for hn, (hx, hy) in HOLES.items():
        for layer in OUTER:
            near = []
            for kind, o in objs(M, layer):
                if kind == 'p' and o['drill'] > 0 and math.hypot(o['x'] - hx, o['y'] - hy) < 0.01:
                    continue                            # the hole itself
                d = hole_dist(kind, o, hx, hy)
                if d < 3.0:
                    near.append((d, kind, o))
            near.sort(key=lambda r: r[0])
            side = 'Top' if layer == 'Top Layer' else 'Bottom'
            bmin = []
            for ref, b in bodies[side].items():
                for bx in b['body'] + b['bodyt']:
                    bmin.append((pt_box(hx, hy, bx), ref))
            bmin.sort()
            cu = near[0] if near else None
            print('  %-6s hole %s %-6s copper min %s; body min %s' % (
                tag, hn, side, '%.3f %s' % (cu[0], name(cu[1], cu[2])) if cu else '-',
                '%.3f %s' % bmin[0] if bmin else '-'))
            for d, kind, o in near:
                if d < KEEP and kind == 'p' and o['ref'] == 'X3' and hn in 'CD' and side == 'Bottom':
                    if tag == 'placed':
                        x3min[hn] = min(x3min.get(hn, 9), d)
                        if d < 2.00:
                            fail('X3-%s %.3f from hole %s' % (o['pad'], d, hn))
                elif d < KEEP:
                    (fail if tag == 'placed' else print)(           # strict: ANY outer copper inside r 2.50 fails
                        '  %s hole %s %s: %s at %.3f < %.2f%s' % (tag, hn, side, name(kind, o), d, KEEP,
                                                                  '' if is_new(kind, o) else ' (not changed here)'))
            for d, ref in bmin:
                if ref == 'X3' and hn in 'CD' and side == 'Bottom':
                    if tag == 'placed':
                        x3min[hn] = min(x3min.get(hn, 9), d)
                elif d < KEEP and tag == 'placed':
                    fail('placed hole %s %s: body %s at %.3f' % (hn, side, ref, d))
for hn, d in sorted(x3min.items()):
    print('  X3 (pads and maximum body) to the centre of hole %s: %.3f -> Bottom hardware up to %.1f mm diameter (0.20 clear)' % (
        hn, d, math.floor((2 * (d - 0.20)) * 10) / 10))
x3p = {p['pad']: p for p in P['pads'] if p['ref'] == 'X3'}

# ===================================================================================================== O keep-outs
print('== O  Molex pattern prohibition areas (Bottom)')
for b in ko['areas']:
    mind, who = 99, None
    for kind, o in objs(P, 'Bottom Layer'):
        if kind == 'p' and o['ref'] == 'X3':
            continue
        if kind == 't':
            d = seg_box((o['x1'], o['y1'], o['x2'], o['y2']), b) - o['w'] / 2
        elif kind == 'v':
            d = pt_box(o['x'], o['y'], b) - o['size'] / 2
        else:
            d = box_box((o['x'] - o['w'] / 2, o['y'] - o['h'] / 2, o['x'] + o['w'] / 2, o['y'] + o['h'] / 2), b)
        if d < mind:
            mind, who = d, name(kind, o)
        if d < 0.05 - 1e-6:
            fail('no-copper area %s: %.3f to %s' % (b, d, name(kind, o)))
    print('  %s nearest Bottom copper %.3f: %s' % (b, mind, who))

# ===================================================================================================== B bodies
print('== B  bodies')
BB, PB = body_check.build(base, comps_base), body_check.build(P, comps_after)


def bgap(A, B):
    return min([body_check.gap(x, y) for x in A['body'] for y in B['body']] or [99])


for s in ('Top', 'Bottom'):
    for a in sorted(PB[s]):
        if a not in moved or not PB[s][a]['body']:
            continue
        near = []
        for b in PB[s]:
            if b == a or (b in moved and b < a) or not PB[s][b]['body']:
                continue
            g = bgap(PB[s][a], PB[s][b])
            g0 = bgap(BB[s][a], BB[s][b]) if a in BB[s] and b in BB[s] else 99
            near.append((g, b))
            lim = 0.05 if b.startswith('X2') else 0.254
            if g < lim - 1e-6 and not (a != 'X3' and b != 'X3' and g0 <= g + 1e-6):
                fail('body %s to body %s: %.3f < %.3f (base %.3f)' % (a, b, g, lim, g0))
        near.sort()
        print('  %-5s %-6s nearest bodies: %s' % (a, s, ', '.join('%s %.3f' % (b, g) for g, b in near[:4])))
for b, q in sorted(PB['Bottom'].items()):
    if b == 'X3':
        continue
    for pb, p in q['pads']:
        g = body_check.gap(PB['Bottom']['X3']['body'][0], pb)
        if g < 0.10:
            fail('X3 body to pad %s-%s: %.3f < 0.10' % (b, p['pad'], g))
        gm = body_check.gap(PB['Bottom']['X3']['bodyt'][0], pb)
        if gm < 0.10:
            print('  X3 maximum body to pad %s-%s: %.3f' % (b, p['pad'], gm))

w9 = tuple(ko['note9'])
for b, q in sorted(PB['Bottom'].items()):
    if b == 'X3':
        continue
    for pb, p in q['pads']:
        gw = body_check.gap(tuple(ko['body_worst']), pb)
        if gw < 0.10:
            print('  X3 worst-case body (all tolerance on one side) to pad %s-%s: %.3f (report)' % (b, p['pad'], gw))
        if body_check.gap(w9, pb) <= 0:
            fail('pad %s-%s in the reversed-card area (Molex note 9) %s' % (b, p['pad'], w9))
    for bx in q['body']:
        if body_check.gap(w9, bx) <= 0:
            fail('body %s in the reversed-card area (Molex note 9) %s' % (b, w9))
print('  reversed-card area (Molex note 9) %s: checked against every Bottom pad and body' % (w9,))

# ===================================================================================================== E edge
print('== E  edge: new via lands >= 0.40, new tracks >= 0.30 from the routed outline')
nv_found = sum(1 for v in P['vias'] if is_new_v(v))
nt_found = sum(1 for t in P['tracks'] if is_new_t(t))
print('  plan copper found in the judged model: %d of %d vias, %d of %d tracks' % (nv_found, len(plan['vias']), nt_found,
                                                                                  len(plan['tracks'])))
if nv_found < len(plan['vias']) or nt_found < len(plan['tracks']):
    fail('the judged model lacks plan copper (%d/%d vias, %d/%d tracks)' % (nv_found, len(plan['vias']), nt_found,
                                                                          len(plan['tracks'])))
vmin = min(((edge_dist(v['x'], v['y']) - v['size'] / 2, v) for v in P['vias'] if is_new_v(v)), key=lambda r: r[0],
           default=(99.0, None))
tmin = min(((min(edge_dist(t['x1'], t['y1']), edge_dist(t['x2'], t['y2'])) - t['w'] / 2, k(t)) for t in P['tracks']
            if is_new_t(t)), default=(99.0, None))
print('  new via land min %.3f mm (%s); new track min %.3f mm' % (vmin[0], name('v', vmin[1]) if vmin[1] else '-', tmin[0]))
for v in P['vias']:
    if is_new_v(v) and edge_dist(v['x'], v['y']) - v['size'] / 2 < 0.40:
        fail('via land %.3f from the edge: %s' % (edge_dist(v['x'], v['y']) - v['size'] / 2, name('v', v)))
for n, p in x3p.items():
    e = min(p['x'] - p['w'] / 2, p['y'] - p['h'] / 2, W - p['x'] - p['w'] / 2, H - p['y'] - p['h'] / 2)
    if e < 0.30 - 1e-6:
        fail('X3-%s pad %.3f from the edge' % (n, e))
if tmin[0] < 0.30:
    fail('new track %.3f from the edge' % tmin[0])

# ===================================================================================================== A analog
print('== A  SD vs ANALOG-IO0/1: same-layer spacing >= 0.30 (new pairs), L3/L4 broadside <= 0.5 mm (new pairs)')


def spacing(M, label):
    worst_new, old = None, []
    for layer in STACK:
        sd = list(objs(M, layer, SD))
        an = list(objs(M, layer, ANALOG))
        for a in sd:
            for b in an:
                d = obj_gap(a, b)
                if d < 0.30:
                    nw = is_new(*a) or is_new(*b)
                    rec = (round(d, 3), layer, name(*a), name(*b))
                    if nw and label == 'placed':
                        fail('SD-ANALOG %.3f < 0.30 on %s: %s / %s' % rec)
                    else:
                        old.append(rec)
                if is_new(*a) or is_new(*b):
                    if worst_new is None or d < worst_new[0]:
                        worst_new = (round(d, 3), layer, name(*a), name(*b))
    return worst_new, old


wn, old = spacing(P, 'placed')
print('  placed: closest pair with new/moved copper: %s' % (wn,))
_, oldb = spacing(base, 'base')
print('  base:   %d SD-ANALOG pairs < 0.30 on a shared layer; placed (old copper only): %d' % (len(oldb), len(old)))
for r in sorted(old)[:12]:
    print('    old pair %.3f %s %s / %s' % r)


def broadside(M):
    out = []
    for la, lb in (('L3-SIG', 'L4-SIG'), ('L4-SIG', 'L3-SIG')):
        for s in M['tracks']:
            if s['layer'] != la or s['net'] not in SD:
                continue
            for a in M['tracks']:
                if a['layer'] != lb or a['net'] not in ANALOG:
                    continue
                ux, uy = s['x2'] - s['x1'], s['y2'] - s['y1']
                L = math.hypot(ux, uy)
                vx, vy = a['x2'] - a['x1'], a['y2'] - a['y1']
                La = math.hypot(vx, vy)
                if L < 1e-6 or La < 1e-6:
                    continue
                ux, uy = ux / L, uy / L
                cosang = abs(ux * vx / La + uy * vy / La)
                if cosang < math.cos(math.radians(20)):
                    continue
                # project the analog segment's ends on the SD segment's line
                t1 = (a['x1'] - s['x1']) * ux + (a['y1'] - s['y1']) * uy
                t2 = (a['x2'] - s['x1']) * ux + (a['y2'] - s['y1']) * uy
                lo, hi = max(0.0, min(t1, t2)), min(L, max(t1, t2))
                if hi <= lo:
                    continue
                # lateral offset at the overlap ends
                def lat(t):
                    px, py = s['x1'] + ux * t, s['y1'] + uy * t
                    return C.seg_dist(a['x1'], a['y1'], a['x2'], a['y2'], px, py)
                n = max(2, int((hi - lo) / 0.02) + 1)
                run = 0.0
                for i in range(n - 1):
                    t0, t1_ = lo + (hi - lo) * i / (n - 1), lo + (hi - lo) * (i + 1) / (n - 1)
                    if lat((t0 + t1_) / 2) < 0.30:
                        run += t1_ - t0
                if run > 0.05:
                    out.append((round(run, 3), name('t', s), name('t', a), is_new_t(s) or is_new_t(a)))
    return out


bs = broadside(P)
bsb = broadside(base)
new_bs = [b for b in bs if b[3]]
print('  broadside runs > 0.05 mm: base %d (longest %s), placed %d, with new copper %d (longest %s)' % (
    len(bsb), max(bsb)[0] if bsb else 0, len(bs), len(new_bs), max(new_bs)[0] if new_bs else 0))
for r in sorted(bsb, reverse=True)[:6]:
    print('    base run %.3f mm: %s over %s' % r[:3])
for r in new_bs:
    if r[0] > 0.5:
        fail('new SD/ANALOG broadside %.3f mm: %s over %s' % r[:3])
    else:
        print('    new run %.3f mm (<= 0.5): %s over %s' % r[:3])

# ===================================================================================================== P via in pad
print('== P  through vias vs SMD pads (land gap >= 0.0762, any net), every through via of the placed board')
smd = [p for p in P['pads'] if p['drill'] == 0 and set(pad_layers(p)) & set(OUTER)]
worst = None
nbad = 0
for v in P['vias']:
    if v['span'][0] != 'Top Layer' or v['span'][-1] != 'Bottom Layer':
        continue
    for p in smd:
        if abs(p['x'] - v['x']) > 3 or abs(p['y'] - v['y']) > 3:
            continue
        d = C.pad_point(p, v['x'], v['y']) - v['size'] / 2
        if is_new_v(v) and (worst is None or d < worst[0]):
            worst = (round(d, 3), name('v', v), '%s-%s' % (p['ref'], p['pad']))
        if d < 0.0762:
            nbad += 1
            (fail if is_new_v(v) or p['ref'] in moved else print)('  through via land %.3f from %s-%s: %s' % (
                d, p['ref'], p['pad'], name('v', v)))
print('  new through vias: closest SMD pad %s; pairs below 0.0762: %d' % (worst, nbad))

# ===================================================================================================== T ground ties
print('== T  X3 ground pads to the L2 plane, C  moved capacitors')


def ties(p):
    """vias of the pad's net reached from the pad on its own outer layer: (distance via edge-to-pad, track width, via)"""
    lay = [l for l in pad_layers(p) if l in OUTER][0]
    out = []
    ts = [t for t in P['tracks'] if t['net'] == p['net'] and t['layer'] == lay and
          C.pad_seg(p, (t['x1'], t['y1'], t['x2'], t['y2'])) <= t['w'] / 2]
    for v in P['vias']:
        if v['net'] != p['net'] or lay not in v['span']:
            continue
        g = C.pad_point(p, v['x'], v['y'])
        if g <= 1e-6:
            out.append((0.0, 9.0, v))
            continue
        for t in ts:
            if C.seg_dist(t['x1'], t['y1'], t['x2'], t['y2'], v['x'], v['y']) <= t['w'] / 2 + v['size'] / 2:
                out.append((g, t['w'], v))
                break
    return sorted(out, key=lambda r: r[0])


def reaches(v, layer):
    """does this via, or the stack it stands on, touch the given layer"""
    on, grew, seen = set(v['span']), True, [v]
    while grew:
        grew = False
        for o in P['vias']:
            if o in seen or o['net'] != v['net']:
                continue
            if any(math.hypot(o['x'] - s['x'], o['y'] - s['y']) <= (o['size'] + s['size']) / 2 and
                   set(o['span']) & set(s['span']) for s in seen):
                seen.append(o)
                on |= set(o['span'])
                grew = True
    return layer in on


for n in ('6', 'G1', 'G2', 'G3', 'G4', 'B'):
    tv = ties(x3p[n])
    good = [r for r in tv if reaches(r[2], 'L2-GND') and r[0] <= 2.0 and r[1] >= 0.15]
    print('  X3-%-2s %d via ties; best %s' % (n, len(good), '%.3f mm, track %.3f, via (%.3f, %.3f) %s-%s' % (
        good[0][0], good[0][1], good[0][2]['x'], good[0][2]['y'], good[0][2]['span'][0][:3], good[0][2]['span'][-1][:3])
        if good else tv[:2]))
    if not good:
        fail('X3-%s has no short path to the L2 ground plane' % n)
good4 = [r for r in ties(x3p['4']) if 'L5-VCC3V3' in r[2]['span'] and r[0] <= 1.0]
print('  X3-4  %d VCC3V3 via ties' % len(good4))
if not good4:
    fail('X3-4 has no short path to the L5 VCC3V3 plane')
for ref in sorted(moved - {'X3'}):
    if not ref.startswith('C'):
        continue
    for p in [p for p in P['pads'] if p['ref'] == ref]:
        tv = ties(p)
        print('  %s-%s %-7s (%.3f, %.3f): %s' % (ref, p['pad'], p['net'], p['x'], p['y'], '%.3f mm to via (%.3f, %.3f)' % (
            tv[0][0], tv[0][2]['x'], tv[0][2]['y']) if tv else 'no via'))
        if not tv or tv[0][0] > 1.0:
            fail('%s-%s has no via within 1.0 mm of the pad' % (ref, p['pad']))

# ===================================================================================================== D dangling
print('== D  dangling track ends of the touched nets')


def dangling(M, nets):
    out = set()
    by = collections.defaultdict(lambda: ([], [], []))
    for p in M['pads']:
        if p['net'] in nets:
            by[p['net']][0].append(p)
    for t in M['tracks']:
        if t['net'] in nets:
            by[t['net']][1].append(t)
    for v in M['vias']:
        if v['net'] in nets:
            by[v['net']][2].append(v)
    for net, (ps, ts, vs) in by.items():
        for t in ts:
            for x, y in ((t['x1'], t['y1']), (t['x2'], t['y2'])):
                r = t['w'] / 2
                ok = any(t['layer'] in pad_layers(p) and C.pad_point(p, x, y) <= r + 1e-3 for p in ps) or \
                    any(t['layer'] in v['span'] and math.hypot(v['x'] - x, v['y'] - y) <= r + v['size'] / 2 + 1e-3
                        for v in vs) or \
                    any(o is not t and o['layer'] == t['layer'] and
                        C.seg_dist(o['x1'], o['y1'], o['x2'], o['y2'], x, y) <= r + o['w'] / 2 + 1e-3 for o in ts)
                if not ok:
                    out.add((net, t['layer'], round(x, 3), round(y, 3)))
    return out


NETS = TOUCHED | {p['net'] for p in P['pads'] if p['ref'] in moved and p['net']}
db, dp = dangling(base, NETS), dangling(P, NETS)
# base: the old X3 pads were where the cut SD tracks ended; compare as sets
newd = dp - db
print('  base %d free ends, placed %d, new %d' % (len(db), len(dp), len(newd)))
for d in sorted(newd):
    fail('new dangling end %s %s (%.3f, %.3f)' % d)



def dead_vias(M, nets):
    out = set()
    plane = {'GND': 'L2-GND', 'VCC3V3': 'L5-VCC3V3'}
    for net in nets:
        vs = [v for v in M['vias'] if v['net'] == net]
        ts = [t for t in M['tracks'] if t['net'] == net]
        ps = [p for p in M['pads'] if p['net'] == net]
        for v in vs:
            on = set()
            if plane.get(net) in v['span']:
                on.add(plane[net])
            for t in ts:
                if t['layer'] in v['span'] and C.seg_dist(t['x1'], t['y1'], t['x2'], t['y2'], v['x'], v['y']) <= \
                        (t['w'] + v['size']) / 2 + 1e-3:
                    on.add(t['layer'])
            for p in ps:
                if set(pad_layers(p)) & set(v['span']) and C.pad_point(p, v['x'], v['y']) <= v['size'] / 2 + 1e-3:
                    on |= set(pad_layers(p)) & set(v['span'])
            for o in vs:
                if o is not v and math.hypot(o['x'] - v['x'], o['y'] - v['y']) <= (o['size'] + v['size']) / 2 + 1e-3:
                    on |= set(o['span']) & set(v['span'])
            if len(on) < 2:
                out.add((net, round(v['x'], 3), round(v['y'], 3), v['span'][0], v['span'][-1]))
    return out


nd = dead_vias(P, NETS) - dead_vias(base, NETS)
for d in sorted(nd):
    fail('new dead via (joins fewer than two layers): %s (%.3f, %.3f) %s-%s' % d)

# ===================================================================================================== S SI
print('== S  U1 ball to card pad, copper path per SD net (shortest path through the net copper)')


def path_len(M, net, src, dst):
    """Dijkstra over the net's copper: nodes = track ends, via centres, pad centres; tracks split where another
    object touches them; returns (length mm, vias crossed, layers used)"""
    ps = [p for p in M['pads'] if p['net'] == net]
    ts = [t for t in M['tracks'] if t['net'] == net]
    vs = [v for v in M['vias'] if v['net'] == net]
    nodes = []

    def node(x, y, layers, kind):
        nodes.append((x, y, frozenset(layers), kind))
        return len(nodes) - 1
    adj = collections.defaultdict(list)
    pad_n = {}
    for p in ps:
        pad_n[(p['ref'], p['pad'])] = node(p['x'], p['y'], pad_layers(p), 'pad')
    via_n = []
    for v in vs:
        via_n.append(node(v['x'], v['y'], v['span'], 'via'))
    track_pts = []
    for t in ts:
        a = node(t['x1'], t['y1'], [t['layer']], 'end')
        b = node(t['x2'], t['y2'], [t['layer']], 'end')
        track_pts.append((t, a, b))
    # a point object touching a track: split it there
    feet = []
    for t, a, b in track_pts:
        L = math.hypot(t['x2'] - t['x1'], t['y2'] - t['y1'])
        on = [(0.0, a), (L, b)]
        for i, (x, y, ls, kd) in enumerate(nodes):
            if i in (a, b) or t['layer'] not in ls:
                continue
            if kd == 'pad':
                p = ps[list(pad_n.values()).index(i)]
                if C.pad_seg(p, (t['x1'], t['y1'], t['x2'], t['y2'])) > t['w'] / 2 + 1e-3:
                    continue
                r = 0
            elif kd == 'via':
                v = vs[via_n.index(i)]
                r = v['size'] / 2
            else:
                r = t['w'] / 2
            d = C.seg_dist(t['x1'], t['y1'], t['x2'], t['y2'], x, y)
            if kd == 'pad' or d <= t['w'] / 2 + r + 1e-3:
                s = 0 if L < 1e-9 else max(0.0, min(L, ((x - t['x1']) * (t['x2'] - t['x1']) + (y - t['y1']) *
                                                       (t['y2'] - t['y1'])) / L))
                # 2026-12-16 fact check: the object joins the centreline at its foot point, at the cost of the distance
                # to it. It used to join at no cost, so every via and bend saved up to 0.19 mm (1 to 2 mm per SD line).
                foot = len(nodes) + len(feet)
                feet.append((i, d))
                on.append((s, foot))
        on.sort()
        for (s0, i0), (s1, i1) in zip(on, on[1:]):
            adj[i0].append((i1, s1 - s0, 0))
            adj[i1].append((i0, s1 - s0, 0))
    for k, (i, d) in enumerate(feet):
        adj[len(nodes) + k].append((i, d, 0))
        adj[i].append((len(nodes) + k, d, 0))
    nodes += [(*nodes[i][:2], frozenset(), 'foot') for i, _ in feet]
    # coincident points (track ends meeting, ends inside pads / via lands) join at zero cost
    for i in range(len(nodes)):
        for j in range(i + 1, len(nodes)):
            xi, yi, li, ki = nodes[i]
            xj, yj, lj, kj = nodes[j]
            if not (li & lj):
                continue
            d = math.hypot(xi - xj, yi - yj)
            if d < 0.08 or (ki == 'via' and d < 0.15) or (kj == 'via' and d < 0.15):
                cost_v = 1 if (ki == 'via') != (kj == 'via') else 0
                adj[i].append((j, d, 0))
                adj[j].append((i, d, 0))
    # a via or a track end on a pad's copper (via in pad, track ending off the pad centre) joins the pad node
    for (ref, pn), pi in pad_n.items():
        p = ps[list(pad_n.values()).index(pi)]
        for i, (x, y, ls, kd) in enumerate(nodes):
            if kd != 'pad' and ls & nodes[pi][2] and C.pad_point(p, x, y) <= 1e-3:
                d = math.hypot(x - p['x'], y - p['y'])
                adj[i].append((pi, d, 0))
                adj[pi].append((i, d, 0))
    # vias: stacked vias at one point share a node set by coincidence; a via node counts once
    s, t = pad_n[src], pad_n[dst]
    dist = {s: (0.0, 0)}
    pq = [(0.0, 0, s)]
    while pq:
        d, nv, u = heapq.heappop(pq)
        if u == t:
            return d, nv
        if d > dist.get(u, (1e9,))[0]:
            continue
        for w, c, _ in adj[u]:
            nd = d + c
            nn = nv + (1 if nodes[w][3] == 'via' else 0)
            if nd < dist.get(w, (1e9,))[0] - 1e-12:
                dist[w] = (nd, nn)
                heapq.heappush(pq, (nd, nn, w))
    return None, None


u1 = {p['net']: p['pad'] for p in base['pads'] if p['ref'] == 'U1' and p['net'] in SD}
rows = []
for net in SD:
    lb, vb = path_len(base, net, ('U1', u1[net]), ('X3', SD_PAD[net]))
    la, va = path_len(P, net, ('U1', u1[net]), ('X3', SD_PAD[net]))
    if la is None:
        fail('%s: no copper path U1 -> X3' % net)
        continue
    tb = sum(math.hypot(t['x2'] - t['x1'], t['y2'] - t['y1']) for t in base['tracks'] if t['net'] == net)
    ta = sum(math.hypot(t['x2'] - t['x1'], t['y2'] - t['y1']) for t in P['tracks'] if t['net'] == net)
    vcount_b = len({(round(v['x'], 3), round(v['y'], 3)) for v in base['vias'] if v['net'] == net})
    vcount_a = len({(round(v['x'], 3), round(v['y'], 3)) for v in P['vias'] if v['net'] == net})
    rows.append((net, lb, la, tb, ta, vcount_b, vcount_a))
    print('  %-8s U1-%-4s -> X3-%s: path %.2f -> %.2f mm (%+.2f); net copper %.2f -> %.2f mm; via sites %d -> %d' % (
        net, u1[net], SD_PAD[net], lb, la, la - lb, tb, ta, vcount_b, vcount_a))
    if la > 60:
        fail('%s: path %.1f mm' % (net, la))
rows = rows or [('-', 0, 0, 0, 0, 0, 0)]
longest = max(r[2] for r in rows)
print('  longest path %.1f mm = %.2f ns at 6.7 ps/mm; spread %.1f mm = %.0f ps' % (
    longest, longest * 0.0067, longest - min(r[2] for r in rows), (longest - min(r[2] for r in rows)) * 6.7))

tot = lambda M, n: sum(math.hypot(t['x2'] - t['x1'], t['y2'] - t['y1']) for t in M['tracks'] if t['net'] == n)
print('== N  other touched nets (total copper, via sites before -> after)')
for n in sorted((TOUCHED | {'GND', 'VCC3V3'}) - set(SD)):
    va = lambda M: len({(round(v['x'], 3), round(v['y'], 3)) for v in M['vias'] if v['net'] == n})
    print('  %-12s %.2f -> %.2f mm (%+.2f); via sites %d -> %d' % (n, tot(base, n), tot(P, n), tot(P, n) - tot(base, n), va(base), va(P)))

# ===================================================================================================== L lasers
print('== L  laser vias (mark_microvias classes)')


def lasers(M):
    c = collections.Counter()
    for v in M['vias']:
        sp = (v['span'][0], v['span'][-1])
        if sp in LASER_PAIRS and any(abs(v['size'] - a) < 1e-4 and abs(v['hole'] - b) < 1e-4 for a, b in LASER):
            c[sp] += 1
    return c


def kinds(M):
    c = collections.Counter()
    for v in M['vias']:
        sp = (v['span'][0], v['span'][-1])
        c['through' if sp == ('Top Layer', 'Bottom Layer') else 'laser' if sp in LASER_PAIRS else 'buried'] += 1
    return c


lb, lp = lasers(base), lasers(P)
print('  base %d, parts %d, placed %d (net %+d) -> mark_microvias --expect %d' % (
    sum(lb.values()), sum(lasers(MP).values()), sum(lp.values()), sum(lp.values()) - sum(lb.values()), sum(lp.values())))
print('  via kinds base %s -> placed %s' % (dict(kinds(base)), dict(kinds(P))))

print('== V  report: card VDD bypass: nearest VCC3V3 capacitor pads to X3-4')
caps = sorted((math.hypot(p['x'] - x3p['4']['x'], p['y'] - x3p['4']['y']), p['ref'], pad_layers(p)[0]) for p in P['pads']
              if p['ref'].startswith('C') and p['net'] == 'VCC3V3')
print('  ' + ', '.join('%s %s %.2f mm' % (r, l[:3], d) for d, r, l in caps[:4]))

print('\nGATES_MX: %s (%d failures)' % ('PASS' if not FAIL else 'FAIL', len(FAIL)))
sys.exit(1 if FAIL else 0)
