import json, collections
R3='C:/Users/tambe/Documents/Electronics/Zulu_A7/Asar_feather/Rev_2/tools/route/series_r/r3_final/'
S=json.load(open(R3+'apply/out/model_saved_ea45bf14.json'))
P=json.load(open(R3+'model_placed.json'))
def kt(t):
    a=(round(t['x1'],3),round(t['y1'],3)); b=(round(t['x2'],3),round(t['y2'],3))
    return (t['net'],t['layer'],round(t['w'],4))+tuple(sorted([a,b]))
def kv(v): return (v['net'],round(v['x'],3),round(v['y'],3),round(v['size'],3),round(v['hole'],3),tuple(v['span']))
def kp(p): return (p['ref'],p['pad'],p['net'],round(p['x'],3),round(p['y'],3),round(p['w'],3),round(p['h'],3))
for name,f in (('tracks',kt),('vias',kv),('pads',kp)):
    a=collections.Counter(map(f,S[name])); b=collections.Counter(map(f,P[name]))
    print(name,len(S[name]),len(P[name]),'saved-placed',sum((a-b).values()),'placed-saved',sum((b-a).values()))
    for x in list((a-b).elements())[:8]: print('  S+',x)
    for x in list((b-a).elements())[:8]: print('  P+',x)
print(P.keys(), P['board'], S['board'])
