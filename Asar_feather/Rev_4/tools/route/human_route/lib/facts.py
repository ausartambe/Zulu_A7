"""facts.py -- every Asar board constant the referee needs, read from the files -> lib/asar_facts.json.

    python -B lib/facts.py            (read-only on the PcbDoc; refuses any file but the Rev 3/4 board cb7d230a)

Sources (nothing here is typed in by hand except where a line says "design" and names the file it comes from):
  PcbDoc    Asar_feather.PrjPcb/asar_feather.PcbDoc, opened with olefile only (Altium is never started):
            Board6    layer numbering (Width-rule keys MIDLAYERn -> layer names), copper and dielectric thicknesses of the
                      V9 stack, the board outline (four 100 mil corner arcs)
            Classes6  net classes (KIND 0)            Fills6  keep-out fills (byte 2 == 2)        DifferentialPairs6
            Pads6     slotted holes (hole shape 2: width, slot length, rotation), per-layer pad shapes of square
                      through-hole pads, and the obround lands (shape round, unequal sides: X1 MH1 / MH2)
            Rules6    cross-checked against rules.txt (same records, same values)
  rules.txt the enabled design rules: Width (per-layer min / max), Clearance, HoleToHole, RoutingVias, PolygonConnect
  model_base.json  via types in use, the four 0.30/0.15 buried vias, NPTH pads named by the NPTH rule, dead vias
  ../x3_molex/final/keepouts.json  the nine X3 (Molex 503398) no-copper areas, Bottom layer
  tools/router.py  the design clearance 0.09 (CLEAR), EDGE 0.30, HOLE_HOLE, the SDRAM net set
"""
import collections
import hashlib
import json
import math
import os
import re
import struct
import sys

sys.dont_write_bytecode = True
import olefile  # noqa: E402

LIB = os.path.dirname(os.path.abspath(__file__)).replace(chr(92), '/')
HR = os.path.dirname(LIB)
TOOLS = os.path.dirname(os.path.dirname(HR))
REV = os.path.dirname(TOOLS)
BOARD = REV + '/Asar_feather.PrjPcb/asar_feather.PcbDoc'
BOARD_MD5 = 'cb7d230ac1dd933e5c51a880638880d2'
RULES_TXT = HR + '/rules.txt'
MODEL = HR + '/model_base.json'
KEEPOUTS = TOOLS + '/route/x3_molex/final/keepouts.json'
MIL = 0.0254
U = 2.54e-6
SUB = {1: 1, 2: 6, 3: 1, 4: 1, 5: 2, 6: 1, 11: 1, 12: 1}
for p in (TOOLS, LIB):
    if p not in sys.path:
        sys.path.insert(0, p)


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
    return round(float(v[:-3]) * MIL, 7) if v.endswith('mil') else float(v[:-2]) if v.endswith('mm') else round(float(v) * MIL, 7)


I = lambda b, o: struct.unpack('<i', b[o:o + 4])[0] * U
F = lambda b, o: struct.unpack('<d', b[o:o + 8])[0]


def rules_txt():
    """the Rules6 part of rules.txt -> [dict]"""
    out, on = [], False
    for line in open(RULES_TXT, encoding='latin-1'):
        line = line.rstrip('\n')
        if line.startswith('## '):
            on = line.strip() == '## Rules6/Data'
            continue
        if on and line.startswith('RULEKIND='):
            out.append(dict(x.split('=', 1) for x in line.split(' | ') if '=' in x))
    return out


def scope_nets(expr, classes, nets):
    """nets matched by a scope made of InNet('x') / InNetClass('x') terms joined by Or, or All"""
    expr = expr.strip()
    if expr == 'All':
        return set(nets)
    out = set()
    for term in expr.split(' Or '):
        m = re.fullmatch(r"\(?\s*InNet(Class)?\('([^']+)'\)\s*\)?", term.strip())
        assert m, 'scope term not understood: %r in %r' % (term, expr)
        out |= set(classes[m.group(2)]) if m.group(1) else {m.group(2)}
    return out


def main():
    assert hashlib.md5(open(BOARD, 'rb').read()).hexdigest() == BOARD_MD5, 'PcbDoc is not the Rev 3/4 base cb7d230a'
    M = json.load(open(MODEL))
    f = olefile.OleFileIO(BOARD)
    facts = {'board_md5': BOARD_MD5}
    # ------------------------------------------------------------------ layers and stack
    B = {}
    for r in kvs(f, 'Board6/Data', 'LAYER'):
        B.update(r)
    num = {int(k[5:-4]): v for k, v in B.items() if re.fullmatch(r'LAYER\d+NAME', k)}
    key = {1: 'TOPLAYER', 32: 'BOTTOMLAYER'}
    key.update({n: 'MIDLAYER%d' % (n - 1) for n in range(2, 32)})
    stack = []
    for i in sorted({int(m.group(1)) for k in B for m in [re.match(r'V9_STACK_LAYER(\d+)_NAME', k)] if m}):
        p = 'V9_STACK_LAYER%d_' % i
        d = {k[len(p):]: v for k, v in B.items() if k.startswith(p)}
        lid = int(d.get('LAYERID', '0'))
        if 'COPTHICK' in d and lid >> 16 == 0x0100:
            n = 32 if lid & 0xFFFF == 0xFFFF else lid & 0xFFFF
            stack.append({'name': d['NAME'], 'kind': 'copper', 'num': n, 'key': key[n], 'thick': mm(d['COPTHICK'])})
            assert num[n] == d['NAME'], (n, num[n], d['NAME'])
        elif 'DIELHEIGHT' in d and stack:
            stack.append({'name': d['NAME'], 'kind': 'diel', 'h': mm(d['DIELHEIGHT']), 'er': float(d['DIELCONST'])})
    cu = [s for s in stack if s['kind'] == 'copper']
    order = [s['name'] for s in cu]
    import router as R
    assert order == list(R.STACK), 'Board6 copper stack %s differs from router.STACK %s' % (order, R.STACK)
    diel = []
    for a, b in zip(cu, cu[1:]):
        ia, ib = stack.index(a), stack.index(b)
        diel.append(round(sum(s['h'] for s in stack[ia + 1:ib] if s['kind'] == 'diel'), 5))
    facts['stack'] = {'copper': order, 'thick': {s['name']: s['thick'] for s in cu}, 'diel': diel,
                      'rule_key': {s['name']: s['key'] for s in cu}}
    # ------------------------------------------------------------------ outline
    vx = sorted(int(k[2:]) for k in B if re.fullmatch(r'VX\d+', k))
    pts, arcs = [], []
    for i in vx:
        pts.append((mm(B['VX%d' % i]), mm(B['VY%d' % i])))
        if B.get('KIND%d' % i) == '1':
            arcs.append({'cx': mm(B['CX%d' % i]), 'cy': mm(B['CY%d' % i]), 'r': mm(B['R%d' % i]),
                         'a0': float(B['SA%d' % i]), 'a1': float(B['EA%d' % i])})
    xs, ys = [p[0] for p in pts], [p[1] for p in pts]
    W, H = round(max(xs) - min(xs), 4), round(max(ys) - min(ys), 4)
    assert (min(xs), min(ys)) == (0.0, 0.0) and (W, H) == (M['board']['w'], M['board']['h']), 'outline frame differs from the model'
    facts['outline'] = {'w': W, 'h': H, 'arcs': arcs}
    # ------------------------------------------------------------------ classes, diff pairs, components
    classes = {}
    for d in kvs(f, 'Classes6/Data', 'NAME='):
        if d.get('KIND') == '0' and d['NAME'] != 'All Nets':
            classes[d['NAME']] = sorted(d[k] for k in d if k.startswith('M') and k[1:].isdigit())
    facts['classes'] = classes
    facts['diff_pairs'] = [{'name': d['NAME'], 'p': d['POSITIVENETNAME'], 'n': d['NEGATIVENETNAME'], 'layer': d.get('LAYER')}
                           for d in kvs(f, 'DifferentialPairs6/Data', 'POSITIVENETNAME=')]
    comps = kvs(f, 'Components6/Data', 'SOURCEDESIGNATOR=')
    refs = [c['SOURCEDESIGNATOR'] for c in comps]
    # ------------------------------------------------------------------ keep-out fills
    lname = lambda n: num[n]
    ko = []
    for t, (b,) in records(f.openstream('Fills6/Data').read()):
        if b[2] == 2:
            ko.append({'layer': lname(b[0]), 'box': [round(I(b, o), 4) for o in (13, 17, 21, 25)], 'rot': round(F(b, 29), 4)})
    assert all(k['rot'] == 0 for k in ko)
    for st in ('Tracks6', 'Arcs6', 'Regions6', 'Vias6'):
        n = sum(1 for t, s in records(f.openstream(st + '/Data').read()) if s[0][2] == 2)
        assert n == 0, '%s holds %d keep-out objects; the referee only models keep-out fills' % (st, n)
    facts['keepout_fills'] = ko
    # ------------------------------------------------------------------ pads: slots and per-layer shapes of square through-hole pads
    slots, sq, ob = [], [], []
    SH = {1: 'round', 2: 'rect', 3: 'octagon', 9: 'roundrect'}
    for t, s in records(f.openstream('Pads6/Data').read()):
        b, s6 = s[4], s[5]
        ci = struct.unpack('<H', b[7:9])[0]
        ref = refs[ci] if ci < len(refs) else None
        name = s[0][1:1 + s[0][0]].decode('latin-1')
        hole = I(b, 45)
        if len(s6) >= 596:
            o = 29 * 4 * 2 + 29 + 1
            if s6[o] == 2:
                rot = F(s6, o + 5) % 180
                slots.append({'ref': ref, 'pad': name, 'x': round(I(b, 13), 4), 'y': round(I(b, 17), 4), 'width': round(hole, 4),
                              'length': round(I(s6, o + 1), 4), 'axis': 'x' if abs(rot) < 1e-6 else 'y' if abs(rot - 90) < 1e-6 else rot})
        if hole > 0 and b[49] in (2, 3) and abs(I(b, 21) - I(b, 25)) < 1e-4:
            sq.append({'ref': ref, 'pad': name, 'top': [round(I(b, 21), 4), SH.get(b[49])], 'mid': [round(I(b, 29), 4), SH.get(b[50])],
                       'bot': [round(I(b, 37), 4), SH.get(b[51])], 'per_layer_table': len(s6) >= 596})
        if b[49] == 1 and abs(I(b, 21) - I(b, 25)) > 1e-4:       # 'round' with unequal sides = obround (capsule); route_model calls it rect
            ob.append({'ref': ref, 'pad': name, 'x': round(I(b, 13), 4), 'y': round(I(b, 17), 4), 'w': round(I(b, 21), 4), 'h': round(I(b, 25), 4),
                       'rot': round(F(b, 52) % 180, 3), 'mid': [round(I(b, 29), 4), round(I(b, 33), 4), SH.get(b[50])],
                       'bot': [round(I(b, 37), 4), round(I(b, 41), 4), SH.get(b[51])]})
    facts['slots'] = slots
    facts['square_th_pads'] = sq
    # obround lands (2026-12-23 review F11): the model rect's corners are not copper; geo.py measures these pads as capsules
    mp = {(p['ref'], p['pad']): p for p in M['pads']}
    for o in ob:
        p = mp[(o['ref'], o['pad'])]
        assert o['rot'] == 0 and o['mid'][2] == o['bot'][2] == 'round' and abs(p['w'] - o['w']) < 1e-3 and abs(p['h'] - o['h']) < 1e-3 and \
            abs(p['x'] - o['x']) < 1e-3 and abs(p['y'] - o['y']) < 1e-3, ('obround pad not as the model has it', o, p)
        assert [o['w'], o['h']] == o['mid'][:2] == o['bot'][:2], ('obround pad with a per-layer size', o)
    facts['obround_pads'] = ob
    # ------------------------------------------------------------------ rules: PcbDoc Rules6 == rules.txt
    rd = {r['NAME']: r for r in kvs(f, 'Rules6/Data', 'RULEKIND=') if r.get('ENABLED') == 'TRUE'}
    rt = {r['NAME']: r for r in rules_txt()}
    assert set(rd) == set(rt), 'rules.txt and the PcbDoc disagree on the rule list: %s' % (set(rd) ^ set(rt))
    for n, r in rt.items():
        bad = [k for k in r if rd[n].get(k) != r[k]]
        assert not bad, 'rule %s: rules.txt differs from the PcbDoc in %s' % (n, bad)
    f.close()
    nets = sorted({p['net'] for p in M['pads'] if p['net']} | {t['net'] for t in M['tracks']} | {v['net'] for v in M['vias']})
    # Width rules: per-layer [min, max] by override-else-default (sparse-delta keys), priority order
    wr = sorted([r for r in rt.values() if r['RULEKIND'] == 'Width'], key=lambda r: int(r['PRIORITY']))
    width_rules = []
    for r in wr:
        assert r['SCOPE2EXPRESSION'] == 'All'
        lim = {L: [mm(r.get(k + '_MINWIDTH', r['MINLIMIT'])), mm(r.get(k + '_MAXWIDTH', r['MAXLIMIT']))]
               for L, k in facts['stack']['rule_key'].items()}
        width_rules.append({'name': r['NAME'], 'priority': int(r['PRIORITY']), 'scope': r['SCOPE1EXPRESSION'],
                            'nets': sorted(scope_nets(r['SCOPE1EXPRESSION'], classes, nets)), 'lim': lim})
    rule_of = {}
    for n in nets:
        rule_of[n] = next(r['name'] for r in width_rules if n in r['nets'])
    by = {r['name']: r for r in width_rules}
    facts['width_rules'] = width_rules
    facts['width_rule_of'] = rule_of
    facts['wmin'] = {n: {L: by[rule_of[n]]['lim'][L][0] for L in order} for n in nets}
    facts['wmax'] = {n: {L: by[rule_of[n]]['lim'][L][1] for L in order} for n in nets}
    # Clearance rules
    cl = {r['NAME']: r for r in rt.values() if r['RULEKIND'] == 'Clearance'}
    gen = [r for r in cl.values() if r['SCOPE1EXPRESSION'] == 'All' and r['SCOPE2EXPRESSION'] == 'All']
    assert len(gen) == 1
    sd_cls = re.findall(r"InNetClass\('([^']+)'\)", cl['Clearance_SDRAM_INNER']['SCOPE1EXPRESSION'])
    sdram = sorted(set().union(*[classes[c] for c in sd_cls]))
    assert set(sdram) == set(R.SDRAM), 'router.SDRAM differs from the SDRAM classes: %s' % (set(sdram) ^ set(R.SDRAM))
    npth_names = re.findall(r"Name = '([^']*)'", cl['Clearance_NPTH_Track']['SCOPE2EXPRESSION'])
    npth = [p for p in M['pads'] if '%s-%s' % (p['ref'], p['pad']) in npth_names]
    assert npth and all(p['drill'] > 0 and not p['plated'] for p in npth)
    facts['clearance'] = {
        'rule_generic': mm(gen[0]['GAP']), 'design': R.CLEAR,
        'sdram_inner': mm(cl['Clearance_SDRAM_INNER']['GAP']), 'sdram_clk_inner': mm(cl['Clearance_SDRAM_CLK']['GAP']),
        'sdram_classes': sd_cls, 'sdram_nets': sdram, 'inner_layers': re.findall(r"OnLayer\('([^']+)'\)", cl['Clearance_SDRAM_INNER']['SCOPE1EXPRESSION']),
        'npth': mm(cl['Clearance_NPTH_Track']['GAP']), 'npth_names': npth_names,
        'npth_pads': [{'ref': p['ref'], 'pad': p['pad'], 'x': p['x'], 'y': p['y'], 'drill': p['drill']} for p in npth],
        'plane_thru_via': mm(cl['Clearance_Plane_ThruVia']['GAP']), 'plane_npth': mm(cl['Clearance_Plane_NPTH']['GAP']),
        'hole_hole': mm(next(r for r in rt.values() if r['RULEKIND'] == 'HoleToHoleClearance')['GAP']),
        'edge_router': R.EDGE}
    assert abs(facts['clearance']['hole_hole'] - R.HOLE_HOLE) < 1e-4
    pc = {r['NAME']: r for r in rt.values() if r['RULEKIND'] == 'PolygonConnect'}
    facts['polygon_connect'] = {'vias': pc['PolygonConnect_Vias']['CONNECTSTYLE'], 'other': pc['PolygonConnect']['CONNECTSTYLE'],
                                'spoke_w': mm(pc['PolygonConnect']['RELIEFCONDUCTORWIDTH']), 'air': mm(pc['PolygonConnect']['AIRGAPWIDTH']),
                                'entries': int(pc['PolygonConnect']['RELIEFENTRIES'])}
    rv = {r['NAME']: r for r in rt.values() if r['RULEKIND'] == 'RoutingVias'}
    facts['routing_vias'] = {n: {'size': mm(r['WIDTH']), 'hole': mm(r['HOLEWIDTH']), 'min_size': mm(r['MINWIDTH']), 'min_hole': mm(r['MINHOLEWIDTH'])}
                             for n, r in rv.items()}
    # ------------------------------------------------------------------ via types (rules + the base)
    S = list(R.STACK)
    span = lambda v: v['span']
    used = collections.Counter((span(v)[0], span(v)[-1], round(v['size'], 4), round(v['hole'], 4)) for v in M['vias'])
    u, bu, th = rv['RoutingVias_uVia'], rv['RoutingVias_Buried'], rv['RoutingVias']
    laser = [(S[0], S[1]), (S[1], S[2]), (S[3], S[4]), (S[4], S[5])]
    vt = {}
    for a, b in laser:
        for sz, ho in ((mm(u['WIDTH']), mm(u['HOLEWIDTH'])), (mm(u['MINWIDTH']), mm(u['MINHOLEWIDTH']))):
            short = {S[0]: 'Top', S[1]: 'L2', S[2]: 'L3', S[3]: 'L4', S[4]: 'L5', S[5]: 'Bot'}
            vt['%s|%s|%.2f|%.2f' % (a, b, round(sz, 2), round(ho, 2))] = 'laser %s-%s %.2f/%.2f' % (short[a], short[b], round(sz, 2), round(ho, 2))
    vt['%s|%s|%.2f|%.2f' % (S[2], S[3], round(mm(bu['WIDTH']), 2), round(mm(bu['HOLEWIDTH']), 2))] = 'buried L3-L4'
    vt['%s|%s|%.2f|%.2f' % (S[0], S[5], round(mm(th['WIDTH']), 2), round(mm(th['HOLEWIDTH']), 2))] = 'through'
    legal = {tuple(k.split('|')[:2]) + (float(k.split('|')[2]), float(k.split('|')[3])) for k in vt}
    odd = [v for v in M['vias'] if (span(v)[0], span(v)[-1], round(v['size'], 2), round(v['hole'], 2)) not in legal]
    assert all((span(v)[0], span(v)[-1], v['size'], v['hole']) == (S[2], S[3], 0.30, 0.15) for v in odd) and len(odd) == 4, odd
    facts['via_types'] = vt
    facts['via_types_used'] = {'%s|%s|%.2f|%.2f' % k: n for k, n in used.items()}
    facts['base_only_vias'] = [{'net': v['net'], 'x': v['x'], 'y': v['y'], 'size': v['size'], 'hole': v['hole'], 'span': [span(v)[0], span(v)[-1]]}
                               for v in odd]
    # ------------------------------------------------------------------ X3 keep-out areas
    K = json.load(open(KEEPOUTS))
    facts['keepout_areas'] = {'layer': 'Bottom Layer', 'areas': K['areas'], 'source': 'tools/route/x3_molex/final/keepouts.json'}
    assert {k['layer'] for k in ko} == {'Bottom Layer'}
    # ------------------------------------------------------------------ dead vias of the base
    # A via element carries nothing when, within its stack (same net, same axis), the net's copper (a pad, a track, its own plane)
    # meets the stack on at most one layer, or when the element lies outside the layers that copper spans (the antenna test of
    # prune_stubs, one element at a time).  prune_stubs.analyse itself is NOT used for this list: its 0.01 mm join rule is stricter
    # than Altium's and on this base it calls 431 tracks / 57 vias dead (390 / 49 before the 2026-12-24 via-liveness fix; cascading through joints whose ends overlap 0.014 mm apart,
    # which Altium joins: DRC 0 with NetAntennae on), so its via list would hold vias that do carry current.  Every listed via is
    # proven idle below: removing all of them changes no island of route_conn.
    import route_conn as C
    planes = M['planes']
    st = collections.defaultdict(list)
    for v in M['vias']:
        st[(v['net'], round(v['x'], 4), round(v['y'], 4))].append(v)
    tr = collections.defaultdict(list)
    for t in M['tracks']:
        tr[(t['net'], t['layer'])].append(t)
    pn = collections.defaultdict(list)
    for p in M['pads']:
        pn[p['net']].append(p)
    dead = {}
    for (net, x, y), vs in st.items():
        ls = {L for v in vs for L in v['span']}
        sz = max(v['size'] for v in vs)
        hit = set()
        for L in ls:
            if planes.get(L) == net:
                hit.add(L)
            if any(L in (p['layers'] or S) and C.pad_point(p, x, y) <= sz / 2 + 1e-4 for p in pn[net]):
                hit.add(L)
            if any(C.seg_dist(t['x1'], t['y1'], t['x2'], t['y2'], x, y) <= sz / 2 + t['w'] / 2 + 1e-4 for t in tr[(net, L)]):
                hit.add(L)
        idx = sorted(S.index(L) for L in hit)
        for v in vs:
            inside = [L for L in v['span'] if idx and idx[0] <= S.index(L) <= idx[-1]]
            if len(hit) <= 1 or len(inside) <= 1:
                why = 'copper meets its stack on %s' % (', '.join(sorted(hit)) or 'no layer') if len(hit) <= 1 else \
                    'stack element outside the layers its copper spans (%s)' % ', '.join(L for L in S if L in hit)
                dead[(net, round(v['x'], 3), round(v['y'], 3), v['span'][0])] = (why, v)
    isl0 = C.islands(M)
    Md = dict(M, vias=[v for v in M['vias'] if (v['net'], round(v['x'], 3), round(v['y'], 3), v['span'][0]) not in dead])
    isl1 = C.islands(Md)
    for n in {k[0] for k in dead}:
        assert len(isl0.get(n, [])) == len(isl1.get(n, [])), 'removing the idle vias of %s changes its islands' % n
    import prune_stubs as PS
    Mx = {'pads': M['pads'], 'tracks': [dict(t) for t in M['tracks']], 'vias': [dict(v) for v in M['vias']], 'planes': M['planes'], 'board': M['board']}
    pdt, pdv, pnt, pnv = PS.analyse(Mx)
    facts['prune_stubs_base'] = {'dead_tracks': sum(1 for t in pdt if not t.get('trimmed')), 'dead_vias': len(pdv),
                                 'open_after_prune': C.open_count(C.islands(dict(Mx, tracks=pnt, vias=pnv)))}
    facts['dead_vias'] = [{'net': k[0], 'x': k[1], 'y': k[2], 'from': k[3], 'to': w[1]['span'][-1], 'size': w[1]['size'], 'hole': w[1]['hole'],
                           'why': w[0]} for k, w in sorted(dead.items())]
    with open(LIB + '/asar_facts.json', 'w', newline='\n') as fh:
        json.dump(facts, fh, indent=1)
    print('asar_facts.json: stack %s, outline %.2f x %.2f with %d corner arcs r %s, %d classes, %d keep-out fills on %s, %d slots, '
          '%d width rules, %d via types (+%d base-only), %d NPTH pads under the %.3f rule, %d dead vias' % (
              order, W, H, len(arcs), sorted({a['r'] for a in arcs}), len(classes), len(ko), sorted({k['layer'] for k in ko}), len(slots),
              len(width_rules), len(vt), len(odd), len(npth), facts['clearance']['npth'], len(facts['dead_vias'])))


if __name__ == '__main__':
    main()
