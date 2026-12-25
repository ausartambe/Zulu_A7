"""Extra read-only measurements of the saved Asar Rev 4 board after the finishing pass (2026-12-24 review).

  fills      GND_TOP / GND_BOTTOM / V1_MID: pieces, smallest piece, nearest NPTH wall, nearest board edge, area inside the panel tab windows
  vias       new vias (not byte-identical in the backup): which sit in a pad; stacked-laser site counts before/after
  connect    pads of the direct-connect rules and C38: which pour pieces they touch
  microvia   the saved board against Asar_feather.PrjPcb/asar_feather.PcbDoc.pre-microvia (mark_microvias.py's backup)
  drc        the Project Outputs DRC report: time, violations, waived
python -B extra_measures.py
"""
import sys, os, math, re, struct, collections
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import olefile
import stream_diff as sd

PRE = os.path.join(os.path.dirname(sd.SAVED), 'asar_feather.PcbDoc.pre-microvia')
DRC = os.path.join(os.path.dirname(sd.SAVED), 'Project Outputs for asar_feather', 'Design Rule Check - asar_feather.drc')
TABS = {'S-W': (2.6, 0, 5.2, 1.0), 'S-E': (45.6, 0, 48.2, 1.0), 'N-W': (2.6, 21.86, 6.0, 22.86), 'N-E': (45.6, 21.86, 48.2, 22.86), 'W': (0, 2.6, 1.0, 5.2)}


def inside(p, r):
    return r['bb'][0] <= p[0] <= r['bb'][2] and r['bb'][1] <= p[1] <= r['bb'][3] and sd.poly_dist(p, [r['pts']] + r['holes']) == 0.0


def main():
    SA = sd.streams(olefile.OleFileIO(sd.SAVED)); SB = sd.streams(olefile.OleFileIO(sd.BEFORE))
    PA = sd.pads(SA); RA = sd.regs(SA); VA = sd.vias(SA); VB = sd.vias(SB)
    for r in RA:
        xs = [p[0] for p in r['pts']] or [0]; ys = [p[1] for p in r['pts']] or [0]; r['bb'] = (min(xs), min(ys), max(xs), max(ys))
    print('== fills')
    npth = [z for z in PA if z['hole'] > 0 and z['layer'] == 'Multi' and z['sx'] <= z['hole'] + 1e-3]
    print('non-plated holes (pad size = hole):', [(z['ref'], z['name'], round(z['x'], 3), round(z['y'], 3), round(z['hole'], 3)) for z in npth])
    out = sd.outline_pts(SA)
    for name in ('GND_TOP', 'GND_BOTTOM', 'V1_MID'):
        pcs = [r for r in RA if r['stream'] == 'ShapeBasedRegions6' and r['poly'] == name]
        ar = sorted(sd.area(r['pts']) - sum(sd.area(h) for h in r['holes']) for r in pcs)
        pts = [p for r in pcs for ring in [r['pts']] + r['holes'] for p in sd.ring_pts([ring], .02)]
        dn = min((math.dist(p, (z['x'], z['y'])) - z['hole'] / 2, round(z['x'], 2), round(z['y'], 2)) for p in pts for z in npth)
        de = min(sd.seg(p, a, b) for p in pts for a, b in zip(out, out[1:] + out[:1]))
        tab = {}
        for k, (x0, y0, x1, y1) in TABS.items():
            n = 0; st = .01; x = x0 + st / 2
            while x < x1:
                y = y0 + st / 2
                while y < y1:
                    n += any(inside((x, y), r) for r in pcs); y += st
                x += st
            tab[k] = round(n * st * st, 4)
        print('%-10s pieces %2d, smallest %.3f mm2, total %.1f mm2; nearest NPTH wall %.4f mm (hole at %s, %s); nearest board edge %.4f mm; copper inside tab windows mm2 %s' % (
            name, len(pcs), ar[0], sum(ar), dn[0], dn[1], dn[2], de, tab))
    print('== vias')
    kb = collections.Counter(v['raw'] for v in VB)
    new = [v for v in VA if not kb[v['raw']]]
    for v in sorted(new, key=lambda v: (v['span'], v['x'], v['y'])):
        L = sd.layers_of(v)
        hit = ['%s-%s' % (z['ref'], z['name']) for z in PA if z['layer'] in L and z['layer'] in ('Top Layer', 'Bottom Layer') and sd.pad_dist(z, z['layer'], (v['x'], v['y'])) <= v['size'] / 2]
        hit += ['%s-%s' % (z['ref'], z['name']) for z in PA if z['layer'] == 'Multi' and sd.pad_dist(z, 'Top Layer', (v['x'], v['y'])) <= v['size'] / 2]
        print('  new %-7s %-28s (%6.3f, %6.3f) %.2f/%.2f microvia byte %d  in pad: %s' % (v['net'], '-'.join(v['span']), v['x'], v['y'], v['size'], v['hole'], v['raw'][312], hit))
    for lab, V in (('before', VB), ('after', VA)):
        site = collections.defaultdict(set)
        for v in V:
            site[(round(v['x'], 3), round(v['y'], 3))].add(tuple(v['span']))
        lasers = [k for k, s in site.items() if sum(1 for sp in s if 'L3-SIG' not in sp or 'L4-SIG' not in sp) - sum(1 for sp in s if sp == ('Top Layer', 'Bottom Layer')) >= 3]
        print('  %s: sites with >= 3 stacked laser spans %d' % (lab, len(lasers)))
    print('== connect')
    pour = {n: [r for r in RA if r['stream'] == 'ShapeBasedRegions6' and r['poly'] == n] for n in ('GND_TOP', 'GND_BOTTOM', 'V1_MID')}
    for ref in ('C149', 'C78', 'C85', 'C86', 'C38'):
        for z in [z for z in PA if z['ref'] == ref]:
            L = z['layer']; ol = sd.pad_outline(z, L, .02)
            t = {n: round(min(sd.poly_dist(p, [r['pts']] + r['holes']) for p in ol[::2] for r in rs if r['layer'] == L), 4) for n, rs in pour.items() if any(r['layer'] == L for r in rs)}
            print('  %s-%s %-7s %s %.2fx%.2f  gap to pour pieces (0 = touching) %s' % (ref, z['name'], z['net'], L, z['sx'], z['sy'], t))
    print('== microvia (saved vs %s)' % PRE)
    if os.path.exists(PRE):
        SM = sd.streams(olefile.OleFileIO(PRE))
        print('  streams that differ:', [(k, len(SM.get(k, b'')), len(SA.get(k, b''))) for k in sorted(set(SA) | set(SM)) if SA.get(k) != SM.get(k)])
        va = [b for t, (b,) in sd.trecs(SA['Vias6/Data'])] if hasattr(sd, 'trecs') else []
        recs = lambda d: [d[i + 5:i + 5 + struct.unpack_from('<I', d, i + 1)[0]] for i in _offs(d)]
        A_, M_, B_ = recs(SA['Vias6/Data']), recs(SM['Vias6/Data']), recs(SB['Vias6/Data'])
        diff = [i for i, (x, y) in enumerate(zip(A_, M_)) if x != y]
        print('  via records that differ %d; byte offsets %s' % (len(diff), dict(collections.Counter(tuple(j for j in range(len(A_[i])) if A_[i][j] != M_[i][j]) for i in diff))))
        cls = lambda R: collections.Counter((r[29], r[30], r[46:49].hex(), r[61:68].hex()) for r in R)
        print('  backup via classes (layer pair, bytes 46-48, 61-67): %s' % dict(cls(B_)))
        print('  saved  via classes: %s' % dict(cls(A_)))
        print('  pre-microvia classes: %s' % dict(cls(M_)))
        print('  violation streams: saved %s; pre-microvia %s' % ([k for k in SA if 'Violation' in k and len(SA[k]) > 4], [k for k in SM if 'Violation' in k and len(SM[k]) > 4]))
    print('== drc')
    t = open(DRC, encoding='latin1').read()
    print('  %s %s; %s; %s; file mtime saved board %s' % (re.search(r'Date\s*:\s*(\S+)', t).group(1), re.search(r'Time\s*:\s*([^\n]+)', t).group(1).strip(),
          re.search(r'Violations Detected : \d+', t).group(0), re.search(r'Waived Violations : \d+', t).group(0),
          re.search(r'TIME=([^|]*)', SA['Board6/Data'].decode('latin1')).group(1)))
    return 0


def _offs(d):
    i = 0; o = []
    while i + 5 <= len(d):
        o.append(i); i += 5 + struct.unpack_from('<I', d, i + 1)[0]
    return o


if __name__ == '__main__':
    sys.exit(main())
