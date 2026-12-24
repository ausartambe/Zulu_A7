"""What base copper is in the way of the Molex socket at (XF, YC).

    python -B conflicts.py [XF] [YC] [--json FILE]       defaults 0.8 12.9; FILE gets {"remove": [...], "remove_vias": [...]} in
                                                         plan.json form: every listed track and whole via stacks

An object is in the way when it comes within 0.09 of a pattern prohibition area on Top, when it is foreign copper within 0.09 of a new
X3 pad, or when it is a through via whose land overlaps a new X3 pad (any net).  The list is what must go or move, not a plan: the nets
it cuts are named, and so is the supply copper that carries nothing on the base and needs no replacement.
"""
import collections
import json
import math
import os
import sys

sys.dont_write_bytecode = True
HERE = os.path.dirname(os.path.abspath(__file__)).replace(chr(92), '/')
for _p in (HERE, HERE + '/lib'):
    if _p not in sys.path:
        sys.path.insert(0, _p)
import pattern as P  # noqa: E402
import geo as G  # noqa: E402
import copper as K  # noqa: E402
import gates_mx as GM  # noqa: E402


def new_pads(B):
    return [{'ref': 'X3', 'pad': n, 'net': P.NETS[n], 'x': (b[0] + b[2]) / 2, 'y': (b[1] + b[3]) / 2, 'w': b[2] - b[0], 'h': b[3] - b[1],
             'shape': 'rect', 'layers': ['Top Layer'], 'drill': 0.0} for n, b in B['pads'].items()]


def find(M, xf, yc):
    """[(kind, object, [reasons])] of the base copper in the way"""
    B = P.board(xf, yc)
    why = collections.OrderedDict()

    def add(k, o, txt):
        why.setdefault(id(o), (k, o, []))[2].append(txt)
    for g, areas, k, o in GM.ko_hits(M, B['ko'])[0]:
        add(k, o, 'area %s%s' % ('+'.join(map(str, areas)), '' if g <= 0 else ' at %.3f' % g))
    for k, o in G.objs(M):
        if 'Top Layer' not in G.layers_of(k, o) or (k == 'p' and o['ref'] == 'X3'):
            continue
        for p in new_pads(B):
            if G.box_box(G.bbox(k, o), G.pbox(p)) > 0.25:
                continue
            g = G.gap(k, o, 'p', p)
            if o['net'] != p['net'] or not p['net']:
                lim = G.R.CLEAR
                if g < lim - 1e-4:
                    add(k, o, 'pad %s at %.3f' % (p['pad'], g))
            elif k == 'v' and o['span'] == G.STACK and g < -1e-6:
                add(k, o, 'through land over its own pad %s' % p['pad'])
    return list(why.values()), B


def removal(M, rows):
    """plan form: the tracks, and every step of the via stacks"""
    sites = {(o['net'], round(o['x'], 3), round(o['y'], 3)) for k, o, _ in rows if k == 'v'}
    return {'remove': [o for k, o, _ in rows if k == 't'],
            'remove_vias': [v for v in M['vias'] if (v['net'], round(v['x'], 3), round(v['y'], 3)) in sites]}


def idle_supply(M, net, limit=0.0005):
    return [t for s, t in K.carried(M, net) if s < limit]


def main():
    av = sys.argv[1:]
    out = av[av.index('--json') + 1] if '--json' in av else None
    nums = [a for i, a in enumerate(av) if a != '--json' and (i == 0 or av[i - 1] != '--json')]
    xf, yc = (float(nums[0]) if nums else 0.8), (float(nums[1]) if len(nums) > 1 else 12.9)
    with open(HERE + '/model_base.json') as f:
        M = json.load(f)
    rows, B = find(M, xf, yc)
    rem = removal(M, rows)
    idle = {n: idle_supply(M, n) for n in GM.SUPPLY}
    dead = {id(t) for v in idle.values() for t in v}
    print('X3 Molex at XF %.3f YC %.3f: housing %s, %d base objects in the way' % (xf, yc, [round(v, 3) for v in B['body']], len(rows)))
    if out:
        with open(out, 'w', newline='\n') as f:
            json.dump(rem, f, indent=0)
    cut = dict(M, tracks=[t for t in M['tracks'] if not any(t is o for o in rem['remove'])],
               vias=[v for v in M['vias'] if not any(v is o for o in rem['remove_vias'])],
               pads=[p for p in M['pads'] if p['ref'] != 'X3'])
    op = G.C.open_count(G.C.islands(cut))
    for net in sorted({o['net'] for _, o, _ in rows}):
        mine = [r for r in rows if r[1]['net'] == net]
        tr = [r for r in mine if r[0] == 't']
        print('\n%s: %d tracks (%.2f mm), %d via steps at %d sites; without them the other pads of the net are %s' % (
            net, len(tr), sum(G.tlen(o) for _, o, _ in tr), sum(1 for v in rem['remove_vias'] if v['net'] == net),
            len({(round(v['x'], 3), round(v['y'], 3)) for v in rem['remove_vias'] if v['net'] == net}),
            'in %d pieces' % (op[net] + 1) if net in op else 'still joined'))
        for k, o, why in sorted(mine, key=lambda r: (r[0], min(r[1].get('y1', 99), r[1].get('y', 99)))):
            print('    %-62s %s%s' % (G.desc(k, o), '; '.join(why), '   [carries nothing on the base]' if id(o) in dead else ''))
        pads = [p for p in M['pads'] if p['net'] == net and p['ref'] != 'X3' and -1 < p['x'] < 24]
        if net not in ('GND', 'VCC3V3'):
            print('    pads x < 24: %s' % ', '.join('%s-%s (%.2f,%.2f) %s' % (p['ref'], p['pad'], p['x'], p['y'], '/'.join(
                'TH' if p['drill'] else l.split()[0] for l in p['layers'][:1])) for p in pads[:14]))
    print('\nSupply copper that carries under 0.05 % of any pad-to-pad current on the base (delete it, do not re-route it):')
    for n, v in idle.items():
        bb = [G.bbox('t', t) for t in v]
        print('    %-7s %d tracks, %.2f mm%s' % (n, len(v), sum(G.tlen(t) for t in v), ', within x %.2f..%.2f y %.2f..%.2f' % (
            min(b[0] for b in bb), max(b[2] for b in bb), min(b[1] for b in bb), max(b[3] for b in bb)) if v else ''))
    tw = collections.Counter(G.tk(t) for t in M['tracks'])
    dup = [o for o in rem['remove'] if tw[G.tk(o)] > 1]
    print('\nAllow list of gate "nets": %s' % ('all nets above are on it' if not [
        n for n in {o['net'] for _, o, _ in rows} if not allowed(n)] else 'NOT on it: %s' % sorted(
            n for n in {o['net'] for _, o, _ in rows} if not allowed(n))))
    print('Tracks above that exist more than once on the base: %d objects (list every copy in "remove")' % len(dup))
    smd = [(round(math.hypot(max(b[0] - v['x'], 0, v['x'] - b[2]), max(b[1] - v['y'], 0, v['y'] - b[3])), 3), n, G.desc('v', v))
           for v in M['vias'] if v['net'] == 'GND' and 'L2-GND' in v['span'] and not any(v is o for o in rem['remove_vias'])
           for n, b in B['pads'].items() if P.NETS[n] == 'GND']
    print('Base GND vias that stay, centre within 1.0 mm of a new ground pad:')
    for r in sorted(r for r in smd if r[0] <= 1.0):
        print('    %.3f  X3-%-2s %s' % r)
    return 0


def allowed(n):
    import harness as H
    return n in H.ALLOW or n.startswith(H.ALLOW_PREFIX)


if __name__ == '__main__':
    sys.exit(main())
