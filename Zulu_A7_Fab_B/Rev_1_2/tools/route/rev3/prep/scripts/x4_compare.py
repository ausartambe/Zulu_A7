"""X4 (JST S2B-PH-SM4-TB, Top SMD) x shift: +1.63 (centred on the X1 gap) / +2.00 (owner pick) / +2.20 / +2.54
(Rev 2's offset kept). READ-ONLY.

    python -B tools/route/rev3/prep/scripts/x4_compare.py        -> prep/x4_compare.json

For each dx: prep.compute() with every other Rev 3 move as decided, minus the same run with X4 left where it is
(dx 0) = the copper X4 alone rips (tracks, vias, SDRAM DQ vias, by net); the open connections that adds; pad gaps
to X2-29 / X2-30 / U2 / the south edge; the X4 body against other Top bodies; X4's own silk (it moves with the part)
against the X2-29/30 and MP2 mask openings (pad + 0.05) and the free labels C19 / C20 / title (rule 0.254).
"""
import json
import math
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import prep as P  # noqa: E402

C, R = P.C, P.R
sys.path.insert(0, P.TOOLS)
import body_check as BC  # noqa: E402

DXS = (1.63, 2.00, 2.20, 2.54)
MASK = 0.05
SILK = 0.254


def keyset(res):
    rip = res['rip']
    return ({P.tdesc(rip.T[i]) for i in rip.rt}, {P.vdesc(rip.V[i]) for i in rip.rv})


def main():
    base = P.load_base()
    B = P.load_board_read()
    comps = B['components']
    D = json.load(open(os.path.join(P.TOOLS, 'route', 'release_gate', 'comps.json')))
    ref0 = P.compute(base, comps, x4_dx=0.0)
    t0, v0 = keyset(ref0)
    oc0 = C.open_count(C.islands(ref0['after']))
    x4silk = [o for o in B['overlay'] if o['owner'] == 'X4' and o['layer'] == 'Top Overlay' and o['kind'] != 'text']
    labels = [o for o in B['overlay'] if o['owner'] is None and o['layer'] == 'Top Overlay' and o['kind'] == 'text'
              and o['text'] in ('C19', 'C20', 'ZULU A7 2.2', 'C18', 'C21')]
    out = {'_note': __doc__.split('\n\n')[0], 'dx': {}}
    for dx in DXS:
        res = P.compute(base, comps, x4_dx=dx)
        t1, v1 = keyset(res)
        T = res['rip'].T
        V = res['rip'].V
        add_t, add_v = sorted(t1 - t0), sorted(v1 - v0)
        by = {}
        for s in add_t + add_v:
            n = s.split(' ')[0]
            by[n] = by.get(n, 0) + 1
        sd = [s for s in add_v if s.split(' ')[0] in R.SDRAM]
        mm = 0.0
        for i in res['rip'].rt:
            if P.tdesc(T[i]) in add_t:
                mm += P.tlen(T[i]) - sum(P.tlen(pc) for pc in res['rip'].pieces.get(i, []))
        oc = C.open_count(C.islands(res['after']))
        added_opens = {n: oc.get(n, 0) - oc0.get(n, 0) for n in set(oc) | set(oc0) if oc.get(n, 0) != oc0.get(n, 0)}
        bn = res['base_new']
        x4 = [p for p in bn['pads'] if p['ref'] == 'X4']
        gaps = {}
        for name, sel in (('X2-30', lambda p: p['ref'] == 'X2' and p['pad'] == '30'),
                          ('X2-29', lambda p: p['ref'] == 'X2' and p['pad'] == '29'),
                          ('U2', lambda p: p['ref'] == 'U2'), ('X2-31', lambda p: p['ref'] == 'X2' and p['pad'] == '31')):
            qs = [p for p in bn['pads'] if sel(p)]
            g, which = 9.0, ''
            for a in x4:
                for q in qs:
                    d = P.gap_pad_pad(a, q)
                    if d < g:
                        g, which = d, 'X4-%s to %s-%s' % (a['pad'], q['ref'], q['pad'])
            gaps[name] = [round(g, 4), which]
        gaps['south_edge_MP'] = round(min(P.pbox(p)[1] for p in x4), 4)
        top = BC.build(bn, D)['Top']
        bx4 = top['X4']['body']
        bgap = min(((BC.gap(b, c), r) for r, v in top.items() if r != 'X4' for c in v['body'] for b in bx4), key=lambda z: z[0])
        # silk: X4's own primitives shifted dx against masks and the labels
        ddx = dx
        silk = [[o['box'][0] + ddx, o['box'][1], o['box'][2] + ddx, o['box'][3]] for o in x4silk]
        masks = [(p, (P.pbox(p)[0] - MASK, P.pbox(p)[1] - MASK, P.pbox(p)[2] + MASK, P.pbox(p)[3] + MASK))
                 for p in bn['pads'] if 'Top Layer' in P.pad_layers(p) and p['ref'] != 'X4']
        own_masks = [(p, (P.pbox(p)[0] - MASK, P.pbox(p)[1] - MASK, P.pbox(p)[2] + MASK, P.pbox(p)[3] + MASK)) for p in x4]
        s_mask = min(((BC.gap(s, m), P.pdesc(p)) for s in silk for p, m in masks), key=lambda z: z[0])
        lab = {}
        for o in labels:
            g1 = min(BC.gap(o['box'], s) for s in silk)
            g2 = min(BC.gap(o['box'], m) for _, m in own_masks)
            lab[o['text']] = {'to_x4_silk': round(g1, 3), 'to_x4_mask': round(g2, 3), 'ok': min(g1, g2) >= SILK - 1e-4}
        out['dx'][str(dx)] = {
            'x4_origin_x': round(comps['X4']['x'] + dx, 4),
            'x4_pads': {p['pad']: [p['x'], p['y']] for p in x4},
            'x4_rip_tracks': len(add_t), 'x4_rip_vias': len(add_v), 'x4_rip_copper_mm': round(mm, 3),
            'x4_rip_by_net': dict(sorted(by.items())), 'sdram_dq_vias': sd, 'added_opens': added_opens,
            'rip_tracks': add_t, 'rip_vias': add_v, 'pad_gaps': gaps,
            'body_gap_top': [round(bgap[0], 3), bgap[1]], 'x4_silk_to_other_mask': [round(s_mask[0], 3), s_mask[1]],
            'labels_vs_x4': lab}
        print('dx %.2f: X4 rips %d tracks (%.2f mm) + %d vias; SDRAM vias %s; opens %s; gaps %s; body %.3f (%s); '
              'silk-mask %.3f (%s); labels %s' % (dx, len(add_t), mm, len(add_v), sd, added_opens, gaps, bgap[0], bgap[1],
                                                 s_mask[0], s_mask[1], lab))
        print('     by net %s' % by)
    json.dump(out, open(os.path.join(P.PREP, 'x4_compare.json'), 'w', newline='\n'), indent=1)


if __name__ == '__main__':
    main()
