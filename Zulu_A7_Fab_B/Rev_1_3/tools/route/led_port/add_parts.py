"""Fab B Rev 2 LED port (2026-11-28): the router model with LD5/R135 (DONE LED) and LD6/R136 (UART LED) added on the
Top, U2-54/55 netted FT-RXTX-LED, and the other-net copper the new pads sit on ripped for the router.

    python tools/route/led_port/add_parts.py <model_in.json>     -> model.json (router input), model_placed.json
                                                                    (parts added, nothing ripped), rip.json

Placement (sites.py + eval_site.py):
  LD5 rot 0 (anode west, cathode east, like LD1-LD4) in the LED column's empty slot between LD3 and LD2:
      A (21.40, 14.185) K (23.00, 14.185) -- the column becomes LD4/LD3/LD5/LD2/LD1 at a uniform 1.6 mm pitch
      (no-PMOD Rev 4 put its LD5 in the same slot); R135 rot 90 west of the anode: 1 DONE (20.53, 13.885),
      2 NetLD5_A (20.53, 14.485), 0.78 mm body gap to BTN.
  LD6 rot 180 (anode east) between U2's north-east corner and X1: A (36.00, 20.40) K (34.40, 20.40);
      R136 rot 90 under the anode: 1 VCC3V3 (36.00, 18.75), 2 NetLD6_A (36.00, 19.35).
Ripped (as no-PMOD's done_led/rxtx_led prep.py): other-net copper within 0.09 mm of a new pad on Top (tracks by
segment distance, vias by land), a ripped via's stack partners, and the tracks that end on a ripped via (all span
layers); a same-net through via under a new pad would be ripped too. Expected: LD2's anode feed (N$LD2A) under LD5-A.
"""
import json
import math
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(os.path.dirname(HERE)))
import route_conn as C  # noqa: E402

CLR = 0.09
PARTS = {  # ref: [(pad, net, x, y, w, h)]
    'LD5': [('A', 'NetLD5_A', 21.40, 14.185, 0.9, 0.9), ('K', 'GND', 23.00, 14.185, 0.9, 0.9)],
    'R135': [('1', 'DONE', 20.53, 13.885, 0.3, 0.3), ('2', 'NetLD5_A', 20.53, 14.485, 0.3, 0.3)],
    'LD6': [('A', 'NetLD6_A', 36.00, 20.40, 0.9, 0.9), ('K', 'FT-RXTX-LED', 34.40, 20.40, 0.9, 0.9)],
    'R136': [('1', 'VCC3V3', 36.00, 18.75, 0.3, 0.3), ('2', 'NetLD6_A', 36.00, 19.35, 0.3, 0.3)],
}


def box_pt(p, x, y):
    return math.hypot(max(abs(x - p['x']) - p['w'] / 2, 0), max(abs(y - p['y']) - p['h'] / 2, 0))


def box_seg(p, t):
    n = max(2, int(math.hypot(t['x2'] - t['x1'], t['y2'] - t['y1']) / 0.01) + 1)
    return min(box_pt(p, t['x1'] + (t['x2'] - t['x1']) * i / (n - 1), t['y1'] + (t['y2'] - t['y1']) * i / (n - 1))
               for i in range(n))


def main():
    M = json.load(open(sys.argv[1]))
    assert not any(p['ref'] in PARTS for p in M['pads']), 'parts already in the model'
    n = 0
    for p in M['pads']:
        if p['ref'] == 'U2' and p['pad'] in ('54', '55'):
            assert p['net'] == '', p
            p['net'] = 'FT-RXTX-LED'
            n += 1
    assert n == 2
    new = []
    for ref, ps in PARTS.items():
        for pad, net, x, y, w, h in ps:
            d = dict(ref=ref, pad=pad, net=net, x=x, y=y, shape='rect', w=w, h=h, layers=['Top Layer'], drill=0.0,
                     plated=False)
            M['pads'].append(d)
            new.append(d)
    json.dump(M, open(os.path.join(HERE, 'model_placed.json'), 'w'))
    rm_t, rm_v, ids_t, ids_v = [], [], set(), set()

    def rip_t(t):
        if id(t) not in ids_t:
            ids_t.add(id(t))
            rm_t.append(t)

    def rip_v(v):
        if id(v) not in ids_v:
            ids_v.add(id(v))
            rm_v.append(v)
    for p in new:
        for t in M['tracks']:
            if t['layer'] == 'Top Layer' and t['net'] != p['net'] and box_seg(p, t) < t['w'] / 2 + CLR:
                rip_t(t)
        for v in M['vias']:
            if 'Top Layer' not in v['span']:
                continue
            if v['net'] != p['net'] and box_pt(p, v['x'], v['y']) < v['size'] / 2 + CLR:
                rip_v(v)
            elif v['net'] == p['net'] and v['span'][-1] == 'Bottom Layer' and box_pt(p, v['x'], v['y']) < v['size'] / 2:
                rip_v(v)
    for v in list(rm_v):                              # stack partners
        for w in M['vias']:
            if abs(w['x'] - v['x']) < 1e-4 and abs(w['y'] - v['y']) < 1e-4 and w['net'] == v['net']:
                rip_v(w)
    for v in list(rm_v):                              # tracks ending on a ripped via, on its span layers
        for t in M['tracks']:
            if t['net'] == v['net'] and t['layer'] in v['span'] and any(
                    abs(t[a] - v['x']) < 1e-3 and abs(t[c] - v['y']) < 1e-3 for a, c in (('x1', 'y1'), ('x2', 'y2'))):
                rip_t(t)
    M['tracks'] = [t for t in M['tracks'] if id(t) not in ids_t]
    M['vias'] = [v for v in M['vias'] if id(v) not in ids_v]
    # No through via in or beside a Top SMD pad (the first route put N$LD2A's through via inside LD2-A): a net-less
    # keep-out on the Bottom layer under every Top SMD pad of the work area. Through vias (which reach Bottom) cannot
    # land there; laser microvias in pads (Top->L2, this board's practice) are unaffected. Router input only.
    ko = [dict(ref='KO', pad='B%d' % i, net='', x=p['x'], y=p['y'], shape='rect', w=p['w'], h=p['h'],
               layers=['Bottom Layer'], drill=0.0, plated=False)
          for i, p in enumerate(q for q in M['pads'] if not q['drill'] and q['layers'] == ['Top Layer']
                                and 18.5 < q['x'] < 39.5 and 8.0 < q['y'] < 23.0)]
    model = dict(M)
    model['pads'] = M['pads'] + ko
    json.dump(model, open(os.path.join(HERE, 'model.json'), 'w'))
    print('%d Bottom keep-outs under Top SMD pads' % len(ko))
    json.dump({'remove': rm_t, 'remove_vias': rm_v}, open(os.path.join(HERE, 'rip.json'), 'w'), indent=1)
    print('removed %d tracks, %d vias on nets %s' % (len(rm_t), len(rm_v), sorted({o['net'] for o in rm_t + rm_v})))
    oc = C.open_count(C.islands(M))
    print('open connections now: %d: %s' % (sum(oc.values()), dict(oc)))


if __name__ == '__main__':
    main()
