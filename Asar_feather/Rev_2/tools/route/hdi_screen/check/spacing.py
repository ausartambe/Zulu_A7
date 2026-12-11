# via-spacing breakdown done order-independently, plus the per-span floor and staggered pairs (read-only)
import sys, os, math, json
sys.dont_write_bytecode = True
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from collections import Counter, defaultdict
import myread as R
B = R.load(sys.argv[1]); H2H = float(sys.argv[2]) if len(sys.argv) > 2 else 0.24
V = B['vias']; MIL = 0.0254
cls = {kv.get('NAME'): {kv[k] for k in kv if k[:1] == 'M' and k[1:].isdigit()} for kv in B['classes'] if kv.get('KIND') == '0'}
SDRAM = cls['SDRAM_DATA'] | cls['SDRAM_ADDR'] | cls['SDRAM_CTRL']
SPN = {(0,1):'Top-L2',(1,2):'L2-L3',(2,3):'L3-L4',(3,4):'L4-L5',(4,5):'L5-Bot',(0,5):'Top-Bot'}
def gov(a, b, L):
    if L in (2, 3):
        if 'SDRAM-CLK' in (a, b): return 0.19999959999999997
        if a in SDRAM or b in SDRAM: return 0.0999998
    return 0.0762
sites = defaultdict(list)
for k, v in enumerate(V):
    if (v['lo'], v['hi']) != (0, 5): sites[(v['net'], v['ix'], v['iy'])].append(k)
stat = Counter(); floor = Counter(); blockspan = Counter(); floor_hole = Counter()
for key, own in sites.items():
    net, x, y = key[0], key[1]*R.U, key[2]*R.U
    hole_bad, land_bad = [], []
    for k, v in enumerate(V):
        if k in own: continue
        dc = math.hypot(v['x']-x, v['y']-y)
        if dc > 1.2: continue
        if dc - 0.1 - v['h']/2 < H2H - 1e-6: hole_bad.append(v)
        if v['net'] != net:
            need = max(gov(net, v['net'], L) for L in range(v['lo'], v['hi']+1))
            if dc - 0.175 - v['d']/2 < need - 1e-6: land_bad.append(v)
    if not hole_bad and not land_bad: continue
    stat['via-spacing'] += 1
    stat['any hole'] += bool(hole_bad)
    stat['any land'] += bool(land_bad)
    stat['land only'] += (not hole_bad)
    stat['hole only'] += (not land_bad)
    same = [v for v in hole_bad if v['net'] == net]
    stat['a same-net via breaks the hole rule'] += bool(same)
    stat['ONLY same-net vias block (no land fail)'] += bool(same) and len(same) == len(hole_bad) and not land_bad
    for v in hole_bad + land_bad: blockspan[SPN[(v['lo'], v['hi'])]] += 0
    for s in set(SPN[(v['lo'], v['hi'])] for v in hole_bad + land_bad): blockspan[s] += 1
    for k in own: floor[SPN[(V[k]['lo'], V[k]['hi'])]] += 1
print('H2H', H2H, dict(stat))
print('sites per blocking span (a site can count in several)', dict(blockspan))
print('floor: vias at via-spacing-failing sites per span', dict(floor))
# staggered pairs: same net, different XY, spans share a layer, centres within 0.60
keys = list(sites); st = 0
bynet = defaultdict(list)
for k in keys: bynet[k[0]].append(k)
for net, ks in bynet.items():
    for i in range(len(ks)):
        for j in range(i+1, len(ks)):
            a, b = ks[i], ks[j]
            if math.hypot((a[1]-b[1])*R.U, (a[2]-b[2])*R.U) > 0.60: continue
            la = set(L for k in sites[a] for L in range(V[k]['lo'], V[k]['hi']+1))
            lb = set(L for k in sites[b] for L in range(V[k]['lo'], V[k]['hi']+1))
            st += bool(la & lb)
print('staggered pairs within 0.60 sharing a layer', st)
