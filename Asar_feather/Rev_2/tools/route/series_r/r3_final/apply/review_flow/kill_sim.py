import json, collections
S = json.load(open('out/model_saved_6169774b.json'))
E = json.load(open('../plan_emit.json'))
print(E.keys())
rem = E['remove']; remv = E['remove_vias']
print(len(rem), len(remv), rem[0], remv[0])
T = 0.002
def m(a,b): return abs(a-b) < T
hits = collections.Counter(); multi = 0; total = 0
for i, t in enumerate(S['tracks']):
    n = 0
    for r in rem:
        if r['net']==t['net'] and r['layer']==t['layer'] and m(r['w'],t['w']) and (
            (m(r['x1'],t['x1']) and m(r['y1'],t['y1']) and m(r['x2'],t['x2']) and m(r['y2'],t['y2'])) or
            (m(r['x1'],t['x2']) and m(r['y1'],t['y2']) and m(r['x2'],t['x1']) and m(r['y2'],t['y1']))):
            n += 1
    total += n
    if n > 1: multi += 1
print('track Kill.Add total', total, 'tracks matched >1 lines', multi)
tv = 0; vm = 0
for v in S['vias']:
    hit = any(r['net']==v['net'] and m(r['hole'],v['hole']) and m(r['x'],v['x']) and m(r['y'],v['y']) and tuple(r['span'][::len(r['span'])-1] if len(r['span'])>1 else r['span']*2)==(v['span'][0],v['span'][-1]) for r in remv)
    tv += hit
print('via kills', tv)
# vias matched with hole only but differing size
for r in remv:
    c = [v for v in S['vias'] if v['net']==r['net'] and m(v['x'],r['x']) and m(v['y'],r['y']) and v['span'][0]==r['span'][0] and v['span'][-1]==r['span'][-1]]
    if len(c)!=1: print('via entry matches', len(c), r)
