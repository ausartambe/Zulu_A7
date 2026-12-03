"""Probe: copper fills / non-pour regions / arcs (not in the router model), and the moved parts' records."""
import pcb
from g import REV

for rev in (2, 1):
    d = pcb.load(REV[rev]['pcb'])
    C = pcb.comps(d)
    N = pcb.nets(d)
    print('==== rev', rev)
    F = pcb.fills(d, C, N)
    print(' fills on copper:', [(f['layer'], f['net'], f['owner'], round(f['x1'], 3), round(f['y1'], 3)) for f in F if f['L'] in pcb.CU])
    R = pcb.regions(d, C, N)
    cu = [r for r in R if r['L'] in pcb.CU]
    print(' Regions6 on copper: %d (polygon-owned %d)' % (len(cu), sum(1 for r in cu if r['poly'] != 0xFFFF)))
    for r in cu:
        if r['poly'] == 0xFFFF:
            xs = [p[0] for p in r['pts']]
            ys = [p[1] for p in r['pts']]
            print('   free region', r['layer'], r['net'], r['owner'], 'bb %.2f..%.2f x %.2f..%.2f' % (min(xs), max(xs), min(ys), max(ys)), r['props'].get('KIND'))
    SR = pcb.regions(d, C, N, 'ShapeBasedRegions6/Data')
    print(' ShapeBasedRegions6 (layer, net, poly-owned, owner):', sorted(set((r['layer'], r['net'], r['poly'] != 0xFFFF, r['owner']) for r in SR), key=str)[:30])
    A = pcb.arcs(d, C, N)
    print(' arcs on copper:', sum(1 for a in A if a['L'] in pcb.CU))
    for p in pcb.pads(d, C, N):
        if p['ref'] in ('U10', 'C168', 'C161'):
            print('  pad', p['ref'], p['pad'], p['net'], round(p['x'], 4), round(p['y'], 4), 'top', [round(v, 4) if isinstance(v, float) else v for v in p['top']],
                  'bot', [round(v, 4) if isinstance(v, float) else v for v in p['bot']], 'rot', p['rot'], 'L', p['L'], 'mask', round(p['mask'], 4), 'paste', round(p['paste'], 4),
                  'flags', p['raw'][0:3].hex(), 'len', len(p['raw']))
    for c in C:
        if c['SOURCEDESIGNATOR'] in ('U10', 'C168', 'C161', 'C148', 'C164', 'X1'):
            print('  comp', {k: c.get(k) for k in ('SOURCEDESIGNATOR', 'X', 'Y', 'ROTATION', 'LAYER', 'NAMEON', 'COMMENTON', 'PATTERN', 'COMMENT', 'LOCKED')})
    T = pcb.tracks(d, C, N)
    for t in T:
        if t['owner'] in ('U10', 'C168', 'C161'):
            print('  fp track', t['owner'], t['layer'], round(t['x1'], 4), round(t['y1'], 4), round(t['x2'], 4), round(t['y2'], 4), round(t['w'], 4))
    for a in A:
        if a['owner'] in ('U10', 'C168', 'C161'):
            print('  fp arc', a)
    for t in pcb.texts(d, C):
        if t['owner'] in ('U10', 'C168', 'C161'):
            print('  fp text', t['owner'], t['layer'], t['text'], round(t['x'], 3), round(t['y'], 3), 'shown', t['shown'])
    for f in F:
        if f['owner'] in ('U10', 'C168', 'C161'):
            print('  fp fill', f)
    for r in R:
        if r['owner'] in ('U10', 'C168', 'C161'):
            print('  fp region', r['layer'], r['props'].get('KIND'), len(r['pts']))
