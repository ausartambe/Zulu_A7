"""look.py RESULT [--list] [--layer L] -- what a reviewer sees and judge.py does not count, per layer:
  shallow   track end less than 0.10 mm deep in its pad (measured to the pad edge; small pads: less than 40 % of the half side)
  offcentre track end inside a via land but more than 0.02 mm from the via centre
  widestep  S-shaped side step shorter than 1.5 x its width on a track of 0.25 mm or more, outside own lands
  hook      free run that turns by more than 135 degrees in total to one side within 2 mm
  zigzag    three or more alternating bends within 1.5 mm of free run
"""
# Asar Feather Rev 4 port (2026-12-23) of Zulu_A7_Fab_B/Rev_7/tools/route/human_route/look.py; unchanged (board-neutral)
import collections, json, math, os, sys
sys.dont_write_bytecode = True
HERE = os.path.dirname(os.path.abspath(__file__)).replace(chr(92), '/'); sys.path.insert(0, HERE)
import judge as J
G, C = J.G, J.C


def scan(M, L):
    pads = [p for p in M['pads'] if L in G.pad_layers(p)]; vias = [v for v in M['vias'] if L in v['span']]
    tr = [t for t in M['tracks'] if t['layer'] == L]; out = collections.defaultdict(list)
    pn = collections.defaultdict(list); vn = collections.defaultdict(list); adj = collections.defaultdict(list)
    for p in pads: pn[p['net']].append(p)
    for v in vias: vn[v['net']].append(v)
    k = lambda x, y: (round(x, 3), round(y, 3))
    for i, t in enumerate(tr):
        adj[(t['net'], k(t['x1'], t['y1']))].append(i); adj[(t['net'], k(t['x2'], t['y2']))].append(i)

    def cover(net, q):
        for v in vn[net]:
            d = math.hypot(v['x'] - q[0], v['y'] - q[1])
            if d <= v['size'] / 2 + 1e-4: return ('v', v, d)
        for p in pn[net]:
            if C.pad_point(p, *q) <= 1e-4: return ('p', p, 0)
        return None
    cov = {n: cover(*n) for n in adj}
    for n, ii in adj.items():
        c = cov[n]
        if c is None: continue
        if len(ii) == 1 or c[0] == 'v':
            if c[0] == 'v':
                if c[2] > 0.02 and len(ii) == 1: out['offcentre'].append((n, tr[ii[0]]))
            else:
                p = c[1]
                if len(ii) > 1: continue
                if any(abs(v['x'] - n[1][0]) + abs(v['y'] - n[1][1]) < 1e-3 for v in vn[n[0]]): continue
                t = tr[ii[0]]; a, b = k(t['x1'], t['y1']), k(t['x2'], t['y2']); o = b if a == n[1] else a
                if C.pad_point(p, *o) <= 1e-4 and len(adj[(n[0], o)]) > 1: pass
                if C.pad_round(p): d = min(p['w'], p['h']) / 2 - math.hypot(p['x'] - n[1][0], p['y'] - n[1][1]); h = min(p['w'], p['h']) / 2
                else: d = min(p['w'] / 2 - abs(p['x'] - n[1][0]), p['h'] / 2 - abs(p['y'] - n[1][1])); h = min(p['w'], p['h']) / 2
                if d < min(0.10, 0.4 * h): out['shallow'].append((n, t, p['ref'] + '-' + p['pad'], round(d, 3)))
    # chains of free vertices
    used = set()
    for n0, ii in adj.items():
        for i0 in ii:
            if len(ii) == 2 and cov[n0] is None: continue
            if (i0, n0) in used: continue
            run = [n0[1]]; w = []; n, i = n0, i0
            while True:
                t = tr[i]; a, b = k(t['x1'], t['y1']), k(t['x2'], t['y2']); o = b if a == n[1] else a
                used.add((i, n)); m = (n[0], o); used.add((i, m)); run.append(o); w.append(t['w'])
                if len(adj[m]) != 2 or cov[m] is not None: break
                j = [x for x in adj[m] if x != i]
                if not j: break
                n, i = m, j[0]
                if len(run) > 400: break
            pts = run
            ang = []
            for a, b, c in zip(pts, pts[1:], pts[2:]):
                u, v = (b[0] - a[0], b[1] - a[1]), (c[0] - b[0], c[1] - b[1]); ang.append(math.degrees(math.atan2(u[0] * v[1] - u[1] * v[0], u[0] * v[0] + u[1] * v[1])))
            seg = [math.dist(a, b) for a, b in zip(pts, pts[1:])]
            for q in range(1, len(seg) - 1):
                if w[q] >= 0.25 and ang[q - 1] * ang[q] < 0 and seg[q] < 1.5 * w[q]: out['widestep'].append((n0[0], pts[q], pts[q + 1], w[q], round(seg[q], 3)))
            for q in range(len(ang)):
                s = 0; l = 0
                for r in range(q, len(ang)):
                    if ang[r] * ang[q] <= 0: break
                    s += abs(ang[r])
                    if r > q: l += seg[r]
                    if l > 2: break
                    if s > 136 and r > q: out['hook'].append((n0[0], pts[q + 1], round(s))); break
            q = 0
            while q + 2 < len(ang):
                r = q; l = 0
                while r + 1 < len(ang) and ang[r] * ang[r + 1] < 0 and l + seg[r + 1] <= 1.5: l += seg[r + 1]; r += 1
                if r - q >= 2: out['zigzag'].append((n0[0], pts[q + 1], pts[r + 1])); q = r
                q += 1
    return out


if __name__ == '__main__':
    a = sys.argv[1:]; ls = '--list' in a; only = a[a.index('--layer') + 1] if '--layer' in a else None
    for f in [x for x in a if x.endswith('.json')]:
        M = J.load(HERE + '/model_base.json'); r = json.load(open(f)); M['tracks'] = r['tracks']; M['vias'] = r['vias']
        for v in M['vias']: v['span'] = G.span(v)
        print(f)
        for L in ['Top Layer', 'L3-SIG', 'L4-SIG', 'Bottom Layer']:
            if only and L != only: continue
            o = scan(M, L); print('  %-13s' % L, '  '.join('%s %d' % (k, len(o[k])) for k in ('shallow', 'offcentre', 'widestep', 'hook', 'zigzag')))
            if ls:
                for k in ('shallow', 'offcentre', 'widestep', 'hook', 'zigzag'):
                    for x in o[k]: print('     ', k, str(x)[:200])
