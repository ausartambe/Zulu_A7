"""Own checks of the merged four-hole delta PORTED TO REV 1 (Asar Feather Rev 1, board f1c7daee), independent of the
gate tools' blind spots. Rev 1 copy of Rev_2/tools/route/mount_fix/checks.py (2026-12-02, made by
work/port_checks.py): the same checks, with
  * the gate libraries (body_check, route_conn, router, hole_gate, pad_gate) read-only from Rev_2/tools -- the
    corrected 2026-11-30 set; body_check / route_conn are byte-identical in Rev_1/tools, router differs only by the
    Rev 2 SDRAM-Dn names (absent on Rev 1), Rev_1 hole_gate lacks pad_hole_gap (same-net PTH drills, X1 slots);
  * mask expansions, sliver and silk clearances read from the REV 1 PcbDoc Rules6 (pad_gate.read_rules /
    mask_rules; Rev 1 has no SolderMaskExpansion_SeriesR) instead of the Rev 2 hard-coded table;
  * the Rev 1 base / comps / silk through the local build.py (BOARD, COMPS) -- since the 2026-12-02 apply, the
    pre-apply copies backups/asar_feather.PcbDoc.pre-mount-fix and comps_base.json, md5-asserted against build.MD5.


    python checks.py            (plain python; reads this folder's merged files, writes keepout.txt; read-only otherwise)

  K  Level 1 keepout, all four holes, both outer sides: no outer copper (pad, via land, track; masked or bare) and no
     body (body_check model, nominal AND maximum tolerance) within r 2.50 of the hole centre; everything within r 2.9
     is listed in keepout.txt, before and after.  Outer copper arcs / fills / regions are counted from the PcbDoc.
  N  NPTH: every copper object on every layer >= 0.25 from each NPTH edge, minimum per hole (base and after).
  X  the four regions do not interact: no object removed twice, no part moved twice, minimum distance between any
     changed copper of one hole and any changed copper of another on a shared layer, region boxes.
  C  exact clearance of every NEW track / via and every MOVED pad against all other-net copper on each shared layer
     (rule 0.0762; SDRAM 0.10 / SDRAM-CLK 0.20 on L3/L4 via router.clearance), pads as their extent boxes.
  E  board edge: changed copper >= 0.30 from the outline, the r 2.54 corner arcs included (exact).
  H  new via holes >= 0.24 from every PTH/NPTH drill (same net too) and every via hole sharing a dielectric.
  D  dangling track ends (an end that touches no same-net copper on its layer): base vs after, new ones fail.
  P  netlist: (ref, pad) -> net identical; every net one island (route_conn), 0 opens; floating copper is float_gate's.
  V  via types (size / hole / span) and track widths: every new one already used on the board (widths by the net);
     Altium Width rule minimums (Rules6) for the new tracks; off-45 segments added.
  M  mask: moved pads' openings vs every other pad opening (sliver >= 0.10, per-component expansions from Rules6),
     new via lands vs other-net pad openings (tented lands, reported).
  S  silk: the moved free text and every moved owned primitive vs exposed pad copper (>= 0.254, Rules6
     SilkToSolderMask to exposed copper) and vs other printing silk (>= 0.254, text as ink boxes).
  L  laser / through / buried counts (mark_microvias classes).
Exit 1 if anything fails."""
import collections
import json
import math
import os
import sys

sys.dont_write_bytecode = True
HERE = os.path.dirname(os.path.abspath(__file__))
T = os.path.normpath(os.path.join(HERE, '..', '..'))                                   # Rev_1/tools
T2 = os.path.normpath(os.path.join(T, '..', '..', 'Rev_2', 'tools'))                   # Rev_2/tools (gate libraries)
sys.path.insert(0, T2)
sys.path.insert(0, HERE)
import body_check  # noqa: E402
import route_conn as RC  # noqa: E402
import router as R  # noqa: E402
import silk_decode  # noqa: E402
import build  # noqa: E402  (span, tkey, vkey, via_kind)
import pad_gate as PG  # noqa: E402  (Rules6 reader, Rev_2/tools)
assert os.path.dirname(os.path.abspath(R.__file__)) == T2 and os.path.dirname(os.path.abspath(build.__file__)) == HERE

R.CLEAR = 0.0762
# 2026-12-02 review (T4, Rev 2 review fix #6 ported): the delta is applied (board 8a6e6844, 15:16:10), so the live
# PcbDoc and body_gate/comps.json (rewritten 18:40 by the release body gate, bd2a09b4) now describe the AFTER board.
# The 15:16 re-run against them put U10's new rotation at its old XY into the B Top BEFORE body cell and the moved
# U4 / C11 into C Top's. The BEFORE side is therefore pinned to the pre-apply copies, md5 asserted:
# backups/asar_feather.PcbDoc.pre-mount-fix (f1c7daee) and comps_base.json (1e66fbc9, a copy of the 14:20 KiCad
# re-read work/comps_reread.json, byte-identical to the pre-apply body_gate/comps.json; gates.sh step 0b would
# overwrite the work/ copy, so it is not used here).
BOARD = os.path.normpath(os.path.join(HERE, '..', '..', '..', 'backups', 'asar_feather.PcbDoc.pre-mount-fix'))
COMPS_BASE = os.path.join(HERE, 'comps_base.json')
for _path, _want in ((BOARD, build.MD5[build.BOARD]), (COMPS_BASE, build.MD5[build.COMPS])):
    if build.md5(_path) != _want:
        sys.exit('checks.py: %s md5 %s, expected the pre-apply %s' % (_path, build.md5(_path), _want))
STACK = build.STACK
OUTER = ('Top Layer', 'Bottom Layer')
HOLES = {'A': (2.54, 2.54), 'B': (2.54, 20.32), 'C': (48.26, 2.54), 'D': (48.26, 20.32)}
NPTH_R = 1.25
CORNER_R = 2.54
W, H = 50.8, 22.86
KEEP, PREF, LIST = 2.50, 2.60, 2.90
RULES = PG.read_rules(BOARD)                                    # the Rev 1 PcbDoc's Rules6
EXP, SLIVER, _scope = PG.mask_rules(RULES)


def _rule(kind, field):
    v = [PG.to_mm(r[field]) for r in RULES if r.get('RULEKIND') == kind and r.get('ENABLED') == 'TRUE']
    assert len(v) == 1, (kind, v)
    return v[0]


SILK_CU = _rule('SilkToSolderMaskClearance', 'MINSILKSCREENTOMASKGAP')
SILK_SILK = _rule('SilkToSilkClearance', 'SILKTOSILKCLEARANCE')
MASK_DEF = PG.expansion(EXP, '__no_such_part__')                 # the 'All' rule
print('Rev 1 Rules6: mask expansions %s, sliver %.4f, silk-to-exposed-copper %.4f, silk-to-silk %.4f' % (
    [(p, sorted(r) if r else 'All', round(e, 4)) for p, r, e in EXP], SLIVER, SILK_CU, SILK_SILK))
ADV, INK = {'1': 5 / 6, 'I': 5 / 6}, {'1': 1 / 3, 'I': 1 / 3}      # board_pictures.ink_width tables
FAIL = []


def fail(msg):
    FAIL.append(msg)
    print('  FAIL ' + msg)


def load(n):
    return json.load(open(os.path.join(HERE, n)))


base, MP, P = load('model_base.json'), load('model_parts.json'), load('model_placed.json')
plan, parts, silk = load('plan.json'), load('parts.json'), load('silk.json')
comps_after = load('comps_after.json')
comps_base = json.load(open(COMPS_BASE))
moved = {p['ref']: p for p in parts}
hole_of = {p['ref']: p['hole'] for p in parts}
span = build.span


# ---------------------------------------------------------------- geometry helpers
def seg_d(s, x, y):
    return RC.seg_dist(s[0], s[1], s[2], s[3], x, y)


def pad_box(p, grow=0.0):
    return (p['x'] - p['w'] / 2 - grow, p['y'] - p['h'] / 2 - grow, p['x'] + p['w'] / 2 + grow, p['y'] + p['h'] / 2 + grow)


def box_box(a, b):
    dx = max(a[0] - b[2], b[0] - a[2], 0)
    dy = max(a[1] - b[3], b[1] - a[3], 0)
    if a[0] < b[2] and b[0] < a[2] and a[1] < b[3] and b[1] < a[3]:
        return -min(a[2] - b[0], b[2] - a[0], a[3] - b[1], b[3] - a[1])
    return math.hypot(dx, dy)


def pt_box(x, y, b):
    return math.hypot(max(b[0] - x, x - b[2], 0), max(b[1] - y, y - b[3], 0))


def seg_box(s, b):
    p = {'x': (b[0] + b[2]) / 2, 'y': (b[1] + b[3]) / 2, 'w': b[2] - b[0], 'h': b[3] - b[1], 'shape': 'rect', 'ref': ''}
    return RC.pad_seg(p, s)


def pad_layers(p):
    return p['layers'] or (list(STACK) if p['drill'] > 0 else [])


def obj_gap(a, b):
    """copper gap between two model objects ('p'|'t'|'v', obj)"""
    ka, oa = a
    kb, ob = b
    if ka == 'p' and kb == 'p':
        if RC.pad_round(oa) or RC.pad_round(ob):
            ra = min(oa['w'], oa['h']) / 2 if RC.pad_round(oa) else None
            if ra is not None:
                return RC.pad_point(ob, oa['x'], oa['y']) - ra
            return RC.pad_point(oa, ob['x'], ob['y']) - min(ob['w'], ob['h']) / 2
        return box_box(pad_box(oa), pad_box(ob))
    if ka != 'p' and kb == 'p':
        return obj_gap(b, a)
    if ka == 'p':
        if kb == 't':
            return RC.pad_seg(oa, (ob['x1'], ob['y1'], ob['x2'], ob['y2'])) - ob['w'] / 2
        return RC.pad_point(oa, ob['x'], ob['y']) - ob['size'] / 2
    if ka == 't' and kb == 't':
        return RC.seg_seg((oa['x1'], oa['y1'], oa['x2'], oa['y2']), (ob['x1'], ob['y1'], ob['x2'], ob['y2'])) - \
            oa['w'] / 2 - ob['w'] / 2
    if ka == 'v' and kb == 'v':
        return math.hypot(oa['x'] - ob['x'], oa['y'] - ob['y']) - oa['size'] / 2 - ob['size'] / 2
    t, v = (oa, ob) if ka == 't' else (ob, oa)
    return seg_d((t['x1'], t['y1'], t['x2'], t['y2']), v['x'], v['y']) - t['w'] / 2 - v['size'] / 2


def layers_of(kind, o):
    return pad_layers(o) if kind == 'p' else ([o['layer']] if kind == 't' else span(o))


def bbox(kind, o):
    if kind == 'p':
        return pad_box(o)
    if kind == 't':
        r = o['w'] / 2
        return (min(o['x1'], o['x2']) - r, min(o['y1'], o['y2']) - r, max(o['x1'], o['x2']) + r, max(o['y1'], o['y2']) + r)
    r = o['size'] / 2
    return (o['x'] - r, o['y'] - r, o['x'] + r, o['y'] + r)


def edge_dist(x, y):
    """distance from a point inside the outline to the board edge (rectangle with r 2.54 corner arcs on the holes)"""
    for hx, hy in HOLES.values():
        if (x - hx) * (1 if hx > W / 2 else -1) > 0 and (y - hy) * (1 if hy > H / 2 else -1) > 0:
            return CORNER_R - math.hypot(x - hx, y - hy)
    return min(x, y, W - x, H - y)


def obj_edge(kind, o):
    if kind == 'v':
        return edge_dist(o['x'], o['y']) - o['size'] / 2
    if kind == 't':
        n = max(2, int(math.hypot(o['x2'] - o['x1'], o['y2'] - o['y1']) / 0.01))
        return min(edge_dist(o['x1'] + (o['x2'] - o['x1']) * i / n, o['y1'] + (o['y2'] - o['y1']) * i / n)
                   for i in range(n + 1)) - o['w'] / 2
    b = pad_box(o)
    return min(edge_dist(x, y) for x in (b[0], b[2]) for y in (b[1], b[3]))


def hole_dist(kind, o, hx, hy):
    """distance from the hole CENTRE to the object's copper"""
    if kind == 'p':
        return RC.pad_point(o, hx, hy)
    if kind == 't':
        return max(0.0, seg_d((o['x1'], o['y1'], o['x2'], o['y2']), hx, hy) - o['w'] / 2)
    return max(0.0, math.hypot(o['x'] - hx, o['y'] - hy) - o['size'] / 2)


def items(M, layer=None):
    for p in M['pads']:
        if layer is None or layer in pad_layers(p):
            yield 'p', p
    for t in M['tracks']:
        if layer is None or t['layer'] == layer:
            yield 't', t
    for v in M['vias']:
        if layer is None or layer in v['span']:
            yield 'v', v


def name(kind, o):
    if kind == 'p':
        return 'pad %s-%s %s' % (o['ref'], o['pad'], o['net'] or '(no net)')
    if kind == 't':
        return 'track %s %s w%.4g (%.3f,%.3f)-(%.3f,%.3f)' % (o['net'], o['layer'], o['w'], o['x1'], o['y1'], o['x2'], o['y2'])
    return 'via %s (%.3f,%.3f) %.2f/%.2f %s-%s' % (o['net'], o['x'], o['y'], o['size'], o['hole'], o['span'][0], o['span'][-1])


def mask_e(ref):
    return PG.expansion(EXP, ref)


# ---------------------------------------------------------------- changed objects
bt = collections.Counter(build.tkey(t) for t in base['tracks'])
bv = collections.Counter(build.vkey(v) for v in base['vias'])
new_t = [t for t in P['tracks'] if bt[build.tkey(t)] == 0]
new_v = [v for v in P['vias'] if bv[build.vkey(v)] == 0]
assert len(new_t) == len(plan['tracks']) and len(new_v) == len(plan['vias']), (len(new_t), len(new_v))
moved_pads = [p for p in P['pads'] if p['ref'] in moved]
CHANGED = [('t', t) for t in new_t] + [('v', v) for v in new_v] + [('p', p) for p in moved_pads]


def hole_tag(kind, o):
    if kind == 'p':
        return hole_of[o['ref']]
    x, y = (o['x'], o['y']) if kind == 'v' else ((o['x1'] + o['x2']) / 2, (o['y1'] + o['y2']) / 2)
    return min(HOLES, key=lambda h: math.hypot(HOLES[h][0] - x, HOLES[h][1] - y))


# ================================================================ K keepout
def outer_regions():
    d = silk_decode.load(BOARD)
    n = collections.Counter()
    for stream, nsub in (('Arcs6/Data', 1), ('Fills6/Data', 1), ('Regions6/Data', 2), ('ShapeBasedRegions6/Data', 2)):
        try:
            recs = silk_decode.split_bin(d[stream], nsub)
        except Exception:     # noqa: BLE001  (record layout differs: count by layer byte only where it parses)
            recs = []
        for _, subs in recs:
            if subs[0] and subs[0][0] in (1, 32):
                n[stream.split('6')[0] + (' Top' if subs[0][0] == 1 else ' Bottom')] += 1
    return n


def keepout(M, comps, tag, out):
    parts_b = body_check.build(M, comps)
    res = {}
    for hname, (hx, hy) in HOLES.items():
        for side, layer in (('Top', 'Top Layer'), ('Bottom', 'Bottom Layer')):
            rows = []
            cmin = (99.0, '')
            for kind, o in items(M, layer):
                if kind == 'p' and o['ref'] == 'X2' and o['pad'] == '':
                    continue                                   # the NPTH holes themselves
                d = hole_dist(kind, o, hx, hy)
                cmin = min(cmin, (d, name(kind, o)))
                if d < LIST:
                    extra = ''
                    if kind == 'p' and not o['drill']:
                        extra = ' (mask opening %.4f)' % max(0.0, RC.pad_point(dict(o, w=o['w'] + 2 * mask_e(o['ref']),
                                                                                     h=o['h'] + 2 * mask_e(o['ref'])), hx, hy))
                    rows.append((d, 'copper', name(kind, o) + extra))
            bmin = {'nom': 99.0, 'max': 99.0}
            for ref, pt in parts_b[side].items():
                for key, lab in (('body', 'nom'), ('bodyt', 'max')):
                    for b in pt[key]:
                        d = pt_box(hx, hy, b)
                        bmin[lab] = min(bmin[lab], d)
                        if d < LIST:
                            rows.append((d, 'body ' + lab, '%s body (%.3f,%.3f)-(%.3f,%.3f)' % ((ref,) + tuple(b))))
            rows.sort()
            res[(hname, side)] = (cmin[0], bmin['nom'], bmin['max'], rows)
            out.append('--- %s hole %s (%.2f, %.2f) %s: min copper %.4f (%s), min body nominal %.4f / max %.4f' % (
                tag, hname, hx, hy, side, cmin[0], cmin[1], bmin['nom'], bmin['max']))
            for d, what, s in rows:
                out.append('    %.4f  %-9s %s' % (d, what, s))
    return res


print('== K Level 1 keepout (r %.2f; preference %.2f; listing r %.2f -> keepout.txt)' % (KEEP, PREF, LIST))
oreg = outer_regions()
print('  outer-layer copper arcs / fills / regions in the PcbDoc: %s' % (dict(oreg) or 'none'))
if oreg:
    fail('outer copper arcs/fills/regions exist: %s (not modelled here)' % dict(oreg))
KO = []
kb = keepout(base, comps_base, 'BEFORE', KO)
ka = keepout(P, comps_after, 'AFTER', KO)
summary = ['=== Level 1 keepout summary (r from the hole centre; copper = any outer copper, bodies = body_check boxes)',
           '%-5s %-7s %-34s %-34s' % ('hole', 'side', 'before: copper / body nom / max', 'after: copper / body nom / max')]
for (h, s), (c, bn, bm, _) in sorted(ka.items()):
    c0, bn0, bm0, _ = kb[(h, s)]
    summary.append('%-5s %-7s %8.4f / %7.4f / %7.4f        %8.4f / %7.4f / %7.4f   %s' % (
        h, s, c0, bn0, bm0, c, bn, bm, 'PASS' if min(c, bn, bm) >= KEEP - 1e-9 else 'FAIL'))
    if min(c, bn, bm) < KEEP - 1e-9:
        fail('hole %s %s: copper %.4f body %.4f/%.4f inside r %.2f' % (h, s, c, bn, bm, KEEP))
    if c < PREF:
        print('  note: hole %s %s nearest copper %.4f is inside the %.2f preference' % (h, s, c, PREF))
for line in summary:
    print('  ' + line)
with open(os.path.join(HERE, 'keepout.txt'), 'w', newline='\n') as f:
    f.write('Level 1 keepout, merged four-hole delta ported to Asar Feather Rev 1. Written by checks.py.\n')
    f.write('BEFORE = board f1c7daee (backups/asar_feather.PcbDoc.pre-mount-fix) with comps_base.json (1e66fbc9,\n'
            'the pre-apply body_gate/comps.json). AFTER = model_placed.json with comps_after.json. APPLIED 2026-12-02 as\n'
            'board 8a6e6844: its pads, tracks and vias match model_placed.json (compare_saved MATCH) and its components\n'
            'match comps_after.json (comps_saved_8a6e6844.json, 185 parts), so the AFTER columns hold for the saved board.\n')
    f.write('Distances are from the hole centre to the object (pads as their extent boxes; bodies from body_check.build;\n'
            'X2 housings are the stock Feather headers, nominal; at the header length tolerance they reach r 2.39).\n\n')
    f.write('\n'.join(summary) + '\n\n' + '\n'.join(KO) + '\n')

# ================================================================ N npth
print('== N NPTH clearance (every layer, >= 0.25 from the hole edge), minimum per hole')
for tag, M in (('base', base), ('after', P)):
    mins = {}
    for hname, (hx, hy) in HOLES.items():
        best = (99.0, '')
        for kind, o in items(M):
            if kind == 'p' and o['ref'] == 'X2' and o['pad'] == '':
                continue
            if kind == 'p' and not o.get('drill') and o['ref'] in ('U1', 'U3'):
                d = math.hypot(o['x'] - hx, o['y'] - hy) - min(o['w'], o['h']) / 2
            else:
                d = hole_dist(kind, o, hx, hy)
            d -= NPTH_R
            if d < best[0]:
                best = (d, name(kind, o))
        mins[hname] = best
        if tag == 'after' and best[0] < 0.25 - 1e-9:
            fail('NPTH %s: %.4f %s' % (hname, best[0], best[1]))
    print('  %-5s ' % tag + '  '.join('%s %.4f (%s)' % (h, d, s) for h, (d, s) in sorted(mins.items())))

# ================================================================ X interaction
print('== X region interaction')
rk = collections.Counter(json.dumps(o, sort_keys=True) for o in plan['remove'] + plan['remove_vias'])
print('  objects removed twice: %d; parts moved twice: %d' % (sum(1 for n in rk.values() if n > 1),
                                                            len(parts) - len(moved)))
if any(n > 1 for n in rk.values()) or len(parts) != len(moved):
    fail('double removal or double move')
by_h = collections.defaultdict(list)
for kind, o in CHANGED:
    by_h[hole_tag(kind, o)].append((kind, o))
removed = [('t', t) for t in plan['remove']] + [('v', dict(v)) for v in plan['remove_vias']]
for kind, o in removed:
    by_h[hole_tag(kind, o)].append((kind, o))
reg = {}
for h, L in sorted(by_h.items()):
    bs = [bbox(k, o) for k, o in L]
    reg[h] = (min(b[0] for b in bs), min(b[1] for b in bs), max(b[2] for b in bs), max(b[3] for b in bs))
    print('  hole %s changed-copper box x %.3f..%.3f y %.3f..%.3f (%d objects)' % (h, reg[h][0], reg[h][2], reg[h][1],
                                                                                 reg[h][3], len(L)))
hs = sorted(by_h)
for i, a in enumerate(hs):
    for b in hs[i + 1:]:
        bb = box_box(reg[a], reg[b])
        mind = 99.0
        if bb < 3.0:
            for k1, o1 in by_h[a]:
                for k2, o2 in by_h[b]:
                    if set(layers_of(k1, o1)) & set(layers_of(k2, o2)):
                        mind = min(mind, obj_gap((k1, o1), (k2, o2)))
        print('  %s <-> %s: region boxes %.3f apart%s' % (a, b, bb, '' if mind == 99.0 else ', changed copper %.4f' % mind))
        if bb < 1.0:
            fail('regions %s and %s within 1 mm' % (a, b))

# ================================================================ C clearance
print('== C clearance of every new track / via and moved pad vs other-net copper (exact segments, pad boxes)')
cache = {l: list(items(P, l)) for l in STACK}
worst = []
nbad = 0
for kind, o in CHANGED:
    for l in layers_of(kind, o):
        b0 = bbox(kind, o)
        for k2, o2 in cache[l]:
            if o2 is o:
                continue
            n1, n2 = o['net'], o2['net']
            if n1 and n1 == n2:
                continue
            if kind == 'p' and k2 == 'p' and o2['ref'] == o['ref']:
                continue                                  # pad-to-pad inside one footprint: footprint geometry
            b2 = bbox(k2, o2)
            if box_box(b0, b2) > 0.5:
                continue
            g = obj_gap((kind, o), (k2, o2))
            rule = max(R.clearance(n1 or '', l), R.clearance(n2 or '', l))
            if k2 == 'p' and o2['ref'] in ('X1', 'X2') and o2['pad'] == '':
                rule = max(rule, 0.25)                    # Clearance_NPTH_Track (9.84 mil)
            worst.append((g - rule, g, rule, l, name(kind, o), name(k2, o2)))
            if g < rule - 1e-4:
                nbad += 1
                fail('clearance %.4f < %.4f on %s: %s | %s' % (g, rule, l, name(kind, o), name(k2, o2)))
worst.sort()
print('  %d changed objects, %d pairs within 0.5 mm, %d violations; tightest margins:' % (len(CHANGED), len(worst), nbad))
for m, g, rule, l, a, b in worst[:8]:
    print('    gap %.4f (rule %.4f) %s: %s | %s' % (g, rule, l, a, b))

# ================================================================ E edge
print('== E board edge (outline: 50.8 x 22.86 rectangle with r 2.54 corner arcs centred on the holes)')
e_min = min((obj_edge(k, o), name(k, o)) for k, o in CHANGED if k != 'p' or o['layers'])
print('  changed copper minimum %.4f (%s)' % e_min)
if e_min[0] < R.EDGE - 1e-4:
    fail('edge %.4f %s' % e_min)

# ================================================================ H holes
print('== H new via holes vs PTH/NPTH drills (same net too) and vias sharing a dielectric (>= 0.24)')
import hole_gate as HG  # noqa: E402
h_min = (99.0, '')
for v in new_v:
    for p in P['pads']:
        if p['drill'] > 0:
            d = HG.pad_hole_gap(p, v['x'], v['y'], v['hole'] / 2)
            h_min = min(h_min, (d, '%s vs %s-%s drill' % (name('v', v), p['ref'], p['pad'])))
    for o in P['vias']:
        if o is v or not (HG.dielectrics(o) & HG.dielectrics(v)):
            continue
        if math.hypot(o['x'] - v['x'], o['y'] - v['y']) < 1e-6:
            continue
        d = math.hypot(o['x'] - v['x'], o['y'] - v['y']) - o['hole'] / 2 - v['hole'] / 2
        h_min = min(h_min, (d, '%s vs %s' % (name('v', v), name('v', o))))
print('  minimum %.4f (%s)' % h_min)
if h_min[0] < 0.24 - 1e-4:
    fail('hole-hole %.4f %s' % h_min)
# stacks at one point: two vias at the same point must share at most one end layer (no common dielectric)
pts = collections.defaultdict(list)
for v in P['vias']:
    pts[(round(v['x'], 4), round(v['y'], 4))].append(v)
for v in new_v:
    for o in pts[(round(v['x'], 4), round(v['y'], 4))]:
        if o is not v and HG.dielectrics(o) & HG.dielectrics(v):
            fail('stacked vias share a dielectric: %s | %s' % (name('v', v), name('v', o)))

# ================================================================ D dangling ends
print('== D dangling track ends (end touches no same-net copper on its layer)')


def dangling(M):
    out = set()
    bynl = collections.defaultdict(list)
    for kind, o in items(M):
        for l in layers_of(kind, o):
            bynl[(o['net'], l)].append((kind, o))
    for t in M['tracks']:
        for x, y in ((t['x1'], t['y1']), (t['x2'], t['y2'])):
            ok = False
            for kind, o in bynl[(t['net'], t['layer'])]:
                if o is t:
                    continue
                if kind == 'p':
                    ok = RC.pad_point(o, x, y) <= 1e-4
                elif kind == 'v':
                    ok = math.hypot(o['x'] - x, o['y'] - y) <= o['size'] / 2 + 1e-4
                else:
                    ok = seg_d((o['x1'], o['y1'], o['x2'], o['y2']), x, y) <= o['w'] / 2 + 1e-4
                if ok:
                    break
            if not ok:
                out.add((t['net'], t['layer'], round(x, 4), round(y, 4)))
    return out


db, da = dangling(base), dangling(P)
print('  base %d, after %d, new %d' % (len(db), len(da), len(da - db)))
for x in sorted(da - db):
    fail('new dangling end %s' % (x,))

# ================================================================ P netlist
print('== P netlist and islands')
pn_b = collections.Counter((p['ref'], p['pad'], p['net']) for p in base['pads'])
pn_a = collections.Counter((p['ref'], p['pad'], p['net']) for p in P['pads'])
print('  (ref, pad, net) identical: %s (%d pads)' % (pn_b == pn_a, sum(pn_a.values())))
if pn_b != pn_a:
    fail('pad-net map changed')
for tag, M in (('base', base), ('after', P)):
    oc = RC.open_count(RC.islands(M))
    print('  %-5s open connections %d on %d nets %s' % (tag, sum(oc.values()), len(oc), sorted(oc)[:6]))
    if tag == 'after' and oc:
        fail('opens after: %s' % oc)
isl = RC.islands(P)
for net in sorted({p['net'] for p in moved_pads if p['net']} | {t['net'] for t in new_t} | {v['net'] for v in new_v}):
    print('    %-14s islands %d' % (net, len(isl.get(net, []))))

# ================================================================ V via types, widths, 45
print('== V via types, widths, Altium Width minimums, off-45')
vt = {(round(v['size'], 4), round(v['hole'], 4), tuple(v['span'])) for v in base['vias']}
for v in new_v:
    if (round(v['size'], 4), round(v['hole'], 4), tuple(v['span'])) not in vt:
        fail('new via type %s' % name('v', v))
bw = collections.defaultdict(set)
for t in base['tracks']:
    bw[t['net']].add(round(t['w'], 4))
RULE_MIN = {'VU': 0.2, 'USB5V0': 0.2, 'VBATT': 0.2}             # Width_PWR_U8 7.874 mil, all layers
for t in new_t:
    if round(t['w'], 4) not in bw[t['net']]:
        fail('width %.4f not used by %s' % (t['w'], t['net']))
    mn = RULE_MIN.get(t['net'], 0.0762)
    if t['net'] == 'VCC3V3':
        mn = 1.05 if t['layer'] in ('L3-SIG', 'L4-SIG') else 0.0762   # Width_PWR_VCC3V3 MIDLAYER1/2 min 41.34 mil
    if t['net'] == 'VCC1V0':
        mn = 0.30 if t['layer'] in ('L3-SIG', 'L4-SIG') else 0.15
    if t['w'] < mn - 1e-4:
        fail('Altium width %s %s %.4f < %.4f' % (t['net'], t['layer'], t['w'], mn))
def is_off45(t):
    a = math.degrees(math.atan2(t['y2'] - t['y1'], t['x2'] - t['x1'])) % 45
    return min(a, 45 - a) > 0.5 and math.hypot(t['x2'] - t['x1'], t['y2'] - t['y1']) > 0.01


off45 = [name('t', t) for t in new_t if is_off45(t)]
off45_rm = sum(1 for t in plan['remove'] if is_off45(t))
print('  new via types all on the board: %s; widths all used by their nets' % (not any('via type' in f for f in FAIL)))
print('  off-45 segments (informational; RoutingCorners is not a DRC rule): base %d, removed %d, added %d -> after %d' % (
    sum(1 for t in base['tracks'] if is_off45(t)), off45_rm, len(off45), sum(1 for t in P['tracks'] if is_off45(t))))
for n_ in off45:
    print('    added off-45: ' + n_)

# ================================================================ M mask
print('== M mask: moved pad openings vs other openings (sliver >= %.2f), new via lands vs other-net openings' % SLIVER)
web = []
for p in moved_pads:
    if p['drill']:
        continue
    e1 = mask_e(p['ref'])
    for q in P['pads']:
        if q is p or (q['ref'] == p['ref']) or q['drill'] > 0 and not q['plated'] and q['ref'] == 'X2':
            continue
        if not set(pad_layers(p)) & set(pad_layers(q)) & set(OUTER):
            continue
        e2 = mask_e(q['ref'])
        g = box_box(pad_box(p, e1), pad_box(q, e2)) if not RC.pad_round(q) else \
            RC.pad_point(dict(p, w=p['w'] + 2 * e1, h=p['h'] + 2 * e1), q['x'], q['y']) - min(q['w'], q['h']) / 2 - e2
        if g < 0.5:
            web.append((g, p['ref'] + '-' + p['pad'], q['ref'] + '-' + q['pad'], p['net'] == q['net']))
web.sort()
bad = [w for w in web if 0 < w[0] < SLIVER - 1e-4]
print('  minimum webs: %s' % ', '.join('%.4f %s|%s%s' % (g, a, b, ' same-net' if s else '') for g, a, b, s in web[:5]))
for g, a, b, s in bad:
    fail('mask sliver %.4f %s | %s' % (g, a, b))
lm = (99.0, '')
for v in new_v:
    for l in set(v['span']) & set(OUTER):
        for q in P['pads']:
            if l in pad_layers(q) and q['net'] != v['net'] and not q['drill']:
                g = RC.pad_point(dict(q, w=q['w'] + 2 * mask_e(q['ref']), h=q['h'] + 2 * mask_e(q['ref'])), v['x'], v['y']) - \
                    v['size'] / 2
                lm = min(lm, (g, '%s vs %s-%s opening' % (name('v', v), q['ref'], q['pad'])))
print('  new tented via land to the nearest other-net pad opening: %.4f (%s)' % lm)

# ================================================================ S silk
print('== S silk (moved free text and owned primitives vs exposed pad copper >= %.3f and other silk >= %.3f)' % (
    SILK_CU, SILK_SILK))
SB = silk_decode.decode(BOARD)


def ink_box(t):
    s, h = t['text'], t['h']
    w = (sum(ADV.get(c, 1.0) for c in s[:-1]) + INK.get(s[-1], 2 / 3)) * h
    e, x, y = t['stroke'] / 2, t['x'], t['y']
    r = int(round(t['rot'])) % 360
    return {0: (x - e, y - e, x + w + e, y + h + e), 90: (x - h - e, y - e, x + e, y + w + e),
            180: (x - w - e, y - h - e, x + e, y + e), 270: (x - e, y - w - e, x + h + e, y + e)}[r]


def prim_box(kind, g):
    if kind == 'arc':
        r = g['r'] + g['w'] / 2
        return (g['x'] - r, g['y'] - r, g['x'] + r, g['y'] + r)
    if kind == 'track':
        r = g['w'] / 2
        return (min(g['x1'], g['x2']) - r, min(g['y1'], g['y2']) - r, max(g['x1'], g['x2']) + r, max(g['y1'], g['y2']) + r)
    return ink_box(g)


shows = {r: c for r, c in SB['comps'].items()}
after_silk = []
moves = {json.dumps(s['old'], sort_keys=True): s for s in silk if s['op'] == 'move'}
for kind, L in (('arc', SB['arcs']), ('track', SB['tracks']), ('text', SB['texts'])):
    for o in L:
        g = {k: v for k, v in o.items() if k not in ('layer', 'owner')}
        if kind == 'text' and o['owner'] is not None:
            continue                                     # every designator/comment on this board is hidden (NameOn)
        s = moves.get(json.dumps(g, sort_keys=True))
        after_silk.append((kind, o['layer'], o['owner'], s['new'] if s else g, bool(s)))
side_layer = {'Top Overlay': 'Top Layer', 'Bottom Overlay': 'Bottom Layer'}
for kind, layer, own, g, mv in after_silk:
    if not mv:
        continue
    b = prim_box(kind, g)
    cu = min(((pt_box((q['x']), q['y'], b) if False else box_box(b, pad_box(q)), q['ref'] + '-' + q['pad'])
              for q in P['pads'] if side_layer[layer] in pad_layers(q)), default=(99, ''))
    if kind in ('arc', 'track'):        # exact: distance from the primitive's centreline to the pad box, minus half width
        if kind == 'arc':
            cu = min(((RC.pad_point(q, g['x'], g['y']) - g['r'] - g['w'] / 2), q['ref'] + '-' + q['pad'])
                     for q in P['pads'] if side_layer[layer] in pad_layers(q))
        else:
            cu = min(((RC.pad_seg(q, (g['x1'], g['y1'], g['x2'], g['y2'])) - g['w'] / 2), q['ref'] + '-' + q['pad'])
                     for q in P['pads'] if side_layer[layer] in pad_layers(q))
    ss = min(((box_box(b, prim_box(k2, g2)), '%s %s' % (k2, o2 or 'free'))
              for k2, l2, o2, g2, _ in after_silk if l2 == layer and g2 is not g and not (own and o2 == own)),
             default=(99, ''))
    print('  %-5s %-6s %-12s exposed copper %.4f (%s), other silk %.4f (%s)' % (kind, own or 'free', layer, cu[0], cu[1],
                                                                             ss[0], ss[1]))
    if cu[0] < SILK_CU - 1e-4:
        fail('silk %s %s %.4f from exposed copper %s' % (kind, own, cu[0], cu[1]))
    if ss[0] < SILK_SILK - 1e-4:
        fail('silk %s %s %.4f from silk %s' % (kind, own, ss[0], ss[1]))

# ================================================================ L counts
print('== L via counts (mark_microvias classes)')
kb_, ka_ = collections.Counter(build.via_kind(v) for v in base['vias']), collections.Counter(build.via_kind(v) for v in P['vias'])
print('  base %s -> after %s; laser net %+d -> mark_microvias --expect %d' % (
    dict(sorted(kb_.items())), dict(sorted(ka_.items())), ka_['laser'] - kb_['laser'], ka_['laser']))

print('OWN CHECKS: %s (%d failures)' % ('PASS' if not FAIL else 'FAIL', len(FAIL)))
sys.exit(1 if FAIL else 0)
