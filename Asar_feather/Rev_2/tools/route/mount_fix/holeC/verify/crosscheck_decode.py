"""Cross-check the PcbDoc decoder (checker/geom.board) against the KiCad-based model (layer-id map, vias, tracks, pads)."""
# 2026-12-02 privacy fix (public repository): the local absolute paths are computed at run time, not written.
import os as _os
_ASAR = _os.path.abspath(_os.path.join(_os.path.dirname(_os.path.abspath(__file__)), '..', '..', '..', '..', '..', '..')).replace(chr(92), '/') + '/'   # Asar_feather/
_MOUNT_CHECKER = _os.environ.get('MOUNT_CHECKER', '')   # the mount checker's folder (geom.py ...): session scratch, not in git
if not _MOUNT_CHECKER:
    raise SystemExit('set MOUNT_CHECKER to the folder of the mount checker (geom.py); it is not in the repository')
import sys, json, collections
sys.path.insert(0, _MOUNT_CHECKER)
from geom import *
PCB=_ASAR + 'Rev_2/Asar_feather.PrjPcb/asar_feather.PcbDoc'
b=board(PCB)
M=json.load(open('../../model_base.json'))
NAME={1:'Top Layer',4:'L2-GND',2:'L3-SIG',3:'L4-SIG',5:'L5-VCC3V3',32:'Bottom Layer'}
# vias
dv=collections.Counter()
seen=set()
for o in b['objs']:
    if o.kind=='via':
        k=(o.net,round(o.a[0],3),round(o.a[1],3),NAME[o.span[0]],NAME[o.span[1]],round(o.r*2,3))
        if (k,id(o)) in seen: continue
for r in records(b['d'],'Vias6/Data'):
    s=r[1][0]; net=struct.unpack_from('<H',s,3)[0]; x,y,dia,hole=[v*U for v in struct.unpack_from('<4i',s,13)]
    i0,i1=sorted((STACK.index(s[29]),STACK.index(s[30])))
    dv[(b['N'][net],round(x,3),round(y,3),round(dia,3),round(hole,3),NAME[STACK[i0]],NAME[STACK[i1]])]+=1
mv=collections.Counter((v['net'],round(v['x'],3),round(v['y'],3),round(v['size'],3),round(v['hole'],3),v['span'][0],v['span'][-1]) for v in M['vias'])
print('vias pcbdoc',sum(dv.values()),'model',sum(mv.values()),'diff',list((dv-mv).items())[:5],list((mv-dv).items())[:5])
dt=collections.Counter()
for o in b['objs']:
    if o.kind=='track':
        dt[(o.net,NAME[o.layer],round(o.a[0],3),round(o.a[1],3),round(o.b[0],3),round(o.b[1],3),round(o.r*2,3))]+=1
mt=collections.Counter((t['net'],t['layer'],round(t['x1'],3),round(t['y1'],3),round(t['x2'],3),round(t['y2'],3),round(t['w'],3)) for t in M['tracks'])
print('tracks pcbdoc',sum(dt.values()),'model',sum(mt.values()),'diff',list((dt-mt).items())[:5],list((mt-dt).items())[:5])
dp=collections.Counter((p['ref'],p['pad'],p['net'],round(p['x'],3),round(p['y'],3)) for p in b['pads'])
mp=collections.Counter((p['ref'],p['pad'],p['net'],round(p['x'],3),round(p['y'],3)) for p in M['pads'])
print('pads pcbdoc',sum(dp.values()),'model',sum(mp.values()),'diff',list((dp-mp).items())[:5],list((mp-dp).items())[:5])
print('pours',[(p.desc,len(p.rings)) for p in b['pours']])
