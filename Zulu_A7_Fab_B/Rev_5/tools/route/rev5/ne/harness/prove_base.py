"""prove_base.py -- base.json == the Rev 4 PcbDoc + the two TCK tracks (r5lib.TCK_FIX)?  Own binary read (olefile + struct; none of the project's parsers)
of Nets6, Components6, Pads6, Tracks6, Vias6: multiset comparison of every pad, copper track and via to 0.5 um."""
import json
import os
import struct
import sys
from collections import Counter
import olefile
sys.dont_write_bytecode = True
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import r5lib as L  # noqa: E402  (paths and md5 only)
U = 2.54e-6
ID = {1: 'Top Layer', 2: 'L3-SIG', 3: 'L4-SIG', 4: 'L2-GND', 5: 'L5-VCC3V3', 32: 'Bottom Layer'}
ST = ['Top Layer', 'L2-GND', 'L3-SIG', 'L4-SIG', 'L5-VCC3V3', 'Bottom Layer']
pcb = L.pcb()
f = olefile.OleFileIO(pcb)


def i32(b, o):
    return struct.unpack('<i', b[o:o + 4])[0] * U


def u16(b, o):
    return struct.unpack('<H', b[o:o + 2])[0]


def text(name):
    d, i, out = f.openstream(name + '/Data').read(), 0, []
    while i + 4 <= len(d):
        n = struct.unpack('<I', d[i:i + 4])[0] & 0xFFFFFF
        out.append(dict(kv.split('=', 1) for kv in d[i + 4:i + 4 + n].rstrip(b'\0').decode('latin-1').split('|') if '=' in kv))
        i += 4 + n
    return out


def binary(name, nsub):
    d, i, out = f.openstream(name + '/Data').read(), 0, []
    while i < len(d):
        t, i, subs = d[i], i + 1, []
        for _ in range(nsub):
            n = struct.unpack('<I', d[i:i + 4])[0]
            subs.append(d[i + 4:i + 4 + n])
            i += 4 + n
        out.append((t, subs))
    return out


nets = [r.get('NAME', '') for r in text('Nets6')]
comps = [r.get('SOURCEDESIGNATOR', '') for r in text('Components6')]
box = text('Board6')[0]
vtx = [(round(float(box['VX%d' % k][:-3]) * 0.0254, 3), round(float(box['VY%d' % k][:-3]) * 0.0254, 3)) for k in range(20) if 'VX%d' % k in box]


def net(b):
    n = u16(b, 3)
    return '' if n == 0xFFFF else nets[n]


r3 = lambda v: round(v * 2000) / 2000.0  # noqa: E731
tr = Counter()
skipped = Counter()
for t, (b,) in binary('Tracks6', 1):
    if b[0] not in ID or u16(b, 3) == 0xFFFF:
        skipped[b[0]] += 1
        continue
    e = sorted([(r3(i32(b, 13)), r3(i32(b, 17))), (r3(i32(b, 21)), r3(i32(b, 25)))])
    tr[(net(b), ID[b[0]], r3(i32(b, 29)), e[0], e[1])] += 1
vi = Counter()
for t, (b,) in binary('Vias6', 1):
    a, z = ID[b[29]], ID[b[30]]
    vi[(net(b), r3(i32(b, 13)), r3(i32(b, 17)), r3(i32(b, 21)), r3(i32(b, 25)), a, z)] += 1
pd, geo = {}, {}
for t, s in binary('Pads6', 6):
    name, b = s[0][1:1 + s[0][0]].decode('latin-1'), s[4]
    c = u16(b, 7)
    rot = struct.unpack('<d', b[52:60])[0]
    top, bot = (i32(b, 21), i32(b, 25)), (i32(b, 37), i32(b, 41))
    w, h = top if b[0] != 32 else bot
    if int(round(rot / 90.0)) % 2:
        w, h = h, w
    pd[('' if c == 0xFFFF else comps[c], name)] = (net(b), i32(b, 13), i32(b, 17), w, h, i32(b, 45), b[0], i32(s[5], 263) if len(s[5]) >= 267 and s[5][262] == 2 else 0.0)
M = json.load(open(L.BASE))
mt = Counter((t['net'], t['layer'], r3(t['w'])) + tuple(sorted([(r3(t['x1']), r3(t['y1'])), (r3(t['x2']), r3(t['y2']))])) for t in M['tracks'])
mv = Counter()
for v in M['vias']:
    s = v.get('span') or [v['from'], v['to']]
    mv[(v['net'], r3(v['x']), r3(v['y']), r3(v['size']), r3(v['hole']), s[0], s[-1])] += 1


def near(A, B):
    """leftovers of a multiset difference that still pair within 1 um (rounding at the cell border)"""
    a, b = list((A - B).elements()), list((B - A).elements())
    fl = lambda k: [x for q in k for x in (q if isinstance(q, tuple) else (q,))]  # noqa: E731
    left = []
    for k in a:
        m = next((q for q in b if all((abs(x - y) < 0.0011 if isinstance(x, float) else x == y) for x, y in zip(fl(k), fl(q)))), None)
        if m is None:
            left.append(k)
        else:
            b.remove(m)
    return left, b


bad = []
mp = {(p['ref'], p['pad']): p for p in M['pads']}
for k in sorted(set(mp) | set(pd)):
    if k not in mp or k not in pd:
        bad.append('pad only in %s: %s %s' % ('json' if k in mp else 'PcbDoc', k, pd.get(k)))
        continue
    p, q = mp[k], pd[k]
    d = [p['net'] == q[0], abs(p['x'] - q[1]) < .0011, abs(p['y'] - q[2]) < .0011, abs((p['drill'] or 0) - max(q[5], q[7])) < .0011]
    s = [abs(p['w'] - q[3]) < .0011, abs(p['h'] - q[4]) < .0011]
    if not all(d):
        bad.append('pad %s json %s PcbDoc %s' % (k, (p['net'], p['x'], p['y'], p['drill']), q))
    elif not all(s):
        geo[k] = ((p['w'], p['h'], p.get('layer_wh')), (round(q[3], 4), round(q[4], 4)))
for p, q in L.TCK_FIX:                              # the only intended difference
    tr[('TCK', 'L3-SIG', r3(0.0762)) + tuple(sorted([tuple(r3(c) for c in p), tuple(r3(c) for c in q)]))] += 1
lt, lv = near(tr, mt), near(vi, mv)
print('PcbDoc md5 %s  base.json md5 %s' % (L.md5(pcb), L.md5(L.BASE)))
print('outline vertices %s' % vtx)
print('counts PcbDoc + TCK fix: pads %d, copper tracks with a net %d, vias %d, nets %d | base.json: %d, %d, %d' % (
    len(pd), sum(tr.values()), sum(vi.values()), len(nets), len(M['pads']), len(M['tracks']), len(M['vias'])))
print('slotted holes (json drill = slot length): %s' % {k: (round(q[5], 3), round(q[7], 3)) for k, q in pd.items() if q[7]})
print('other tracks by layer id (overlay / mechanical / no net): %s' % dict(skipped))
print('pads differing in ref / pad / net / x / y / drill: %d; tracks differing %d + %d; vias differing %d + %d' % (
    len(bad), len(lt[0]), len(lt[1]), len(lv[0]), len(lv[1])))
print('pads whose size field differs (rotated or padstack pads): %d %s' % (len(geo), list(geo.items())[:6]))
for x in (bad + lt[0] + lt[1] + lv[0] + lv[1])[:20]:
    print('  ', x)
ok = not bad and not any(lt) and not any(lv) and L.md5(L.BASE) == L.BASE_MD5
print('PASS' if ok else 'FAIL')
sys.exit(0 if ok else 1)
