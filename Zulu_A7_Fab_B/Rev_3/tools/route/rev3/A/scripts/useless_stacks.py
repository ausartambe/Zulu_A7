"""useless_stacks.py <model.json> [base_cur.json]: via stacks (coincident vias of one net) whose attached copper
(same-net tracks / pads touching the via land, own-net plane layers) sits on ONE layer only: the stack joins nothing
(a redundant via, e.g. half a stack left behind when its other end was pruned). With base_cur, also lists which are
NEW (not in base_cur)."""
import json
import math
import sys
from collections import defaultdict

sys.path.insert(0, 'C:/Users/tambe/Documents/Electronics/Zulu_A7/Zulu_A7_Fab_B/Rev_3/tools')
import route_conn as C  # noqa: E402
import prune_stubs as PS  # noqa: E402


def useless(M):
    planes = M.get('planes', {})
    st = defaultdict(list)
    for v in M['vias']:
        st[(v['net'], round(v['x'], 4), round(v['y'], 4))].append(v)
    bynl = defaultdict(list)
    for t in M['tracks']:
        bynl[(t['net'], t['layer'])].append(t)
    out = []
    for (net, x, y), vs in st.items():
        ls = set(L for v in vs for L in PS.span(v))
        sz = max(v['size'] for v in vs)
        att = set()
        for L in ls:
            if planes.get(L) == net:
                att.add(L)
            if any(p['net'] == net and (not p['layers'] or L in p['layers']) and C.pad_point(p, x, y) <= sz / 2
                   for p in M['pads']):
                att.add(L)
            if any(PS.seg_d(x, y, t) <= sz / 2 + t['w'] / 2 for t in bynl.get((net, L), [])):
                att.add(L)
        if len(att) < 2:
            out.append((net, x, y, sorted(ls), sorted(att)))
    return out


def main():
    M = json.load(open(sys.argv[1]))
    u = useless(M)
    old = set()
    if len(sys.argv) > 2:
        old = {(a, b, c) for a, b, c, _, _ in useless(json.load(open(sys.argv[2])))}
    for r in u:
        print('NEW ' if (r[0], r[1], r[2]) not in old else 'old ', r)
    print('useless stacks: %d (%d new)' % (len(u), sum(1 for r in u if (r[0], r[1], r[2]) not in old)))


if __name__ == '__main__':
    main()
