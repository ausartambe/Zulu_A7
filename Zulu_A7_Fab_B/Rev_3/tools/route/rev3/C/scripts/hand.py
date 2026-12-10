"""hand.py: strategy C hand copper for Rev 3 (minimum disturbance).

Base: prep/base_new.json (pads moved, copper = Rev 2 released copper). Starts from prep/rip.json and changes it
(un-rips, extra rips of copper made dead by the re-hooks, dropped kept pieces), then adds hand copper.
Writes (all in C/work):
  rip_c.json      the modified rip (prep/rip.json format: remove / remove_vias / tracks = kept pieces)
  hand.json       the hand copper {tracks, vias}
  after_hand.json model = base_new - rip_c + kept pieces + hand copper (router start for what is left)
Every new item is checked exactly (hc.check: router clearances incl. SDRAM 0.10 inner, hole-hole 0.24, edge 0.40,
no through via in an SMD pad) against the whole resulting model.
"""
import json
import os
import sys

import hc

W = os.path.join(hc.C_DIR, 'work')
B = hc.load(os.path.join(hc.PREP, 'base_new.json'))
RIP = json.load(open(os.path.join(hc.PREP, 'rip.json')))
K = json.load(open(os.path.join(hc.PREP, 'keepouts.json')))

rm_t = [dict(t) for t in RIP['remove']]
rm_v = [dict(v) for v in RIP['remove_vias']]
kept = [dict(t) for t in RIP['tracks']]
log = []


def same(t, net, layer, a, b, tol=2e-3):
    if t['net'] != net or t['layer'] != hc.L.get(layer, layer):
        return False
    p, q = (t['x1'], t['y1']), (t['x2'], t['y2'])
    d = lambda u, v: abs(u[0] - v[0]) + abs(u[1] - v[1])
    return (d(p, a) < tol and d(q, b) < tol) or (d(p, b) < tol and d(q, a) < tol)


def find(lst, net, layer, a, b):
    hits = [t for t in lst if same(t, net, layer, a, b)]
    if len(hits) != 1:
        raise SystemExit('find: %d hits for %s %s %s %s' % (len(hits), net, layer, a, b))
    return hits[0]


def unrip(net, layer, a, b, why):
    t = find(rm_t, net, layer, a, b)
    rm_t.remove(t)
    log.append(('unrip', net, layer, a, b, why))


def rip(net, layer, a, b, why):
    t = find(B['tracks'], net, layer, a, b)
    if any(hc.tkey(t) == hc.tkey(r) for r in rm_t):
        raise SystemExit('rip: already ripped %s' % t)
    rm_t.append(dict(t))
    log.append(('rip', net, layer, a, b, why))


def drop(net, layer, a, b, why):
    t = find(kept, net, layer, a, b)
    kept.remove(t)
    log.append(('drop kept piece', net, layer, a, b, why))


groups = {}
EDGE = {}


def G(name, tracks=(), vias=(), edge=0.40):
    groups[name] = (list(tracks), list(vias))
    EDGE[name] = edge


T, V = hc.T, hc.V
hc.VT['st4'] = hc.VT['st'] + [('L3-SIG', 'L4-SIG', 0.27, 0.15)]                       # Top-L2-L3-L4
hc.VT['b3'] = [('L3-SIG', 'L4-SIG', 0.27, 0.15)] + hc.VT['sb']                       # L3-L4-L5-Bottom
hc.VT['col'] = hc.VT['uvt'] + hc.VT['bgnd']                                          # Top..Bottom microvia column

# ---------------------------------------------------------------- north: X1 / USB / USB5V0 / CHAN7 / CHAN10 / CHAN13
G('USB pair (prep predicted: Rev 2 corner + leg +2.54)', K['usb_pair_predicted'])

for a, b in (((28.225, 22.2), (31.375, 22.175)), ((31.375, 22.175), (31.4, 22.15)), ((31.4, 22.15), (31.425, 22.15))):
    rip('USB5V0', 'T', a, b, 'USB5V0 raised to y 22.30 over MH1 / X1-2..5 (gap 0.22 / 0.27 instead of 0.10 / 0.12)')
G('USB5V0 X1-1', T('USB5V0', 'T', 0.2, (28.225, 22.2), (28.325, 22.3), (33.95, 22.3), (34.32, 21.93), (34.32, 21.8)))

for a, b in (((31.725, 22.375), (40.1, 22.4)), ((31.725, 22.375), (31.725, 22.4))):
    rip('CHAN10', 'L3', a, b, 'CHAN10 L3 now starts at its new stack (37.825, 22.40)')
G('CHAN10 stack east of X1', T('CHAN10', 'T', 0.0762, (31.35, 22.85), (37.375, 22.85), (37.825, 22.4)) +
  T('CHAN10', 'L3', 0.0762, (37.825, 22.4), (40.1, 22.4)), V('CHAN10', 'st', 37.825, 22.4))

G('CHAN7 to X2-10', T('CHAN7', 'T', 0.0762, (37.25, 21.25), (35.95, 22.55), (25.475, 22.55)) +
  T('CHAN7', 'L3', 0.0762, (25.475, 22.55), (26.425, 23.5)), V('CHAN7', 'st', 25.475, 22.55))

for a, b in (((26.1, 23.183), (26.363, 22.92)), ((26.363, 22.92), (28.2, 22.92)), ((28.2, 22.92), (28.505, 23.225)),
             ((28.505, 23.225), (28.6, 23.225))):
    rip('CHAN13', 'L4', a, b, 'dead: CHAN13 now drops Top->L4 at (28.60, 23.225)')
drop('CHAN13', 'L4', (28.6, 23.225), (28.8268, 23.225), 'dead stub past the new stack')
G('CHAN13 stack + L4 under MS1/MS2',
  T('CHAN13', 'T', 0.0762, (26.2419, 23.225), (28.6, 23.225)) +
  T('CHAN13', 'L4', 0.0762, (28.6, 23.225), (28.905, 22.92), (30.125, 22.92), (30.1995, 22.9939)) +
  T('CHAN13', 'L4', 0.0762, (35.8679, 22.9553), (35.9, 22.92), (37.14, 22.92), (37.1625, 22.9465)),
  V('CHAN13', 'st4', 28.6, 23.225))

rip('CHAN12', 'B', (16.25, 23.15), (26.2868, 23.15), 'CHAN12 detours west of X2-10')
drop('CHAN12', 'B', (26.2868, 23.15), (26.2868, 23.3155), 'dead after the detour')
G('CHAN12 Bottom detour', T('CHAN12', 'B', 0.0762, (16.25, 23.15), (25.25, 23.15), (25.4, 23.3), (25.4, 24.8),
                            (25.55, 24.95), (26.2868, 24.95)))
G('FPGA-TCK Bottom past MS2', T('FPGA-TCK', 'B', 0.0762, (36.8, 22.9), (37.2177, 22.9), (37.2177, 23.3177)))
G('LED0_R L3 past MS2', T('LED0_R', 'L3', 0.0762, (36.8, 22.9), (37.2177, 22.9), (37.2177, 23.3177)))

# owner: X1-5 and MP1..MP4 to L2 with Top-L2 lasers (MP1 already holds the kept Rev 2 laser (30.40, 23.95));
# MP4's laser sits west of the MS2 slot: 0.965 centre distance = 0.24 hole-to-hole even in the 1.30 circle model
G('GND X1-5 + MP2/MP3/MP4', T('GND', 'T', 0.25, (31.365, 20.875), (31.7201, 20.875)),
  V('GND', 'uvt', 31.365, 20.875) + V('GND', 'uvt', 34.02, 23.9585) + V('GND', 'uvt', 32.02, 23.9585) +
  V('GND', 'uvt', 35.55, 23.9585))
G('GND R86-1 to MS1 (Bottom)', T('GND', 'B', 0.25, (31.75, 23.6), (29.9, 23.6)))

G('N$BTN L4 -> R86-2', T('N$BTN', 'L4', 0.0762, (31.376, 21.149), (31.45, 21.223), (31.45, 21.85)) +
  T('N$BTN', 'B', 0.0762, (31.45, 21.85), (31.6, 22.1)), V('N$BTN', 'sb', 31.45, 21.85))
G('LED2 L3 -> R84-1', T('LED2', 'L3', 0.0762, (34.075, 20.725), (32.95, 20.6)) +
  T('LED2', 'B', 0.0762, (32.95, 20.6), (32.8, 20.3)), V('LED2', 'b3', 32.95, 20.6))
# FT-RXTX-LED takes the Rev 2 RTS L3 lane (prep rule D rip, measured: the U2-54/55 L3 pocket is closed otherwise);
# UART_FT_RTS# re-routed on the prep router_a topology (trials/ftled_rts.json), straightened by hand.
G('FT-RXTX-LED U2-54 -> L3 under the pair -> LD6-K',
  T('FT-RXTX-LED', 'L3', 0.0762, (31.825, 19.1), (31.95, 19.225), (31.95, 19.6), (32.15, 19.8), (32.35, 19.8),
    (32.5414, 19.6086), (33.3236, 19.4), (34.15, 19.4), (34.4, 19.65)),
  V('FT-RXTX-LED', 'st', 31.825, 19.1) + V('FT-RXTX-LED', 'st', 34.4, 19.65))
for v in [v for v in B['vias'] if v['net'] == 'UART_FT_RTS#' and abs(v['x'] - 36.65) < 1e-3 and abs(v['y'] - 19.275) < 1e-3]:
    rm_v.append(dict(v))
    log.append(('rip via', 'UART_FT_RTS#', str(hc.span(v)), (36.65, 19.275), 'dead: RTS reaches its Top run at (37.35, 19.156)'))
rip('UART_FT_RTS#', 'T', (36.65, 19.275), (39.45, 18.8), 'shortened to the new junction (37.35, 19.156)')
G('UART_FT_RTS# L3/L4 re-route',
  T('UART_FT_RTS#', 'L3', 0.0762, (31.95, 18.15), (32.275, 18.475), (34.9, 18.475)) +
  T('UART_FT_RTS#', 'L4', 0.0762, (34.9, 18.475), (35.125, 18.7), (35.9, 18.7), (36.6, 18.0), (36.9, 18.0),
    (37.125, 18.225), (37.15, 18.225)) +
  T('UART_FT_RTS#', 'L3', 0.0762, (37.15, 18.225), (37.35, 18.625)) +
  T('UART_FT_RTS#', 'T', 0.0762, (37.35, 18.625), (37.35, 19.1562), (39.45, 18.8)),
  V('UART_FT_RTS#', 'bur', 34.9, 18.475) + V('UART_FT_RTS#', 'bur', 37.15, 18.225) + V('UART_FT_RTS#', 'st', 37.35, 18.625))
G('NetLD6_A + VCC3V3 at R136', T('NetLD6_A', 'T', 0.0762, (35.9, 19.1), (35.9, 19.45)) +
  T('VCC3V3', 'T', 0.0762, (35.3, 19.1), (35.575, 19.175)))

# ---------------------------------------------------------------- south: X4 / VU / VBATT / GND / D3 / TDI / CHAN19/20/23/25
G('VU bridge under X4-2 + neck past X4-MP2',
  T('VU', 'T', 0.2, (34.05, 5.8), (34.65, 5.8)) + T('VU', 'T', 0.2, (36.525, 3.925), (37.69, 3.925), (37.69, 3.3432)))
G('CHAN23 re-hook above VU in the neck', T('CHAN23', 'T', 0.0762, (37.0, 6.65), (36.8128, 4.17), (37.87, 4.17), (38.2, 4.5)))
G('C8-1 GND microvia stack on its Rev 2 tie track', [], V('GND', 'bgnd', 37.15, 3.9))
unrip('VBATT', 'T', (29.3, 6.025), (30.0, 6.35), 'the Rev 2 feeder is kept and extended to the new X4-1')
G('VBATT to X4-1', T('VBATT', 'T', 0.2, (30.0, 6.35), (32.39, 6.35)))
G('GND X4-2 + U3-6 column', [], V('GND', 'uvt', 34.39, 7.0) + V('GND', 'col', 34.5, 8.95))
G('D3 L3-Bottom stack (replaces the through via in X4-2)', [], V('D3', 'b3', 33.975, 8.925))

for a, b in (((27.6, 6.8), (32.2, 5.7)), ((32.2, 5.7), (34.35, 5.575))):
    rip('TDI', 'L3', a, b, 'TDI crosses the SDRAM bus on Bottom now (its Top hop is under VU)')
G('TDI Bottom crossing',
  T('TDI', 'L3', 0.0762, (27.6, 6.8), (30.325, 6.1484), (30.325, 8.5)) +
  T('TDI', 'B', 0.0762, (30.325, 8.5), (30.325, 4.7)) +
  T('TDI', 'L4', 0.0762, (30.325, 4.7), (32.1, 4.2)) +
  T('TDI', 'L3', 0.0762, (32.1, 4.2), (33.35, 4.2), (33.65, 3.9), (34.25, 3.9), (34.35, 4.0)),
  V('TDI', 'thr', 30.325, 8.5) + V('TDI', 'sb', 30.325, 4.7) + V('TDI', 'bur', 32.1, 4.2))

drop('CHAN19', 'T', (35.65, 3.9), (35.8578, 3.74), 'dead stub')
G('CHAN19 under X4-MP2 on L3', T('CHAN19', 'L3', 0.0762, (35.65, 3.9), (36.3, 3.25), (37.8, 2.85)) +
  T('CHAN19', 'T', 0.0762, (37.8, 2.85), (37.6281, 2.3772)), V('CHAN19', 'st', 35.65, 3.9) + V('CHAN19', 'st', 37.8, 2.85))
drop('CHAN25', 'T', (35.8, 1.0), (35.8519, 0.9481), 'dead stub')
G('CHAN25 under X4-MP2 on L3', T('CHAN25', 'L3', 0.0762, (35.8, 1.0), (36.15, 0.65), (37.75, 0.65)) +
  T('CHAN25', 'T', 0.0762, (37.75, 0.65), (37.6281, 0.36)), V('CHAN25', 'st', 37.75, 0.65),
  edge=0.30)   # joins the Rev 2 Top run at y 0.36 (0.322 from the edge like the run itself); gates use EDGE 0.30
G('CHAN20 to X2-30 (L4)', T('CHAN20', 'L4', 0.0762, (27.275, 1.3), (31.65, 1.3), (32.25, 1.9), (35.575, 1.9)) +
  T('CHAN20', 'L3', 0.0762, (35.575, 1.9), (36.275, 2.4)), V('CHAN20', 'bur', 35.575, 1.9))


def build(skip=()):
    rk = {hc.tkey(t) for t in rm_t}
    rv = {hc.vkey(v) for v in rm_v}
    M = dict(B)
    M['tracks'] = [t for t in B['tracks'] if hc.tkey(t) not in rk] + [dict(t) for t in kept]
    M['vias'] = [v for v in B['vias'] if hc.vkey(v) not in rv]
    nt, nv = [], []
    for g, (ts, vs) in groups.items():
        if g in skip:
            continue
        nt += ts
        nv += vs
    M['tracks'] += nt
    M['vias'] += nv
    return M, nt, nv


def main():
    skip = set(sys.argv[1:])
    M, nt, nv = build(skip)
    idx = hc.Index(M)
    total = 0
    for g, (ts, vs) in groups.items():
        if g in skip:
            continue
        bad = hc.check(M, ts, vs, edge=EDGE[g], verbose=False, idx=idx)
        total += len(bad)
        print('%-60s %2d tracks %2d vias  %s' % (g[:60], len(ts), len(vs), 'OK' if not bad else '%d VIOL' % len(bad)))
        for b in bad:
            print('      ', b)
    oc = hc.opens(M)
    print('violations', total, '| opens after hand copper', oc)
    os.makedirs(W, exist_ok=True)
    rc = dict(RIP)
    rc['remove'], rc['remove_vias'], rc['tracks'] = rm_t, rm_v, kept
    rc['_meta'] = dict(RIP.get('_meta', {}), strategy='C', derived_from='prep/rip.json', changes=[list(map(str, x)) for x in log])
    json.dump(rc, open(os.path.join(W, 'rip_c.json'), 'w', newline='\n'), indent=1)
    strip = lambda v: {k: v[k] for k in ('net', 'x', 'y', 'size', 'hole', 'from', 'to')}
    json.dump({'tracks': nt, 'vias': [strip(v) for v in nv], 'groups': {g: [len(a), len(b)] for g, (a, b) in groups.items()}},
              open(os.path.join(W, 'hand.json'), 'w', newline='\n'), indent=1)
    Mo = dict(M)
    Mo['vias'] = [dict(v) for v in M['vias']]
    json.dump(Mo, open(os.path.join(W, 'after_hand.json'), 'w', newline='\n'))
    print('rip_c: remove %d (prep %d), remove_vias %d, kept %d (prep %d); hand: %d tracks %d vias' % (
        len(rm_t), len(RIP['remove']), len(rm_v), len(kept), len(RIP['tracks']), len(nt), len(nv)))


if __name__ == '__main__':
    main()
