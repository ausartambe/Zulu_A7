import json,sys
sys.path.insert(0,'C:/Users/tambe/Documents/Electronics/Zulu_A7/Asar_feather/Rev_2/tools')
import route_conn as C
S='C:/Users/tambe/Documents/Electronics/Zulu_A7/Asar_feather/Rev_2/tools/route/series_r/'
C.EPS=float(sys.argv[1])
def opens(M):
    I=C.islands(M); return {n:sum(1 for i in v if i['pads'])-1 for n,v in I.items() if sum(1 for i in v if i['pads'])>1}
b=opens(json.load(open(S+'model_base.json')))
print('EPS',C.EPS,'base',b)
for c in ['north_A','north_B']:
    o=opens(json.load(open(c+'/placed.json'))); print(c,{k:v for k,v in o.items()})
