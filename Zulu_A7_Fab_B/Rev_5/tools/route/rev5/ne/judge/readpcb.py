"""readpcb.py -- judge's own minimal Altium PcbDoc reader (olefile + struct, no project code).  usage: readpcb.py <PcbDoc> [base.json]"""
import sys,struct,json,re,collections
import olefile
U=2.54e-6
def recs(b,n):
    i=0
    while i<len(b):
        t=b[i];i+=1;out=[]
        for _ in range(n):
            L=struct.unpack('<I',b[i:i+4])[0];i+=4;out.append(b[i:i+L]);i+=L
        yield t,out
def text(b):
    i=0;o=[]
    while i+4<=len(b):
        L=struct.unpack('<I',b[i:i+4])[0];i+=4
        s=b[i:i+L].rstrip(b'\0').decode('latin1');i+=L
        o.append({k.upper():v for k,_,v in (q.partition('=') for q in s.split('|') if q)})
    return o
I=lambda b,o:struct.unpack('<i',b[o:o+4])[0]*U
H=lambda b,o:struct.unpack('<H',b[o:o+2])[0]
def load(p):
    f=olefile.OleFileIO(p);g=lambda s:f.openstream(s+'/Data').read() if f.exists(s+'/Data') else b''
    nets=[n['NAME'] for n in text(g('Nets6'))];comps=text(g('Components6'))
    N=lambda b:'' if H(b,3)==0xffff else nets[H(b,3)]
    bd=text(g('Board6'))[0]
    R=dict(nets=nets,comps=comps,board=bd,ole=f)
    R['tracks']=[(N(b),b[0],I(b,13),I(b,17),I(b,21),I(b,25),I(b,29),H(b,7)) for t,(b,) in recs(g('Tracks6'),1)]
    R['vias']=[(N(b),I(b,13),I(b,17),I(b,21),I(b,25),b[29],b[30]) for t,(b,) in recs(g('Vias6'),1)]
    R['arcs']=[(N(b),b[0],H(b,7)) for t,(b,) in recs(g('Arcs6'),1)]
    R['fills']=[(N(b),b[0],H(b,7),I(b,13),I(b,17),I(b,21),I(b,25)) for t,(b,) in recs(g('Fills6'),1)]
    R['polys']=text(g('Polygons6'))
    R['pads']=[]
    for t,s in recs(g('Pads6'),6):
        b=s[4];R['pads'].append((s[0][1:].decode('latin1'),N(b),b[0],H(b,7),I(b,13),I(b,17),I(b,21),I(b,25),I(b,45),struct.unpack('<d',b[52:60])[0]))
    regs=[]
    for st in ('Regions6','ShapeBasedRegions6'):
        d=g(st);i=0
        while i<len(d):
            t=d[i];L=struct.unpack('<I',d[i+1:i+5])[0];b=d[i+5:i+5+L];i+=5+L
            pl=struct.unpack('<I',b[18:22])[0];regs.append((st,N(b),b[0],H(b,7),b[22:22+pl].decode('latin1')))
    R['regs']=regs
    return R
if __name__=='__main__':
    R=load(sys.argv[1]);C=collections.Counter
    print('pads',len(R['pads']),'vias',len(R['vias']),'tracks',len(R['tracks']))
    cu=set(range(1,55))
    print('tracks by layer',C((t[1]) for t in R['tracks'] if t[1] in cu),'no-net cu',sum(1 for t in R['tracks'] if t[1] in cu and not t[0]))
    print('arcs on cu',C(a[:2] for a in R['arcs'] if a[1] in cu)); print('fills',R['fills'][:10])
    print('regions on cu',C((r[0],r[1],r[2],'KEEPOUT=TRUE' in r[4].upper(),re.findall(r'KIND=\d+',r[4])[0] if 'KIND=' in r[4] else '') for r in R['regs'] if r[2] in cu or r[2]>54))
    print('polys',[(p.get('LAYER'),p.get('NET'),p.get('POLYGONTYPE')) for p in R['polys']])
