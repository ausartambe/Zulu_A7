import sys, os, olefile, json
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import post_apply as P
f=olefile.OleFileIO(P.DEFAULT_PCB)
d=f.openstream('Rules6/Data').read(); i=0
while i < len(d):
    n=int.from_bytes(d[i+2:i+6],'little'); s=d[i+6:i+6+n].decode('latin-1').rstrip('\0'); i+=6+n
    if 'RULEKIND=ComponentClearance' in s and 'NAME=ComponentClearance|' in s:
        print([x for x in s.split('|') if 'GAP' in x or 'VERTICAL' in x or 'COLLISION' in x or 'SHOW' in x or 'CHECK' in x])
f.close()
O = P.ole(P.DEFAULT_PCB)
idx = {i: c['SOURCEDESIGNATOR'] for i, c in enumerate(O['comps'])}
boxes = {}
for b in O['bodies']:
    r = idx.get(b['comp']); xs=[p[0] for p in b['pts']]; ys=[p[1] for p in b['pts']]
    boxes.setdefault(r, []).append((min(xs),min(ys),max(xs),max(ys), b['props'].get('BODYPROJECTION')))
# R83 move
dx, dy = 29.25-34.2, 4.75-6.3
boxes['R83'] = [(28.75,4.5,29.75,5.0,'0')]
A = json.load(open('../altium_apply.json'))
for ln in A['bodies_3d']['addbody_lines']:
    s = ln.split('(',1)[1].split(')')[0].split(','); boxes[s[1].strip().strip("'")] = [tuple(float(v) for v in s[2:6])+('0',)]
def gap(a,b):
    gx = max(a[0]-b[2], b[0]-a[2], 0); gy = max(a[1]-b[3], b[1]-a[3], 0)
    return (gx*gx+gy*gy)**0.5
new = ['R%d'%n for n in range(119,135)]+['R83']
res=[]
for r in new:
    for a in boxes[r]:
        for o, bl in boxes.items():
            if o==r: continue
            for b in bl:
                if b[4]!=a[4]: continue
                res.append((round(gap(a,b),4), r, o))
res.sort(); print(res[:12])
