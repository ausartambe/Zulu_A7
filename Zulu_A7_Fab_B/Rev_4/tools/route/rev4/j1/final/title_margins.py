"""title_margins.py -- judge stage 2026-12-11 (Fab B Rev 4 J1 step, plan B v6): per-direction silk margins of the new
title 'ZULU A7' (Top) and the new mirrored 'REV 2.7' (Bottom), to set FabB4_Title's post-check tolerances.
Read-only.  Rebuilds the gate's silk geometry exactly as gate_j1.py does for gates/B (geom_res.json, the patched pad
records' mask openings, the JTAG step, then the J1 step: movers' owned overlay, title re-lettered, REV added), then for
each text and each side (W, S, E, N) finds the largest outward growth d of that side of the ink box (0.005 mm steps)
for which every ruled gap stays >= 0.254 in BOTH metrics (copper = Silk To Solder Mask to exposed copper, the DRC
metric; opening = pad + mask expansion, stricter).  A translation of the text by d in a direction moves that side out
by d, so the same numbers bound an offset of Altium's text box from the model's.
    python -B tools/route/rev4/j1/final/title_margins.py <out.json>
"""
import json
import os
import sys

sys.dont_write_bytecode = True
os.environ['PYTHONDONTWRITEBYTECODE'] = '1'
HERE = os.path.dirname(os.path.abspath(__file__))
J1 = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(J1, 'harness'))
import j1lib as L  # noqa: E402
import j1silk as JS  # noqa: E402
import silk_jtag as SK  # noqa: E402
import silkgeo as S  # noqa: E402

GATE = os.path.join(HERE, 'gates', 'B')
STEP, DMAX = 0.005, 1.5


def main():
    out = sys.argv[1]
    pcb = L.scratch_pcb()
    place, mode = L.placements_post(pcb)
    PL = json.load(open(os.path.join(HERE, 'placement.json')))
    spots = json.load(open(os.path.join(HERE, 'spots.json')))
    cur, new = PL['current'], PL['new']
    movers = PL['moved']
    _, P_post = L.post_pad_records(pcb, mode)
    P_res = SK.patch_pcb(P_post, cur, {r: new[r] for r in movers}, {})
    G = json.load(open(os.path.join(GATE, 'geom_res.json')))
    # JS.run_geom's post-processing of geom.py's output (the file holds geom.py's raw output): board-only Bottom lands
    # of the result model's pads, then the pad copper boxes
    Res = json.load(open(os.path.join(GATE, 'result_model.json')))
    lw = {(p['ref'], p['pad']): p['layer_wh'] for p in Res['pads'] if p.get('layer_wh')}
    for p in G['pads']:
        x = lw.get((p['ref'], p['pad']), {}).get('Bottom Layer') if p['side'] == 'Bottom' else None
        if x:
            p['w'], p['h'] = float(x[0]), float(x[1])
        p['cu'] = [p['x'] - p['w'] / 2, p['y'] - p['h'] / 2, p['x'] + p['w'] / 2, p['y'] + p['h'] / 2]
    SK.set_mask(G, P_res)
    i_r = JS.apply_jtag(G, mode)
    info = JS.apply_j1(G, cur, new, spots)
    assert not i_r['problems'] and not info['problems'], (i_r['problems'], info['problems'])
    targets = {'title': info['title']['after']['idx'], 'rev': info['rev']['idx']}
    base_box = S.box_of
    rep = {'gate': os.path.relpath(GATE, HERE).replace(os.sep, '/'), 'mode': mode, 'texts': {}}
    T = S.shown_texts(G, {})
    for name, idx in targets.items():
        t = [u for u in T if u['idx'] == idx][0]
        others = [u for u in T if u['idx'] != idx]
        b0 = base_box(t)
        res = {'text': t['text'], 'anchor': [t['x'], t['y']], 'h': t['h'], 'stroke': t['stroke'],
               'mirrored': t['layer'] == S.BOT, 'box': [round(v, 4) for v in b0], 'sides': {}}
        for side, k, sgn in (('W', 0, -1), ('S', 1, -1), ('E', 2, 1), ('N', 3, 1)):
            last, worst_at_limit = None, None
            d = 0.0
            while d <= DMAX + 1e-9:
                bb = list(b0)
                bb[k] = b0[k] + sgn * d

                def patched(u, _bb=tuple(bb), _idx=idx):
                    return _bb if u.get('idx') == _idx else base_box(u)
                S.box_of = patched
                try:
                    ok, wst = True, None
                    for metric in ('copper', 'opening'):
                        gs = [g for g in S.text_gaps(G, t, others, metric) if g[2] > 0]
                        w = S.worst(gs)
                        if w[0] < w[2] - 1e-9:
                            ok = False
                        if wst is None or w[0] - w[2] < wst[0] - wst[2]:
                            wst = (round(w[0], 4), w[1], w[2], metric)
                finally:
                    S.box_of = base_box
                if not ok:
                    worst_at_limit = wst
                    break
                last = round(d, 4)
                d += STEP
            res['sides'][side] = {'allow': last, 'first_rule_hit': worst_at_limit}
        rep['texts'][name] = res
    json.dump(rep, open(out, 'w', newline='\n'), indent=1)
    for name, r in rep['texts'].items():
        print('%s %r box %s: %s' % (name, r['text'], r['box'], {s: (v['allow'], v['first_rule_hit'][1] if v['first_rule_hit'] else None)
                                                               for s, v in r['sides'].items()}))


if __name__ == '__main__':
    main()
