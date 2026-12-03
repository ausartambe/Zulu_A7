"""Port of the merged Level 1 mounting-hole fix (all four corners) from Asar Feather Rev 2 to Rev 1. Read-only on both
boards and on the Rev 2 folder; writes only this folder's six build outputs.

    python -B build.py        (plain python, from anywhere)

Inputs (all md5-asserted):
  Rev_1/Asar_feather.PrjPcb/asar_feather.PcbDoc                 Rev 1 board, f1c7daee
  model_base.json                                               route_model.py of that board, 71963043 (= Rev 1
                                                                body_gate/model.json)
  ../body_gate/comps.json                                       comps_from_board.py of f1c7daee, 1e66fbc9
  Rev_2/tools/route/mount_fix/{plan,parts,silk,comps_after,model_base,model_parts,model_placed}.json
                                                                the merged, gated Rev 2 delta (its gates.txt)
  Rev_2/tools/route/body_gate/comps.json                        Rev 2 comps (base of the Rev 2 comps_after)
compare_r1_r2.py showed that the regions differ only in copper of nets the delta does not touch (USB_D_P/N 0.15 wide
on Rev 1 vs 0.10 on Rev 2; one BTN track; the A2/A3/D6/SD-CMD/CHAN20 routing west of U4), nearest 0.465 mm from
the delta's new copper. So the Rev 1 plan is the SAME objects; this build proves that on the Rev 1 files:
  * every moved part: its Rev 1 pads equal its Rev 2 base pads in every field; Components6 side / rotation / NameOn /
    CommentOn / pattern are equal; the FROM pads are exactly the Rev 1 pads; the TO pad dicts (Rev 2 model_parts)
    differ from the base only in position, side and (for a quarter turn) w/h; the rebuilt parts.json entry equals the
    Rev 2 entry;
  * every removal exists exactly once in the Rev 1 base, as an exact dict and under emit_copper's own match (net,
    layer, width, ends within 0.002 either way / net, hole, centre within 0.002, span ends), so the generated Rev 1
    script finds exactly these objects; no object is removed twice; no via survives at a removal site;
  * the Rev 1 delta (model_placed - model_base, pads / tracks / vias as rounded multisets) equals the Rev 2 delta;
  * the emit_copper guard via is not on the Rev 1 board, and no new via duplicates a kept Rev 1 via;
  * comps: the Rev 1 entries of the moved parts equal the Rev 2 base entries; comps_after = Rev 1 comps with the Rev 2
    comps_after entries of the 11 moved parts;
  * silk: every silk-op OLD primitive is found exactly once in the Rev 1 PcbDoc (silk_decode, exact decoded geometry);
    owned primitives follow each part's rigid move; every overlay primitive owned by a moved part is listed; the free
    'X1' text's new spot holds no Rev 1 text.
Writes (this folder): parts.json, plan.json, silk.json, comps_after.json, model_parts.json (base + part moves),
model_placed.json (model_parts + the copper delta), exactly as Rev 2 mount_fix/build.py builds them."""
import collections
import copy
import hashlib
import json
import math
import os
import sys

sys.dont_write_bytecode = True
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import silk_decode  # noqa: E402

TOOLS = os.path.normpath(os.path.join(HERE, '..', '..'))
REV1 = os.path.normpath(os.path.join(TOOLS, '..'))
REV2 = os.path.normpath(os.path.join(REV1, '..', 'Rev_2'))
M2 = os.path.join(REV2, 'tools', 'route', 'mount_fix')
BOARD = os.path.join(REV1, 'Asar_feather.PrjPcb', 'asar_feather.PcbDoc')
BOARD2 = os.path.join(REV2, 'Asar_feather.PrjPcb', 'asar_feather.PcbDoc')
COMPS = os.path.join(TOOLS, 'route', 'body_gate', 'comps.json')
COMPS2 = os.path.join(REV2, 'tools', 'route', 'body_gate', 'comps.json')
MD5 = {BOARD: 'f1c7daee6882f0a92b1ccd700c1a60a3',
       os.path.join(HERE, 'model_base.json'): '71963043392941b750cd03e4b1ff5ea2',
       os.path.join(TOOLS, 'route', 'body_gate', 'model.json'): '71963043392941b750cd03e4b1ff5ea2',
       COMPS: '1e66fbc9ffa49f57b5b2d87213d30aa5',
       BOARD2: '9909beed237b728ac3dc660937cf36c7',
       COMPS2: 'ff32c04ece8f7d5746b6db593192d449',
       os.path.join(M2, 'model_base.json'): 'df27fef9d47a5f98d70957e1e590c78c',
       os.path.join(M2, 'plan.json'): '7c46395b5667e2acada1558ff63951d1',
       os.path.join(M2, 'parts.json'): '5e45393e3004f3ae019a16d6e333b45e',
       os.path.join(M2, 'silk.json'): 'f9e732e6faa1d0114670715ccd720d08',
       os.path.join(M2, 'comps_after.json'): '654e655862ba42e7bf2e5d87b0acdbe4',
       os.path.join(M2, 'model_parts.json'): '1aa3b298dc5e1174948fd3876eca6986',
       os.path.join(M2, 'model_placed.json'): '76bfcc42a4926d6b94d015d3924a14f1'}
STACK = ['Top Layer', 'L2-GND', 'L3-SIG', 'L4-SIG', 'L5-VCC3V3', 'Bottom Layer']
SIDE = {'Top': 'Top Layer', 'Bottom': 'Bottom Layer'}
LASER = [(0.30, 0.15), (0.25, 0.10)]                # mark_microvias.py classes
LASER_PAIRS = {('Top Layer', 'L2-GND'), ('L2-GND', 'L3-SIG'), ('L4-SIG', 'L5-VCC3V3'), ('L5-VCC3V3', 'Bottom Layer')}
E = 0.002                                            # emit_copper's match tolerance
LASER_BASE_SAVED = 1369                              # Rev 1 saved board (NPTH fix, 2026-12-01); work/laser_count.py


def md5(p):
    return hashlib.md5(open(p, 'rb').read()).hexdigest()


def k(o):
    return json.dumps(o, sort_keys=True)


def span(v):
    return v['span'] if 'span' in v else STACK[STACK.index(v['from']):STACK.index(v['to']) + 1]


def tkey(t):
    a, b = (round(t['x1'], 4), round(t['y1'], 4)), (round(t['x2'], 4), round(t['y2'], 4))
    return (t['net'], t['layer'], round(t['w'], 4)) + tuple(sorted((a, b)))


def vkey(v):
    return (v['net'], round(v['x'], 4), round(v['y'], 4), round(v['size'], 4), round(v['hole'], 4), tuple(span(v)))


def pkey(p):
    return (p['ref'], p['pad'], p['net'], round(p['x'], 4), round(p['y'], 4), round(p['w'], 4), round(p['h'], 4),
            p['shape'], tuple(p['layers']), round(p['drill'], 4), p['plated'])


def emit_track_hits(T, r):
    def near(a, b, c, d):
        return abs(a - c) < E and abs(b - d) < E
    return [t for t in T if t['net'] == r['net'] and t['layer'] == r['layer'] and abs(t['w'] - r['w']) < E and (
        (near(t['x1'], t['y1'], r['x1'], r['y1']) and near(t['x2'], t['y2'], r['x2'], r['y2'])) or
        (near(t['x1'], t['y1'], r['x2'], r['y2']) and near(t['x2'], t['y2'], r['x1'], r['y1'])))]


def emit_via_hits(V, r):
    sp = span(r)
    return [v for v in V if v['net'] == r['net'] and abs(v['hole'] - r['hole']) < E and abs(v['x'] - r['x']) < E and
            abs(v['y'] - r['y']) < E and v['span'][0] == sp[0] and v['span'][-1] == sp[-1]]


def laser(v):
    sp = span(v)
    return len(sp) == 2 and (sp[0], sp[1]) in LASER_PAIRS and any(
        abs(v['size'] - a) < 1e-4 and abs(v['hole'] - b) < 1e-4 for a, b in LASER)


def via_kind(v):
    sp = span(v)
    if sp[0] == 'Top Layer' and sp[-1] == 'Bottom Layer':
        return 'through'
    return 'laser' if laser(v) else 'buried/other'


def rigid(frm, to):
    """rotation (deg) + map of a part's rigid move from two of its pads (same side only) -- as Rev 2 build.py"""
    names = sorted(frm)
    best = max(((a, b) for a in names for b in names if a < b),
               key=lambda ab: math.hypot(frm[ab[1]][0] - frm[ab[0]][0], frm[ab[1]][1] - frm[ab[0]][1]))
    a, b = best
    th = math.atan2(to[b][1] - to[a][1], to[b][0] - to[a][0]) - math.atan2(frm[b][1] - frm[a][1], frm[b][0] - frm[a][0])
    c, s = math.cos(th), math.sin(th)

    def f(x, y):
        dx, dy = x - frm[a][0], y - frm[a][1]
        return (to[a][0] + c * dx - s * dy, to[a][1] + s * dx + c * dy)
    return round(math.degrees(th)) % 360, f, best


def main():
    out = []

    def say(*a):
        out.append(' '.join(str(x) for x in a))
        print(*a)
    for p, h in MD5.items():
        got = md5(p)
        assert got == h, '%s md5 %s, expected %s' % (p, got, h)
    say('inputs: Rev 1 board f1c7daee, model_base 71963043 (= body_gate/model.json), comps 1e66fbc9; Rev 2 board 9909beed,'
        ' merged delta plan 7c46395b parts 5e45393e silk f9e732e6 comps_after 654e6558 model_parts 1aa3b298 model_placed'
        ' 76bfcc42 (asserted)')

    def L2(n):
        return json.load(open(os.path.join(M2, n)))
    base = json.load(open(os.path.join(HERE, 'model_base.json')))
    base2, plan2, parts2, silk2 = L2('model_base.json'), L2('plan.json'), L2('parts.json'), L2('silk.json')
    ca2, mp2, pp2 = L2('comps_after.json'), L2('model_parts.json'), L2('model_placed.json')
    comps_base = json.load(open(COMPS))
    comps2 = json.load(open(COMPS2))
    assert base['board'] == base2['board'] and base['planes'] == base2['planes'], 'outline / planes differ'
    bpads = {(p['ref'], p['pad']): p for p in base['pads'] if p['pad'] != ''}
    silk_board = silk_decode.decode(BOARD)
    silk_board2 = silk_decode.decode(BOARD2)

    # ---- parts ------------------------------------------------------------------------------------------------------
    parts, M = [], copy.deepcopy(base)
    mp_index = {(p['ref'], p['pad']): i for i, p in enumerate(M['pads']) if p['pad'] != ''}
    mp2_pads = {(p['ref'], p['pad']): p for p in mp2['pads'] if p['pad'] != ''}
    seen_ref = set()
    for p2 in parts2:
        ref = p2['ref']
        assert ref not in seen_ref, ref + ' twice'
        seen_ref.add(ref)
        r1 = sorted((k(q) for q in base['pads'] if q['ref'] == ref))
        r2 = sorted((k(q) for q in base2['pads'] if q['ref'] == ref))
        assert r1 == r2, '%s: Rev 1 pads differ from Rev 2 pads' % ref
        bc, bc2 = silk_board['comps'][ref], silk_board2['comps'][ref]
        for f in ('layer', 'rot', 'NameOn', 'CommentOn', 'pattern', 'x', 'y'):
            assert bc[f] == bc2[f], '%s Components6 %s: Rev 1 %s, Rev 2 %s' % (ref, f, bc[f], bc2[f])
        allp = sorted(q['pad'] for q in base['pads'] if q['ref'] == ref)
        assert sorted(p2['from']['pads']) == allp == sorted(p2['to']['pads']), '%s pad set' % ref
        assert bc['layer'] == p2['from']['layer'].upper(), '%s side %s' % (ref, bc['layer'])
        assert abs((bc['rot'] - float(p2['from']['rot'])) % 360) < 1e-6, '%s rot %s' % (ref, bc['rot'])
        for pn, (x, y) in p2['from']['pads'].items():
            q = bpads[(ref, pn)]
            assert abs(q['x'] - x) < 1e-4 and abs(q['y'] - y) < 1e-4 and q['layers'] == [SIDE[p2['from']['layer']]], \
                '%s-%s from' % (ref, pn)
        turn = (round(float(p2['to']['rot']) - float(p2['from']['rot']))) % 180 == 90
        for pn, (x, y) in p2['to']['pads'].items():
            q, b = mp2_pads[(ref, pn)], bpads[(ref, pn)]
            assert abs(q['x'] - x) < 1e-4 and abs(q['y'] - y) < 1e-4 and q['layers'] == [SIDE[p2['to']['layer']]], \
                '%s-%s to' % (ref, pn)
            for f in ('ref', 'pad', 'net', 'shape', 'drill', 'plated'):
                assert q[f] == b[f], '%s-%s to-pad field %s changed' % (ref, pn, f)
            wh = (b['h'], b['w']) if turn else (b['w'], b['h'])
            assert (q['w'], q['h']) == wh, '%s-%s to-pad size %s vs base %s (turn %s)' % (ref, pn, (q['w'], q['h']), wh, turn)
            M['pads'][mp_index[(ref, pn)]] = copy.deepcopy(q)
        e = {'ref': ref, 'hole': p2['hole'],
             'from': {'layer': p2['from']['layer'], 'rot': float(p2['from']['rot']),
                      'pads': {n: [round(bpads[(ref, n)]['x'], 4), round(bpads[(ref, n)]['y'], 4)]
                               for n in sorted(p2['from']['pads'])}},
             'to': {'layer': p2['to']['layer'], 'rot': float(p2['to']['rot']),
                    'pads': {n: [round(v[0], 4), round(v[1], 4)] for n, v in sorted(p2['to']['pads'].items())}},
             'NameOn': bc['NameOn'], 'CommentOn': bc['CommentOn'], 'pattern': bc['pattern'],
             'nets': {pn: bpads[(ref, pn)]['net'] for pn in sorted(p2['from']['pads'])},
             'orient_pads': list(p2['orient_pads'])}
        if p2['from']['layer'] == p2['to']['layer']:
            rot, _, pair = rigid(e['from']['pads'], e['to']['pads'])
            assert rot == round(float(p2['to']['rot']) - float(p2['from']['rot'])) % 360, '%s turn %s' % (ref, rot)
            assert list(pair) == e['orient_pads'], ref
        assert e == p2, '%s: rebuilt Rev 1 parts entry differs from the Rev 2 entry' % ref
        parts.append(e)
        say('part %-5s hole %s: %s rot %g -> %s rot %g, NameOn %s CommentOn %s; Rev 1 pads = Rev 2 pads (%d), '
            'Components6 equal' % (ref, p2['hole'], p2['from']['layer'], float(p2['from']['rot']), p2['to']['layer'],
                                   float(p2['to']['rot']), bc['NameOn'], bc['CommentOn'], len(allp)))
    # model_parts must differ from base only in the moved parts' pads
    for a, b in zip(base['pads'], M['pads']):
        if a != b:
            assert a['ref'] in seen_ref and (a['ref'], a['pad'], a['net']) == (b['ref'], b['pad'], b['net'])

    # ---- copper plan ------------------------------------------------------------------------------------------------
    plan = copy.deepcopy(plan2)
    assert set(plan) == {'remove', 'remove_vias', 'tracks', 'vias'}, set(plan)
    bt = collections.Counter(k(t) for t in base['tracks'])
    bv = collections.Counter(k(v) for v in base['vias'])
    for t in plan['remove']:
        assert bt[k(t)] == 1, 'remove track not exactly once in the Rev 1 base: %s' % t
        assert len(emit_track_hits(base['tracks'], t)) == 1, 'emit match != 1 on Rev 1: %s' % t
    for v in plan['remove_vias']:
        assert bv[k(v)] == 1, 'remove via not exactly once in the Rev 1 base: %s' % v
        assert len(emit_via_hits(base['vias'], v)) == 1, 'emit via match != 1 on Rev 1: %s' % v
    rk_all = collections.Counter(k(o) for o in plan['remove'] + plan['remove_vias'])
    assert max(rk_all.values()) == 1, 'an object is removed twice'
    for t in plan['tracks']:
        assert set(t) == {'net', 'layer', 'w', 'x1', 'y1', 'x2', 'y2'}, t
    for v in plan['vias']:
        assert set(v) == {'net', 'x', 'y', 'size', 'hole', 'from', 'to'}, v
    say('plan: remove %d tracks / %d vias (each exactly once in the Rev 1 base, exact and emit_copper match), add %d '
        'tracks / %d vias' % (len(plan['remove']), len(plan['remove_vias']), len(plan['tracks']), len(plan['vias'])))
    rm_sites = {(round(v['x'], 4), round(v['y'], 4), v['net']) for v in plan['remove_vias']}
    rmk = {k(v) for v in plan['remove_vias']}
    kept = [v for v in base['vias'] if (round(v['x'], 4), round(v['y'], 4), v['net']) in rm_sites and k(v) not in rmk]
    say('kept vias at a removal site on Rev 1: %d %s' % (len(kept), [
        '%s (%.3f,%.3f) %s-%s' % (v['net'], v['x'], v['y'], v['span'][0], v['span'][-1]) for v in kept]))
    assert not kept, 'Rev 1 has a via stack member at a removal site that Rev 2 has not'

    P = copy.deepcopy(M)
    rk = collections.Counter(k(t) for t in plan['remove'])
    P['tracks'] = [t for t in P['tracks'] if k(t) not in rk] + [dict(t) for t in plan['tracks']]
    P['vias'] = [v for v in P['vias'] if k(v) not in rmk] + [
        {'net': v['net'], 'x': v['x'], 'y': v['y'], 'size': v['size'], 'hole': v['hole'], 'span': span(v)}
        for v in plan['vias']]
    assert len(P['tracks']) == len(base['tracks']) - len(plan['remove']) + len(plan['tracks'])
    assert len(P['vias']) == len(base['vias']) - len(plan['remove_vias']) + len(plan['vias'])
    # the Rev 1 delta equals the Rev 2 delta (pads, tracks, vias as rounded multisets)
    for key, f in (('pads', pkey), ('tracks', tkey), ('vias', vkey)):
        d1m = collections.Counter(map(f, base[key])) - collections.Counter(map(f, P[key]))
        d1p = collections.Counter(map(f, P[key])) - collections.Counter(map(f, base[key]))
        d2m = collections.Counter(map(f, base2[key])) - collections.Counter(map(f, pp2[key]))
        d2p = collections.Counter(map(f, pp2[key])) - collections.Counter(map(f, base2[key]))
        assert d1m == d2m and d1p == d2p, '%s delta differs between Rev 1 and Rev 2' % key
        say('delta %-6s Rev 1 = Rev 2: -%d / +%d' % (key, sum(d1m.values()), sum(d1p.values())))
    # emit_copper's re-run guard: the first plan via not at a removed site must not coincide with a Rev 1 board via
    free = [v for v in plan['vias'] if not any(abs(v['x'] - r['x']) < 0.02 and abs(v['y'] - r['y']) < 0.02
                                               for r in plan['remove_vias'])]
    v0 = free[0]
    clash = [v for v in M['vias'] if abs(v['x'] - v0['x']) < 0.001 and abs(v['y'] - v0['y']) < 0.001]
    assert not clash, 'emit_copper guard via %s sits on a Rev 1 board via' % v0
    say('emit_copper guard via: %s (%.4f, %.4f), no Rev 1 board via within 0.001 mm' % (v0['net'], v0['x'], v0['y']))
    keptv = collections.Counter(vkey(v) for v in M['vias'] if k(v) not in rmk)
    dup = [v for v in plan['vias'] if keptv[vkey(v)]]
    assert not dup, 'new via duplicates a kept Rev 1 via: %s' % dup

    # ---- comps_after ------------------------------------------------------------------------------------------------
    assert comps_base['mech'] == comps2['mech'] == ca2['mech'], 'mech tables differ'
    ci = {c['ref']: i for i, c in enumerate(comps_base['comps'])}
    ci2 = {c['ref']: c for c in comps2['comps']}
    ca2i = {c['ref']: c for c in ca2['comps']}
    for c in ca2['comps']:                               # the Rev 2 comps_after changes only the moved parts
        if c != ci2[c['ref']]:
            assert c['ref'] in seen_ref, 'Rev 2 comps_after changes ' + c['ref']
    C = copy.deepcopy(comps_base)
    for p in parts:
        ref = p['ref']
        assert comps_base['comps'][ci[ref]] == ci2[ref], '%s: Rev 1 comps entry %s != Rev 2 %s' % (
            ref, comps_base['comps'][ci[ref]], ci2[ref])
        C['comps'][ci[ref]] = copy.deepcopy(ca2i[ref])
        c = C['comps'][ci[ref]]
        assert c['layer'] == p['to']['layer'].upper(), ref
        if p['to']['layer'] == 'Top':
            assert abs((c['rot'] - p['to']['rot']) % 360) < 1e-6, (ref, c['rot'])
        else:   # a 2-pad body is symmetric: body_check needs the axis only
            assert abs((c['rot'] - p['to']['rot']) % 180) < 1e-6, (ref, c['rot'])
    say('comps_after: Rev 1 comps (%d parts) with the Rev 2 comps_after entries of the %d moved parts; their Rev 1 base '
        'entries equal Rev 2' % (len(C['comps']), len(parts)))

    # ---- silk -------------------------------------------------------------------------------------------------------
    moved = {p['ref']: p for p in parts}
    SB = silk_board
    nsilk = 0
    for s in silk2:
        if s['op'] != 'move':
            continue
        L = {'arc': SB['arcs'], 'track': SB['tracks'], 'text': SB['texts']}[s['kind']]
        want = dict(s['old'], layer=s['layer'], owner=s['owner'])
        hits = [o for o in L if o == want]
        assert len(hits) == 1, 'silk %s %s old found %d times on Rev 1' % (s['kind'], s['old'], len(hits))
        if s['owner']:
            p = moved[s['owner']]
            assert p['from']['layer'] == p['to']['layer'], 'owned silk on a flipped part ' + s['owner']
            _, f, _ = rigid(p['from']['pads'], p['to']['pads'])
            g, n = s['old'], s['new']
            if s['kind'] == 'arc':
                nx, ny = f(g['x'], g['y'])
                ok = abs(round(nx, 4) - n['x']) < 0.002 and abs(round(ny, 4) - n['y']) < 0.002
            else:
                a, b = f(g['x1'], g['y1']), f(g['x2'], g['y2'])
                ok = max(abs(a[0] - n['x1']), abs(a[1] - n['y1']), abs(b[0] - n['x2']), abs(b[1] - n['y2'])) < 0.002
            assert ok, 'owned silk new %s is not the rigid move of %s' % (n, g)
        else:
            n = s['new']
            occ = [o for o in SB['texts'] if o['layer'] == s['layer'] and abs(o['x'] - n['x']) < 0.005 and
                   abs(o['y'] - n['y']) < 0.005]
            assert not occ, 'free text new spot already holds a Rev 1 text: %s' % occ
        nsilk += 1
    for kind, L in (('arc', SB['arcs']), ('track', SB['tracks'])):
        for o in L:
            if o['owner'] in moved:
                assert any(s['op'] == 'move' and s['kind'] == kind and s['owner'] == o['owner'] and
                           s['old'] == {kk: v for kk, v in o.items() if kk not in ('layer', 'owner')} for s in silk2), \
                    'owned %s of %s not listed: %s' % (kind, o['owner'], o)
    for ref in moved:
        assert not SB['comps'][ref]['NameOn'] and not SB['comps'][ref]['CommentOn'], ref + ' shows a designator'
    silk = copy.deepcopy(silk2)
    say('silk: %d move ops, every OLD primitive exactly once on Rev 1; owned primitives follow the rigid moves; every '
        'overlay arc/track owned by a moved part is listed; all %d moved parts NameOn/CommentOn False on Rev 1' % (
            nsilk, len(moved)))

    # ---- counts -----------------------------------------------------------------------------------------------------
    def kinds(V):
        return collections.Counter(via_kind(v) for v in V)
    kb, kp = kinds(base['vias']), kinds(P['vias'])
    say('vias base %s -> placed %s' % (dict(sorted(kb.items())), dict(sorted(kp.items()))))
    assert kb['laser'] == LASER_BASE_SAVED, 'Rev 1 base laser count %d != %d' % (kb['laser'], LASER_BASE_SAVED)
    say('laser (mark_microvias classes): %d -> %d (net %+d); mark_microvias --expect %d' % (
        kb['laser'], kp['laser'], kp['laser'] - kb['laser'], kp['laser']))
    say('tracks %d -> %d, vias %d -> %d; plan remove %d tracks / %d vias, add %d tracks / %d vias' % (
        len(base['tracks']), len(P['tracks']), len(base['vias']), len(P['vias']), len(plan['remove']),
        len(plan['remove_vias']), len(plan['tracks']), len(plan['vias'])))

    def dump(o, name, **kw):
        with open(os.path.join(HERE, name), 'w', newline='\n') as f:
            json.dump(o, f, **kw)
    dump(parts, 'parts.json', indent=1)
    dump(plan, 'plan.json', indent=1)
    dump(silk, 'silk.json', indent=1)
    dump(C, 'comps_after.json', indent=0)
    dump(M, 'model_parts.json')
    dump(P, 'model_placed.json')
    same = {n: md5(os.path.join(HERE, n)) == md5(os.path.join(M2, n)) for n in ('parts.json', 'plan.json', 'silk.json')}
    say('byte-identical to Rev 2: %s' % same)
    assert all(same.values()), 'Rev 1 plan/parts/silk not byte-identical to Rev 2'
    say('wrote parts.json (%d parts), plan.json, silk.json (%d entries), comps_after.json, model_parts.json, '
        'model_placed.json' % (len(parts), len(silk)))
    say('BUILD PASS')


if __name__ == '__main__':
    main()
