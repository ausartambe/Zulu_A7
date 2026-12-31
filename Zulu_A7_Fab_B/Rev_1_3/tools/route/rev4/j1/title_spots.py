"""title_spots.py -- candidate spots for the Fab B Rev 4 silkscreen title change (read-only on the project).

    python -B tools/route/rev4/j1/title_spots.py <base_moved.json> <out_dir> [--step 0.2]

Geometry = the scratch pre-JTAG PcbDoc's overlay with the JTAG step applied (as gate_j1.py does), the given model's pads
and bodies (e.g. place_j1's J1-only base_moved: J1 at its new site, board.w 68.58), J1's owned overlay moved with J1.
  Top     'ZULU A7' (1.30 / 0.18, as the released title): the old anchor (37.70, 3.77) and the anchor that keeps the old
          text's centre; gaps in both metrics (copper = Silk To Solder Mask to exposed copper; opening = pad + mask
          expansion, stricter), to other silk, to the edge, to Top bodies.
  Bottom  'REV 2.7' MIRRORED (rot 0; ink runs -x from the anchor), 1.30 / 0.18 and 1.00 / 0.15: silkgeo.search over the
          whole board (opening metric + 0.006 margin, off every Bottom body), the best spot of each free region, with the
          gap to J1's pads, the vias under the ink box (tented: no rule, info) and the worst gap in both metrics.
Writes <out_dir>/title_spots.json, title_spots.txt and spots_<name>.json files ready for gate_j1.py.
"""
import argparse
import json
import math
import os
import sys

sys.dont_write_bytecode = True
os.environ['PYTHONDONTWRITEBYTECODE'] = '1'
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, 'harness'))
import j1lib as L  # noqa: E402
JL = L._jl()
import silk_jtag as SK  # noqa: E402
import silkgeo as S  # noqa: E402
import j1silk as JS  # noqa: E402


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('base_moved')
    ap.add_argument('out')
    ap.add_argument('--step', type=float, default=0.2)
    a = ap.parse_args()
    out = os.path.abspath(a.out)
    os.makedirs(out, exist_ok=True)
    pcb = L.scratch_pcb()
    M, _ = JL.strip_ko(json.load(open(a.base_moved)))
    M = {k: v for k, v in M.items() if k != 'outline'}
    for v in M['vias']:
        v['span'] = JL.span(v)
    mp = out + '/model_for_geom.json'
    json.dump(M, open(mp, 'w', newline='\n'))
    place, mode = L.placements_post(pcb)
    Bc = json.load(open(L.CURRENT))
    bp = {(p['ref'], p['pad']): p for p in Bc['pads']}
    movers = sorted({p['ref'] for p in M['pads'] if JL.pk(p) != JL.pk(bp[(p['ref'], p['pad'])])})
    cur, new = {}, {}
    if movers:
        cal, LOC = L.calibrate(Bc, place, movers)
        new = JL.derive(M, LOC, movers)
        cur = {r: {k: place[r][k] for k in ('x', 'y', 'rot', 'layer')} for r in movers}
    D = json.load(open(L.JTAG_COMPS))
    for c in D['comps']:
        if c['ref'] in new:
            c['rot'], c['layer'] = new[c['ref']]['rot'], new[c['ref']]['layer']
    cp = out + '/comps_for_geom.json'
    json.dump(D, open(cp, 'w', newline='\n'))
    P_pre, P_post = L.post_pad_records(pcb, mode)
    P_res = SK.patch_pcb(P_post, cur, new, {})
    G = JS.run_geom(pcb, mp, cp, out + '/geom.json', M)
    SK.set_mask(G, P_res)
    JS.apply_jtag(G, mode)
    SK.apply_change(G, cur, new, {})
    W, H = G['board']['w'], G['board']['h']
    T = S.shown_texts(G, {})
    j1b = [p for p in G['pads'] if p['ref'] == 'J1' and p['side'] == 'Bottom']
    rep = {'model': os.path.abspath(a.base_moved), 'model_md5': L.md5(a.base_moved), 'board': G['board'], 'movers': movers,
           'new': new}
    lines = ['geometry: %s (md5 %s), board %.2f x %.2f, movers %s' % (a.base_moved, rep['model_md5'][:8], W, H, movers)]

    def measure(t):
        gs = S.text_gaps(G, t, [u for u in T if u['idx'] != t.get('idx')])
        r = {'at': [t['x'], t['y']], 'h': t['h'], 'stroke': t['stroke'], 'box': [round(v, 4) for v in S.box_of(t)]}
        for metric in ('copper', 'opening'):
            g2 = [g for g in S.text_gaps(G, t, [u for u in T if u['idx'] != t.get('idx')], metric) if g[2] > 0]
            w = S.worst(g2)
            r['worst_' + metric] = (round(w[0], 4), w[1])
            r['below_' + metric] = [(round(g, 4), what) for g, what, rule in g2 if g < rule - 1e-4]
        r['edge'] = round([g for g in gs if g[1] == 'board edge'][0][0], 4)
        r['silk_nearest'] = min(((round(g, 4), what) for g, what, rule in gs if what.startswith(('text', 'track', 'arc'))),
                                default=None)
        r['bodies_hit'] = [(round(g, 4), what) for g, what, rule in gs if rule == 0.0 and g < 0]
        r['body_nearest'] = min(((round(g, 4), what) for g, what, rule in gs if rule == 0.0), default=None)
        b = S.box_of(t)
        side = 'Top' if t['layer'] == S.TOP else 'Bottom'
        lay = 'Top Layer' if side == 'Top' else 'Bottom Layer'
        under = [v for v in M['vias'] if lay in v['span'] and S.circ_box(v['x'], v['y'], v['size'] / 2, b) < 0]
        r['vias_under_ink'] = len(under)
        r['through_vias_under_ink'] = sum(1 for v in under if v['span'] == L.STACK)
        if side == 'Bottom' and j1b:
            r['gap_to_j1_pads'] = round(min(S.pad_box_gap(p, b, 'copper') for p in j1b), 4)
        return r

    # ------------------------------------------------------------------ Top title
    ts = [t for t in G['texts'] if t['kind'] == 'free' and t['layer'] == S.TOP and t['text'] == L.TITLE_FROM]
    assert len(ts) == 1, ts
    t0 = ts[0]
    old_box = S.box_of(t0)
    top = {'old': dict(text=t0['text'], **measure(t0))}
    cx_old = (old_box[0] + old_box[2]) / 2
    w_new = S.ink_w(L.TITLE_TO, t0['h'])
    cands = {'anchor_kept': (round(t0['x'], 4), round(t0['y'], 4)),
             'centre_kept': (round(cx_old - w_new / 2, 2), round(t0['y'], 4))}
    for name, (x, y) in cands.items():
        t = dict(t0, text=L.TITLE_TO, x=x, y=y)
        top[name] = dict(text=L.TITLE_TO, **measure(t))
    rep['top'] = top
    lines.append('TOP title (1.30 / 0.18):')
    for name, r in top.items():
        lines.append('  %-12s %r at (%.2f, %.2f) box %s: worst copper %s, opening %s, silk %s, edge %.3f, bodies hit %s, '
                     'below 0.254 %s / %s, vias under ink %d' % (name, r['text'], r['at'][0], r['at'][1], r['box'], r['worst_copper'],
                                                                 r['worst_opening'], r['silk_nearest'], r['edge'], r['bodies_hit'],
                                                                 r['below_copper'], r['below_opening'], r['vias_under_ink']))

    # ------------------------------------------------------------------ Bottom REV text
    rep['bottom'] = {}
    lines.append('BOTTOM %r mirrored, rot 0 (ink runs -x from the anchor):' % L.REV_TEXT)
    for h, st in ((1.30, 0.18), (1.00, 0.15)):
        base = dict(idx=JS.REV_IDX, layer=S.BOT, text=L.REV_TEXT, h=h, stroke=st, rot=0.0, kind='free', shown=True, ref=None)
        w = S.ink_w(L.REV_TEXT, h)
        xs = S.frange(round(w + st / 2 + 0.3, 1), round(W - 0.3, 1), a.step)
        ys = S.frange(0.4, round(H - h - 0.4, 1), a.step)
        hits = S.search(G, T, base, xs, ys, (W / 2, H / 2))
        # free regions: cluster the accepted anchors (8-connected on the grid), keep each region's most central spot
        acc = {(round(x / a.step), round(y / a.step)): (x, y, wg, what) for _, x, y, _, wg, what in hits}
        seen, regions = set(), []
        for k in acc:
            if k in seen:
                continue
            stack, comp = [k], []
            seen.add(k)
            while stack:
                q = stack.pop()
                comp.append(q)
                for dx in (-1, 0, 1):
                    for dy in (-1, 0, 1):
                        n = (q[0] + dx, q[1] + dy)
                        if n in acc and n not in seen:
                            seen.add(n)
                            stack.append(n)
            cx = sum(acc[q][0] for q in comp) / len(comp)
            cy = sum(acc[q][1] for q in comp) / len(comp)
            best = min(comp, key=lambda q: (acc[q][0] - cx) ** 2 + (acc[q][1] - cy) ** 2)
            x, y = acc[best][0], acc[best][1]
            t = dict(base, x=x, y=y)
            r = measure(t)
            r['region_anchors'] = len(comp)
            r['region_anchor_box'] = [min(acc[q][0] for q in comp), min(acc[q][1] for q in comp), max(acc[q][0] for q in comp),
                                      max(acc[q][1] for q in comp)]
            regions.append(r)
        regions.sort(key=lambda r: -r['region_anchors'])
        # every accepted anchor ranked for legibility: fewest through vias under the ink, then fewest vias, then the
        # largest worst gap (opening metric); spots kept >= 3 mm apart
        ranked = []
        for _, x, y, _, wg, what in hits:
            t = dict(base, x=x, y=y)
            b = S.box_of(t)
            under = [v for v in M['vias'] if 'Bottom Layer' in v['span'] and S.circ_box(v['x'], v['y'], v['size'] / 2, b) < 0]
            ranked.append((sum(1 for v in under if v['span'] == L.STACK), len(under), -wg, x, y))
        ranked.sort()
        picks = []
        for th, nv, mwg, x, y in ranked:
            if all(math.hypot(x - q['at'][0], y - q['at'][1]) >= 3.0 for q in picks):
                r = measure(dict(base, x=x, y=y))
                picks.append(r)
            if len(picks) >= 10:
                break
        rep['bottom']['h%.2f' % h] = {'grid': [xs[0], xs[-1], ys[0], ys[-1], a.step], 'accepted': len(hits), 'regions': regions,
                                      'legible': picks}
        lines.append('  h %.2f / %.2f: %d accepted anchors in %d free regions (grid %.2f)' % (h, st, len(hits), len(regions), a.step))
        lines.append('   most legible (fewest through vias, then vias, under the ink; >= 3 mm apart):')
        for r in picks:
            lines.append('    anchor (%.2f, %.2f) box %s: vias under ink %d (through %d); worst copper %s, opening %s, silk %s, '
                         'edge %.3f, body %s, to J1 pads %s' % (
                             r['at'][0], r['at'][1], r['box'], r['vias_under_ink'], r['through_vias_under_ink'], r['worst_copper'],
                             r['worst_opening'], r['silk_nearest'], r['edge'], r['body_nearest'], r.get('gap_to_j1_pads')))
        lines.append('   largest free regions (centre anchor):')
        for r in regions[:8]:
            lines.append('    anchor (%.2f, %.2f) box %s, region %d anchors %s: worst copper %s, opening %s, silk %s, edge %.3f, '
                         'body %s, to J1 pads %s, vias under ink %d' % (
                             r['at'][0], r['at'][1], r['box'], r['region_anchors'], r['region_anchor_box'], r['worst_copper'],
                             r['worst_opening'], r['silk_nearest'], r['edge'], r['body_nearest'], r.get('gap_to_j1_pads'),
                             r['vias_under_ink']))
    json.dump(rep, open(out + '/title_spots.json', 'w', newline='\n'), indent=1, default=str)
    open(out + '/title_spots.txt', 'w', newline='\n').write('\n'.join(lines) + '\n')
    print('\n'.join(lines))


if __name__ == '__main__':
    main()
