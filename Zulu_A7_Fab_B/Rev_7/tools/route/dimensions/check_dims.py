"""check_dims.py [--pcb PcbDoc] [--before OLD.PcbDoc]: the layer Dimensions of the saved board against dims.json and the board's own pads
(python -B, needs olefile).  With --before it also proves that no other primitive of the board changed."""
import collections, json, os, re, struct, sys
import olefile
import dimgeo as G
U = 2.54e-6; LAYER = 61; V = lambda k, z=None: sys.argv[sys.argv.index(k) + 1] if k in sys.argv else z
PCB = V('--pcb', G.HERE + '/../../../Imported zulu_a7.PrjPcb/zulu_a7_fab_b.PcbDoc')


def recs(o, s):
    d, i, out = o.openstream(s + '/Data').read(), 0, []
    while i < len(d):
        t, n = d[i], struct.unpack('<I', d[i + 1:i + 5])[0]; b = [d[i + 5:i + 5 + n]]; i += 5 + n
        if t == 5: m = struct.unpack('<I', d[i:i + 4])[0]; b.append(d[i + 4:i + 4 + m]); i += 4 + m
        out.append(b)
    return out


def text_core(r):
    """A text record without what a save may rewrite: the bytes behind the two font names (never cleared) and the WideStrings6 index."""
    q = bytearray(r); q[115:119] = bytes(4)
    for s, e in ((46, 110), (161, 225)):
        k = s
        while q[k:k + 2] != b'\0\0' and k < e: k += 2
        q[k:e] = bytes(e - k)
    return bytes(q)


o = olefile.OleFileIO(PCB); M = json.load(open(G.HERE + '/../human_route/model_base.json')); g = G.build(M); bad = 0
b6 = o.openstream('Board6/Data').read().decode('latin1'); name = re.search(r'\|LAYER%dNAME=([^|]*)' % LAYER, b6).group(1); on = re.search(r'\|LAYER%dMECHENABLED=(\w+)' % LAYER, b6).group(1)
print('layer', LAYER, name, 'enabled', on); bad += (name, on) != ('Dimensions', 'TRUE')
key = lambda x1, y1, x2, y2: tuple(sorted([(round(x1, 3), round(y1, 3)), (round(x2, 3), round(y2, 3))]))
got = [struct.unpack('<5i', r[0][13:33]) for r in recs(o, 'Tracks6') if r[0][0] == LAYER]; got = [key(*[c * U for c in q[:4]]) for q in got]
want = [key(*t[:4]) for q in g for t in q['tracks']]
def near(a, b): return all(abs(p - q) <= 0.0015 for m, n in zip(a, b) for p, q in zip(m, n))
left = list(got); miss = 0
for w in want:
    k = next((i for i, x in enumerate(left) if near(w, x) or near((w[1], w[0]), x)), None)
    if k is None: miss += 1
    else: left.pop(k)
print('lines on the layer %d, planned %d, missing %d, extra %d' % (len(got), len(want), miss, len(left))); bad += miss + len(left)
tx = sorted(r[1][1:].decode('latin1') for r in recs(o, 'Texts6') if r[0][0] == LAYER); wt = sorted(q['text'][0] for q in g)
print('texts', tx == wt, ' '.join(tx)); bad += tx != wt
if V('--before'):
    p = olefile.OleFileIO(V('--before'))
    for s, cut in (('Tracks6', None), ('Arcs6', None), ('Vias6', None), ('Pads6', None), ('Fills6', None), ('Texts6', None)):
        if s in ('Vias6', 'Pads6', 'Fills6', 'Arcs6'):
            same = p.openstream(s + '/Data').read() == o.openstream(s + '/Data').read(); print('%-9s byte for byte %s' % (s, same))
            if same: continue
            print('   sizes', len(p.openstream(s + '/Data').read()), len(o.openstream(s + '/Data').read())); bad += 1; continue
        f = lambda r: (text_core(r[0]), r[1]) if s == 'Texts6' else (r[0],)
        a, b = collections.Counter(f(r) for r in recs(p, s) if r[0][0] != LAYER), collections.Counter(f(r) for r in recs(o, s) if r[0][0] != LAYER)
        print('%-9s other layers: before %d after %d, gone %d, new %d' % (s, sum(a.values()), sum(b.values()), sum((a - b).values()), sum((b - a).values()))); bad += a != b
        if s == 'Texts6': print(''.join('   %s %s\n' % (w, x[1][1:].decode('latin1')) for w, c in (('gone', a - b), ('new', b - a)) for x in c), end='')
    for s in ('Regions6', 'ShapeBasedRegions6', 'Polygons6', 'Rules6', 'Nets6', 'Components6', 'ComponentBodies6', 'ShapeBasedComponentBodies6', 'BoardRegions', 'Classes6'):
        print('%-28s byte for byte %s' % (s, p.openstream(s + '/Data').read() == o.openstream(s + '/Data').read()))
print('CHECK_DIMS', 'FAIL' if bad else 'PASS'); sys.exit(bool(bad))
