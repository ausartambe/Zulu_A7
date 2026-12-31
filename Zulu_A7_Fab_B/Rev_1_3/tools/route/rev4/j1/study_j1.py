"""study_j1.py -- measurements for the Fab B Rev 4 J1 move + 2.70 in cut, on the post-JTAG result model (read-only).

    python -B tools/route/rev4/j1/study_j1.py <out_dir> [--new-e 68.58] [--dx -1.27]

Writes <out_dir>/study_j1.json and study_j1.txt:
  * J1 now / moved: pads, edge relation, model and exact (octagon / square) copper;
  * everything (pads, tracks, vias) within 1.5 mm (edge to edge) of J1's NEW pads on every layer, by part / net;
  * parts (pad extent or body) within 3 mm of J1's new pads;
  * hand-solder gap: exact J1 copper to every SMD pad on Top and Bottom, Rev 2 (= CURRENT) and with J1 moved alone;
  * every copper object closer than 0.40 to the NEW east edge (or past it), and the minimum per class;
  * the freed east corners (no copper on a layer) as free-box scans;
  * the largest cut that keeps J1's edge relation (2.18 to the outer column) with J1 moved by the same amount.
"""
import json
import math
import os
import sys
from collections import defaultdict

sys.dont_write_bytecode = True
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, 'harness'))
import j1lib as L  # noqa: E402
sys.path.insert(1, L.JTAG_HARNESS)
sys.path.insert(2, L.TOOLS)
import judge as J  # noqa: E402
import body_check as BC  # noqa: E402
import sliver as SL  # noqa: E402


def main():
    out = sys.argv[1]
    new_e = float(sys.argv[sys.argv.index('--new-e') + 1]) if '--new-e' in sys.argv else L.W_NEW
    dx = float(sys.argv[sys.argv.index('--dx') + 1]) if '--dx' in sys.argv else L.J1_DX
    os.makedirs(out, exist_ok=True)
    assert L.md5(L.CURRENT) == L.CURRENT_MD5, 'CURRENT result model changed'
    M = json.load(open(L.CURRENT))
    for v in M['vias']:
        v['span'] = J.span(v)
    P0 = SL.read_pcb(L.scratch_pcb())
    j1shape = {k[1]: v['per']['Top']['shape'] for k, v in P0['pads'].items() if k[0] == 'J1'}
    j1 = [p for p in M['pads'] if p['ref'] == 'J1']
    j1n = [L.shift_pad(p, dx) for p in j1]
    rep, T = {'current_model': L.CURRENT, 'new_e': new_e, 'dx': dx}, []
    T.append('post-JTAG model %s (%d pads, %d tracks, %d vias); new east edge %.2f; J1 dx %.2f' % (
        L.CURRENT_MD5[:8], len(M['pads']), len(M['tracks']), len(M['vias']), new_e, dx))
    outer = max(p['x'] for p in j1)
    T.append('J1 now: columns x %s, rows y %.2f..%.2f, pad %.4f, drill %.3f; outer column to edge %.4f; pad copper to '
             'edge %.4f' % (sorted({p['x'] for p in j1}), min(p['y'] for p in j1), max(p['y'] for p in j1), j1[0]['w'],
                            j1[0]['drill'], L.W_OLD - outer, L.W_OLD - outer - j1[0]['w'] / 2))
    T.append('J1 moved: columns x %s; outer column to the new edge %.4f; pad copper to the new edge %.4f; Pads6 shapes %s' % (
        sorted({p['x'] for p in j1n}), new_e - (outer + dx), new_e - (outer + dx) - j1[0]['w'] / 2, j1shape))

    # ---------------------------------------------------------------- neighbourhood of the NEW J1 pads, every layer
    objs = [('p', p) for p in M['pads'] if p['ref'] != 'J1'] + [('t', t) for t in M['tracks']] + [('v', v) for v in M['vias']]
    near = []
    for k, o in objs:
        lay = set(J.pad_layers(o)) if k == 'p' else {o['layer']} if k == 't' else set(o['span'])
        best = None
        for p in j1n:
            g = J.gap('p', p, k, o)
            if best is None or g < best[0]:
                best = (g, p['pad'])
        if best[0] < 1.5:
            near.append({'kind': k, 'desc': J.desc(k, o), 'layers': sorted(lay, key=L.STACK.index), 'net': o.get('net'),
                         'ref': o.get('ref'), 'gap_new_j1_model': round(best[0], 4), 'nearest_pad': best[1],
                         'gap_old_j1_model': round(min(J.gap('p', p, k, o) for p in j1), 4)})
    near.sort(key=lambda r: r['gap_new_j1_model'])
    rep['near_new_j1'] = near
    clash = [r for r in near if r['gap_new_j1_model'] < 0.09 + 1e-9 and r['net'] not in {p['net'] for p in j1}]
    T.append('objects within 1.5 mm of J1\'s NEW pads (model rect copper): %d; overlapping or < 0.09 to another net: %d' % (
        len(near), len(clash)))
    by = defaultdict(list)
    for r in near:
        by[(r['kind'], r['ref'] or r['net'])].append(r)
    for key, rs in sorted(by.items(), key=lambda kv: min(r['gap_new_j1_model'] for r in kv[1])):
        T.append('   %s %-14s n %3d  min gap new %.4f (old %.4f)  layers %s' % (
            key[0], key[1], len(rs), min(r['gap_new_j1_model'] for r in rs), min(r['gap_old_j1_model'] for r in rs),
            sorted({l for r in rs for l in r['layers']}, key=L.STACK.index)))

    # ---------------------------------------------------------------- parts within 3 mm
    D = json.load(open(L.JTAG_COMPS))
    parts = BC.build(M, D)
    j1ext = (min(p['x'] for p in j1n) - j1[0]['w'] / 2, min(p['y'] for p in j1n) - j1[0]['h'] / 2,
             max(p['x'] for p in j1n) + j1[0]['w'] / 2, max(p['y'] for p in j1n) + j1[0]['h'] / 2)
    prow = []
    for side in ('Top', 'Bottom'):
        for ref, v in parts[side].items():
            if ref.split('[')[0] == 'J1':
                continue
            pe = BC.ext([b for b, _ in v['pads']]) if v['pads'] else None
            bodies = v['body'] or ([pe] if pe else [])
            g = min([BC.gap(j1ext, b) for b in bodies] + ([BC.gap(j1ext, pe)] if pe else []))
            if g < 3.0:
                prow.append((round(g, 4), side, ref, [round(u, 3) for u in (pe or [])], [[round(u, 3) for u in b] for b in v['body']]))
    prow.sort()
    rep['parts_within_3mm'] = prow
    T.append('parts (pad extent or body) within 3 mm of J1\'s NEW pad extent %s: %d' % ([round(u, 4) for u in j1ext], len(prow)))
    for r in prow:
        T.append('   %.4f %-6s %-10s pads %s body %s' % r)

    # ---------------------------------------------------------------- hand-solder gap (exact J1 copper)
    smd = [p for p in M['pads'] if not p['drill'] and p['layers'] and p['ref'] != 'J1']
    hg_old = L.hand_gap(j1, j1shape, smd)
    hg_new = L.hand_gap(j1n, j1shape, smd)
    for tag, rows in (('Rev 2 / CURRENT', hg_old), ('J1 moved alone', hg_new)):
        for side in ('Top Layer', 'Bottom Layer'):
            rs = [r for r in rows if r[3] == side]
            T.append('hand-solder gap %s %s: min %s; < 0.50: %d %s' % (tag, side, rs[0] if rs else None,
                                                                    sum(1 for r in rs if r[0] < 0.5),
                                                                    [r[:3] for r in rs if r[0] < 0.5][:12]))
            T.append('     five nearest: %s' % [r[:3] for r in rs[:5]])
    rep['hand_gap_current'] = hg_old[:40]
    rep['hand_gap_j1_moved_alone'] = hg_new[:60]
    # model (rect) metric too
    mrows = sorted((round(J.gap('p', p, 'p', q), 4), 'J1-%s' % p['pad'], '%s-%s' % (q['ref'], q['pad']), q['layers'][0])
                   for p in j1 for q in smd if q['layers'][0] in p['layers'])
    for side in ('Top Layer', 'Bottom Layer'):
        rs = [r for r in mrows if r[3] == side]
        T.append('hand-solder gap Rev 2, model rect metric, %s: min %s' % (side, rs[0] if rs else None))

    # ---------------------------------------------------------------- copper to the NEW east edge
    erow = []
    for k, o in [('p', p) for p in M['pads']] + [('t', t) for t in M['tracks']] + [('v', v) for v in M['vias']]:
        b = J.bbox(k, o)
        e_old, e_new = L.W_OLD - b[2], new_e - b[2]
        if e_new < 0.40 + 1e-9:
            erow.append((round(e_new, 4), round(e_old, 4), k, J.desc(k, o)))
    erow.sort()
    rep['east_edge_lt_0.40'] = erow
    cls = defaultdict(list)
    for r in erow:
        cls[r[2]].append(r)
    T.append('copper objects with extent < 0.40 from the NEW edge x %.2f (bbox metric): %d (pads %d, tracks %d, vias %d); '
             'past the new edge: %d' % (new_e, len(erow), len(cls['p']), len(cls['t']), len(cls['v']),
                                        sum(1 for r in erow if r[0] < 0)))
    for r in erow[:80]:
        T.append('   new %.4f (old %.4f) %s %s' % r)
    allc = [('p', p) for p in M['pads']] + [('t', t) for t in M['tracks']] + [('v', v) for v in M['vias']]
    T.append('CURRENT minimum copper-to-east-edge (bbox): pads %.4f, tracks %.4f, vias %.4f' % tuple(
        min(L.W_OLD - J.bbox(k, o)[2] for k, o in allc if k == kk) for kk in ('p', 't', 'v')))
    T.append('CURRENT minimum copper-to-edge (all four edges, bbox): %s' % (min(
        (round(min(b[0], b[1], L.W_OLD - b[2], L.H - b[3]), 4), J.desc(k, o)) for k, o in allc for b in [J.bbox(k, o)]),))

    # ---------------------------------------------------------------- the largest cut keeping J1's relation
    # J1 moves west by the cut c; nothing else may come within the rules -- information only: the free strip west of
    # J1's inner column decides it
    T.append('largest cut keeping the J1 edge relation: see the free-strip scan below (information only)')
    for c in (1.27, 2.54, 3.81, 5.08):
        jx = [L.shift_pad(p, -c) for p in j1]
        hit_parts = sorted({o.get('ref') or o['net'] for k, o in objs if k == 'p' and min(J.gap('p', p, k, o) for p in jx) < 0.09
                            and o['net'] not in {p['net'] for p in j1}})
        hit_cu = sum(1 for k, o in objs if k != 'p' and min(J.gap('p', p, k, o) for p in jx) < 0.09
                     and o['net'] not in {p['net'] for p in j1})
        T.append('   cut %.2f (%.3f in, east %.2f): J1 inner column x %.2f; other-net pads clashing (< 0.09): %s; tracks/vias '
                 'clashing: %d' % (c, (L.W_OLD - c) / 25.4, L.W_OLD - c, min(p['x'] for p in jx), hit_parts, hit_cu))

    json.dump(rep, open(os.path.join(out, 'study_j1.json'), 'w', newline='\n'), indent=1, default=str)
    open(os.path.join(out, 'study_j1.txt'), 'w', newline='\n').write('\n'.join(T) + '\n')
    print('\n'.join(T))


if __name__ == '__main__':
    main()
