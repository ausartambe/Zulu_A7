import sys, os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import post_apply as P
O = P.ole(P.DEFAULT_PCB)
idx = {i: c['SOURCEDESIGNATOR'] for i, c in enumerate(O['comps'])}
C = {c['SOURCEDESIGNATOR']: c for c in O['comps']}
for b in O['bodies']:
    r = idx.get(b['comp'])
    if r in ('R135', 'R136', 'R83', 'R6'):
        xs=[p[0] for p in b['pts']]; ys=[p[1] for p in b['pts']]
        print(r, C[r].get('PATTERN'), C[r].get('ROTATION'), (round(P.mil(C[r]['X'])-O['ox'],4), round(P.mil(C[r]['Y'])-O['oy'],4)),
              'box', [round(v,4) for v in (min(xs),min(ys),max(xs),max(ys))],
              {k: b['props'].get(k) for k in ('V7_LAYER','BODYPROJECTION','OVERALLHEIGHT','STANDOFFHEIGHT','MODELTYPE','IDENTIFIER')})
