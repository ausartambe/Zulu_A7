"""regions.py (Asar Rev 4 copy of Fab B Rev 7 tools/route/expert/regions.py; only the board path differs) -- copper areas as they stand in a saved PcbDoc (Regions6 / ShapeBasedRegions6 / Polygons6), read with olefile.  mm, origin = board corner.
python -B regions.py [PcbDoc]        lists every copper region: layer, net, polygon, kind, area"""
import collections, math, os, struct, sys
import olefile
sys.dont_write_bytecode = True
HERE = os.path.dirname(os.path.abspath(__file__)).replace(chr(92), '/')
BOARD = HERE + '/../../../Asar_feather.PrjPcb/asar_feather.PcbDoc'
LAY = {1: 'Top Layer', 2: 'L3-SIG', 3: 'L4-SIG', 4: 'L2-GND', 5: 'L5-VCC3V3', 32: 'Bottom Layer'}
U = 2.54e-6


def recs(d):
    i = 0
    while i + 4 <= len(d):
        n = struct.unpack_from('<I', d, i)[0]; yield d[i + 4:i + 4 + n]; i += 4 + n


def props(b): return dict(x.split('=', 1) for x in b.decode('latin1').strip('\0').split('|') if '=' in x)


def arc_pts(c, r, a, b):
    """points of an arc from angle a to b (degrees, counter-clockwise)"""
    if b < a: b += 360
    n = max(2, int(math.ceil((b - a) / 5.0)) + 1)
    return [(c[0] + r * math.cos(math.radians(a + (b - a) * i / (n - 1))), c[1] + r * math.sin(math.radians(a + (b - a) * i / (n - 1)))) for i in range(n)]


def load(path=BOARD):
    o = olefile.OleFileIO(path); st = lambda s: o.openstream(s + '/Data').read()
    b = {}
    for r in recs(st('Board6')):
        for k, v in props(r).items(): b.setdefault(k, v)
    mil = lambda s: float(s.replace('mil', '')) * 0.0254
    ox, oy = mil(b['ORIGINX']), mil(b['ORIGINY'])
    nets = [props(r).get('NAME', '') for r in recs(st('Nets6'))]; comps = [props(r).get('SOURCEDESIGNATOR', '') for r in recs(st('Components6'))]
    polys = [props(r) for r in recs(st('Polygons6'))]
    nm = lambda p: ''.join(chr(int(x)) for x in p.get('NAME', '').split(',') if x.strip().isdigit()) or p.get('NAME', '')
    R = []
    for s, ext in (('Regions6', False), ('ShapeBasedRegions6', True)):
        d = st(s); i = 0
        while i < len(d):
            assert d[i] == 11, (s, i, d[i]); n = struct.unpack_from('<I', d, i + 1)[0]; q = d[i + 5:i + 5 + n]; i += 5 + n
            layer, f1, f2, net, poly, comp = struct.unpack_from('<BBBHHH', q, 0); holes = struct.unpack_from('<H', q, 14)[0]
            m = struct.unpack_from('<I', q, 18)[0]; p = props(q[22:22 + m]); j = 22 + m
            k = struct.unpack_from('<I', q, j)[0]; j += 4; pts = []
            if ext:
                V = [struct.unpack_from('<Biiiiidd', q, j + 37 * z) for z in range(k + 1)]; j += 37 * (k + 1)
                for z in range(k):
                    a, c = V[z], V[z + 1]; A = (a[1] * U, a[2] * U)
                    if a[0]:
                        P = arc_pts((a[3] * U, a[4] * U), a[5] * U, a[6], a[7])
                        if math.dist(P[-1], A) < math.dist(P[0], A): P.reverse()
                        pts += P
                    else: pts.append(A)
            else:
                pts = [tuple(x * U for x in struct.unpack_from('<dd', q, j + 16 * z)) for z in range(k)]; j += 16 * k
            H = []
            for _ in range(holes):
                k = struct.unpack_from('<I', q, j)[0]; j += 4; H.append([tuple(x * U for x in struct.unpack_from('<dd', q, j + 16 * z)) for z in range(k)]); j += 16 * k
            sh = lambda P: [(x - ox, y - oy) for x, y in P]
            R.append(dict(stream=s, layer=LAY.get(layer, layer), net=nets[net] if net < len(nets) else '', poly=poly if poly != 65535 else None, comp=comps[comp] if comp < len(comps) else '',
                          keepout=bool(f2 == 2 or p.get('KEEPOUTRESTRIC', '') not in ('', '0', '31') and p.get('ISKEEPOUT', '') == 'TRUE'), kind=p.get('KIND', ''), props=p, pts=sh(pts), holes=[sh(h) for h in H]))
    for r in R:
        if not r['net'] and r['poly'] is not None and r['poly'] < len(polys): r['net'] = nets[int(polys[r['poly']]['NET'])]
    return R, [dict(p, name=nm(p)) for p in polys], nets


def area(P): return abs(sum(a[0] * b[1] - b[0] * a[1] for a, b in zip(P, P[1:] + P[:1]))) / 2


if __name__ == '__main__':
    R, P, N = load(sys.argv[1] if len(sys.argv) > 1 else BOARD); c = collections.defaultdict(lambda: [0, 0.0])
    for r in R:
        k = (r['stream'], str(r['layer']), r['net'], P[r['poly']]['name'] if r['poly'] is not None and r['poly'] < len(P) else r['poly'], r['comp'], r['kind']); c[k][0] += 1; c[k][1] += area(r['pts']) - sum(map(area, r['holes']))
    for k, v in sorted(c.items(), key=str): print(k, v[0], round(v[1], 2))
