"""widen.py <plan.json> <out_plan.json> NET=w1,w2,... [NET=...] [--split 1.0]

Widen the plan's NEW tracks of the given nets where the exact rules allow (owner: VU preferably 0.40): every added
track of NET (wider than nothing, narrower than w1) is tried at w1, then w2, ... and takes the first width whose exact
check against the whole result (prep/base_new - removals + plan, the KO pads of after_rip too) passes with 0.001 mm to
spare: clearance per router clearance() with SDRAM-D0..15, edge 0.40 (geo.problems). Ends do not move, so
connectivity is unchanged; widening never narrows. --split L first cuts each added track of the nets longer than L mm
into equal collinear pieces (so the wide part can run as far as the rules allow), and afterwards merges consecutive
collinear pieces of equal width back into one track."""
import json
import os
import sys

import ageo as X

sys.path.insert(0, X.TOOLS)
import compose_plan as CP  # noqa: E402

MARGIN = 0.001


def ok(t, idx, board):
    if X.geo.problems('t', t, idx, board, skip=lambda q: q.get('_self')):
        return False
    for k2, q, _ in idx.near('t', t, t['layer']):
        if q.get('_self'):
            continue
        n2 = q.get('net') or ''
        if n2 == t['net']:
            continue
        clr = max(X.R.clearance(t['net'], t['layer']), X.R.clearance(n2, t['layer']))
        if X.J.gap('t', t, k2, q) < clr + MARGIN:
            return False
    return True


def main():
    src, out = sys.argv[1], sys.argv[2]
    want = {}
    args = sys.argv[3:]
    split = 0.0
    if '--split' in args:
        k = args.index('--split')
        split = float(args[k + 1])
        args = args[:k] + args[k + 2:]
    for a in args:
        n, ws = a.split('=')
        want[n] = [float(w) for w in ws.split(',')]
    P = json.load(open(src))
    if split:
        nt = []
        for t in P['tracks']:
            L = ((t['x2'] - t['x1']) ** 2 + (t['y2'] - t['y1']) ** 2) ** 0.5
            if t['net'] in want and L > split:
                n = int(L / split) + 1
                for i in range(n):
                    nt.append(dict(t, x1=round(t['x1'] + (t['x2'] - t['x1']) * i / n, 4),
                                   y1=round(t['y1'] + (t['y2'] - t['y1']) * i / n, 4),
                                   x2=round(t['x1'] + (t['x2'] - t['x1']) * (i + 1) / n, 4) if i < n - 1 else t['x2'],
                                   y2=round(t['y1'] + (t['y2'] - t['y1']) * (i + 1) / n, 4) if i < n - 1 else t['y2']))
            else:
                nt.append(t)
        P['tracks'] = nt
    base = json.load(open(os.path.join(X.PREP, 'base_new.json')))
    M = CP.apply(base, P)
    KO = [p for p in json.load(open(os.path.join(X.PREP, 'after_rip.json')))['pads'] if p['ref'] == 'KO']
    M = dict(M, pads=M['pads'] + KO)
    for v in M['vias']:
        v['span'] = X.J.span(v)
    pk = {CP.tkey(t): i for i, t in enumerate(P['tracks'])}
    idx = X.geo.Index()
    for p in M['pads']:
        idx.add('p', p)
    for v in M['vias']:
        idx.add('v', v)
    live = []
    for t in M['tracks']:
        t = dict(t)
        idx.add('t', t)
        live.append(t)
    changed = 0
    for t in live:
        if t['net'] not in want or CP.tkey(t) not in pk:
            continue
        for w in want[t['net']]:
            if w <= t['w'] + 1e-6:
                break
            cand = dict(t, w=w)
            t['_self'] = True
            good = ok(cand, idx, M['board'])
            del t['_self']
            if good:
                i = pk[CP.tkey(t)]
                P['tracks'][i] = {k: cand[k] for k in ('net', 'layer', 'w', 'x1', 'y1', 'x2', 'y2')}
                t['w'] = w                      # the index holds t itself: later checks see the wider copper
                changed += 1
                print('widened %s %s (%.3f,%.3f)-(%.3f,%.3f) -> %.2f' % (t['net'], t['layer'], t['x1'], t['y1'],
                                                                         t['x2'], t['y2'], w))
                break
    if split:                                    # merge consecutive collinear pieces of one width back
        merged = True
        while merged:
            merged = False
            tr = P['tracks']
            for i, a in enumerate(tr):
                if a['net'] not in want:
                    continue
                for j, b in enumerate(tr):
                    if j == i or b['net'] != a['net'] or b['layer'] != a['layer'] or abs(b['w'] - a['w']) > 1e-9:
                        continue
                    if abs(b['x1'] - a['x2']) > 1e-6 or abs(b['y1'] - a['y2']) > 1e-6:
                        continue
                    cr = (a['x2'] - a['x1']) * (b['y2'] - b['y1']) - (a['y2'] - a['y1']) * (b['x2'] - b['x1'])
                    la = ((a['x2'] - a['x1']) ** 2 + (a['y2'] - a['y1']) ** 2) ** 0.5
                    lb = ((b['x2'] - b['x1']) ** 2 + (b['y2'] - b['y1']) ** 2) ** 0.5
                    if la * lb == 0 or abs(cr) / (la * lb) > 1e-3:   # 4-decimal split points: sub-micron bends
                        continue
                    if (a['x2'] - a['x1']) * (b['x2'] - b['x1']) + (a['y2'] - a['y1']) * (b['y2'] - b['y1']) <= 0:
                        continue
                    ends = [(round(a['x2'], 4), round(a['y2'], 4))]
                    used = sum(1 for o in tr if o['net'] == a['net'] and o['layer'] == a['layer'] and
                               ((round(o['x1'], 4), round(o['y1'], 4)) in ends or (round(o['x2'], 4), round(o['y2'], 4)) in ends))
                    if used != 2:                    # a T-junction or a via-free joint of more than two: keep it
                        continue
                    P['tracks'] = [o for k, o in enumerate(tr) if k not in (i, j)] + [dict(a, x2=b['x2'], y2=b['y2'])]
                    merged = True
                    break
                if merged:
                    break
    json.dump(P, open(out, 'w', newline='\n'), indent=1)
    print('widened %d tracks -> %s (%d tracks in the plan)' % (changed, out, len(P['tracks'])))


if __name__ == '__main__':
    main()
