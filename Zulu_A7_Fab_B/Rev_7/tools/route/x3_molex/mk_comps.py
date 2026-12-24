"""comps_base.json: ref, side, rotation, footprint and origin of every part, read from the PcbDoc with olefile (read-only).

    python -B mk_comps.py <PcbDoc> <out.json>
"""
import json
import math
import sys

import olefile


def recs(b):
    o = 0
    while o < len(b):
        n = int.from_bytes(b[o:o + 4], 'little')
        yield dict(kv.split('=', 1) for kv in b[o + 4:o + 4 + n].rstrip(b'\0').decode('latin-1').strip('|').split('|') if '=' in kv)
        o += 4 + n


def mil(v):
    return float(v.replace('mil', '')) * 0.0254


f = olefile.OleFileIO(sys.argv[1])
bd = {}
for r in recs(f.openstream('Board6/Data').read()):
    bd.update(r)
ox, oy = mil(bd['ORIGINX']), mil(bd['ORIGINY'])
out = [{'ref': c['SOURCEDESIGNATOR'], 'layer': c['LAYER'], 'rot': round(float(c['ROTATION']) % 360, 3), 'pattern': c['PATTERN'],
        'x': round(mil(c['X']) - ox, 4), 'y': round(mil(c['Y']) - oy, 4)} for c in recs(f.openstream('Components6/Data').read())]
assert all(math.isfinite(c['x']) for c in out)
json.dump({'comps': out}, open(sys.argv[2], 'w', newline='\n'), indent=0)
print(len(out), 'parts')
