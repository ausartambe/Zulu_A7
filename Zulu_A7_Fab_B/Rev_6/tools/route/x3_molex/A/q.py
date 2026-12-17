import json,sys
m=json.load(open(sys.argv[1])); net=sys.argv[2]
for p in m['pads']:
    if p['net']==net: print('pad',p['ref'],p['pad'],round(p['x'],3),round(p['y'],3),p['w'],p['h'],p['layers'],p['drill'])
for t in sorted(m['tracks'],key=lambda t:(t['layer'],t['x1'])):
    if t['net']==net: print('t',t['layer'][:3],t['w'],t['x1'],t['y1'],t['x2'],t['y2'])
for v in m['vias']:
    if v['net']==net: print('v',v['x'],v['y'],v['size'],[s[:2] for s in (v['span'][0],v['span'][-1])])
