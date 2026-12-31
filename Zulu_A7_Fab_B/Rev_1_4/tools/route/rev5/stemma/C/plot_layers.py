"""plot_layers.py <model.json> <x0,y0,x1,y1> <out.png> : four signal layers side by side (2x2), pads / tracks / vias with net names."""
import sys, json
import matplotlib; matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.patches import Rectangle, Circle
M=json.load(open(sys.argv[1])); x0,y0,x1,y1=map(float,sys.argv[2].split(','))
f,ax=plt.subplots(2,2,figsize=(22,22*(y1-y0)/(x1-x0)+1))
cm=plt.get_cmap('tab20'); nets={}
def col(n):
    if n=='GND': return '#999'
    if n=='VCC3V3': return '#d66'
    return cm(nets.setdefault(n,len(nets))%20)
for a,l in zip(ax.flat,['Top Layer','L3-SIG','L4-SIG','Bottom Layer']):
    a.set_title(l); a.set_xlim(x0,x1); a.set_ylim(y0,y1); a.set_aspect('equal'); a.grid(alpha=.3); a.set_xticks(range(int(x0),int(x1)+1)); a.set_yticks(range(int(y0),int(y1)+1))
    for p in M['pads']:
        if l in p['layers'] and x0-1<p['x']<x1+1 and y0-1<p['y']<y1+1:
            a.add_patch(Rectangle((p['x']-p['w']/2,p['y']-p['h']/2),p['w'],p['h'],fc=col(p['net']),alpha=.45)); 
            if x0<p['x']<x1 and y0<p['y']<y1: a.text(p['x'],p['y'],'%s-%s\n%s'%(p['ref'],p['pad'],p['net']),fontsize=4.5,ha='center',va='center')
    for t in M['tracks']:
        if t['layer']==l and max(t['x1'],t['x2'])>x0 and min(t['x1'],t['x2'])<x1 and max(t['y1'],t['y2'])>y0 and min(t['y1'],t['y2'])<y1:
            a.plot([t['x1'],t['x2']],[t['y1'],t['y2']],color=col(t['net']),lw=t['w']*72*10/(x1-x0))
            mx,my=(t['x1']+t['x2'])/2,(t['y1']+t['y2'])/2
            if abs(t['x1']-t['x2'])+abs(t['y1']-t['y2'])>.6 and x0<mx<x1 and y0<my<y1: a.text(mx,my,t['net'],fontsize=5,color='k')
    for v in M['vias']:
        if l in v['span'] and x0<v['x']<x1 and y0<v['y']<y1:
            a.add_patch(Circle((v['x'],v['y']),v['size']/2,fc=col(v['net']),ec='k',lw=.4)); a.text(v['x'],v['y'],v['net'][:8],fontsize=4)
plt.tight_layout(); plt.savefig(sys.argv[3],dpi=110)
