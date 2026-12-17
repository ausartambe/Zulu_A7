"""draw.py model.json out.png x0 y0 x1 y1 [hi-nets] [layers]  -- per-layer panels"""
import sys,json
import matplotlib; matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.patches import Rectangle,Circle
from matplotlib.collections import LineCollection
M=json.load(open(sys.argv[1])); out=sys.argv[2]; x0,y0,x1,y1=map(float,sys.argv[3:7])
hi=[n for n in (sys.argv[7] if len(sys.argv)>7 else '').split(',') if n]
LY=['Top Layer','L3-SIG','L4-SIG','Bottom Layer']
if len(sys.argv)>8: LY=[l for l in LY if l[:2] in sys.argv[8].split(',')]
ST=['Top Layer','L2-GND','L3-SIG','L4-SIG','L5-VCC3V3','Bottom Layer']
pal=['#e6194b','#3cb44b','#4363d8','#f58231','#911eb4','#00a0a0','#f032e6','#808000','#9a6324','#000075']
col=lambda n: pal[hi.index(n)%10] if n in hi else ('#777' if n=='GND' else '#c99' if n.startswith('VCC') else '#aab')
nc=1 if len(LY)==1 else 2; nr=(len(LY)+nc-1)//nc
s=18/max(1,nc)/(x1-x0)*1.0
fig,ax=plt.subplots(nr,nc,figsize=(nc*(x1-x0)*s,nr*(y1-y0)*s),squeeze=False)
ppm=(x1-x0); 
for a,l in zip(ax.flat,LY):
  a.set_xlim(x0,x1);a.set_ylim(y0,y1);a.set_aspect('equal');a.set_title(l,fontsize=9)
  pt=s*72
  for t in M['tracks']:
    if t['layer']!=l: continue
    if max(t['x1'],t['x2'])<x0 or min(t['x1'],t['x2'])>x1: continue
    a.plot([t['x1'],t['x2']],[t['y1'],t['y2']],color=col(t['net']),lw=t['w']*pt,solid_capstyle='round',zorder=3 if t['net'] in hi else 2)
  for p in M['pads']:
    if not(p['layers'] and l in p['layers'] or p['drill']>0): continue
    if not(x0-1<p['x']<x1+1 and y0-1<p['y']<y1+1): continue
    c=col(p['net'])
    if p['drill']>0 or str(p['shape']).lower().startswith(('round','circ')): a.add_patch(Circle((p['x'],p['y']),min(p['w'],p['h'])/2,color=c,alpha=.45,zorder=1))
    else: a.add_patch(Rectangle((p['x']-p['w']/2,p['y']-p['h']/2),p['w'],p['h'],color=c,alpha=.45,zorder=1))
    a.text(p['x'],p['y'],p['ref']+'.'+p['pad'] if p['ref']!='U1' else p['pad'],fontsize=4.5,ha='center',va='center',zorder=6,clip_on=True)
  for v in M['vias']:
    sp=v.get('span') or ST[ST.index(v['from']):ST.index(v['to'])+1]
    if l not in sp or not(x0<v['x']<x1 and y0<v['y']<y1): continue
    a.add_patch(Circle((v['x'],v['y']),v['size']/2,facecolor=col(v['net']),edgecolor='k',lw=.4,zorder=4))
  seen=set()
  for t in M['tracks']:
    if t['layer']!=l or t['net'] in seen: continue
    mx,my=(t['x1']+t['x2'])/2,(t['y1']+t['y2'])/2
    if x0<mx<x1 and y0<my<y1 and abs(t['x1']-t['x2'])+abs(t['y1']-t['y2'])>.5: a.text(mx,my,t['net'],fontsize=5,zorder=7,color='k',clip_on=True); seen.add(t['net'])
  a.set_xticks(range(int(x0),int(x1)+1)); a.set_yticks(range(int(y0),int(y1)+1)); a.grid(lw=.2); a.tick_params(labelsize=5)
plt.tight_layout(pad=.3); plt.savefig(out,dpi=110); 
