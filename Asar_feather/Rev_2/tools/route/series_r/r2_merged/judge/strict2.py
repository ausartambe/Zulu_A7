import json,sys
sys.path.insert(0,'C:/Users/tambe/Documents/Electronics/Zulu_A7/Asar_feather/Rev_2/tools')
import route_conn as C
def opens(M):
    I=C.islands(M); return {n:sum(1 for i in v if i['pads'])-1 for n,v in I.items() if sum(1 for i in v if i['pads'])>1}
for e in (1e-4,-0.01,-0.02,-0.03):
    C.EPS=e
    print('EPS',e,{f:opens(json.load(open(f))) for f in sys.argv[1:]})
