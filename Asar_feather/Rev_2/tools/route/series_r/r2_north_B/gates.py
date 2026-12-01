"""Round-2 north-B gates (copy of round-1 north_B/gates.py; silk = the TRIMMED silk.json of this directory) that the board tools do not cover (all exact geometry, read-only).

    python gates.py <model_parts.json> <plan.json> [--write model_placed.json]

  apply      model_parts (base + the 16 new pads) - plan remove / remove_vias + plan tracks / vias  (route_check's
             matching: tracks by net, layer and rounded ends; vias by net, x, y, hole)
  newpad     every new pad >= 0.0762 to other-net copper on Top (tracks, vias reaching Top, pads, holes)
  silk       every new pad >= 0.26 to printing Top Overlay silk (silk.py boxes)
  body       0.66 x 0.36 box of each new part >= 0.26 from every other Top body (body_check nominal bodies, other new
             parts included) and not over U1 / U3
  dangling   no track end of D0-D7 / SDRAM-D0-7 / the re-routed nets that touches nothing of its net (stub), no via of
             those nets that joins fewer than two copper objects on distinct layers (useless via)
  angles     every plan track at 0/45/90 degrees
  lengths    per bit: SDRAM-Dn copper length U3 ball -> R pad 1 and Dn length U1 ball -> R pad 2 (shortest path over
             the net's tracks, via spans counted as 0), plus via counts on each path
"""
import argparse
import heapq
import json
import math
import os
import sys
from collections import defaultdict

HERE = os.path.dirname(os.path.abspath(__file__))
TOOLS = os.path.abspath(os.path.join(HERE, '..', '..', '..'))
sys.path.insert(0, TOOLS)
sys.path.insert(0, HERE)
import body_check  # noqa: E402
import route_conn as C  # noqa: E402
import design  # noqa: E402


def silk_boxes():
    return [tuple(s['box']) + (s['kind'] + ' ' + s.get('text', ''),) for s in json.load(open(os.path.join(HERE, 'silk.json')))]

STACK = ['Top Layer', 'L2-GND', 'L3-SIG', 'L4-SIG', 'L5-VCC3V3', 'Bottom Layer']
NEW = set(design.PARTS)


def span(v):
    return v['span'] if 'span' in v else STACK[STACK.index(v['from']):STACK.index(v['to']) + 1]


def apply(M, P):
    def same(t, r):
        return t['net'] == r['net'] and t['layer'] == r['layer'] and \
            {(round(t['x1'], 3), round(t['y1'], 3)), (round(t['x2'], 3), round(t['y2'], 3))} == \
            {(round(r['x1'], 3), round(r['y1'], 3)), (round(r['x2'], 3), round(r['y2'], 3))}

    def samev(v, r):
        return v['net'] == r['net'] and abs(v['x'] - r['x']) < 0.002 and abs(v['y'] - r['y']) < 0.002 and \
            abs(v['hole'] - r['hole']) < 0.002
    rm, rmv = P.get('remove', []), P.get('remove_vias', [])
    unmatched = [r for r in rm if not any(same(t, r) for t in M['tracks'])]
    unmatched_v = [r for r in rmv if not any(samev(v, r) for v in M['vias'])]
    Mx = dict(M)
    Mx['tracks'] = [t for t in M['tracks'] if not any(same(t, r) for r in rm)] + [
        {k: t[k] for k in ('net', 'layer', 'w', 'x1', 'y1', 'x2', 'y2')} for t in P['tracks']]
    Mx['vias'] = [v for v in M['vias'] if not any(samev(v, r) for r in rmv)] + [
        dict(net=v['net'], x=v['x'], y=v['y'], size=v['size'], hole=v['hole'], span=span(v)) for v in P['vias']]
    return Mx, unmatched, unmatched_v


def gap(a, b):
    dx = max(a[0] - b[2], b[0] - a[2])
    dy = max(a[1] - b[3], b[1] - a[3])
    if dx < 0 and dy < 0:
        return max(dx, dy)
    return math.hypot(max(dx, 0), max(dy, 0))


def newpad(M):
    new = [p for p in M['pads'] if p['ref'] in NEW]
    worst = []
    for p in new:
        for t in M['tracks']:
            if t['layer'] == 'Top Layer' and t['net'] != p['net']:
                g = C.pad_seg(p, (t['x1'], t['y1'], t['x2'], t['y2'])) - t['w'] / 2
                if g < 0.5:
                    worst.append((g, '%s-%s' % (p['ref'], p['pad']), 'track ' + t['net']))
        for v in M['vias']:
            if 'Top Layer' in v['span'] and v['net'] != p['net']:
                g = C.pad_point(p, v['x'], v['y']) - v['size'] / 2
                if g < 0.5:
                    worst.append((g, '%s-%s' % (p['ref'], p['pad']), 'via ' + v['net']))
        for q in M['pads']:
            if q is p or q['net'] == p['net'] or not (q['drill'] or 'Top Layer' in q['layers']):
                continue
            g = gap((p['x'] - p['w'] / 2, p['y'] - p['h'] / 2, p['x'] + p['w'] / 2, p['y'] + p['h'] / 2),
                    (q['x'] - q['w'] / 2, q['y'] - q['h'] / 2, q['x'] + q['w'] / 2, q['y'] + q['h'] / 2))
            if C.pad_round(q):
                g = max(0.0, math.hypot(max(abs(q['x'] - p['x']) - p['w'] / 2, 0), max(abs(q['y'] - p['y']) - p['h'] / 2, 0))
                        - min(q['w'], q['h']) / 2)
            if g < 0.5:
                worst.append((g, '%s-%s' % (p['ref'], p['pad']), 'pad %s-%s %s' % (q['ref'], q['pad'], q['net'])))
    worst.sort()
    bad = [w for w in worst if w[0] < 0.0762 - 1e-6]
    print('== newpad (>= 0.0762 to other-net Top copper)')
    for w in worst[:6]:
        print('  %.4f  %-7s %s' % w)
    print('  %s' % ('FAIL %d' % len(bad) if bad else 'PASS (min %.4f)' % worst[0][0]))
    return not bad


def silk(M):
    S = silk_boxes()
    rows = []
    for p in M['pads']:
        if p['ref'] in NEW:
            r = (p['x'] - p['w'] / 2, p['y'] - p['h'] / 2, p['x'] + p['w'] / 2, p['y'] + p['h'] / 2)
            g, what = min((gap(r, s[:4]), s[4]) for s in S)
            rows.append((g, '%s-%s' % (p['ref'], p['pad']), what))
    rows.sort()
    bad = [r for r in rows if r[0] < 0.26]
    print('== silk (new pads >= 0.26 to printing Top silk, trimmed silk.json)')
    for r in rows[:4]:
        print('  %.4f  %-7s %s' % r)
    print('  %s' % ('FAIL %d' % len(bad) if bad else 'PASS (min %.4f)' % rows[0][0]))
    return not bad


def body(M):
    parts = body_check.build(M, json.load(open(body_check.COMPS)))['Top']
    others = [(r, b) for r, v in parts.items() for b in v['body'] if r not in NEW]
    mine = {}
    for ref, (bit, rot, x, y) in design.PARTS.items():
        mine[ref] = (x - 0.33, y - 0.18, x + 0.33, y + 0.18) if rot % 180 == 0 else (x - 0.18, y - 0.33, x + 0.18, y + 0.33)
    rows = []
    for ref, b in mine.items():
        for r, o in others:
            rows.append((gap(b, o), ref, r))
        for r2, b2 in mine.items():
            if r2 > ref:
                rows.append((gap(b, b2), ref, r2))
    rows.sort()
    bad = [r for r in rows if r[0] < 0.26]
    print('== body (0.66 x 0.36 box >= 0.26 to every other Top body, nominal; not over U1 / U3)')
    for r in rows[:6]:
        print('  %.4f  %-5s %s' % r)
    print('  %s' % ('FAIL %d' % len(bad) if bad else 'PASS (min %.4f)' % rows[0][0]))
    return not bad


def track_key(t):
    return (t['net'], t['layer'], frozenset({(round(t['x1'], 3), round(t['y1'], 3)), (round(t['x2'], 3), round(t['y2'], 3))}))


def new_tracks(P):
    """plan tracks that are not a removed track put back unchanged (the router hands surviving seeds back)"""
    old = {track_key(t) for t in P.get('remove', [])}
    return [t for t in P['tracks'] if track_key(t) not in old]


def angles(P):
    bad = []
    for t in new_tracks(P):
        dx, dy = t['x2'] - t['x1'], t['y2'] - t['y1']
        if math.hypot(dx, dy) < 1e-9:
            bad.append(t)
            continue
        a = math.degrees(math.atan2(dy, dx)) % 45
        if min(a, 45 - a) > 0.05:
            bad.append(t)
    print('== angles (plan tracks at 0/45/90)')
    for t in bad[:8]:
        print('  off-angle %s %s (%.4f,%.4f)-(%.4f,%.4f)' % (t['net'], t['layer'], t['x1'], t['y1'], t['x2'], t['y2']))
    print('  %s (%d new tracks)' % ('FAIL %d' % len(bad) if bad else 'PASS', len(new_tracks(P))))
    return not bad


def dangling(M, nets):
    bad = []
    for net in sorted(nets):
        T = [t for t in M['tracks'] if t['net'] == net]
        V = [v for v in M['vias'] if v['net'] == net]
        Pd = [p for p in M['pads'] if p['net'] == net]
        for i, t in enumerate(T):
            for x, y in ((t['x1'], t['y1']), (t['x2'], t['y2'])):
                hit = False
                for j, u in enumerate(T):
                    if j != i and u['layer'] == t['layer'] and C.seg_dist(u['x1'], u['y1'], u['x2'], u['y2'], x, y) <= (u['w'] + t['w']) / 2 * 0.5 + 1e-3:
                        hit = True
                        break
                if not hit:
                    hit = any(t['layer'] in span(v) and math.hypot(v['x'] - x, v['y'] - y) <= v['size'] / 2 + 1e-3 for v in V)
                if not hit:
                    hit = any((t['layer'] in p['layers'] or p['drill']) and C.pad_point(p, x, y) <= 1e-3 for p in Pd)
                if not hit:
                    bad.append('stub end %s %s (%.4f,%.4f)' % (net, t['layer'], x, y))
        # vias: count the layers on which the stack (vias at the same point) touches tracks or pads
        stacks = defaultdict(list)
        for v in V:
            stacks[(round(v['x'], 3), round(v['y'], 3))].append(v)
        for (x, y), vs in stacks.items():
            layers = set()
            for v in vs:
                for l in span(v):
                    if any(t['layer'] == l and C.seg_dist(t['x1'], t['y1'], t['x2'], t['y2'], x, y) <= v['size'] / 2 + t['w'] / 2 for t in T):
                        layers.add(l)
                    if any(l in (p['layers'] or STACK) and C.pad_point(p, x, y) <= v['size'] / 2 for p in Pd):
                        layers.add(l)
            plane = {'GND': 'L2-GND', 'VCC3V3': 'L5-VCC3V3'}.get(net)
            if plane and any(plane in span(v) for v in vs):
                layers.add(plane)
            if len(layers) < 2:
                bad.append('via stack %s (%.4f,%.4f) joins only %s' % (net, x, y, sorted(layers)))
    print('== dangling (stub ends / useless vias) on %d nets' % len(nets))
    for b in bad[:20]:
        print('  ' + b)
    print('  %s' % ('FAIL %d' % len(bad) if bad else 'PASS'))
    return not bad, bad


def net_graph_len(M, net, src, dst):
    """shortest copper path from pad src to pad dst over the net's tracks and vias (a via costs 0 but is counted)"""
    T = [t for t in M['tracks'] if t['net'] == net]
    V = [v for v in M['vias'] if v['net'] == net]
    nodes = []
    adj = defaultdict(list)

    def node(key):
        return key
    pts = {}
    for i, t in enumerate(T):
        a, b = ('t', i, 0), ('t', i, 1)
        pts[a], pts[b] = (t['x1'], t['y1'], t['layer']), (t['x2'], t['y2'], t['layer'])
        L = math.hypot(t['x2'] - t['x1'], t['y2'] - t['y1'])
        adj[a].append((b, L, 0))
        adj[b].append((a, L, 0))
    ends = list(pts.items())
    # endpoints that touch another track's body / end on the same layer: join at the projection
    for (k, (x, y, l)) in ends:
        for j, u in enumerate(T):
            if u['layer'] != l or k[1] == j:
                continue
            d = C.seg_dist(u['x1'], u['y1'], u['x2'], u['y2'], x, y)
            if d <= (u['w'] + T[k[1]]['w']) / 2 * 0.5 + 1e-3:
                a, b = ('t', j, 0), ('t', j, 1)
                adj[k].append((a, math.hypot(u['x1'] - x, u['y1'] - y), 0))
                adj[k].append((b, math.hypot(u['x2'] - x, u['y2'] - y), 0))
                adj[a].append((k, math.hypot(u['x1'] - x, u['y1'] - y), 0))
                adj[b].append((k, math.hypot(u['x2'] - x, u['y2'] - y), 0))
    for vi, v in enumerate(V):
        vk = ('v', round(v['x'], 3), round(v['y'], 3))
        for (k, (x, y, l)) in ends:
            if l in span(v) and math.hypot(x - v['x'], y - v['y']) <= v['size'] / 2 + 1e-3:
                adj[vk].append((k, math.hypot(x - v['x'], y - v['y']), 1))
                adj[k].append((vk, math.hypot(x - v['x'], y - v['y']), 1))
    for name, p in (('S', src), ('D', dst)):
        for (k, (x, y, l)) in ends:
            if (l in p['layers'] or p['drill']) and C.pad_point(p, x, y) <= 1e-3:
                d = math.hypot(x - p['x'], y - p['y'])
                adj[name].append((k, d, 0))
                adj[k].append((name, d, 0))
        for vi, v in enumerate(V):
            vk = ('v', round(v['x'], 3), round(v['y'], 3))
            if C.pad_point(p, v['x'], v['y']) <= 1e-3 and set(p['layers'] or STACK) & set(span(v)):
                d = math.hypot(v['x'] - p['x'], v['y'] - p['y'])
                adj[name].append((vk, d, 1))
                adj[vk].append((name, d, 1))
    # vias at one point: a stack is one node already (same key)
    best = {'S': (0.0, 0)}
    cnt = [0]
    pq = [(0.0, 0, 0, 'S')]
    seen = set()
    while pq:
        d, nv, _, k = heapq.heappop(pq)
        if k in seen:
            continue
        seen.add(k)
        if k == 'D':
            return d, nv
        for k2, w, isv in adj[k]:
            if k2 in seen:
                continue
            add = 1 if (isinstance(k2, tuple) and k2[0] == 'v' and not (isinstance(k, tuple) and k[0] == 'v')) else 0
            nd = d + w
            if k2 not in best or nd < best[k2][0] - 1e-9:
                best[k2] = (nd, nv + add)
                cnt[0] += 1
                heapq.heappush(pq, (nd, nv + add, cnt[0], k2))
    return None, None


def lengths(M):
    print('== lengths per bit (centre to centre along the copper; vias = via STACKS passed)')
    rows = []
    for ref, (bit, rot, x, y) in sorted(design.PARTS.items(), key=lambda kv: kv[1][0]):
        sd, dn = 'SDRAM-D%d' % bit, 'D%d' % bit
        ball = [p for p in M['pads'] if p['ref'] == 'U3' and p['net'] == sd][0]
        u1 = [p for p in M['pads'] if p['ref'] == 'U1' and p['net'] == dn][0]
        p1 = [p for p in M['pads'] if p['ref'] == ref and p['pad'] == '1'][0]
        p2 = [p for p in M['pads'] if p['ref'] == ref and p['pad'] == '2'][0]
        a, av = net_graph_len(M, sd, ball, p1)
        b, bv = net_graph_len(M, dn, u1, p2)
        rows.append((bit, ref, a, av, b, bv))
        print('  D%-2d %s  SDRAM-D%d U3-%s -> %s-1: %s mm, %s via stacks | D%d U1-%s -> %s-2: %s mm, %s via stacks' % (
            bit, ref, bit, ball['pad'], ref, '%.2f' % a if a is not None else 'OPEN', av, bit, u1['pad'], ref,
            '%.2f' % b if b is not None else 'OPEN', bv))
    ok = all(r[2] is not None and r[2] <= 3.0 and r[4] is not None for r in rows)
    json.dump([dict(bit=r[0], ref=r[1], sdram_mm=r[2], sdram_vias=r[3], dn_mm=r[4], dn_vias=r[5]) for r in rows],
              open(os.path.join(HERE, 'lengths.json'), 'w'), indent=1)
    print('  %s (SDRAM-Dn hard limit 3.0 mm; target 2.0)' % ('PASS' if ok else 'FAIL'))
    return ok, rows


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('model')
    ap.add_argument('plan')
    ap.add_argument('--write', default='')
    ap.add_argument('--nets', default='')
    a = ap.parse_args()
    M = json.load(open(a.model))
    P = json.load(open(a.plan))
    Mx, um, umv = apply(M, P)
    print('apply: %d tracks / %d vias removed of %d / %d listed (unmatched %d / %d); +%d tracks +%d vias' % (
        len(M['tracks']) - (len(Mx['tracks']) - len(P['tracks'])), len(M['vias']) - (len(Mx['vias']) - len(P['vias'])),
        len(P.get('remove', [])), len(P.get('remove_vias', [])), len(um), len(umv), len(P['tracks']), len(P['vias'])))
    if a.write:
        json.dump(Mx, open(a.write, 'w'))
    nets = {'D%d' % i for i in range(8)} | {'SDRAM-D%d' % i for i in range(8)} | {t['net'] for t in P['tracks']} | \
        {v['net'] for v in P['vias']} | set(n for n in a.nets.split(',') if n)
    res = [newpad(Mx), silk(Mx), body(Mx), angles(P), dangling(Mx, nets)[0], lengths(Mx)[0]]
    print('GATES %s' % ('PASS' if all(res) and not um and not umv else 'FAIL'))


if __name__ == '__main__':
    main()
