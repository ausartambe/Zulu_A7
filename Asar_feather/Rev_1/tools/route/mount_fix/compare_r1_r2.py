"""Rev 1 vs Rev 2 inside every region the merged Rev 2 mount_fix delta touches (+ 1.0 mm margin). Read-only.

    python -B compare_r1_r2.py            (plain python; prints the report, writes compare.txt in this folder)

Regions (one per hole, from the Rev 2 merged delta Rev_2/tools/route/mount_fix/{plan,parts,silk}.json):
  the bounding box of every removed and added track (with w/2) and via (with size/2), every moved pad at its FROM and
  TO position (extent box), every silk primitive a silk op touches (old and new), grown by MARGIN = 1.0 mm.
Compared inside each region (an object belongs if its extent box meets the region box):
  * copper: pads (every field), tracks and vias (exact dicts, multisets) of the two route_model base models, all layers;
  * bodies: body_gate/comps.json entries (layer, rot, pattern) of every part with a pad in the region, and the 'mech'
    table;
  * Components6 of every such part (layer, x, y, rotation, NameOn, CommentOn, pattern), decoded from each PcbDoc;
  * overlay silk (Texts6 / Arcs6 / Tracks6 / Fills6 on Top/Bottom Overlay, owned and free) decoded from each PcbDoc;
  * every silk op 'old' primitive found exactly once in each board.
Board-wide context: Rules6 rule records (every enabled rule, all fields but UNIQUEID), the outline (Board6 extents),
plane assignment, the X2 NPTH holes, and a summary of where the two boards differ outside the regions."""
import collections
import json
import os
import struct
import sys

sys.dont_write_bytecode = True
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(1, os.path.normpath(os.path.join(HERE, '..', '..')))
import silk_decode  # noqa: E402
import route_conn as RC  # noqa: E402  (Rev_1/tools/route_conn.py, byte-identical to Rev 2's)

R1 = os.path.normpath(os.path.join(HERE, '..', '..', '..'))
R2 = os.path.normpath(os.path.join(R1, '..', 'Rev_2'))
M2DIR = os.path.join(R2, 'tools', 'route', 'mount_fix')
B1 = os.path.join(R1, 'Asar_feather.PrjPcb', 'asar_feather.PcbDoc')
B2 = os.path.join(R2, 'Asar_feather.PrjPcb', 'asar_feather.PcbDoc')
MARGIN = 1.0
HOLES = {'A': (2.54, 2.54), 'B': (2.54, 20.32), 'C': (48.26, 2.54), 'D': (48.26, 20.32)}
OUT = []
INTERACT = {}
REUSE = {'blockers': 0}     # differences that would forbid reusing the plan objects unchanged


def block(n=1):
    REUSE['blockers'] += n


def say(*a):
    s = ' '.join(str(x) for x in a)
    OUT.append(s)
    print(s)


def load(p):
    return json.load(open(p))


def k(o):
    return json.dumps(o, sort_keys=True)


STACK = ['Top Layer', 'L2-GND', 'L3-SIG', 'L4-SIG', 'L5-VCC3V3', 'Bottom Layer']


def lay(kind, o):
    if kind == 'p':
        return o['layers'] or (STACK if o['drill'] > 0 else [])
    return [o['layer']] if kind == 't' else o['span']


def gap(a, b):
    """copper gap between ('t'|'v'|'p', obj) pairs: exact segments, round via lands, pads as route_conn shapes"""
    ka, oa = a
    kb, ob = b
    if ka == 'p' and kb == 'p':                       # pads as extent boxes
        a, b = box_p(oa), box_p(ob)
        return (max(a[0] - b[2], b[0] - a[2], 0) ** 2 + max(a[1] - b[3], b[1] - a[3], 0) ** 2) ** 0.5
    if ka == 'p':
        return gap(b, a)
    if kb == 'p':
        if ka == 't':
            return RC.pad_seg(ob, (oa['x1'], oa['y1'], oa['x2'], oa['y2'])) - oa['w'] / 2
        return RC.pad_point(ob, oa['x'], oa['y']) - oa['size'] / 2
    if ka == 't' and kb == 't':
        return RC.seg_seg((oa['x1'], oa['y1'], oa['x2'], oa['y2']), (ob['x1'], ob['y1'], ob['x2'], ob['y2'])) - \
            oa['w'] / 2 - ob['w'] / 2
    if ka == 'v' and kb == 'v':
        return ((oa['x'] - ob['x']) ** 2 + (oa['y'] - ob['y']) ** 2) ** 0.5 - oa['size'] / 2 - ob['size'] / 2
    t, v = (oa, ob) if ka == 't' else (ob, oa)
    return RC.seg_dist(t['x1'], t['y1'], t['x2'], t['y2'], v['x'], v['y']) - t['w'] / 2 - v['size'] / 2


def desc(x):
    if x is None:
        return '-'
    kind, o = x
    if kind == 'p':
        return 'pad %s-%s %s' % (o['ref'], o['pad'], o['net'])
    if kind == 't':
        return 'track %s %s (%.3f,%.3f)-(%.3f,%.3f)' % (o['net'], o['layer'], o['x1'], o['y1'], o['x2'], o['y2'])
    return 'via %s (%.3f,%.3f)' % (o['net'], o['x'], o['y'])


def nearest(x, y):
    return min(HOLES, key=lambda h: (HOLES[h][0] - x) ** 2 + (HOLES[h][1] - y) ** 2)


def box_t(t):
    r = t['w'] / 2
    return (min(t['x1'], t['x2']) - r, min(t['y1'], t['y2']) - r, max(t['x1'], t['x2']) + r, max(t['y1'], t['y2']) + r)


def box_v(v):
    r = v['size'] / 2
    return (v['x'] - r, v['y'] - r, v['x'] + r, v['y'] + r)


def box_p(p, x=None, y=None):
    x = p['x'] if x is None else x
    y = p['y'] if y is None else y
    return (x - p['w'] / 2, y - p['h'] / 2, x + p['w'] / 2, y + p['h'] / 2)


def box_silk(kind, g):
    if kind == 'arc':
        r = g['r'] + g['w'] / 2
        return (g['x'] - r, g['y'] - r, g['x'] + r, g['y'] + r)
    if kind in ('track', 'fill'):
        r = g.get('w', 0) / 2
        return (min(g['x1'], g['x2']) - r, min(g['y1'], g['y2']) - r, max(g['x1'], g['x2']) + r, max(g['y1'], g['y2']) + r)
    # text: ink box (board_pictures.ink_width advance table, as Rev 2 mount_fix/checks.py), stroke included
    t, h = g['text'] or ' ', g['h']
    w = (sum(5 / 6 if c in '1I' else 1.0 for c in t[:-1]) + (1 / 3 if t[-1] in '1I' else 2 / 3)) * h
    e, x, y = g.get('stroke', 0) / 2, g['x'], g['y']
    r = int(round(g['rot'])) % 360
    return {0: (x - e, y - e, x + w + e, y + h + e), 90: (x - h - e, y - e, x + e, y + w + e),
            180: (x - w - e, y - h - e, x + e, y + e), 270: (x - e, y - w - e, x + h + e, y + e)}[r]


def union(bs):
    return (min(b[0] for b in bs), min(b[1] for b in bs), max(b[2] for b in bs), max(b[3] for b in bs))


def grow(b, m):
    return (b[0] - m, b[1] - m, b[2] + m, b[3] + m)


def meets(a, b):
    return a[0] <= b[2] and b[0] <= a[2] and a[1] <= b[3] and b[1] <= a[3]


def fills(path):
    """overlay fills (Fills6): layer @0, component @7, corners @13 / @21, rotation @29"""
    d = silk_decode.load(path)
    comps = [silk_decode.kv(r) for r in silk_decode.split_ascii(d['Components6/Data'])]
    out = []
    if 'Fills6/Data' not in d:
        return out
    for _, (s,) in silk_decode.split_bin(d['Fills6/Data'], 1):
        if s[0] not in silk_decode.LAYERS:
            continue
        c = struct.unpack_from('<H', s, 7)[0]
        x1, y1, x2, y2 = struct.unpack_from('<4i', s, 13)
        U = silk_decode.U
        out.append({'layer': silk_decode.LAYERS[s[0]],
                    'owner': None if c == 0xFFFF else comps[c].get('SOURCEDESIGNATOR'),
                    'x1': round(x1 * U, 4), 'y1': round(y1 * U, 4), 'x2': round(x2 * U, 4), 'y2': round(y2 * U, 4),
                    'rot': struct.unpack_from('<d', s, 29)[0]})
    return out


def rules(path):
    d = silk_decode.load(path)['Rules6/Data'].decode('latin-1')
    out = {}
    for r in d.split(chr(0)):
        if 'RULEKIND=' in r:
            kv = dict(x.split('=', 1) for x in r.strip('|').split('|') if '=' in x)
            kv.pop('UNIQUEID', None)
            out[kv.get('NAME')] = kv
    return out


def board6(path):
    return silk_decode.kv(silk_decode.load(path)['Board6/Data'])


def main():
    plan, parts, silk = (load(os.path.join(M2DIR, n)) for n in ('plan.json', 'parts.json', 'silk.json'))
    m1 = load(os.path.join(HERE, 'model_base.json'))
    m2 = load(os.path.join(M2DIR, 'model_base.json'))
    mp2 = load(os.path.join(M2DIR, 'model_parts.json'))
    c1 = load(os.path.join(R1, 'tools', 'route', 'body_gate', 'comps.json'))
    c2 = load(os.path.join(R2, 'tools', 'route', 'body_gate', 'comps.json'))
    say('Rev 1 vs Rev 2 comparison inside the regions of the merged Rev 2 mount_fix delta (+%.1f mm)' % MARGIN)
    # ---------------------------------------------------------------- regions
    reg = collections.defaultdict(list)
    for t in plan['remove'] + plan['tracks']:
        reg[nearest((t['x1'] + t['x2']) / 2, (t['y1'] + t['y2']) / 2)].append(box_t(t))
    for v in plan['remove_vias'] + plan['vias']:
        reg[nearest(v['x'], v['y'])].append(box_v(v))
    p2 = {(p['ref'], p['pad']): p for p in m2['pads']}
    pp2 = {(p['ref'], p['pad']): p for p in mp2['pads']}
    for prt in parts:
        for pn in prt['from']['pads']:
            reg[prt['hole']].append(box_p(p2[(prt['ref'], pn)]))
            reg[prt['hole']].append(box_p(pp2[(prt['ref'], pn)]))
    for s in silk:
        if s['op'] != 'move':
            continue
        for g in (s['old'], s['new']):
            gg = dict(g)
            reg[s['hole']].append(box_silk(s['kind'], gg))
    R = {h: grow(union(bs), MARGIN) for h, bs in sorted(reg.items())}
    for h, b in R.items():
        say('  region %s: x %.3f..%.3f  y %.3f..%.3f' % (h, b[0], b[2], b[1], b[3]))

    def in_any(b):
        return [h for h, r in R.items() if meets(b, r)]

    # ---------------------------------------------------------------- copper
    ndiff = 0
    say('\n== copper (route_model base models: Rev 1 %d pads / %d tracks / %d vias, Rev 2 %d / %d / %d)' % (
        len(m1['pads']), len(m1['tracks']), len(m1['vias']), len(m2['pads']), len(m2['tracks']), len(m2['vias'])))
    for key, bx in (('pads', box_p), ('tracks', box_t), ('vias', box_v)):
        for h in R:
            A = collections.Counter(k(o) for o in m1[key] if meets(bx(o), R[h]))
            B = collections.Counter(k(o) for o in m2[key] if meets(bx(o), R[h]))
            only1, only2 = list((A - B).elements()), list((B - A).elements())
            say('  region %s %-6s: Rev 1 %4d, Rev 2 %4d, only Rev 1 %d, only Rev 2 %d' % (
                h, key, sum(A.values()), sum(B.values()), len(only1), len(only2)))
            for s in only1:
                say('      only Rev 1: ' + s)
            for s in only2:
                say('      only Rev 2: ' + s)
            ndiff += len(only1) + len(only2)
            if key == 'pads':
                block(len(only1) + len(only2))
    # every object the plan touches, exactly once in each base
    for tag, L, key in (('remove', plan['remove'], 'tracks'), ('remove_vias', plan['remove_vias'], 'vias')):
        c1n = collections.Counter(k(o) for o in m1[key])
        bad = [o for o in L if c1n[k(o)] != 1]
        say('  plan %s: %d objects, %d not exactly once in Rev 1 base' % (tag, len(L), len(bad)))
        ndiff += len(bad)
        block(len(bad))
    # interaction of every differing object with the delta: gap to the delta's NEW copper (new tracks / vias, moved pads
    # at TO) and to its REMOVED copper, on shared layers; same-net contact with a removal would change connectivity
    say('\n== interaction of the differing objects with the delta (gap on shared layers; exact geometry, route_conn)')
    plan_nets = {o['net'] for o in plan['remove'] + plan['remove_vias'] + plan['tracks'] + plan['vias']}
    plan_nets |= {pp2[(p['ref'], pn)]['net'] for p in parts for pn in p['to']['pads']}
    moved_to = [pp2[(p['ref'], pn)] for p in parts for pn in p['to']['pads']]
    newv = [dict(v, span=STACK[STACK.index(v['from']):STACK.index(v['to']) + 1]) for v in plan['vias']]
    NEW = [('t', t) for t in plan['tracks']] + [('v', v) for v in newv] + [('p', p) for p in moved_to]
    REM = [('t', t) for t in plan['remove']] + [('v', v) for v in plan['remove_vias']]
    rows = []
    for key, kind in (('tracks', 't'), ('vias', 'v')):
        A = collections.Counter(k(o) for o in m1[key])
        B = collections.Counter(k(o) for o in m2[key])
        for rev, L in (('Rev 1', (A - B).elements()), ('Rev 2', (B - A).elements())):
            for s in L:
                o = json.loads(s)
                bx = box_t(o) if kind == 't' else box_v(o)
                if not in_any(bx):
                    continue
                gn = min(((gap((kind, o), x), x) for x in NEW if set(lay(kind, o)) & set(lay(*x))),
                         key=lambda r: r[0], default=(99.0, None))
                gr = min(((gap((kind, o), x), x) for x in REM if set(lay(kind, o)) & set(lay(*x))),
                         key=lambda r: r[0], default=(99.0, None))
                rows.append((gn[0], rev, kind, o, gn, gr))
    rows.sort(key=lambda r: r[0])
    for _, rev, kind, o, gn, gr in rows:
        touch = gr[0] <= 1e-4 and gr[1] is not None and gr[1][1]['net'] == o['net']
        say('  only %s %s %-10s %-12s new copper %.4f (%s) | removed copper %.4f%s%s' % (
            rev, 'track' if kind == 't' else 'via  ', o['net'], lay(kind, o)[0] + ('' if kind == 't' else '..' + lay(kind, o)[-1]),
            gn[0], desc(gn[1]), gr[0], ' SAME-NET CONTACT WITH A REMOVAL' if touch else '',
            ' (plan net)' if o['net'] in plan_nets else ''))
    say('  nets the delta touches: %s' % ' '.join(sorted(plan_nets)))
    shared = sorted({r[3]['net'] for r in rows} & plan_nets)
    contact = [r for r in rows if r[5][0] <= 1e-4 and r[5][1] is not None and r[5][1][1]['net'] == r[3]['net']]
    near_new = min((r[0] for r in rows), default=99.0)
    say('  differing nets in the regions that the delta touches: %s' % (shared or 'none'))
    INTERACT['shared'], INTERACT['contact'], INTERACT['near'] = shared, len(contact), near_new
    # ---------------------------------------------------------------- parts in the regions
    refs = sorted({p['ref'] for p in m1['pads'] + m2['pads'] if p['ref'] and in_any(box_p(p))})
    say('\n== parts with a pad in a region (%d): %s' % (len(refs), ' '.join(refs)))
    ci1 = {c['ref']: c for c in c1['comps']}
    ci2 = {c['ref']: c for c in c2['comps']}
    say('  body_gate comps.json: mech tables equal: %s' % (c1['mech'] == c2['mech']))
    if c1['mech'] != c2['mech']:
        ndiff += 1
        block()
    for r in refs:
        if ci1.get(r) != ci2.get(r):
            say('  comps differ %s: Rev 1 %s | Rev 2 %s' % (r, ci1.get(r), ci2.get(r)))
            ndiff += 1
            block()
    s1, s2 = silk_decode.decode(B1), silk_decode.decode(B2)
    for r in refs:
        a, b = s1['comps'].get(r), s2['comps'].get(r)
        if a != b:
            say('  Components6 differ %s: Rev 1 %s | Rev 2 %s' % (r, a, b))
            ndiff += 1
            block()
    say('  comps.json and Components6 (layer, x, y, rotation, NameOn, CommentOn, pattern) checked for all %d' % len(refs))
    # ---------------------------------------------------------------- silk
    say('\n== overlay silk in the regions (owned and free texts / arcs / tracks / fills)')
    f1, f2 = fills(B1), fills(B2)
    for kind, L1, L2 in (('text', s1['texts'], s2['texts']), ('arc', s1['arcs'], s2['arcs']),
                         ('track', s1['tracks'], s2['tracks']), ('fill', f1, f2)):
        A = collections.Counter(k(o) for o in L1 if in_any(box_silk(kind, o)))
        B = collections.Counter(k(o) for o in L2 if in_any(box_silk(kind, o)))
        only1, only2 = list((A - B).elements()), list((B - A).elements())
        say('  %-5s: Rev 1 %3d, Rev 2 %3d in the regions; only Rev 1 %d, only Rev 2 %d' % (
            kind, sum(A.values()), sum(B.values()), len(only1), len(only2)))
        for tag, L, sc in (('only Rev 1', only1, s1), ('only Rev 2', only2, s2)):
            for s in L:
                o = json.loads(s)
                c = sc['comps'].get(o.get('owner')) if o.get('owner') else None
                hid = kind == 'text' and c is not None and not (c['NameOn'] if o['text'] == o['owner'] else c['CommentOn'])
                say('      %s: %s%s' % (tag, s, '   [hidden: owner %s %s False]' % (
                    o['owner'], 'NameOn' if o['text'] == o['owner'] else 'CommentOn') if hid else ''))
                if not hid:
                    ndiff += 1
                    block()
    say('  silk ops (old primitive found exactly once per board):')
    for s in silk:
        if s['op'] != 'move':
            continue
        L1 = {'arc': s1['arcs'], 'track': s1['tracks'], 'text': s1['texts']}[s['kind']]
        L2 = {'arc': s2['arcs'], 'track': s2['tracks'], 'text': s2['texts']}[s['kind']]
        want = dict(s['old'], layer=s['layer'], owner=s['owner'])
        n1 = sum(1 for o in L1 if o == want)
        n2 = sum(1 for o in L2 if o == want)
        say('    %s %-5s %-5s %-4s Rev 1 %d, Rev 2 %d' % (s['hole'], s['kind'], s['owner'] or 'free', '', n1, n2))
        if n1 != 1 or n2 != 1:
            ndiff += 1
            block()
    # ---------------------------------------------------------------- board-wide context
    say('\n== board-wide context')
    b1, b2 = board6(B1), board6(B2)
    for f in ('ORIGINX', 'ORIGINY', 'SHEETX', 'SHEETY', 'LAYERSETSCOUNT'):
        if b1.get(f) != b2.get(f):
            say('  Board6 %s differs: %s | %s' % (f, b1.get(f), b2.get(f)))
    say('  Board6 origin Rev 1 %s,%s / Rev 2 %s,%s' % (b1.get('ORIGINX'), b1.get('ORIGINY'), b2.get('ORIGINX'), b2.get('ORIGINY')))
    say('  model board %s / %s, planes %s / %s' % (m1['board'], m2['board'], m1['planes'], m2['planes']))
    ndiff += (m1['board'] != m2['board']) + (m1['planes'] != m2['planes'])
    block((m1['board'] != m2['board']) + (m1['planes'] != m2['planes']))
    npth1 = sorted((p['x'], p['y'], p['drill']) for p in m1['pads'] if p['ref'] == 'X2' and p['pad'] == '')
    npth2 = sorted((p['x'], p['y'], p['drill']) for p in m2['pads'] if p['ref'] == 'X2' and p['pad'] == '')
    say('  X2 NPTH holes equal: %s %s' % (npth1 == npth2, npth1))
    ndiff += npth1 != npth2
    block(npth1 != npth2)
    r1, r2 = rules(B1), rules(B2)
    say('  Rules6: Rev 1 %d rules, Rev 2 %d rules' % (len(r1), len(r2)))
    for n in sorted(set(r1) | set(r2)):
        if r1.get(n) != r2.get(n):
            if n not in r1 or n not in r2:
                say('    rule only in %s: %s (%s, %s, scope %s)' % ('Rev 1' if n in r1 else 'Rev 2', n,
                                                                  (r1.get(n) or r2.get(n)).get('RULEKIND'),
                                                                  (r1.get(n) or r2.get(n)).get('ENABLED'),
                                                                  (r1.get(n) or r2.get(n)).get('SCOPE1EXPRESSION')))
            else:
                diffk = sorted(kk for kk in set(r1[n]) | set(r2[n]) if r1[n].get(kk) != r2[n].get(kk))
                say('    rule %s differs in %s: %s | %s' % (n, diffk, {kk: r1[n].get(kk) for kk in diffk},
                                                          {kk: r2[n].get(kk) for kk in diffk}))
    def eff(rs, ref):
        best = None
        for kv in rs.values():
            if kv.get('ENABLED') != 'TRUE' or kv.get('RULEKIND') != 'SolderMaskExpansion':
                continue
            sc = kv['SCOPE1EXPRESSION'].strip()
            if sc == 'IsVia':
                continue
            hit = sc == 'All' or ("InComponent('%s')" % ref) in sc
            if hit and (best is None or int(kv['PRIORITY']) < best[0]):
                best = (int(kv['PRIORITY']), kv['EXPANSION'], kv['NAME'])
        return best[1:] if best else None
    md = [(r, eff(r1, r), eff(r2, r)) for r in refs if eff(r1, r) != eff(r2, r)]
    say('  effective SolderMaskExpansion of the %d parts in the regions: %s' % (
        len(refs), 'identical on both boards' if not md else md))
    block(len(md))
    for rk in ('Clearance', 'MinimumSolderMaskSliver', 'SilkToSolderMaskClearance', 'SilkToSilkClearance',
               'ComponentClearance', 'HoleToHoleClearance', 'Width', 'RoutingVias', 'PlaneClearance',
               'PolygonConnect', 'BoardOutlineClearance'):
        a = sorted(n for n, kv in r1.items() if kv.get('RULEKIND') == rk)
        b = sorted(n for n, kv in r2.items() if kv.get('RULEKIND') == rk)
        same = a == b and all(r1[n] == r2[n] for n in a)
        say('  %-26s rules %-2d / %-2d %s' % (rk, len(a), len(b), 'identical' if same else 'DIFFER'))
        if not same:
            block()
    # where the boards differ outside the regions
    say('\n== whole-board difference (context; outside the regions)')
    for key, bx in (('pads', box_p), ('tracks', box_t), ('vias', box_v)):
        A = collections.Counter(k(o) for o in m1[key])
        B = collections.Counter(k(o) for o in m2[key])
        only1 = [json.loads(s) for s in (A - B).elements()]
        only2 = [json.loads(s) for s in (B - A).elements()]
        inreg = [o for o in only1 + only2 if in_any(bx(o))]
        allb = [bx(o) for o in only1 + only2]
        say('  %-6s only Rev 1 %3d, only Rev 2 %3d; of these inside a region: %d; all within x %.2f..%.2f y %.2f..%.2f'
            % (key, len(only1), len(only2), len(inreg), *(lambda u: (u[0], u[2], u[1], u[3]))(union(allb))))
        if key == 'pads':
            say('         parts: only Rev 1 %s; only Rev 2 %s' % (sorted({o['ref'] for o in only1}),
                                                                 sorted({o['ref'] for o in only2})))
        # nearest whole-board difference to each region box
        for h, r in R.items():
            d = min((max(r[0] - b[2], b[0] - r[2], 0) ** 2 + max(r[1] - b[3], b[1] - r[3], 0) ** 2) ** 0.5 for b in allb)
            say('         nearest %s difference to region %s (already grown by %.1f): %.3f mm' % (key, h, MARGIN, d))
    say('\nCOMPARE: %s (%d differences inside the regions)' % ('IDENTICAL' if ndiff == 0 else 'DIFFERENT', ndiff))
    # the decision: the plan objects can be reused unchanged only if no difference interacts with the delta
    # (no differing object on a net the delta touches, no same-net contact with a removal, nothing within 0.25 mm
    # of the delta's new copper -- 0.25 = the widest clearance rule in play, NPTH) and the plan's objects, the moved
    # parts' pads / bodies / Components6 and the silk-op primitives are identical (counted in ndiff above)
    ok = not INTERACT['shared'] and INTERACT['contact'] == 0 and INTERACT['near'] >= 0.25 and REUSE['blockers'] == 0
    say('INTERACTION: differing nets shared with the delta %s, same-net contacts with a removal %d, nearest differing '
        'object to the delta\'s new copper %.4f mm, plan/part/silk-op blockers %d -> %s' % (
            INTERACT['shared'] or 'none', INTERACT['contact'], INTERACT['near'], REUSE['blockers'],
            'NO INTERACTION: reuse the Rev 2 plan objects unchanged, re-gate on Rev 1' if ok else 'ADAPT the plan'))
    with open(os.path.join(HERE, 'compare.txt'), 'w', newline='\n') as f:
        f.write('\n'.join(OUT) + '\n')
    return 0 if ok else 1


if __name__ == '__main__':
    sys.exit(main())
