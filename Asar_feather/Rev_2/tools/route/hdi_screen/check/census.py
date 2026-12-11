import sys, os
sys.dont_write_bytecode = True
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from collections import Counter, defaultdict
import myread as R
B = R.load(sys.argv[1])
V = B['vias']
SPN = {(0,5):'Top-Bot',(0,1):'Top-L2',(1,2):'L2-L3',(2,3):'L3-L4',(3,4):'L4-L5',(4,5):'L5-Bot'}
c = Counter(SPN.get((v['lo'],v['hi']), str((v['lo'],v['hi']))) for v in V)
print('vias', len(V), dict(c))
print('by span/hole/land', sorted(Counter((SPN.get((v['lo'],v['hi'])), round(v['h'],3), round(v['d'],3)) for v in V).items()))
print('via mode byte74', Counter(v['mode'] for v in V))
# sites keyed by exact integer coordinates and net
hdi = [v for v in V if (v['lo'],v['hi']) != (0,5)]
sites_int = defaultdict(list)
for v in hdi: sites_int[(v['net'], v['ix'], v['iy'])].append(v)
xy_int = defaultdict(set)
for v in hdi: xy_int[(v['ix'], v['iy'])].add(v['net'])
print('HDI vias', len(hdi), 'sites (net,int xy)', len(sites_int), 'distinct int xy', len(xy_int), 'xy with >1 net', sum(1 for s in xy_int.values() if len(s) > 1))
print('weights', sorted(Counter(len(s) for s in sites_int.values()).items()))
# any duplicate span at one site?
dup = [k for k, s in sites_int.items() if len(s) != len(set((v['lo'],v['hi']) for v in s))]
print('sites with a duplicated span', len(dup), dup[:5])
# near-coincident distinct sites (would be split stacks): same net, centre distance < 0.005 but different int xy
keys = list(sites_int)
import math
near_same = []; near_diff = []
grid = defaultdict(list)
for k in keys: grid[(int(k[1]*R.U/0.5), int(k[2]*R.U/0.5))].append(k)
for k in keys:
    gx, gy = int(k[1]*R.U/0.5), int(k[2]*R.U/0.5)
    for dx in (-1,0,1):
        for dy in (-1,0,1):
            for k2 in grid.get((gx+dx, gy+dy), []):
                if k2 <= k: continue
                dd = math.hypot((k[1]-k2[1])*R.U, (k[2]-k2[2])*R.U)
                if dd < 0.01:
                    (near_same if k[0] == k2[0] else near_diff).append((k, k2, dd))
print('distinct sites < 0.01 mm apart: same net', len(near_same), near_same[:5], 'diff net', len(near_diff), near_diff[:5])
# through vias sharing an xy with an HDI site
th = {(v['ix'], v['iy']) for v in V if (v['lo'],v['hi']) == (0,5)}
print('through at an HDI xy', len(th & set(xy_int)))
# interfaces
ifc = Counter()
for k, s in sites_int.items():
    sp = set(SPN[(v['lo'],v['hi'])] for v in s)
    ifc['T12/23'] += {'Top-L2','L2-L3'} <= sp
    ifc['23/34'] += {'L2-L3','L3-L4'} <= sp
    ifc['45/34'] += {'L4-L5','L3-L4'} <= sp
    ifc['45/56'] += {'L4-L5','L5-Bot'} <= sp
    ifc['coinc'] += {'L2-L3','L3-L4','L4-L5'} <= sp
    # check contiguity of stack
    ls = sorted((v['lo'],v['hi']) for v in s)
    ifc['noncontig'] += any(ls[j][1] != ls[j+1][0] for j in range(len(ls)-1))
print('interfaces', dict(ifc))
full = [k for k, s in sites_int.items() if len(s) == 5]
print('5-drill columns', [(k[0], round(k[1]*R.U,4), round(k[2]*R.U,4)) for k in full])
