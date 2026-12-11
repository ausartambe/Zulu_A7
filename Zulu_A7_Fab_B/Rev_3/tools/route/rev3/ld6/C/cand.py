"""cand.py -- planner C: fast numeric evaluation of LD6 / R136 / dot / label candidates (Fab B Rev 3 LD6 move).
Read-only on the project.  Uses the gate's own libraries (ld6lib, judge.gap, body_check.build, rev3_silk) on the
CURRENT model with the old LD6 / R136 copper removed; mask openings: LD6 1:1, other pads from the board's geom
(fix1 sliver rules).  This is a pre-filter only: gate_ld6.py is the judge.
"""
import json, math, os, sys
sys.dont_write_bytecode = True
T = 'C:/Users/tambe/Documents/Electronics/Zulu_A7/Zulu_A7_Fab_B/Rev_3/tools'
sys.path.insert(0, T); sys.path.insert(0, T + '/route/rev2/judge'); sys.path.insert(0, T + '/route/rev3/ld6/harness')
sys.path.insert(0, T + '/route/rev3/silk')
import ld6lib as L
import judge as J
import body_check as BC
import rev3_silk as S

GEOM = T + '/route/rev3/ld6/harness/runs/null/geom_cur.json'
EXP = {'LD6': 0.0, 'R136': 0.05}
CC, CCX2, BP = 0.254, 0.05, 0.10
FULL = True


def base():
    M = json.load(open(L.CURRENT))
    ot, ov = set(L.old_track_keys()), set(L.old_via_keys())
    M['tracks'] = [t for t in M['tracks'] if L.tk(t) not in ot]
    for v in M['vias']:
        v['span'] = L.span(v)
    M['vias'] = [v for v in M['vias'] if L.vk(v) not in ov]
    return M


M0 = base()
G0 = json.load(open(GEOM))
for p in G0['pads']:
    p['cu'] = [p['x'] - p['w'] / 2, p['y'] - p['h'] / 2, p['x'] + p['w'] / 2, p['y'] + p['h'] / 2]
# mask boxes of the board (Rules6 expansion) from the null gate's sliver model are not in geom_cur; use the
# geom's own 'mask' (geom.py table) except LD6 (1:1) -- checked equal to sliver for the pads near the site below
D0 = json.load(open(L.COMPS_REV3))
BP0 = {(p['ref'], p['pad']): p for p in M0['pads']}
TOPOBJ = [('p', p) for p in M0['pads'] if 'Top Layer' in J.pad_layers(p) and p['ref'] not in L.MOVERS] + \
         [('t', t) for t in M0['tracks'] if t['layer'] == 'Top Layer'] + \
         [('v', v) for v in M0['vias'] if 'Top Layer' in v['span']]
BOTOBJ = [('p', p) for p in M0['pads'] if 'Bottom Layer' in J.pad_layers(p) and p['ref'] not in L.MOVERS] + \
         [('t', t) for t in M0['tracks'] if t['layer'] == 'Bottom Layer'] + \
         [('v', v) for v in M0['vias'] if 'Bottom Layer' in v['span']]


def pads_for(ld6, r136):
    out = {}
    for ref, pl in (('LD6', ld6), ('R136', r136)):
        for q in L.place_pads(BP0, ref, pl['x'], pl['y'], pl['rot'], pl.get('layer', 'TOP')):
            out[(ref, q['pad'])] = q
    return out


def copper(newpads, near=1.0):
    rows = []
    for k, q in newpads.items():
        objs = TOPOBJ if q['layers'] == ['Top Layer'] else BOTOBJ
        best = []
        for kb, o in objs:
            b = J.bbox(kb, o)
            if b[0] > q['x'] + near or b[2] < q['x'] - near or b[1] > q['y'] + near or b[3] < q['y'] - near:
                continue
            if o['net'] == q['net']:
                continue
            best.append((round(J.gap('p', q, kb, o), 4), J.desc(kb, o)))
        for k2, q2 in newpads.items():
            if k2 != k and q2['net'] != q['net'] and q2['layers'] == q['layers']:
                best.append((round(J.pad_pad(q, q2), 4), '%s-%s' % k2))
        best.sort()
        rows.append(('%s-%s' % k, best[:2]))
    return rows


def bodies(newpads, ld6, r136):
    M = dict(M0)
    M['pads'] = [newpads.get((p['ref'], p['pad']), p) for p in M0['pads']]
    D = json.loads(json.dumps(D0))
    for c in D['comps']:
        if c['ref'] == 'LD6':
            c['rot'], c['layer'] = float(ld6['rot']), 'TOP'
        if c['ref'] == 'R136':
            c['rot'], c['layer'] = float(r136['rot']), r136.get('layer', 'TOP')
    parts = BC.build(M, D)
    out = {}
    for ref in L.MOVERS:
        s = 'Top' if (ref == 'LD6' or r136.get('layer', 'TOP') == 'TOP') else 'Bottom'
        mine = parts[s][ref]
        cc, bp = [], []
        for other, v in parts[s].items():
            if other.split('[')[0] == ref:
                continue
            rule = CCX2 if other.startswith('X2') else CC
            for x in mine['body']:
                for y in v['body']:
                    cc.append((round(BC.gap(x, y) - rule, 4), other))
                for pb, p in v['pads']:
                    bp.append((round(BC.gap(x, pb) - BP, 4), '%s-%s' % (other, p['pad'])))
            for y in v['body']:
                for pb, p in mine['pads']:
                    bp.append((round(BC.gap(y, pb) - BP, 4), '%s body vs %s-%s' % (other, ref, p['pad'])))
        cc.sort(); bp.sort()
        out[ref] = {'cc_slack': cc[:2], 'bodypad_slack': bp[:2], 'body': mine['body']}
    return out, parts


def opening(q, ref):
    e = EXP[ref]
    return [q['x'] - q['w'] / 2 - e, q['y'] - q['h'] / 2 - e, q['x'] + q['w'] / 2 + e, q['y'] + q['h'] / 2 + e]


def web(a, b, b_circle=None):
    if b_circle:
        cx, cy, r = b_circle
        return S.circ_box(cx, cy, r, a)
    return S.bgap(a, b)


def masks(newpads):
    rows = []
    for k, q in newpads.items():
        side = 'Top' if q['layers'] == ['Top Layer'] else 'Bottom'
        a = opening(q, k[0])
        best = []
        for p in G0['pads']:
            if p['side'] != side or p['ref'] in L.MOVERS:
                continue
            if abs(p['x'] - q['x']) > 2.5 or abs(p['y'] - q['y']) > 2.5:
                continue
            m = p['mask']
            if p['shape'] == 'circle':
                g = web(a, None, (p['x'], p['y'], (m[2] - m[0]) / 2))
            else:
                g = web(a, m)
            best.append((round(g, 4), '%s-%s(%s)' % (p['ref'], p['pad'], p['net'])))
        for k2, q2 in newpads.items():
            if k2 != k and q2['layers'] == q['layers']:
                best.append((round(S.bgap(a, opening(q2, k2[0])), 4), '%s-%s' % k2))
        best.sort()
        rows.append(('%s-%s' % k, best[:2]))
    return rows


def geom_with(newpads, parts, dot, label):
    G = json.loads(json.dumps(G0))
    for p in G['pads']:
        k = (p['ref'], p['pad'])
        if k in newpads and p['side'] == 'Top':
            q = newpads[k]
            if q['layers'] != ['Top Layer']:
                p['side'] = 'Bottom'
            p.update(x=q['x'], y=q['y'], w=q['w'], h=q['h'])
            p['cu'] = [q['x'] - q['w'] / 2, q['y'] - q['h'] / 2, q['x'] + q['w'] / 2, q['y'] + q['h'] / 2]
            p['mask'] = opening(q, k[0])
    for s in ('Top', 'Bottom'):
        for ref in L.MOVERS:
            G['bodies'].get(s, {}).pop(ref, None)
    for ref in L.MOVERS:
        for s in ('Top', 'Bottom'):
            if ref in parts[s] and parts[s][ref]['body']:
                G['bodies'].setdefault(s, {})[ref] = [list(b) for b in parts[s][ref]['body']]
    for a in G['arcs']:
        if a['ref'] == 'LD6':
            a['cx'], a['cy'] = dot
    lab = [t for t in G['texts'] if t['kind'] == 'free' and t['text'] == 'LD6'][0]
    lab['x'], lab['y'], lab['rot'] = label['x'], label['y'], label.get('rot', 0.0)
    return G, lab['idx']


def silk(G, idx):
    T = S.shown_texts(G, {})
    S.DOT_R = 0.2
    a = [x for x in G['arcs'] if x['ref'] == 'LD6'][0]
    near = sorted((((math.hypot(a['cx'] - p['x'], a['cy'] - p['y']) - min(p['w'], p['h']) / 2) if p['shape'] == 'circle'
                    else S.circ_box(a['cx'], a['cy'], 0.0, p['cu'])) - 0.2, '%s-%s' % (p['ref'], p['pad']))
                  for p in G['pads'] if p['side'] == 'Top')
    dg = S.dot_gaps(G, a['cx'], a['cy'], 'LD6', T, 'opening')
    dworst = min(((g - r, g, w) for g, w, r in dg if r > 0))
    dbody = [w for g, w, r in dg if r == 0 and g < 0]
    t = [u for u in T if u['idx'] == idx][0]
    tg = S.text_gaps(G, t, [u for u in T if u['idx'] != idx], 'opening')
    tworst = min(((g - r, g, w) for g, w, r in tg if r > 0))
    tbody = [w for g, w, r in tg if r == 0 and g < 0]
    b = S.box_of(t)
    parts = {}
    for p in G['pads']:
        if p['side'] == 'Top' and p['ref']:
            parts[p['ref']] = min(parts.get(p['ref'], 9), S.bgap(b, p['cu']))
    for r, bs in G['bodies'].get('Top', {}).items():
        for bb in bs:
            parts[r] = min(parts.get(r, 9), S.bgap(b, bb))
    np_ = sorted((round(g, 4), r) for r, g in parts.items())[:3]
    ld6b = min(S.bgap(b, bb) for bb in G['bodies']['Top']['LD6'])
    full_c = S.full_check(G, T, 'copper') if FULL else []
    return {'dot_near': [(round(g, 4), w) for g, w in near[:2]], 'dot_lead': round(near[1][0] - near[0][0], 4),
            'dot_k': near[0][1] == 'LD6-K', 'dot_worst': (round(dworst[0], 4), round(dworst[1], 4), dworst[2]), 'dot_body': dbody,
            'label_box': [round(v, 3) for v in b], 'label_worst': (round(tworst[0], 4), round(tworst[1], 4), tworst[2]),
            'label_body': tbody, 'label_near': np_, 'label_ld6_body': round(ld6b, 4), 'full_copper_findings': len(full_c)}


def evaluate(ld6, r136, dot=None, label=None, verbose=True):
    newpads = pads_for(ld6, r136)
    cu = copper(newpads)
    bo, parts = bodies(newpads, ld6, r136)
    mk = masks(newpads)
    cur = {'LD6': L.CUR_PLACE['LD6']}
    newp = {'LD6': dict(ld6, layer='TOP')}
    ride = L.owned_move(33.725, 19.945, 'LD6', newp, cur)
    d = dot if dot else ride
    lab = label if label else {'x': 37.14, 'y': 19.6, 'rot': 0}
    G, idx = geom_with(newpads, parts, d, lab)
    sk = silk(G, idx)
    res = {'ld6': ld6, 'r136': r136, 'dot': [round(v, 4) for v in d], 'dot_rides': dot is None, 'label': lab,
           'copper': cu, 'bodies': {k: {kk: vv for kk, vv in v.items() if kk != 'body'} for k, v in bo.items()},
           'mask': mk, 'silk': sk}
    mins = {'copper': min(r[1][0][0] for r in cu), 'cc_slack': min(v['cc_slack'][0][0] for v in bo.values()),
            'bodypad_slack': min(v['bodypad_slack'][0][0] for v in bo.values()), 'web': min(r[1][0][0] for r in mk)}
    res['mins'] = mins
    if verbose:
        print(json.dumps(res, indent=None, default=str)[:4000])
    return res


if __name__ == '__main__':
    spec = json.loads(sys.argv[1])
    evaluate(spec['LD6'], spec['R136'], spec.get('dot'), spec.get('label'))
