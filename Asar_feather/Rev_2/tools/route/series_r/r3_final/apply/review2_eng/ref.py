import json, math, collections
import numpy as np
B=json.load(open('../out/model_saved_6169774b.json')); N=json.load(open('model_now.json'))
def voids(M, layer, plane_net):
    out=[]
    for v in M['vias']:
        if layer in v['span'] and v['net']!=plane_net:
            thru = v['span'][0]=='Top Layer' and v['span'][-1]=='Bottom Layer'
            out.append((v['x'],v['y'],v['size']/2+(0.175 if thru else 0.0762)))
    for p in M['pads']:
        if p['drill']>0 and p['net']!=plane_net: out.append((p['x'],p['y'],max(p['w'],p['h'])/2+0.175))
    return np.array(out)
def over(M, nets, layer, refl, pn):
    V=voids(M,refl,pn); res={}
    for n in nets:
        tot=0; ov=0
        for t in M['tracks']:
            if t['net']!=n or t['layer']!=layer: continue
            L=math.hypot(t['x2']-t['x1'],t['y2']-t['y1']); k=max(2,int(L/0.01))
            for i in range(k):
                u=(i+.5)/k; x=t['x1']+(t['x2']-t['x1'])*u; y=t['y1']+(t['y2']-t['y1'])*u
                tot+=L/k
                if len(V) and (np.hypot(V[:,0]-x,V[:,1]-y)<V[:,2]).any(): ov+=L/k
        res[n]=(tot,ov)
    return res
nets=['D%d'%i for i in range(16)]+['SDRAM-D%d'%i for i in range(16)]+['SD-CMD']
rb=over(B,nets,'Top Layer','L2-GND','GND'); rn=over(N,nets,'Top Layer','L2-GND','GND')
for n in nets:
    print('%-10s Top: base %.2f mm (%.2f over L2 voids)  now %.2f mm (%.2f over L2 voids)'%(n,rb[n][0],rb[n][1],rn[n][0],rn[n][1]))
