"""Read-only raw decode (olefile) of an Altium PcbDoc's overlay silk and component flags, for the mount_fix merge.

    python silk_decode.py <board.PcbDoc> [out.json]

Texts6 / Arcs6 / Tracks6 records on the overlay layers (33 Top Overlay, 34 Bottom Overlay) with their owner component
(None = free primitive), Components6 key fields (LAYER, X, Y, ROTATION, NAMEON, COMMENTON, PATTERN). Coordinates are
board-relative mm: this board's Board6 ORIGINX/ORIGINY are 0 mil, so file units (1e-4 mil) * 2.54e-6 = mm, the same
frame as route_model.py (checked against the cathode dots and the free texts DONE/RXTX/X1).
Record offsets (KiCad altium_parser): Texts6 component @7, position @13, height @21, rotation @27, stroke @36;
Arcs6 component @7, centre @13, radius @21, start/end angle @25/@33, width @41; Tracks6 component @7, ends @13..@25,
width @29."""
import json
import re
import struct
import sys

import olefile

U = 2.54e-6
LAYERS = {33: 'Top Overlay', 34: 'Bottom Overlay'}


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
    return out


def kv(r):
    t = r.decode('latin1').strip('\x00')
    dd = {}
    for p in t.split('|'):
        if '=' in p:
            k, v = p.split('=', 1)
            dd[k] = v
    return dd


def mil(s):
    return float(s.replace('mil', '')) * 0.0254


def decode(path):
    d = load(path)
    b = kv(d['Board6/Data'])
    assert mil(b.get('ORIGINX', '0mil')) == 0 and mil(b.get('ORIGINY', '0mil')) == 0, 'board origin is not 0,0'
    comps = [kv(r) for r in split_ascii(d['Components6/Data'])]

    def ref(i):
        return None if i == 0xFFFF else (comps[i].get('SOURCEDESIGNATOR') if i < len(comps) else '?%d' % i)
    out = {'texts': [], 'arcs': [], 'tracks': [], 'comps': {}}
    for c in comps:
        out['comps'][c.get('SOURCEDESIGNATOR')] = {
            'layer': c.get('LAYER'), 'x': round(mil(c.get('X', '0mil')), 4), 'y': round(mil(c.get('Y', '0mil')), 4),
            'rot': float(c.get('ROTATION', '0').strip()), 'NameOn': c.get('NAMEON') == 'TRUE',
            'CommentOn': c.get('COMMENTON') == 'TRUE', 'pattern': c.get('PATTERN')}
    for _, (s, txt) in split_bin(d['Texts6/Data'], 2):
        if s[0] not in LAYERS:
            continue
        x, y, h = struct.unpack_from('<3i', s, 13)
        out['texts'].append({'layer': LAYERS[s[0]], 'owner': ref(struct.unpack_from('<H', s, 7)[0]),
                             'text': txt[1:].decode('latin1', errors='replace') if txt else '',
                             'x': round(x * U, 4), 'y': round(y * U, 4), 'h': round(h * U, 4),
                             'stroke': round(struct.unpack_from('<I', s, 36)[0] * U, 4),
                             'rot': struct.unpack_from('<d', s, 27)[0]})
    for _, (s,) in split_bin(d['Arcs6/Data'], 1):
        if s[0] not in LAYERS:
            continue
        x, y = struct.unpack_from('<2i', s, 13)
        sa, ea = struct.unpack_from('<2d', s, 25)
        out['arcs'].append({'layer': LAYERS[s[0]], 'owner': ref(struct.unpack_from('<H', s, 7)[0]),
                            'x': round(x * U, 4), 'y': round(y * U, 4),
                            'r': round(struct.unpack_from('<I', s, 21)[0] * U, 4),
                            'w': round(struct.unpack_from('<I', s, 41)[0] * U, 4), 'sa': sa, 'ea': ea})
    for _, (s,) in split_bin(d['Tracks6/Data'], 1):
        if s[0] not in LAYERS:
            continue
        x1, y1, x2, y2 = struct.unpack_from('<4i', s, 13)
        out['tracks'].append({'layer': LAYERS[s[0]], 'owner': ref(struct.unpack_from('<H', s, 7)[0]),
                              'x1': round(x1 * U, 4), 'y1': round(y1 * U, 4), 'x2': round(x2 * U, 4),
                              'y2': round(y2 * U, 4), 'w': round(struct.unpack_from('<I', s, 29)[0] * U, 4)})
    return out


if __name__ == '__main__':
    o = decode(sys.argv[1])
    if len(sys.argv) > 2:
        json.dump(o, open(sys.argv[2], 'w'), indent=0)
    print('overlay: %d texts, %d arcs, %d tracks; %d components' % (len(o['texts']), len(o['arcs']), len(o['tracks']),
                                                                    len(o['comps'])))
