import json, math
M=json.load(open('model_now.json'))
want=[('R35','1'),('R123','2'),('U3','H8'),('R125','2'),('R126','2'),('R124','2'),('R122','2'),('U3','F8'),('U3','E8'),('U3','H7'),('C143','2')]
pads={(p['ref'],p['pad']):p for p in M['pads']}
vias=[(32.975,17.2),(32.2,16.5),(37.1,13.95),(33.275,16.425),(34.55,16.3),(33.925,16.275),(32.65,16.3),(35.725,13.75),(34.9,13.8),(37.25,13.075),(32.4,15.625)]
for (r,n),(vx,vy) in zip(want,vias):
    p=pads[(r,n)]; v=[v for v in M['vias'] if abs(v['x']-vx)<1e-3 and abs(v['y']-vy)<1e-3][0]
    dx,dy=vx-p['x'],vy-p['y']
    # protrusion of land beyond pad box
    rr=v['size']/2
    px=max(abs(dx)+rr-p['w']/2,0); py=max(abs(dy)+rr-p['h']/2,0)
    print('%s-%s pad(%.3f,%.3f %s %.2fx%.2f) via size %.2f hole %.2f off (%.3f,%.3f) protrude x %.3f y %.3f'%(r,n,p['x'],p['y'],p['shape'],p['w'],p['h'],v['size'],v['hole'],dx,dy,px,py))
