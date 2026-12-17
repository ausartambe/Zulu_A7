import json,sys,math
for f in sys.argv[1:]:
    P=json.load(open(f)); print('==',f)
    for n in sorted({t['net'] for t in P['tracks']}):
        L={}
        for t in P['tracks']:
            if t['net']==n: L[t['layer']]=L.get(t['layer'],0)+math.hypot(t['x1']-t['x2'],t['y1']-t['y2'])
        v={}
        for q in P['vias']:
            if q['net']==n: v.setdefault((q['x'],q['y']),[]).append(q['from'][:2]+q['to'][:2])
        print(n,{k[:3]:round(x,1) for k,x in L.items()},'tot',round(sum(L.values()),1),'vias',sum(map(len,v.values())),v)
