from recs import *
import re
U=2.54e-6
def netnames(d):
    out=[]
    for r in split_ascii(d['Nets6/Data']):
        m=re.search(rb'\|NAME=([^|]*)',r); out.append(m.group(1).decode('latin1'))
    return out
def kv(r):
    t=r.decode('latin1').strip('\x00')
    d={}
    for p in t.split('|'):
        if '=' in p:
            k,v=p.split('=',1); d[k]=v
    return d
def comps(d):
    return [kv(r) for r in split_ascii(d['Components6/Data'])]
