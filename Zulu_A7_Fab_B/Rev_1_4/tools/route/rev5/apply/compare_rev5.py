"""compare_rev5.py -- compare a SAVED zulu_a7_fab_b.PcbDoc with plan D of Fab B Rev 5 (read-only, olefile only, a few seconds).

    python -B tools/route/rev5/apply/compare_rev5.py [PcbDoc] --stage base|removed|eco|final [--before OLD.PcbDoc] [--marked] [--json OUT]

  base     the released Rev 4 copper, before any script (calibration of this tool)
  removed  after FabB5_Remove                      (only if the file is saved at that point)
  eco      after the ECO is saved and closed: pad nets, net list, the four new parts, copper = base - removed
  final    after CheckRev5D, save and close: everything, copper = base - removed + added + the two TCK tracks of FabB5_TckFix
  --before OLD.PcbDoc   also prove that nothing ELSE changed against the backup: other components (place, side, pattern, shown
                        texts), their pads, free texts, net classes, design rules, USB differential pair, polygon outlines, arcs
  Ratsnest: connection objects saved in the file are an error at base and final.  At removed and eco the board is open on
  purpose (copper is out, new pads are in) and Altium saves that ratsnest, so there the count and the nets are only a note.
  --marked              require the laser / buried marks in the file: 1312 microvias (after mark_microvias.py --apply)
Expectation = stemma/base.json + stemma/D/plan.json + expected.json (all md5-pinned), NOT the live file.  PcbDoc defaults to the
Rev 5 one.  Exit code 0 = MATCH, 1 = MISMATCH.  Keys in 0.1 um as tools/emit_delta.py.
"""
import argparse
import collections
import hashlib
import json
import os
import re
import struct
import sys

sys.dont_write_bytecode = True
HERE = os.path.dirname(os.path.abspath(__file__))
REV5 = os.path.abspath(os.path.join(HERE, '..', '..', '..', '..'))
STEMMA = os.path.join(REV5, 'tools', 'route', 'rev5', 'stemma')
LIVE = os.path.join(REV5, 'Imported zulu_a7.PrjPcb', 'zulu_a7_fab_b.PcbDoc')
PINS = {'base.json': 'd0cc6615', 'D/plan.json': 'd29641ac'}
U = 2.54e-6                                                            # mm per Altium unit
CODE = {1: 'T', 4: '2', 2: '3', 3: '4', 5: '5', 32: 'B'}               # Altium layer id -> key code
CNAME = {'Top Layer': 'T', 'L2-GND': '2', 'L3-SIG': '3', 'L4-SIG': '4', 'L5-VCC3V3': '5', 'Bottom Layer': 'B'}
ORDER = 'T2345B'
# FabB5_TckFix.pas: the L3 TCK track run on to the centre of JP3-1
TCK_FIX = ('TCK|3|762|90050|208750|96000|208750', 'TCK|3|762|88800|210000|90050|208750')
SLOT = {('X1', 'MS1'): 0.6, ('X1', 'MS2'): 0.6}                         # slots 0.60 x 1.30: base.json holds the length, Pads6 the width
I4 = lambda b, o: struct.unpack('<i', b[o:o + 4])[0]  # noqa: E731
H2 = lambda b, o: struct.unpack('<H', b[o:o + 2])[0]  # noqa: E731


def um(units):
    """Altium units -> 0.1 um, exact (1 unit = 0.0254 key units), ties to even as Delphi's Round"""
    q, r = divmod(units * 254, 10000)
    return q + (1 if r > 5000 or (r == 5000 and q & 1) else 0)


def umm(mm):
    return int(round(mm * 10000))


def recs(b, n):
    i = 0
    while i < len(b):
        t = b[i]
        i += 1
        out = []
        for _ in range(n):
            ln = struct.unpack('<I', b[i:i + 4])[0]
            out.append(b[i + 4:i + 4 + ln])
            i += 4 + ln
        yield t, out


def texts(b):
    i, out = 0, []
    while i + 4 <= len(b):
        ln = struct.unpack('<I', b[i:i + 4])[0]
        s = b[i + 4:i + 4 + ln].rstrip(b'\0').decode('latin1')
        i += 4 + ln
        out.append({k.upper(): v for k, _, v in (q.partition('=') for q in s.split('|') if q)})
    return out


def mil(v):
    return int(round(float(v.replace('mil', '')) * 10000))


def body_box(b):
    """outline box of a ShapeBasedComponentBodies6 record, Altium units, and its property string"""
    pl = struct.unpack('<I', b[18:22])[0]
    o = 22 + pl
    n = struct.unpack('<I', b[o:o + 4])[0]
    xy = [(I4(b, o + 5 + 37 * k), I4(b, o + 9 + 37 * k)) for k in range(n + 1)]
    return min(p[0] for p in xy), min(p[1] for p in xy), max(p[0] for p in xy), max(p[1] for p in xy), b[22:22 + pl].decode('latin1')


def load(path):
    import olefile
    f = olefile.OleFileIO(path)
    g = lambda s: f.openstream(s + '/Data').read() if f.exists(s + '/Data') else b''  # noqa: E731
    R = {'nets': [n['NAME'] for n in texts(g('Nets6'))], 'comps': texts(g('Components6'))}
    bd = texts(g('Board6'))[0]
    ox, oy = mil(bd['ORIGINX']), mil(bd['ORIGINY'])
    R['origin'], R['board'] = (ox, oy), bd
    N = lambda b: '' if H2(b, 3) == 0xFFFF else R['nets'][H2(b, 3)]  # noqa: E731
    cx = lambda b: None if H2(b, 7) == 0xFFFF else H2(b, 7)  # noqa: E731
    R['tracks'] = [dict(net=N(b), layer=b[0], comp=cx(b), poly=H2(b, 5) != 0xFFFF, keepout=b[2] == 2, x1=I4(b, 13) - ox, y1=I4(b, 17) - oy,
                        x2=I4(b, 21) - ox, y2=I4(b, 25) - oy, w=I4(b, 29)) for _, (b,) in recs(g('Tracks6'), 1)]
    R['vias'] = [dict(net=N(b), x=I4(b, 13) - ox, y=I4(b, 17) - oy, size=I4(b, 21), hole=I4(b, 25), lo=b[29], hi=b[30],
                      mark=b[312] if len(b) > 312 else None) for _, (b,) in recs(g('Vias6'), 1)]
    R['arcs'] = [dict(net=N(b), layer=b[0], comp=cx(b), x=I4(b, 13) - ox, y=I4(b, 17) - oy, r=I4(b, 21), a1=struct.unpack('<d', b[25:33])[0],
                      a2=struct.unpack('<d', b[33:41])[0], w=I4(b, 41)) for _, (b,) in recs(g('Arcs6'), 1)]
    R['pads'] = []
    for _, s in recs(g('Pads6'), 6):
        b = s[4]
        R['pads'].append(dict(name=s[0][1:].decode('latin1'), net=N(b), layer=b[0], comp=cx(b), x=I4(b, 13) - ox, y=I4(b, 17) - oy, w=I4(b, 21),
                              h=I4(b, 25), hole=I4(b, 45), rot=struct.unpack('<d', b[52:60])[0] % 360))
    R['texts'] = []
    for _, s in recs(g('Texts6'), 2):
        b = s[0]
        R['texts'].append(dict(layer=b[0], comp=cx(b), x=I4(b, 13) - ox, y=I4(b, 17) - oy, h=I4(b, 21), rot=struct.unpack('<d', b[27:35])[0] % 360,
                               mirror=b[35], w=I4(b, 36), text=s[1][1:].decode('latin1')))
    R['bodies'] = []
    d, i = g('ShapeBasedComponentBodies6'), 0                           # ComponentBodies6 repeats the same bodies
    while i < len(d):
        ln = struct.unpack('<I', d[i + 1:i + 5])[0]
        b = d[i + 5:i + 5 + ln]
        i += 5 + ln
        x = body_box(b)
        R['bodies'].append(dict(comp=cx(b), layer=b[0], box=(x[0] - ox, x[1] - oy, x[2] - ox, x[3] - oy), prop=x[4]))
    for k in ('Polygons6', 'Classes6', 'Rules6', 'DifferentialPairs6'):
        R[k] = texts(g(k)) if k != 'Rules6' else rules(g(k))
    R['rats'] = []                                                      # net of each connection object: <I length, then a binary record
    d, i = g('Connections6'), 0
    while i + 4 <= len(d):
        ln = struct.unpack('<I', d[i:i + 4])[0]
        R['rats'].append(N(d[i + 4:i + 4 + ln]))
        i += 4 + ln
    n = struct.unpack('<I', f.openstream('Connections6/Header').read()[:4])[0] if f.exists('Connections6/Header') else 0
    assert n == len(R['rats']), 'Connections6: header %d, %d records read' % (n, len(R['rats']))
    f.close()
    return R


def rules(b):
    """Rules6 carries a 2-byte kind before the length"""
    i, out = 0, []
    while i + 6 <= len(b):
        ln = struct.unpack('<I', b[i + 2:i + 6])[0]
        s = b[i + 6:i + 6 + ln].rstrip(b'\0').decode('latin1')
        i += 6 + ln
        out.append({k.upper(): v for k, _, v in (q.partition('=') for q in s.split('|') if q)})
    return out


def tkey(t):
    a, b = (um(t['x1']), um(t['y1'])), (um(t['x2']), um(t['y2']))
    if a > b:
        a, b = b, a
    return '|'.join(map(str, (t['net'], CODE[t['layer']], um(t['w'])) + a + b))


def vkey(v):
    lo, hi = sorted((CODE[v['lo']], CODE[v['hi']]), key=ORDER.index)
    return '|'.join(map(str, (v['net'], um(v['x']), um(v['y']), um(v['hole']), um(v['size']), lo, hi)))


def mtkey(t):
    a, b = (umm(t['x1']), umm(t['y1'])), (umm(t['x2']), umm(t['y2']))
    if a > b:
        a, b = b, a
    return '|'.join(map(str, (t['net'], CNAME[t['layer']], umm(t['w'])) + a + b))


def mvkey(v):
    ls = v['span'] if 'span' in v else (v['from'], v['to'])
    lo, hi = sorted((CNAME[ls[0]], CNAME[ls[-1]]), key=ORDER.index)
    return '|'.join(map(str, (v['net'], umm(v['x']), umm(v['y']), umm(v['hole']), umm(v['size']), lo, hi)))


def routed(R):
    return [t for t in R['tracks'] if t['layer'] in CODE and t['comp'] is None and not t['poly'] and not t['keepout']]


def refs(R):
    return [c.get('SOURCEDESIGNATOR', '?') for c in R['comps']]


def padset(R):
    rf = refs(R)
    out = collections.defaultdict(list)
    for p in R['pads']:
        w, h = (p['h'], p['w']) if round(p['rot']) % 180 == 90 else (p['w'], p['h'])
        out[(rf[p['comp']] if p['comp'] is not None else '', p['name'])].append(
            dict(net=p['net'], x=p['x'] * U, y=p['y'] * U, w=w * U, h=h * U, drill=p['hole'] * U, layer=p['layer']))
    return out


def expectation(stage):
    for n, want in PINS.items():
        got = hashlib.md5(open(os.path.join(STEMMA, n), 'rb').read()).hexdigest()
        assert got.startswith(want), (n, got)
    B = json.load(open(os.path.join(STEMMA, 'base.json')))
    P = json.load(open(os.path.join(STEMMA, 'D', 'plan.json')))
    E = json.load(open(os.path.join(HERE, 'expected.json')))
    t, v = collections.Counter(map(mtkey, B['tracks'])), collections.Counter(map(mvkey, B['vias']))
    if stage != 'base':
        t -= collections.Counter(map(mtkey, P['remove']))
        v -= collections.Counter(map(mvkey, P['remove_vias']))
    if stage == 'final':
        t += collections.Counter(map(mtkey, P['tracks']))
        v += collections.Counter(map(mvkey, P['vias']))
        t += collections.Counter(TCK_FIX)                               # after plan D, 2026-12-16
    pads = collections.defaultdict(list)
    newref = {r for r, q in E['parts'].items() if q['new']}
    for p in B['pads']:
        k = '%s-%s' % (p['ref'], p['pad'])
        q = dict(p)
        if stage in ('eco', 'final') and k in E['new']:
            q['net'] = E['new'][k]['net']
        if stage == 'final' and k in E['new']:
            q.update(x=E['new'][k]['x'], y=E['new'][k]['y'])
        pads[(p['ref'], p['pad'])].append(q)
    if stage in ('eco', 'final'):
        for k, q in E['new'].items():
            r, pad = k.split('-', 1)
            if r in newref:
                pads[(r, pad)].append(dict(q, anywhere=stage == 'eco'))
    return B, E, t, v, pads, newref


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument('pcb', nargs='?', default=LIVE)
    ap.add_argument('--stage', required=True, choices=('base', 'removed', 'eco', 'final'))
    ap.add_argument('--before')
    ap.add_argument('--marked', action='store_true')
    ap.add_argument('--json')
    a = ap.parse_args(argv)
    R = load(a.pcb)
    B, E, xt, xv, xp, newref = expectation(a.stage)
    bad, note = [], []

    def ok(c, msg):
        if not c:
            bad.append(msg)

    def diff(nm, got, want):
        miss, extra = want - got, got - want
        ok(not miss and not extra, '%s: %d missing, %d extra' % (nm, sum(miss.values()), sum(extra.values())))
        for lab, c in (('missing', miss), ('extra', extra)):
            for k in list(c)[:10]:
                bad.append('   %s %s x%d' % (lab, k, c[k]))
    tr = routed(R)
    nonet = [t for t in tr if not t['net']] + [v for v in R['vias'] if not v['net']]
    ok(not nonet, '%d routed tracks / vias without a net' % len(nonet))
    # polygon pour tracks would show up as tracks with the polygon index; the planes are regions on this board
    diff('tracks', collections.Counter(map(tkey, tr)), xt)
    diff('vias (net, place, hole, size, span)', collections.Counter(map(vkey, R['vias'])), xv)
    # pads
    gp = padset(R)
    ok(set(gp) == set(xp), 'pads: missing %s, extra %s' % (sorted(set(xp) - set(gp))[:12], sorted(set(gp) - set(xp))[:12]))
    npad = 0
    for k in sorted(set(gp) & set(xp)):
        G, X = list(gp[k]), list(xp[k])
        ok(len(G) == len(X), 'pad %s-%s: %d on the board, expected %d' % (k + (len(G), len(X))))
        for x in X:
            hit = next((q for q in G if x.get('anywhere') or (abs(q['x'] - x['x']) <= 0.001 and abs(q['y'] - x['y']) <= 0.001)), None)
            if hit is None:
                bad.append('pad %s-%s: none at (%.4f, %.4f); found at %s' % (k + (x['x'], x['y'], [(round(q['x'], 4), round(q['y'], 4)) for q in G])))
                continue
            G.remove(hit)
            npad += 1
            ok(hit['net'] == x['net'], 'pad %s-%s: net "%s", expected "%s"' % (k + (hit['net'], x['net'])))
            sz = abs(hit['w'] - x['w']) < 0.002 and abs(hit['h'] - x['h']) < 0.002
            if x.get('anywhere') and not sz:
                sz = abs(hit['w'] - x['h']) < 0.002 and abs(hit['h'] - x['w']) < 0.002
            ok(sz and abs(hit['drill'] - SLOT.get(k, x['drill'])) < 0.002,
               'pad %s-%s: %.3f x %.3f hole %.3f, expected %.3f x %.3f hole %.3f' % (k + (hit['w'], hit['h'], hit['drill'], x['w'], x['h'], x['drill'])))
    # nets
    bn = {p['net'] for p in B['pads'] if p['net']} | {t['net'] for t in B['tracks']}
    want = set(bn)
    if a.stage in ('eco', 'final'):
        want = (want - set(E['gone_nets'])) | {'I2C-SDA', 'I2C-SCL'}
    gone = [n for n in want if n not in R['nets']]
    ok(not gone, 'nets missing: %s' % gone)
    extra = [n for n in R['nets'] if n not in want]
    ok(not [n for n in extra if n in E['gone_nets']], 'old nets still in the net list: %s' % extra)
    if extra:
        note.append('nets in the list without pads or tracks in the expectation: %s' % extra)
    # parts
    rf = refs(R)
    ok(len(rf) == 207 + (4 if a.stage in ('eco', 'final') else 0), '%d components' % len(rf))
    ok(len(set(rf)) == len(rf), 'a designator is used twice')
    nb = collections.Counter(b['comp'] for b in R['bodies'])
    for r, q in E['parts'].items():
        if q['new'] and a.stage not in ('eco', 'final'):
            ok(r not in rf, '%s is already on the board' % r)
            continue
        if r not in rf:
            bad.append('%s is not on the board' % r)
            continue
        i = rf.index(r)
        c = R['comps'][i]
        ok(c['PATTERN'] == q['pattern'], '%s pattern %s, expected %s' % (r, c['PATTERN'], q['pattern']))
        ok(nb[i] == 1, '%s carries %d 3D bodies, expected 1' % (r, nb[i]))
        if a.stage == 'final':
            x, y, rot = mil(c['X']) * U, mil(c['Y']) * U, float(c['ROTATION']) % 360
            ok(abs(x - q['x']) < 0.002 and abs(y - q['y']) < 0.002 and abs(rot - q['rot']) < 0.01 and c['LAYER'] == q['layer'],
               '%s at (%.4f, %.4f) r%.1f %s, expected (%.4f, %.4f) r%.1f %s' % (r, x, y, rot, c['LAYER'], q['x'], q['y'], q['rot'], q['layer']))
            ok(c['NAMEON'] == 'FALSE' and c['COMMENTON'] == 'FALSE', '%s designator / comment shown: %s / %s' % (r, c['NAMEON'], c['COMMENTON']))
            if r in E['dots']:
                arc = [z for z in R['arcs'] if z['comp'] == i and z['layer'] == 33]
                dx, dy = E['dots'][r]
                ok(len(arc) == 1 and abs(arc[0]['x'] * U - dx) <= 0.001 and abs(arc[0]['y'] * U - dy) <= 0.001 and abs(arc[0]['r'] * U - 0.1) < 0.002 and
                   abs(arc[0]['w'] * U - 0.2) < 0.002, '%s pin-1 dot: %s, expected one at (%.4f, %.4f)' % (r, [(z['x'] * U, z['y'] * U) for z in arc], dx, dy))
            if r in E['bodies']:
                bb = [b for b in R['bodies'] if b['comp'] == i]
                ok(len(bb) == 1 and all(abs(g * U - w) < 0.02 for g, w in zip(bb[0]['box'], E['bodies'][r])),
                   '%s body box %s, expected %s' % (r, [round(v * U, 3) for v in bb[0]['box']] if bb else None, E['bodies'][r][:4]))
    # silk title
    free = [(t['layer'], t['text'], round(t['x'] * U, 3), round(t['y'] * U, 3), round(t['h'] * U, 2), round(t['w'] * U, 2), t['mirror']) for t in R['texts']
            if t['comp'] is None and t['layer'] in (33, 34) and re.match(r'REV|ZULU', t['text'])]
    w = [(33, 'ZULU A7', 40.3, 3.77, 1.3, 0.18, 0), (34, 'REV 2.8' if a.stage == 'final' else 'REV 2.7', 49.0, 15.125, 1.0, 0.15, 1)]
    ok(sorted(free) == w, 'title texts %s, expected %s' % (sorted(free), w))
    # connections, via classes, marks
    if R['rats']:
        by = ', '.join('%s %d' % q for q in sorted(collections.Counter(R['rats']).items()))
        if a.stage in ('base', 'final'):
            bad.append('%d connection objects (rats) in the file, the board must be complete at this stage: %s' % (len(R['rats']), by))
        else:
            note.append('%d connection objects (rats) saved, normal at this stage (copper is out on purpose): %s' % (len(R['rats']), by))
    cls, mk = collections.Counter(), collections.Counter()
    for v in R['vias']:
        lo, hi = sorted((CODE[v['lo']], CODE[v['hi']]), key=ORDER.index)
        k = '%s-%s %.2f/%.2f' % (lo, hi, v['size'] * U, v['hole'] * U)
        cls[k] += 1
        mk[k] += v['mark'] == 1
    laser = sum(n for k, n in cls.items() if k.endswith('0.30/0.15'))
    if a.marked:
        ok(all(mk[k] == (cls[k] if k.endswith('0.30/0.15') else 0) for k in cls), 'microvia marks %s against vias %s' % (dict(mk), dict(cls)))
    if a.before:
        other(R, load(a.before), set(E['parts']), {('U1', 'P19'), ('U1', 'M19'), ('U1', 'M18'), ('U2', '60'), ('U2', '43')}, a.stage, ok, note)
    print('%s  md5 %s  stage %s' % (os.path.basename(a.pcb), hashlib.md5(open(a.pcb, 'rb').read()).hexdigest(), a.stage))
    print('tracks %d (expected %d), vias %d (expected %d), pads %d matched of %d, nets %d, components %d, 3D bodies %d' % (
        len(tr), sum(xt.values()), len(R['vias']), sum(xv.values()), npad, sum(map(len, xp.values())), len(R['nets']), len(rf), len(R['bodies'])))
    print('vias by span: %s; laser %d, microvia marks %d' % (dict(sorted(cls.items())), laser, sum(mk.values())))
    for n in note:
        print('note:', n)
    for b in bad:
        print('FAIL:', b)
    print('MISMATCH (%d)' % len(bad) if bad else 'MATCH')
    if a.json:
        json.dump(dict(stage=a.stage, bad=bad, note=note, classes=cls, marks=mk), open(a.json, 'w', newline='\n'), indent=1)
    return 1 if bad else 0


def other(R, O, ours, repads, stage, ok, note):
    """nothing else changed: R against the backup O, the six parts and the five pads left out"""
    def comps(X):
        return {c['SOURCEDESIGNATOR']: tuple(c.get(k) for k in ('PATTERN', 'LAYER', 'NAMEON', 'COMMENTON', 'LOCKED')) + (
                mil(c['X']), mil(c['Y']), round(float(c['ROTATION']), 3) % 360)
                for c in X['comps'] if c['SOURCEDESIGNATOR'] not in ours}

    def pads(X):
        rf = refs(X)
        return collections.Counter((rf[p['comp']] if p['comp'] is not None else '', p['name'], '*' if p['comp'] is not None and
                                    (rf[p['comp']], p['name']) in repads else p['net'], p['x'], p['y'], p['w'], p['h'], p['hole'], round(p['rot'], 3))
                                   for p in X['pads'] if p['comp'] is None or rf[p['comp']] not in ours)

    def arcs(X):
        rf = refs(X)
        return collections.Counter((rf[p['comp']] if p['comp'] is not None else '', p['net'], p['layer'], p['x'], p['y'], p['r'], p['w'])
                                   for p in X['arcs'] if p['comp'] is None or rf[p['comp']] not in ours)

    def art(X):
        rf = refs(X)
        return collections.Counter((rf[t['comp']] if t['comp'] is not None else '', t['layer'], t['x1'], t['y1'], t['x2'], t['y2'], t['w']) for t in X['tracks']
                                   if t['layer'] not in CODE and (t['comp'] is None or rf[t['comp']] not in ours))

    def txt(X):
        return collections.Counter((t['layer'], re.sub(r'^REV 2\.8$', 'REV 2.7', t['text']), t['x'], t['y'], t['h'], t['w'], t['mirror'], round(t['rot'], 2))
                                   for t in X['texts'] if t['comp'] is None)

    def classes(X):
        return {(c['NAME'], c['KIND']): frozenset(v for k, v in c.items() if re.fullmatch(r'M\d+', k)) for c in X['Classes6']}

    def rule(X):
        return {c['NAME']: {k: v for k, v in c.items() if k not in ('UNIQUEID', 'SELECTION')} for c in X['Rules6']}

    def poly(X):
        return {p.get('NAME', i): tuple(sorted((k, v) for k, v in p.items() if re.fullmatch(r'(LAYER|NET|V[XY]\d+|KIND\d+)', k))) for i, p in enumerate(X['Polygons6'])}
    for nm, fn in (('components', comps), ('pads', pads), ('arcs', arcs), ('tracks off copper', art), ('free texts', txt), ('rules', rule), ('polygon outlines', poly)):
        g, o = fn(R), fn(O)
        if nm == 'polygon outlines':                                    # the net index may shift when nets are removed
            g, o = [{k: tuple(q for q in v if q[0] != 'NET') for k, v in z.items()} for z in (g, o)]
        if isinstance(g, collections.Counter):
            d = list((g - o).items())[:4] + list((o - g).items())[:4]
        else:
            d = [(k, g.get(k), o.get(k)) for k in set(g) | set(o) if g.get(k) != o.get(k)][:6]
            if nm == 'rules':
                d = [(k, {q: ((x or {}).get(q), (y or {}).get(q)) for q in set(x or {}) | set(y or {}) if (x or {}).get(q) != (y or {}).get(q)}) for k, x, y in d]
        ok(not d, 'OTHER %s changed: %s' % (nm, d))
    g, o = classes(R), classes(O)
    for k in set(g) | set(o):
        if g.get(k) == o.get(k):
            continue
        x, y = g.get(k), o.get(k)
        allow = x is not None and y is not None and (x ^ y) <= ours | {'FT-PWREN#', 'UART_FT_DTR#', 'I2C-SDA', 'I2C-SCL'}
        (note.append if allow else lambda m: ok(False, m))('class %s: %s -> %s' % (k, 'absent' if y is None else 'removed ' + str(sorted(y - (x or y))),
                                                                                   'ABSENT' if x is None else 'added ' + str(sorted(x - (y or x)))))
    dp = [[(d.get('NAME'), d.get('POSITIVENETNAME'), d.get('NEGATIVENETNAME')) for d in X['DifferentialPairs6']] for X in (R, O)]
    ok(dp[0] == dp[1], 'differential pairs %s, before %s' % tuple(dp))
    note.append('--before: %d other components, %d rules, %d classes, %d differential pairs compared' % (len(comps(O)), len(rule(O)), len(o), len(dp[1])))


if __name__ == '__main__':
    sys.exit(main())
