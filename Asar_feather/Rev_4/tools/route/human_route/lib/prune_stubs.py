"""Find dead-end copper (Altium 'Net Antennae' + orphan islands) in a router model and prune it to a fixpoint.

    python -B tools/route/human_route/lib/prune_stubs.py <model.json> [out_plan.json]

A track end is live if it lies on another object of the same net and layer (pad, via, another track's body).
A via (coincident vias of one net are merged into one stack) is live if its net's copper (track, pad land, its own plane)
meets the stack on at least two DISTINCT layers, and a stack element is live only if it overlaps the layer range that copper
spans on two or more layers (Asar review 2026-12-23, F02 / F06). Dead tracks / vias are removed and the test repeated until
nothing changes.
With out_plan.json, writes {'remove': tracks, 'remove_vias': vias, 'tracks': [], 'vias': []} for emit_copper.
"""
import json
import math
import sys
import os

sys.dont_write_bytecode = True
# Asar Rev 4 copy (2026-12-23) of Zulu_A7_Fab_B/Rev_7/tools/prune_stubs.py: Asar's tools/ has no prune_stubs.py, so the logic
# lives here and takes route_conn from Asar's own tools/ (three folders up), unchanged otherwise.
_TOOLS = os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))
sys.path.insert(0, _TOOLS)
import route_conn as C  # noqa: E402
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
try:                                # geo wraps route_conn.pad_point / pad_seg: X1 MH1 / MH2 are obround lands (review F11).  It reads
    import geo  # noqa: E402,F401   # lib/asar_facts.json, which lib/facts.py writes after importing this module: tolerate its absence
except (OSError, KeyError, ValueError):
    pass

STACK = ['Top Layer', 'L2-GND', 'L3-SIG', 'L4-SIG', 'L5-VCC3V3', 'Bottom Layer']
EPS = 1e-4


def span(v):
    """the whole stack between the via's end layers, as Altium draws it (2026-12-23 review F01; same as geo.span)"""
    s = v['span'] if 'span' in v else (v['from'], v['to'])
    a, b = sorted((STACK.index(s[0]), STACK.index(s[-1])))
    return STACK[a:b + 1]


def seg_d(px, py, t):
    x1, y1, x2, y2 = t['x1'], t['y1'], t['x2'], t['y2']
    dx, dy = x2 - x1, y2 - y1
    L2 = dx * dx + dy * dy
    k = 0 if L2 == 0 else max(0, min(1, ((px - x1) * dx + (py - y1) * dy) / L2))
    return math.hypot(px - x1 - k * dx, py - y1 - k * dy)


JOIN = 0.01     # endpoints closer than this are one junction (router jogs are 0.025 mm; old hand copper is off by 0.005)


def joins(x, y, o, t):
    """Is the end (x, y) of track t joined to track o?  Either o has an endpoint there, or (x, y) lands on o's
    interior (a T-junction).  Merely lying within half a width of o's END is not a join: a 0.025 mm jog segment
    would otherwise make every free end look connected, while Altium flags such a pair as a Net Antenna."""
    if any(math.hypot(x - a, y - b) <= JOIN for a, b in ((o['x1'], o['y1']), (o['x2'], o['y2']))):
        return True
    if seg_d(x, y, o) > o['w'] / 2 + EPS:
        return False
    dx, dy = o['x2'] - o['x1'], o['y2'] - o['y1']
    L = math.hypot(dx, dy)
    if L == 0:
        return False
    k = ((x - o['x1']) * dx + (y - o['y1']) * dy) / L
    return JOIN < k < L - JOIN


def analyse(M):
    """Asar port: every test below compares objects of ONE net only (pads, stacks, track joins and trims), so the fixpoint is run
    net by net; the result is the same set as one board-wide loop, in a fraction of the time (a cascade of 50 router jogs no longer
    re-tests the whole board 50 times)"""
    by = {}
    for k in ('pads', 'tracks', 'vias'):
        for o in M[k]:
            by.setdefault(o['net'], {'pads': [], 'tracks': [], 'vias': []})[k].append(o)
    dt, dv, nt, nv = [], [], [], []
    for net, g in by.items():
        if not g['tracks'] and not g['vias']:
            continue
        a, b, c, d = _analyse_net(dict(g, planes=M.get('planes', {})))
        dt += a
        dv += b
        nt += c
        nv += d
    return dt, dv, nt, nv


def _analyse_net(M):
    planes = M.get('planes', {})
    pads = [p for p in M['pads']]
    pad_net = {}
    for p in pads:
        pad_net.setdefault(p['net'], []).append(p)
    tracks = list(M['tracks'])
    vias = list(M['vias'])
    dead_t, dead_v = [], []
    while True:
        stacks = {}
        for v in vias:
            stacks.setdefault((v['net'], round(v['x'], 4), round(v['y'], 4)), []).append(v)
        stk = [(k, vs, set(L for v in vs for L in span(v)), max(v['size'] for v in vs)) for k, vs in stacks.items()]
        by_net_layer = {}
        for t in tracks:
            by_net_layer.setdefault((t['net'], t['layer']), []).append(t)
        stk_net = {}                                   # Asar port: the same tests, indexed by net (pads and stacks of other
        for e in stk:                                  # nets never matched), 2 min -> seconds on the 4744-track board
            stk_net.setdefault(e[0][0], []).append(e)

        def on_pad(net, L, x, y, r=0.0):
            """a point (track end, r = 0) or a via land (r = its radius) touches a pad of the net on layer L.  2026-12-23 review F02:
            a via used to need its CENTRE inside the pad, so a stack whose land only overlaps a pad looked dead in the base count"""
            return any(p['net'] == net and (not p['layers'] or L in p['layers']) and C.pad_point(p, x, y) <= r + EPS
                       for p in pad_net.get(net, ()))

        def on_via(net, L, x, y):
            return any(k[0] == net and L in ls and math.hypot(k[1] - x, k[2] - y) <= sz / 2 + EPS for k, vs, ls, sz in stk_net.get(net, ()))

        nt = []
        for t in tracks:
            free = []
            for i, (x, y) in enumerate(((t['x1'], t['y1']), (t['x2'], t['y2']))):
                live = on_pad(t['net'], t['layer'], x, y) or on_via(t['net'], t['layer'], x, y) or any(
                    o is not t and joins(x, y, o, t) for o in by_net_layer[(t['net'], t['layer'])])
                if not live:
                    free.append(i)
            if not free:
                nt.append(t)
                continue
            dead_t.append(t)
            if len(free) == 2:
                continue
            # one free end: trim back to the farthest junction on the body (other track ends, vias)
            fx, fy = (t['x2'], t['y2']) if free[0] == 0 else (t['x1'], t['y1'])      # live end
            ex, ey = (t['x1'], t['y1']) if free[0] == 0 else (t['x2'], t['y2'])      # free end
            dx, dy = ex - fx, ey - fy
            L2 = dx * dx + dy * dy
            best = 0.0
            cand = [(a, b) for o in by_net_layer[(t['net'], t['layer'])] if o is not t
                    for a, b in ((o['x1'], o['y1']), (o['x2'], o['y2'])) if seg_d(a, b, t) <= EPS]
            cand += [(k[1], k[2]) for k, vs, ls, sz in stk if k[0] == t['net'] and t['layer'] in ls and seg_d(k[1], k[2], t) <= EPS]
            for a, b in cand:
                k = ((a - fx) * dx + (b - fy) * dy) / L2
                if 0 < k < 1 and k > best:
                    best = k
            if best > 0:
                nt.append(dict(t, x1=round(fx, 4), y1=round(fy, 4), x2=round(fx + best * dx, 4), y2=round(fy + best * dy, 4),
                               trimmed=True))
        nv = []
        for k, vs, ls, sz in stk:
            net, x, y = k
            # 2026-12-23 review F06: a via is live only if its net's copper (track, pad land, own pour) meets it on at least two
            # DISTINCT layers; counting touches let a laser at a Top bend, joined by two Top tracks, pass as connected.  The stack is
            # split into chains of elements that share a layer; in a chain whose copper meets at most one layer every element is
            # dead, and an element is dead when it lies outside the layer range that copper spans (it overlaps that range on at most
            # one layer: lib/facts.py's idle test, the one that proved the base's two DEAD_VIAS)
            hit = set()
            for L in ls:
                if planes.get(L) == net or on_pad(net, L, x, y, sz / 2) or any(
                        seg_d(x, y, o) <= sz / 2 + o['w'] / 2 + EPS for o in by_net_layer.get((net, L), [])):
                    hit.add(L)
            chains, left = [], list(vs)
            while left:
                ch = [left.pop(0)]
                lay = set(span(ch[0]))
                grow = True
                while grow:
                    grow = False
                    for e in list(left):
                        if set(span(e)) & lay:
                            ch.append(e)
                            lay |= set(span(e))
                            left.remove(e)
                            grow = True
                chains.append((ch, lay))
            for ch, lay in chains:
                h = sorted(STACK.index(L) for L in hit & lay)
                for e in ch:
                    inside = [L for L in span(e) if h and h[0] <= STACK.index(L) <= h[-1]]
                    (nv if len(h) >= 2 and len(inside) >= 2 else dead_v).append(e)
        if len(nt) == len(tracks) and len(nv) == len(vias):
            return dead_t, dead_v, nt, nv
        tracks, vias = nt, nv


def main():
    M = json.load(open(sys.argv[1]))
    dt, dv, nt, nv = analyse(M)
    orig = {id(t) for t in M['tracks']}
    added = [t for t in nt if t.get('trimmed')]
    dt = [t for t in dt if id(t) in orig]          # trimmed replacements that later died never reached the board
    for t in added:
        print('trim  %-10s %-10s now (%.3f,%.3f)-(%.3f,%.3f)' % (t['net'], t['layer'], t['x1'], t['y1'], t['x2'], t['y2']))
    for t in dt:
        print('track %-10s %-10s (%.3f,%.3f)-(%.3f,%.3f) w%.4f' % (t['net'], t['layer'], t['x1'], t['y1'], t['x2'], t['y2'], t['w']))
    for v in dv:
        sp = span(v)
        print('via   %-10s (%.3f,%.3f) %s>%s' % (v['net'], v['x'], v['y'], sp[0], sp[-1]))
    M2 = dict(M, tracks=nt, vias=nv)
    oc = C.open_count(C.islands(M2))
    print('%d tracks, %d vias dead; open after prune: %d %s' % (len(dt), len(dv), sum(oc.values()), oc))
    if len(sys.argv) > 2:
        json.dump({'remove': dt, 'remove_vias': dv, 'tracks': [{k: v for k, v in t.items() if k != 'trimmed'} for t in added], 'vias': []}, open(sys.argv[2], 'w'), indent=1)


if __name__ == '__main__':
    main()
