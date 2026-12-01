import sys
sys.path.insert(0, '..')
import post_apply as pa
O = pa.ole('C:/Users/tambe/Documents/Electronics/Zulu_A7/Asar_feather/Rev_2/Asar_feather.PrjPcb/asar_feather.PcbDoc')
idx = {}
for i, c in enumerate(O['comps']):
    idx[i] = c.get('SOURCEDESIGNATOR')
for b in O['bodies']:
    r = idx.get(b['comp'])
    if r in ('R135', 'R136', 'R83', 'R4'):
        xs=[p[0] for p in b['pts']]; ys=[p[1] for p in b['pts']]
        print(r, b['props'].get('V7_LAYER'), b['props'].get('OVERALLHEIGHT'), b['props'].get('BODYPROJECTION'), round(min(xs),4), round(min(ys),4), round(max(xs),4), round(max(ys),4), len(b['pts']))
for i,c in enumerate(O['comps']):
    if c.get('SOURCEDESIGNATOR') in ('R135','R136'): print(c.get('SOURCEDESIGNATOR'), c.get('X'), c.get('Y'), c.get('ROTATION'), c.get('PRIMITIVELOCK'), c.get('LOCKED'))
    if c.get('SOURCEDESIGNATOR')=='U3': print('U3', {k:c.get(k) for k in ('PRIMITIVELOCK','LOCKED','PATTERN','ROTATION')})
