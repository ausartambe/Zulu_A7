"""merge_layers.py START.json OUT.json TOP.json L3.json L4.json BOTTOM.json -- one board from four one-layer jobs ('-' = take START).
Vias and pads must equal START; tracks of other layers in a job file must equal START too, otherwise it says so and stops."""
# Asar Feather Rev 4 port (2026-12-23) of Zulu_A7_Fab_B/Rev_7/tools/route/human_route/merge_layers.py; tracks of the other layers (the five L5-VCC3V3 tracks) are kept from START
import json, sys
LY = ['Top Layer', 'L3-SIG', 'L4-SIG', 'Bottom Layer']
K = lambda t: (t['net'], t['layer'], round(t['w'], 4)) + tuple(sorted([(round(t['x1'], 4), round(t['y1'], 4)), (round(t['x2'], 4), round(t['y2'], 4))]))
V = lambda M: sorted((v['net'], round(v['x'], 4), round(v['y'], 4), v['size'], v['hole'], str(v['span'])) for v in M['vias'])
S = json.load(open(sys.argv[1])); out = []; bad = 0
for L, f in zip(LY, sys.argv[3:7]):
    M = S if f == '-' else json.load(open(f))
    if V(M) != V(S): print('vias differ from the start in', f); bad = 1
    for q in LY:
        if q != L and sorted(K(t) for t in M['tracks'] if t['layer'] == q) != sorted(K(t) for t in S['tracks'] if t['layer'] == q): print(f, 'also changed', q); bad = 1
    out += [t for t in M['tracks'] if t['layer'] == L]
out += [t for t in S['tracks'] if t['layer'] not in LY]          # Asar: the five L5-VCC3V3 tracks of the base ride along unchanged
if bad: sys.exit(1)
json.dump(dict(S, tracks=out), open(sys.argv[2], 'w')); print('merged', len(out), 'tracks')
