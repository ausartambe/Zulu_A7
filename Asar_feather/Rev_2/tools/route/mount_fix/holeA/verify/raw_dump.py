"""Verifier's raw Altium decode (read-only, olefile): components (NAMEON/COMMENTON), 3D bodies (ComponentBodies6),
overlay arcs/tracks/fills, texts, copper fills/regions/arcs counts; converted to board-relative mm with the offset
fitted on Pads6 against my KiCad dump.

    python raw_dump.py <board.PcbDoc> kc_base.json <out.json>
"""
import json
import struct
import sys

import olefile

P, KC, OUT = sys.argv[1], sys.argv[2], sys.argv[3]
U = 2.54e-6           # 1e-4 mil -> mm
o = olefile.OleFileIO(P)
d = {'/'.join(e): o.openstream(e).read() for e in o.listdir(streams=True, storages=False)}


def split_bin(s, nsub):
    i, out = 0, []
    while i < len(s):
        t = s[i]; i += 1
        subs = []
        for _ in range(nsub):
            n = struct.unpack_from('<I', s, i)[0]; i += 4
            subs.append(s[i:i + n]); i += n
        out.append((t, subs))
    assert i == len(s)
    return out


def split_ascii(s):
    i, out = 0, []
    while i < len(s):
        n = struct.unpack_from('<I', s, i)[0]; i += 4
        out.append(s[i:i + n]); i += n
    assert i == len(s)
    return out


def kv(r):
    t = r.decode('latin1').strip('\x00')
    dd = {}
    for p in t.split('|'):
        if '=' in p:
            k, v = p.split('=', 1)
            dd[k] = v
    return dd


comps = [kv(r) for r in split_ascii(d['Components6/Data'])]
nets = [kv(r).get('NAME') for r in split_ascii(d['Nets6/Data'])]


def ref(i):
    return comps[i].get('SOURCEDESIGNATOR') if i < len(comps) else None


# offset from pads
K = json.load(open(KC))
kp = {(p['ref'], p['pad']): p['pos'] for p in K['pads']}
raw_pads = []
for t, subs in split_bin(d['Pads6/Data'], 6):
    s = subs[4]
    name = subs[0][1:].decode('latin1')
    comp = struct.unpack_from('<H', s, 7)[0]
    x, y = [v * U for v in struct.unpack_from('<2i', s, 13)]
    raw_pads.append((ref(comp), name, x, y))
dxs, dys = [], []
for r, n, x, y in raw_pads:
    q = kp.get((r, n))
    if q:
        dxs.append(q[0] - x); dys.append(q[1] - y)
dxs.sort(); dys.sort()
OX, OY = dxs[len(dxs) // 2], dys[len(dys) // 2]
spread = max(abs(v - OX) for v in dxs), max(abs(v - OY) for v in dys)
print('offset', OX, OY, 'max dev', spread)


def B(x, y):
    return [round(x * U + OX, 5), round(y * U + OY, 5)]


out = {'offset': [OX, OY], 'comps': [], 'bodies': [], 'ov_arcs': [], 'ov_tracks': [], 'ov_fills': [], 'texts': [],
       'cu_counts': {}}
for i, c in enumerate(comps):
    out['comps'].append({'i': i, 'ref': c.get('SOURCEDESIGNATOR'), 'x': B(float(c['X'].replace('mil', '')) * 1e4, 0)[0],
                         'y': B(0, float(c['Y'].replace('mil', '')) * 1e4)[1], 'rot': float(c.get('ROTATION', '0')),
                         'layer': c.get('LAYER'), 'pattern': c.get('PATTERN'), 'nameon': c.get('NAMEON'),
                         'commenton': c.get('COMMENTON')})
# 3D bodies
for t, subs in split_bin(d['ComponentBodies6/Data'], 1):
    s = subs[0]
    L = s[0]
    comp = struct.unpack_from('<H', s, 7)[0]
    i = 18
    n = struct.unpack_from('<I', s, i)[0]; i += 4
    props = kv(s[i:i + n]); i += n
    nv = struct.unpack_from('<I', s, i)[0]; i += 4
    pts = [struct.unpack_from('<dd', s, i + 16 * k) for k in range(nv)]

    def mil(v):
        return float(v.replace('mil', '')) * 0.0254 if v else None
    out['bodies'].append({'ref': ref(comp), 'L': L, 'v7layer': props.get('V7_LAYER'), 'side': props.get('BODYPROJECTION'),
                          'h': mil(props.get('OVERALLHEIGHT')), 'so': mil(props.get('STANDOFFHEIGHT')),
                          'outline': [B(x, y) for x, y in pts], 'id': props.get('IDENTIFIER'),
                          'model': props.get('MODELID') or props.get('MODEL.NAME')})
# arcs (overlay + copper count)
for t, subs in split_bin(d['Arcs6/Data'], 1):
    s = subs[0]
    L = s[0]
    net, poly, comp = struct.unpack_from('<HHH', s, 3)
    cx, cy, r = [v * U for v in struct.unpack_from('<3i', s, 13)]
    sa, ea = struct.unpack_from('<dd', s, 25)
    w = struct.unpack_from('<i', s, 41)[0] * U
    if L in (33, 34):
        out['ov_arcs'].append({'L': L, 'owner': ref(comp) if comp != 0xffff else None, 'c': B(cx / U, cy / U), 'r': r,
                               'sa': sa, 'ea': ea, 'w': w})
    else:
        out['cu_counts']['arc_L%d' % L] = out['cu_counts'].get('arc_L%d' % L, 0) + 1
for t, subs in split_bin(d['Tracks6/Data'], 1):
    s = subs[0]
    L = s[0]
    comp = struct.unpack_from('<H', s, 7)[0]
    x1, y1, x2, y2, w = [v * U for v in struct.unpack_from('<5i', s, 13)]
    if L in (33, 34):
        out['ov_tracks'].append({'L': L, 'owner': ref(comp) if comp != 0xffff else None, 'a': B(x1 / U, y1 / U),
                                 'b': B(x2 / U, y2 / U), 'w': w})
for t, subs in split_bin(d['Fills6/Data'], 1):
    s = subs[0]
    L = s[0]
    comp = struct.unpack_from('<H', s, 7)[0]
    x1, y1, x2, y2 = [v * U for v in struct.unpack_from('<4i', s, 13)]
    rot = struct.unpack_from('<d', s, 29)[0]
    rec = {'L': L, 'owner': ref(comp) if comp != 0xffff else None, 'a': B(x1 / U, y1 / U), 'b': B(x2 / U, y2 / U), 'rot': rot}
    if L in (33, 34):
        out['ov_fills'].append(rec)
    out['cu_counts']['fill_L%d' % L] = out['cu_counts'].get('fill_L%d' % L, 0) + 1
for t, subs in split_bin(d['Regions6/Data'], 1):
    s = subs[0]
    L = s[0]
    out['cu_counts']['region_L%d' % L] = out['cu_counts'].get('region_L%d' % L, 0) + 1
for t, subs in split_bin(d['Texts6/Data'], 2):
    s, tx = subs[0], subs[1]
    L = s[0]
    comp = struct.unpack_from('<H', s, 7)[0]
    x, y, h = [v * U for v in struct.unpack_from('<3i', s, 13)]
    rot = struct.unpack_from('<d', s, 27)[0]
    sw = struct.unpack_from('<i', s, 43)[0] * U
    out['texts'].append({'L': L, 'owner': ref(comp) if comp != 0xffff else None, 'pos': B(x / U, y / U), 'h': h,
                         'rot': rot, 'stroke': sw, 'text': tx[1:].decode('latin1', errors='replace') if tx else '',
                         'is_comment': s[40] if len(s) > 40 else None, 'is_designator': s[41] if len(s) > 41 else None})
json.dump(out, open(OUT, 'w'))
print('comps %d bodies %d ov_arcs %d ov_tracks %d ov_fills %d texts %d cu %s' % (
    len(out['comps']), len(out['bodies']), len(out['ov_arcs']), len(out['ov_tracks']), len(out['ov_fills']),
    len(out['texts']), out['cu_counts']))
