"""prep.py -- planner B step 1: the rip on base_moved (as no-PMOD jtag_top/prep.py did), before the transplant.

    python -B prep.py            -> rip.json, after_rip_report.txt

Rips (all measured on place/base_moved.json, JP pads 1.524 on every layer as the gates measure them):
  a. copper of a mover's net that touches the mover's OLD pad on that pad's layers (feeds a pad that left);
  b. other-net copper closer than the clearance (0.09) to a NEW mover pad on its layers;
  c. vias whose hole is < 0.24 from a NEW JP hole (any net: Altium hole-to-hole is net-blind) or whose land
     overlaps a new JP land (other net);
  d. same-net THROUGH vias whose land reaches a new SMD pad (Fab B rule) and the tracks ending on them;
  e. a ripped via takes its stack partners (same net, same point).
"""
import json
import math
import os
import sys

sys.dont_write_bytecode = True
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import blib as B  # noqa: E402

L, J, C = B.L, B.J, B.C


def main():
    Bc = B.load(L.CURRENT)
    Bm = B.load(B.BASE_MOVED)
    old = {(p['ref'], p['pad']): p for p in Bc['pads'] if p['ref'] in L.MOVERS}
    new = {(p['ref'], p['pad']): p for p in Bm['pads'] if p['ref'] in L.MOVERS}
    rm_t, rm_v, why = [], [], {}

    def rt(t, w):
        if not any(t is x for x in rm_t):
            rm_t.append(t)
            why[id(t)] = w

    def rv(v, w):
        if not any(v is x for x in rm_v):
            rm_v.append(v)
            why[id(v)] = w
    for k, p in old.items():
        lay = set(J.pad_layers(p))
        if not p['net']:
            continue
        for t in Bm['tracks']:
            if t['net'] == p['net'] and t['layer'] in lay and J.gap('p', p, 't', t) <= 1e-4:
                rt(t, 'a: fed old %s-%s' % k)
        for v in Bm['vias']:
            if v['net'] == p['net'] and set(v['span']) & lay and C.pad_point(p, v['x'], v['y']) <= 1e-4:
                rv(v, 'a: in old %s-%s' % k)
    for k, p in new.items():
        lay = set(J.pad_layers(p))
        for t in Bm['tracks']:
            if t['net'] != p['net'] and t['layer'] in lay and J.gap('p', p, 't', t) < 0.09 - 1e-4:
                rt(t, 'b: near new %s-%s' % k)
        for v in Bm['vias']:
            if v['net'] != p['net'] and set(v['span']) & lay and J.gap('p', p, 'v', v) < 0.09 - 1e-4:
                rv(v, 'b: near new %s-%s' % k)
            if p['drill'] > 0 and math.hypot(v['x'] - p['x'], v['y'] - p['y']) - v['hole'] / 2 - p['drill'] / 2 < 0.24 - 1e-4:
                rv(v, 'c: hole-hole new %s-%s' % k)
        if not p['drill']:
            for v in Bm['vias']:
                if v['span'] == L.STACK and v['net'] == p['net'] and C.pad_point(p, v['x'], v['y']) < v['size'] / 2 - 1e-6:
                    rv(v, 'd: through via in new %s-%s' % k)
                    for t in Bm['tracks']:
                        if t['net'] == v['net'] and any(abs(t[a] - v['x']) < 1e-3 and abs(t[c] - v['y']) < 1e-3
                                                        for a, c in (('x1', 'y1'), ('x2', 'y2'))):
                            rt(t, 'd: on ripped through via')
    for v in list(rm_v):
        for w in Bm['vias']:
            if w is not v and w['net'] == v['net'] and abs(w['x'] - v['x']) < 1e-4 and abs(w['y'] - v['y']) < 1e-4:
                rv(w, 'e: stack partner')
    P = {'moves': [], 'remove': [B.plan_obj(t) for t in rm_t], 'remove_vias': [B.plan_via(v, True) for v in rm_v],
         'tracks': [], 'vias': []}
    json.dump(P, open(os.path.join(HERE, 'rip.json'), 'w', newline='\n'), indent=1)
    lines = ['rip: %d tracks, %d vias' % (len(rm_t), len(rm_v))]
    for t in rm_t:
        lines.append('  T %-28s %s' % (why[id(t)], J.desc('t', t)))
    for v in rm_v:
        lines.append('  V %-28s %s' % (why[id(v)], J.desc('v', v)))
    open(os.path.join(HERE, 'rip_report.txt'), 'w', newline='\n').write('\n'.join(lines) + '\n')
    print('\n'.join(lines))
    B.quick(Bm, P, 'after rip (before prune)', show=60)


if __name__ == '__main__':
    main()
