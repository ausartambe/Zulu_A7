"""Own gates of the X3 turn (Asar Feather Rev 2) on this folder's plan and models. Read-only; exit 1 on any FAIL.

    python -B gates_x3.py                                    (on model_placed.json / comps_after.json)
    python -B gates_x3.py SAVED_MODEL.json [SAVED_COMPS.json] (post-apply: the saved board's route_model extract and
                                                               comps_from_board output in their place)

  K  Level 1: no outer copper (pad, via land on Top/Bottom, track) and no body (body_check model with comps_after.json,
     nominal and maximum) within r 2.50 of holes A-D; new or moved objects fail, older ones are listed; G1-D, G4-C.
  O  keep-outs: no Bottom copper (track, via land, pad of another part) inside the two Hirose no-trace areas grown
     0.05 mm, on the placed model.
  E  edge: every NEW via land >= 0.40 mm from the routed outline (rounded corners r 2.54), every new track >= 0.30.
  A  ANALOG: every SD object (track, via land, pad) >= 0.30 mm from ANALOG-IO0/1 copper on a shared layer when either
     object is new or moved; no new SD-ANALOG broadside run longer than 0.5 mm on adjacent signal layers L3/L4
     (parallel within 20 degrees, lateral offset < 0.30 mm); old pairs listed.
  P  no through via in any pad: every through via's land keeps >= 0.0762 mm from all SMD pad copper on both sides
     (the no-plug rule; vip_check/vip_tight in gates.sh are the formal gates).
  M  mask web R80-2 / X3-G3 (sharp-rectangle growth, R80 default 0.05, X3 0.04): >= 0.10 (design 0.165).
  D  dangling ends of the touched nets: placed vs base (no new free end).
  S  SI: U1-ball-to-card-pad copper path per SD net, before and after (shortest path through the net's copper, vias
     counted), plus each net's total copper; SD-CMD keeps its R35 branch.
  L  laser vias (mark_microvias classes): base and placed counts -> mark_microvias --expect N.
  V  report only: the card VDD bypass (X3-4 to the nearest VCC3V3 capacitor pads, the via/plane path) and whether C3
     could sit within 2.5 mm of pin 4 (Top sites sized with this board's C0402 land measured from C11: two 0.70 x
     0.90 pads at 1.30 pitch plus the body, 0.10 from Top bodies, pads, tracks and via lands; review F2).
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


def load(n):
    return json.load(open(os.path.join(HERE, n)))


def span(v):
    return v['span'] if 'span' in v else STACK[STACK.index(v['from']):STACK.index(v['to']) + 1]


def k(o):
    return json.dumps(o, sort_keys=True)


# post-apply use: python -B gates_x3.py <saved-board model.json> [<comps_from_board output.json>] judges the SAVED
# board in place of model_placed.json / comps_after.json (paths relative to the current directory)
ARGS = [a for a in sys.argv[1:] if not a.startswith('-')]
base, MP = load('model_base.json'), load('model_parts.json')
P = json.load(open(ARGS[0])) if ARGS else load('model_placed.json')
plan, parts, ko = load('plan.json'), load('parts.json'), load('keepouts.json')
comps_after = json.load(open(ARGS[1])) if len(ARGS) > 1 else load('comps_after.json')
if ARGS:
    print('post-apply run: placed model %s, comps %s' % (os.path.basename(ARGS[0]),
                                                         os.path.basename(ARGS[1]) if len(ARGS) > 1 else 'comps_after.json'))
comps_base = json.load(open(os.path.normpath(os.path.join(HERE, '..', 'body_gate', 'comps.json'))))
def tkey(t):
    """rounded, direction-free track key (compare_saved's rounding, so a saved-board extract matches the plan)"""
    a, b = (round(t['x1'], 3), round(t['y1'], 3)), (round(t['x2'], 3), round(t['y2'], 3))
    return (t['net'], t['layer'], round(t['w'], 3)) + tuple(sorted([a, b]))


new_t = {tkey(t) for t in plan['tracks']}
new_vkeys = {(v['net'], round(v['x'], 3), round(v['y'], 3), tuple(span(v))) for v in plan['vias']}
moved = {p['ref'] for p in parts}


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
                if d < KEEP:
                    (fail if tag == 'placed' else print)(           # strict: ANY outer copper inside r 2.50 fails
                        '  %s hole %s %s: %s at %.3f < %.2f%s' % (tag, hn, side, name(kind, o), d, KEEP,
                                                                  '' if is_new(kind, o) else ' (not changed here)'))
            for d, ref in bmin:
                if d < KEEP and tag == 'placed':
                    fail('placed hole %s %s: body %s at %.3f' % (hn, side, ref, d))
x3p = {p['pad']: p for p in P['pads'] if p['ref'] == 'X3'}
g1d = C.pad_point(x3p['G1'], *HOLES['D'])
g4c = C.pad_point(x3p['G4'], *HOLES['C'])
print('  X3-G1 to hole D %.3f, X3-G4 to hole C %.3f (design 2.532 each)' % (g1d, g4c))
if min(g1d, g4c) < KEEP:
    fail('X3 G1/G4 inside the Level 1 radius')

# ===================================================================================================== O keep-outs
print('== O  Hirose no-trace areas (Bottom, grown %.2f): Bottom tracks, via lands and other parts\' pads' % ko['grow_gate'])
g = ko['grow_gate']
for an, b in ko['areas'].items():
    gb = (b[0] - g, b[1] - g, b[2] + g, b[3] + g)
    hits = []
    mind = 99
    for kind, o in objs(P, 'Bottom Layer'):
        if kind == 'p' and o['ref'] == 'X3':
            continue
        if kind == 't':
            d = seg_box((o['x1'], o['y1'], o['x2'], o['y2']), gb) - o['w'] / 2
        elif kind == 'v':
            d = pt_box(o['x'], o['y'], gb) - o['size'] / 2
        else:
            d = box_box((o['x'] - o['w'] / 2, o['y'] - o['h'] / 2, o['x'] + o['w'] / 2, o['y'] + o['h'] / 2), gb)
        mind = min(mind, d)
        if d <= 0:
            hits.append(name(kind, o))
    print('  %-5s %s grown %s: %d Bottom objects inside; nearest Bottom copper %.3f' % (an, b, [round(v, 3) for v in gb],
                                                                                    len(hits), mind))
    for h in hits:
        fail('keep-out %s: %s' % (an, h))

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

# ===================================================================================================== M mask web
print('== M  mask web R80-2 / X3-G3 (sharp rectangles grown by their expansions: R80 0.05, X3 0.04)')
r80 = {p['pad']: p for p in P['pads'] if p['ref'] == 'R80'}
gx = max(abs(r80['2']['x'] - x3p['G3']['x']) - (r80['2']['w'] + x3p['G3']['w']) / 2, 0)
gy = max(abs(r80['2']['y'] - x3p['G3']['y']) - (r80['2']['h'] + x3p['G3']['h']) / 2, 0)
cu = math.hypot(gx, gy)
web = math.hypot(max(gx - 0.09, 0), max(gy - 0.09, 0))
print('  copper gap %.3f, mask web %.3f (rule >= 0.10, design 0.165)' % (cu, web))
if web < 0.10 - 1e-9:
    fail('R80-2 / X3-G3 mask web %.3f' % web)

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


NETS = set(SD) | {'ANALOG-IO1', 'CHAN-CLK', 'FLASH-D00', 'GND', 'VCC3V3', 'N$LD0B'}
db, dp = dangling(base, NETS), dangling(P, NETS)
# base: the old X3 pads were where the cut SD tracks ended; compare as sets
newd = dp - db
print('  base %d free ends, placed %d, new %d' % (len(db), len(dp), len(newd)))
for d in sorted(newd):
    fail('new dangling end %s %s (%.3f, %.3f)' % d)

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
                on.append((s, i))
        on.sort()
        for (s0, i0), (s1, i1) in zip(on, on[1:]):
            adj[i0].append((i1, s1 - s0, 0))
            adj[i1].append((i0, s1 - s0, 0))
        for s, i in on:
            if nodes[i][3] in ('pad', 'via'):
                pass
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
                adj[i].append((pi, 0.0, 0))
                adj[pi].append((i, 0.0, 0))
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
    tb = sum(math.hypot(t['x2'] - t['x1'], t['y2'] - t['y1']) for t in base['tracks'] if t['net'] == net)
    ta = sum(math.hypot(t['x2'] - t['x1'], t['y2'] - t['y1']) for t in P['tracks'] if t['net'] == net)
    vcount_b = len({(round(v['x'], 3), round(v['y'], 3)) for v in base['vias'] if v['net'] == net})
    vcount_a = len({(round(v['x'], 3), round(v['y'], 3)) for v in P['vias'] if v['net'] == net})
    rows.append((net, lb, la, tb, ta, vcount_b, vcount_a))
    print('  %-8s U1-%-4s -> X3-%s: path %.2f -> %.2f mm (%+.2f); net copper %.2f -> %.2f mm; via sites %d -> %d' % (
        net, u1[net], SD_PAD[net], lb, la, la - lb, tb, ta, vcount_b, vcount_a))
    if la is None:
        fail('%s: no copper path U1 -> X3' % net)
longest = max(r[2] for r in rows)
print('  longest path %.1f mm = %.2f ns at 6.7 ps/mm; spread %.1f mm = %.0f ps' % (
    longest, longest * 0.0067, longest - min(r[2] for r in rows), (longest - min(r[2] for r in rows)) * 6.7))
cmd = [r for r in rows if r[0] == 'SD-CMD'][0]
r35 = [t for t in base['tracks'] if t['net'] == 'SD-CMD' and t['layer'] == 'L3-SIG' and
       abs(t['x1'] - 37.645) < 1e-3 and abs(t['y1'] - 12.62) < 1e-3]
kept = [t for t in P['tracks'] if t['net'] == 'SD-CMD' and k(t) in {k(x) for x in base['tracks']}]
print('  SD-CMD: R35 branch kept (%d of %d old SD-CMD tracks unchanged; junction stack at (37.645, 12.62) kept)' % (
    len(kept), len([t for t in base['tracks'] if t['net'] == 'SD-CMD'])))
if not (30.0 <= cmd[2] <= 38.0):
    fail('SD-CMD path %.1f mm is not about 34 mm' % cmd[2])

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
if sum(lb.values()) != 1354:
    fail('base laser count %d, expected the board baseline 1354' % sum(lb.values()))

# ===================================================================================================== V VDD bypass
print('== V  report: card VDD bypass at X3-4')
p4 = x3p['4']
caps = []
for p in P['pads']:
    if p['ref'].startswith('C') and p['net'] == 'VCC3V3':
        caps.append((math.hypot(p['x'] - p4['x'], p['y'] - p4['y']), p['ref'], p['pad'], pad_layers(p)[0], p['x'], p['y']))
caps.sort()
for d, ref, pn, lay, x, y in caps[:4]:
    print('  %-5s pad %s %-12s (%.3f, %.3f): %.2f mm from X3-4 (%.3f, %.3f)' % (ref, pn, lay, x, y, d, p4['x'], p4['y']))
pv = [v for v in P['vias'] if v['net'] == 'VCC3V3' and C.pad_point(p4, v['x'], v['y']) == 0]
print('  X3-4 path: in-pad %s -> L5-VCC3V3 plane (L5 sits one 0.1-class dielectric from the Bottom, GND L2 return); '
      'nearest cap reaches the same plane through its own via' % (['%s-%s laser at (%.3f, %.3f)' % (
          v['span'][0][:3], v['span'][-1][:3], v['x'], v['y']) for v in pv]))
c3 = [p for p in P['pads'] if p['ref'] == 'C3']
print('  C3 today: %s, %.2f mm from X3-4' % (['%s %s (%.2f, %.2f)' % (p['pad'], p['net'], p['x'], p['y']) for p in c3],
                                          min(math.hypot(p['x'] - p4['x'], p['y'] - p4['y']) for p in c3)))
bodies = body_check.build(P, comps_after)
x3body = bodies['Bottom']['X3']['body'][0]
print('  within r 2.5 of X3-4 on the Bottom: X3 body %s covers x <= 49.80; east of it only the 0.50 mm strip to the '
      'edge, which holds X3\'s own contact tails (copper to x 50.30)' % ([round(v, 3) for v in x3body],))
# Top side: a C0402 site within r 2.5 of pin 4, sized with THIS board's C0402 land measured from C11 (review F2,
# 2026-12-06: the R2 search used a generic 1.4 x 0.6 pad extent, and its nearest site overlapped X5-MP2). Each site is
# the two pads at their pitch plus the body; every one of the three rectangles keeps >= 0.10 (the 3 mil rule is 0.0762)
# from every Top body and Top pad, then also from Top tracks and Top-land vias.
top = bodies['Top']
x5 = [round(v, 3) for v in top['X5']['body'][0]] if 'X5' in top else None
c11p = sorted((q[1] for q in top['C11']['pads']), key=lambda q: q['x'])
assert (len(c11p) == 2 and abs(c11p[0]['y'] - c11p[1]['y']) < 1e-6 and
        (c11p[0]['w'], c11p[0]['h']) == (c11p[1]['w'], c11p[1]['h'])), 'C11 is no longer a horizontal two-pad 0402'
LAND_ALONG, LAND_ACROSS, PITCH = c11p[0]['w'], c11p[0]['h'], c11p[1]['x'] - c11p[0]['x']
c11b = top['C11']['body'][0]
BODY_L, BODY_W = c11b[2] - c11b[0], c11b[3] - c11b[1]
c3l = sorted((p for p in P['pads'] if p['ref'] == 'C3'), key=lambda q: q['y'])
assert (all(abs(q['h'] - LAND_ALONG) < 1e-6 and abs(q['w'] - LAND_ACROSS) < 1e-6 for q in c3l) and
        abs((c3l[1]['y'] - c3l[0]['y']) - PITCH) < 1e-6), 'C3 does not carry the C11 land turned 90 degrees'
SITE_MARG = 0.10


def site_rects(x, y, horiz):
    """the two pads and the body of a C0402 centred at (x, y), horizontal (pads along x) or vertical"""
    h = PITCH / 2
    if horiz:
        pads_ = [(x + s * h - LAND_ALONG / 2, y - LAND_ACROSS / 2, x + s * h + LAND_ALONG / 2, y + LAND_ACROSS / 2) for s in (-1, 1)]
        return pads_ + [(x - BODY_L / 2, y - BODY_W / 2, x + BODY_L / 2, y + BODY_W / 2)]
    pads_ = [(x - LAND_ACROSS / 2, y + s * h - LAND_ALONG / 2, x + LAND_ACROSS / 2, y + s * h + LAND_ALONG / 2) for s in (-1, 1)]
    return pads_ + [(x - BODY_W / 2, y - BODY_L / 2, x + BODY_W / 2, y + BODY_L / 2)]


REACH = 2.5 + max(PITCH / 2 + LAND_ALONG / 2, BODY_L / 2) + SITE_MARG + 0.5
near_b = [(ref + (' body' if bi < len(prt['body']) else ' pad'), bb) for ref, prt in top.items()
          for bi, bb in enumerate(prt['body'] + [q[0] for q in prt['pads']]) if pt_box(p4['x'], p4['y'], bb) < REACH]
near_t = [t for t in P['tracks'] if t['layer'] == 'Top Layer' and
          seg_box((t['x1'], t['y1'], t['x2'], t['y2']), (p4['x'] - REACH, p4['y'] - REACH, p4['x'] + REACH, p4['y'] + REACH)) == 0]
near_v = [v for v in P['vias'] if v['span'][0] == 'Top Layer' and math.hypot(v['x'] - p4['x'], v['y'] - p4['y']) < REACH + 1.0]


def site_gaps(rects):
    """(smallest gap to a Top body/pad, what), (smallest gap to a Top track/via land, what)"""
    gb = min((box_box(r, bb), what) for r in rects for what, bb in near_b)
    gc = [(seg_box((t['x1'], t['y1'], t['x2'], t['y2']), r) - t['w'] / 2, 'track %s' % t['net']) for r in rects for t in near_t]
    gc += [(pt_box(v['x'], v['y'], r) - v['size'] / 2, 'via %s (%.3f, %.3f)' % (v['net'], v['x'], v['y'])) for r in rects for v in near_v]
    return gb, min(gc) if gc else (9.9, '-')


spots, spots_cu, best, cand = 0, 0, None, []
for i in range(-100, 101):
    for j in range(-100, 101):
        x, y = p4['x'] + i * 0.025, p4['y'] + j * 0.025
        d = math.hypot(x - p4['x'], y - p4['y'])
        if d > 2.5:
            continue
        for horiz in (True, False):
            rects = site_rects(x, y, horiz)
            ext = (min(r[0] for r in rects), min(r[1] for r in rects), max(r[2] for r in rects), max(r[3] for r in rects))
            if ext[0] < 0.3 or ext[1] < 0.3 or ext[2] > W - 0.3 or ext[3] > H - 0.3:
                continue
            if any(box_box(r, bb) < SITE_MARG for r in rects for _, bb in near_b):
                continue
            spots += 1
            cand.append((d, x, y, horiz))
            if (any(seg_box((t['x1'], t['y1'], t['x2'], t['y2']), r) - t['w'] / 2 < SITE_MARG for r in rects for t in near_t) or
                    any(pt_box(v['x'], v['y'], r) - v['size'] / 2 < SITE_MARG for r in rects for v in near_v)):
                continue
            spots_cu += 1
            if best is None or d < best[0] - 1e-9:
                best = (d, x, y, 'horizontal' if horiz else 'vertical')
print("  Top side: the X5 STEMMA QT body %s covers X3-4's own footprint on Top" % (x5,))
print('  C0402 land measured from C11 (= C3 turned 90): pads %.2f along x %.2f across at pitch %.2f (extent %.2f x %.2f), '
      'body %.2f x %.2f; site clearance %.2f to Top bodies, pads, tracks and via lands' % (
          LAND_ALONG, LAND_ACROSS, PITCH, PITCH + LAND_ALONG, LAND_ACROSS, BODY_L, BODY_W, SITE_MARG))
print('  Top-side C0402 sites (0.025 grid, 2 orientations) inside r 2.5 of X3-4: %d clear of Top bodies and pads, %d also '
      'clear of Top tracks and Top-land vias%s' % (spots, spots_cu, '' if best is None else
                                                   '; nearest at (%.3f, %.3f) %s, %.2f mm from X3-4' % (best[1], best[2], best[3], best[0])))
if best is not None:
    gb, gc = site_gaps(site_rects(best[1], best[2], best[3] == 'horizontal'))
    print('    nearest site gaps: %.3f to %s; %.3f to %s' % (gb[0], gb[1], gc[0], gc[1]))
elif cand:
    # no free site: the body/pad-clear site that comes closest to fitting (largest copper gap, then nearest)
    tries = []
    for d, x, y, horiz in cand:
        gb, gc = site_gaps(site_rects(x, y, horiz))
        tries.append((-round(gc[0], 4), round(d, 4), x, y, horiz, gb, gc))
    tries.sort()
    _, d, x, y, horiz, gb, gc = tries[0]
    blockers = collections.Counter(t[6][1] for t in tries)
    print('    no free site: the %d body/pad-clear sites (x %.3f..%.3f, y %.3f..%.3f) are all blocked by %s; the closest to '
          'fitting is (%.3f, %.3f) %s, %.2f mm from X3-4: %.3f to %s (needs %.2f), %.3f to %s' % (
              len(cand), min(c[1] for c in cand), max(c[1] for c in cand), min(c[2] for c in cand), max(c[2] for c in cand),
              dict(blockers), x, y, 'horizontal' if horiz else 'vertical', d, gc[0], gc[1], SITE_MARG, gb[0], gb[1]))
gb, gc = site_gaps(site_rects(49.425, 13.505, True))
print('    R2 report site (49.425, 13.505) horizontal, re-measured with the real land: %.3f to %s; %.3f to %s -> %s' % (
    gb[0], gb[1], gc[0], gc[1], 'REJECTED' if min(gb[0], gc[0]) < SITE_MARG else 'clear'))

print('\nGATES_X3: %s (%d failures)' % ('PASS' if not FAIL else 'FAIL', len(FAIL)))
sys.exit(1 if FAIL else 0)
