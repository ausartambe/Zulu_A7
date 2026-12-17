"""picture.py <result_model.json> <out.png> -- Top view of the east end (x 45-69) with bodies, module outline and plug"""
import sys, json
from PIL import Image, ImageDraw, ImageFont
M=json.load(open(sys.argv[1])); S=62; x0,y0,x1,y1=45,-1.5,71.5,28
W,H=int((x1-x0)*S),int((y1-y0)*S); im=Image.new('RGB',(W,H),(250,250,248)); d=ImageDraw.Draw(im)
X=lambda x:(x-x0)*S; Y=lambda y:(y1-y)*S
f=lambda s:ImageFont.truetype('arial.ttf',s)
def box(a,b,c,e,**k): d.rectangle([X(a),Y(e),X(c),Y(b)],**k)
box(x0-1,0,68.58,25.4,fill=(18,58,44),outline=(230,230,230),width=2)
C={'GND':(120,125,125),'VCC3V3':(200,80,70),'I2C-SDA':(80,170,255),'I2C-SCL':(255,220,60),'LED0_R':(255,150,60),'BTN':(255,150,60)}
col=lambda n:C.get(n,(90,215,120) if n.startswith('PMOD') else (70,140,120))
for low in (1,0):
  for t in M['tracks']:
    hot=t['net'] in C or t['net'].startswith('PMOD')
    if t['layer']!='Top Layer':
        if low and t['net'].startswith('I2C'):
            c=(45,95,140) if 'SDA' in t['net'] else (130,115,40); d.line([X(t['x1']),Y(t['y1']),X(t['x2']),Y(t['y2'])],fill=c,width=4)
    elif hot!=bool(low): d.line([X(t['x1']),Y(t['y1']),X(t['x2']),Y(t['y2'])],fill=col(t['net']),width=max(5 if t['net'].startswith('I2C') else 3,int(t['w']*S)))
for p in M['pads']:
    if 'Top Layer' in (p['layers'] or []) or p['drill']>0:
        box(p['x']-p['w']/2,p['y']-p['h']/2,p['x']+p['w']/2,p['y']+p['h']/2,fill=tuple(int(v*.8+45) for v in col(p['net'] or 'x')) if p['ref'] in('J1','X5','R137','R138') else (176,160,96))
        if p['drill']>0: r=p['drill']/2*S; d.ellipse([X(p['x'])-r,Y(p['y'])-r,X(p['x'])+r,Y(p['y'])+r],fill=(20,20,20))
for v in M['vias']:
    if v['span'][0]!='Top Layer': continue
    r=v['size']/2*S; d.ellipse([X(v['x'])-r,Y(v['y'])-r,X(v['x'])+r,Y(v['y'])+r],fill=col(v['net']),outline=(230,230,230)); r=v['hole']/2*S; d.ellipse([X(v['x'])-r,Y(v['y'])-r,X(v['x'])+r,Y(v['y'])+r],fill=(10,10,10))
T=lambda x,y,s,c='white',z=17,a='mm': d.text((X(x),Y(y)),s,font=f(z),fill=c,anchor=a,stroke_width=2 if c=='white' else 0,stroke_fill=(0,0,0))
box(62.59,8.89,67.67,24.13,outline=(255,255,255),width=3); box(63.73,.80,67.98,6.80,outline=(255,255,255),width=3)
box(67.98,1.3,69.98,6.3,outline=(60,60,60),width=2); T(70.7,3.8,'plug','black',15)
for a in range(0,66): # module outline dashed
    if a%2==0:
        for y in (6.35,26.67): d.line([X(62.6+a*.135),Y(y),X(62.6+(a+1)*.135),Y(y)],fill=(200,60,200),width=2)
box(41.79,7.29,51.01,16.51,outline=(255,255,255),width=2); T(47.5,12,'U1  XC7A35T',z=22)
for p in M['pads']:
    if p['ref'] in('J1','X5'): T(p['x'],p['y'],p['pad'] if p['ref']=='J1' or p['pad'][0]=='M' else {'1':'1 GND','2':'2 3V3','3':'3 SDA','4':'4 SCL'}[p['pad']],z=17)
T(65.13,24.6,'J1 Pmod, 3.81 north'); T(66.0,7.9,'X5 STEMMA QT'); T(60.9,3.9-.75,'R137',z=14); T(61.95,7.35,'R138',z=14)
T(66.6,26.95,'module edge y 26.67 (1.27 past board)',(160,30,160),15); T(64.4,5.95,'module south edge y 6.35',(160,30,160),15)
T(45.2,27.3,'Fab B Rev 5 study, approach B: Top view.  Bright = Top copper; dim blue / olive = SDA / SCL on other layers','black',16,'lm')
im=im.quantize(96); im.save(sys.argv[2],optimize=True)
