"""Merge the four verified Level 1 mounting-hole fixes (holeA..holeD) of Asar Feather Rev 2 into ONE delta.

    python build.py          (plain python, from anywhere; read-only on the board and on the four hole folders)

Inputs (all read-only):
  ../../../Asar_feather.PrjPcb/asar_feather.PcbDoc        Rev 2 board, md5 9909beed (asserted)
  model_base.json                                         route_model.py of that board, md5 df27fef9 (asserted)
  holeA..holeD/{plan,parts,silk,model_parts,model_placed}.json, comps_after.json (A, B, C; D moves without a turn)
  ../body_gate/comps.json                                 comps_from_board.py of 9909beed (= each hole's comps_base)
Every hole input is cross-checked before it is used:
  * a hole's model_parts differs from model_base only in the pads of its own parts, and those pads sit on the
    parts.json 'to' targets; its 'from' pads are exactly the base pads (every pad of the part, side included);
  * every removal exists exactly once in model_base, both as an exact dict and under emit_copper's own match
    (net, layer, width, ends within 0.002 either way / net, hole, centre within 0.002, span ends) -- so the generated
    DelphiScript's remove guards find exactly these objects; no object is removed by two holes;
  * a hole's model_placed equals its model_parts minus its removals plus its additions (so the plan is the hole's
    gated design, nothing more or less);
  * no part is moved by two holes; owned silk follows each part's rigid move; free silk is found exactly once in
    the board's own Texts6/Arcs6/Tracks6 (silk_decode.py).
Writes (this folder): parts.json, plan.json, silk.json, comps_after.json, model_parts.json (base + every part move),
model_placed.json (model_parts + the merged copper delta), exactly as route/npth_fix/build.py builds its models.
"""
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

BOARD = os.path.normpath(os.path.join(HERE, '..', '..', '..', 'Asar_feather.PrjPcb', 'asar_feather.PcbDoc'))
COMPS = os.path.normpath(os.path.join(HERE, '..', 'body_gate', 'comps.json'))
HOLES = ('holeA', 'holeB', 'holeC', 'holeD')
MD5 = {BOARD: '9909beed237b728ac3dc660937cf36c7', os.path.join(HERE, 'model_base.json'): 'df27fef9d47a5f98d70957e1e590c78c',
       COMPS: 'ff32c04ece8f7d5746b6db593192d449'}
STACK = ['Top Layer', 'L2-GND', 'L3-SIG', 'L4-SIG', 'L5-VCC3V3', 'Bottom Layer']
SIDE = {'Top': 'Top Layer', 'Bottom': 'Bottom Layer'}
LASER = [(0.30, 0.15), (0.25, 0.10)]                # mark_microvias.py classes
LASER_PAIRS = {('Top Layer', 'L2-GND'), ('L2-GND', 'L3-SIG'), ('L4-SIG', 'L5-VCC3V3'), ('L5-VCC3V3', 'Bottom Layer')}
E = 0.002                                            # emit_copper's match tolerance


def md5(p):
    return hashlib.md5(open(p, 'rb').read()).hexdigest()


def load(*p):
    return json.load(open(os.path.join(HERE, *p)))


def k(o):
    return json.dumps(o, sort_keys=True)


def span(v):
    return v['span'] if 'span' in v else STACK[STACK.index(v['from']):STACK.index(v['to']) + 1]


def tkey(t):
    a, b = (round(t['x1'], 4), round(t['y1'], 4)), (round(t['x2'], 4), round(t['y2'], 4))
    return (t['net'], t['layer'], round(t['w'], 4)) + tuple(sorted((a, b)))


def vkey(v):
    return (v['net'], round(v['x'], 4), round(v['y'], 4), round(v['size'], 4), round(v['hole'], 4), tuple(span(v)))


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
    """rotation (deg) + map of a part's rigid move from two of its pads (same side only)"""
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
    say('inputs: board 9909beed, model_base df27fef9, comps ff32c04e (asserted)')
    base = load('model_base.json')
    comps_base = json.load(open(COMPS))
    bpads = {(p['ref'], p['pad']): p for p in base['pads'] if p['pad'] != ''}
    silk_board = silk_decode.decode(BOARD)
    H = {}
    for h in HOLES:
        d = {n: load(h, n + '.json') for n in ('plan', 'parts', 'silk', 'model_parts', 'model_placed')}
        ca = os.path.join(HERE, h, 'comps_after.json')
        d['comps_after'] = json.load(open(ca)) if os.path.exists(ca) else None
        d['md5'] = {n: md5(os.path.join(HERE, h, n + '.json'))[:8] for n in ('plan', 'parts', 'silk', 'model_parts',
                                                                              'model_placed')}
        H[h] = d
        say('%s inputs md5: %s' % (h, ' '.join('%s %s' % kv for kv in d['md5'].items())))

    # ---- parts ------------------------------------------------------------------------------------------------------
    owner = {}
    parts, M = [], copy.deepcopy(base)
    mp_index = {(p['ref'], p['pad']): i for i, p in enumerate(M['pads']) if p['pad'] != ''}
    for h in HOLES:
        d = H[h]
        refs = [p['ref'] for p in d['parts']]
        for r in refs:
            assert r not in owner, '%s moved by %s and %s' % (r, owner[r], h)
            owner[r] = h
        mp = d['model_parts']
        assert mp['tracks'] == base['tracks'] and mp['vias'] == base['vias'] and mp['board'] == base['board'] and \
            mp['planes'] == base['planes'] and len(mp['pads']) == len(base['pads']), h + ': model_parts is not base + pads'
        for a, b in zip(base['pads'], mp['pads']):
            if a != b:
                assert a['ref'] in refs and (a['ref'], a['pad']) == (b['ref'], b['pad']) and a['net'] == b['net'], \
                    '%s: unexpected pad change %s' % (h, a)
        mpp = {(p['ref'], p['pad']): p for p in mp['pads'] if p['pad'] != ''}
        for p in d['parts']:
            ref = p['ref']
            allp = sorted(q['pad'] for q in base['pads'] if q['ref'] == ref)
            assert sorted(p['from']['pads']) == allp == sorted(p['to']['pads']), '%s pad set' % ref
            bc = silk_board['comps'][ref]
            assert bc['layer'] == p['from']['layer'].upper(), '%s side %s' % (ref, bc['layer'])
            assert abs((bc['rot'] - float(p['from']['rot'])) % 360) < 1e-6, '%s rot %s' % (ref, bc['rot'])
            for pn, (x, y) in p['from']['pads'].items():
                q = bpads[(ref, pn)]
                assert abs(q['x'] - x) < 1e-4 and abs(q['y'] - y) < 1e-4 and q['layers'] == [SIDE[p['from']['layer']]], \
                    '%s-%s from' % (ref, pn)
            for pn, (x, y) in p['to']['pads'].items():
                q = mpp[(ref, pn)]
                assert abs(q['x'] - x) < 1e-4 and abs(q['y'] - y) < 1e-4 and q['layers'] == [SIDE[p['to']['layer']]], \
                    '%s-%s to' % (ref, pn)
                M['pads'][mp_index[(ref, pn)]] = copy.deepcopy(q)
            e = {'ref': ref, 'hole': h[-1],
                 'from': {'layer': p['from']['layer'], 'rot': float(p['from']['rot']),
                          'pads': {n: [round(v[0], 4), round(v[1], 4)] for n, v in sorted(p['from']['pads'].items())}},
                 'to': {'layer': p['to']['layer'], 'rot': float(p['to']['rot']),
                        'pads': {n: [round(v[0], 4), round(v[1], 4)] for n, v in sorted(p['to']['pads'].items())}},
                 'NameOn': bc['NameOn'], 'CommentOn': bc['CommentOn'], 'pattern': bc['pattern'],
                 'nets': {pn: bpads[(ref, pn)]['net'] for pn in sorted(p['from']['pads'])}}
            if p['from']['layer'] == p['to']['layer']:
                rot, _, pair = rigid(p['from']['pads'], p['to']['pads'])
                assert rot == round(float(p['to']['rot']) - float(p['from']['rot'])) % 360, '%s turn %s' % (ref, rot)
                e['orient_pads'] = list(pair)
            else:
                names = sorted(p['from']['pads'])
                e['orient_pads'] = [names[0], names[-1]]
            parts.append(e)
            say('part %-5s %s: %s rot %g -> %s rot %g, NameOn %s CommentOn %s' % (
                ref, h, p['from']['layer'], float(p['from']['rot']), p['to']['layer'], float(p['to']['rot']),
                bc['NameOn'], bc['CommentOn']))

    # ---- copper plan ------------------------------------------------------------------------------------------------
    plan = {'remove': [], 'remove_vias': [], 'tracks': [], 'vias': []}
    seen = {}
    bt = collections.Counter(k(t) for t in base['tracks'])
    bv = collections.Counter(k(v) for v in base['vias'])
    for h in HOLES:
        pl = H[h]['plan']
        assert set(pl) <= {'remove', 'remove_vias', 'tracks', 'vias'}, '%s plan keys %s (no moves allowed)' % (h, set(pl))
        for t in pl['remove']:
            assert bt[k(t)] == 1, '%s remove track not exactly once in base: %s' % (h, t)
            assert len(emit_track_hits(base['tracks'], t)) == 1, '%s emit match != 1: %s' % (h, t)
        for v in pl['remove_vias']:
            assert bv[k(v)] == 1, '%s remove via not exactly once in base: %s' % (h, v)
            assert len(emit_via_hits(base['vias'], v)) == 1, '%s emit via match != 1: %s' % (h, v)
        for o in pl['remove'] + pl['remove_vias']:
            assert k(o) not in seen, '%s removes an object %s already removed: %s' % (h, seen.get(k(o)), o)
            seen[k(o)] = h
        for t in pl['tracks']:
            assert set(t) == {'net', 'layer', 'w', 'x1', 'y1', 'x2', 'y2'}, t
        for v in pl['vias']:
            assert set(v) == {'net', 'x', 'y', 'size', 'hole', 'from', 'to'}, v
        # the hole's own placed model must be exactly its model_parts - removals + additions
        mp, pp = H[h]['model_parts'], H[h]['model_placed']
        exp_t = collections.Counter(map(tkey, mp['tracks'])) - collections.Counter(map(tkey, pl['remove'])) + \
            collections.Counter(map(tkey, pl['tracks']))
        exp_v = collections.Counter(map(vkey, mp['vias'])) - collections.Counter(map(vkey, pl['remove_vias'])) + \
            collections.Counter(map(vkey, pl['vias']))
        assert exp_t == collections.Counter(map(tkey, pp['tracks'])), h + ': model_placed tracks != plan'
        assert exp_v == collections.Counter(map(vkey, pp['vias'])), h + ': model_placed vias != plan'
        assert pp['pads'] == mp['pads'], h + ': model_placed pads != model_parts pads'
        for kk in plan:
            plan[kk] += copy.deepcopy(pl[kk])
        kinds = collections.Counter(via_kind(v) for v in pl['vias'])
        kinds.subtract(collections.Counter(via_kind(v) for v in pl['remove_vias']))
        say('%s plan: remove %d tracks / %d vias, add %d tracks / %d vias; via delta %s' % (
            h, len(pl['remove']), len(pl['remove_vias']), len(pl['tracks']), len(pl['vias']),
            dict(sorted(kinds.items()))))
    # a stack member of a removed site must not be left behind unless the plan keeps it on purpose: list them
    rm_sites = {(round(v['x'], 4), round(v['y'], 4), v['net']) for v in plan['remove_vias']}
    rmk = {k(v) for v in plan['remove_vias']}
    kept = [v for v in base['vias'] if (round(v['x'], 4), round(v['y'], 4), v['net']) in rm_sites and k(v) not in rmk]
    say('kept vias at a removal site (partial stack edits, intended by the hole plans): %d %s' % (
        len(kept), ['%s (%.3f,%.3f) %s-%s' % (v['net'], v['x'], v['y'], v['span'][0], v['span'][-1]) for v in kept]))

    P = copy.deepcopy(M)
    rk = collections.Counter(k(t) for t in plan['remove'])
    P['tracks'] = [t for t in P['tracks'] if k(t) not in rk] + [dict(t) for t in plan['tracks']]
    P['vias'] = [v for v in P['vias'] if k(v) not in rmk] + [
        {'net': v['net'], 'x': v['x'], 'y': v['y'], 'size': v['size'], 'hole': v['hole'], 'span': span(v)}
        for v in plan['vias']]
    assert len(P['tracks']) == len(base['tracks']) - len(plan['remove']) + len(plan['tracks'])
    assert len(P['vias']) == len(base['vias']) - len(plan['remove_vias']) + len(plan['vias'])
    # cross-check against the four placed models: base - sum(hole removals) + sum(hole additions)
    ct, cv = collections.Counter(map(tkey, base['tracks'])), collections.Counter(map(vkey, base['vias']))
    for h in HOLES:
        mp, pp = H[h]['model_parts'], H[h]['model_placed']
        ct = ct - (collections.Counter(map(tkey, mp['tracks'])) - collections.Counter(map(tkey, pp['tracks'])))
        ct = ct + (collections.Counter(map(tkey, pp['tracks'])) - collections.Counter(map(tkey, mp['tracks'])))
        cv = cv - (collections.Counter(map(vkey, mp['vias'])) - collections.Counter(map(vkey, pp['vias'])))
        cv = cv + (collections.Counter(map(vkey, pp['vias'])) - collections.Counter(map(vkey, mp['vias'])))
    assert ct == collections.Counter(map(tkey, P['tracks'])), 'merged tracks != union of the hole deltas'
    assert cv == collections.Counter(map(vkey, P['vias'])), 'merged vias != union of the hole deltas'
    # emit_copper's re-run guard: the first plan via not at a removed site must not coincide with a board via
    rmv = plan['remove_vias']
    free = [v for v in plan['vias'] if not any(abs(v['x'] - r['x']) < 0.02 and abs(v['y'] - r['y']) < 0.02 for r in rmv)]
    v0 = free[0]
    clash = [v for v in M['vias'] if abs(v['x'] - v0['x']) < 0.001 and abs(v['y'] - v0['y']) < 0.001]
    assert not clash, 'emit_copper guard via %s sits on a board via' % v0
    say('emit_copper guard via: %s (%.4f, %.4f), no board via within 0.001 mm' % (v0['net'], v0['x'], v0['y']))
    # no new via may duplicate a kept board via (same point and span)
    keptv = collections.Counter(vkey(v) for v in M['vias'] if k(v) not in rmk)
    dup = [v for v in plan['vias'] if keptv[vkey(v)]]
    assert not dup, 'new via duplicates a kept via: %s' % dup

    # ---- comps_after ------------------------------------------------------------------------------------------------
    C = copy.deepcopy(comps_base)
    ci = {c['ref']: i for i, c in enumerate(C['comps'])}
    for h in HOLES:
        ca = H[h]['comps_after']
        refs = {p['ref'] for p in H[h]['parts']}
        if ca is None:
            for p in H[h]['parts']:
                assert p['from']['layer'] == p['to']['layer'] and float(p['from']['rot']) == float(p['to']['rot']), \
                    h + ' has no comps_after but turns or flips ' + p['ref']
            continue
        assert ca['mech'] == comps_base['mech'] and len(ca['comps']) == len(comps_base['comps'])
        for c in ca['comps']:
            b = comps_base['comps'][ci[c['ref']]]
            if c != b:
                assert c['ref'] in refs, '%s comps_after changes %s' % (h, c['ref'])
                C['comps'][ci[c['ref']]] = copy.deepcopy(c)
    for p in parts:
        c = C['comps'][ci[p['ref']]]
        assert c['layer'] == p['to']['layer'].upper(), p['ref']
        if p['to']['layer'] == 'Top':
            assert abs((c['rot'] - p['to']['rot']) % 360) < 1e-6, (p['ref'], c['rot'])
        else:   # a 2-pad body is symmetric: body_check needs the axis only
            assert abs((c['rot'] - p['to']['rot']) % 180) < 1e-6, (p['ref'], c['rot'])

    # ---- silk -------------------------------------------------------------------------------------------------------
    moved = {p['ref']: p for p in parts}
    SB = silk_board

    def find(kind, layer, own, g):
        L = {'arc': SB['arcs'], 'track': SB['tracks'], 'text': SB['texts']}[kind]
        hits = []
        for o in L:
            if o['layer'] != layer or o['owner'] != own:
                continue
            if kind == 'arc' and max(abs(o['x'] - g['x']), abs(o['y'] - g['y']), abs(o['r'] - g['r']), abs(o['w'] - g['w'])) < 0.005:
                hits.append(o)
            if kind == 'track' and abs(o['w'] - g['w']) < 0.005 and (
                    max(abs(o['x1'] - g['x1']), abs(o['y1'] - g['y1']), abs(o['x2'] - g['x2']), abs(o['y2'] - g['y2'])) < 0.005 or
                    max(abs(o['x1'] - g['x2']), abs(o['y1'] - g['y2']), abs(o['x2'] - g['x1']), abs(o['y2'] - g['y1'])) < 0.005):
                hits.append(o)
            if kind == 'text' and o['text'] == g['text'] and max(abs(o['x'] - g['x']), abs(o['y'] - g['y']), abs(o['h'] - g['h'])) < 0.005 \
                    and abs(o['rot'] - g['rot']) < 0.01:
                hits.append(o)
        return hits

    silk = []
    for h in HOLES:
        for s in H[h]['silk']:
            op, kind = s['op'], s['kind']
            if op in ('none',) or 'old' not in s:
                silk.append({'hole': h[-1], 'op': 'none', 'kind': kind, 'layer': s.get('layer'), 'owner': s.get('owner'),
                             'old': s.get('old'), 'new': s.get('new'), 'why': s['why']})
                continue
            own = s.get('owner')
            layer = s['layer']
            g_old = dict(s['old'])
            g_new = dict(s['new'])
            if kind == 'arc':
                for g in (g_old, g_new):
                    if 'cx' in g:
                        g['x'], g['y'] = g.pop('cx'), g.pop('cy')
            if kind == 'text':
                for g in (g_old, g_new):
                    if 'w' in g and 'stroke' not in g:
                        g['stroke'] = g.pop('w')
            hits = find(kind, layer, own, g_old)
            assert len(hits) == 1, '%s silk %s %s old found %d times' % (h, kind, g_old, len(hits))
            exact = {kk: v for kk, v in hits[0].items() if kk not in ('layer', 'owner')}
            if own:                                   # component-owned: follows the part's rigid move
                p = moved[own]
                assert p['from']['layer'] == p['to']['layer'], 'owned silk on a flipped part ' + own
                _, f, _ = rigid(p['from']['pads'], p['to']['pads'])
                if kind == 'arc':
                    nx, ny = f(exact['x'], exact['y'])
                    calc = dict(exact, x=round(nx, 4), y=round(ny, 4))
                    ok = abs(calc['x'] - g_new['x']) < 0.002 and abs(calc['y'] - g_new['y']) < 0.002
                else:
                    a, b = f(exact['x1'], exact['y1']), f(exact['x2'], exact['y2'])
                    calc = dict(exact, x1=round(a[0], 4), y1=round(a[1], 4), x2=round(b[0], 4), y2=round(b[1], 4))
                    ok = (max(abs(calc['x1'] - g_new['x1']), abs(calc['y1'] - g_new['y1']), abs(calc['x2'] - g_new['x2']),
                              abs(calc['y2'] - g_new['y2'])) < 0.002 or
                          max(abs(calc['x1'] - g_new['x2']), abs(calc['y1'] - g_new['y2']), abs(calc['x2'] - g_new['x1']),
                              abs(calc['y2'] - g_new['y1'])) < 0.002)
                assert ok, '%s owned silk new %s != rigid move %s' % (h, g_new, calc)
                silk.append({'hole': h[-1], 'op': 'move', 'kind': kind, 'layer': layer, 'owner': own,
                             'applied_by': 'AsarMountPlace (component-owned: moves with %s; AsarMountSilk checks it)' % own,
                             'old': exact, 'new': calc, 'why': s['why']})
            else:
                new = dict(exact, x=round(g_new['x'], 4), y=round(g_new['y'], 4))
                silk.append({'hole': h[-1], 'op': 'move', 'kind': kind, 'layer': layer, 'owner': None,
                             'applied_by': 'AsarMountSilk', 'old': exact, 'new': new, 'why': s['why']})
    silk.append({'hole': '-', 'op': 'none', 'kind': 'nameon/commenton', 'layer': None, 'owner': ','.join(sorted(moved)),
                 'old': None, 'new': None,
                 'why': 'every moved part has NameOn FALSE and CommentOn FALSE on the board (Components6) and keeps it; '
                        'AsarMountPlace re-asserts False on each moved part'})
    # every overlay primitive owned by a moved part must be listed (so nothing owned moves unseen)
    for kind, L in (('arc', SB['arcs']), ('track', SB['tracks'])):
        for o in L:
            if o['owner'] in moved:
                assert any(s['op'] == 'move' and s['kind'] == kind and s['owner'] == o['owner'] and
                           s['old'] == {kk: v for kk, v in o.items() if kk not in ('layer', 'owner')} for s in silk), \
                    'owned %s of %s not listed: %s' % (kind, o['owner'], o)
    owned_text = [t for t in SB['texts'] if t['owner'] in moved]
    say('owned overlay texts of moved parts (hidden designators/comments, follow their parts): %d' % len(owned_text))

    # ---- counts -----------------------------------------------------------------------------------------------------
    def kinds(V):
        return collections.Counter(via_kind(v) for v in V)
    kb, kp = kinds(base['vias']), kinds(P['vias'])
    say('vias base %s -> placed %s' % (dict(sorted(kb.items())), dict(sorted(kp.items()))))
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
    say('wrote parts.json (%d parts), plan.json, silk.json (%d entries), comps_after.json, model_parts.json, '
        'model_placed.json' % (len(parts), len(silk)))
    say('BUILD PASS')


if __name__ == '__main__':
    main()
