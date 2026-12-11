"""Planner A quick pre-gate: apply a twin plan to A/place/base_moved.json and measure every NEW track / via (and the
moved pads) against other-net copper on shared layers (judge.gap; JP pads 1.524 on every layer as the gates measure,
Bottom also at the real 1.30 land), hole-to-hole (TH holes on every layer, any net; vias sharing a layer), the board
edge (0.40), through vias over SMD pads, X3 keep-outs (model.json KO pads: Top strips for Top copper, L5 G-rings for
through vias) and microvias not fully inside an SMD pad.  Read-only; prints the worst items.

    python -B tools/route/rev4/jtag/A/chk.py <plan.json> [N]"""
import json
import math
import os
import sys

sys.dont_write_bytecode = True
HERE = os.path.dirname(os.path.abspath(__file__))
TOOLS = 'C:/Users/tambe/Documents/Electronics/Zulu_A7/Zulu_A7_Fab_B/Rev_4/tools'
sys.path.insert(0, TOOLS + '/route/rev4/jtag/harness')
sys.path.insert(1, TOOLS)
import judge as J  # noqa: E402
import compose_plan as CP  # noqa: E402
import route_conn as C  # noqa: E402

STACK = J.STACK
W, H = 69.85, 25.4
MOVERS = ('JP3', 'JP4', 'C11', 'C12', 'C13', 'R34', 'R35')


def lays(k, o):
    if k == 'p':
        return set(J.pad_layers(o))
    if k == 't':
        return {o['layer']}
    return set(o['span'])


def edge(k, o):
    if k == 't':
        r = o['w'] / 2
        return min(min(x - r, y - r, W - x - r, H - y - r) for x, y in ((o['x1'], o['y1']), (o['x2'], o['y2'])))
    r = o['size'] / 2
    return min(o['x'] - r, o['y'] - r, W - o['x'] - r, H - o['y'] - r)


def analyse(P, base=None):
    BM = json.load(open(base or os.path.join(HERE, 'place', 'base_moved.json')))
    for v in BM['vias']:
        v['span'] = J.span(v)
    MK = json.load(open(os.path.join(HERE, 'place', 'model.json')))
    KO = [p for p in MK['pads'] if p.get('ref') == 'KO']
    R = CP.apply(BM, P)
    for v in R['vias']:
        v['span'] = J.span(v)
    newt = [dict(t) for t in P['tracks']]
    newv = [dict(v, span=J.span(v)) for v in P['vias']]
    movp = [p for p in R['pads'] if p['ref'] in MOVERS]
    objs = [('p', p) for p in R['pads']] + [('t', t) for t in R['tracks']] + [('v', v) for v in R['vias']]
    bb = [J.bbox(k, o) for k, o in objs]
    rows = []
    for kn, n in [('t', t) for t in newt] + [('v', v) for v in newv] + [('p', p) for p in movp]:
        ln = lays(kn, n)
        b0 = J.bbox(kn, n)
        best = (9.0, None, None)
        for (ko, o), b in zip(objs, bb):
            if o is n or (o.get('net') or '') == (n.get('net') or '') and n.get('net'):
                continue
            if kn == 'p' and ko == 'p' and o['ref'] == n['ref']:
                continue
            if b[0] > b0[2] + 0.5 or b[2] < b0[0] - 0.5 or b[1] > b0[3] + 0.5 or b[3] < b0[1] - 0.5:
                continue
            sh = ln & lays(ko, o)
            if not sh:
                continue
            g = J.gap(kn, n, ko, o)
            if g < best[0]:
                best = (g, J.desc(ko, o), sorted(sh, key=STACK.index)[0])
        rows.append((round(best[0], 4), J.desc(kn, n), best[1], best[2]))
    rows.sort(key=lambda r: r[0])
    # hole to hole: new vias vs every hole sharing a layer (TH pads every layer, any net)
    holes = [(p['x'], p['y'], p['drill'], set(STACK), 'pad %s-%s(%s)' % (p['ref'], p['pad'], p['net']), p['net']) for p in R['pads'] if p['drill'] > 0] + \
            [(v['x'], v['y'], v['hole'], set(v['span']), 'via %s %.3f,%.3f %s-%s' % (v['net'], v['x'], v['y'], v['span'][0][:3], v['span'][-1][:3]), v['net'])
             for v in R['vias']]
    hh = []
    for v in newv + [dict(p, hole=p['drill'], span=STACK) for p in movp if p['drill'] > 0]:
        best = (9.0, None)
        for x, y, hd, ls, d, net in holes:
            if not (ls & set(v['span'])):
                continue
            dd = math.hypot(x - v['x'], y - v['y'])
            if dd < 1e-6:
                continue
            g = dd - hd / 2 - v['hole'] / 2
            if g < best[0]:
                best = (g, d)
        hh.append((round(best[0], 4), '%s %.3f,%.3f %s' % (v['net'], v['x'], v['y'], 'TH' if 'drill' in v and v.get('drill') else '%s-%s' % (v['span'][0][:3], v['span'][-1][:3])), best[1]))
    hh.sort(key=lambda r: r[0])
    # edge, through over SMD, KO, microvia in SMD
    smd = [p for p in R['pads'] if not p['drill']]
    issues = []
    for k, o in [('t', t) for t in newt] + [('v', v) for v in newv]:
        e = edge(k, o)
        if e < 0.40:
            issues.append('EDGE %.3f %s' % (e, J.desc(k, o)))
    for v in newv:
        thr = v['span'][0] == 'Top Layer' and v['span'][-1] == 'Bottom Layer'
        for p in smd:
            if not set(p['layers']) & set(v['span']):
                continue
            g = C.pad_point(p, v['x'], v['y']) - v['size'] / 2
            if thr and g < 0.02:
                issues.append('THROUGH-SMD %.3f %s | %s-%s' % (g, J.desc('v', v), p['ref'], p['pad']))
            if not thr and p['net'] == v['net'] and g < 0 and (abs(v['x'] - p['x']) > p['w'] / 2 - v['size'] / 2 + 1e-4 or
                                                               abs(v['y'] - p['y']) > p['h'] / 2 - v['size'] / 2 + 1e-4):
                issues.append('uVIA-PARTLY-IN-PAD %s | %s-%s' % (J.desc('v', v), p['ref'], p['pad']))
        for p in KO:
            if not set(p['layers']) & set(v['span']):
                continue
            g = C.pad_point(p, v['x'], v['y']) - v['size'] / 2
            if g < 0.09:
                issues.append('KO %.3f %s | KO %s' % (g, J.desc('v', v), p['pad']))
    for t in newt:
        for p in KO:
            if t['layer'] not in p['layers']:
                continue
            g = C.pad_seg(p, (t['x1'], t['y1'], t['x2'], t['y2'])) - t['w'] / 2
            if g < 0.09:
                issues.append('KO %.3f %s | KO %s' % (g, J.desc('t', t), p['pad']))
    return rows, hh, issues, R


def main():
    P = json.load(open(sys.argv[1]))
    n = int(sys.argv[2]) if len(sys.argv) > 2 else 25
    rows, hh, issues, R = analyse(P)
    print('copper gaps (new tracks / vias / moved pads -> nearest other net on a shared layer), worst %d:' % n)
    for r in rows[:n]:
        print('  %.4f  %s  <->  %s  [%s]' % r)
    print('hole-to-hole worst:')
    for r in hh[:8]:
        print('  %.4f  %s  <->  %s' % r)
    print('issues: %d' % len(issues))
    for i in issues:
        print('  ' + i)
    oc = C.open_count(C.islands(R))
    print('open: %d %s' % (sum(oc.values()), dict(oc)))


if __name__ == '__main__':
    main()
