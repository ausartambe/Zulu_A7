"""hand.py: the strategy-B hand copper for Rev 3 (deliberate routes, checked exactly against the prep model).

    python -B tools/route/rev3/B/scripts/hand.py            -> B/work/hand.json + B/work/rip_B.json, prints problems

Copper is relative to prep/base_new.json (pads moved, copper of today) after prep/rip.json:
  hand['tracks'] / hand['vias']      new copper
  hand['remove'] / ['remove_vias']   extra base_cur copper taken out by the hand routes (also written into rip_B.json)
  drop_kept                          kept split pieces of prep/rip.json that the hand routes replace (left out of rip_B)
Every object is checked with bgeo.check (geo.problems: clearance incl. SDRAM classes, hole-hole 0.24, hole-pad,
router EDGE 0.40, width, through-via-in-SMD-pad) against prep/after_rip_noko.json minus the removals plus all hand copper.
"""
import json
import math
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bgeo as G  # noqa: E402

TOP, L2, L3, L4, L5, BOT = G.STACK
BASE = json.load(open(os.path.join(G.PREP, 'base_cur.json')))
RIP = json.load(open(os.path.join(G.PREP, 'rip.json')))
KO = json.load(open(os.path.join(G.PREP, 'keepouts.json')))
BK = {G.tk(t): t for t in BASE['tracks']}
BV = {G.vk(dict(v, span=v.get('span'))): v for v in BASE['vias']} if all('span' in v for v in BASE['vias']) else {}
KK = {G.tk(t): t for t in RIP['tracks']}

tracks, vias, remove, remove_vias, drop_kept, notes = [], [], [], [], [], {}


def add(net, layer, w, pts, tag):
    ts = G.path(net, layer, w, pts)
    for t in ts:
        t['_tag'] = tag
    tracks.extend(ts)
    return ts


def via(kind_layers, net, x, y, tag):
    """kind_layers: list of (from, to, size, hole)"""
    for fr, to, s, h in kind_layers:
        vias.append({'net': net, 'x': round(x, 4), 'y': round(y, 4), 'size': s, 'hole': h, 'from': fr, 'to': to,
                     'span': G.STACK[G.STACK.index(fr):G.STACK.index(to) + 1], '_tag': tag})


LAS_T = (TOP, L2, 0.30, 0.15)
LAS_23 = (L2, L3, 0.30, 0.15)
BUR = (L3, L4, 0.27, 0.15)
LAS_45 = (L4, L5, 0.30, 0.15)
LAS_B = (L5, BOT, 0.30, 0.15)


def drop(net, layer, x1, y1, x2, y2):
    """take a track of today's board (base_cur) or a kept split piece of rip.json out"""
    for w in (0.0762, 0.076, 0.1, 0.125, 0.15, 0.2, 0.25, 0.5):
        k = G.tk(G.T(net, layer, w, x1, y1, x2, y2))
        if k in BK:
            remove.append(BK[k])
            return
        if k in KK:
            drop_kept.append(KK[k])
            return
    raise SystemExit('drop: no such track %s %s (%s,%s)-(%s,%s)' % (net, layer, x1, y1, x2, y2))


# ---------------------------------------------------------------- north: X1 / USB / LED6
# USB pair: the prep prediction (today's south-exit topology, corner + leg shifted +2.54, P/N each +2.54 mm)
for t in KO['usb_pair_predicted']:
    tracks.append(dict(G.T(t['net'], t['layer'], t['w'], t['x1'], t['y1'], t['x2'], t['y2']), _tag='usb'))

# USB5V0: kept run ends (31.425, 22.15) w0.2; new 0.25 along y 22.18 (0.12 over the X1 signal pads, 0.16 under CHAN10)
# then down into the new X1-1 (34.32, 21.2585)
add('USB5V0', TOP, 0.25, [(31.425, 22.15), (31.5, 22.18), (34.32, 22.18), (34.32, 21.45)], 'usb5v0')

# X1 GND: Top-L2 lasers in X1-5 (x2), MP2 (x2), MP3 (x2), MP4 (x1, west of the MS2 slot); MP1 keeps (30.4, 23.95)
for x, y in ((31.7201, 21.0), (31.7201, 21.55), (31.75, 23.6), (32.3, 23.6), (33.75, 23.6), (34.3, 23.6),
             (35.55, 23.5)):
    via([LAS_T], 'GND', x, y, 'x1_gnd')

# FT-RXTX-LED: stacked Top-L2/L2-L3 in U2-54, L3 under the pair's L2 reference, stacked microvia up in LD6-K
via([LAS_T, LAS_23], 'FT-RXTX-LED', 31.75, 19.10, 'rxtx')
via([LAS_T, LAS_23], 'FT-RXTX-LED', 34.45, 19.70, 'rxtx')
add('FT-RXTX-LED', L3, 0.0762, [(34.45, 19.70), (34.15, 19.40), (33.60, 19.40), (32.40, 19.80), (32.05, 19.80),
                                (31.75, 19.10)], 'rxtx')

# NetLD6_A: R136-2 (35.90, 19.10) to the kept stub (35.90, 19.45)-(35.90, 20.05) into LD6-A
add('NetLD6_A', TOP, 0.1, [(35.90, 19.10), (35.90, 19.45)], 'ld6a')
# VCC3V3: R136-1 (35.30, 19.10) to the kept VCC3V3 track end (35.575, 19.175) (stack at (35.575, 19.60))
add('VCC3V3', TOP, 0.1, [(35.30, 19.10), (35.575, 19.175)], 'r136')

# CHAN10 leaves the y 22.85 Top lane to CHAN7: Top lane y 22.50 (between USB5V0 and CHAN7) to a new stack at
# (34.75, 22.40) on its own L3 run (the dogleg + stack at (31.725, 22.375) were ripped for USB5V0)
drop('CHAN10', TOP, 21.7, 22.45, 22.1, 22.85)
drop('CHAN10', TOP, 22.1, 22.85, 31.35, 22.85)
drop('CHAN10', L3, 31.725, 22.375, 31.725, 22.4)
drop('CHAN10', L3, 31.725, 22.375, 40.1, 22.4)
add('CHAN10', TOP, 0.0762, [(21.7, 22.45), (21.75, 22.5), (34.75, 22.5)], 'chan10')
via([LAS_T, LAS_23], 'CHAN10', 34.75, 22.40, 'chan10')
y_l3 = 22.375 + 0.025 * (34.75 - 31.725) / (40.1 - 31.725)
add('CHAN10', L3, 0.0762, [(34.75, 22.40), (40.1, 22.4)], 'chan10')

# CHAN7: new X2-10 (26.67, 24.13) -> Top lane y 22.85 under X1 (0.12 to the MP/MS lands) -> x 37.25 -> the kept Top
# stub end (37.25, 21.25) of the U1-G17 side (old CHAN7 Top path); no vias
add('CHAN7', TOP, 0.0762, [(26.67, 24.13), (27.55, 22.85), (37.25, 22.85), (37.25, 21.25)], 'chan7')

# CHAN13: Top run to a new Top-L2/L2-L3/L3-L4 stack at (25.75, 23.45) (old one at (26.1, 23.45) sits in the new X2-10),
# L4 on the old dead pieces at y 22.92 through the MS1 neck (0.095 to MS1, 0.144 to CHAN9), kept pieces to x 35.87,
# then y 22.90 under MS2 (0.115) to the U1-H19 side (37.1625, 22.9465)
drop('CHAN13', TOP, 12.335, 23.225, 26.2419, 23.225)
add('CHAN13', TOP, 0.0762, [(12.335, 23.225), (25.75, 23.225), (25.75, 23.45)], 'chan13')
via([LAS_T, LAS_23, BUR], 'CHAN13', 25.75, 23.45, 'chan13')
add('CHAN13', L4, 0.0762, [(25.75, 23.45), (26.1, 23.183)], 'chan13')
drop('CHAN13', L4, 28.2, 22.92, 28.505, 23.225)
drop('CHAN13', L4, 28.505, 23.225, 28.6, 23.225)
drop('CHAN13', L4, 28.6, 23.225, 28.8268, 23.225)
add('CHAN13', L4, 0.0762, [(28.2, 22.92), (30.15, 22.92), (30.1995, 22.9939)], 'chan13')
add('CHAN13', L4, 0.0762, [(35.8679, 22.9553), (35.95, 22.90), (37.10, 22.90), (37.1625, 22.9465)], 'chan13')

# LED0_R (L3) and FPGA-TCK (Bottom): the 0.59 joins past the new MS2 corner, square instead of the clipped diagonal
add('LED0_R', L3, 0.0762, [(36.8, 22.9), (37.21, 22.9), (37.2177, 23.3177)], 'led0r')
add('FPGA-TCK', BOT, 0.0762, [(36.8, 22.9), (37.21, 22.9), (37.2177, 23.3177)], 'fpgatck')

# CHAN12 (Bottom): around the west side of the new X2-10 (x 25.40, 0.47 to X2-10 and X2-11) back to (26.2868, 24.95)
add('CHAN12', BOT, 0.0762, [(26.2868, 23.15), (25.40, 23.60), (25.40, 24.60), (26.2868, 24.95)], 'chan12')
drop('CHAN12', BOT, 26.2868, 23.15, 26.2868, 23.3155)

if __name__ == '__main__' and 'north' in sys.argv:
    pass

# ---------------------------------------------------------------- south: X4 / VU / VBATT / DQ / GND
exec(open(os.path.join(G.HERE, 'hand_south.py')).read()) if os.path.exists(os.path.join(G.HERE, 'hand_south.py')) \
    else None


def model():
    rem = {'remove': remove + drop_kept, 'remove_vias': remove_vias}
    return G.load_model(os.path.join(G.PREP, 'after_rip_noko.json'), remove=rem)


def main():
    M = model()
    clean_t = [{k: v for k, v in t.items() if k != '_tag'} for t in tracks]
    clean_v = [{k: v for k, v in v_.items() if k != '_tag'} for v_ in vias]
    probs = G.check(M, clean_t, clean_v)
    for p in probs:
        print('PROBLEM', p)
    print('hand: %d tracks, %d vias, remove %d base tracks + %d base vias, drop %d kept pieces; %d problems' % (
        len(tracks), len(vias), len(remove), len(remove_vias), len(drop_kept), len(probs)))
    out = {'tracks': clean_t, 'vias': [{k: v for k, v in v_.items() if k != 'span'} for v_ in clean_v],
           'remove': remove, 'remove_vias': remove_vias, 'drop_kept': drop_kept,
           'tags': [t.get('_tag') for t in tracks], 'vtags': [v.get('_tag') for v in vias]}
    json.dump(out, open(os.path.join(G.WORK, 'hand.json'), 'w', newline='\n'), indent=1)
    rk = {G.tk(t) for t in drop_kept}
    ripB = dict(RIP)
    ripB['remove'] = RIP['remove'] + remove
    ripB['remove_vias'] = RIP['remove_vias'] + remove_vias
    ripB['tracks'] = [t for t in RIP['tracks'] if G.tk(t) not in rk]
    ripB['_note_B'] = 'prep/rip.json + the strategy-B hand removals (remove/remove_vias appended; kept pieces the ' \
                      'hand routes replace left out). Base = prep/base_new.json, moves empty.'
    json.dump(ripB, open(os.path.join(G.WORK, 'rip_B.json'), 'w', newline='\n'), indent=1)
    return probs


if __name__ == '__main__':
    main()
