import json,sys,math
m=json.load(open('../../model_base.json'))
x0,y0,x1,y1=[float(v) for v in sys.argv[1:5]]
lay=sys.argv[5] if len(sys.argv)>5 else None
def inb(x,y): return x0<=x<=x1 and y0<=y<=y1
print('PADS')
for p in m['pads']:
    if inb(p['x'],p['y']) and (lay is None or any(lay in L for L in p['layers'])):
        print(' %s-%s %s (%.4f,%.4f) %s %.3fx%.3f %s drill %.3f'%(p['ref'],p['pad'],p['net'],p['x'],p['y'],p['shape'],p['w'],p['h'],','.join(L[:3] for L in p['layers']),p['drill']))
print('TRACKS')
for t in m['tracks']:
    if (inb(t['x1'],t['y1']) or inb(t['x2'],t['y2'])) and (lay is None or lay in t['layer']):
        print(' %s %s w%.4f (%.4f,%.4f)-(%.4f,%.4f)'%(t['net'],t['layer'],t['w'],t['x1'],t['y1'],t['x2'],t['y2']))
print('VIAS')
for v in m['vias']:
    if inb(v['x'],v['y']) and (lay is None or any(lay in L for L in v['span'])):
        print(' %s (%.4f,%.4f) %.3f/%.3f %s'%(v['net'],v['x'],v['y'],v['size'],v['hole'],'>'.join(L[:3] for L in v['span'])))
