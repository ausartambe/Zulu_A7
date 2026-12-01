"""What uniform SolderMaskExpansion_SeriesR value (R130 + R133) still clears the 0.10 sliver on every pair touching
R130 / R133, with the corrected (sharp-rect) mask geometry. Read only."""
import json, os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import mask_gate as G
M = json.load(open(os.path.join(G.HERE, '..', '..', 'model_placed.json')))
base, sliver = G.mask_rules(G.read_rules(G.PCB), drop=('SolderMaskExpansion_SeriesR',))
truth = G.load_truth(G.TRUTH)
for e in (0.025, 0.030, 0.035, 0.036, 0.037, 0.040, 0.050):
    exp = [(0, {'R130', 'R133'}, e)] + base
    pads = [G.Pad(p, 'T', truth, exp) for p in M['pads'] if 'Top Layer' in (p['layers'] or [])]
    worst = min((G.rr_gap(P, P.mk, Q, Q.mk), P.name, Q.name) for P in pads if P.ref in ('R130', 'R133')
                for Q in pads if Q.p is not P.p and abs(P.x - Q.x) < 2 and abs(P.y - Q.y) < 2)
    print('e %.3f: worst web %.4f %s vs %s -> %s' % (e, worst[0], worst[1], worst[2], 'ok' if worst[0] >= sliver - 1e-9 else 'SLIVER'))
