import json, collections, numpy as np
EXP={'R130':0.025,'R133':0.025,'U1':0.0,'C3':0.02,'U2':0.035,'X3':0.04}
def run(f):
    M=json.load(open(f))
    byref=collections.defaultdict(list)
    for p in M['pads']:
        if p['drill']==0: byref[p['ref']].append(p)
    small={r:ps for r,ps in byref.items() if len(ps)==2 and all(p['w']*p['h']<0.12 for p in ps)}
    out=[]
    for r,ps in small.items():
        for p in ps:
            side=p['layers'][0]; e=EXP.get(r,0.05)
            for v in M['vias']:
                if side not in (v['span'][0],v['span'][-1]): continue
                R=v['size']/2
                if abs(v['x']-p['x'])>p['w']/2+R+e or abs(v['y']-p['y'])>p['h']/2+R+e: continue
                # grid integrate
                g=np.linspace(-R,R,121); X,Y=np.meshgrid(g,g); inl=X**2+Y**2<=R*R; inh=X**2+Y**2<=(v['hole']/2)**2
                px=v['x']+X-p['x']; py=v['y']+Y-p['y']
                inpad=(abs(px)<=p['w']/2)&(abs(py)<=p['h']/2)
                inopen=(abs(px)<=p['w']/2+e)&(abs(py)<=p['h']/2+e)
                cell=(g[1]-g[0])**2
                extra=(inl&inopen&~inpad).sum()*cell
                touch=(inl&inpad).sum()
                if touch==0 and extra==0: continue
                holeout=(inh&inopen&~inpad).sum()*cell
                out.append((r,p['pad'],p['net'],round(v['x'],3),round(v['y'],3),v['size'],v['hole'],extra/(p['w']*p['h']),holeout))
    return out
b=run('../out/model_saved_6169774b.json'); n=run('model_now.json')
kb=set((x[0],x[1],x[3],x[4]) for x in b)
print('small 2-pad parts with a via land in/at the pad: base %d contacts, now %d'%(len(b),len(n)))
for x in [y for y in sorted(n,key=lambda x:-x[7]) if (y[0],y[1],y[3],y[4]) not in kb]:
    print('%s %-6s-%s %-10s via(%.3f,%.3f) %.2f/%.2f  extra exposed land %.0f%% of pad, hole area outside pad but in opening %.4f mm2'%('NEW' if (x[0],x[1],x[3],x[4]) not in kb else '   ',x[0],x[1],x[2],x[3],x[4],x[5],x[6],100*x[7],x[8]))
