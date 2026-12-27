"""Asar Rev 5 four-layer study (2026-12-26): can the Rev 4 placement be routed on four layers?

    python run4l.py MODEL [router.py options]      MODEL = CTRL6 | A4 | B4 | C4

Method (the same as the Zulu A7 study of 2026-10-07, on this board): start from the released Rev 4 copper
(board 4a2e0821, rev4_model.json from Rev_4/tools/route_model.py), strip every net that uses an inner signal
layer (122 nets) and every GND / VCC3V3 via, keep the 50 nets routed on Top/Bottom only, and give the stripped
board to Rev 4's own router (Rev_4/tools/router.py: A*, 0.025 mm grid, rip-up, the board's clearance and widths,
hole-to-hole 0.24) in one global pass. The pass runs on:

  CTRL6  the real six-layer stack (control: what one pass of this router closes where we know a full route exists)
  A4     Top / L2 GND / L3 VCC3V3 / Bottom, 1+2+1 HDI: lasers Top>L2 and Bottom>L3, buried L2>L3,
         stacked laser-buried-laser Top>Bottom (via-in-pad allowed), through 0.20/0.35. Two signal layers.
  C4     Top / L2 GND / L3 SIG / Bottom, the same vias: three signal layers, one plane; VCC3V3 is routed as a net.
  B4     Top / L2 SIG / L3 GND / Bottom (AMD UG1099's CPG236 example: L2 reached by one Top>L2 laser), the same
         via family; three signal layers, one plane; VCC3V3 routed.

Every 4-layer assumption is in the 4-layer's favour: lasers and the buried via keep Rev 4's sizes (0.30/0.15 and
0.25/0.10 lasers, buried 0.27/0.15, which needs a core of about 1.0 mm or less, so a board of about 1.2 mm),
VCC1V0 / VU / VBATT / USB5V0 stay at their outer-layer widths (0.15-0.2 mm, where Rev 4 uses 0.5-1.1 mm inner
copper), and no copper is reserved for a VCC1V0 or VCC1V8 plane island.
"""
import json
import os
import sys
from collections import defaultdict

HERE = os.path.dirname(os.path.abspath(__file__))
R4 = os.path.join(os.path.dirname(os.path.dirname(HERE)), 'Rev_4', 'tools')
sys.path.insert(0, R4)
import router  # noqa: E402
import route_conn as C  # noqa: E402

S6 = ['Top Layer', 'L2-GND', 'L3-SIG', 'L4-SIG', 'L5-VCC3V3', 'Bottom Layer']
INNER6 = {'L2-GND', 'L3-SIG', 'L4-SIG', 'L5-VCC3V3'}
LAS, LASS = (0.30, 0.15), (0.25, 0.10)          # Rev 4's laser families
BUR = (0.27, 0.15)                               # Rev 4's buried via


def strip(M):
    """the stripped start: (model, stripped nets)"""
    used = defaultdict(set)
    for t in M['tracks']:
        used[t['net']].add(t['layer'])
    for v in M['vias']:
        used[v['net']].update(v['span'])
    gone = {n for n, s in used.items() if s & {'L3-SIG', 'L4-SIG'} or
            {t['layer'] for t in M['tracks'] if t['net'] == n} & INNER6} - {'GND', 'VCC3V3'}
    out = dict(M)
    out['tracks'] = [t for t in M['tracks'] if t['net'] not in gone and t['layer'] not in INNER6]
    out['vias'] = [v for v in M['vias'] if v['net'] not in gone and v['net'] not in ('GND', 'VCC3V3')]
    return out, gone


def to4(M, stack, planes):
    """rename the stripped six-layer model onto a four-layer stack"""
    out = dict(M, planes=planes)
    pads = []
    for p in M['pads']:
        q = dict(p)
        if len(p['layers']) > 2:
            q['layers'] = list(stack)
        pads.append(q)
    out['pads'] = pads
    assert not out['vias'], 'the kept nets have no vias'
    assert all(t['layer'] in ('Top Layer', 'Bottom Layer') for t in out['tracks'])
    return out


def vias4(stack, route):
    T, L2, L3, B = stack
    V = {
        'through': ([(T, B, 0.35, 0.20)], list(stack), tuple(route)),
        'uvia_top': ([(T, L2) + LAS], [T, L2], (T,) if L2 not in route else (T, L2)),
        'uvia_bot': ([(L3, B) + LAS], [L3, B], (B,) if L3 not in route else (L3, B)),
        'stack_tb': ([(T, L2) + LAS, (L2, L3) + BUR, (L3, B) + LAS], list(stack), tuple(route)),
        'tie_l3_top': ([(T, L2) + LAS, (L2, L3) + BUR], [T, L2, L3], (T,)),        # Top pad to an L3 plane
        'tie_l2_bot': ([(L2, L3) + BUR, (L3, B) + LAS], [L2, L3, B], (B,)),        # Bottom pad to the L2 plane
    }
    if L3 in route:
        V['stack_t3'] = ([(T, L2) + LAS, (L2, L3) + BUR], [T, L2, L3], (T, L3))
        V['tie_l2_l3'] = ([(L2, L3) + BUR], [L2, L3], (L3,))                       # an L3 track to the L2 plane
    if L2 in route:                                                                  # B4: L2 signal, L3 GND
        V['stack_2b'] = ([(L2, L3) + BUR, (L3, B) + LAS], [L2, L3, B], (L2, B))
        V['tie_l3_l2'] = ([(L2, L3) + BUR], [L2, L3], (L2,))                       # an L2 track to the L3 plane
    cost = {'through': 1.5, 'uvia_top': 0.5, 'uvia_bot': 0.8, 'stack_tb': 1.2, 'tie_l3_top': 1.0, 'tie_l2_bot': 1.0,
            'stack_t3': 0.8, 'tie_l2_l3': 0.8, 'stack_2b': 0.8, 'tie_l3_l2': 0.8}
    lasers = {(T, L2), (L3, B)}
    for k, (objs, occ, joins) in list(V.items()):           # the small laser family, as router.py --laser-small
        if any((o[0], o[1]) in lasers for o in objs):
            V[k + '_s'] = ([(fr, to) + (LASS if (fr, to) in lasers else (sz, hl)) for fr, to, sz, hl in objs], occ, joins)
            cost[k + '_s'] = cost[k] + 0.3
    return V, {k: cost[k] for k in V}


def setup(model):
    if model == 'CTRL6':
        router.add_small_lasers(*LASS)
        return S6, {'L2-GND': 'GND', 'L5-VCC3V3': 'VCC3V3'}
    if model == 'A4':
        stack = ['Top Layer', 'L2-GND', 'L3-PWR', 'Bottom Layer']
        route = ['Top Layer', 'Bottom Layer']
        planes = {'L2-GND': 'GND', 'L3-PWR': 'VCC3V3'}
        pv = {'GND': {'Top Layer': ('uvia_top', 'through'), 'Bottom Layer': ('tie_l2_bot', 'through')},
              'VCC3V3': {'Bottom Layer': ('uvia_bot', 'through'), 'Top Layer': ('tie_l3_top', 'through')}}
    elif model == 'C4':
        stack = ['Top Layer', 'L2-GND', 'L3-SIG', 'Bottom Layer']
        route = ['Top Layer', 'L3-SIG', 'Bottom Layer']
        planes = {'L2-GND': 'GND'}
        pv = {'GND': {'Top Layer': ('uvia_top', 'through'), 'Bottom Layer': ('tie_l2_bot', 'through'),
                      'L3-SIG': ('tie_l2_l3',)}}
    elif model == 'B4':                     # AMD's UG1099 CPG236 example: Top + an L2 signal layer by one laser
        stack = ['Top Layer', 'L2-SIG', 'L3-GND', 'Bottom Layer']
        route = ['Top Layer', 'L2-SIG', 'Bottom Layer']
        planes = {'L3-GND': 'GND'}
        pv = {'GND': {'Top Layer': ('tie_l3_top', 'through'), 'Bottom Layer': ('uvia_bot', 'through'),
                      'L2-SIG': ('tie_l3_l2',)}}
    else:
        raise SystemExit('model: CTRL6 | A4 | B4 | C4')
    V, cost = vias4(stack, route)
    for net in pv:
        for l in pv[net]:
            pv[net][l] = pv[net][l] + tuple(k + '_s' for k in pv[net][l] if k + '_s' in V)
    router.STACK = stack
    router.ROUTE = route
    inner = tuple(l for l in route if l not in ('Top Layer', 'Bottom Layer'))
    router.INNER = ()                       # route() keeps VCC3V3/VU/USB5V0/VBATT off INNER: not here
    w6, c6 = router.width, router.clearance

    def width(net, layer):                  # inner signal layer of C4 uses Rev 4's inner widths, but VCC3V3 0.30
        if layer in inner:
            if net == 'VCC3V3':
                return 0.30
            router.INNER = ('L3-SIG',)
            try:
                return w6(net, 'L3-SIG')
            finally:
                router.INNER = ()
        return w6(net, layer)

    def clearance(net, layer):
        if layer in inner:
            router.INNER = ('L3-SIG',)
            try:
                return c6(net, 'L3-SIG')
            finally:
                router.INNER = ()
        return c6(net, layer)
    router.width, router.clearance = width, clearance
    router.VIAS.clear()
    router.VIAS.update(V)
    router.VIA_COST.clear()
    router.VIA_COST.update(cost)
    router.PLANE_VIAS.clear()
    router.PLANE_VIAS.update(pv)
    return stack, planes


def main():
    model = sys.argv[1]
    args = sys.argv[2:]
    base, tag = os.path.join(HERE, 'rev4_model.json'), model      # --base FILE --tag NAME: re-placement trial
    for flag in ('--base', '--tag'):
        if flag in args:
            i = args.index(flag)
            if flag == '--base':
                base = os.path.abspath(args[i + 1])
            else:
                tag = args[i + 1]
            del args[i:i + 2]
    sys.argv[2:] = args
    if base != os.path.join(HERE, 'rev4_model.json') and tag == model:
        raise SystemExit('--base needs --tag (else start_/plan_<model>.json of the baseline are overwritten)')
    if not os.path.exists(base):
        base = os.path.join(HERE, os.path.relpath(base))
    import hashlib
    print('base model %s md5 %s' % (os.path.relpath(base, HERE), hashlib.md5(open(base, 'rb').read()).hexdigest()[:8]), flush=True)
    M = json.load(open(base))
    M['planes'] = {'L2-GND': 'GND', 'L5-VCC3V3': 'VCC3V3'}
    stack, planes = setup(model)
    Ms, gone = strip(M)
    Mm = Ms if model == 'CTRL6' else to4(Ms, stack, planes)
    Mm['planes'] = planes
    os.makedirs(os.path.join(HERE, 'runs'), exist_ok=True)
    mp = os.path.join(HERE, 'runs', 'start_%s.json' % tag)
    json.dump(Mm, open(mp, 'w'))
    oc = C.open_count(C.islands(Mm))
    print('%s: base %s; stack %s, planes %s; stripped %d nets; open connections at start %d' %
          (tag, os.path.basename(base), stack, planes, len(gone), sum(oc.values())), flush=True)
    sys.argv = ['router.py', '--model', mp, '--out', os.path.join(HERE, 'runs', 'plan_%s.json' % tag)] + sys.argv[2:]
    router.main()


if __name__ == '__main__':
    main()
