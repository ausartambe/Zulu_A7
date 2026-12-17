"""gates_mx.py -- the gates that belong to the Molex X3 job (Fab B Rev 6).  harness.py builds the context and calls run(); alone it
re-judges a folder the harness has already written:  python -B gates_mx.py PLANDIR

  placement   XF 0.50..0.80, YC 11.0..13.2, only C148 / C167 / R34 / R35 moved, X3 pad -> net map of the 3M kept (A none, B GND),
              contacts 1..8 from south to north as on the 3M and at the mouth end, west of the rear shell pads
  mating      the release's own tools/mating_gate.py on the model: it fits the pads to the datasheet frame of its table (not to pattern.py),
              so a mirrored or turned socket, a mouth that does not face WEST at the edge and a blocked card path all fail.  Its strip for
              a reversed card (Molex note 9 + 0.25) reaches the land JP4-3 from YC 12.939 on.  The Molex entry comes from tools/mating.json or, while
              the release tables are not installed, from mating.proposed.json beside this file
  molex_ko    every Top track, Top via land and foreign Top pad >= 0.09 from every pattern prohibition area (absolute)
  bodies      X3 housing to every other Top body >= 0.254 (nominal and maximum), to foreign Top pads >= 0.10 (nominal), never over one
              (maximum), inside the outline; JP3 / JP4 lands >= 0.20 from X3 pads; moved parts >= 0.254 (or no worse than the base);
              release body gate on the model; the card's way out (WEST) free of Top bodies; Molex note 9 area free of bodies
  gnd_ties    G1-G4 two, 6 and B one path of their own to L2 within 1.0 mm (laser in the pad preferred); X3-4 one to L5; a moved
              capacitor's GND pad one within 1.0 mm.  A path is a via land at least 0.05 deep on the pad, or a track of 0.15 or more
  power       DC resistance of VU, USB5V0 and VBATT, base against plan: FAIL above +20 %; narrowest width of the main path
  pin_caps    the same for each supply pin to its own capacitor
  power_geom  new VU copper under 0.30 FAIL, under 0.40 WARN; a VU layer change with a single via or stack WARN
  broadside   new VU / USB5V0 copper on L3 over FB1-3, VC3, PROG, CLPROG copper on L4 and the reverse: WARN above 1 mm
  sd_lengths  FPGA ball to card contact, FAIL above 60 mm (SD-CMD 66.7 and SD-DAT0 61.4 are over it on the base: these two fail only
              when the plan makes them longer), SD-CLK above 55 mm (SPEC.md) likewise; spread, via sites and branches printed
"""
import json
import math
import os
import sys
from collections import defaultdict

sys.dont_write_bytecode = True
HERE = os.path.dirname(os.path.abspath(__file__)).replace(chr(92), '/')
for _p in (HERE, HERE + '/lib'):
    if _p not in sys.path:
        sys.path.insert(0, _p)
import pattern as P  # noqa: E402
import geo as G  # noqa: E402
import copper as K  # noqa: E402
import body_check as BC  # noqa: E402
import release_body_gate as RBG  # noqa: E402
import mating_gate as MT  # noqa: E402

XF_WIN, YC_WIN = (0.50, 0.80), (11.1, 12.93)
MOVABLE = ('C148', 'C167', 'R34', 'R35')
KO_GAP, CC, CC_X2, LIMIT = 0.09, 0.254, 0.05, 0.20
SD_MAX = 72.0                                                               # mm, FPGA ball to card contact (SPEC.md; base worst 66.7)
CLK_MAX = 55.0                                                              # the same for SD-CLK (SPEC.md)
SD = ('SD-CLK', 'SD-CMD', 'SD-DAT0', 'SD-DAT1', 'SD-DAT2', 'SD-DAT3')
QUIET = ('PWR_FB1', 'PWR_FB2', 'PWR_FB3', 'PWR_FB3_FF', 'PWR_VC3', 'PWR_VC3_RC', 'PWR_PROG', 'PWR_CLPROG')
NOTE_ONLY = [('VIN1 to C149', ('U8', '5'), ('C149', '2'))]                     # named by the brief; printed, not judged
SUPPLY = {'VU': [(('U8', '24'), q) for q in (('U8', '5'), ('U8', '18'), ('U8', '11'), ('U7', '1'), ('X2', '22'), ('L8', '2'),
                                            ('C147', '2'), ('C78', '2'))],
          'USB5V0': [(('X1', '1'), ('U8', '25'))], 'VBATT': [(('X4', '1'), ('U8', '23'))]}
# docs/ltc3556.md: C149 went to U7 when VCC1V0 did, C167 is the VIN1 bypass since then
PIN_CAP = {'VU': [('VIN1', ('U8', '5'), ('C167', '2')), ('VIN2', ('U8', '18'), ('C160', '2')), ('VIN3', ('U8', '11'), ('C148', '2')),
                  ('VOUT', ('U8', '24'), ('C147', '2')), ('U7 VIN', ('U7', '1'), ('C149', '2'))],
           'USB5V0': [('VBUS', ('U8', '25'), ('C150', '2'))], 'VBATT': [('BAT', ('U8', '23'), ('C151', '2'))]}
PLANE = {'GND': 'L2-GND', 'VCC3V3': 'L5-VCC3V3'}
CARD_HALF = 5.5                                                             # microSD card 11.0 mm wide


def placement(c, put):
    f, w = [], []
    xf, yc = c['des']['xf'], c['des']['yc']
    if not XF_WIN[0] - 1e-9 <= xf <= XF_WIN[1] + 1e-9:
        f.append('XF %.3f outside %.2f .. %.2f' % (xf, *XF_WIN))
    if not YC_WIN[0] - 1e-9 <= yc <= YC_WIN[1] + 1e-9:
        f.append('YC %.3f outside %.2f .. %.2f' % (yc, *YC_WIN))
    for ref in c['des']['moves']:
        if ref not in MOVABLE:
            f.append('%s may not move (only %s)' % (ref, ', '.join(MOVABLE)))
    want = c['B']['pads']
    now = {p['pad']: p for p in c['res']['pads'] if p['ref'] == 'X3'}
    if set(now) != set(P.PADS):
        f.append('X3 pads %s, the Molex has %s' % (sorted(now), sorted(P.PADS)))
    for n in sorted(set(now) & set(want)):
        if now[n]['net'] != P.NETS[n]:
            f.append('X3-%s is on %r, must be %r' % (n, now[n]['net'], P.NETS[n]))
        if any(abs(a - b) > 2e-3 for a, b in zip(G.pbox(now[n]), want[n])) or now[n]['layers'] != ['Top Layer']:
            f.append('X3-%s is not at the pattern position' % n)
    old = {p['pad']: p['net'] for p in c['base']['pads'] if p['ref'] == 'X3'}
    if set(now) == set(P.PADS):                                             # against the 3M on the board, not against pattern.py
        was = {p['pad']: p for p in c['base']['pads'] if p['ref'] == 'X3'}
        order = lambda q: [n for n in sorted('12345678', key=lambda n: q[n]['y'])]
        if order(now) != order(was):
            f.append('X3 contacts from south to north are %s, on the 3M %s: mirrored or turned' % (''.join(order(now)), ''.join(order(was))))
        if not max(now[n]['x'] for n in '12345678') < min(now[n]['x'] for n in ('G3', 'G4')):
            f.append('X3 contacts are not west of the rear shell pads: the card mouth does not face WEST')
    f += ['X3-%s net changed %r -> %r' % (n, old[n], P.NETS[n]) for n in old if old[n] != P.NETS[n]]
    e = P.EJECT - xf
    put('placement', f, w, 'XF %.3f YC %.3f, moved %s; ejected card %.2f, locked %.2f, pushed %.2f mm past the edge' % (
        xf, yc, sorted(c['des']['moves']) or 'nothing', e, 2.80 - xf, 1.90 - xf))


def mating_board(M, D):
    """the model in the form tools/mating_gate.py reads from a PcbDoc"""
    cm, fp = {x['ref']: x for x in D['comps']}, {}
    for p in M['pads']:
        x = cm.get(p['ref'])
        if x:
            lay = G.pad_layers(p)
            fp.setdefault(p['ref'], {'ref': p['ref'], 'pattern': x['pattern'], 'side': 'Top' if x['layer'] == 'TOP' else 'Bottom', 'rot': x['rot'],
                                     'pads': []})['pads'].append({'pad': p['pad'], 'xy': [p['x'], p['y']], 'box': list(G.pbox(p)),
                                                                  'top': 'Top Layer' in lay, 'bottom': 'Bottom Layer' in lay, 'drill': p['drill']})
    w, h = M['board']['w'], M['board']['h']
    return {'outline': [[0, 0], [w, 0], [w, h], [0, h]], 'fps': list(fp.values())}


def mating(c, put):
    table, src = MT.load_table(G.TOOLS + '/mating.json'), 'tools/mating.json'
    pat = next(x['pattern'] for x in c['comps']['comps'] if x['ref'] == 'X3')
    if pat not in table['footprints'] and os.path.exists(HERE + '/mating.proposed.json'):
        new = MT.load_table(HERE + '/mating.proposed.json')['footprints']
        if pat in new:
            table['footprints'][pat], src = new[pat], 'mating.proposed.json'
    heights = MT.heights_table(G.TOOLS + '/body_heights.json')
    res, f, w = MT.judge(mating_board(c['res'], c['comps']), table, heights, 'model', quiet=True)
    _, f0, w0 = MT.judge(mating_board(c['base'], c['comps_base']), MT.load_table(G.TOOLS + '/mating.json'), heights, 'base', quiet=True)
    r = res.get('X3', {})
    put('mating', [x for x in f if x not in f0], [x for x in w if x not in w0], 'X3 %s (%s): %s side, mouth %s, face %s mm from the %s edge, '
        'ejected card end %s mm past it' % (pat, src, r.get('side'), r.get('dir_compass'), (r.get('face_out') or ['?'])[0], r.get('edge_compass'),
                                            r.get('grip_out')))


def ko_hits(M, areas, skip=('X3',)):
    """Top copper nearer than 0.09 to a prohibition area: [(gap, area numbers, kind, object)], and the nearest clean object"""
    hit, clean = [], (9.0, 'n/a')
    for k, o in G.objs(M):
        if 'Top Layer' not in G.layers_of(k, o) or (k == 'p' and o['ref'] in skip):
            continue
        q = G.bbox(k, o)
        d = {i: G.obj_box(k, o, b) for i, b in enumerate(areas) if G.box_box(q, b) < 1.0}
        bad = [i for i, g in d.items() if g < KO_GAP - 1e-4]
        if bad:
            hit.append((min(d.values()), bad, k, o))
        elif d:
            clean = min(clean, (min(d.values()), G.desc(k, o)))
    return sorted(hit, key=lambda r: (r[0], r[3]['net'])), clean


def molex_ko(c, put):
    hit, clean = ko_hits(c['res'], c['B']['ko'])
    put('molex_ko', ['%.3f from area %s: %s' % (g, '+'.join(map(str, a)), G.desc(k, o)) for g, a, k, o in hit], [],
        'Top objects inside or under %.2f from a prohibition area: %d; nearest allowed copper %.3f %s' % ((KO_GAP, len(hit)) + clean))


def bodies(c, put):
    f, w, info = [], [], []
    PB, BB = BC.build(c['res'], c['comps']), BC.build(c['base'], c['comps_base'])
    W, H = c['res']['board']['w'], c['res']['board']['h']
    r0 = {tuple(r[:5]): r[5] for r in BC.check(BB, None, 0.10)}
    for r in BC.check(PB, None, 0.10):
        if tuple(r[:5]) not in r0 or r[5] < r0[tuple(r[:5])] - 1e-6:
            (f if r[5] < 0 else w).append('body_check %s %.3f' % (' '.join(str(x) for x in r[:5]), r[5]))
    try:
        RBG.judge(c['res'], c['comps'], 0.10, 'model', quiet=True)
    except RuntimeError as e:
        f.append('release body gate: %s; %s' % (e, '; '.join(RBG.unmodelled(c['comps'])[:3])))
    near = lambda box, side, me: sorted((round(BC.gap(box, b), 4), o) for o, v in PB[side].items() if o.split('[')[0] != me for b in v['body'])
    if c['x3']:
        for tag, key, pad_lim in (('nominal', 'body', 0.10), ('maximum', 'body_max', 0.0)):
            box = c['B'][key]
            lst = near(box, 'Top', 'X3')
            info.append('X3 %s body %s nearest %s' % (tag, [round(v, 3) for v in box], lst[:3]))
            f += ['Component Clearance X3 %s body to %s %.3f < %.3f' % (tag, o, g, CC) for g, o in lst if g < CC - 1e-4]
            if min(box[0], box[1], W - box[2], H - box[3]) < -1e-6:
                f.append('X3 %s body leaves the outline: %s' % (tag, box))
            for o, v in PB['Top'].items():
                for pb, p in v['pads']:
                    g = BC.gap(box, pb)
                    if o != 'X3' and g < pad_lim - 1e-6:
                        f.append('X3 %s body %.3f from pad %s-%s' % (tag, g, o, p['pad']))
                    elif o != 'X3' and g < 0.10:
                        w.append('X3 %s body %.3f from pad %s-%s' % (tag, g, o, p['pad']))
        for o, v in PB['Top'].items():
            for b in v['body']:
                if o != 'X3' and BC.gap(c['B']['note9'], b) < 0:
                    f.append('body %s in the reversed-card area of Molex note 9' % o)
            for pb, p in v['pads']:
                if o != 'X3' and BC.gap(c['B']['note9'], pb) < 0:
                    w.append('land %s-%s in the reversed-card area of Molex note 9 (%.3f deep): no header on the Top there' % (
                        o, p['pad'], -BC.gap(c['B']['note9'], pb)))
        x3 = [p for p in c['res']['pads'] if p['ref'] == 'X3']
        jp = sorted((round(G.pad_pad(a, b), 4), 'X3-%s / %s-%s' % (a['pad'], b['ref'], b['pad'])) for a in x3 for b in c['res']['pads']
                    if b['ref'] in ('JP3', 'JP4'))
        info.append('JP3 / JP4 lands to X3 pads: nearest %s' % (jp[0],))
        f += ['JP land %.3f < 0.20: %s' % r for r in jp if r[0] < 0.20 - 1e-4]
        hd = min(b['y'] for b in c['res']['pads'] if b['ref'] in ('JP3', 'JP4')) - 1.27
        hd -= c['B']['body_max'][3]
        (w if hd < 0 else info).append('a 2.54 mm header housing on the Top at JP3 / JP4 (DNS) would stand %.3f from the maximum body '
                                       '(3M on the base: 0.030)' % hd)
        cy = c['des']['yc'] + P.CARD_CX - 6.83
        way = (-P.EJECT, cy - CARD_HALF, c['des']['xf'], cy + CARD_HALF)
        hit = [o for o, v in PB['Top'].items() if o != 'X3' and any(BC.gap(way, b) < 0 for b in v['body'])]
        f += ['%s stands in the card path %s' % (o, [round(v, 2) for v in way]) for o in hit]
        info.append('card path WEST y %.2f..%.2f free' % (way[1], way[3]) if not hit else 'card path blocked')
    for ref in sorted(c['des']['moves']):
        side = 'Bottom' if any(x['ref'] == ref and x['layer'] == 'BOTTOM' for x in c['comps']['comps']) else 'Top'
        for box in PB[side].get(ref, {}).get('body', []):
            if min(box[0], box[1], W - box[2], H - box[3]) < -1e-6:
                f.append('%s body leaves the outline' % ref)
            lst = near(box, side, ref)
            info.append('%s nearest %s' % (ref, lst[:3]))
            for g, o in lst:
                old = min([BC.gap(a, b) for a in BB[side][ref]['body'] for b in BB[side].get(o, {}).get('body', [])] or [9])
                if g < (CC_X2 if o.startswith('X2') else CC) - 1e-4 and g < old - 1e-4:
                    f.append('Component Clearance %s to %s %.3f < %.3f (base %.3f)' % (ref, o, g, CC_X2 if o.startswith('X2') else CC, old))
    put('bodies', f, w, info[0] if info else 'no X3 change', info[1:])


# ------------------------------------------------------------------------------------------------ ties
def reaches(M, v, layer):
    on, seen, grew = set(v['span']), [v], True
    pool = [o for o in M['vias'] if o['net'] == v['net'] and math.hypot(o['x'] - v['x'], o['y'] - v['y']) < 1.0]
    while grew:
        grew = False
        for o in pool:
            if not any(o is s for s in seen) and any(math.hypot(o['x'] - s['x'], o['y'] - s['y']) <= (o['size'] + s['size']) / 2 and
                                                     set(o['span']) & set(s['span']) for s in seen):
                seen.append(o)
                on |= set(o['span'])
                grew = True
    return layer in on


def ties(M, p, plane, limit=1.0, min_w=0.15):
    """vias of the pad's net joined to the pad on its own layer and reaching the plane: [(centre to pad edge, track width, via)]"""
    lay = p['layers'][0]
    tr = [t for t in M['tracks'] if t['net'] == p['net'] and t['layer'] == lay and G.obj_box('t', t, G.pbox(p)) < limit + 0.5 and
          t['w'] >= min_w - 1e-6]
    hop, left = [], list(tr)
    front = [('p', p)]
    while front:
        nxt = [t for t in left if any(G.gap(k, o, 't', t) <= 1e-4 for k, o in front)]
        left = [t for t in left if not any(t is n for n in nxt)]
        hop += nxt
        front = [('t', t) for t in nxt]
    out = []
    for v in M['vias']:
        if v['net'] != p['net'] or lay not in v['span']:
            continue
        d = G.C.pad_point(p, v['x'], v['y'])
        if d > limit + 1e-6:
            continue
        w = 9.0 if d - v['size'] / 2 <= -0.05 + 1e-6 else max([t['w'] for t in hop if G.gap('t', t, 'v', v) <= 1e-4] or [0])
        if w and reaches(M, v, plane):
            out.append((round(d, 3), w, v))
    return sorted(out, key=lambda r: r[0])


def gnd_ties(c, put):
    f, w, info = [], [], []
    M = c['res']
    x3 = {p['pad']: p for p in M['pads'] if p['ref'] == 'X3'}
    if c['x3']:
        need = {'G1': 2, 'G2': 2, 'G3': 2, 'G4': 2, '6': 1, 'B': 1}
        got = {n: ties(M, x3[n], 'L2-GND') for n in need}
        for n, k in need.items():                                      # a via serves the pad it is nearest to, no other
            own = [r for r in got[n] if not any(m != n and any(q[2] is r[2] and q[0] < r[0] - 1e-9 for q in got[m]) for m in need)]
            sites = {(round(r[2]['x'], 3), round(r[2]['y'], 3)): r for r in reversed(own)}
            inpad = sum(1 for r in sites.values() if r[0] <= 1e-6)
            info.append('X3-%-2s %d own ties to L2, %d in the pad%s' % (n, len(sites), inpad, '; nearest %.3f mm at (%.3f,%.3f) %s' % (
                own[0][0], own[0][2]['x'], own[0][2]['y'], G.vtype(own[0][2])) if own else ''))
            if len(sites) < k:
                f.append('X3-%s has %d own path(s) to L2 within 1.0 mm, needs %d' % (n, len(sites), k))
            elif not inpad:
                w.append('X3-%s: no tie stands in the pad' % n)
        t4 = ties(M, x3['4'], 'L5-VCC3V3')
        info.append('X3-4  %d ties to L5%s' % (len(t4), ', nearest %.3f mm' % t4[0][0] if t4 else ''))
        if not t4:
            f.append('X3-4 has no path to L5 within 1.0 mm')
    for ref in sorted(c['des']['moves']):
        for p in M['pads']:
            if p['ref'] == ref and p['net'] in ('GND', 'VCC3V3') and not p['drill']:
                pl = 'L2-GND' if p['net'] == 'GND' else 'L5-VCC3V3'
                a = ties(M, p, pl)
                b = ties(c['base'], next(q for q in c['base']['pads'] if (q['ref'], q['pad']) == (ref, p['pad'])), pl)
                info.append('%s-%s %s: %d ties (base %d)%s' % (ref, p['pad'], p['net'], len(a), len(b), ', nearest %.3f' % a[0][0] if a else ''))
                if p['net'] == 'GND' and ref.startswith('C') and not a:
                    f.append('%s-%s has no path to L2 within 1.0 mm' % (ref, p['pad']))
                elif len(a) < len(b):
                    w.append('%s-%s: %d plane ties, base %d' % (ref, p['pad'], len(a), len(b)))
    put('gnd_ties', f, w, 'X3 ground pads, X3-4 and moved capacitors' if info else 'no X3 change, nothing moved', info)


# ------------------------------------------------------------------------------------------------ supplies
def measure(M, g=0.025):
    """resistances and main paths of the supplies: {net: {name: (mOhm, path)}}"""
    out = {}
    for net in SUPPLY:
        fld, gr = K.Field(M, net, g), K.Net(M, net)
        row = {}
        for a, b in SUPPLY[net] + [(x, y) for _, x, y in PIN_CAP[net] + (NOTE_ONLY if net == 'VU' else [])]:
            q = gr.path(gr.pad(*a), gr.pad(*b), 'res')
            row['%s-%s > %s-%s' % (a + b)] = (fld.resistance(a, b), q and (round(q['mm'], 2), q['vias'], q['min_w'], q['at'], {
                '%s %.2f' % k: round(v, 2) for k, v in sorted(q['runs'].items())}))
        out[net] = row
    return out


def power(c, put):
    m0, m1 = c['power0'], measure(c['res'])
    c['power1'] = m1
    for name, table in (('power', {n: [('', a, b) for a, b in v] for n, v in SUPPLY.items()}), ('pin_caps', PIN_CAP)):
        f, info, worst = [], [], (0.0, 'none')
        for net, rows in table.items():
            for tag, a, b in rows:
                k = '%s-%s > %s-%s' % (a + b)
                (r0, p0), (r1, p1) = m0[net][k], m1[net][k]
                d = (r1 / r0 - 1) * 100 if r1 == r1 and r1 != float('inf') else float('inf')
                worst = max(worst, (d, k))
                txt = '%-6s %s%-16s %8.3f -> %8.3f mOhm (%+.1f %%)' % (net, tag + ' ' if tag else '', k, r0, r1, d)
                info.append(txt + (' | main path %.2f mm, %d via sites, narrowest %.3f (%s); base %.2f mm, narrowest %.3f' % (
                    p1[0], p1[1], p1[2] or 0, p1[3], p0[0], p0[2] or 0) if p1 else ' | NOT CONNECTED'))
                if not d <= LIMIT * 100 + 1e-6:
                    f.append('%s: %s' % (net, txt.split('  ', 1)[-1].strip()))
        if name == 'pin_caps':
            for tag, a, b in NOTE_ONLY:
                k = '%s-%s > %s-%s' % (a + b)
                info.append('VU     %s %s %.3f -> %.3f mOhm (not judged: C149 is the capacitor of U7)' % (tag, k, m0['VU'][k][0], m1['VU'][k][0]))
        put(name, f, [], 'worst change %+.1f %% (%s), limit +20 %%' % worst, info)


def stacks(M, net):
    s = defaultdict(list)
    for v in M['vias']:
        if v['net'] == net:
            s[(round(v['x'], 3), round(v['y'], 3))].append(v)
    return s


def power_geom(c, put):
    f, w, info = [], [], []
    for t in c['add_t']:
        if t['net'] == 'VU' and t['w'] < 0.40 - 1e-4:
            (f if t['w'] < 0.30 - 1e-4 else w).append('VU track under %s: %s' % ('0.30' if t['w'] < 0.30 - 1e-4 else '0.40', G.desc('t', t)))
    new = {G.vk(v) for v in c['add_v']}
    S = stacks(c['res'], 'VU')
    lay = {q: {l for v in vs for l in v['span']} & set(G.ROUTE) for q, vs in S.items()}
    for q, vs in sorted(S.items()):
        if any(G.vk(v) in new for v in vs) and len(lay[q]) > 1:
            mates = [o for o in S if o != q and math.hypot(o[0] - q[0], o[1] - q[1]) <= 2.0 and len(lay[o] & lay[q]) > 1]
            info.append('VU layer change at (%.3f,%.3f) %s: %d more within 2 mm' % (q[0], q[1], '/'.join(sorted(l[:2] for l in lay[q])), len(mates)))
            if not mates:
                w.append('VU layer change at (%.3f,%.3f) stands alone: two vias or stacks in parallel wanted' % q)
    put('power_geom', f, w, 'new VU tracks under 0.40: %d; new VU layer changes: %d' % (len(f) + len([x for x in w if 'track' in x]), len(info)), info)


def broadside(c, put):
    """length of new supply copper whose projection overlaps quiet-node copper on the other inner layer"""
    w, info, tot = [], [], 0.0
    quiet = [t for t in c['res']['tracks'] if t['net'] in QUIET]
    for t in c['add_t']:
        if t['net'] not in ('VU', 'USB5V0', 'VBATT') or t['layer'] not in ('L3-SIG', 'L4-SIG'):
            continue
        other = 'L4-SIG' if t['layer'] == 'L3-SIG' else 'L3-SIG'
        for lay, reach, what in ((other, 0.0, 'broadside'), (t['layer'], 0.30, 'beside (< 0.30) on the same layer')):
            by = defaultdict(float)
            L = G.tlen(t)
            n = max(1, int(L / 0.02))
            near = [q for q in quiet if q['layer'] == lay and G.box_box(G.bbox('t', q), G.bbox('t', t)) <= reach]
            for k in range(n):
                x, y = t['x1'] + (t['x2'] - t['x1']) * (k + 0.5) / n, t['y1'] + (t['y2'] - t['y1']) * (k + 0.5) / n
                for net in {q['net'] for q in near if G.C.seg_dist(*G.seg(q), x, y) < (q['w'] + t['w']) / 2 + reach}:
                    by[net] += L / n
            for net, mm in sorted(by.items()):
                info.append('%s %.2f mm %s %s on %s: %s' % (t['net'], mm, what, net, lay, G.desc('t', t)))
                if what == 'broadside':
                    tot += mm
    if tot > 1.0:
        w.append('%.2f mm of new supply copper runs broadside to FB / VC3 / PROG / CLPROG copper (aim <= 1 mm)' % tot)
    put('broadside', [], w, 'overlap length %.2f mm (WARN above 1.00)' % tot, info)


def sd_lengths(c, put):
    f, w, info, rows = [], [], [], {}
    for net in SD:
        ball = next(p['pad'] for p in c['base']['pads'] if p['ref'] == 'U1' and p['net'] == net)
        pad = next(n for n, v in P.NETS.items() if v == net)
        r = []
        for M in (c['base'], c['res']):
            g = K.Net(M, net)
            q = g.path(g.pad('U1', ball), g.pad('X3', pad))
            r.append((q, g.stubs(q) if q else [], sum(G.tlen(t) for t in g.T)))
        (q0, s0, l0), (q1, s1, l1) = r
        if not q1:
            f.append('%s: no copper path U1-%s -> X3-%s' % (net, ball, pad))
            continue
        rows[net] = q1['mm']
        show = lambda s: ', '.join('%.2f to %s' % x for x in s[:3] if x[0] > 0.3) or 'none'
        info.append('%-7s U1-%-3s -> X3-%s  %6.2f -> %6.2f mm (%+.2f), %d -> %d via sites, net copper %.2f -> %.2f; branches %s (base %s)' % (
            net, ball, pad, q0['mm'], q1['mm'], q1['mm'] - q0['mm'], q0['vias'], q1['vias'], l0, l1, show(s1), show(s0)))
        top = CLK_MAX if net == 'SD-CLK' else SD_MAX
        if q1['mm'] > top and q1['mm'] > q0['mm'] + 0.01:
            f.append('%s is %.2f mm (limit %.0f; base %.2f)' % (net, q1['mm'], top, q0['mm']))
        elif q1['mm'] > top and c['x3']:
            w.append('%s is %.2f mm, over %.0f like the base (%.2f)' % (net, q1['mm'], top, q0['mm']))
        if s1 and s1[0][0] > (s0[0][0] if s0 else 0) + 1.0:
            w.append('%s: longest branch %.2f mm to %s, base %.2f' % (net, s1[0][0], s1[0][1], s0[0][0] if s0 else 0))
    if rows:
        lo, hi = min(rows.values()), max(rows.values())
        s = 'longest %.1f mm (%.0f ps at 6.7 ps/mm), spread %.1f mm = %.0f ps' % (hi, hi * 6.7, hi - lo, (hi - lo) * 6.7)
    put('sd_lengths', f, w, s if rows else 'no path', info)


def run(c, put):
    if c['x3']:
        placement(c, put)
        molex_ko(c, put)
    mating(c, put)
    bodies(c, put)
    gnd_ties(c, put)
    power(c, put)
    power_geom(c, put)
    broadside(c, put)
    sd_lengths(c, put)


if __name__ == '__main__':
    import harness as H
    d = os.path.abspath(sys.argv[1])
    rep = H.Report()
    run(H.context(d, rep.put), rep.put)
    print(rep.text('gates_mx ' + os.path.basename(d)))
    sys.exit(1 if rep.failed() else 0)
