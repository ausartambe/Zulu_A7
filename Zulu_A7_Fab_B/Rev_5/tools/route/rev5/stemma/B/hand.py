"""hand.py -- hand-drawn copper of approach B.  python -B hand.py <place_dir> <out_dir>
Writes rip.json, hand.json (router-output format) and model.json (router input = placed board - rip + hand copper)."""
import json, os, sys
sys.dont_write_bytecode = True
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, os.path.join(HERE, '..', 'harness'))
import r5lib as L
JL = L.JL
T, L3, L4, BT = 'Top Layer', 'L3-SIG', 'L4-SIG', 'Bottom Layer'
S = L.STACK
tracks, vias = [], []
def tr(net, layer, *pts, w=0.0762):
    for a, b in zip(pts, pts[1:]):
        tracks.append(dict(net=net, layer=layer, w=w, x1=a[0], y1=a[1], x2=b[0], y2=b[1]))
def via(net, x, y, a, b):
    """a, b = end layers; HDI stack of single-span vias"""
    if (a, b) == (T, BT):
        vias.append(dict(net=net, x=x, y=y, size=.35, hole=.20, **{'from': a, 'to': b})); return
    i, j = S.index(a), S.index(b)
    for k in range(i, j):
        bur = S[k] == L3
        vias.append(dict(net=net, x=x, y=y, size=.27 if bur else .30, hole=.15, **{'from': S[k], 'to': S[k+1]}))
RIP, RIPV = [], []          # (net, test)
def rip(net, f=lambda x, y, l=None: True):
    RIP.append((net, f))
exec(open(os.path.join(HERE, sys.argv[3] if len(sys.argv) > 3 else 'copper.py')).read())
place, out = sys.argv[1], sys.argv[2]; os.makedirs(out, exist_ok=True)
B = json.load(open(place + '/base_moved.json')); R = json.load(open(place + '/rip_min.json'))
kt, kv = {JL.tk(t) for t in R['remove']}, {JL.vk(v) for v in R['remove_vias']}
rt = [t for t in B['tracks'] if JL.tk(t) in kt or any(t['net'] == n and f(t['x1'], t['y1'], t['layer']) and f(t['x2'], t['y2'], t['layer']) for n, f in RIP)]
rv = [v for v in B['vias'] if JL.vk(v) in kv or any(v['net'] == n and f(v['x'], v['y'], 'via') for n, f in RIP)]
it, iv = {id(t) for t in rt}, {id(v) for v in rv}
M = dict(B, tracks=[t for t in B['tracks'] if id(t) not in it] + tracks, vias=[v for v in B['vias'] if id(v) not in iv] + [dict(v, span=JL.span(v)) for v in vias])
json.dump(M, open(out + '/model.json', 'w')); json.dump({'remove': rt, 'remove_vias': rv}, open(out + '/rip.json', 'w'), indent=0)
json.dump({'tracks': tracks, 'vias': vias}, open(out + '/hand.json', 'w'), indent=0)
print('rip %d+%d hand %d+%d' % (len(rt), len(rv), len(tracks), len(vias)))
