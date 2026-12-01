import json, math
F='C:/Users/tambe/Documents/Electronics/Zulu_A7/Asar_feather/Rev_2/tools/route/series_r/r3_final/'
S=json.load(open(F+'apply/silk_final.json'))
M=json.load(open(F+'model_placed.json'))
def pseg(px,py,a,b,c,d):
    dx,dy=c-a,d-b; L=dx*dx+dy*dy
    t=0 if L==0 else max(0,min(1,((px-a)*dx+(py-b)*dy)/L))
    return math.hypot(px-a-t*dx,py-b-t*dy)
def segseg(s,t):
    # no intersection check for our axis/diag segments: sample-free: min of endpoint distances (exact if no crossing)
    return min(pseg(s[0],s[1],*t),pseg(s[2],s[3],*t),pseg(t[0],t[1],*s),pseg(t[2],t[3],*s))
def inrect(x,y,r): return r[0]<=x<=r[2] and r[1]<=y<=r[3]
def seg_rect(s,r):
    if inrect(s[0],s[1],r) or inrect(s[2],s[3],r): return 0.0
    e=[(r[0],r[1],r[2],r[1]),(r[2],r[1],r[2],r[3]),(r[2],r[3],r[0],r[3]),(r[0],r[3],r[0],r[1])]
    return min(segseg(s,q) for q in e)
def rect_rect(a,b):
    dx=max(a[0]-b[2],b[0]-a[2],0); dy=max(a[1]-b[3],b[1]-a[3],0); return math.hypot(dx,dy)
def dist(s,r):
    if s['kind']=='track': return seg_rect(s['seg'][:4],r)-s['seg'][4]/2
    if s['kind']=='arc' and 'cx' in s:
        pass
    return rect_rect(s['box'],r)
def prect(p): return (p['x']-p['w']/2,p['y']-p['h']/2,p['x']+p['w']/2,p['y']+p['h']/2)
refs=['R%d'%n for n in range(119,135)]+['R83']
res=[]
for p in M['pads']:
    if p['ref'] in refs:
        r=prect(p)
        d,i=min((dist(s,r),i) for i,s in enumerate(S))
        res.append((round(d,4),p['ref'],p['pad'],S[i]['kind'],[round(v,3) for v in S[i].get('seg',S[i].get('box'))]))
res.sort(); print('new pads to silk, 6 nearest:'); [print(' ',x) for x in res[:6]]
for seg in ([30.85,7.28,31.65,7.28,0.15],[35.87,7.28,39.15,7.28,0.15]):
    best=min((round(seg_rect(seg[:4],prect(p))-0.075,4),p['ref'],p['pad']) for p in M['pads'] if 'Top Layer' in p['layers'])
    print('silk piece',seg[:4],'nearest Top pad',best)
