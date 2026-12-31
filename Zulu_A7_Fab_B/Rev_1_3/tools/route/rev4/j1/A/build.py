"""build.py -- planner A: compose a twin plan (final_plan format, moves []) from a design file, prune it to a fixpoint and
run a quick exact pre-gate check.  Read-only on the project; writes only <out_dir>.

    python -B tools/route/rev4/j1/A/build.py <design.py> <base_moved.json> <out_dir> [router.json ...]

design.py defines
  RIP_T = [(net, layer, x1, y1, x2, y2), ...]      base tracks to remove (matched to 3 decimals, either direction)
  RIP_V = [(net, x, y), ...]                       every base via of the net at that point (the whole stack)
  TRACKS = [(net, layer, w, [(x, y), (x, y), ...]), ...]   polylines of new copper
  VIAS = [(net, x, y, kind), ...]   kind: through | top_l2 | l2_l3 | l3_l4 | l4_l5 | l5_bot | stack_top (Top-L3) |
                                    stack_bot (L4-Bot) | full (Top..Bot lasers + buried) | stack_l3_bot (L3..Bot)
Writes <out_dir>/plan.json, result.json, qc.txt."""
import json
import os
import sys

sys.dont_write_bytecode = True
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import alib as A  # noqa: E402

KINDS = {
    'through': [('Top Layer', 'Bottom Layer', 0.35, 0.20)],
    'top_l2': [('Top Layer', 'L2-GND', 0.30, 0.15)],
    'l2_l3': [('L2-GND', 'L3-SIG', 0.30, 0.15)],
    'l3_l4': [('L3-SIG', 'L4-SIG', 0.27, 0.15)],
    'l4_l5': [('L4-SIG', 'L5-VCC3V3', 0.30, 0.15)],
    'l5_bot': [('L5-VCC3V3', 'Bottom Layer', 0.30, 0.15)],
}
KINDS['stack_top'] = KINDS['top_l2'] + KINDS['l2_l3']
KINDS['stack_bot'] = KINDS['l4_l5'] + KINDS['l5_bot']
KINDS['stack_l3_bot'] = KINDS['l3_l4'] + KINDS['stack_bot']
KINDS['stack_top_l4'] = KINDS['stack_top'] + KINDS['l3_l4']
KINDS['full'] = KINDS['stack_top'] + KINDS['l3_l4'] + KINDS['stack_bot']


def r3(v):
    return round(v, 3)


def main():
    a = sys.argv[1:]
    noprune = '--noprune' in a
    a = [x for x in a if x != '--noprune']
    design, bm_p, out = a[0], a[1], a[2]
    extra = a[3:]
    D = {}
    D["__file__"] = os.path.abspath(design)
    exec(open(design).read(), D)
    BM = A.load(bm_p)
    os.makedirs(out, exist_ok=True)
    rem, remv = [], []
    for (net, layer, x1, y1, x2, y2) in D.get('RIP_T', []):
        want = {(r3(x1), r3(y1)), (r3(x2), r3(y2))}
        hit = [t for t in BM['tracks'] if t['net'] == net and t['layer'] == layer and
               {(r3(t['x1']), r3(t['y1'])), (r3(t['x2']), r3(t['y2']))} == want]
        if not hit:
            raise SystemExit('RIP_T: no base track %s %s (%s,%s)-(%s,%s)' % (net, layer, x1, y1, x2, y2))
        rem.append(hit[0])
    for (net, x, y) in D.get('RIP_V', []):
        hit = [v for v in BM['vias'] if v['net'] == net and abs(v['x'] - x) < 1e-3 and abs(v['y'] - y) < 1e-3]
        if not hit:
            raise SystemExit('RIP_V: no base via %s (%s,%s)' % (net, x, y))
        remv += hit
    tracks, vias = [], []
    for (net, layer, w, pts) in D.get('TRACKS', []):
        for (x1, y1), (x2, y2) in zip(pts, pts[1:]):
            tracks.append({'net': net, 'layer': layer, 'w': w, 'x1': x1, 'y1': y1, 'x2': x2, 'y2': y2})
    for (net, x, y, kind) in D.get('VIAS', []):
        for fr, to, size, hole in KINDS[kind]:
            vias.append({'net': net, 'x': x, 'y': y, 'size': size, 'hole': hole, 'from': fr, 'to': to})
    parts = [{'remove': rem, 'remove_vias': [A.cv_rm(v) for v in remv], 'tracks': tracks, 'vias': vias}]
    for f in extra:
        P = json.load(open(f))
        parts.append({'remove': P.get('remove', []), 'remove_vias': P.get('remove_vias', []),
                      'tracks': P.get('tracks', []), 'vias': P.get('vias', [])})
    lines = []

    def log(s):
        lines.append(s)
        print(s)
    plan, R = A.compose(BM, parts, log=log, prune=not noprune)
    plan['_comment'] = 'Fab B Rev 4 J1 move, planner A: %s%s' % (os.path.basename(design), (' + ' + ' + '.join(map(os.path.basename, extra))) if extra else '')
    json.dump(plan, open(os.path.join(out, 'plan.json'), 'w', newline='\n'), indent=1)
    json.dump(R, open(os.path.join(out, 'result.json'), 'w', newline='\n'))
    nets = sorted({o['net'] for o in plan['remove'] + plan['remove_vias'] + plan['tracks'] + plan['vias']})
    log('plan: remove %d tracks + %d vias, add %d tracks + %d vias on %d nets %s' % (
        len(plan['remove']), len(plan['remove_vias']), len(plan['tracks']), len(plan['vias']), len(nets), nets))
    oc = A.C.open_count(A.C.islands(R))
    log('open after plan: %d %s' % (sum(oc.values()), {k: v for k, v in oc.items() if v}))
    # quick checks on the new copper
    new_t = [t for t in R['tracks'] if A.tk(t) in {A.tk(x) for x in plan['tracks']}]
    new_v = [v for v in R['vias'] if A.vk(v) in {A.vk(x) for x in plan['vias']}]
    # moved pads (the movers) count as new copper too
    mv = json.load(open(os.path.join(os.path.dirname(bm_p), 'placement.json')))['moved']
    new_p = [p for p in R['pads'] if p['ref'] in mv]
    rows = A.margins(R, [('t', t) for t in new_t] + [('v', v) for v in new_v] + [('p', p) for p in new_p], limit=0.10)
    log('clearance of new copper / moved pads < 0.10: %d' % len(rows))
    for r in rows[:60]:
        log('   %s' % (r,))
    hr = [r for r in A.holes(R, new_v) if r[0] < 0.24]
    log('hole-to-hole < 0.24 (new vias): %d %s' % (len(hr), hr[:10]))
    to = A.through_over_smd(R, new_v)
    log('through via near / over SMD (< 0.05): %s' % (to,))
    er = [r for r in A.edge_rows(R, [('t', t) for t in new_t] + [('v', v) for v in new_v]) if r[0] < 0.40]
    log('new copper < 0.40 from an edge: %s' % (er,))
    ob = A.octi(plan['tracks'])
    log('off-45 added tracks: %d %s' % (len(ob), [(o, (t['net'], t['layer'], t['x1'], t['y1'], t['x2'], t['y2'])) for o, t in ob[:8]]))
    ja = A.junction_angles(R, new_t)
    log('junctions of added tracks under 90 deg: %s' % (ja,))
    import relief as RF
    sp = RF.spokes(R)
    log('relief: %s' % {k: sp[k]['ok'] for k in ('J1-5', 'J1-6', 'J1-11', 'J1-12') if k in sp})
    for k in ('J1-5', 'J1-6', 'J1-11', 'J1-12'):
        if k in sp and sp[k]['ok'] < 4:
            log('   %s %s' % (k, [(s['dir'], s['nearest'], s['clear_margin']) for s in sp[k]['spokes'] if not s['ok']]))
    open(os.path.join(out, 'qc.txt'), 'w', newline='\n').write('\n'.join(lines) + '\n')


if __name__ == '__main__':
    main()
