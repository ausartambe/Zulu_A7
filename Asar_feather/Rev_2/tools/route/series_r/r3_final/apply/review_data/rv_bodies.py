import json,re
F='C:/Users/tambe/Documents/Electronics/Zulu_A7/Asar_feather/Rev_2/tools/'
parts={p['ref']:p for p in json.load(open(F+'route/series_r/r3_final/parts.json'))}
aa=json.load(open(F+'route/series_r/r3_final/altium_apply.json'))
pas=open(F+'AsarSeriesRBodies.pas').read()
adds=re.findall(r"^\s*AddBody\(Brd, '(\w+)', ([\d.]+), ([\d.]+), ([\d.]+), ([\d.]+), ([\d.]+), False\);",pas,re.M)
chks=re.findall(r"Check\('(\w+)', ([\d.]+), ([\d.]+), ([\d.]+), ([\d.]+), ([\d.]+), ([\d.]+), ([\d.]+), ([\d.]+)\);",pas)
lines=[l.strip() for l in aa['bodies_3d']['addbody_lines']]
paslines=[l.strip() for l in pas.splitlines() if l.strip().startswith('AddBody(Brd, ')]
print('addbody lines identical:', lines==paslines, len(adds), len(chks))
bad=0
for (r,x0,y0,x1,y1,h),c in zip(adds,chks):
    p=parts[r]; x0,y0,x1,y1=map(float,(x0,y0,x1,y1))
    ys=sorted([p['pad1'][1],p['pad2'][1]])
    exp=(p['cx']-0.15,ys[0],p['cx']+0.15,ys[1])
    ok=all(abs(a-b)<1e-6 for a,b in zip((x0,y0,x1,y1),exp)) and abs((x0+x1)/2-p['cx'])<1e-6 and abs((y0+y1)/2-p['cy'])<1e-6
    ok&= c[0]==r and tuple(map(float,c[1:5]))==tuple(p['pad1'])+tuple(p['pad2']) and tuple(map(float,c[5:]))==(x0,y0,x1,y1)
    if not ok: bad+=1; print('BAD',r)
print('bodies bad',bad)
