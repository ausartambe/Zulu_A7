"""Final design of the Molex X3 job (final2 = final with the fixes of its review): writes design.json and plan.json beside this file.   python -B build.py

Base = plan B (socket south, VU on one L3 trunk, no part moved).  Changes of the judge: USB5V0 lane north of the socket 0.60 instead of
0.20 mm, TDI under the socket on L3 instead of on the Top in front of it, three stacks at the output of U8 instead of two, five ground stacks
in the exposed pad of U8 instead of three, the VIN2 link to C160 0.80 mm wide with two laser pairs, YC 11.58, lasers clear of the pad edges.
Review fixes (final2): USB5V0 crosses the card mouth on L3, 1.10 mm wide, not on the Top (the housing is open there and the card runs
0.48 mm above the board); TDI on L4 there; second stacks at U8-11 (VIN3) and U8-25 (VBUS); VU band end (8.46, 11.66) so that the lasers of
C167 sit well inside it.
Everything is drawn as centre lines in board mm; copper that the socket displaces comes from conflicts.py.  See notes.md.
"""
import json
import math
import os
import sys

sys.dont_write_bytecode = True
HERE = os.path.dirname(os.path.abspath(__file__)).replace(chr(92), '/')
MX = os.path.dirname(HERE)
sys.path[:0] = [MX, MX + '/lib']
import conflicts as CF  # noqa: E402
import geo as G  # noqa: E402

XF, YC = 0.80, 11.58
T, L2, L3, L4, L5, B = G.STACK
W = 0.0762
with open(MX + '/model_base.json') as _f:
    M = json.load(_f)
rem_t, rem_v, tracks, vias = {}, {}, [], []


# ------------------------------------------------------------------------------------------------ helpers
def at(o, *pts):
    return any(math.hypot(o['x'] - x, o['y'] - y) < 0.004 for x, y in pts)


def ends(t, *pts):
    return any(math.hypot(t['x' + k] - x, t['y' + k] - y) < 0.004 for k in '12' for x, y in pts)


def rip(net, t=None, v=None):
    n = 0
    for o in M['tracks']:
        if t and o['net'] == net and t(o):
            rem_t[id(o)] = o
            n += 1
    for o in M['vias']:
        if v and o['net'] == net and v(o):
            rem_v[id(o)] = o
            n += 1
    assert n, 'nothing of %s matched' % net


def keep(net, pts, first=G.STACK):
    """take vias off the removal list again: those of `net` at `pts` whose first layer is in `first`"""
    for i in [i for i, o in rem_v.items() if o['net'] == net and at(o, *pts) and o['span'][0] in first]:
        del rem_v[i]


def run(net, layer, w, *pts):
    for a, b in zip(pts, pts[1:]):
        tracks.append({'net': net, 'layer': layer, 'w': w, 'x1': a[0], 'y1': a[1], 'x2': b[0], 'y2': b[1]})


def stack(net, a, b, *pts):
    """laser / buried steps from layer a down to layer b, one object per step"""
    for x, y in pts:
        for i in range(G.STACK.index(a), G.STACK.index(b)):
            core = G.STACK[i] == L3
            vias.append({'net': net, 'x': x, 'y': y, 'size': 0.27 if core else 0.30, 'hole': 0.15, 'from': G.STACK[i], 'to': G.STACK[i + 1]})


hi = lambda t: max(t['x1'], t['x2'])

# ------------------------------------------------------------------------------------------------ what stands in the way of the socket
way = CF.removal(M, CF.find(M, XF, YC)[0])
rem_t.update((id(o), o) for o in way['remove'])
rem_v.update((id(o), o) for o in way['remove_vias'])
keep('USB5V0', [(6.95, 8.8)], (L3, L4, L5))                                  # U8-25: only the two upper lasers leave
keep('VU', [(11.925, 9.3)], (L3, L4, L5))                                    # U8-11: the same
keep('GND', [(8.275, 8.275)], (L2, L3, L4, L5))                              # exposed pad: only the Top laser leaves
# supply copper that carries nothing (the USB5V0 loop south of the socket, VU leftovers west of x 13)
for t in CF.idle_supply(M, 'USB5V0') + [t for t in CF.idle_supply(M, 'VU') if not (t['layer'] == T and t['x1'] > 13)]:
    rem_t[id(t)] = t
rip('USB5V0', t=lambda t: t['layer'] == B and ends(t, (16.375, 7.275)), v=lambda v: at(v, (16.375, 7.275)))

# ------------------------------------------------------------------------------------------------ ground and 3V3 of X3, in the pads
stack('GND', T, L2, (1.65, 5.32), (2.60, 5.32), (1.90, 17.98), (3.40, 17.98), (12.50, 5.10), (14.40, 5.10), (12.50, 18.06), (14.40, 18.06),
      (2.20, 14.70), (14.665, 7.41))                                         # G1, G2, G3, G4 two each; 6; B
stack('VCC3V3', T, L5, (2.20, 12.50))                                        # contact 4
rip('GND', v=lambda v: at(v, (15.6, 18.1), (15.6, 17.2), (15.6, 12.4), (15.6, 11.5), (2.9, 19.25), (2.0, 19.25), (1.9, 6.1), (1.0, 6.1),
                          (5.1, 16.26)))                                     # pad ties of the 3M
rip('VCC3V3', v=lambda v: at(v, (5.1, 14.06)))

# ------------------------------------------------------------------------------------------------ ground of the Bottom parts
rip('GND', t=lambda t: t['layer'] == B and ends(t, (2.725, 11.725), (2.725, 11.975)), v=lambda v: at(v, (12.05, 8.5), (7.3, 4.675)))
# through vias under contacts or housing become L2..Bottom stacks, without a Top land: C147, R103, C161, C168, U7, C160, R116
stack('GND', L2, B, (2.325, 9.825), (3.10, 12.20), (4.275, 16.85), (6.275, 16.775), (8.575, 18.65), (7.30, 4.675), (12.05, 8.50))
# U8-27 (SEQ) and U8-10 (DVCC) are strapped to the exposed pad; their stacks, in the VU lane on L3, go.  Four new ones in the pad
rip('GND', t=lambda t: t['layer'] == B and ends(t, (6.4, 9.775), (11.2, 9.775)), v=lambda v: at(v, (6.4, 9.775), (11.2, 9.775)))
run('GND', B, 0.25, (6.70, 9.85), (7.60, 9.85))
run('GND', B, 0.25, (11.50, 9.85), (10.60, 9.85))
stack('GND', L2, B, (7.70, 8.20), (8.25, 9.05), (10.50, 8.20), (10.60, 10.17))

# ------------------------------------------------------------------------------------------------ VU: one 1.10 mm trunk on L3
rip('VU', t=lambda t: (t['layer'] == T and hi(t) < 12.9 and min(t['y1'], t['y2']) > 7.4) or
    (t['layer'] == B and ends(t, (7.025, 11.175), (8.475, 11.675), (12.875, 9.05), (13.425, 8.5))),
    v=lambda v: at(v, (5.325, 9.425), (5.85, 8.85), (7.025, 11.175), (8.475, 11.675), (12.875, 9.05)))
stack('VU', L3, B, (5.325, 9.425), (5.60, 9.10), (5.90, 8.79))               # U8-24, output of the PowerPath: the whole board current
stack('VU', L3, B, (6.85, 10.40))                                            # U8-28, U8-1
stack('VU', L3, B, (8.55, 11.66), (8.55, 12.10), (9.00, 11.83))              # C167-2, U8-5, U7
run('VU', L3, 1.1, (5.55, 9.15), (5.55, 9.65), (5.785, 9.885), (9.40, 9.885), (9.40, 7.45))        # to U8-18 (9.40, 7.45)
stack('VU', L3, B, (11.45, 9.30))
stack('USB5V0', L3, B, (6.50, 8.86))
run('VU', L3, 1.1, (9.40, 9.35), (12.00, 9.35))                              # to U8-11 and C148
run('VU', L3, 1.1, (9.12, 9.885), (9.12, 11.00), (8.46, 11.66))              # to U8-5 and C167
run('VU', B, 0.4, (9.10, 11.83), (8.55, 11.83))
run('VU', B, 0.4, (8.55, 11.66), (8.55, 12.10))
stack('VU', T, L3, (9.40, 7.02))                                             # second pair beside (9.40, 7.45)
run('VU', T, 0.4, (9.40, 7.45), (9.40, 7.02))                                # VIN2 straight to its capacitor C160, and on to X2-22
run('VU', T, 0.8, (9.40, 7.02), (9.40, 6.00))
run('VU', T, 0.4, (9.40, 6.00), (9.40, 5.75))

# ------------------------------------------------------------------------------------------------ USB5V0 on the Top, north and west
rip('USB5V0', t=lambda t: t['layer'] == T and (hi(t) < 8.2 or (hi(t) < 21.23 and min(t['y1'], t['y2']) > 19.05) or
                                               (ends(t, (21.225, 19.1)) and ends(t, (23.175, 21.05)))))
run('USB5V0', T, 0.4, (23.175, 21.05), (21.525, 19.40))
run('USB5V0', T, 0.6, (21.525, 19.40), (2.00, 19.40))
run('USB5V0', T, 0.6, (2.00, 19.40), (1.35, 19.40))
stack('USB5V0', T, L3, (1.35, 19.40), (1.95, 19.40), (2.55, 19.40))                # 0.60 apart: 0.12 mm webs in the L2 pour
run('USB5V0', L3, 1.1, (2.55, 19.40), (1.35, 19.40), (1.35, 9.30), (2.15, 8.50), (4.30, 8.50), (5.18, 7.62), (5.90, 7.62))
rip('USB5V0', v=lambda v: at(v, (5.90, 7.25)) and v['span'][0] in (T, L2))
run('USB5V0', L3, 1.1, (5.90, 7.25), (5.90, 7.62), (6.95, 8.67))             # on to U8-25

# ------------------------------------------------------------------------------------------------ TDI: L3 from the through pad JP4-1
rip('TDI', t=lambda t: t['layer'] == T and hi(t) < 8.6)
run('TDI', L4, W, (1.26, 21.00), (1.26, 4.75), (2.06, 3.95), (6.05, 3.95), (6.40, 4.30), (6.40, 4.60))
stack('TDI', T, L4, (6.40, 4.60))
run('TDI', T, W, (6.40, 4.60), (8.575, 4.60))

# ------------------------------------------------------------------------------------------------ what the signals give up
EAST = {'SD-CLK': 16.7, 'SD-CMD': 17.51, 'SD-DAT0': 16.13, 'SD-DAT1': 11.46, 'SD-DAT2': 17.06, 'SD-DAT3': 17.16, 'PWR_CHRG': 16.21,
        'LD4_A': 17.9}                                                       # the base copper west of this x is drawn anew
STAY = {'SD-CMD': [(10.1, 20.55)], 'SD-DAT0': [(11.05, 16.0)], 'SD-DAT1': [(11.45, 19.1)], 'PWR_CHRG': [(7.925, 7.475)],
        'LD4_A': [(3.7, 13.825)]}
for n, x in EAST.items():
    rip(n, t=lambda t: hi(t) <= x and (t['layer'] != B or n == 'SD-DAT2') and not (n == 'SD-CMD' and min(t['y1'], t['y2']) < 9.9),
        v=lambda v: v['x'] < x and not at(v, *STAY.get(n, [])))
rip('SD-DAT0', v=lambda v: at(v, (11.05, 16.0)) and v['span'][0] == L3)      # its buried step is drawn again below
rip('PWR_CHRG', v=lambda v: at(v, (7.925, 7.475)) and v['span'][0] in (T, L2, L3))
# dead end of SD-DAT0 on the base: Bottom (24.725, 16.85) to a laser at (23.85, 18.40) that reaches nothing
rip('SD-DAT0', t=lambda t: t['layer'] == B and ends(t, (24.725, 18.3), (23.95, 18.3)), v=lambda v: at(v, (23.85, 18.40)))

# ------------------------------------------------------------------------------------------------ SD lines: L3 from the contact pads
stack('SD-CLK', T, L3, (2.50, 13.60))
run('SD-CLK', L3, W, (2.50, 13.60), (3.25, 12.85), (5.55, 12.85))
stack('SD-CLK', L3, L4, (5.55, 12.85), (7.90, 12.85), (15.72, 10.28))
run('SD-CLK', L4, W, (5.55, 12.85), (7.90, 12.85))                           # below DAT2 and DAT3
run('SD-CLK', L3, W, (7.90, 12.85), (13.15, 12.85), (15.72, 10.28))
run('SD-CLK', L4, W, (15.72, 10.28), (16.455, 10.28), (16.625, 10.45))

stack('SD-CMD', T, L3, (2.50, 11.40))
run('SD-CMD', L3, W, (2.50, 11.40), (4.65, 11.40), (10.30, 17.05), (10.85, 17.05), (11.475, 16.425), (11.475, 16.025), (17.50, 10.00))
run('SD-CMD', L3, W, (10.30, 17.05), (10.10, 17.25), (10.10, 20.55))         # branch to the pull-up R35

stack('SD-DAT0', T, L3, (2.50, 15.80))
run('SD-DAT0', L3, W, (2.50, 15.80), (8.25, 15.80), (8.90, 16.45))
stack('SD-DAT0', L3, L4, (8.90, 16.45), (11.05, 16.00), (15.55, 11.10))
run('SD-DAT0', L4, W, (8.90, 16.45), (10.525, 16.45), (10.975, 16.00), (11.05, 16.00))             # below LD4_A, CMD, DAT3, DAT2
run('SD-DAT0', L3, W, (11.05, 16.00), (11.05, 15.60), (15.55, 11.10))
run('SD-DAT0', L4, W, (15.55, 11.10), (16.125, 10.525))

stack('SD-DAT1', T, L3, (2.50, 16.90))
run('SD-DAT1', L3, W, (2.50, 16.90), (4.70, 19.10), (9.75, 19.10))
stack('SD-DAT1', L3, L4, (9.75, 19.10))
run('SD-DAT1', L4, W, (9.75, 19.10), (11.45, 19.10))

stack('SD-DAT2', T, L3, (2.50, 9.40))
run('SD-DAT2', L3, W, (2.50, 9.40), (4.00, 9.40), (11.00, 16.40))
stack('SD-DAT2', L3, L4, (11.00, 16.40), (16.60, 15.50), (16.70, 16.38))
run('SD-DAT2', L4, W, (11.00, 16.40), (13.225, 18.625), (13.625, 18.625), (15.90, 16.35), (15.90, 16.15), (16.55, 15.50), (16.60, 15.50))
stack('SD-DAT2', L4, B, (13.50, 18.625))                                     # in R34-3: the pull-up sits on the line, no branch
run('SD-DAT2', L3, W, (16.60, 15.50), (16.60, 16.28), (16.70, 16.38))        # below FPGA-TCK
run('SD-DAT2', L4, W, (16.70, 16.38), (16.73, 16.38), (17.05, 16.70))

stack('SD-DAT3', T, L3, (2.50, 10.30))
run('SD-DAT3', L3, W, (2.50, 10.30), (4.30, 10.30), (10.75, 16.75))
stack('SD-DAT3', L3, L4, (10.75, 16.75))
run('SD-DAT3', L4, W, (10.75, 16.75), (12.80, 18.80), (12.92, 18.92), (13.78, 18.92), (16.20, 16.50), (16.425, 16.50), (16.975, 17.05),
    (17.15, 17.05))
stack('SD-DAT3', L4, B, (12.80, 18.80))
run('SD-DAT3', B, W, (12.80, 18.80), (12.80, 19.00), (13.20, 19.40))         # 1.1 mm to the pull-up R34-4

# ------------------------------------------------------------------------------------------------ charger status, LED
run('PWR_CHRG', L4, W, (7.925, 7.475), (9.45, 9.00), (12.50, 9.00), (14.575, 11.075), (14.575, 15.375), (15.50, 16.30))
stack('PWR_CHRG', L4, B, (15.50, 16.30), (16.05, 17.80))
run('PWR_CHRG', B, W, (15.50, 16.30), (15.95, 16.75), (15.95, 17.70), (16.05, 17.80))              # below DAT2 and DAT3
run('PWR_CHRG', L4, W, (16.05, 17.80), (16.05, 17.25), (16.20, 17.10))

run('LD4_A', L3, W, (3.70, 13.825), (6.675, 13.825), (9.60, 16.75))
stack('LD4_A', L3, L4, (9.60, 16.75), (10.95, 17.35))
run('LD4_A', L4, W, (9.60, 16.75), (10.35, 16.75), (10.95, 17.35))           # below SD-CMD
run('LD4_A', L3, W, (10.95, 17.35), (14.55, 17.35), (14.65, 17.25))
stack('LD4_A', T, L3, (14.65, 17.25))
run('LD4_A', T, W, (14.65, 17.25), (17.875, 17.25))


# ------------------------------------------------------------------------------------------------ output
def main():
    gone = {G.tk(t) for t in rem_t.values()}
    R = [t for t in M['tracks'] if G.tk(t) in gone]                          # every copy of a duplicate
    V, A, N = list(rem_v.values()), list(tracks), list(vias)
    st = {G.tk(t) for t in R} & {G.tk(t) for t in A}                         # taken away and drawn again at the same place: leave it
    sv = {G.vk(v) for v in V} & {G.vk(v) for v in N}
    R, A = [t for t in R if G.tk(t) not in st], [t for t in A if G.tk(t) not in st]
    V, N = [v for v in V if G.vk(v) not in sv], [v for v in N if G.vk(v) not in sv]
    with open(HERE + '/design.json', 'w', newline='\n') as f:
        json.dump({'xf': XF, 'yc': YC, 'moves': {}, 'note': 'final2: plan B with the changes of the judge and of the reviews, see notes.md'}, f, indent=1)
    with open(HERE + '/plan.json', 'w', newline='\n') as f:
        json.dump({'remove': R, 'remove_vias': V, 'tracks': A, 'vias': N}, f, indent=0)
    print('remove %d tracks %d vias, add %d tracks %d vias; unchanged %d tracks %d vias' % (len(R), len(V), len(A), len(N), len(st), len(sv)))


if __name__ == '__main__':
    main()
