"""Planner A, Fab B Rev 4 JTAG row: the no-PMOD jtag_top/prep.py rip rules adapted to this board.

    python -B tools/route/rev4/jtag/A/prep.py [--clr 0.10]

Inputs: A/place/base_moved.json (place_jtag.py on A/spec.json = the owner's placement) and A/place/model.json (+ KO
keep-out pads, the router input).  X3 / BTN / C158 do NOT move on Fab B (X3 already sits at no-PMOD's site), so the
no-PMOD X3 keep-out rip is a no-op here (the gate measured 0 Top copper in the keep-outs on CURRENT).
Rules (no-PMOD prep.py, adapted):
  1. copper that fed an OLD pad of a moved bottom part (C11, C12, C13, R34, R35): same net, an end on the old pad, on
     its layer.  The old JP3 / JP4 pads at the east end are NOT ripped this way: TDO's two L3 tracks share an end at
     the old JP4-2 centre and stay joined; TDI's Top and L4 tracks met only through the old JP4-1 hole, so one through
     via (0.35/0.20) is put at the old hole centre (64.30 - 2.54, 3.72) = (61.76, 3.72) to keep the chain U2 .. R4
     whole; TCK / TMS spurs to the old JP3-1 / JP3-2 die and are pruned.
  2. other-net copper closer than --clr to a NEW pad on its layers (TH pads: every layer at 1.524, as the gates
     measure); vias whose hole is within the 0.24 hole rule of a new TH hole (any net: the gate's hole_hole is
     net-blind).
  3. a same-net THROUGH via whose land overlaps a new SMD pad (release rule), with the tracks ending on it.
  4. same-net Bottom copper that touches a JP pad's 1.524 land but not the real 1.30 Bottom land.
  5. ripped vias take their stack partners.  No prune before routing by default (--prune): a net whose junction was
     ripped leaves antennas that are still the net's real copper (VCC1V0's trunk to the FPGA, SD-DAT1's L4 run), and
     the router joins the islands as they are; prune_stubs runs on the routed result.
Writes A/work/rip_model.json (router input, KO pads kept), A/work/rip.json (remove / remove_vias / tracks (trims +
the TDI via is in 'vias') against base_moved), prints the open connections."""
import argparse
import json
import math
import os
import sys

sys.dont_write_bytecode = True
HERE = os.path.dirname(os.path.abspath(__file__))
TOOLS = 'C:/Users/tambe/Documents/Electronics/Zulu_A7/Zulu_A7_Fab_B/Rev_4/tools'
sys.path.insert(0, TOOLS)
import route_conn as C  # noqa: E402
import prune_stubs as PS  # noqa: E402

STACK = ['Top Layer', 'L2-GND', 'L3-SIG', 'L4-SIG', 'L5-VCC3V3', 'Bottom Layer']
HOLE_HOLE = 0.24
MOVERS = ('JP3', 'JP4', 'C11', 'C12', 'C13', 'R34', 'R35')
BOTTOM_MOVERS = ('C11', 'C12', 'C13', 'R34', 'R35')
TDI_VIA = {'net': 'TDI', 'x': 61.76, 'y': 3.72, 'size': 0.35, 'hole': 0.2, 'from': 'Top Layer', 'to': 'Bottom Layer'}


def span(v):
    return v['span'] if 'span' in v else STACK[STACK.index(v['from']):STACK.index(v['to']) + 1]


def lay(p):
    return STACK if p['drill'] else p['layers']


def on_pad(p, x, y):
    return C.pad_point(p, x, y) <= 1e-4


def track_pad(p, t):
    return C.pad_seg(p, (t['x1'], t['y1'], t['x2'], t['y2']))


def bottom_land(p):
    lw = (p.get('layer_wh') or {}).get('Bottom Layer')
    return dict(p, w=lw[0], h=lw[1]) if lw else p


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--clr', type=float, default=0.10)
    ap.add_argument('--prune', action='store_true', help='prune dead stubs before routing (off: the router reuses them)')
    a = ap.parse_args()
    CUR = json.load(open(TOOLS + '/route/illustration/base.json'))
    BM = json.load(open(os.path.join(HERE, 'place', 'base_moved.json')))
    MK = json.load(open(os.path.join(HERE, 'place', 'model.json')))
    old = [p for p in CUR['pads'] if p['ref'] in BOTTOM_MOVERS]
    new = [p for p in BM['pads'] if p['ref'] in MOVERS]
    T, V = BM['tracks'], BM['vias']
    rm_t, rm_v = {}, {}
    why = {}

    def rt(t, w):
        if id(t) not in rm_t:
            rm_t[id(t)] = t
            why[id(t)] = w

    def rv(v, w):
        if id(v) not in rm_v:
            rm_v[id(v)] = v
            why[id(v)] = w
    # 1. copper that fed an old pad of a moved bottom part
    for p in old:
        for t in T:
            if t['net'] == p['net'] and p['net'] and t['layer'] in lay(p) and (
                    on_pad(p, t['x1'], t['y1']) or on_pad(p, t['x2'], t['y2'])):
                rt(t, 'fed old %s-%s' % (p['ref'], p['pad']))
        for v in V:
            if v['net'] == p['net'] and p['net'] and set(span(v)) & set(lay(p)) and on_pad(p, v['x'], v['y']):
                rv(v, 'in old %s-%s' % (p['ref'], p['pad']))
    # 2. other-net copper too close to a new pad; vias inside the hole rule of a new TH hole
    for p in new:
        for t in T:
            if t['layer'] in lay(p) and t['net'] != p['net'] and track_pad(p, t) < t['w'] / 2 + a.clr - 1e-9:
                rt(t, 'near new %s-%s %.3f' % (p['ref'], p['pad'], track_pad(p, t) - t['w'] / 2))
        for v in V:
            if set(span(v)) & set(lay(p)) and v['net'] != p['net'] and \
                    C.pad_point(p, v['x'], v['y']) < v['size'] / 2 + a.clr - 1e-9:
                rv(v, 'near new %s-%s' % (p['ref'], p['pad']))
            elif p['drill'] and math.hypot(v['x'] - p['x'], v['y'] - p['y']) < HOLE_HOLE + p['drill'] / 2 + v['hole'] / 2:
                rv(v, 'hole rule new %s-%s' % (p['ref'], p['pad']))
    # 3. same-net through via overlapping a new SMD pad (+ its tracks)
    for p in new:
        if p['drill']:
            continue
        for v in V:
            if span(v)[0] == 'Top Layer' and span(v)[-1] == 'Bottom Layer' and v['net'] == p['net'] and \
                    C.pad_point(p, v['x'], v['y']) < v['size'] / 2:
                rv(v, 'through in new %s-%s' % (p['ref'], p['pad']))
                for t in T:
                    if t['net'] == v['net'] and any(abs(t[x] - v['x']) < 1e-3 and abs(t[y] - v['y']) < 1e-3
                                                    for x, y in (('x1', 'y1'), ('x2', 'y2'))):
                        rt(t, 'on ripped through via')
    # 4. same-net Bottom copper on a JP 1.524 land but off the 1.30 land
    for p in new:
        if not p['drill']:
            continue
        b = bottom_land(p)
        for t in T:
            if t['net'] == p['net'] and t['layer'] == 'Bottom Layer' and track_pad(p, t) < t['w'] / 2 and \
                    track_pad(b, t) >= t['w'] / 2:
                rt(t, 'ring only %s-%s' % (p['ref'], p['pad']))
    # 5. stack partners
    for v in list(rm_v.values()):
        for w in V:
            if id(w) not in rm_v and w['net'] == v['net'] and abs(w['x'] - v['x']) < 1e-4 and abs(w['y'] - v['y']) < 1e-4:
                rv(w, 'stack partner')
    kept_t = [t for t in T if id(t) not in rm_t]
    kept_v = [v for v in V if id(v) not in rm_v] + [dict(TDI_VIA, span=span(TDI_VIA))]
    M2 = dict(BM, tracks=kept_t, vias=kept_v)
    dt, dv, nt, nv = PS.analyse(M2) if a.prune else ([], [], kept_t, kept_v)
    orig_t = {id(t) for t in kept_t}
    trims = [t for t in nt if t.get('trimmed')]
    dead_t = [t for t in dt if id(t) in orig_t]
    dead_v = [v for v in dv if v is not kept_v[-1]]
    assert all(v is not kept_v[-1] for v in dv), 'the TDI via died'
    for t in dead_t:
        why[id(t)] = 'pruned'
    for v in dead_v:
        why[id(v)] = 'pruned'
    # trimmed tracks: the original is removed, the trim is new copper
    trim_src = []
    for t in trims:
        src = [o for o in kept_t if o['net'] == t['net'] and o['layer'] == t['layer'] and abs(o['w'] - t['w']) < 1e-6 and
               ((abs(o['x1'] - t['x1']) < 1e-3 and abs(o['y1'] - t['y1']) < 1e-3) or
                (abs(o['x2'] - t['x1']) < 1e-3 and abs(o['y2'] - t['y1']) < 1e-3)) and id(o) not in {id(x) for x in dead_t}]
        trim_src += src
    remove = list(rm_t.values()) + dead_t
    remove_v = list(rm_v.values()) + dead_v
    clean = lambda t: {k: t[k] for k in ('net', 'layer', 'w', 'x1', 'y1', 'x2', 'y2')}
    cleanv = lambda v: {'net': v['net'], 'x': v['x'], 'y': v['y'], 'size': v['size'], 'hole': v['hole'], 'span': span(v)}
    final_t = [t for t in nt if not t.get('trimmed')] + [clean(t) for t in trims]
    # router model: base model (KO pads) with the same copper
    MR = dict(MK, tracks=[clean(t) for t in final_t], vias=[cleanv(v) for v in nv])
    os.makedirs(os.path.join(HERE, 'work'), exist_ok=True)
    json.dump(MR, open(os.path.join(HERE, 'work', 'rip_model.json'), 'w'))
    rip = {'remove': [dict(clean(t), why=why.get(id(t), '?')) for t in remove],
           'remove_vias': [dict(cleanv(v), why=why.get(id(v), '?')) for v in remove_v],
           'tracks': [clean(t) for t in trims], 'vias': [TDI_VIA], 'trim_note': len(trims)}
    json.dump(rip, open(os.path.join(HERE, 'work', 'rip.json'), 'w'), indent=1)
    print('ripped %d tracks + %d vias by rule, pruned %d tracks + %d vias, %d trims' % (
        len(rm_t), len(rm_v), len(dead_t), len(dead_v), len(trims)))
    for t in remove:
        print('  rm t %-10s %-12s w%.4f (%.4f,%.4f)-(%.4f,%.4f)  %s' % (t['net'], t['layer'], t['w'], t['x1'], t['y1'],
                                                                     t['x2'], t['y2'], why.get(id(t))))
    for v in remove_v:
        s = span(v)
        print('  rm v %-10s (%.4f,%.4f) %.2f %s-%s  %s' % (v['net'], v['x'], v['y'], v['size'], s[0], s[-1], why.get(id(v))))
    for t in trims:
        print('  trim %-10s %-12s (%.4f,%.4f)-(%.4f,%.4f)' % (t['net'], t['layer'], t['x1'], t['y1'], t['x2'], t['y2']))
    isl = C.islands(dict(BM, tracks=final_t, vias=nv))
    oc = C.open_count(isl)
    print('open connections now: %d on %d nets: %s' % (sum(oc.values()), len(oc), dict(oc)))


if __name__ == '__main__':
    main()
