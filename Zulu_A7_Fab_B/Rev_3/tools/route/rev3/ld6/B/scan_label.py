"""scan_label.py (optional dot override: ... x0 y0 x1 y1 step dotx doty) -- search spots for the free "LD6" Top Overlay label with the gate's own silk model (read-only).

    python -B scan_label.py <gate_out_dir> [x0 y0 x1 y1 step]

Uses <gate_out_dir>/geom_res.json (geom.py on the gate's result model) with the PcbDoc Rules6 mask of the moved pads
(silk_ld6.patch_pcb / set_mask), the dot riding with LD6, then for every anchor and rotation (0/90/180/270) runs
silk_ld6.label_report and keeps spots with no gap below 0.254 on either metric, no body overlap and <= 1.00 mm from
LD6's body.  Prints the best spots (largest worst gap).
"""
import copy
import json
import sys

sys.dont_write_bytecode = True
sys.path.insert(0, 'C:/Users/tambe/Documents/Electronics/Zulu_A7/Zulu_A7_Fab_B/Rev_3/tools/route/rev3/ld6/harness')
import ld6lib as L  # noqa: E402
import silk_ld6 as SK  # noqa: E402

d = sys.argv[1]
x0, y0, x1, y1, st = [float(v) for v in sys.argv[2:7]] if len(sys.argv) > 6 else (22.0, 18.5, 31.5, 24.5, 0.05)
DOT = {'x': float(sys.argv[7]), 'y': float(sys.argv[8])} if len(sys.argv) > 8 else None
Bc = json.load(open(L.CURRENT))
Res = json.load(open(d + '/result_model.json'))
cur, new = L.derive(Bc), L.derive(Res)
P0 = SK.SL.read_pcb(L.PCB)
Pn = SK.patch_pcb(P0, cur, new)
G = json.load(open(d + '/geom_res.json'))
for p in G['pads']:
    p['cu'] = [p['x'] - p['w'] / 2, p['y'] - p['h'] / 2, p['x'] + p['w'] / 2, p['y'] + p['h'] / 2]
SK.set_mask(G, Pn)
info = SK.apply_moves(G, cur, new, None, DOT)
print('dot', SK.dot_report(G, 0.2))
idx = info['label_idx']
lab = [t for t in G['texts'] if t['kind'] == 'free' and t['text'] == 'LD6' and t['layer'] == L.TOP][0]
ok = []
n = 0
y = y0
while y <= y1 + 1e-9:
    x = x0
    while x <= x1 + 1e-9:
        for rot in (0.0, 90.0, 180.0, 270.0):
            lab['x'], lab['y'], lab['rot'] = round(x, 4), round(y, 4), rot
            r = SK.label_report(G, idx)
            n += 1
            if r['below_rule_copper'] or r['below_rule_opening'] or r['over_body']:
                continue
            g = r['gap_to_LD6_body']
            if g is None or g > 1.0:
                continue
            w = min(r['worst_copper'][0], r['worst_opening'][0])
            ok.append((round(w, 4), round(x, 4), round(y, 4), rot, g, r['worst_opening'][1], r['nearest_parts'][:2], r['ink_box']))
        x += st
    y += st
ok.sort(key=lambda r: -r[0])
print('tried %d, ok %d' % (n, len(ok)))
for r in ok[:25]:
    print(r)
