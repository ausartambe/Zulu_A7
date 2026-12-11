"""ctool.py -- planner C quick checker (read-only on the project; imports the JTAG harness judge, route_conn,
prune_stubs and j1lib without changing them).

    python -B ctool.py <base_moved.json> <plan.json> [--plot out.png x0,y0,x1,y1 layers]

Applies a twin plan (emit format) to base_moved exactly like judge.py, then reports:
  emit-match problems, NEW model DRC rows vs CURRENT (clearance / hole / edge 0.30 on the new outline),
  margin of every added track / via to other-net copper (aim 0.10), hole-to-hole of added vias vs every hole
  sharing a layer (any net; TH pads on every layer), opens per net, dead copper on the touched nets,
  octilinearity of added tracks, hand gap (exact J1 shape) per side, new copper to the new east edge.
"""
import json
import math
import os
import sys
from collections import defaultdict

sys.dont_write_bytecode = True
ROOT = 'C:/Users/tambe/Documents/Electronics/Zulu_A7/Zulu_A7_Fab_B/Rev_4'
sys.path.insert(0, ROOT + '/tools/route/rev4/jtag/harness')
sys.path.insert(0, ROOT + '/tools')
sys.path.insert(0, ROOT + '/tools/route/rev4/j1/harness')
import judge as J  # noqa: E402
import route_conn as C  # noqa: E402
import prune_stubs as PS  # noqa: E402
import j1lib as L  # noqa: E402

STACK = J.STACK


def span(v):
    return J.span(v)


def apply(B, P):
    kt, kv, probs = J.emit_match(B, P)
    R = dict(B)
    R['tracks'] = [t for i, t in enumerate(B['tracks']) if i not in kt] + [dict(t) for t in P.get('tracks', [])]
    R['vias'] = [v for i, v in enumerate(B['vias']) if i not in kv] + [
        {'net': v['net'], 'x': v['x'], 'y': v['y'], 'size': v['size'], 'hole': v['hole'], 'span': span(v)}
        for v in P.get('vias', [])]
    return R, probs


def objs_on(M, layer):
    out = []
    for p in M['pads']:
        if layer in J.pad_layers(p):
            out.append(('p', p))
    for t in M['tracks']:
        if t['layer'] == layer:
            out.append(('t', t))
    for v in M['vias']:
        if layer in v['span']:
            out.append(('v', v))
    return out


def margins(R, P):
    """min gap of each added object to other-net copper on its layers"""
    rows = []
    cache = {l: objs_on(R, l) for l in STACK}
    for t in P.get('tracks', []):
        best = (9.0, None)
        for k, o in cache[t['layer']]:
            if (o.get('net') or '') == t['net']:
                continue
            g = J.gap('t', t, k, o)
            if g < best[0]:
                best = (g, J.desc(k, o))
        rows.append((round(best[0], 4), 't %s %s (%.3f,%.3f)-(%.3f,%.3f)' % (t['net'], t['layer'][:3], t['x1'], t['y1'], t['x2'], t['y2']), best[1]))
    for v in P.get('vias', []):
        v2 = dict(v, span=span(v))
        best = (9.0, None)
        for l in v2['span']:
            for k, o in cache[l]:
                if (o.get('net') or '') == v['net']:
                    continue
                g = J.gap('v', v2, k, o)
                if g < best[0]:
                    best = (g, '%s on %s' % (J.desc(k, o), l[:3]))
        rows.append((round(best[0], 4), 'v %s (%.3f,%.3f) %s-%s' % (v['net'], v['x'], v['y'], v2['span'][0][:3], v2['span'][-1][:3]), best[1]))
    return sorted(rows)


def holes(R, P):
    rows = []
    for v in P.get('vias', []):
        sp = set(span(v))
        best = (9.0, None)
        for o in R['vias']:
            if not (set(o['span']) & sp):
                continue
            d = math.hypot(o['x'] - v['x'], o['y'] - v['y'])
            if d < 1e-6:
                continue
            g = d - o['hole'] / 2 - v['hole'] / 2
            if g < best[0]:
                best = (g, 'via %s (%.3f,%.3f)' % (o['net'], o['x'], o['y']))
        for p in R['pads']:
            if p['drill'] <= 0:
                continue
            g = math.hypot(p['x'] - v['x'], p['y'] - v['y']) - p['drill'] / 2 - v['hole'] / 2
            if g < best[0]:
                best = (g, 'pad %s-%s' % (p['ref'], p['pad']))
        rows.append((round(best[0], 4), 'v %s (%.3f,%.3f)' % (v['net'], v['x'], v['y']), best[1]))
    return sorted(rows)


def octi(P):
    bad = []
    for t in P.get('tracks', []):
        dx, dy = t['x2'] - t['x1'], t['y2'] - t['y1']
        if abs(dx) < 1e-9 and abs(dy) < 1e-9:
            bad.append(('zero', t))
            continue
        a = math.degrees(math.atan2(dy, dx)) % 45.0
        if min(a, 45.0 - a) > 0.01:
            bad.append((round(min(a, 45 - a), 3), t))
        if math.hypot(dx, dy) < 0.06:
            bad.append(('short', t))
    return bad


def hand(R):
    j1 = [p for p in R['pads'] if p['ref'] == 'J1']
    smd = [p for p in R['pads'] if p['drill'] == 0 and p['layers'] and p['layers'][0] in ('Top Layer', 'Bottom Layer')
           and abs(p['x'] - 64.5) < 8 and p['ref'] != 'KO']
    rows = L.hand_gap(j1, {'1': 2}, smd)
    out = {}
    for side in ('Top Layer', 'Bottom Layer'):
        rr = [r for r in rows if r[3] == side]
        out[side] = rr[:6]
    return out


def dead(R, nets):
    sub = {'planes': R['planes'], 'board': R['board'],
           'pads': [p for p in R['pads'] if p['net'] in nets],
           'tracks': [t for t in R['tracks'] if t['net'] in nets],
           'vias': [v for v in R['vias'] if v['net'] in nets]}
    dt, dv, nt, nv = PS.analyse(sub)
    ids = {id(t) for t in sub['tracks']}
    return [t for t in dt if id(t) in ids], dv


def report(base_p, plan_p, cur=None):
    B = json.load(open(base_p))
    B, _ = L._jl().strip_ko(B)
    P = json.load(open(plan_p))
    R, probs = apply(B, P)
    out = []
    out.append('emit problems: %s' % (probs or 'none'))
    CUR = cur or json.load(open(L.CURRENT))
    v0 = J.drc(CUR)
    v1 = J.drc(R)
    new = {k: v for k, v in v1.items() if k not in v0}
    out.append('model DRC: current %d, result %d, new %d' % (len(v0), len(v1), len(new)))
    for k, v in sorted(new.items(), key=lambda kv: kv[1])[:40]:
        out.append('   NEW ' + v)
    isl = C.islands(R)
    oc = C.open_count(isl)
    out.append('opens: %s' % (oc or 0))
    nets = {t['net'] for t in P.get('tracks', [])} | {v['net'] for v in P.get('vias', [])} | \
           {t['net'] for t in P.get('remove', [])} | {v['net'] for v in P.get('remove_vias', [])} | \
           {p['net'] for p in B['pads'] if p['ref'] in ('J1', 'R26', 'R29', 'R32', 'R90', 'R93')}
    nets.discard('')
    dt, dv = dead(R, nets)
    out.append('dead copper on %d touched nets: %d tracks, %d vias' % (len(nets), len(dt), len(dv)))
    for t in dt:
        out.append('   DEAD t %s %s (%.4f,%.4f)-(%.4f,%.4f)' % (t['net'], t['layer'], t['x1'], t['y1'], t['x2'], t['y2']))
    for v in dv:
        out.append('   DEAD v %s (%.4f,%.4f) %s-%s' % (v['net'], v['x'], v['y'], v['span'][0], v['span'][-1]))
    mg = margins(R, P)
    out.append('added-copper margin (min first; aim 0.10):')
    for r in mg[:12]:
        out.append('   %.4f %s | %s' % r)
    hh = holes(R, P)
    out.append('added-via hole gaps (rule 0.24):')
    for r in hh[:8]:
        out.append('   %.4f %s | %s' % r)
    ob = octi(P)
    out.append('octilinear problems: %d %s' % (len(ob), ob[:5]))
    hg = hand(R)
    for side, rr in hg.items():
        out.append('hand gap %s: %s' % (side, rr[:4]))
    E = R['board']['w']
    emin = 9.0
    for t in P.get('tracks', []):
        emin = min(emin, E - max(t['x1'], t['x2']) - t['w'] / 2)
    for v in P.get('vias', []):
        emin = min(emin, E - v['x'] - v['size'] / 2)
    out.append('new copper to the east edge: %.4f' % emin)
    nt = len(P.get('tracks', []))
    out.append('plan: remove %d tracks %d vias; add %d tracks %d vias (net vias %+d)' % (
        len(P.get('remove', [])), len(P.get('remove_vias', [])), nt, len(P.get('vias', [])),
        len(P.get('vias', [])) - len(P.get('remove_vias', []))))
    return R, '\n'.join(out)


if __name__ == '__main__':
    R, txt = report(sys.argv[1], sys.argv[2])
    print(txt)
    if '--save' in sys.argv:
        json.dump(R, open(sys.argv[sys.argv.index('--save') + 1], 'w', newline='\n'))
