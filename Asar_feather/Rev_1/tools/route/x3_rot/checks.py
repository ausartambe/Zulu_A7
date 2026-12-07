"""Own checks of the X3 turn on Asar Feather Rev 1 (read-only; writes keepout.txt and checks.json in this folder).

    python -B checks.py                                     (pre-apply: AFTER = model_placed.json + comps_after.json)
    python -B checks.py AFTER_MODEL.json [AFTER_COMPS.json] (post-apply proof on the saved board's route_model /
                                                            comps_from_board extraction; writes keepout_<name>.txt and
                                                            checks_<name>.json; the board md5 is then reported, not
                                                            asserted)

Built on mount_fix/checks.py (2026-12-02), re-pointed to this folder: BEFORE = model_base.json (the saved board
8a6e6844, md5-asserted) with comps_base.json; AFTER = model_placed.json with comps_after.json (X3 rot 270 and its
re-derived body_mech entry). Gate libraries: Rev_1/tools body_check / route_conn / router; Rev_2/tools pad_gate
(Rules6 reader) and hole_gate (pad_hole_gap), loaded read-only by path as mount_fix did.

  K  Level 1 keepout, holes A-D, Top and Bottom: no outer copper and no body (nominal and maximum) within r 2.50.
  F  Hirose no-trace areas (keepouts.json, grown 0.05): no Bottom copper / via land inside, >= 0.0895 to every box
     (the AsarX3Keepout_R1 pre-check margin), X3's own pads exempt and reported.
  N  NPTH: every copper object >= 0.25 from each NPTH edge (r 1.25 holes).
  C  exact clearance of every new track / via and every moved pad vs other-net copper (0.0762; SDRAM rules inner).
  E  edge: changed copper >= 0.30 from the outline; every NEW via land >= 0.40 (the PCBWay copper-to-routed-edge rule).
  H  new via holes >= 0.24 from every drill and from every via hole sharing a dielectric; stacks share no dielectric.
  D  dangling track ends: none new.
  P  netlist (ref, pad) -> net identical; 0 open connections after; islands of the touched nets.
  V  via types / widths already on the board; Altium Width minimums; off-45 segments added (informational).
  M  mask: moved pads' openings vs every other opening (sliver >= Rules6 0.10; X3 0.04 / C3 0.02 expansions
     from Rules6), R80-2 to X3-G3 web reported; new via lands vs other-net openings (tented, reported).
  I  vias in pads: no THROUGH via land touching an SMD pad (NO-PLUG rule); the in-pad lasers listed.
  A  SD vs ANALOG-IO0/1: same layer >= 0.30 for all new copper of either; adjacent signal layers (L3/L4): no new
     parallel run (angle <= 20 deg, centre lines <= 0.30 apart) longer than 0.5 mm; the baseline runs reported.
  S  SD routed length U1 -> X3 per net, before / after (sd_len.py); SD-CMD within 2.0 mm of the design 33.7; its R35 pull-up branch kept.
  B  card VDD bypass (report only): X3-4 to the nearest VCC3V3 capacitor pads, the via / plane path, and whether C3
     could sit within 2.5 mm of pin 4: a free-space search of C3's own pads and body on both sides (copper, NO-PLUG,
     mask web, bodies, edge, Level 1, Hirose), its in-pad plane vias, and a new spot for the X3-6 GND tie if needed.
  L  via counts (mark_microvias classes): the --expect number.
Exit 1 if anything fails."""
import collections
import hashlib
import importlib.util
import json
import math
import os
import sys

sys.dont_write_bytecode = True
HERE = os.path.dirname(os.path.abspath(__file__))
T = os.path.normpath(os.path.join(HERE, '..', '..'))                                   # Rev_1/tools
T2 = os.path.normpath(os.path.join(T, '..', '..', 'Rev_2', 'tools'))                   # Rev_2/tools (read-only)
sys.path.insert(0, T)
sys.path.insert(0, HERE)
import body_check  # noqa: E402
import route_conn as RC  # noqa: E402
import router as R  # noqa: E402
import sd_len  # noqa: E402
assert os.path.dirname(os.path.abspath(R.__file__)) == T and os.path.dirname(os.path.abspath(body_check.__file__)) == T


def _load(name):
    spec = importlib.util.spec_from_file_location(name + '_rev2', os.path.join(T2, name + '.py'))
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    return m


PG = _load('pad_gate')
HG = _load('hole_gate')
R.CLEAR = 0.0762
BOARD = os.path.normpath(os.path.join(T, '..', 'Asar_feather.PrjPcb', 'asar_feather.PcbDoc'))
MD5 = {BOARD: '8a6e68443195326cb2e2740386b22199', os.path.join(HERE, 'model_base.json'): '750dfde3e786e441788f7f5e0c54b796',
       os.path.join(HERE, 'comps_base.json'): 'bd2a09b4d518e5e5a16167c5b05e7245'}


def md5(p):
    return hashlib.md5(open(p, 'rb').read()).hexdigest()


AFTER = sys.argv[1] if len(sys.argv) > 1 else 'model_placed.json'
AFTER_COMPS = sys.argv[2] if len(sys.argv) > 2 else 'comps_after.json'
POST = AFTER != 'model_placed.json'
SUFFIX = '_' + os.path.splitext(os.path.basename(AFTER))[0] if POST else ''
if POST:
    print('post-apply mode: AFTER = %s with %s; board md5 now %s' % (AFTER, AFTER_COMPS, md5(BOARD)))
    del MD5[BOARD]
for _p, _h in MD5.items():
    if md5(_p) != _h:
        sys.exit('checks.py: %s md5 %s, expected %s' % (_p, md5(_p), _h))
STACK = R.STACK
OUTER = ('Top Layer', 'Bottom Layer')
KO = json.load(open(os.path.join(HERE, 'keepouts.json')))
HOLES = {k: tuple(v) for k, v in KO['holes'].items()}
NPTH_R = 1.25
CORNER_R = 2.54
W, H = 50.8, 22.86
KEEP, PREF, LIST = 2.50, 2.60, 2.90
SD = ('SD-CLK', 'SD-CMD', 'SD-DAT0', 'SD-DAT1', 'SD-DAT2', 'SD-DAT3')
ANALOG = ('ANALOG-IO0', 'ANALOG-IO1')
RULES = PG.read_rules(BOARD)
EXP, SLIVER, _scope = PG.mask_rules(RULES)
LASER = [(0.30, 0.15), (0.25, 0.10)]
LASER_PAIRS = {('Top Layer', 'L2-GND'), ('L2-GND', 'L3-SIG'), ('L4-SIG', 'L5-VCC3V3'), ('L5-VCC3V3', 'Bottom Layer')}
LASER_BASE_SAVED = 1366
FAIL = []
OUT = {}


def fail(msg):
    FAIL.append(msg)
    print('  FAIL ' + msg)


def load(n):
    return json.load(open(os.path.join(HERE, n)))


base, MP, P = load('model_base.json'), load('model_parts.json'), load(AFTER)
plan, parts = load('plan.json'), load('parts.json')
comps_base, comps_after = load('comps_base.json'), load(AFTER_COMPS)
moved = {p['ref']: p for p in parts}


def span(v):
    return v['span'] if 'span' in v else STACK[STACK.index(v['from']):STACK.index(v['to']) + 1]


def tkey(t):
    a, b = (round(t['x1'], 4), round(t['y1'], 4)), (round(t['x2'], 4), round(t['y2'], 4))
    return (t['net'], t['layer'], round(t['w'], 4)) + tuple(sorted((a, b)))


def vkey(v):
    return (v['net'], round(v['x'], 4), round(v['y'], 4), round(v['size'], 4), round(v['hole'], 4), tuple(span(v)))


def via_kind(v):
    sp = span(v)
    if sp[0] == 'Top Layer' and sp[-1] == 'Bottom Layer':
        return 'through'
    if len(sp) == 2 and (sp[0], sp[1]) in LASER_PAIRS and any(abs(v['size'] - a) < 1e-4 and abs(v['hole'] - b) < 1e-4
                                                              for a, b in LASER):
        return 'laser'
    return 'buried/other'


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


def pad_layers(p):
    return p['layers'] or (list(STACK) if p['drill'] > 0 else [])


def obj_gap(a, b):
    ka, oa = a
    kb, ob = b
    if ka == 'p' and kb == 'p':
        if RC.pad_round(oa) or RC.pad_round(ob):
            if RC.pad_round(oa):
                return RC.pad_point(ob, oa['x'], oa['y']) - min(oa['w'], oa['h']) / 2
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
        if layer is None or layer in span(v):
            yield 'v', v


def name(kind, o):
    if kind == 'p':
        return 'pad %s-%s %s' % (o['ref'], o['pad'], o['net'] or '(no net)')
    if kind == 't':
        return 'track %s %s w%.4g (%.3f,%.3f)-(%.3f,%.3f)' % (o['net'], o['layer'], o['w'], o['x1'], o['y1'], o['x2'], o['y2'])
    sp = span(o)
    return 'via %s (%.3f,%.3f) %.2f/%.2f %s-%s' % (o['net'], o['x'], o['y'], o['size'], o['hole'], sp[0], sp[-1])


def mask_e(ref):
    return PG.expansion(EXP, ref)


# ---------------------------------------------------------------- changed objects
bt = collections.Counter(tkey(t) for t in base['tracks'])
bv = collections.Counter(vkey(v) for v in base['vias'])
new_t = [t for t in P['tracks'] if bt[tkey(t)] == 0]
new_v = [v for v in P['vias'] if bv[vkey(v)] == 0]
r80_moved = [v for v in new_v if v['net'] == 'VCC3V3' and abs(v['x'] - 40.85) < 1e-4 and abs(v['y'] - 3.15) < 1e-4]
if not (len(new_t) == len(plan['tracks']) and len(new_v) == len(plan['vias']) + len(r80_moved) == len(plan['vias']) + 1):
    fail('AFTER differs from the plan: %d new tracks (plan %d), %d new vias (plan %d + the moved R80 laser)' % (
        len(new_t), len(plan['tracks']), len(new_v), len(plan['vias'])))
moved_pads = [p for p in P['pads'] if p['ref'] in moved]
CHANGED = [('t', t) for t in new_t] + [('v', v) for v in new_v] + [('p', p) for p in moved_pads]
print('changed: %d new tracks, %d new vias (incl. %d moved R80 laser), %d moved pads (X3 14, R80 2)' % (
    len(new_t), len(new_v), len(r80_moved), len(moved_pads)))

# ================================================================ K keepout
print('== K Level 1 keepout (r %.2f; listing r %.2f -> keepout.txt)' % (KEEP, LIST))


def keepout(M, comps, tag, out):
    parts_b = body_check.build(M, comps)
    res = {}
    for hname, (hx, hy) in HOLES.items():
        for side, layer in (('Top', 'Top Layer'), ('Bottom', 'Bottom Layer')):
            rows = []
            cmin = (99.0, '')
            mmin = (99.0, '')       # SMD pad mask openings (copper + Rules6 expansion): the ring between is bare laminate
            for kind, o in items(M, layer):
                if kind == 'p' and o['ref'] == 'X2' and o['pad'] == '':
                    continue
                d = hole_dist(kind, o, hx, hy)
                cmin = min(cmin, (d, name(kind, o)))
                if kind == 'p' and not o['drill']:
                    dm = max(0.0, RC.pad_point(dict(o, w=o['w'] + 2 * mask_e(o['ref']), h=o['h'] + 2 * mask_e(o['ref'])),
                                               hx, hy))
                    mmin = min(mmin, (dm, name(kind, o)))
                if d < LIST:
                    extra = ''
                    if kind == 'p' and not o['drill']:
                        extra = ' (mask opening %.4f)' % dm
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
            res[(hname, side)] = (cmin[0], bmin['nom'], bmin['max'], rows, cmin[1], mmin)
            out.append('--- %s hole %s (%.2f, %.2f) %s: min copper %.4f (%s), min body nominal %.4f / max %.4f' % (
                tag, hname, hx, hy, side, cmin[0], cmin[1], bmin['nom'], bmin['max']))
            for d, what, s in rows:
                out.append('    %.4f  %-9s %s' % (d, what, s))
    return res


KOUT = []
kb = keepout(base, comps_base, 'BEFORE', KOUT)
ka = keepout(P, comps_after, 'AFTER', KOUT)
summary = ['=== Level 1 keepout summary (r from the hole centre; copper = any outer copper, bodies = body_check boxes)',
           '%-5s %-7s %-34s %-34s' % ('hole', 'side', 'before: copper / body nom / max', 'after: copper / body nom / max')]
OUT['level1'] = {}
OUT['level1_mask'] = {}
mask_in = []
for (h, s), (c, bn, bm, _, who, mm) in sorted(ka.items()):
    c0, bn0, bm0, _, _, mm0 = kb[(h, s)]
    if min(mm[0], mm0[0]) < KEEP:
        mask_in.append('hole %s %s: before %.4f (%s), after %.4f (%s)' % (h, s, mm0[0], mm0[1], mm[0], mm[1]))
        OUT['level1_mask']['%s %s' % (h, s)] = [round(mm0[0], 4), round(mm[0], 4), mm[1]]
    ok = min(c, bn, bm) >= KEEP - 1e-9
    summary.append('%-5s %-7s %8.4f / %7.4f / %7.4f        %8.4f / %7.4f / %7.4f   %s  (%s)' % (
        h, s, c0, bn0, bm0, c, bn, bm, 'PASS' if ok else 'FAIL', who))
    OUT['level1']['%s %s' % (h, s)] = [round(c, 4), round(bn, 4), round(bm, 4)]
    if not ok:
        fail('hole %s %s: copper %.4f body %.4f/%.4f inside r %.2f' % (h, s, c, bn, bm, KEEP))
summary.append('information, not a Level 1 item (no copper): SMD pad mask openings reaching inside r %.2f, the bare '
               'laminate ring between the copper and the opening edge:' % KEEP)
summary += ['  ' + m for m in mask_in] or ['  none']
for line in summary:
    print('  ' + line)
with open(os.path.join(HERE, 'keepout%s.txt' % SUFFIX), 'w', newline='\n') as f:
    f.write('Level 1 keepout, X3 turn on Asar Feather Rev 1. Written by checks.py.\n')
    f.write('BEFORE = model_base.json (saved board 8a6e6844) with comps_base.json. AFTER = %s with\n'
            '%s (X3 rot 270, body_mech X3 re-derived). Distances from the hole centre to the object (pads as\n'
            'their extent boxes; bodies from body_check.build).\n\n' % (AFTER, AFTER_COMPS))
    f.write('\n'.join(summary) + '\n\n' + '\n'.join(KOUT) + '\n')

# ================================================================ F Hirose areas
print('== F Hirose no-trace areas (Bottom copper and via lands; >= 0.0895 to each grown box; X3 own pads exempt)')
OUT['hirose'] = {}
for kname, box in ((k['name'], k['box']) for k in KO['keepouts']):
    best, own = (99.0, ''), (99.0, '')
    for kind, o in items(P, 'Bottom Layer'):
        if kind == 'p':
            d = box_box(pad_box(o), box)
        elif kind == 't':
            n = max(2, int(math.hypot(o['x2'] - o['x1'], o['y2'] - o['y1']) / 0.01))
            d = min(pt_box(o['x1'] + (o['x2'] - o['x1']) * i / n, o['y1'] + (o['y2'] - o['y1']) * i / n, box)
                    for i in range(n + 1)) - o['w'] / 2
        else:
            d = pt_box(o['x'], o['y'], box) - o['size'] / 2
        if kind == 'p' and o['ref'] == 'X3':
            own = min(own, (d, name(kind, o)))
        else:
            best = min(best, (d, name(kind, o)))
    print('  %-12s x %.3f..%.3f y %.3f..%.3f: nearest Bottom copper %.4f (%s); X3 own pad %.4f (%s)' % (
        kname, box[0], box[2], box[1], box[3], best[0], best[1], own[0], own[1]))
    OUT['hirose'][kname] = [round(best[0], 4), best[1], round(own[0], 4)]
    if best[0] < 0.0895:
        fail('%s: Bottom copper %.4f from the area (%s)' % (kname, best[0], best[1]))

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

# ================================================================ C clearance
print('== C clearance of every new track / via and moved pad vs other-net copper (exact)')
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
                continue
            if box_box(b0, bbox(k2, o2)) > 0.5:
                continue
            g = obj_gap((kind, o), (k2, o2))
            rule = max(R.clearance(n1 or '', l), R.clearance(n2 or '', l))
            if k2 == 'p' and o2['ref'] in ('X1', 'X2') and o2['pad'] == '':
                rule = max(rule, 0.25)
            worst.append((g - rule, g, rule, l, name(kind, o), name(k2, o2)))
            if g < rule - 1e-4:
                nbad += 1
                fail('clearance %.4f < %.4f on %s: %s | %s' % (g, rule, l, name(kind, o), name(k2, o2)))
worst.sort()
print('  %d changed objects, %d pairs within 0.5 mm, %d violations; tightest:' % (len(CHANGED), len(worst), nbad))
for m, g, rule, l, a, b in worst[:6]:
    print('    gap %.4f (rule %.4f) %s: %s | %s' % (g, rule, l, a, b))
OUT['clearance_min'] = round(worst[0][1], 4) if worst else None

# ================================================================ E edge
print('== E board edge (50.8 x 22.86, r 2.54 corner arcs): changed copper >= 0.30, new via lands >= 0.40')
e_min = min((obj_edge(k, o), name(k, o)) for k, o in CHANGED if k != 'p' or o['layers'])
v_min = min((obj_edge('v', v), name('v', v)) for v in new_v)
p_min = min((obj_edge('p', p), name('p', p)) for p in moved_pads)
print('  changed copper minimum %.4f (%s)' % e_min)
print('  new via land minimum %.4f (%s); moved pad minimum %.4f (%s)' % (v_min + p_min))
OUT['edge'] = {'copper': round(e_min[0], 4), 'via_land': round(v_min[0], 4), 'x3_pad': round(p_min[0], 4)}
if e_min[0] < 0.30 - 1e-4:
    fail('edge %.4f %s' % e_min)
if v_min[0] < 0.40 - 1e-4:
    fail('via land %.4f from the edge: %s' % v_min)

# ================================================================ H holes
print('== H new via holes vs drills and vias sharing a dielectric (>= 0.24)')
h_min = (99.0, '')
for v in new_v:
    vv = dict(v, span=span(v))
    for p in P['pads']:
        if p['drill'] > 0:
            d = HG.pad_hole_gap(p, v['x'], v['y'], v['hole'] / 2)
            h_min = min(h_min, (d, '%s vs %s-%s drill' % (name('v', v), p['ref'], p['pad'])))
    for o in P['vias']:
        oo = dict(o, span=span(o))
        if o is v or not (HG.dielectrics(oo) & HG.dielectrics(vv)):
            continue
        if math.hypot(o['x'] - v['x'], o['y'] - v['y']) < 1e-6:
            continue
        d = math.hypot(o['x'] - v['x'], o['y'] - v['y']) - o['hole'] / 2 - v['hole'] / 2
        h_min = min(h_min, (d, '%s vs %s' % (name('v', v), name('v', o))))
print('  minimum %.4f (%s)' % h_min)
OUT['hole_min'] = round(h_min[0], 4)
if h_min[0] < 0.24 - 1e-4:
    fail('hole-hole %.4f %s' % h_min)
pts = collections.defaultdict(list)
for v in P['vias']:
    pts[(round(v['x'], 4), round(v['y'], 4))].append(v)
for v in new_v:
    for o in pts[(round(v['x'], 4), round(v['y'], 4))]:
        if o is not v and HG.dielectrics(dict(o, span=span(o))) & HG.dielectrics(dict(v, span=span(v))):
            fail('stacked vias share a dielectric: %s | %s' % (name('v', v), name('v', o)))

# ================================================================ D dangling ends
print('== D dangling track ends (an end touching no same-net copper on its layer)')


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
touched = sorted({p['net'] for p in moved_pads if p['net']} | {t['net'] for t in new_t} | {v['net'] for v in new_v} |
                 {t['net'] for t in plan['remove']} | {v['net'] for v in plan['remove_vias']})
print('  islands: ' + ', '.join('%s %d' % (n, len(isl.get(n, []))) for n in touched))

# ================================================================ V via types, widths, 45
print('== V via types, widths, Altium Width minimums, off-45')
vt = {(round(v['size'], 4), round(v['hole'], 4), tuple(span(v))) for v in base['vias']}
for v in new_v:
    if (round(v['size'], 4), round(v['hole'], 4), tuple(span(v))) not in vt:
        fail('new via type %s' % name('v', v))
bw = collections.defaultdict(set)
for t in base['tracks']:
    bw[t['net']].add(round(t['w'], 4))
for t in new_t:
    if round(t['w'], 4) not in bw[t['net']]:
        fail('width %.4f not used by %s' % (t['w'], t['net']))
    if t['w'] < 0.0762 - 1e-4:
        fail('Altium width %s %s %.4f < 0.0762' % (t['net'], t['layer'], t['w']))


def is_off45(t):
    a = math.degrees(math.atan2(t['y2'] - t['y1'], t['x2'] - t['x1'])) % 45
    return min(a, 45 - a) > 0.5 and math.hypot(t['x2'] - t['x1'], t['y2'] - t['y1']) > 0.01


off45 = [name('t', t) for t in new_t if is_off45(t)]
short = [t for t in new_t if math.hypot(t['x2'] - t['x1'], t['y2'] - t['y1']) < 0.05]
print('  new via types all on the board: %s; widths all used by their nets: %s' % (
    not any('via type' in f for f in FAIL), not any(f.startswith('width') for f in FAIL)))
print('  off-45 segments added %d (informational); segments shorter than 0.05 mm added %d' % (len(off45), len(short)))
for n_ in off45:
    print('    off-45: ' + n_)

# ================================================================ M mask
print('== M mask: moved pad openings vs other openings (sliver >= %.2f); new via lands vs other-net openings' % SLIVER)
print('  Rules6 expansions: %s' % [(p, sorted(r) if r else 'All', round(e, 4)) for p, r, e in EXP])
web = []
for p in moved_pads:
    e1 = mask_e(p['ref'])
    for q in P['pads']:
        if q is p or q['ref'] == p['ref'] or (q['drill'] > 0 and not q['plated'] and q['ref'] == 'X2'):
            continue
        if not set(pad_layers(p)) & set(pad_layers(q)) & set(OUTER):
            continue
        e2 = mask_e(q['ref'])
        g = box_box(pad_box(p, e1), pad_box(q, e2)) if not RC.pad_round(q) else \
            RC.pad_point(dict(p, w=p['w'] + 2 * e1, h=p['h'] + 2 * e1), q['x'], q['y']) - min(q['w'], q['h']) / 2 - e2
        if g < 0.5:
            web.append((g, p['ref'] + '-' + p['pad'], q['ref'] + '-' + q['pad'], p['net'] == q['net']))
web.sort()
print('  minimum webs to other parts: %s' % ', '.join('%.4f %s|%s%s' % (g, a, b, ' same-net' if s else '') for g, a, b, s in web[:6]))
for g, a, b, s in web:
    if 0 < g < SLIVER - 1e-4:
        fail('mask sliver %.4f %s | %s' % (g, a, b))
pd = {(p['ref'], p['pad']): p for p in P['pads']}
r2, g3 = pd[('R80', '2')], pd[('X3', 'G3')]
w_r80 = box_box(pad_box(r2, mask_e('R80')), pad_box(g3, mask_e('X3')))
print('  R80-2 (N$LD0B) to X3-G3 (GND): copper %.4f, mask web %.4f (expansions R80 %.4f, X3 %.4f)' % (
    box_box(pad_box(r2), pad_box(g3)), w_r80, mask_e('R80'), mask_e('X3')))
OUT['r80_g3_web'] = round(w_r80, 4)
if w_r80 < SLIVER - 1e-4:
    fail('R80-2 to X3-G3 web %.4f' % w_r80)
print('  X3 expansion %.4f, C3 expansion %.4f (the 0.04 / 0.02 rules kept: Rules6 is not touched by the scripts)' % (
    mask_e('X3'), mask_e('C3')))
lm = (99.0, '', 99.0)
for v in new_v:
    for l in set(span(v)) & set(OUTER):
        for q in P['pads']:
            if l in pad_layers(q) and q['net'] != v['net'] and not q['drill']:
                g = RC.pad_point(dict(q, w=q['w'] + 2 * mask_e(q['ref']), h=q['h'] + 2 * mask_e(q['ref'])), v['x'], v['y']) - \
                    v['size'] / 2
                # the copper gap is not the mask gap + the expansion when the nearest point is a pad corner
                lm = min(lm, (g, '%s vs %s-%s opening' % (name('v', v), q['ref'], q['pad']),
                              RC.pad_point(q, v['x'], v['y']) - v['size'] / 2))
print('  new tented via land to the nearest other-net pad opening: %.4f (%s); copper gap to that pad %.4f' % lm)
OUT['via_land_mask'] = {'mask_gap': round(lm[0], 4), 'copper_gap': round(lm[2], 4), 'pair': lm[1]}

# ================================================================ I vias in pads
print('== I vias in pads (NO-PLUG: no through via land touching an SMD pad; lasers in pads listed)')
smd = [p for p in P['pads'] if not p['drill'] and p['layers']]
vip_thru, vip_laser = [], []
for v in new_v:
    sp = span(v)
    for p in smd:
        if not set(p['layers']) & {sp[0], sp[-1]}:
            continue
        g = RC.pad_point(p, v['x'], v['y']) - v['size'] / 2
        if via_kind(v) == 'through' and g < 0.0762 - 1e-4:
            vip_thru.append('%s touches %s-%s (%.4f)' % (name('v', v), p['ref'], p['pad'], g))
        if via_kind(v) == 'laser' and RC.pad_point(p, v['x'], v['y']) == 0 and p['net'] == v['net']:
            inside = pt_box(v['x'] - v['size'] / 2, v['y'], pad_box(p)) == 0 and pt_box(v['x'] + v['size'] / 2, v['y'], pad_box(p)) == 0 \
                and pt_box(v['x'], v['y'] - v['size'] / 2, pad_box(p)) == 0 and pt_box(v['x'], v['y'] + v['size'] / 2, pad_box(p)) == 0
            vip_laser.append('%s-%s %s land %s' % (p['ref'], p['pad'], name('v', v), 'inside the pad' if inside else 'NOT inside'))
            if not inside:
                fail('in-pad laser land not inside its pad: %s-%s' % (p['ref'], p['pad']))
print('  through vias touching an SMD pad: %d' % len(vip_thru))
for s in vip_thru:
    fail(s)
print('  in-pad lasers (new): %d' % len(vip_laser))
for s in vip_laser:
    print('    ' + s)
OUT['in_pad_lasers'] = len(vip_laser)

# ================================================================ A SD vs ANALOG
print('== A SD vs ANALOG-IO0/1: same layer >= 0.30 (new copper of either); L3/L4 parallel runs <= 0.5 mm')


def objs(M, nets):
    return [(k, o) for k, o in items(M) if o['net'] in nets]


newset = {id(o) for _, o in CHANGED}
sd_all, an_all = objs(P, SD), objs(P, ANALOG)
same = []
for k1, o1 in sd_all:
    for k2, o2 in an_all:
        if id(o1) not in newset and id(o2) not in newset:
            continue
        common = set(layers_of(k1, o1)) & set(layers_of(k2, o2)) & set(R.ROUTE)
        if not common or box_box(bbox(k1, o1), bbox(k2, o2)) > 0.6:
            continue
        same.append((obj_gap((k1, o1), (k2, o2)), sorted(common)[0], name(k1, o1), name(k2, o2)))
same.sort()
print('  new SD/ANALOG pairs on a shared layer within 0.6 mm: %d; minimum %s' % (
    len(same), '%.4f (%s: %s | %s)' % same[0] if same else 'none'))
for g, l, a, b in same:
    if g < 0.30 - 1e-4:
        fail('SD-ANALOG %.4f < 0.30 on %s: %s | %s' % (g, l, a, b))
# the saved board's own SD/ANALOG pairs (information: the plan neither creates nor removes them)
base_same = []
for k1, o1 in objs(base, SD):
    for k2, o2 in objs(base, ANALOG):
        common = set(layers_of(k1, o1)) & set(layers_of(k2, o2)) & set(R.ROUTE)
        if common and box_box(bbox(k1, o1), bbox(k2, o2)) <= 0.6:
            base_same.append((obj_gap((k1, o1), (k2, o2)), sorted(common)[0], name(k1, o1), name(k2, o2)))
base_same.sort()
print('  saved board (information): %d SD/ANALOG pairs under 0.30 on a shared layer; minimum %s' % (
    sum(1 for g in base_same if g[0] < 0.30 - 1e-4), '%.4f (%s: %s | %s)' % base_same[0] if base_same else 'none'))


def parallel(a, b, lim=0.30, ang=20.0):
    """overlap length of two segments that run within ang degrees of each other with centre lines <= lim apart"""
    ax, ay = a['x2'] - a['x1'], a['y2'] - a['y1']
    bx, by = b['x2'] - b['x1'], b['y2'] - b['y1']
    la, lb = math.hypot(ax, ay), math.hypot(bx, by)
    if la < 1e-6 or lb < 1e-6:
        return 0.0
    cosv = abs(ax * bx + ay * by) / (la * lb)
    if cosv < math.cos(math.radians(ang)):
        return 0.0
    ux, uy = ax / la, ay / la
    n = max(2, int(lb / 0.01))
    run = 0.0
    for i in range(n):
        s0, s1 = i / n, (i + 1) / n
        mx, my = b['x1'] + (s0 + s1) / 2 * bx, b['y1'] + (s0 + s1) / 2 * by
        t = (mx - a['x1']) * ux + (my - a['y1']) * uy
        if 0 <= t <= la and seg_d((a['x1'], a['y1'], a['x2'], a['y2']), mx, my) <= lim:
            run += lb / n
    return run


def broadside(M, only_new):
    runs = collections.Counter()
    for t1 in M['tracks']:
        if t1['net'] not in SD or t1['layer'] not in ('L3-SIG', 'L4-SIG'):
            continue
        for t2 in M['tracks']:
            if t2['net'] not in ANALOG or t2['layer'] not in ('L3-SIG', 'L4-SIG') or t2['layer'] == t1['layer']:
                continue
            if only_new and id(t1) not in newset and id(t2) not in newset:
                continue
            r = parallel(t2, t1)
            if r > 0:
                runs[(t1['net'], t2['net'])] += r
    return runs


bs_new = broadside(P, True)
bs_base = broadside(base, False)
print('  L3/L4 parallel runs, baseline (whole board): %s' % (
    ', '.join('%s/%s %.2f mm' % (a, b, r) for (a, b), r in sorted(bs_base.items())) or 'none'))
print('  L3/L4 parallel runs involving new copper: %s' % (
    ', '.join('%s/%s %.2f mm' % (a, b, r) for (a, b), r in sorted(bs_new.items())) or 'none'))
OUT['sd_analog'] = {'same_layer_min': round(same[0][0], 4) if same else None,
                    'broadside_new': {'%s/%s' % k: round(v, 3) for k, v in bs_new.items()}}
for (a, b), r in bs_new.items():
    if r > 0.5:
        fail('new SD/ANALOG parallel run %s/%s %.2f mm > 0.5 on L3/L4' % (a, b, r))

# ================================================================ S SD lengths
print('== S SD routed length U1 -> X3 (mm), before -> after')
lb_, la_ = sd_len.lengths(os.path.join(HERE, 'model_base.json')), sd_len.lengths(os.path.join(HERE, AFTER))
OUT['sd_len'] = {}
for n in SD:
    b0, a0 = lb_[n][0], la_[n][0]
    print('  %-8s %6.2f -> %6.2f  (net copper %.2f -> %.2f mm; %s)' % (
        n, b0, a0 if a0 is not None else -1, lb_[n][1], la_[n][1],
        ', '.join('%s %.2f' % (l.split()[0], v) for l, v in sorted(la_[n][3].items()))))
    OUT['sd_len'][n] = [round(b0, 2), None if a0 is None else round(a0, 2)]
    if a0 is None:
        fail('%s: no path U1 -> X3 after' % n)
after = [la_[n][0] for n in SD if la_[n][0] is not None]
print('  after: longest %.2f mm, spread %.2f mm (about %.0f ps at 6.9 ps/mm)' % (max(after), max(after) - min(after),
                                                                                (max(after) - min(after)) * 6.9))
cmd = la_['SD-CMD'][0]
print('  SD-CMD %.2f mm (design about 33.7)' % cmd)
if cmd is None or abs(cmd - 33.7) > 2.0:
    fail('SD-CMD path %.2f mm is not within 2.0 mm of the design 33.7' % (cmd or -1))
r35 = [p for p in P['pads'] if p['ref'] == 'R35' and p['net'] == 'SD-CMD']
isl_cmd = isl.get('SD-CMD', [])
print('  SD-CMD R35 pull-up branch kept: R35-%s on the one SD-CMD island: %s' % (
    r35[0]['pad'], len(isl_cmd) == 1))
removed_cmd = [t for t in plan['remove'] if t['net'] == 'SD-CMD']
if any(t['layer'] == 'Top Layer' for t in removed_cmd) or len(isl_cmd) != 1:
    fail('SD-CMD pull-up branch touched')

# ================================================================ B bypass (report)
print('== B card VDD bypass (report only)')
p4 = pd[('X3', '4')]
caps = [p for p in P['pads'] if p['net'] == 'VCC3V3' and p['ref'].startswith('C')]
caps.sort(key=lambda p: math.hypot(p['x'] - p4['x'], p['y'] - p4['y']))
cap_rows = []
for p in caps[:4]:
    gnd = [q for q in P['pads'] if q['ref'] == p['ref'] and q['net'] == 'GND']
    cap_rows.append('%s-%s %s (%.3f, %.3f) %.2f mm' % (p['ref'], p['pad'], p['layers'][0].split()[0], p['x'], p['y'],
                                                        math.hypot(p['x'] - p4['x'], p['y'] - p4['y'])))
print('  X3-4 VCC3V3 pad (%.3f, %.3f); nearest VCC3V3 capacitor pads: %s' % (p4['x'], p4['y'], '; '.join(cap_rows)))
c0 = caps[0]
vv = [v for v in P['vias'] if v['net'] == 'VCC3V3' and RC.pad_point(p4, v['x'], v['y']) <= v['size'] / 2]


def stacks(net, x, y, r):
    """via stacks of net within r of (x, y): point -> union of spans (top-most, bottom-most layer)"""
    g = collections.defaultdict(set)
    for v in P['vias']:
        if v['net'] == net and math.hypot(v['x'] - x, v['y'] - y) <= r:
            g[(round(v['x'], 4), round(v['y'], 4))] |= {STACK.index(l) for l in span(v)}
    return {k: (STACK[min(i)], STACK[max(i)], math.hypot(k[0] - x, k[1] - y)) for k, i in g.items()}


def reach(net, pad, plane_layer):
    """nearest stack of net that joins the pad's side to plane_layer"""
    side = STACK.index(pad['layers'][0])
    pl = STACK.index(plane_layer)
    best = None
    for k, (a, b, d) in stacks(net, pad['x'], pad['y'], 3.0).items():
        lo, hi = sorted((STACK.index(a), STACK.index(b)))
        if lo <= min(side, pl) and hi >= max(side, pl) and (best is None or d < best[1]):
            best = (k, d, a, b)
    return best


cvia = reach('VCC3V3', c0, 'L5-VCC3V3')
cg = [q for q in P['pads'] if q['ref'] == c0['ref'] and q['net'] == 'GND'][0]
gvia = reach('GND', cg, 'L2-GND')
p6 = pd[('X3', '6')]
x6 = sorted((math.hypot(v['x'] - p6['x'], v['y'] - p6['y']), v) for v in P['vias'] if v['net'] == 'GND' and
            via_kind(v) == 'through')[0]
plane_d = math.hypot(vv[0]['x'] - cvia[0][0], vv[0]['y'] - cvia[0][1]) if vv and cvia else None
gplane_d = math.hypot(x6[1]['x'] - gvia[0][0], x6[1]['y'] - gvia[0][1]) if gvia else None
print('  supply side: X3-4 -> in-pad laser %s -> L5-VCC3V3 pour, %.2f mm straight -> VCC3V3 stack (%.3f, %.3f) %s..%s, '
      '%.2f mm from %s-%s (%s)' % (name('v', vv[0]) if vv else 'NONE', plane_d or -1, cvia[0][0], cvia[0][1], cvia[2],
                                   cvia[3], cvia[1], c0['ref'], c0['pad'], c0['layers'][0]))
print('  return side: %s-%s (GND) -> stack (%.3f, %.3f) %s..%s, %.2f mm -> L2-GND pour, %.2f mm straight -> through via '
      '(%.3f, %.3f) -> X3-6 tie (%.2f mm from the pad centre)' % (cg['ref'], cg['pad'], gvia[0][0], gvia[0][1], gvia[2],
                                                                gvia[3], gvia[1], gplane_d or -1, x6[1]['x'], x6[1]['y'],
                                                                x6[0]))
pb = body_check.build(P, comps_after)
near_body = []        # body boxes within 2.5 mm of the pin-4 CENTRE (this alone says nothing about free area nearby)
for side in ('Top', 'Bottom'):
    for ref, pt in pb[side].items():
        for b in pt['body']:
            d = pt_box(p4['x'], p4['y'], b)
            if d < 2.5:
                near_body.append('%s %s body %.2f mm' % (side, ref, d))
print('  body boxes within 2.5 mm of the pin-4 centre: %s; board edge %.2f mm east of the pad centre' % (
    '; '.join(near_body) or 'none', W - p4['x']))

# ---- could C3 sit within 2.5 mm of pin 4 with a small change? A free-space search on both sides (report only, no
# plan): C3's own C0402 pads and body_check box at every 0.025 mm grid point, rotations 0 and 90, VCC3V3 pad the one
# nearer pin 4; other copper on the pad layer >= 0.09 (router) and no through-via land touching the pad (NO-PLUG);
# mask web >= the sliver rule with C3's own 0.02 expansion; bodies >= 0.10 (no new release_body_gate WARN), maxima
# not overlapping; pad copper >= 0.40 from the routed edge and >= 2.50 from holes A-D; Bottom pads clear of the
# Hirose areas. Then the in-pad vias the cap needs (the board's recipes: Top..L5 column Top-L2 + L2-L3 0.30/0.15,
# buried L3-L4 0.27/0.15, L4-L5 0.30/0.15 for VCC3V3 on the Top; one Top-L2 laser for GND; mirrored on the Bottom)
# against the inner-layer copper and the 0.24 hole rule. Conflicts with the plan's own X3-6 GND tie (through via +
# its Bottom dog-bone) are kept apart: that tie can move, and a new spot for it is searched the same way.
FIT_R, FIT_CLEAR, FIT_EDGE, FIT_BODY, FIT_HOLE, NOPLUG, VIP_MASK = 2.5, 0.09, 0.40, 0.10, 0.24, 0.0762, 0.10
c3p = sorted((p for p in P['pads'] if p['ref'] == 'C3'), key=lambda p: p['pad'])
c3c = [c for c in comps_after['comps'] if c['ref'] == 'C3'][0]
c3_vert = abs(c3p[0]['x'] - c3p[1]['x']) < 1e-6
c3_pitch = math.hypot(c3p[0]['x'] - c3p[1]['x'], c3p[0]['y'] - c3p[1]['y'])
c3_along, c3_across = (c3p[0]['h'], c3p[0]['w']) if c3_vert else (c3p[0]['w'], c3p[0]['h'])
bL, bW, bLt, bWt = body_check.BODY[c3c['pattern']]
e_c3 = mask_e('C3')
tie = x6[1]
tie_t = [t for t in P['tracks'] if t['net'] == 'GND' and t['layer'] == 'Bottom Layer' and
         any(math.hypot(x - tie['x'], y - tie['y']) < 1e-3 for x, y in ((t['x1'], t['y1']), (t['x2'], t['y2'])))]
TIE = {id(tie)} | {id(t) for t in tie_t}
KOB = [(k['name'], k['box']) for k in KO['keepouts']]


def diel(sp):
    ix = sorted(STACK.index(l) for l in sp)
    return set(range(ix[0], ix[-1]))


NEAR = {l: [(k, o, bbox(k, o)) for k, o in items(P, l) if not (k == 'p' and o['ref'] == 'C3') and
            pt_box(p4['x'], p4['y'], bbox(k, o)) < 5.0] for l in STACK}
NHOLE = [(o['x'], o['y'], o['hole'] / 2, diel(span(o)), o) for o in P['vias']
         if math.hypot(o['x'] - p4['x'], o['y'] - p4['y']) < 5.0] + \
        [(p['x'], p['y'], p['drill'] / 2, set(range(len(STACK) - 1)), p) for p in P['pads']
         if p['drill'] > 0 and math.hypot(p['x'] - p4['x'], p['y'] - p4['y']) < 5.0]
OTHER_BODY = {s: [(r, pt) for r, pt in pb[s].items() if r != 'C3' and
                  pt_box(p4['x'], p4['y'], body_check.ext(pt['body'] + [b for b, _ in pt['pads']])) < 5.0]
              for s in ('Top', 'Bottom')}


def local(layer, b, r):
    return [(k, o) for k, o, ob in NEAR[layer] if box_box(ob, b) < r]


def cap_at(cx, cy, rot, side):
    lay = side + ' Layer'
    if rot == 0:
        offs, w, h, bx, by, bxt, byt = ((-c3_pitch / 2, 0), (c3_pitch / 2, 0)), c3_along, c3_across, bL, bW, bLt, bWt
    else:
        offs, w, h, bx, by, bxt, byt = ((0, -c3_pitch / 2), (0, c3_pitch / 2)), c3_across, c3_along, bW, bL, bWt, bLt
    pads = [dict(ref='C3', x=cx + dx, y=cy + dy, w=w, h=h, shape='rect', layers=[lay], drill=0.0, plated=False)
            for dx, dy in offs]
    pads.sort(key=lambda p: math.hypot(p['x'] - p4['x'], p['y'] - p4['y']))
    pads[0].update(net='VCC3V3', pad='2')
    pads[1].update(net='GND', pad='1')
    return pads, (cx - bx / 2, cy - by / 2, cx + bx / 2, cy + by / 2), (cx - bxt / 2, cy - byt / 2, cx + bxt / 2, cy + byt / 2)


def cap_conf(pads, body, bodyt, side):
    """conflicts of a C3 position: [(reason, ties)]; ties True when the other object is the plan's X3-6 GND tie"""
    lay = side + ' Layer'
    out = []
    for b in OTHER_BODY[side]:
        ref, pt = b
        if any(body_check.gap(body, x) < FIT_BODY for x in pt['body']) or \
                any(body_check.gap(bodyt, x) < 0 for x in pt['bodyt']) or \
                any(body_check.gap(body, x) < FIT_BODY for x, _ in pt['pads']) or \
                any(body_check.gap(x, pad_box(pp)) < FIT_BODY for x in pt['body'] for pp in pads):
            out.append(('body %s' % ref, False))
    if out:
        return out                                  # a body clash is final: no copper check needed
    for pp in pads:
        if obj_edge('p', pp) < FIT_EDGE:
            out.append(('edge %.3f' % obj_edge('p', pp), False))
        for hn, (hx, hy) in HOLES.items():
            if hole_dist('p', pp, hx, hy) < KEEP:
                out.append(('Level 1 hole %s' % hn, False))
        if side == 'Bottom':
            for kn, box in KOB:
                if box_box(pad_box(pp), box) < 0.0895:
                    out.append(('Hirose %s' % kn, False))
        for k, o in local(lay, pad_box(pp), 0.5):
            g = obj_gap(('p', pp), (k, o))
            if k == 'v' and via_kind(o) == 'through' and g < NOPLUG:
                out.append(('NO-PLUG %s' % name(k, o), id(o) in TIE))
            elif (o['net'] or '') != pp['net'] and g < FIT_CLEAR:
                out.append(('copper %.3f %s' % (g, name(k, o)), id(o) in TIE))
            if k == 'p' and not o['drill'] and not RC.pad_round(o):
                web = box_box(pad_box(pp, e_c3), pad_box(o, mask_e(o['ref'])))
                if web < SLIVER - 1e-4:
                    out.append(('mask web %.3f %s' % (web, name(k, o)), False))
    return out


def plane_vias(pp, side):
    """in-pad vias joining a C3 pad to its plane, every land inside the pad: [(conflicts, min gap, vias)] best first"""
    if side == 'Top':
        spans = [('Top Layer', 'L2-GND')] if pp['net'] == 'GND' else \
            [('Top Layer', 'L2-GND'), ('L2-GND', 'L3-SIG'), ('L3-SIG', 'L4-SIG'), ('L4-SIG', 'L5-VCC3V3')]
    else:
        spans = [('L5-VCC3V3', 'Bottom Layer')] if pp['net'] == 'VCC3V3' else \
            [('L5-VCC3V3', 'Bottom Layer'), ('L4-SIG', 'L5-VCC3V3'), ('L3-SIG', 'L4-SIG'), ('L2-GND', 'L3-SIG')]
    res = []
    hx, hy = pp['w'] / 2 - 0.15, pp['h'] / 2 - 0.15
    nx, ny = int(round(hx / 0.05)), int(round(hy / 0.05))
    for i in range(-nx, nx + 1):
        for j in range(-ny, ny + 1):
            x, y = pp['x'] + i * 0.05, pp['y'] + j * 0.05
            vias = [dict(net=pp['net'], x=x, y=y, size=0.27 if s == ('L3-SIG', 'L4-SIG') else 0.30, hole=0.15,
                         span=list(s)) for s in spans]
            conf, gmin = [], 99.0
            for v in vias:
                for l in v['span']:
                    if l == side + ' Layer':
                        continue                    # the outer land is inside the pad
                    for k, o in local(l, bbox('v', v), 0.4):
                        if (o['net'] or '') == v['net']:
                            continue
                        g = obj_gap(('v', v), (k, o))
                        gmin = min(gmin, g)
                        if g < FIT_CLEAR:
                            conf.append(('%s %.3f %s' % (l, g, name(k, o)), id(o) in TIE))
                for ox, oy, orr, od, o in NHOLE:
                    if od & diel(v['span']):
                        g = math.hypot(ox - x, oy - y) - orr - v['hole'] / 2
                        if g < FIT_HOLE:
                            conf.append(('hole %.3f %s' % (g, name('p', o) if 'ref' in o else name('v', o)), id(o) in TIE))
            res.append((len(conf), -gmin, abs(i) + abs(j), conf, gmin, vias))
    res.sort(key=lambda r: r[:3])
    return res[0]


fit = {'Top': {'free': [], 'tie': [], 'n': 0}, 'Bottom': {'free': [], 'tie': [], 'n': 0}}
why = {'Top': collections.Counter(), 'Bottom': collections.Counter()}
STEP = 0.025
NG = int(round((FIT_R + c3_pitch / 2 + 0.05) / STEP))
for side in ('Top', 'Bottom'):
    for rot in (0, 90):
        for i in range(-NG, NG + 1):
            for j in range(-NG, NG + 1):
                cx, cy = round(p4['x'] + i * STEP, 4), round(p4['y'] + j * STEP, 4)
                pads, body, bodyt = cap_at(cx, cy, rot, side)
                dv = math.hypot(pads[0]['x'] - p4['x'], pads[0]['y'] - p4['y'])
                if dv > FIT_R + 1e-9 or max(b[2] for b in [pad_box(p) for p in pads]) > W or \
                        min(pad_box(p)[1] for p in pads) < 0 or max(pad_box(p)[3] for p in pads) > H:
                    continue
                fit[side]['n'] += 1
                conf = cap_conf(pads, body, bodyt, side)
                hard = [r for r, t in conf if not t]
                if hard:
                    w_ = hard[0].split(' ')
                    why[side][' '.join(w_[:2]) if w_[0] in ('body', 'Level', 'Hirose') else w_[0]] += 1
                    continue
                fit[side]['tie' if conf else 'free'].append((round(dv, 4), cx, cy, rot, pads, conf))
for side in ('Top', 'Bottom'):
    print('  C3 within %.1f mm of pin 4, %s side: %d grid positions (%.3f mm, rotations 0 / 90); %d clear as the board '
          'is, %d clear but for the X3-6 GND tie; blocked by %s' % (
              FIT_R, side, fit[side]['n'], STEP, len(fit[side]['free']), len(fit[side]['tie']),
              ', '.join('%s %d' % kv for kv in why[side].most_common(5)) or 'nothing'))


def with_vias(cands, allow_tie):
    """first candidate (nearest VCC3V3 pad first) whose two pads also take their in-pad plane vias"""
    for dv, cx, cy, rot, pads, conf in sorted(cands, key=lambda c: (c[0], c[1], c[2], c[3])):
        side = pads[0]['layers'][0].split()[0]
        pv = [plane_vias(pp, side) for pp in pads]
        if all(not any((not t) or not allow_tie for _, t in r[3]) for r in pv):
            return dv, cx, cy, rot, pads, conf, pv, side
    return None


def tie_spot(pads, pv):
    """nearest new place for the X3-6 GND through via (same 0.35/0.20) and its 0.2 mm Bottom dog-bone from the pad
    centre, against everything but the old tie, plus the cap pads and their in-pad vias"""
    extra = [('p', p) for p in pads] + [('v', v) for r in pv for v in r[5]]
    best = None
    p6c = (p6['x'], p6['y'])
    for i in range(-60, 61):
        for j in range(-60, 61):
            x, y = round(tie['x'] + i * STEP, 4), round(tie['y'] + j * STEP, 4)
            if (i, j) == (0, 0) or math.hypot(i, j) * STEP > 1.5:
                continue
            v = dict(tie, x=x, y=y)
            vb = bbox('v', v)
            if edge_dist(x, y) - v['size'] / 2 < FIT_EDGE or \
                    any(math.hypot(x - hx, y - hy) - v['size'] / 2 < KEEP for hx, hy in HOLES.values()) or \
                    any(pt_box(x, y, box) - v['size'] / 2 < 0.0895 for _, box in KOB):
                continue
            bad = False
            for l in STACK:
                objs = [(k, o) for k, o in local(l, vb, 0.4) if id(o) not in TIE] + \
                       [(k, o) for k, o in extra if l in layers_of(k, o)]
                for k, o in objs:
                    g = obj_gap(('v', v), (k, o))
                    smd = k == 'p' and not o['drill'] and l in OUTER
                    if smd and (g < NOPLUG or RC.pad_point(dict(o, w=o['w'] + 2 * mask_e(o['ref']), h=o['h'] + 2 * mask_e(
                            o['ref'])), x, y) - v['hole'] / 2 < VIP_MASK) or ((o['net'] or '') != 'GND' and g < FIT_CLEAR):
                        bad = True
                        break
                if bad:
                    break
            if bad:
                continue
            if any(math.hypot(ox - x, oy - y) - orr - v['hole'] / 2 < FIT_HOLE for ox, oy, orr, od, o in NHOLE
                   if id(o) not in TIE) or \
                    any(math.hypot(w_['x'] - x, w_['y'] - y) - w_['hole'] / 2 - v['hole'] / 2 < FIT_HOLE
                        for r in pv for w_ in r[5]):
                continue
            trk = dict(net='GND', layer='Bottom Layer', w=0.2, x1=p6c[0], y1=p6c[1], x2=x, y2=y)
            tb = bbox('t', trk)
            if any(obj_gap(('t', trk), (k, o)) < FIT_CLEAR for k, o in local('Bottom Layer', tb, 0.4)
                   if id(o) not in TIE and (o['net'] or '') != 'GND'):
                continue
            d = math.hypot(x - tie['x'], y - tie['y'])
            if best is None or d < best[0]:
                best = (d, x, y, math.hypot(x - p6c[0], y - p6c[1]))
    return best


opt = {}
for cls in ('free', 'tie'):
    r = with_vias(fit['Top'][cls] + fit['Bottom'][cls], cls == 'tie')
    if r is None:
        print('  best %s position: none takes its in-pad plane vias' % cls)
        continue
    dv, cx, cy, rot, pads, conf, pv, side = r
    vcc, gnd = pads
    gx = min([obj_gap(('p', pp), (k, o)) for pp in pads for k, o in local(side + ' Layer', pad_box(pp), 1.0)
              if (o['net'] or '') != pp['net'] and id(o) not in TIE] or [99.0])
    bx = min(body_check.gap(cap_at(cx, cy, rot, side)[1], x) for _, pt in OTHER_BODY[side] for x in pt['body'])
    ed = min(obj_edge('p', pp) for pp in pads)
    webs = [(box_box(pad_box(pp, e), pad_box(o, mask_e(o['ref']))), e) for pp in pads
            for k, o in local(side + ' Layer', pad_box(pp), 1.0) if k == 'p' and not o['drill'] for e in (e_c3, 0.05)]
    web_c3 = min([w_ for w_, e in webs if e == e_c3] or [99.0])
    web_def = min([w_ for w_, e in webs if e == 0.05] or [99.0])
    sv, sg = pv[0][5][0], pv[1][5][0]
    l5 = math.hypot(sv['x'] - vv[0]['x'], sv['y'] - vv[0]['y']) if vv else None
    line = ('  best %s: C3 %s rot %d centre (%.3f, %.3f): VCC3V3 pad (%.3f, %.3f) %.2f mm from pin 4, GND pad (%.3f, %.3f); '
            'other-net copper %.3f, mask web %.3f with the C3 rule %.2f (%.3f at the default 0.05), nearest body %.3f, '
            'edge %.3f; in-pad %s at (%.3f, %.3f) (inner-layer gap %s), GND %s at (%.3f, %.3f); L5 run to the pin-4 laser '
            '%.2f mm' % (
                'as the board is' if cls == 'free' else 'with the X3-6 GND tie moved', side, rot, cx, cy, vcc['x'],
                vcc['y'], dv, gnd['x'], gnd['y'], gx, web_c3, e_c3, web_def, bx, ed,
                '..'.join([pv[0][5][0]['span'][0], pv[0][5][-1]['span'][-1]]), sv['x'], sv['y'],
                '%.3f' % pv[0][4] if pv[0][4] < 0.4 else 'over 0.4 mm',
                '..'.join([pv[1][5][0]['span'][0], pv[1][5][-1]['span'][-1]]), sg['x'], sg['y'], l5 or -1))
    print(line)
    o = {'side': side, 'rot': rot, 'centre': [cx, cy], 'vcc_pad': [vcc['x'], vcc['y']], 'vcc_to_pin4': dv,
         'other_net_copper': round(gx, 4), 'mask_web': round(web_c3, 4), 'mask_web_default': round(web_def, 4),
         'body_gap': round(bx, 4), 'edge': round(ed, 4),
         'vcc_vias_at': [sv['x'], sv['y']], 'gnd_via_at': [sg['x'], sg['y']], 'l5_run': round(l5, 2) if l5 else None,
         'tie_conflicts': sorted(set(c for c, _ in conf + pv[0][3] + pv[1][3]))}
    if cls == 'tie':
        print('    conflicts with the X3-6 tie: %s' % '; '.join(o['tie_conflicts']))
        ts = tie_spot(pads, pv)
        if ts is None:
            print('    no free spot for the X3-6 tie within 1.5 mm')
        else:
            l2 = math.hypot(sg['x'] - ts[1], sg['y'] - ts[2])
            print('    X3-6 tie via (%.3f, %.3f) -> (%.3f, %.3f), %.3f mm; dog-bone %.2f mm (was %.2f); L2 run C3 GND laser '
                  'to the tie %.2f mm' % (tie['x'], tie['y'], ts[1], ts[2], ts[0], ts[3], x6[0], l2))
            o.update(tie_to=[ts[1], ts[2]], tie_shift=round(ts[0], 3), dogbone=round(ts[3], 2), l2_run=round(l2, 2))
    opt[cls] = o
if 'free' in opt and 'tie' in opt and opt['tie']['vcc_to_pin4'] >= opt['free']['vcc_to_pin4'] - 1e-9:
    print('  moving the X3-6 GND tie gains nothing: %.2f mm with it moved, %.2f mm as the board is' % (
        opt['tie']['vcc_to_pin4'], opt['free']['vcc_to_pin4']))
# what C3 does today: its pads' nearest same-net U3 (SDRAM) supply balls
c3_u3 = []
for pp in c3p:
    b = min((math.hypot(q['x'] - pp['x'], q['y'] - pp['y']), q['pad']) for q in P['pads'] if q['ref'] == 'U3' and
            q['net'] == pp['net'])
    c3_u3.append('C3-%s %s -> U3-%s %.2f mm' % (pp['pad'], pp['net'], b[1], b[0]))
print('  C3 today (%s, %s): %s' % (c3c['layer'], c3p[0]['layers'][0], '; '.join(c3_u3)))
OUT['bypass'] = {'pin4': [p4['x'], p4['y']], 'nearest_caps': cap_rows, 'plane_run_mm': round(plane_d, 2) if plane_d else None,
                 'gnd_plane_run_mm': round(gplane_d, 2) if gplane_d else None,
                 'bodies_near_pin4_centre': near_body,
                 'c3_within_2p5': {s: {'positions': fit[s]['n'], 'free': len(fit[s]['free']), 'tie_only': len(fit[s]['tie']),
                                       'blocked_by': dict(why[s].most_common(5))} for s in fit},
                 'c3_option': opt, 'c3_to_u3': c3_u3,
                 'c3_now_mm': round(math.hypot(pd[('C3', '2')]['x'] - p4['x'], pd[('C3', '2')]['y'] - p4['y']), 2)}
print('  C3-2 (VCC3V3) is now %.2f mm from pin 4 (was %.2f mm from the old pin 4)' % (
    OUT['bypass']['c3_now_mm'], math.hypot(pd[('C3', '2')]['x'] - [p for p in base['pads'] if p['ref'] == 'X3' and p['pad'] == '4'][0]['x'],
                                           pd[('C3', '2')]['y'] - [p for p in base['pads'] if p['ref'] == 'X3' and p['pad'] == '4'][0]['y'])))

# ================================================================ L counts
print('== L via counts (mark_microvias classes)')
kb_ = collections.Counter(via_kind(v) for v in base['vias'])
ka_ = collections.Counter(via_kind(v) for v in P['vias'])
rm_l = sum(1 for v in plan['remove_vias'] if via_kind(v) == 'laser')
add_l = sum(1 for v in plan['vias'] if via_kind(v) == 'laser')
print('  base %s -> after %s; plan lasers -%d +%d (R80 laser moved, net 0) -> mark_microvias --expect %d' % (
    dict(sorted(kb_.items())), dict(sorted(ka_.items())), rm_l, add_l, ka_['laser']))
if kb_['laser'] != LASER_BASE_SAVED:
    fail('base laser count %d != saved %d' % (kb_['laser'], LASER_BASE_SAVED))
if ka_['laser'] != kb_['laser'] - rm_l + add_l:
    fail('laser count arithmetic')
OUT['vias'] = {'base': dict(kb_), 'after': dict(ka_), 'laser_removed': rm_l, 'laser_added': add_l,
               'microvia_expect': ka_['laser']}

OUT['fail'] = FAIL
with open(os.path.join(HERE, 'checks%s.json' % SUFFIX), 'w', newline='\n') as f:
    json.dump(OUT, f, indent=1)
print('OWN CHECKS: %s (%d failures)' % ('PASS' if not FAIL else 'FAIL', len(FAIL)))
sys.exit(1 if FAIL else 0)
