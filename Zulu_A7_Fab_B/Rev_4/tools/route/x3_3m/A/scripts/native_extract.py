"""native_extract.py <PcbDoc copy> <out.json> -- Tracks6 / Vias6 in native board coordinates (mm, unrounded) for
emit_delta key checks (tools/route/sync/prep/scripts/native_keys.py format)."""
import json, struct, sys
import olefile
U = 2.54e-6
LAYER = {1: 'Top Layer', 4: 'L2-GND', 2: 'L3-SIG', 3: 'L4-SIG', 5: 'L5-VCC3V3', 32: 'Bottom Layer'}
STACK = ['Top Layer', 'L2-GND', 'L3-SIG', 'L4-SIG', 'L5-VCC3V3', 'Bottom Layer']
f = olefile.OleFileIO(sys.argv[1])
def kvs(stream, key):
    d = f.openstream(stream).read().decode('latin-1', 'replace')
    out = []
    for r in (x for x in d.split(chr(0)) if key in x):
        kv = {}
        for item in r.strip('|').split('|'):
            if '=' in item:
                k, v = item.split('=', 1); kv[k] = v
        out.append(kv)
    return out
nets = {i: kv.get('NAME') for i, kv in enumerate(kvs('Nets6/Data', 'NAME='))}
b6 = kvs('Board6/Data', 'ORIGINX')
origin = (b6[0].get('ORIGINX'), b6[0].get('ORIGINY')) if b6 else None
d = f.openstream('Tracks6/Data').read()
tracks = []
i = 0
while i + 5 <= len(d):
    t = d[i]; ln = struct.unpack('<I', d[i + 1:i + 5])[0]; b = d[i + 5:i + 5 + ln]; i += 5 + ln
    if t != 4:
        continue
    net = struct.unpack('<h', b[3:5])[0]
    poly = struct.unpack('<H', b[5:7])[0]
    comp = struct.unpack('<H', b[7:9])[0]
    tracks.append(dict(layer=LAYER.get(b[0], str(b[0])), net=nets.get(net) if net >= 0 else None, polygon=poly,
                       comp=None if comp == 65535 else comp, keepout=(b[2] == 2),
                       flags=b[1], x1=struct.unpack('<i', b[13:17])[0] * U, y1=struct.unpack('<i', b[17:21])[0] * U,
                       x2=struct.unpack('<i', b[21:25])[0] * U, y2=struct.unpack('<i', b[25:29])[0] * U,
                       w=struct.unpack('<i', b[29:33])[0] * U))
d = f.openstream('Vias6/Data').read()
vias = []
i = 0
while i + 5 <= len(d):
    t = d[i]; ln = struct.unpack('<I', d[i + 1:i + 5])[0]; b = d[i + 5:i + 5 + ln]; i += 5 + ln
    if t != 3:
        continue
    net = struct.unpack('<h', b[3:5])[0]
    lo, hi = b[29], b[30]
    i0, i1 = sorted((STACK.index(LAYER[lo]), STACK.index(LAYER[hi])))
    vias.append(dict(net=nets.get(net) if net >= 0 else None, x=struct.unpack('<i', b[13:17])[0] * U,
                     y=struct.unpack('<i', b[17:21])[0] * U, size=struct.unpack('<i', b[21:25])[0] * U,
                     hole=struct.unpack('<i', b[25:29])[0] * U, span=STACK[i0:i1 + 1]))
json.dump({'origin': origin, 'tracks': tracks, 'vias': vias}, open(sys.argv[2], 'w'))
from collections import Counter
print('tracks', len(tracks), 'vias', len(vias), 'origin', origin, 'track layers', Counter(t['layer'] for t in tracks),
      'flags', Counter(t['flags'] for t in tracks), 'poly!=65535', sum(1 for t in tracks if t['polygon'] != 65535),
      'comp', sum(1 for t in tracks if t['comp'] is not None))
