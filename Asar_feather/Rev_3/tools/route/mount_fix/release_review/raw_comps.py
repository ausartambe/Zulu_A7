"""Independent review 2026-12-02: read Components6 records straight from a PcbDoc copy (olefile), READ-ONLY.
python raw_comps.py BOARD.PcbDoc OUT.json"""
import json, struct, sys
import olefile

def records(data):
    i, out = 0, []
    while i + 4 <= len(data):
        n = struct.unpack('<I', data[i:i + 4])[0]
        i += 4
        s = data[i:i + n].rstrip(b'\x00').decode('latin-1')
        i += n
        d = {}
        for kv in s.split('|'):
            if '=' in kv:
                k, v = kv.split('=', 1)
                d[k.upper()] = v
        out.append(d)
    return out

def mil(v):
    v = v.strip()
    if v.endswith('mil'):
        v = v[:-3]
    return float(v) * 0.0254

ole = olefile.OleFileIO(sys.argv[1])
b6 = records(ole.openstream('Board6/Data').read())[0]
ox, oy = mil(b6.get('ORIGINX', '0')), mil(b6.get('ORIGINY', '0'))
comps = records(ole.openstream('Components6/Data').read())
out = []
for c in comps:
    out.append({k: c.get(k) for k in ('SOURCEDESIGNATOR', 'LAYER', 'ROTATION', 'X', 'Y', 'PATTERN', 'NAMEON', 'COMMENTON')})
    out[-1]['x_mm'] = round(mil(c['X']) - ox, 4)
    out[-1]['y_mm'] = round(mil(c['Y']) - oy, 4)
json.dump({'origin_mm': [ox, oy], 'comps': out}, open(sys.argv[2], 'w'), indent=0)
print(len(out), 'components; origin', ox, oy)
