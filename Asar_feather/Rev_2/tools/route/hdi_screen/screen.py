# -*- coding: utf-8 -*-
"""Through-via conversion screen for the Asar Feather (read-only), after the Zulu HDI_Optimized method.

    python -B screen.py <PcbDoc> <tools-dir-with-fab_facts.py> <out.json> [--sdram either|track] [--h2h-diff 0.24|0.25]
                        [--relaxed]

Zulu method (zulu_method/rule_fit.py, rebuilt 2026-12-09) kept:
  * site = every NON-through via object with the same (net, round(x,4), round(y,4)); weight = objects at the site;
  * one through via tested IN PLACE at the site XY (no offsets: the Zulu screen allowed none), against the board as
    saved (all other objects in place, the site's own objects removed); first failing test = the reason;
  * staggered stacks (same net, different XY) are separate sites, each judged on its own.
Asar values are read from the PcbDoc's own Rules6 (and the project gates where the PcbDoc has no object):
  hole-to-hole (AnyNet) to every drill, land-to-copper per Clearance rule priority, NO-PLUG (vip_tight) on every SMD
  pad of any net, NPTH rule, mounting-hole Level 1 keep-out (gates_x3 K), edge (gates_x3 E), X3 Bottom keep-out fills
  (Altium + gates_x3 O), ANALOG gate (gates_x3 A).  L2/L5 pours are not obstacles (they repour) but the new void and
  its web to the neighbouring voids are measured and flagged.
Selection: exact maximum-weight independent set over the passing sites (conflict = two new through vias closer than
  the hole-to-hole pitch).
--relaxed: NO-PLUG and the gates relaxed to plain DRC (via in a SAME-net SMD pad allowed = resin plug; edge, keep-out
  of mounting holes and ANALOG gate dropped) -- an upper bound for the whole-type question, not a proposal.
Nothing is written except <out.json>.
"""
import hashlib
import json
import math
import os
import struct
import sys
from collections import Counter, OrderedDict, defaultdict

sys.dont_write_bytecode = True
ARGS = [a for a in sys.argv[1:]]


def opt(name, default):
    return ARGS[ARGS.index(name) + 1] if name in ARGS else default


PCB, TOOLS, OUT = ARGS[0], ARGS[1], ARGS[2]
SDRAM_MODE = opt('--sdram', 'either')
H2H_DIFF = float(opt('--h2h-diff', '0'))      # 0 = use the board rule for every pair
RELAXED = '--relaxed' in ARGS
sys.path.insert(0, TOOLS)
import fab_facts as ff  # noqa: E402  (read_board only; main() is never called)
import olefile  # noqa: E402

STACK = ff.STACK                      # Top, L2-GND, L3-SIG, L4-SIG, L5-VCC3V3, Bottom
SS = ff.SPAN_SHORT
THRU = ff.THRU
EPS = 1e-9


def mil(s):
    return float(str(s).replace('mil', '')) * 0.0254


# ---------------------------------------------------------------- read
md5 = hashlib.md5(open(PCB, 'rb').read()).hexdigest()
B = ff.read_board(PCB)
pads, vias, tracks = B['pads'], B['vias'], B['tracks']
RULES = {r.get('NAME'): r for r in B['rules']}

f = olefile.OleFileIO(PCB)
# pad extras in the read_board order: slot (subrecord 6) and the stored mask expansion (cross-check only)
d = f.openstream('Pads6/Data').read()
i = 0
extra = []
while i + 5 <= len(d):
    if d[i] != 2:
        break
    ln = struct.unpack('<I', d[i + 1:i + 5])[0]
    i += 5 + ln
    for _ in range(3):
        i += 4 + struct.unpack('<I', d[i:i + 4])[0]
    l2 = struct.unpack('<I', d[i:i + 4])[0]
    b = d[i + 4:i + 4 + l2]
    i += 4 + l2
    l3 = struct.unpack('<I', d[i:i + 4])[0]
    s6 = d[i + 4:i + 4 + l3]
    i += 4 + l3
    if len(b) < 60:
        continue
    slot = None
    if l3 >= 596:
        o = 29 * 4 * 2 + 29 + 1
        hs = s6[o]
        if hs == 2:
            slot = (struct.unpack_from('<i', s6, o + 1)[0] * ff.U, struct.unpack_from('<d', s6, o + 5)[0])
    extra.append(dict(slot=slot, mask_cached=ff.i32(b, 90) * ff.U, x=ff.i32(b, 13) * ff.U, y=ff.i32(b, 17) * ff.U))
assert len(extra) == len(pads) and all(abs(e['x'] - p['x']) < 1e-9 for e, p in zip(extra, pads))
for p, e in zip(pads, extra):
    p['slot'] = e['slot']
    p['mask_cached'] = e['mask_cached']
# keep-out fills
fills = []
for b in ff.simple_records(f.openstream('Fills6/Data').read(), 6):
    x1, y1, x2, y2 = (ff.i32(b, o) * ff.U for o in (13, 17, 21, 25))
    fills.append(dict(layer=ff.LAYER.get(b[0], b[0]), keepout=(b[2] == 2), net=struct.unpack('<h', b[3:5])[0],
                      box=(min(x1, x2), min(y1, y2), max(x1, x2), max(y1, y2)), rot=struct.unpack('<d', b[29:37])[0]))
# copper arcs (none expected; the screen refuses if there are any)
n_cu_arcs = sum(1 for b in ff.simple_records(f.openstream('Arcs6/Data').read(), 1) if b[0] in ff.COPPER_IDS)
classes = {}
for kv in ff.kvs(f, 'Classes6/Data', 'NAME='):
    if kv.get('KIND') == '0':
        classes[kv['NAME']] = {kv[k] for k in kv if k[:1] == 'M' and k[1:].isdigit()}
f.close()
if n_cu_arcs:
    raise SystemExit('copper arcs present: not handled')
if any(not fl['keepout'] and fl['layer'] in STACK for fl in fills):
    raise SystemExit('copper fills present: not handled')
if any(t['poly'] != -1 for t in tracks):
    raise SystemExit('polygon tracks present: not handled')

# board outline (Board6 VX/VY/KIND/CX/CY/R/SA/EA)
bkv = dict(it.split('=', 1) for it in B['board'].split('|') if '=' in it)
verts = []
n = 0
while 'VX%d' % n in bkv:
    verts.append(dict(kind=int(bkv['KIND%d' % n]), x=mil(bkv['VX%d' % n]), y=mil(bkv['VY%d' % n]),
                      cx=mil(bkv['CX%d' % n]), cy=mil(bkv['CY%d' % n]), r=mil(bkv['R%d' % n]),
                      sa=float(bkv['SA%d' % n]), ea=float(bkv['EA%d' % n])))
    n += 1
outline = []                           # ('seg', x1, y1, x2, y2) | ('arc', cx, cy, r, sa, ea)
for a, b2 in zip(verts, verts[1:]):
    if a['kind'] == 1:
        outline.append(('arc', a['cx'], a['cy'], a['r'], a['sa'], a['ea']))
    else:
        outline.append(('seg', a['x'], a['y'], b2['x'], b2['y']))

# ---------------------------------------------------------------- rules (from Rules6)
R_CLR = mil(RULES['Clearance']['GAP'])                        # 0.0762, All/All, DifferentNets
R_SDRAM = mil(RULES['Clearance_SDRAM_INNER']['GAP'])          # 0.10
R_SDCLK = mil(RULES['Clearance_SDRAM_CLK']['GAP'])            # 0.20
R_PLANE_THRU = mil(RULES['Clearance_Plane_ThruVia']['GAP'])   # 0.175 pour to through via
R_NPTH = mil(RULES['Clearance_NPTH_Track']['GAP'])            # 0.25 to pads named 'X2-' / 'X1-'
R_PLANE_NPTH = mil(RULES['Clearance_Plane_NPTH']['GAP'])      # 0.40
R_H2H = mil(RULES['HoleToHoleClearance']['GAP'])              # 0.24 AnyNet
TH_HOLE = mil(RULES['RoutingVias']['HOLEWIDTH'])              # 0.20
TH_LAND = mil(RULES['RoutingVias']['WIDTH'])                  # 0.35
assert RULES['HoleToHoleClearance']['NETSCOPE'] == 'AnyNet'
for nm in ('Clearance', 'Clearance_SDRAM_INNER', 'Clearance_SDRAM_CLK', 'Clearance_Plane_ThruVia'):
    assert RULES[nm]['NETSCOPE'] == 'DifferentNets', nm
assert RULES['Clearance_NPTH_Track']['NETSCOPE'] == 'AnyNet'
RV, HV = TH_LAND / 2, TH_HOLE / 2
SDRAM = classes['SDRAM_DATA'] | classes['SDRAM_ADDR'] | classes['SDRAM_CTRL']
SDCLK = 'SDRAM-CLK'
SDCARD = classes.get('SDCARD', set())
ANALOG = {'ANALOG-IO0', 'ANALOG-IO1'}


def mask_rules():
    out = []
    for r in B['rules']:
        if r.get('RULEKIND') != 'SolderMaskExpansion' or r.get('ENABLED') != 'TRUE':
            continue
        s1 = r.get('SCOPE1EXPRESSION', '')
        refs = None if s1 == 'All' else set(x.split("'")[1] for x in s1.split('InComponent(')[1:]) if 'InComponent' in s1 else 'skip'
        if refs == 'skip':
            continue
        out.append((int(r['PRIORITY']), refs, mil(r['EXPANSION'])))
    return sorted(out, key=lambda t: t[0])


MASK = mask_rules()


def mask_exp(p):
    for _, refs, e in MASK:
        if refs is None or p['ref'] in refs:
            return e
    return 0.0


mask_mismatch = sum(1 for p in pads if abs(mask_exp(p) - p['mask_cached']) > 1e-4)

# project gates (no Altium object): tools/route/thru_vip_noplug/vip_tight.py, tools/route/x3_rot/gates_x3.py
NOPLUG_CU = 0.0762      # vip_tight (a): land to ANY SMD pad copper
NOPLUG_MASK = 0.10      # vip_tight (b): hole edge to ANY SMD pad mask opening
EDGE_LAND = 0.40        # gates_x3 E: new via land to the routed outline
MOUNT_KEEP = 2.50       # gates_x3 K: no outer copper within r 2.50 of the mounting-hole centres
KO_GROW = 0.05          # gates_x3 O: Hirose keep-outs grown 0.05 for the gate
ANALOG_GAP = 0.30       # gates_x3 A: SD objects >= 0.30 from ANALOG-IO0/1 copper on a shared layer
if RELAXED:
    EDGE_LAND = R_CLR
    MOUNT_KEEP = 0.0
    ANALOG_GAP = 0.0

npth = [p for p in pads if p['hole'] > 0 and p['net'] is None and p['pad'] == '']
MOUNT = [(p['x'], p['y']) for p in npth]
hole_pads = [p for p in pads if p['hole'] > 0]
smd = [p for p in pads if p['hole'] == 0 and p['layer'] in ('Top', 'Bottom')]
u1 = [p for p in pads if p['ref'] == 'U1']
u3 = [p for p in pads if p['ref'] == 'U3']


def box_of(pp, grow):
    return (min(p['x'] for p in pp) - grow, min(p['y'] for p in pp) - grow,
            max(p['x'] for p in pp) + grow, max(p['y'] for p in pp) + grow)


U1_BOX = box_of(u1, 0.25)       # fab_facts.py u1_box convention (ball centres +/- 0.25)
U3_BOX = box_of(u3, 0.40)       # U3 ball centres +/- half the 0.8 pitch (the 8 x 8 body outline is not read: unconfirmed)


def inbox(x, y, bx):
    return bx[0] <= x <= bx[2] and bx[1] <= y <= bx[3]


# ---------------------------------------------------------------- geometry
def seg_pt(ax, ay, bx, by, px, py):
    return ff.seg_point_dist(ax, ay, bx, by, px, py)


def outline_dist(x, y):
    best = 9e9
    for o in outline:
        if o[0] == 'seg':
            best = min(best, seg_pt(o[1], o[2], o[3], o[4], x, y))
        else:
            _, cx, cy, r, sa, ea = o
            ang = math.degrees(math.atan2(y - cy, x - cx)) % 360
            lo, hi = sa % 360, ea % 360 if ea % 360 else 360.0
            if lo <= ang <= hi:
                best = min(best, abs(math.hypot(x - cx, y - cy) - r))
            else:
                for a in (sa, ea):
                    best = min(best, math.hypot(x - cx - r * math.cos(math.radians(a)), y - cy - r * math.sin(math.radians(a))))
    return best


def pad_cu_dist(p, layer, x, y):
    """unsigned distance from (x, y) to pad copper on layer (0 inside)."""
    return ff.pad_point_dist(ff.pad_view(p, layer), x, y)


def pad_mask_dist(p, layer, x, y):
    """distance to the mask opening: rect grows to a sharp rect, round grows its radius (vip_check model)."""
    q = ff.pad_view(p, layer)
    e = mask_exp(p)
    px, py = ff.pad_frame(q, x, y)
    hx, hy = q['sx'] / 2, q['sy'] / 2
    if q['shape'] == 1:
        r = min(hx, hy)
        return max(ff.point_rect_dist(px, py, hx - r, hy - r) - r - e, 0.0)
    return ff.point_rect_dist(px, py, hx + e, hy + e)


def pad_hole_dist(p, x, y):
    """distance from (x, y) to the pad's drilled hole edge (round or slot)."""
    if p['slot']:
        L, srot = p['slot']
        a = math.radians(srot + p['rot'])
        h = max(L - p['hole'], 0) / 2
        ax, ay = p['x'] - h * math.cos(a), p['y'] - h * math.sin(a)
        bx, by = p['x'] + h * math.cos(a), p['y'] + h * math.sin(a)
        return seg_pt(ax, ay, bx, by, x, y) - p['hole'] / 2
    return math.hypot(x - p['x'], y - p['y']) - p['hole'] / 2


def span_layers(span):
    return STACK[STACK.index(span[0]):STACK.index(span[1]) + 1]


def is_sdram_rule(net_a, net_b, layer):
    """governing clearance on a shared layer between two different-net objects (Rules6 priority order)."""
    if layer not in ('L3-SIG', 'L4-SIG'):
        return R_CLR
    if SDRAM_MODE == 'either':
        if SDCLK in (net_a, net_b):
            return R_SDCLK
        if net_a in SDRAM or net_b in SDRAM:
            return R_SDRAM
    else:   # 'track': only the other (existing) object's net counts (the Zulu replay's fit)
        if net_b == SDCLK:
            return R_SDCLK
        if net_b in SDRAM:
            return R_SDRAM
    return R_CLR


# spatial grid for the candidate tests
G = 1.0


def cells(xa, ya, xb, yb, pad):
    for gx in range(int(math.floor((min(xa, xb) - pad) / G)), int(math.floor((max(xa, xb) + pad) / G)) + 1):
        for gy in range(int(math.floor((min(ya, yb) - pad) / G)), int(math.floor((max(ya, yb) + pad) / G)) + 1):
            yield gx, gy


REACH = 1.0   # mm beyond object extents searched (largest required centre distance below is 0.84 to a 1.0 pad hole)
gv, gp, gt = defaultdict(list), defaultdict(list), defaultdict(list)
for k, v in enumerate(vias):
    for c in cells(v['x'], v['y'], v['x'], v['y'], REACH):
        gv[c].append(k)
for k, p in enumerate(pads):
    ext = max(p['sx'], p['sy'], p['size']['Mid'][0], p['size']['Mid'][1], p['size']['Bottom'][0], p['size']['Bottom'][1],
              (p['slot'][0] if p['slot'] else 0)) / 2 + REACH
    for c in cells(p['x'], p['y'], p['x'], p['y'], ext):
        gp[c].append(k)
for k, t in enumerate(tracks):
    for c in cells(t['x1'], t['y1'], t['x2'], t['y2'], t['width'] / 2 + REACH):
        gt[c].append(k)


def near(grid, x, y):
    return sorted(set(grid.get((int(math.floor(x / G)), int(math.floor(y / G))), ())))


# ---------------------------------------------------------------- sites
r4 = lambda v: round(v, 4)  # noqa: E731
sites = OrderedDict()
for k, v in enumerate(vias):
    if v['span'] != THRU:
        sites.setdefault((v['net'], r4(v['x']), r4(v['y'])), []).append(k)
xy_sites = {(r4(v['x']), r4(v['y'])) for v in vias if v['span'] != THRU}
multi_net_xy = len(xy_sites) - len({(x, y) for (_, x, y) in sites})


def site_spans(ks):
    return tuple(sorted((SS[vias[k]['span']] for k in ks), key=lambda s: ['Top-L2', 'L2-L3', 'L3-L4', 'L4-L5', 'L5-Bot'].index(s)))


# staggered stacks: same-net non-through vias at a different XY whose spans share a layer and whose centres are
# within 0.60 mm (a short jog on the shared layer).  Counted for information only (each is its own site).
stag = 0
by_net = defaultdict(list)
for key in sites:
    by_net[key[0]].append(key)
for net, keys in by_net.items():
    for a in range(len(keys)):
        for b2 in range(a + 1, len(keys)):
            ka, kb = keys[a], keys[b2]
            if math.hypot(ka[1] - kb[1], ka[2] - kb[2]) > 0.60:
                continue
            la = set(L for k in sites[ka] for L in span_layers(vias[k]['span']))
            lb = set(L for k in sites[kb] for L in span_layers(vias[k]['span']))
            if la & lb:
                stag += 1


# ---------------------------------------------------------------- the tests
ORDER = ['via-spacing', 'top-pad', 'through-pad', 'bottom-pad', 'Top-track', 'L3-SIG-track', 'L4-SIG-track',
         'L5-VCC3V3-track', 'Bottom-track', 'edge', 'mount-keepout', 'x3-keepout', 'analog-gate']


def screen_site(key, own):
    net, x, y = key
    fails = OrderedDict()

    def hit(name, detail):
        if name not in fails:
            fails[name] = detail

    # 1 via-spacing: hole-to-hole (AnyNet) to every other via; land-to-land (different nets) on every shared layer
    for k in near(gv, x, y):
        if k in own:
            continue
        o = vias[k]
        dc = math.hypot(o['x'] - x, o['y'] - y)
        need = R_H2H
        if H2H_DIFF and o['net'] != net and o['span'] in (THRU, ff.T34):
            need = max(need, H2H_DIFF)
        g = dc - HV - o['hole'] / 2
        if g < need - EPS:
            hit('via-spacing', dict(kind='hole', other=o['net'], span=SS[o['span']], gap=round(g, 4), need=round(need, 4)))
            break
        if o['net'] != net:
            req = max(is_sdram_rule(net, o['net'], L) for L in span_layers(o['span']))
            g = dc - RV - o['size'] / 2
            if g < req - EPS:
                hit('via-spacing', dict(kind='land', other=o['net'], span=SS[o['span']], gap=round(g, 4), need=round(req, 4)))
                break
    # 2-4 pads
    cand = [pads[k] for k in near(gp, x, y)]
    for name, side in (('top-pad', 'Top'), ('bottom-pad', 'Bottom')):
        for p in cand:
            if p['hole'] > 0 or p['layer'] != side:
                continue
            dcu = pad_cu_dist(p, side, x, y)
            dm = pad_mask_dist(p, side, x, y)
            other = p['net'] != net
            if RELAXED:
                if other and (dcu - RV < R_CLR - EPS or dm < RV - EPS):
                    hit(name, dict(pad='%s-%s' % (p['ref'], p['pad']), net=p['net'], cu_gap=round(dcu - RV, 4)))
                    break
                continue
            if dcu - RV < NOPLUG_CU - EPS:
                hit(name, dict(kind='land-to-copper', pad='%s-%s' % (p['ref'], p['pad']), net=p['net'], cu_gap=round(dcu - RV, 4)))
                break
            if dm - HV < NOPLUG_MASK - EPS:
                hit(name, dict(kind='hole-to-mask', pad='%s-%s' % (p['ref'], p['pad']), net=p['net'], mask_gap=round(dm - HV, 4)))
                break
            if other and dm < RV - EPS:
                hit(name, dict(kind='land-in-mask', pad='%s-%s' % (p['ref'], p['pad']), net=p['net']))
                break
    for p in cand:
        if p['hole'] <= 0:
            continue
        g = pad_hole_dist(p, x, y) - HV
        if g < R_H2H - EPS:
            hit('through-pad', dict(kind='hole', pad='%s-%s' % (p['ref'], p['pad']), gap=round(g, 4)))
            break
        is_npth_named = p['pad'] == '' and p['ref'] in ('X2', 'X1')
        bad = None
        for L in STACK:
            dcu = pad_cu_dist(p, L, x, y) if not (p['net'] is None and p['pad'] == '') else max(math.hypot(x - p['x'], y - p['y']) - p['hole'] / 2, 0)
            req = R_NPTH if is_npth_named else (is_sdram_rule(net, p['net'], L) if p['net'] != net else None)
            if req is not None and dcu - RV < req - EPS:
                bad = dict(kind='copper', pad='%s-%s' % (p['ref'], p['pad']), layer=L, gap=round(dcu - RV, 4), need=round(req, 4))
                break
        if bad is None and p['net'] != net and not RELAXED:
            for L in ('Top', 'Bottom'):
                if pad_mask_dist(p, L, x, y) < RV - EPS:
                    bad = dict(kind='land-in-mask', pad='%s-%s' % (p['ref'], p['pad']), layer=L)
                    break
        if bad:
            hit('through-pad', bad)
            break
    # 5 tracks of other nets, every layer
    for L in ('Top', 'L3-SIG', 'L4-SIG', 'L5-VCC3V3', 'Bottom', 'L2-GND'):
        for k in near(gt, x, y):
            t = tracks[k]
            if t['layer'] != L or t['net'] == net:
                continue
            g = seg_pt(t['x1'], t['y1'], t['x2'], t['y2'], x, y) - t['width'] / 2 - RV
            req = is_sdram_rule(net, t['net'], L)
            if g < req - EPS:
                hit(L + '-track', dict(net=t['net'], gap=round(g, 4), need=round(req, 4)))
                break
    # 6 edge (gates_x3 E; Altium has no outline rule)
    de = outline_dist(x, y) - RV
    if de < EDGE_LAND - EPS:
        hit('edge', dict(gap=round(de, 4), need=EDGE_LAND))
    # 7 mounting-hole Level 1 keep-out (outer copper, gates_x3 K)
    for (mx, my) in MOUNT:
        g = math.hypot(x - mx, y - my) - RV
        if g < MOUNT_KEEP - EPS:
            hit('mount-keepout', dict(hole=(round(mx, 2), round(my, 2)), land_dist=round(g, 4)))
            break
    # 8 X3 Bottom keep-out fills (Altium keep-out + 3 mil clearance; gate grows them 0.05)
    for fl in fills:
        if not fl['keepout'] or fl['layer'] not in ('Bottom', 'Top'):
            continue
        bx = fl['box']
        dd = math.hypot(max(bx[0] - x, 0, x - bx[2]), max(bx[1] - y, 0, y - bx[3])) - RV
        if dd < max(R_CLR, KO_GROW) - EPS:
            hit('x3-keepout', dict(fill=[round(c, 3) for c in bx], gap=round(dd, 4)))
            break
    # 9 ANALOG gate (gates_x3 A) for SD-net vias near ANALOG-IO copper and ANALOG vias near SD copper
    if ANALOG_GAP and (net in SDCARD or net in ANALOG):
        other_set = ANALOG if net in SDCARD else SDCARD
        g = 9.0
        for k in near(gt, x, y):
            t = tracks[k]
            if t['net'] in other_set:
                g = min(g, seg_pt(t['x1'], t['y1'], t['x2'], t['y2'], x, y) - t['width'] / 2 - RV)
        for k in near(gv, x, y):
            o = vias[k]
            if o['net'] in other_set:
                g = min(g, math.hypot(o['x'] - x, o['y'] - y) - o['size'] / 2 - RV)
        for p in cand:
            if p['net'] in other_set:
                g = min(g, min(pad_cu_dist(p, L, x, y) for L in ('Top', 'Bottom')) - RV)
        if g < ANALOG_GAP - EPS:
            hit('analog-gate', dict(gap=round(g, 4)))
    return fails


# ---------------------------------------------------------------- plane (L2 / L5) void and web, flag only
POUR = {'L2-GND': 'GND', 'L5-VCC3V3': 'VCC3V3'}
NECK = mil(3)    # REMOVENECKS threshold 3 mil (Polygons6)


def plane_info(key, own):
    net, x, y = key
    res = {}
    for L, pnet in POUR.items():
        if net == pnet:
            res[L] = dict(void=False)
            continue
        rv = RV + R_PLANE_THRU
        had = any(span_layers(vias[k]['span']).__contains__(L) for k in own)
        web = outline_dist(x, y) - 0.25 - rv        # pour outline is pulled back 0.25 from the board edge
        what = 'outline'
        for k in near(gv, x, y):
            if k in own:
                continue
            o = vias[k]
            if o['net'] == pnet or L not in span_layers(o['span']):
                continue
            ro = o['size'] / 2 + (R_PLANE_THRU if o['span'] == THRU else R_CLR)
            w = math.hypot(o['x'] - x, o['y'] - y) - rv - ro
            if w < web:
                web, what = w, '%s %s' % (SS[o['span']], o['net'])
        for k in near(gp, x, y):
            p = pads[k]
            if p['hole'] <= 0 or p['net'] == pnet:
                continue
            if p['net'] is None and p['pad'] == '':
                w = math.hypot(p['x'] - x, p['y'] - y) - p['hole'] / 2 - R_PLANE_NPTH - rv
            else:
                w = pad_cu_dist(p, L, x, y) - R_CLR - rv
            if w < web:
                web, what = w, 'pad %s-%s' % (p['ref'], p['pad'])
        for k in near(gt, x, y):
            t = tracks[k]
            if t['layer'] != L or t['net'] == pnet:
                continue
            w = seg_pt(t['x1'], t['y1'], t['x2'], t['y2'], x, y) - t['width'] / 2 - R_CLR - rv
            if w < web:
                web, what = w, 'track %s' % t['net']
        res[L] = dict(void=True, new_void=not had, void_d=round(2 * rv, 3), web=round(web, 4), web_to=what)
    return res


# ---------------------------------------------------------------- calibration on the existing through vias
if '--calibrate' in ARGS:
    cal = Counter()
    bad = []
    for k, v in enumerate(vias):
        if v['span'] != THRU:
            continue
        fl = screen_site((v['net'], r4(v['x']), r4(v['y'])), {k})
        for nm in fl:
            cal[nm] += 1
        if fl:
            bad.append((v['net'], r4(v['x']), r4(v['y']), dict(fl)))
    print('existing through vias', sum(1 for v in vias if v['span'] == THRU), 'failing any test', len(bad), dict(cal))
    for b3 in bad:
        print('  ', b3)
    sys.exit(0)

# ---------------------------------------------------------------- run
results = OrderedDict()
for key, own_list in sites.items():
    own = set(own_list)
    fails = screen_site(key, own)
    net, x, y = key
    results[key] = dict(
        net=net, x=x, y=y, spans=site_spans(own_list), weight=len(own_list),
        holes=sorted(round(vias[k]['hole'], 2) for k in own_list),
        fails=fails, reason=next(iter(fails)) if fails else None,
        in_u1=inbox(x, y, U1_BOX), in_u3=inbox(x, y, U3_BOX),
        power=net in ('GND', 'VCC3V3'), sdram=net in SDRAM,
        plane=plane_info(key, own))

passing = [k for k, r in results.items() if r['reason'] is None]

# conflict graph among passing sites: two new through vias need the hole-to-hole pitch (land rule is smaller)
PITCH_SAME = 2 * HV + R_H2H
PITCH_DIFF = max(PITCH_SAME, 2 * HV + (H2H_DIFF or 0), 2 * RV + R_CLR)
adj = defaultdict(set)
for a in range(len(passing)):
    for b2 in range(a + 1, len(passing)):
        ka, kb = passing[a], passing[b2]
        need = PITCH_SAME if ka[0] == kb[0] else PITCH_DIFF
        # SDRAM rule on L3/L4 between two new lands
        if ka[0] != kb[0]:
            need = max(need, 2 * RV + max(is_sdram_rule(ka[0], kb[0], L) for L in STACK))
        if math.hypot(ka[1] - kb[1], ka[2] - kb[2]) < need - EPS:
            adj[ka].add(kb)
            adj[kb].add(ka)


def mwis(nodes):
    """exact maximum-weight independent set (branch and bound) over a small component."""
    nodes = sorted(nodes, key=lambda k: (-results[k]['weight'], k))
    best = [0, []]

    def rec(i, chosen, w, banned):
        if i == len(nodes):
            if w > best[0]:
                best[0], best[1] = w, list(chosen)
            return
        if w + sum(results[k]['weight'] for k in nodes[i:] if k not in banned) <= best[0]:
            return
        k = nodes[i]
        if k not in banned:
            chosen.append(k)
            rec(i + 1, chosen, w + results[k]['weight'], banned | adj[k])
            chosen.pop()
        rec(i + 1, chosen, w, banned)
    rec(0, [], 0, frozenset())
    return best[1]


seen, comps = set(), []
for k in passing:
    if k in seen:
        continue
    stack, comp = [k], []
    seen.add(k)
    while stack:
        u = stack.pop()
        comp.append(u)
        for w in adj[u]:
            if w not in seen:
                seen.add(w)
                stack.append(w)
    comps.append(comp)
selected = []
for comp in comps:
    selected += comp if len(comp) == 1 else mwis(comp)
selected = [k for k in passing if k in set(selected)]

# ---------------------------------------------------------------- reference-plane void under other-net tracks
ADJ = {'L2-GND': ('Top', 'L3-SIG'), 'L5-VCC3V3': ('L4-SIG', 'Bottom')}


def seg_in_disk(t, cx, cy, r):
    ax, ay, bx, by = t['x1'] - cx, t['y1'] - cy, t['x2'] - cx, t['y2'] - cy
    dx, dy = bx - ax, by - ay
    a = dx * dx + dy * dy
    if a == 0 or r <= 0:
        return 0.0
    bq = 2 * (ax * dx + ay * dy)
    c = ax * ax + ay * ay - r * r
    disc = bq * bq - 4 * a * c
    if disc <= 0:
        return 0.0
    sq = math.sqrt(disc)
    t1, t2 = max((-bq - sq) / (2 * a), 0.0), min((-bq + sq) / (2 * a), 1.0)
    return max(t2 - t1, 0.0) * math.sqrt(a)


def void_under(key):
    net, x, y = key
    own = sites[key]
    rows = []
    for L, pnet in POUR.items():
        if net == pnet:
            continue
        rv = RV + R_PLANE_THRU
        r_old = max([vias[k]['size'] / 2 + R_CLR for k in own if L in span_layers(vias[k]['span'])] or [0.0])
        for k in near(gt, x, y):
            t = tracks[k]
            if t['layer'] not in ADJ[L] or t['net'] in (net, 'GND', 'VCC3V3'):
                continue
            ln = seg_in_disk(t, x, y, rv) - seg_in_disk(t, x, y, r_old)
            if ln > 1e-4:
                rows.append(dict(plane=L, layer=t['layer'], net=t['net'], length=round(ln, 4)))
    return rows


def interfaces(drop):
    c = Counter()
    for key, ks in sites.items():
        if key in drop:
            continue
        sp = set(SS[vias[k]['span']] for k in ks)
        c['Top-L2 on L2-L3'] += 'Top-L2' in sp and 'L2-L3' in sp
        c['L2-L3 on buried'] += 'L2-L3' in sp and 'L3-L4' in sp
        c['L4-L5 on buried'] += 'L4-L5' in sp and 'L3-L4' in sp
        c['L5-Bot on L4-L5'] += 'L4-L5' in sp and 'L5-Bot' in sp
        c['L2-L3+L3-L4+L4-L5 coincident'] += {'L2-L3', 'L3-L4', 'L4-L5'} <= sp
    c['laser-on-laser'] = c['Top-L2 on L2-L3'] + c['L5-Bot on L4-L5']
    c['laser-on-buried'] = c['L2-L3 on buried'] + c['L4-L5 on buried']
    return dict(c)


# ---------------------------------------------------------------- census
before = Counter(SS[v['span']] for v in vias)
removed = Counter()
for k in selected:
    for s in results[k]['spans']:
        removed[s] += 1
after = Counter(before)
for s, c in removed.items():
    after[s] -= c
after['Top-Bot'] += len(selected)
SPAN_ORDER = ['Top-Bot', 'Top-L2', 'L2-L3', 'L3-L4', 'L4-L5', 'L5-Bot']
laser_removed = sum(removed[s] for s in ('Top-L2', 'L2-L3', 'L4-L5', 'L5-Bot'))
buried_removed = removed['L3-L4']

# whole-span analysis: how many of each span sit at a passing site (before the independence step) and after selection
span_at_passing = Counter()
for k in passing:
    for s in results[k]['spans']:
        span_at_passing[s] += 1

# near misses: sites failing exactly one test
sole = Counter(next(iter(r['fails'])) for r in results.values() if len(r['fails']) == 1)
allfail = Counter(n for r in results.values() for n in r['fails'])
first = Counter(r['reason'] for r in results.values() if r['reason'])
first_ordered = OrderedDict((n, first[n]) for n in ORDER + ['L2-GND-track'] if first.get(n))
# per-span: which sites hold that span and why they fail (first reason)
span_fail = {s: Counter(r['reason'] or 'PASS' for r in results.values() if s in r['spans']) for s in SPAN_ORDER[1:]}

sel_list = []
for k in selected:
    r = results[k]
    flags = []
    if r['in_u1']:
        flags.append('U1-field')
    if r['in_u3']:
        flags.append('U3-field')
    if r['power']:
        flags.append('power-net')
    if r['sdram']:
        flags.append('SDRAM-net')
    for L, pi in r['plane'].items():
        if pi.get('void'):
            if pi['new_void']:
                flags.append('new %s void' % L.split('-')[0])
            if pi['web'] < NECK:
                flags.append('%s web %.3f<3mil (voids merge)' % (L.split('-')[0], pi['web']))
    vu = void_under(k)
    sel_list.append(dict(net=r['net'], x=r['x'], y=r['y'], old_spans=list(r['spans']), holes=r['holes'], weight=r['weight'],
                         flags=flags, plane={L: v for L, v in r['plane'].items()}, void_under_tracks=vu,
                         void_under_total=round(sum(e['length'] for e in vu), 3)))

passing_flags = Counter()
for k in passing:
    r = results[k]
    passing_flags['U1-field'] += r['in_u1']
    passing_flags['U3-field'] += r['in_u3']
    passing_flags['GND/VCC3V3'] += r['power']
    passing_flags['SDRAM net'] += r['sdram']

out = OrderedDict(
    pcb=PCB, md5=md5, mode=dict(sdram=SDRAM_MODE, h2h_diff=H2H_DIFF or None, relaxed=RELAXED),
    rules_used=dict(clearance=R_CLR, sdram_inner=R_SDRAM, sdram_clk=R_SDCLK, plane_thruvia=R_PLANE_THRU, npth=R_NPTH,
                    plane_npth=R_PLANE_NPTH, hole_to_hole=R_H2H, through_hole=TH_HOLE, through_land=TH_LAND,
                    noplug_cu=NOPLUG_CU if not RELAXED else None, noplug_mask=NOPLUG_MASK if not RELAXED else None,
                    edge_land=EDGE_LAND, mount_keep=MOUNT_KEEP, ko_grow=KO_GROW, analog_gap=ANALOG_GAP,
                    pitch_same_net=round(PITCH_SAME, 4), pitch_diff_net=round(PITCH_DIFF, 4),
                    mask_rules=[(p, sorted(r) if r else 'All', e) for p, r, e in MASK], mask_cache_mismatches=mask_mismatch,
                    u1_box=[round(c, 3) for c in U1_BOX], u3_box=[round(c, 3) for c in U3_BOX],
                    mount_holes=MOUNT, keepout_fills=[fl for fl in fills if fl['keepout']]),
    counts=dict(pads=len(pads), vias=len(vias), tracks=len(tracks), hole_pads=len(hole_pads), smd_pads=len(smd)),
    sites_total=len(sites), xy_sites=len(xy_sites), xy_with_two_nets=multi_net_xy, staggered_pairs_within_0p6=stag,
    site_weights=dict(sorted(Counter(r['weight'] for r in results.values()).items())),
    site_patterns=dict(Counter(' + '.join(r['spans']) for r in results.values()).most_common()),
    candidates=len(passing), candidate_flags=dict(passing_flags),
    interfaces_before=interfaces(set()), interfaces_after=interfaces(set(selected)),
    vip_lasers_removed=0,
    min_pitch_selected=round(min([math.hypot(a[1] - b3[1], a[2] - b3[2]) for i3, a in enumerate(selected) for b3 in selected[i3 + 1:]] or [0]), 4),
    plane_merge_sites=sum(1 for k in selected if any(v.get('void') and v['web'] < NECK for v in results[k]['plane'].values())),
    void_under_tracks_total=round(sum(e['length'] for k in selected for e in void_under(k)), 3),
    conflict_edges=sum(len(v) for v in adj.values()) // 2, conflict_components=sum(1 for c in comps if len(c) > 1),
    selected_sites=len(selected), selected_weights=dict(sorted(Counter(results[k]['weight'] for k in selected).items())),
    via_objects_removed=sum(removed.values()), net_via_reduction=sum(removed.values()) - len(selected),
    laser_records_removed=laser_removed, buried_removed=buried_removed, through_added=len(selected),
    census_before={s: before[s] for s in SPAN_ORDER}, census_after={s: after[s] for s in SPAN_ORDER},
    total_before=sum(before.values()), total_after=sum(after.values()),
    span_vias_at_passing_sites={s: span_at_passing[s] for s in SPAN_ORDER[1:]},
    rejected_first_reason=first_ordered, rejected_all_reasons=dict(allfail.most_common()),
    rejected_sole_reason=dict(sole.most_common()),
    per_span_first_reason={s: dict(c.most_common()) for s, c in span_fail.items()},
    selected=sel_list,
    passing_not_selected=[dict(net=k[0], x=k[1], y=k[2], spans=results[k]['spans'], conflicts=[(c[0], c[1], c[2]) for c in adj[k]])
                          for k in passing if k not in set(selected)],
    sole_reason_sites=[dict(net=r['net'], x=r['x'], y=r['y'], spans=r['spans'], reason=r['reason'], detail=r['fails'][r['reason']],
                            u1=r['in_u1'], u3=r['in_u3']) for r in results.values() if len(r['fails']) == 1],
    sites=[dict(net=r['net'], x=r['x'], y=r['y'], spans=r['spans'], holes=r['holes'], reason=r['reason'],
                fails=r['fails'], u1=r['in_u1'], u3=r['in_u3']) for r in results.values()],
)
with open(OUT, 'w', encoding='utf-8') as h:
    json.dump(out, h, indent=1, default=str)
for k in ('md5', 'mode', 'counts', 'sites_total', 'xy_sites', 'xy_with_two_nets', 'staggered_pairs_within_0p6', 'site_weights',
          'candidates', 'candidate_flags', 'interfaces_before', 'interfaces_after', 'min_pitch_selected', 'plane_merge_sites',
          'void_under_tracks_total', 'conflict_edges', 'selected_sites', 'selected_weights', 'via_objects_removed',
          'net_via_reduction', 'laser_records_removed', 'buried_removed', 'through_added', 'census_before', 'census_after',
          'total_before', 'total_after', 'span_vias_at_passing_sites', 'rejected_first_reason', 'rejected_all_reasons',
          'rejected_sole_reason'):
    print(k, '=', json.dumps(out[k], default=str))
print('rules_used', json.dumps({k: v for k, v in out['rules_used'].items() if k not in ('keepout_fills',)}, default=str))
print('selected:')
for s in sel_list:
    print('  %-14s (%.4f, %.4f) %s w%d %s void-under %.3f %s' % (s['net'], s['x'], s['y'], '+'.join(s['old_spans']), s['weight'], s['flags'],
          s['void_under_total'], [(e['layer'], e['net'], e['length']) for e in s['void_under_tracks']]))
