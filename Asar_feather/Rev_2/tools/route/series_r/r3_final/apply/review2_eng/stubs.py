import json, math, collections
M=json.load(open('model_now.json'))
P=json.load(open('../../parts.json'))
print(json.dumps(P[0])[:400])
bynet=collections.defaultdict(lambda:{'t':[],'v':[],'p':[]})
for t in M['tracks']: bynet[t['net']]['t'].append(t)
for v in M['vias']: bynet[v['net']]['v'].append(v)
for p in M['pads']: bynet[p['net']]['p'].append(p)
for b in range(16):
    n='SDRAM-D%d'%b; d=bynet[n]
    L=sum(math.hypot(t['x2']-t['x1'],t['y2']-t['y1']) for t in d['t'])
    lay=collections.Counter(t['layer'] for t in d['t'])
    print(n,'pads',[(p['ref'],p['pad'],p['x'],p['y']) for p in d['p']],'trk %.2f mm'%L,dict(lay),'vias',[(v['x'],v['y'],v['span'][0][:3]+'-'+v['span'][-1][:3]) for v in d['v']])
