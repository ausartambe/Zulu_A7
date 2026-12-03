"""Verifier step 1: the plan applies exactly. Own code; reads the designer's outputs only."""
import json, copy, collections, hashlib
H='..'
S=json.load(open(H+'/../model_base.json'))
PL=json.load(open(H+'/plan.json'))
PA=json.load(open(H+'/parts.json'))
MP=json.load(open(H+'/model_parts.json'))
P=json.load(open(H+'/model_placed.json'))
STACK=['Top Layer','L2-GND','L3-SIG','L4-SIG','L5-VCC3V3','Bottom Layer']
def key(o): return json.dumps(o,sort_keys=True)
fails=[]
# 1a each removal exactly once (exact dict equality, as emit_copper would see it)
ct=collections.Counter(key(t) for t in S['tracks'])
for t in PL['remove']:
    n=ct[key(t)]
    if n!=1: fails.append('remove track found %d times: %s'%(n,t))
cv=collections.Counter(key(v) for v in S['vias'])
for v in PL['remove_vias']:
    n=cv[key(v)]
    if n!=1: fails.append('remove via found %d times: %s'%(n,v))
# duplicates inside the plan
if len(set(map(key,PL['remove'])))!=len(PL['remove']): fails.append('duplicate removes')
if len(set(map(key,PL['remove_vias'])))!=len(PL['remove_vias']): fails.append('duplicate via removes')
print('removals: %d tracks, %d vias checked'%(len(PL['remove']),len(PL['remove_vias'])))
# 1b parts 'from' pads == base
for rec in PA:
    bp={p['pad']:p for p in S['pads'] if p['ref']==rec['ref']}
    for pn,(x,y) in rec['from']['pads'].items():
        p=bp[pn]
        if abs(p['x']-x)>1e-6 or abs(p['y']-y)>1e-6: fails.append('%s-%s from mismatch'%(rec['ref'],pn))
        if rec['nets'][pn]!=p['net']: fails.append('%s-%s net mismatch'%(rec['ref'],pn))
        if p['layers']!=[rec['from']['layer']+' Layer']: fails.append('%s-%s from layer mismatch'%(rec['ref'],pn))
    if set(bp)!=set(rec['from']['pads']): fails.append('%s pad set mismatch %s'%(rec['ref'],sorted(bp)))
    # pad pitch preserved
    a=rec['from']['pads']; b=rec['to']['pads']
    import math
    da=math.dist(a['1'],a['2']); db=math.dist(b['1'],b['2'])
    if abs(da-db)>1e-6: fails.append('%s pitch changed %.4f -> %.4f'%(rec['ref'],da,db))
print('parts:', [(r['ref'],r['from']['rot'],r['to']) for r in PA])
# 1c rebuild model_parts and model_placed myself
M=copy.deepcopy(S)
for rec in PA:
    for p in M['pads']:
        if p['ref']==rec['ref']:
            x,y=rec['to']['pads'][p['pad']]
            rot=rec['to']['rot']
            # R0402 pad 0.70 along the part axis x 0.90 across
            along,across=sorted((p['w'],p['h']))
            if rot%180==0: p['w'],p['h']=along,across
            else: p['w'],p['h']=across,along
            p['x'],p['y']=x,y
            p['layers']=[rec['to']['layer']+' Layer']
c1=collections.Counter(key(p) for p in M['pads']); c2=collections.Counter(key(p) for p in MP['pads'])
if c1!=c2: fails.append('model_parts pads differ: %s / %s'%(list((c1-c2).items())[:3],list((c2-c1).items())[:3]))
for k in ('tracks','vias','planes','board'):
    if key(MP[k])!=key(S[k]) : fails.append('model_parts %s differs from base'%k)
Q=copy.deepcopy(M)
rt=collections.Counter(key(t) for t in PL['remove'])
Q['tracks']=[t for t in Q['tracks'] if not rt[key(t)]]+[dict(t) for t in PL['tracks']]
rv=collections.Counter(key(v) for v in PL['remove_vias'])
Q['vias']=[v for v in Q['vias'] if not rv[key(v)]]
for v in PL['vias']:
    i0,i1=sorted((STACK.index(v['from']),STACK.index(v['to'])))
    Q['vias'].append(dict(net=v['net'],x=v['x'],y=v['y'],size=v['size'],hole=v['hole'],span=STACK[i0:i1+1]))
for k in ('pads','tracks','vias'):
    a=collections.Counter(key(o) for o in Q[k]); b=collections.Counter(key(o) for o in P[k])
    if a!=b: fails.append('model_placed %s differs: mine-not-theirs %s theirs-not-mine %s'%(k,list((a-b).items())[:3],list((b-a).items())[:3]))
print('counts base t/v/p', len(S['tracks']),len(S['vias']),len(S['pads']),' placed', len(P['tracks']),len(P['vias']),len(P['pads']))
# 1d new track keys: no zero-length, width as the net already uses
for t in PL['tracks']:
    if abs(t['x1']-t['x2'])<1e-9 and abs(t['y1']-t['y2'])<1e-9: fails.append('zero-length track %s'%t)
    ws=collections.Counter(round(u['w'],4) for u in S['tracks'] if u['net']==t['net'])
    if round(t['w'],4) not in ws: fails.append('width %.4f not used by %s (uses %s)'%(t['w'],t['net'],dict(ws)))
json.dump(Q,open('model_placed_mine.json','w'))
print('FAILS:' if fails else 'STEP1 PASS'); [print('  ',f) for f in fails]
