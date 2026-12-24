"""Draw one copper layer of a route model. Off-45 segments in red.  render.py model.json layer out.png [x0 y0 x1 y1] [scale] [--plain]"""
import json, math, sys
from PIL import Image, ImageDraw
S=['Top Layer','L2-GND','L3-SIG','L4-SIG','L5-VCC3V3','Bottom Layer']
def off(t):
    dx,dy=t['x2']-t['x1'],t['y2']-t['y1']
    if math.hypot(dx,dy)<0.05: return False
    r=math.degrees(math.atan2(dy,dx))%45; return min(r,45-r)>0.5
def draw(M,L,box,k,plain=False):
    x0,y0,x1,y1=box; W,H=int((x1-x0)*k),int((y1-y0)*k)
    im=Image.new('RGB',(W,H),(16,20,28)); d=ImageDraw.Draw(im)
    P=lambda x,y:((x-x0)*k,(y1-y)*k)
    for p in M['pads']:
        if L in p['layers'] or p['drill']>0:
            a=P(p['x']-p['w']/2,p['y']+p['h']/2); b=P(p['x']+p['w']/2,p['y']-p['h']/2)
            (d.ellipse if p['shape']=='circle' else d.rectangle)([a,b],fill=(120,110,60))
    def seg(t,c):
        a,b=P(t['x1'],t['y1']),P(t['x2'],t['y2']); w=max(1,round(t['w']*k)); d.line([a,b],fill=c,width=w)
        r=w/2
        for q in (a,b): d.ellipse([q[0]-r,q[1]-r,q[0]+r,q[1]+r],fill=c)
    ts=[t for t in M['tracks'] if t['layer']==L]
    for t in ts:
        if plain or not off(t): seg(t,(90,150,210))
    if not plain:
        for t in ts:
            if off(t): seg(t,(240,70,60))
    for v in M['vias']:
        sp=v.get('span') or S[S.index(v['from']):S.index(v['to'])+1]
        if L in sp:
            r=v['size']/2; d.ellipse([P(v['x']-r,v['y']+r),P(v['x']+r,v['y']-r)],fill=(180,180,190))
            r=v['hole']/2; d.ellipse([P(v['x']-r,v['y']+r),P(v['x']+r,v['y']-r)],fill=(40,40,50))
    return im
if __name__=='__main__':
    a=[x for x in sys.argv[1:] if x!='--plain']; M=json.load(open(a[0]))
    box=tuple(map(float,a[3:7])) if len(a)>=7 else (0,0,M['board']['w'],M['board']['h']); k=float(a[7]) if len(a)>7 else 28
    draw(M,a[1],box,k,'--plain' in sys.argv).save(a[2])
