import sys, os
sys.dont_write_bytecode = True
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from collections import Counter
import myread as R
B = R.load(sys.argv[1])
CU = ('Top','L2','L3','L4','L5','Bot')
print('tracks by (layer,kflag,inpoly)', sorted(Counter((t['layer'], t['kflag'], t['poly'] != -1) for t in B['tracks']).items(), key=str))
print('arcs by (layer,kflag,inpoly)', sorted(Counter((a['layer'], a['kflag'], a['poly'] != -1) for a in B['arcs']).items(), key=str))
print('fills', [(f['layer'], f['kflag'], f['net'], [round(c,3) for c in f['box']], f['rot']) for f in B['fills']])
print('regions', sorted(Counter((r['stream'][:5], r['layer'], r['kflag'], r['poly'] != -1, r['comp'] != -1, r['kind'], r['iskeepout']) for r in B['regions']).items(), key=str))
print('texts by layer', Counter(t['layer'] for t in B['texts']))
P = B['pads']
print('pads', len(P), 'layers', Counter(p['layer'] for p in P))
print('pad main shapes (layer, top,mid,bot shape)', Counter((p['layer'], p['top'][2], p['mid'][2], p['bot'][2]) for p in P))
print('pad s6 lens', Counter(p['s6len'] for p in P), 'pad mode', Counter(p['mode'] for p in P))
alt = Counter()
for p in P:
    if 'alt' in p:
        alt[(p['ref'] if p['alt'][0] == 9 or p['alt'][31] == 9 else '-', p['alt'][0], p['alt'][31], p['cr'][0], p['cr'][31], p['holeshape'])] += 1
print('alt shapes (ref if rr, altTop, altBot, crTop, crBot, holeshape)', sorted(alt.items(), key=str))
# non-square shape-1 SMD pads (obround) per ref
ob = Counter(p['ref'] for p in P if p['hole'] == 0 and p['top'][2] == 1 and abs(p['top'][0] - p['top'][1]) > 1e-6)
print('obround SMD pads', ob)
oc = Counter(p['ref'] for p in P if p['top'][2] == 3 or p['bot'][2] == 3)
print('octagonal pads', oc)
hp = [p for p in P if p['hole'] > 0]
print('hole pads', Counter((p['ref'], p['name'], round(p['hole'],3), round(p['top'][0],3), round(p['mid'][0],3), p['net'] is None, p['plated'], p.get('holeshape'), round(p.get('slot',0),3)) for p in hp))
# Bottom-side pad sizes when layer is Bot
bp = [p for p in P if p['layer'] == 'Bot']
print('bottom pads', len(bp), 'with bot size 0', sum(1 for p in bp if p['bot'][0] == 0))
