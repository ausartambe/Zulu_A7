"""what is in a box:  python -B C/q.py MODEL X0 Y0 X1 Y1 [layer-prefix|-] [net,net]"""
import json, os, sys
sys.dont_write_bytecode = True
H = os.path.dirname(os.path.dirname(os.path.abspath(__file__))).replace(chr(92), '/')
sys.path[:0] = [H, H + '/lib']
import geo as G  # noqa: E402
a = sys.argv
M = json.load(open(a[1] if a[1] != 'base' else H + '/model_base.json'))
b = [float(v) for v in a[2:6]]
lay = a[6] if len(a) > 6 else '-'
nets = a[7].split(',') if len(a) > 7 else None
rows = []
for k, o in G.objs(M):
    L = G.layers_of(k, o)
    if lay != '-' and not any(l.startswith(lay) for l in L):
        continue
    if nets and o['net'] not in nets:
        continue
    d = G.obj_box(k, o, b)
    if d <= 0:
        rows.append((k, o['net'], G.desc(k, o), o.get('w') if k == 'p' else '', o.get('h') if k == 'p' else ''))
for r in sorted(rows, key=lambda r: (r[0], r[1], r[2])):
    print(*r)
