"""build.py -- planner B: rip + transplant/hand copper for the row area (everything but the JTAG branches).

    python -B build.py            -> stage1_plan.json (twin format, on place/base_moved.json), stage1_router_model.json

The JTAG header branches are routed afterwards (route_jtag.py) on stage1_router_model.json; compose.py joins both and
prunes the dead copper.  Coordinates mm, board frame.  Every removal is looked up on the board model, so it matches a
board object exactly (net / layer / width / ends / span).

Transplanted from no-PMOD Rev 4 (fe2af4f7; same pads at the same sites; np/np_model.json route_model extract):
  VU       C149-2 / U7-1 feed (7.30,18.775)-(8.65,17.425)-(8.65,13.675) w0.20 (replaces the loop over U7-2)
  SD-DAT0  R34-1 pull-up: Bottom (11.05,16.00)-(12.175,16.00)-(13.175,17.00) from the existing stack (11.05,16.00)
  SD-DAT1  L4 (13.65,19.375)-(14.95,20.675)-(14.95,20.80) onto the kept L4 run east (no-PMOD's L4-L5 stub via omitted)
  VCC1V0   X2-20 feed down between JP3-2 / JP3-3 (no-PMOD x 12.375 path, here centred at x 12.69 and kept on Bottom)
Hand copper (Fab B rules: no through via on an SMD pad, G2 ring, lasers in pad centres):
  VCC3V3   L5-Bot lasers in the C11-2 / C12-2 / R35-2 pad centres; C13-2 by a 0.30 track to a laser south of the
           L5 G2 ring; R34-5..8 joined by a 0.20 spine + one laser
  GND      C11-1 -> the kept C149-1 through via (5.10,20.30) between JP4-2 / JP4-3; C12-1 -> a through via at
           (7.62,21.38) (the released VCC3V3 via's site); C13-1 -> a through via at (0.65,18.85) (0.675 from G2)
  SD-CMD   R35-1 -> the kept through via (10.10,20.55) between JP3-1 / JP3-2
  SD-DAT2  R34-3 -> the kept stack (13.85,16.30) on Bottom between the R34 pad columns (x 14.42)
  SD-DAT3  the kept stack (13.25,19.45) slid to (13.25,19.50), fully inside the moved R34-4 pad
  TDI      the chain U2-17 -> old JP4-1 -> R90 / R4 keeps its copper; a through via at the old JP4-1 centre
           (61.76,3.72) joins its Top and L4 tracks (the TH pad did)
  TDO      the two L3 tracks that met in old JP4-2 are kept (they join each other at (64.30,3.72))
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


def rip(Bm, Bc, keep_jp_feed=True):
    """prep.py's rules; JP3 / JP4 old-pad tracks are left to prune (TDO / TDI chains run through the old pads)"""
    old = {(p['ref'], p['pad']): p for p in Bc['pads'] if p['ref'] in L.MOVERS}
    new = {(p['ref'], p['pad']): p for p in Bm['pads'] if p['ref'] in L.MOVERS}
    rm_t, rm_v = [], []

    def rt(t):
        if not any(t is x for x in rm_t):
            rm_t.append(t)

    def rv(v):
        if not any(v is x for x in rm_v):
            rm_v.append(v)
    for k, p in old.items():
        if not p['net'] or (keep_jp_feed and k[0] in L.TH_MOVERS):
            continue
        lay = set(J.pad_layers(p))
        for t in Bm['tracks']:
            if t['net'] == p['net'] and t['layer'] in lay and J.gap('p', p, 't', t) <= 1e-4:
                rt(t)
        for v in Bm['vias']:
            if v['net'] == p['net'] and set(v['span']) & lay and C.pad_point(p, v['x'], v['y']) <= 1e-4:
                rv(v)
    for k, p in new.items():
        lay = set(J.pad_layers(p))
        for t in Bm['tracks']:
            if t['net'] != p['net'] and t['layer'] in lay and J.gap('p', p, 't', t) < 0.09 - 1e-4:
                rt(t)
        for v in Bm['vias']:
            if v['net'] != p['net'] and set(v['span']) & lay and J.gap('p', p, 'v', v) < 0.09 - 1e-4:
                rv(v)
            if p['drill'] > 0 and math.hypot(v['x'] - p['x'], v['y'] - p['y']) - v['hole'] / 2 - p['drill'] / 2 < 0.24 - 1e-4:
                rv(v)
        if not p['drill']:
            for v in Bm['vias']:
                if v['span'] == L.STACK and v['net'] == p['net'] and C.pad_point(p, v['x'], v['y']) < v['size'] / 2 - 1e-6:
                    rv(v)
                    for t in Bm['tracks']:
                        if t['net'] == v['net'] and any(abs(t[a] - v['x']) < 1e-3 and abs(t[c] - v['y']) < 1e-3
                                                        for a, c in (('x1', 'y1'), ('x2', 'y2'))):
                            rt(t)
    for v in list(rm_v):
        for w in Bm['vias']:
            if w is not v and w['net'] == v['net'] and abs(w['x'] - v['x']) < 1e-4 and abs(w['y'] - v['y']) < 1e-4:
                rv(w)
    return rm_t, rm_v


class Plan:
    def __init__(self, Bm):
        self.Bm = Bm
        self.rm_t, self.rm_v, self.add_t, self.add_v = [], [], [], []

    def find_t(self, net, layer, x1, y1, x2, y2, tol=0.002):
        hits = [t for t in self.Bm['tracks'] if t['net'] == net and t['layer'] == layer and (
            (abs(t['x1'] - x1) < tol and abs(t['y1'] - y1) < tol and abs(t['x2'] - x2) < tol and abs(t['y2'] - y2) < tol) or
            (abs(t['x1'] - x2) < tol and abs(t['y1'] - y2) < tol and abs(t['x2'] - x1) < tol and abs(t['y2'] - y1) < tol))]
        assert len(hits) == 1, ('track', net, layer, x1, y1, x2, y2, len(hits))
        return hits[0]

    def find_v(self, net, x, y, frm=None, to=None, tol=0.002):
        hits = [v for v in self.Bm['vias'] if v['net'] == net and abs(v['x'] - x) < tol and abs(v['y'] - y) < tol and
                (frm is None or v['span'][0] == frm) and (to is None or v['span'][-1] == to)]
        assert hits, ('via', net, x, y, frm, to)
        return hits

    def rmt(self, *a):
        t = self.find_t(*a)
        if not any(t is x for x in self.rm_t):
            self.rm_t.append(t)

    def rmv(self, net, x, y, frm=None, to=None):
        for v in self.find_v(net, x, y, frm, to):
            if not any(v is x for x in self.rm_v):
                self.rm_v.append(v)

    def t(self, net, layer, w, *pts):
        for (x1, y1), (x2, y2) in zip(pts[:-1], pts[1:]):
            self.add_t.append({'net': net, 'layer': layer, 'w': w, 'x1': round(x1, 4), 'y1': round(y1, 4),
                               'x2': round(x2, 4), 'y2': round(y2, 4)})

    def v(self, net, x, y, kind):
        spec = {'through': [('Top Layer', 'Bottom Layer', 0.35, 0.20)],
                'l5b': [('L5-VCC3V3', 'Bottom Layer', 0.30, 0.15)],
                'stack_bot': [('L4-SIG', 'L5-VCC3V3', 0.30, 0.15), ('L5-VCC3V3', 'Bottom Layer', 0.30, 0.15)],
                'stack_top': [('Top Layer', 'L2-GND', 0.30, 0.15), ('L2-GND', 'L3-SIG', 0.30, 0.15)],
                'buried': [('L3-SIG', 'L4-SIG', 0.27, 0.15)]}[kind]
        for f, t_, s, h in spec:
            self.add_v.append({'net': net, 'x': round(x, 4), 'y': round(y, 4), 'size': s, 'hole': h, 'from': f, 'to': t_})

    def plan(self):
        return {'moves': [], 'remove': [B.plan_obj(t) for t in self.rm_t], 'remove_vias': [B.plan_via(v, True) for v in self.rm_v],
                'tracks': list(self.add_t), 'vias': list(self.add_v)}


def build(Bm, Bc, NP):
    P = Plan(Bm)
    rt, rv = rip(Bm, Bc)
    P.rm_t += rt
    P.rm_v += rv
    np_t = {B.tk(t) for t in NP['tracks']}

    def transplant(net, layer, w, *pts):
        """no-PMOD copper, added only if every segment is on the no-PMOD board exactly"""
        for (x1, y1), (x2, y2) in zip(pts[:-1], pts[1:]):
            k = B.tk({'net': net, 'layer': layer, 'w': w, 'x1': x1, 'y1': y1, 'x2': x2, 'y2': y2})
            assert k in np_t, ('not on no-PMOD', k)
        P.t(net, layer, w, *pts)

    # ---- VU: C149-2 / U7-1 feed (no-PMOD), the loop over U7-2 is ripped (rule b)
    transplant('VU', 'Bottom Layer', 0.2, (7.3, 18.775), (8.65, 17.425), (8.65, 13.675))

    # ---- SD-DAT0: R34-1 pull-up from the kept L3-L4-L5-Bot stack (11.05, 16.00) (no-PMOD)
    transplant('SD-DAT0', 'Bottom Layer', 0.0762, (11.05, 16.0), (12.175, 16.0), (13.175, 17.0))

    # ---- SD-DAT1: X3-8 side keeps Top -> (7.25,18.15) through -> L4 y 18.15; R34-2 gets a laser stack in its centre;
    #      the no-PMOD L4 dog-leg joins the kept L4 run east at (14.95, 20.80)
    P.rmt('SD-DAT1', 'L4-SIG', 11.45, 18.15, 11.45, 19.1)
    P.rmv('SD-DAT1', 11.45, 19.1)
    P.rmv('SD-DAT1', 14.95, 20.8)
    r2 = (13.5201, 17.9901)
    P.t('SD-DAT1', 'L4-SIG', 0.0762, (11.45, 18.15), (13.36, 18.15), r2)
    P.v('SD-DAT1', r2[0], r2[1], 'stack_bot')
    P.t('SD-DAT1', 'L4-SIG', 0.0762, r2, (13.65, 18.12), (13.65, 19.375))
    transplant('SD-DAT1', 'L4-SIG', 0.0762, (13.65, 19.375), (14.95, 20.675), (14.95, 20.8))

    # ---- SD-DAT2: R34-3 from the kept full stack (13.85, 16.30), Bottom, between the R34 pad columns
    r3 = (13.5201, 18.7899)
    P.t('SD-DAT2', 'Bottom Layer', 0.0762, (13.85, 16.3), (14.42, 16.87), (14.42, 18.55), (14.18, 18.79), (13.9, r3[1]))

    # ---- SD-DAT3: slide the kept L3-L4 / L4-L5 / L5-Bot stack 0.05 north so it sits inside R34-4
    P.rmv('SD-DAT3', 13.25, 19.45)
    P.rmt('SD-DAT3', 'L3-SIG', 13.25, 16.3, 13.25, 19.45)
    P.t('SD-DAT3', 'L3-SIG', 0.0762, (13.25, 16.3), (13.25, 19.5))
    P.v('SD-DAT3', 13.25, 19.5, 'buried')
    P.v('SD-DAT3', 13.25, 19.5, 'stack_bot')

    # ---- SD-CMD: R35-1 to the kept through via (10.10, 20.55)
    P.t('SD-CMD', 'Bottom Layer', 0.0762, (9.45, 22.05), (9.75, 22.05), (9.9, 21.9), (9.9, 20.75), (10.1, 20.55))
    P.rmv('VCC3V3', 9.92, 21.38)                                      # old R35-2 feed via, dead once R35-2 has its laser

    # ---- VCC1V0: X2-20 feed, Bottom, between JP3-2 / JP3-3, to U7-4
    t0 = P.find_t('VCC1V0', 'Bottom Layer', 1.27, 23.05, 14.525, 23.05)
    P.rm_t.append(t0)
    P.t('VCC1V0', 'Bottom Layer', t0['w'], (1.27, 23.05), (12.69, 23.05))
    # the old feed's junction (14.30, 16.10) also carries the 0.15 VCC1V0 branch east: end the 0.40 tail on that branch
    P.rmt('VCC1V0', 'Bottom Layer', 14.275, 16.05, 14.3, 16.1)
    P.rmt('VCC1V0', 'Bottom Layer', 14.3, 16.1, 14.3, 16.125)
    P.rmt('VCC1V0', 'Bottom Layer', 14.3, 16.125, 14.325, 16.15)
    P.t('VCC1V0', 'Bottom Layer', 0.4, (14.275, 16.05), (14.3, 16.075))
    P.t('VCC1V0', 'Bottom Layer', 0.4, (12.69, 23.05), (12.69, 20.1), (10.6, 18.01), (10.6, 17.2), (10.0, 17.2))

    # ---- VCC3V3: lasers in pad centres; R34-5..8 spine + one laser
    for x, y in ((5.9499, 22.34), (8.2498, 22.34), (10.5498, 22.34)):
        P.v('VCC3V3', x, y, 'l5b')
    # C13-2 sits inside the L5 G2 ring keep-out (router KO): its laser goes 0.36 south of the ring
    P.t('VCC3V3', 'Bottom Layer', 0.3, (2.9999, 19.59), (2.9999, 17.65))
    P.v('VCC3V3', 2.9999, 17.65, 'l5b')
    P.t('VCC3V3', 'Bottom Layer', 0.2, (15.3199, 17.1899), (15.3199, 19.59))
    P.v('VCC3V3', 15.3199, 17.9901, 'l5b')

    # ---- GND
    P.t('GND', 'Bottom Layer', 0.3, (4.95, 22.0), (5.1, 21.7), (5.1, 20.3))             # C11-1 -> via (5.10, 20.30)
    P.rmv('VCC3V3', 7.62, 21.38)
    P.v('GND', 7.62, 21.38, 'through')                                                # C12-1
    P.t('GND', 'Bottom Layer', 0.3, (7.2, 21.95), (7.62, 21.38))
    P.v('GND', 0.6, 18.6, 'through')                                                  # C13-1 (land 0.34 from the pad)
    P.t('GND', 'Bottom Layer', 0.3, (0.9, 19.2), (0.6, 18.6))
    P.rmv('GND', 1.75, 22.25)                                         # old C13-1 via, dead

    # ---- TDI chain through the old JP4-1 centre
    P.v('TDI', 61.76, 3.72, 'through')
    return P


def prune(Bm, plan, log=None):
    """compose_plan's prune loop: dead plan items dropped, dead board items removed, trimmed tracks re-added shorter"""
    PS, CP = B.PS, B.CP
    for it in range(10):
        M = B.apply(Bm, plan)
        dt, dv, nt, nv = PS.analyse(M)
        if not dt and not dv:
            break
        trims = [t for t in nt if t.get('trimmed')]
        ptk, pvk = {CP.tkey(t) for t in plan['tracks']}, {CP.vkey(v) for v in plan['vias']}
        dtk, dvk = {CP.tkey(t) for t in dt}, {CP.vkey(v) for v in dv}
        plan['tracks'] = [t for t in plan['tracks'] if CP.tkey(t) not in dtk]
        plan['vias'] = [v for v in plan['vias'] if CP.vkey(v) not in dvk]
        bt = [t for t in dt if CP.tkey(t) not in ptk]
        bv = [v for v in dv if CP.vkey(v) not in pvk]
        plan['remove'] += [B.plan_obj(t) for t in bt]
        plan['remove_vias'] += [B.plan_via(v, True) for v in bv]
        plan['tracks'] += [{k: v for k, v in t.items() if k != 'trimmed'} for t in trims]
        if log is not None:
            log += [('t', t) for t in bt] + [('v', v) for v in bv] + [('trim', t) for t in trims]
    return plan


def main():
    Bc = B.load(L.CURRENT)
    Bm = B.load(B.BASE_MOVED)
    NP = B.load(B.NP_MODEL)
    P = build(Bm, Bc, NP)
    plan = P.plan()
    log = []
    prune(Bm, plan, log)
    from collections import defaultdict
    by = defaultdict(lambda: [0, 0.0, 0])
    for k, o in log:
        if k == 't':
            by[o['net']][0] += 1
            by[o['net']][1] += math.hypot(o['x2'] - o['x1'], o['y2'] - o['y1'])
        elif k == 'v':
            by[o['net']][2] += 1
    for n, (a, b, c) in sorted(by.items()):
        print('  pruned %-8s %3d tracks %7.2f mm, %2d vias' % (n, a, b, c))
    for k, o in log:
        if k == 'trim':
            print('  trimmed', J.desc('t', o))
        if k == 't' and (max(o['x1'], o['x2']) > 18 and o['net'] not in L.JTAG_NETS):
            print('  pruned outside x<18:', J.desc('t', o))
    json.dump(plan, open(os.path.join(HERE, 'stage1_plan.json'), 'w', newline='\n'), indent=1)
    print('stage1: remove %d tracks + %d vias, add %d tracks + %d vias' % (len(plan['remove']), len(plan['remove_vias']),
                                                                        len(plan['tracks']), len(plan['vias'])))
    B.quick(Bm, plan, 'stage1', show=40)


if __name__ == '__main__':
    main()
