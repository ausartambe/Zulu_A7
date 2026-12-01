import sys, json, copy, io, contextlib, os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import post_apply as P
R3 = P.R3
F = P.ld(os.path.join(R3, 'model_placed.json'))
plan = P.ld(os.path.join(R3, 'plan_emit.json'))
def verdict(S):
    buf = io.StringIO()
    with contextlib.redirect_stdout(buf):
        out = P.copper(S, F, plan)
    ok = all(not m and not e for m, e in out.values())
    return ok, buf.getvalue()
base = copy.deepcopy(F)
print('identity:', verdict(base)[0])
cases = {}
S = copy.deepcopy(F); p = next(p for p in S['pads'] if p['ref']=='R127' and p['pad']=='1'); p['x'] += 0.01; cases['R127-1 x+0.01'] = S
S = copy.deepcopy(F); p = next(p for p in S['pads'] if p['ref']=='R127' and p['pad']=='1'); p['y'] += 0.0015; cases['R127-1 y+0.0015'] = S
S = copy.deepcopy(F); p = next(p for p in S['pads'] if p['ref']=='R127'); p['x'] += 0.003; cases['R127 pad x+0.003'] = S
S = copy.deepcopy(F); S['vias'].pop(next(i for i,v in enumerate(S['vias']) if v['net']=='D12')); cases['drop one D12 via'] = S
S = copy.deepcopy(F); v = next(v for v in S['vias'] if v['net']=='D12'); v['span']=['Top Layer','L3-SIG']; cases['via span widened'] = S
S = copy.deepcopy(F); p = next(p for p in S['pads'] if p['ref']=='R127' and p['pad']=='1'); p['net']='D8'; cases['R127-1 net -> D8'] = S
S = copy.deepcopy(F)
a = next(p for p in S['pads'] if p['ref']=='R127' and p['pad']=='1'); b = next(p for p in S['pads'] if p['ref']=='R127' and p['pad']=='2')
a['net'], b['net'] = b['net'], a['net']; cases['R127 pad nets swapped'] = S
S = copy.deepcopy(F)
a = next(p for p in S['pads'] if p['ref']=='R127' and p['pad']=='1'); b = next(p for p in S['pads'] if p['ref']=='R127' and p['pad']=='2')
a['pad'], b['pad'] = b['pad'], a['pad']; cases['R127 rotated 180 (pad names swapped, nets follow pad)'] = S
S = copy.deepcopy(F); t = next(t for t in S['tracks'] if t['net']=='SDRAM-D3'); t['net']='D3'; cases['SDRAM-D3 track net -> D3'] = S
S = copy.deepcopy(F); t = next(t for t in S['tracks'] if t['net']=='SDRAM-D3'); t['w']=0.1; cases['track width 0.0762->0.1'] = S
S = copy.deepcopy(F); S['tracks'].append(dict(S['tracks'][0])); cases['duplicate track'] = S
S = copy.deepcopy(F); u = next(p for p in S['pads'] if p['ref']=='U3' and p['net']=='SDRAM-D5'); u['net']='D5'; cases['U3 ball not renetted'] = S
S = copy.deepcopy(F); r = [p for p in S['pads'] if p['ref']=='R83']; [p.__setitem__('x', p['x']+0.01) for p in r]; cases['R83 off 0.01'] = S
for k, S in cases.items():
    ok, txt = verdict(S)
    print('%-55s %s' % (k, 'PASS (NOT CAUGHT)' if ok else 'FAIL (caught)'))
