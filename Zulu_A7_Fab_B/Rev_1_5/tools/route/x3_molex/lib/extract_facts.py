"""extract_facts.py -- everything the harness needs from the Altium files beside the copper -> lib/board_facts.json.

    python -B extract_facts.py            (read-only on both PcbDocs; refuses any file but the two named by md5)

The harness never opens a PcbDoc, so it keeps working while the board is being edited.  Read with olefile only:
  pads      solder-mask record of every pad (size and shape per side, rotation, mask mode, tents)
  rules     SolderMaskExpansion rules by priority, the minimum sliver, the enabled Width rules and the net classes
  overlay   shown texts, tracks, arcs and fills of Top / Bottom Overlay with their owner (field layout: Rev 5 geom.py)
  fills     the 3M's keep-out fills on the copper layers (the job replaces them)
  molex     from the sister board Asar Feather Rev 3: pad shapes, mask mode and overlay ink of MOLEX-503398-1892 in the
            footprint frame (mouth -Y, pin 1 at +X)
"""
import hashlib
import json
import math
import os
import struct
import sys

sys.dont_write_bytecode = True
import olefile  # noqa: E402

LIB = os.path.dirname(os.path.abspath(__file__)).replace(chr(92), '/')
REV = os.path.abspath(LIB + '/../../../..').replace(chr(92), '/')
ASAR = os.path.abspath(REV + '/../../Asar_feather/Rev_3').replace(chr(92), '/')
BOARD = [REV + '/Imported zulu_a7.PrjPcb/zulu_a7_fab_b.PcbDoc', os.path.dirname(REV) + '/Rev_1_4/Imported zulu_a7.PrjPcb/zulu_a7_fab_b.PcbDoc']
BOARD_MD5 = '5884f3b7868dd16df83f893d12807ba2'
MOLEX = [ASAR + '/Asar_feather.PrjPcb/asar_feather.PcbDoc']
MOLEX_MD5 = 'cb7d230ac1dd933e5c51a880638880d2'
U = 2.54e-6
SUB = {1: 1, 2: 6, 3: 1, 4: 1, 5: 2, 6: 1, 11: 1, 12: 1}


def pick(paths, want):
    for p in paths:
        if os.path.exists(p) and hashlib.md5(open(p, 'rb').read()).hexdigest() == want:
            return p
    raise SystemExit('no file with md5 %s among %s' % (want, [os.path.relpath(p, REV) for p in paths]))


def records(data):
    i = 0
    while i + 5 <= len(data):
        t = data[i]
        i += 1
        subs = []
        for _ in range(SUB[t]):
            n = struct.unpack('<I', data[i:i + 4])[0]
            subs.append(data[i + 4:i + 4 + n])
            i += 4 + n
        yield t, subs


def kvs(f, stream, needle):
    d = f.openstream(stream).read().decode('latin-1', 'replace')
    return [dict(x.split('=', 1) for x in r.strip('|').split('|') if '=' in x) for r in d.split(chr(0)) if needle in r]


def mm(v):
    v = (v or '0mil').strip()
    return round(float(v[:-3]) * 0.0254, 7) if v.endswith('mil') else float(v[:-2]) if v.endswith('mm') else float(v) * 0.0254


I = lambda b, o: struct.unpack('<i', b[o:o + 4])[0] * U
F = lambda b, o: struct.unpack('<d', b[o:o + 8])[0]
OWN = lambda b: struct.unpack('<H', b[7:9])[0]


def pad_records(f, refs):
    out = []
    for t, s in records(f.openstream('Pads6/Data').read()):
        if t != 2:
            continue
        b, s6 = s[4], s[5]
        ci = OWN(b)
        ref = refs[ci] if ci < len(refs) else None
        alt = cr = None
        if len(s6) >= 596:
            o = 29 * 4 * 2 + 29 + 1 + 1 + 4 + 8 + 32 * 4 * 2 + 1
            alt, cr = s6[o], s6[o + 32]
        out.append({'ref': ref, 'pad': s[0][1:1 + s[0][0]].decode('latin-1'), 'x': I(b, 13), 'y': I(b, 17), 'rot': F(b, 52) % 360.0,
                    'on': ['Top', 'Bottom'] if b[0] == 74 else ['Top'] if b[0] == 1 else ['Bottom'] if b[0] == 32 else [],
                    'per': {'Top': [round(I(b, 21), 5), round(I(b, 25), 5), b[49]], 'Bottom': [round(I(b, 37), 5), round(I(b, 41), 5), b[51]]},
                    'alt': alt, 'cr': cr, 'tent': [bool(b[1] & 0x20), bool(b[1] & 0x40)], 'mode': b[102], 'manual': round(I(b, 90), 5)})
    return out


def overlay(f, comps):
    ref = lambda ci: None if ci == 0xFFFF else comps[ci].get('SOURCEDESIGNATOR')
    q = {'texts': [], 'tracks': [], 'arcs': [], 'fills': []}
    for k, (t, (b, s)) in enumerate(records(f.openstream('Texts6/Data').read())):
        if b[0] not in (33, 34):
            continue
        ci, kind, shown = OWN(b), 'free', True
        if ci != 0xFFFF:
            kind = 'designator' if b[41] == 1 else 'comment'
            shown = comps[ci].get('NAMEON' if kind == 'designator' else 'COMMENTON') == 'TRUE'
        if shown:
            q['texts'].append({'idx': k, 'layer': b[0], 'text': s[1:1 + s[0]].decode('latin-1', 'replace') if s else '', 'ref': ref(ci),
                               'x': round(I(b, 13), 4), 'y': round(I(b, 17), 4), 'h': round(I(b, 21), 4),
                               'rot': round(F(b, 27), 3) % 360, 'stroke': round(I(b, 36), 4), 'kind': kind, 'shown': True})
    for t, (b,) in records(f.openstream('Tracks6/Data').read()):
        if b[0] in (33, 34):
            q['tracks'].append({'layer': b[0], 'ref': ref(OWN(b)), 'x1': round(I(b, 13), 4), 'y1': round(I(b, 17), 4),
                                'x2': round(I(b, 21), 4), 'y2': round(I(b, 25), 4), 'w': round(I(b, 29), 4)})
    for t, (b,) in records(f.openstream('Arcs6/Data').read()):
        if b[0] in (33, 34):
            q['arcs'].append({'layer': b[0], 'ref': ref(OWN(b)), 'cx': round(I(b, 13), 4), 'cy': round(I(b, 17), 4),
                              'r': round(I(b, 21), 4), 'a0': F(b, 25), 'a1': F(b, 33), 'w': round(I(b, 41), 4)})
    for t, (b,) in records(f.openstream('Fills6/Data').read()):
        if b[0] in (33, 34):
            q['fills'].append({'layer': b[0], 'ref': ref(OWN(b)), 'x1': I(b, 13), 'y1': I(b, 17), 'x2': I(b, 21), 'y2': I(b, 25)})
    return q


def main():
    path = pick(BOARD, BOARD_MD5)
    f = olefile.OleFileIO(path)
    comps = kvs(f, 'Components6/Data', 'SOURCEDESIGNATOR=')
    refs = [c['SOURCEDESIGNATOR'] for c in comps]
    rules = kvs(f, 'Rules6/Data', 'RULEKIND=')
    on = [r for r in rules if r.get('ENABLED') == 'TRUE']
    mask = sorted([r for r in on if r['RULEKIND'] == 'SolderMaskExpansion'], key=lambda r: int(r['PRIORITY']))
    width = sorted([r for r in on if r['RULEKIND'] == 'Width'], key=lambda r: int(r['PRIORITY']))
    sl = [r for r in on if r['RULEKIND'] == 'MinimumSolderMaskSliver']
    assert len(sl) == 1
    cls = {}
    for d in kvs(f, 'Classes6/Data', 'NAME='):
        if d.get('KIND') == '0':
            cls[d['NAME']] = sorted(d[k] for k in d if k.startswith('M') and k[1:].isdigit())
    lay = {'Top Layer': 'TOPLAYER', 'L3-SIG': 'MIDLAYER1', 'L4-SIG': 'MIDLAYER2', 'Bottom Layer': 'BOTTOMLAYER'}
    B = {}
    for r in kvs(f, 'Board6/Data', 'LAYER2NAME='):
        B.update(r)
    assert (B['LAYER2NAME'], B['LAYER3NAME']) == ('L3-SIG', 'L4-SIG'), 'MidLayer 1 / 2 are not L3-SIG / L4-SIG'
    facts = {'board_md5': BOARD_MD5, 'molex_md5': MOLEX_MD5, 'sliver_min': mm(sl[0]['MINSOLDERMASKWIDTH']),
             'mask_rules': [{'name': r['NAME'], 'scope': r['SCOPE1EXPRESSION'], 'e_top': mm(r.get('EXPANSION')),
                             'e_bottom': mm(r.get('EXPANSIONBOTTOM')) if r.get('USESEPARATEEXPANSIONS') == 'TRUE' else mm(r.get('EXPANSION')),
                             'tent': [r.get('ISTENTINGTOP') == 'TRUE', r.get('ISTENTINGBOTTOM') == 'TRUE']} for r in mask],
             'width_rules': [{'name': r['NAME'], 'scope': r['SCOPE1EXPRESSION'],
                              'lim': {k: [mm(r.get(v + '_MINWIDTH', r['MINLIMIT'])), mm(r.get(v + '_MAXWIDTH', r['MAXLIMIT']))]
                                      for k, v in lay.items()}} for r in width],
             'classes': {k: v for k, v in cls.items() if any("'%s'" % k in r['SCOPE1EXPRESSION'] for r in width)}}
    recs = {}
    for p in pad_records(f, refs):
        if p['ref'] is None:
            continue
        k = '%s|%s' % (p['ref'], p['pad'])
        assert k not in recs, k
        recs[k] = {a: p[a] for a in ('rot', 'on', 'per', 'alt', 'cr', 'tent', 'mode', 'manual')}
    facts['pads'] = recs
    facts['overlay'] = overlay(f, comps)
    facts['ko_fills_3m'] = []
    for t, (b,) in records(f.openstream('Fills6/Data').read()):
        if b[2] == 2:
            facts['ko_fills_3m'].append([b[0]] + [round(I(b, o), 4) for o in (13, 17, 21, 25)])
    f.close()
    # ------------------------------------------------------------------ the Molex footprint, from the sister board
    g = olefile.OleFileIO(pick(MOLEX, MOLEX_MD5))
    mc = kvs(g, 'Components6/Data', 'SOURCEDESIGNATOR=')
    c = next(c for c in mc if c['SOURCEDESIGNATOR'] == 'X3')
    assert c['PATTERN'] == 'MOLEX-503398-1892' and c['LAYER'] == 'BOTTOM' and float(c['ROTATION']) == 270.0
    cx, cy = mm(c['X']), mm(c['Y'])

    def local(x, y):
        """inverse of world = origin + R(270) (lx, -ly) for the Bottom side"""
        return round(cy - y, 4), round(cx - x, 4)
    mp = {}
    for p in pad_records(g, [q['SOURCEDESIGNATOR'] for q in mc]):
        if p['ref'] == 'X3':
            assert p['on'] == ['Bottom'] and abs(p['rot'] - 270.0) < 1e-6 and p['mode'] == 1 and not any(p['tent']), p
            lx, ly = local(p['x'], p['y'])
            mp[p['pad']] = {'x': lx, 'y': ly, 'w': p['per']['Bottom'][0], 'h': p['per']['Bottom'][1], 'shape': p['per']['Bottom'][2]}
    ink = overlay(g, mc)
    own = {'tracks': [], 'arcs': []}
    for t in ink['tracks']:
        if t['ref'] == 'X3':
            own['tracks'].append({'a': local(t['x1'], t['y1']), 'b': local(t['x2'], t['y2']), 'w': t['w']})
    for a in ink['arcs']:
        if a['ref'] == 'X3':
            own['arcs'].append({'c': local(a['cx'], a['cy']), 'r': a['r'], 'w': a['w']})
    assert not [t for t in ink['texts'] if t['ref'] == 'X3'], 'X3 shows a text'
    g.close()
    facts['molex'] = {'pattern': 'MOLEX-503398-1892', 'frame': 'footprint frame: mouth -Y, pin 1 at +X; world (Top, rotation 270) = '
                      'origin + (ly, -lx), origin = (XF + 7.025, YC)', 'pads': mp, 'ink': own}
    # the pattern module and the released footprint must agree
    sys.path.insert(0, os.path.dirname(LIB))
    import pattern as P
    assert set(mp) == set(P.PADS)
    for n, (a, b, c_, d) in P.PADS.items():
        q = mp[n]
        want = (6.83 - (a + c_) / 2, (b + d) / 2 - 6.525, c_ - a, d - b)
        got = (q['x'], q['y'], q['w'], q['h'])
        assert all(abs(u - v) < 2e-3 for u, v in zip(want, got)) and q['shape'] == 2, (n, want, got)
    with open(LIB + '/board_facts.json', 'w', newline='\n') as fh:
        json.dump(facts, fh, separators=(',', ':'))
    print('board_facts.json: %d pads, %d texts, %d overlay tracks, %d arcs, %d width rules, %d mask rules, %d keep-out fills; Molex '
          'footprint %d pads (all rectangular, equal to pattern.py), %d + %d ink objects' % (
              len(recs), len(facts['overlay']['texts']), len(facts['overlay']['tracks']), len(facts['overlay']['arcs']),
              len(width), len(mask), len(facts['ko_fills_3m']), len(mp), len(own['tracks']), len(own['arcs'])))
    assert all(math.isfinite(v['x']) for v in mp.values())


if __name__ == '__main__':
    main()
