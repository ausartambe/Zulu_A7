"""straighten router jog chains with exact clearance checks: python -B simplify.py <route_model.json> <routes.json> <out.json> [aim]
a chain = consecutive same-net same-layer new tracks through nodes of degree 2 with no via / pad; greedy farthest
reach, a shortcut kept only if it stays >= aim (default 0.10) from every other-net object on its layer (JP pads at
1.524, X3 keep-outs included) and >= 0.40 + w/2 from the board edge."""
import json, math, sys
from collections import defaultdict
sys.dont_write_bytecode = True
H = 'C:/Users/tambe/Documents/Electronics/Zulu_A7/Zulu_A7_Fab_B/Rev_4/tools/route/rev4/jtag/harness'
sys.path.insert(0, H)
import jtaglib as L
sys.path.insert(1, L.TOOLS)
import judge as J
M = json.load(open(sys.argv[1]))
R = json.load(open(sys.argv[2]))
aim = float(sys.argv[4]) if len(sys.argv) > 4 else 0.10
STACK = L.STACK
BW, BH = M['board']['w'], M['board']['h']
for v in M['vias']:
    v.setdefault('span', L.span(v))
rv = [dict(v, span=STACK[STACK.index(v['from']):STACK.index(v['to']) + 1]) for v in R['vias']]

def obstacles(net, layer, extra_t):
    out = []
    for p in M['pads']:
        if (p['net'] or '') != net and layer in J.pad_layers(p):
            out.append(('p', p))
    for t in M['tracks'] + extra_t:
        if t['net'] != net and t['layer'] == layer:
            out.append(('t', t))
    for v in M['vias'] + rv:
        if v['net'] != net and layer in v['span']:
            out.append(('v', v))
    return out

def ok(seg, obs):
    w = seg['w'] / 2
    for x, y in ((seg['x1'], seg['y1']), (seg['x2'], seg['y2'])):
        if min(x, y, BW - x, BH - y) < 0.40 + w - 1e-6:
            return False
    bx = J.bbox('t', seg)
    for k, o in obs:
        b = J.bbox(k, o)
        if b[0] > bx[2] + aim or bx[0] > b[2] + aim or b[1] > bx[3] + aim or bx[1] > b[3] + aim:
            continue
        if J.gap('t', seg, k, o) < aim - 1e-6:
            return False
    return True

def key(x, y):
    return (round(x, 4), round(y, 4))

new_t = []
groups = defaultdict(list)
for t in R['tracks']:
    groups[(t['net'], t['layer'])].append(t)
stats = []
for (net, layer), ts in groups.items():
    others = [t for t in R['tracks'] if t['net'] != net]
    obs = obstacles(net, layer, others)
    deg = defaultdict(int)
    adj = defaultdict(list)
    for i, t in enumerate(ts):
        a, b = key(t['x1'], t['y1']), key(t['x2'], t['y2'])
        deg[a] += 1
        deg[b] += 1
        adj[a].append((i, b))
        adj[b].append((i, a))
    term = set(n for n in deg if deg[n] != 2)
    for v in rv + M['vias']:
        if v['net'] == net and layer in v['span']:
            term.add(key(v['x'], v['y']))
    for p in M['pads']:
        if p['net'] == net and layer in J.pad_layers(p):
            for n in deg:
                if abs(n[0] - p['x']) <= p['w'] / 2 and abs(n[1] - p['y']) <= p['h'] / 2:
                    term.add(n)
    used = set()
    chains = []
    for s in list(term) + list(deg):
        for i, nb in adj[s]:
            if i in used:
                continue
            pts, cur, ii = [s], nb, i
            used.add(ii)
            pts.append(cur)
            while cur not in term and deg[cur] == 2:
                nxt = [(j, n2) for j, n2 in adj[cur] if j not in used]
                if not nxt:
                    break
                ii, cur = nxt[0]
                used.add(ii)
                pts.append(cur)
            chains.append(pts)
    w = ts[0]['w']
    n_before = len(ts)
    out = []
    for pts in chains:
        i = 0
        while i < len(pts) - 1:
            j = len(pts) - 1
            while j > i + 1:
                seg = {'net': net, 'layer': layer, 'w': w, 'x1': pts[i][0], 'y1': pts[i][1], 'x2': pts[j][0], 'y2': pts[j][1]}
                if ok(seg, obs):
                    break
                j -= 1
            out.append({'net': net, 'layer': layer, 'w': w, 'x1': pts[i][0], 'y1': pts[i][1], 'x2': pts[j][0], 'y2': pts[j][1]})
            i = j
    new_t += out
    stats.append('%s %s %d -> %d' % (net, layer, n_before, len(out)))
json.dump({'vias': R['vias'], 'tracks': new_t, 'remove': [], 'log': R.get('log', []) + ['simplified: ' + '; '.join(stats)]},
          open(sys.argv[3], 'w'), indent=0)
print('\n'.join(sorted(stats)))
print('tracks %d -> %d' % (len(R['tracks']), len(new_t)))
