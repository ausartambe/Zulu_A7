"""final_check: independent raw (olefile) decoder of an Altium PcbDoc, read-only. Written 2026-12-02 for the
mount_fix final check; offsets follow KiCad's altium_parser (same as the study checker) and are cross-checked
against model_base.json in fc_check.py."""
import struct

import olefile

U = 2.54e-6
LID = {1: 'Top Layer', 4: 'L2-GND', 2: 'L3-SIG', 3: 'L4-SIG', 5: 'L5-VCC3V3', 32: 'Bottom Layer'}
STACK = ['Top Layer', 'L2-GND', 'L3-SIG', 'L4-SIG', 'L5-VCC3V3', 'Bottom Layer']


def load(path):
    o = olefile.OleFileIO(path)
    d = {'/'.join(e): o.openstream(e).read() for e in o.listdir(streams=True, storages=False)}
    o.close()
    return d


def split_bin(s, nsub):
    i, out = 0, []
    while i < len(s):
        t = s[i]
        i += 1
        subs = []
        for _ in range(nsub):
            n = struct.unpack_from('<I', s, i)[0]
            i += 4
            subs.append(s[i:i + n])
            i += n
        out.append((t, subs))
    assert i == len(s)
    return out


def split_ascii(s):
    i, out = 0, []
    while i < len(s):
        n = struct.unpack_from('<I', s, i)[0]
        i += 4
        out.append(s[i:i + n])
        i += n
    assert i == len(s)
    return out


def kv(r):
    t = r.decode('latin1').strip(chr(0))
    dd = {}
    for p in t.split('|'):
        if '=' in p:
            k, v = p.split('=', 1)
            dd[k] = v
    return dd


def mil(v):
    v = v.strip()
    if v.endswith('mil'):
        return float(v[:-3]) * 0.0254
    if v.endswith('mm'):
        return float(v[:-2])
    return float(v) * 0.0254


def rules(d):
    s = d['Rules6/Data']
    i, out = 0, []
    while i < len(s):
        i += 2
        n = struct.unpack_from('<I', s, i)[0]
        i += 4
        out.append(kv(s[i:i + n]))
        i += n
    return out


def decode(path):
    d = load(path)
    nets = [kv(r).get('NAME') for r in split_ascii(d['Nets6/Data'])]
    comps = [kv(r) for r in split_ascii(d['Components6/Data'])]

    def nn(i):
        return nets[i] if i < len(nets) else ''

    def ref(i):
        return None if i == 0xFFFF else (comps[i].get('SOURCEDESIGNATOR') if i < len(comps) else '?')
    out = {'nets': nets, 'comps': comps, 'board6': kv(d['Board6/Data']), 'rules': rules(d)}
    T = []
    for _, (s,) in split_bin(d['Tracks6/Data'], 1):
        x1, y1, x2, y2, w = struct.unpack_from('<4iI', s, 13)
        T.append({'L': s[0], 'net': nn(struct.unpack_from('<H', s, 3)[0]),
                  'poly': struct.unpack_from('<H', s, 5)[0], 'comp': ref(struct.unpack_from('<H', s, 7)[0]),
                  'x1': x1 * U, 'y1': y1 * U, 'x2': x2 * U, 'y2': y2 * U, 'w': w * U})
    out['tracks'] = T
    A = []
    for _, (s,) in split_bin(d['Arcs6/Data'], 1):
        x, y = struct.unpack_from('<2i', s, 13)
        r = struct.unpack_from('<I', s, 21)[0]
        sa, ea = struct.unpack_from('<2d', s, 25)
        A.append({'L': s[0], 'net': nn(struct.unpack_from('<H', s, 3)[0]), 'comp': ref(struct.unpack_from('<H', s, 7)[0]),
                  'poly': struct.unpack_from('<H', s, 5)[0],
                  'x': x * U, 'y': y * U, 'r': r * U, 'sa': sa, 'ea': ea, 'w': struct.unpack_from('<I', s, 41)[0] * U})
    out['arcs'] = A
    V = []
    for _, (s,) in split_bin(d['Vias6/Data'], 1):
        x, y, dia, hole = struct.unpack_from('<2i2I', s, 13)
        V.append({'net': nn(struct.unpack_from('<H', s, 3)[0]), 'comp': ref(struct.unpack_from('<H', s, 7)[0]),
                  'x': x * U, 'y': y * U, 'size': dia * U, 'hole': hole * U, 'lo': s[29], 'hi': s[30],
                  'flags1': s[1], 'micro': s[312] if len(s) > 312 else None})
    out['vias'] = V
    P = []
    for _, subs in split_bin(d['Pads6/Data'], 6):
        s = subs[4]
        name = subs[0][1:].decode('latin1')
        net, _, comp = struct.unpack_from('<HHH', s, 3)
        x, y, tx, ty, mx, my, bx, by, h = struct.unpack_from('<2i7I', s, 13)
        rot = struct.unpack_from('<d', s, 52)[0]
        P.append({'ref': ref(comp), 'pad': name, 'net': nn(net), 'L': s[0], 'x': x * U, 'y': y * U,
                  'top': (tx * U, ty * U, s[49]), 'mid': (mx * U, my * U, s[50]), 'bot': (bx * U, by * U, s[51]),
                  'hole': h * U, 'rot': rot, 'plated': s[60], 'sub5': subs[5], 'raw': s})
    out['pads'] = P
    F = []
    for _, (s,) in split_bin(d['Fills6/Data'], 1):
        x1, y1, x2, y2 = struct.unpack_from('<4i', s, 13)
        rot = struct.unpack_from('<d', s, 29)[0]
        F.append({'L': s[0], 'net': nn(struct.unpack_from('<H', s, 3)[0]), 'comp': ref(struct.unpack_from('<H', s, 7)[0]),
                  'x1': x1 * U, 'y1': y1 * U, 'x2': x2 * U, 'y2': y2 * U, 'rot': rot})
    out['fills'] = F
    R = []
    for key in ('Regions6/Data', 'ShapeBasedRegions6/Data'):
        if key not in d:
            continue
        for _, (s,) in split_bin(d[key], 1):
            net, poly, comp = struct.unpack_from('<HHH', s, 3)
            holes = struct.unpack_from('<H', s, 14)[0]
            i = 18
            n = struct.unpack_from('<I', s, i)[0]
            i += 4
            props = kv(s[i:i + n])
            i += n
            nv = struct.unpack_from('<I', s, i)[0]
            i += 4
            pts = []
            if key.startswith('Shape'):
                for _k in range(nv + 1):
                    xx, yy = struct.unpack_from('<2i', s, i + 1)
                    i += 37
                    pts.append((xx * U, yy * U))
            else:
                for _k in range(nv):
                    xx, yy = struct.unpack_from('<2d', s, i)
                    i += 16
                    pts.append((xx * U, yy * U))
            R.append({'src': key.split('/')[0], 'L': s[0], 'net': nn(net), 'poly': poly, 'comp': ref(comp),
                      'kind': props.get('KIND', ''), 'props': props, 'pts': pts, 'nholes': holes})
    out['regions'] = R
    TX = []
    for _, (s, txt) in split_bin(d['Texts6/Data'], 2):
        x, y, h = struct.unpack_from('<2iI', s, 13)
        TX.append({'L': s[0], 'comp': ref(struct.unpack_from('<H', s, 7)[0]), 'x': x * U, 'y': y * U, 'h': h * U,
                   'rot': struct.unpack_from('<d', s, 27)[0], 'stroke': struct.unpack_from('<I', s, 36)[0] * U,
                   'text': txt[1:].decode('latin1', errors='replace') if txt else '', 'raw': s})
    out['texts'] = TX
    out['polygons'] = [kv(r) for r in split_ascii(d['Polygons6/Data'])] if 'Polygons6/Data' in d else []
    return out
