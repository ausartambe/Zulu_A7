"""manual_a.py: strategy A hand copper -> work/manual_a.json  (all coordinates board mm, Rev 3 pad positions)

USB pair    prep/keepouts.json usb_pair_predicted: the Rev 2 east corner + leg shifted +2.54, joined to the kept runs
            by straight extensions (Top, 0.15, centre spacing 0.30, no vias); prep/rip.json already removes the 4 old
            corner / leg segments.
X1 GND      Top-L2 lasers in X1-5 and in MP2 / MP3 / MP4 (MP1 keeps the Rev 2 laser (30.40, 23.95), which now sits in
            MP1); MH1/MH2/MS1/MS2 are plated GND holes that join L2 by the polygon connect.
X4-2 GND    two Top-L2 lasers in the X4-2 pad (battery return; the router would place one tie at its signal width).
FT-RXTX-LED Top-L2-L3 stacks in U2-54 (pad centre) and in LD6-K's south half; the L3 run between them is left to the
            router (FT-RXTX-LED islands = the two stacks).
Every object is checked exactly (ageo.check: clearance per router clearance(), hole-to-hole 0.24, edge 0.40,
through via in SMD pad) against prep/after_rip.json; the USB tracks are checked without the KO pads (they are the
pair's own keep-outs) and the vias with them (L2 reference rule)."""
import json
import os
import sys

import ageo as X

TOP, L2, L3 = X.TOP, X.L2, X.L3
V = X.vias_of
OUT = os.path.join(X.A, 'work', 'manual_a.json')

LED_U2 = (31.75, 18.975)          # U2-54 pad centre (slack 0.12 mm over the rules, L2 void 0.26 from USB_D_N)
LED_LD6 = (34.70, 19.575)         # LD6-K south half (slack 0.121; the pad centre is blocked on L3 by CHAN19)
X1_GND = [(31.7201, 21.00), (32.02, 23.9585), (34.02, 23.9585), (35.55, 23.9585)]   # X1-5, MP2, MP3, MP4
X4_GND = [(34.39, 7.00), (34.39, 8.50)]


def build():
    KO = json.load(open(os.path.join(X.PREP, 'keepouts.json')))
    usb = [dict(t) for t in KO['usb_pair_predicted']]
    vias = []
    vias += V('stack_top', 'FT-RXTX-LED', *LED_U2)
    vias += V('stack_top', 'FT-RXTX-LED', *LED_LD6)
    for p in X1_GND + X4_GND:
        vias += V('uvia_top', 'GND', *p)
    return usb, vias


def main():
    usb, vias = build()
    M = X.load(os.path.join(X.PREP, 'after_rip.json'))
    pr = X.check(M, usb, [], skip=lambda o, q: q.get('ref') == 'KO')
    pr += X.check(M, [], vias)
    # same-net real slot hole-to-hole (the judge skips same-net drilled pads; Altium checks the real 0.6 x 1.3 slot)
    for v in vias:
        for p in M['pads']:
            if p['ref'] == 'X1' and p['pad'] in ('MS1', 'MS2'):
                # slot hole 0.60 x 1.30 along y: a stadium, centre segment y +-0.35, radius 0.30
                d = (abs(v['x'] - p['x']) ** 2 + max(abs(v['y'] - p['y']) - 0.35, 0) ** 2) ** 0.5 - 0.30
                d -= v['hole'] / 2
                if d < 0.24:
                    pr.append(('V', X.J.desc('v', v), 'same-net slot hole-hole %.3f' % d, p['pad']))
    for p in pr:
        print('PROBLEM', p)
    json.dump({'tracks': usb, 'vias': [{k: v[k] for k in ('net', 'x', 'y', 'size', 'hole', 'from', 'to')} for v in vias],
               '_note': __doc__.split('\n\n')[0]}, open(OUT, 'w', newline='\n'), indent=1)
    print('manual_a: %d tracks, %d vias -> %s; problems %d' % (len(usb), len(vias), OUT, len(pr)))
    return 1 if pr else 0


if __name__ == '__main__':
    sys.exit(main())
