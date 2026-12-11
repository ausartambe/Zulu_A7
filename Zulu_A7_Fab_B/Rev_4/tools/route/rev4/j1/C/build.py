"""planner C (via-minimal) twin-plan builder for the Fab B Rev 4 J1 move + board cut.

    python -B build.py <out_plan.json>

Removals are copied verbatim from C/place/base_moved.json (exact match, tolerance 2e-3, exactly one hit per track).
Every added track is 0 / 45 / 90 degrees.  Old J1 fan-out pieces that still sit in a channel are KEPT and re-terminated
(PMOD-4 Bottom, PMOD-7 L3, PMOD-8 L3, PMOD-9 Bottom, PMOD-10 Top, PMOD-2 L4); every escape via that still clears J1 is
kept (JA1 TH, JA4 TH, PMOD-2 / PMOD-7 / PMOD-10 stacks, PMOD-8 TH, CTS stack, VCC3V3 TH 61.82,17.00).
"""
import json
import sys

sys.dont_write_bytecode = True
HERE = 'C:/Users/tambe/Documents/Electronics/Zulu_A7/Zulu_A7_Fab_B/Rev_4/tools/route/rev4/j1/C'
B = json.load(open(sys.argv[2] if len(sys.argv) > 2 else HERE + '/place/base_moved.json'))
TOP, L3, L4, BOT = 'Top Layer', 'L3-SIG', 'L4-SIG', 'Bottom Layer'
P = {'moves': [], 'remove': [], 'remove_vias': [], 'tracks': [], 'vias': []}
TOL = 2e-3
W = 0.0762          # signal width (every PMOD / JA / JTAG / UART track here is 0.0762)
WV = 0.2            # VCC3V3 Bottom strap width (as the existing R90 / R93 / R92 / R99 straps)


def same(a, b):
    return abs(a[0] - b[0]) < TOL and abs(a[1] - b[1]) < TOL


def rt(net, layer, a, b):
    hit = [t for t in B['tracks'] if t['net'] == net and t['layer'] == layer and
           ((same((t['x1'], t['y1']), a) and same((t['x2'], t['y2']), b)) or (same((t['x1'], t['y1']), b) and same((t['x2'], t['y2']), a)))]
    assert len(hit) == 1, ('track', net, layer, a, b, len(hit))
    if hit[0] not in P['remove']:
        P['remove'].append(dict(hit[0]))


def rv(net, x, y, n):
    hit = [v for v in B['vias'] if v['net'] == net and same((v['x'], v['y']), (x, y))]
    assert len(hit) == n, ('via', net, x, y, len(hit), n)
    for v in hit:
        if v not in P['remove_vias']:
            P['remove_vias'].append(dict(v))


def at(net, layer, w, *pts):
    for a, b in zip(pts, pts[1:]):
        P['tracks'].append({'net': net, 'layer': layer, 'w': w, 'x1': round(a[0], 4), 'y1': round(a[1], 4),
                            'x2': round(b[0], 4), 'y2': round(b[1], 4)})


KIND = {'th': (0.35, 0.20, 'Top Layer', 'Bottom Layer'), 'L5B': (0.30, 0.15, 'L5-VCC3V3', 'Bottom Layer'),
        'L4L5': (0.30, 0.15, 'L4-SIG', 'L5-VCC3V3'), 'L3L4': (0.27, 0.15, 'L3-SIG', 'L4-SIG'),
        'L2L3': (0.30, 0.15, 'L2-GND', 'L3-SIG'), 'TL2': (0.30, 0.15, 'Top Layer', 'L2-GND')}


def av(net, x, y, kind):
    s, h, f, t = KIND[kind]
    P['vias'].append({'net': net, 'x': round(x, 4), 'y': round(y, 4), 'size': s, 'hole': h, 'from': f, 'to': t})


# ================================================================ PMOD-1: J1-1 (63.86,19.05) -> column channel L4 -> R26-2
rt('PMOD-1', L4, (65.13, 19.05), (66.4, 17.78))
rt('PMOD-1', L4, (66.4, 4.95), (66.4, 17.78))          # ran down the old inner column, now J1's outer column
rt('PMOD-1', L4, (64.15, 4.95), (66.4, 4.95))
rt('PMOD-1', L4, (63.85, 5.25), (64.15, 4.95))
rt('PMOD-1', BOT, (63.45, 5.65), (63.85, 5.25))
rv('PMOD-1', 63.85, 5.25, 2)                           # L4-L5 + L5-Bot, 0.01 from the new J1-6
at('PMOD-1', L4, W, (63.86, 19.05), (65.13, 17.78), (65.13, 4.95), (62.40, 4.95))
av('PMOD-1', 62.40, 4.95, 'L4L5')
av('PMOD-1', 62.40, 4.95, 'L5B')
at('PMOD-1', BOT, W, (62.40, 4.95), (62.00, 5.35))

# ================================================================ JA1: TH (61.35,6.2) -> R26-1 (62.0,5.95)
rt('JA1', BOT, (61.35, 6.2), (62.8501, 5.65))
at('JA1', BOT, W, (61.35, 6.2), (61.75, 6.2), (62.00, 5.95))

# ================================================================ PMOD-4: J1-4 -> kept stub to the column channel -> channel 7.62 -> R29-2
rt('PMOD-4', BOT, (63.45, 8.49), (63.9, 8.94))
rt('PMOD-4', BOT, (63.9, 8.94), (63.9, 11.43))
at('PMOD-4', BOT, W, (65.13, 11.43), (65.13, 7.62), (62.65, 7.62), (62.00, 6.97))

# ================================================================ JA4: TH (62.45,9.1) kept -> R29-1 (62.0,7.57)
rt('JA4', BOT, (62.8501, 8.49), (62.8501, 8.6999))
rt('JA4', BOT, (62.45, 9.1), (62.8501, 8.6999))
at('JA4', BOT, W, (62.45, 9.10), (62.45, 8.02), (62.00, 7.57))

# ================================================================ PMOD-9: J1-9 -> kept channel-12.70 piece -> R32-1 (61.9,10.55)
rt('PMOD-9', BOT, (66.4, 12.7), (67.67, 13.97))
rt('PMOD-9', BOT, (63.55, 12.0), (64.25, 12.7))
rt('PMOD-9', BOT, (62.8501, 12.0), (63.55, 12.0))
rt('PMOD-9', BOT, (62.8501, 11.33), (62.8501, 12.0))
at('PMOD-9', BOT, W, (66.40, 12.70), (66.40, 13.97))
at('PMOD-9', BOT, W, (64.25, 12.70), (62.70, 12.70), (62.70, 10.75), (62.50, 10.55), (61.90, 10.55))

# ================================================================ JA9: kept (57.5..61.62, 9.5) -> R32-2 (61.9,9.95)
rt('JA9', BOT, (61.62, 9.5), (63.45, 11.33))
at('JA9', BOT, W, (61.62, 9.50), (61.62, 9.67), (61.90, 9.95))

# ================================================================ PMOD-3: J1-3 west on L3 -> new 3-via stack (62.3,9.6) at the kept Bottom end
rt('PMOD-3', L3, (64.41, 13.97), (65.13, 13.97))
rt('PMOD-3', L3, (63.94, 13.5), (64.41, 13.97))
rt('PMOD-3', L3, (63.94, 10.54), (63.94, 13.5))
rt('PMOD-3', L3, (63.1, 9.7), (63.94, 10.54))
rt('PMOD-3', BOT, (62.3, 9.6), (63.1, 9.7))
rv('PMOD-3', 63.1, 9.7, 3)                             # L3-L4 + L4-L5 + L5-Bot inside the new J1-5
at('PMOD-3', L3, W, (63.86, 13.97), (62.70, 13.97), (62.70, 10.00), (62.30, 9.60))
av('PMOD-3', 62.30, 9.60, 'L3L4')
av('PMOD-3', 62.30, 9.60, 'L4L5')
av('PMOD-3', 62.30, 9.60, 'L5B')

# ================================================================ PMOD-8: TH (62.3,11.0) kept -> L3 x 62.40 -> kept channel-15.24 piece -> J1-8
rt('PMOD-8', L3, (66.4, 15.24), (67.67, 16.51))
rt('PMOD-8', L3, (63.755, 14.9), (64.095, 15.24))
rt('PMOD-8', L3, (63.755, 11.555), (63.755, 14.9))
rt('PMOD-8', L3, (63.2, 11.0), (63.755, 11.555))
rt('PMOD-8', L3, (62.3, 11.0), (63.2, 11.0))
at('PMOD-8', L3, W, (66.40, 15.24), (66.40, 16.51))
at('PMOD-8', L3, W, (64.095, 15.24), (62.40, 15.24), (62.40, 11.10), (62.30, 11.00))

# ================================================================ PMOD-7: stack (62.0,9.0) + x 61.96 run kept -> L3 x 62.17 -> kept channel-17.78 piece -> J1-7
rt('PMOD-7', L3, (66.4, 17.78), (67.67, 19.05))
rt('PMOD-7', L3, (63.1, 17.2), (63.68, 17.78))
rt('PMOD-7', L3, (63.1, 15.9), (63.1, 17.2))
rt('PMOD-7', L3, (63.1, 15.9), (63.16, 15.6))
rt('PMOD-7', L3, (63.16, 14.5), (63.16, 15.6))
rt('PMOD-7', L3, (62.55, 13.89), (63.16, 14.5))
rt('PMOD-7', L3, (61.96, 13.3), (62.55, 13.89))
at('PMOD-7', L3, W, (66.40, 17.78), (66.40, 19.05))
at('PMOD-7', L3, W, (63.68, 17.78), (62.17, 17.78), (62.17, 13.51), (61.96, 13.30))

# ================================================================ PMOD-2: stack (62.4,8.3) + L4 x 61.96 kept -> L4 x 62.65 -> kept diagonal into J1-2
rt('PMOD-2', L4, (64.71, 16.51), (65.13, 16.51))
rt('PMOD-2', L4, (63.1, 14.9), (63.6, 15.4))
rt('PMOD-2', L4, (63.1, 11.8), (63.1, 14.9))
rt('PMOD-2', L4, (62.95, 11.65), (63.1, 11.8))
rt('PMOD-2', L4, (62.4, 11.65), (62.95, 11.65))
at('PMOD-2', L4, W, (62.40, 11.65), (62.65, 11.90), (62.65, 15.40), (63.60, 15.40))

# ================================================================ PMOD-10: stack (59.6,14.6) kept -> Top x 62.70 -> kept channel-10.16 piece -> J1-10
rt('PMOD-10', TOP, (66.4, 10.16), (67.67, 11.43))
rt('PMOD-10', TOP, (63.1, 10.6), (63.54, 10.16))
rt('PMOD-10', TOP, (63.1, 10.6), (63.1, 14.4))
rt('PMOD-10', TOP, (62.9, 14.6), (63.1, 14.4))
rt('PMOD-10', TOP, (59.6, 14.6), (62.9, 14.6))
at('PMOD-10', TOP, W, (66.40, 10.16), (66.40, 11.43))
at('PMOD-10', TOP, W, (63.54, 10.16), (62.70, 10.16), (62.70, 14.40), (62.50, 14.60), (59.60, 14.60))

# ================================================================ TDI: both TH vias in J1's way go; ONE new TH joint P (61.60,12.30) joins R4-3's L3 run
# to the L4 run and gives R90-1 its Bottom access (R90 rot 90 just north of P)
rt('TDI', BOT, (62.85, 15.35), (62.8501, 14.17))
rt('TDI', BOT, (62.8501, 12.8001), (62.8501, 14.17))
rt('TDI', BOT, (62.75, 12.7), (62.8501, 12.8001))
rt('TDI', L3, (60.8, 17.4), (62.85, 15.35))
rt('TDI', L4, (61.76, 11.71), (62.75, 12.7))
rv('TDI', 62.85, 15.35, 1)
rv('TDI', 62.75, 12.7, 1)
at('TDI', L3, W, (60.80, 17.40), (61.45, 16.75), (61.45, 12.45), (61.60, 12.30))
at('TDI', L4, W, (61.76, 11.71), (61.76, 12.14), (61.60, 12.30))
av('TDI', 61.60, 12.30, 'th')
at('TDI', BOT, W, (61.60, 12.30), (61.60, 12.83), (61.82, 13.05))

# ================================================================ TDO: its L3 diagonal crossed the new J1-6 -> round the TDI TH
rt('TDO', L3, (61.7, 8.8), (64.3, 3.72))
rt('TDO', L3, (63.18, 2.6), (64.3, 3.72))
at('TDO', L3, W, (61.70, 8.80), (61.70, 4.30), (63.18, 2.82), (63.18, 2.60))   # arrives from the north: 90 deg, not 45

# ================================================================ UART_FT_CTS#: stack (61.1,17.35) kept -> R93-1 (61.40,17.65), one 45 deg leg
rt('UART_FT_CTS#', BOT, (61.1, 17.35), (62.5101, 17.35))
rt('UART_FT_CTS#', BOT, (62.5101, 17.35), (62.8501, 17.01))
at('UART_FT_CTS#', BOT, W, (61.10, 17.35), (61.40, 17.65))

# ================================================================ VCC3V3: the two pull-up THs east of the old R90 / R93 clash with J1's holes
rt('VCC3V3', BOT, (63.44, 16.58), (63.45, 17.01))
rt('VCC3V3', BOT, (63.44, 13.74), (63.45, 14.17))
rv('VCC3V3', 63.44, 16.58, 1)
rv('VCC3V3', 63.44, 13.74, 1)
at('VCC3V3', BOT, WV, (62.00, 17.65), (62.00, 17.18), (61.82, 17.00))     # R93-2 -> kept VCC3V3 TH (61.82,17.00)
at('VCC3V3', BOT, WV, (61.82, 13.65), (61.82, 17.00))                      # R90-2 -> kept VCC3V3 TH (61.82,17.00), no new via

if __name__ == '__main__':
    out = sys.argv[1] if len(sys.argv) > 1 else HERE + '/plan.json'
    json.dump(P, open(out, 'w', newline='\n'), indent=1)
    print('wrote %s: remove %d tracks %d vias, add %d tracks %d vias' % (out, len(P['remove']), len(P['remove_vias']),
                                                                       len(P['tracks']), len(P['vias'])))
