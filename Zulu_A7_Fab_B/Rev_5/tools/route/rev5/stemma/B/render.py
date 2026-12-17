"""render.py <model.json> <out.png> [x0,y0,x1,y1] [layers T,3,4,B] [scale] [hl nets comma] -- layer panels, net labels"""
import sys, json, re
from PIL import Image, ImageDraw, ImageFont
M=json.load(open(sys.argv[1])); out=sys.argv[2]
x0,y0,x1,y1=[float(v) for v in (sys.argv[3] if len(sys.argv)>3 else '45,0,68.6,25.4').split(',')]
ly=(sys.argv[4] if len(sys.argv)>4 else 'T,3,4,B').split(',')
S=float(sys.argv[5]) if len(sys.argv)>5 else 60
hl=set((sys.argv[6] if len(sys.argv)>6 else '').split(','))
N={'T':'Top Layer','2':'L2-GND','3':'L3-SIG','4':'L4-SIG','5':'L5-VCC3V3','B':'Bottom Layer'}
ST=list(N.values())
W,H=int((x1-x0)*S),int((y1-y0)*S)
im=Image.new('RGB',(W*len(ly)+6*(len(ly)-1),H),(0,0,0)); 
F=ImageFont.truetype('arial.ttf',max(9,int(S*0.17)))
def col(n):
    if n=='GND': return (70,70,70)
    if n=='VCC3V3': return (110,40,40)
    if n in hl: return (255,255,60)
    if n.startswith('I2C'): return (255,90,255)
    if n.startswith('PMOD'): return (60,200,90)
    if n.startswith('JA'): return (70,140,255)
    if n in('BTN',) or n.startswith('LED'): return (255,160,40)
    return (120,130,150)
for k,c in enumerate(ly):
    p=Image.new('RGB',(W,H),(10,12,16)); d=ImageDraw.Draw(p); L=N[c]
    X=lambda x:(x-x0)*S; Y=lambda y:(y1-y)*S
    for g in range(int(x0),int(x1)+1): d.line([X(g),0,X(g),H],fill=(28,30,38))
    for g in range(int(y0),int(y1)+1): d.line([0,Y(g),W,Y(g)],fill=(28,30,38))
    for t in M['tracks']:
        if t['layer']!=L: continue
        w=max(1,int(t['w']*S)); r=w/2; cc=col(t['net'])
        d.line([X(t['x1']),Y(t['y1']),X(t['x2']),Y(t['y2'])],fill=cc,width=w)
        for a,b in((t['x1'],t['y1']),(t['x2'],t['y2'])): d.ellipse([X(a)-r,Y(b)-r,X(a)+r,Y(b)+r],fill=cc)
    for q in M['pads']:
        if not(L in (q['layers'] or []) or q['drill']>0): continue
        b=[X(q['x']-q['w']/2),Y(q['y']+q['h']/2),X(q['x']+q['w']/2),Y(q['y']-q['h']/2)]
        (d.ellipse if q['shape'].lower().startswith(('round','circ')) and abs(q['w']-q['h'])<.01 else d.rectangle)(b,fill=tuple(int(v*.75) for v in col(q['net'] or 'x')))
    for v in M['vias']:
        sp=v.get('span') or ST[ST.index(v['from']):ST.index(v['to'])+1]
        if L not in sp: continue
        r=v['size']/2*S; h=v['hole']/2*S; o='white' if len(sp)==6 else ((0,255,255) if sp[0]=='L3-SIG' else (255,0,0))
        d.ellipse([X(v['x'])-r,Y(v['y'])-r,X(v['x'])+r,Y(v['y'])+r],fill=col(v['net']),outline=o)
        d.ellipse([X(v['x'])-h,Y(v['y'])-h,X(v['x'])+h,Y(v['y'])+h],fill=(0,0,0))
    if S>=40:
        for q in M['pads']:
            if (L in (q['layers'] or []) or q['drill']>0) and q['net'] and x0<q['x']<x1 and y0<q['y']<y1: d.text((X(q['x']),Y(q['y'])),q['net'] if q['ref']=='U1' else q['ref']+'.'+q['pad'],font=F,fill='white',anchor='mm')
        done=[]
        for t in sorted(M['tracks'],key=lambda t:-((t['x2']-t['x1'])**2+(t['y2']-t['y1'])**2)):
            l=((t['x2']-t['x1'])**2+(t['y2']-t['y1'])**2)**.5
            if t['layer']==L and l>.5 and x0<(t['x1']+t['x2'])/2<x1 and y0<(t['y1']+t['y2'])/2<y1 and t['net'] not in('GND','VCC3V3'):
                a,b=(t['x1']+t['x2'])/2,(t['y1']+t['y2'])/2
                if any(n==t['net'] and abs(a-u)+abs(b-v)<2 for n,u,v in done): continue
                done.append((t['net'],a,b)); d.text((X(a),Y(b)),t['net'],font=F,fill=(255,255,255),anchor='mm',stroke_width=1,stroke_fill=(0,0,0))
        for g in range(int(x0)+1,int(x1)+1): d.text((X(g),H-2),str(g),font=F,fill=(200,200,90),anchor='mb')
        for g in range(int(y0)+1,int(y1)+1): d.text((2,Y(g)),str(g),font=F,fill=(200,200,90),anchor='lm')
    im.paste(p,(k*(W+6),0))
im.save(out,optimize=True)
