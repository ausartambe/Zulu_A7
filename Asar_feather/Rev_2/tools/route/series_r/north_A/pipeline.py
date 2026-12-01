"""The whole north-half route, reproducible:  python pipeline.py <dir with place.json> [--from STEP] [--collateral N1,N2]

 1 build      build.py: parts, definite rips, seeds, fixed via columns            -> model_route.json
 2 stubs      router: SDRAM-D0..7 (U3 ball -> R pad 1), inner layers x6 cost      -> p1.json
 3 dn         router: Dn (pad 2 -> kept U1-side copper), Top x3 cost               -> p2.json, prune -> m3p.json
 4 dn_late    late fixed via columns (place.json 'vias_late') + router on their nets -> p2b.json, prune -> m5p.json
 5 restore    restore.py: put back every seeded collateral piece that still fits    -> m6.json
 6 collateral router on the collateral nets (rip among themselves)                 -> p3.json, prune -> final.json
Router: run_router.py (no through vias), --clear 0.077, --slack 0 (route_check re-checks every primitive exactly)."""
import json
import os
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
PY = sys.executable
DN = ['D%d' % i for i in range(8)]
SD = ['SDRAM-D%d' % i for i in range(8)]


def sh(args, log=None):
    print('$', ' '.join(args), flush=True)
    p = subprocess.run([PY] + args, capture_output=True, text=True)
    out = p.stdout + p.stderr
    if log:
        open(log, 'w').write(out)
    print('\n'.join(out.strip().splitlines()[-6:]), flush=True)
    if p.returncode not in (0,):
        raise SystemExit('step failed: %s' % args)
    return out


def main():
    D = os.path.abspath(sys.argv[1])
    a = sys.argv[2:]
    start = int(a[a.index('--from') + 1]) if '--from' in a else 1
    P = json.load(open(os.path.join(D, 'place.json')))
    coll = a[a.index('--collateral') + 1].split(',') if '--collateral' in a else P.get('collateral') or \
        ['NODE_P0', 'ANALOG-IO0', 'FPGA-TCK', 'SD-CMD', 'BS1', 'WE#', 'A3', 'FLASH-D01']
    f = lambda n: os.path.join(D, n)  # noqa: E731
    h = lambda n: os.path.join(HERE, n)  # noqa: E731
    R = [h('run_router.py'), '--clear', '0.077', '--slack', str(P.get('slack', 0))]
    late_nets = sorted({v[0] for v in P.get('vias_late', [])})
    early = [n for n in DN if n not in late_nets]
    if start <= 1:
        sh([h('build.py'), f('place.json')])
    if start <= 2:
        sh(R + ['--model', f('model_route.json'), '--nets', ','.join(SD), '--rip', '1', '--layers',
                h('layers_stub.json'), '--out', f('p1.json')], f('p1.log'))
        sh([h('merge.py'), f('model_route.json'), f('m2.json'), f('p1.json')])
    if start <= 3:
        sh(R + ['--model', f('m2.json'), '--nets', ','.join(sorted(early, reverse=True)), '--rip', '0', '--layers',
                h('layers_dn.json'), '--out', f('p2.json')], f('p2.log'))
        sh([h('merge.py'), f('m2.json'), f('m3.json'), f('p2.json')])
        sh([h('prune.py'), f('m3.json'), f('m3p.json'), f('prune3.json')] + DN)
    if start <= 4:
        K = {'col4': [('Top Layer', 'L2-GND', 0.30, 0.15), ('L2-GND', 'L3-SIG', 0.30, 0.15), ('L3-SIG', 'L4-SIG', 0.27, 0.15)],
             'stack_top': [('Top Layer', 'L2-GND', 0.30, 0.15), ('L2-GND', 'L3-SIG', 0.30, 0.15)]}
        F = {'tracks': [], 'vias': [{'net': n, 'x': x, 'y': y, 'size': s, 'hole': hh, 'from': fr, 'to': to}
                                    for n, x, y, k in P.get('vias_late', []) for fr, to, s, hh in K[k]]}
        json.dump(F, open(f('fixed_late.json'), 'w'), indent=0)
        sh([h('merge.py'), f('m3p.json'), f('m4.json'), f('fixed_late.json')])
        if late_nets:
            sh(R + ['--model', f('m4.json'), '--nets', ','.join(late_nets), '--rip', '0', '--out', f('p2b.json')], f('p2b.log'))
        else:
            json.dump({'tracks': [], 'vias': []}, open(f('p2b.json'), 'w'))
        sh([h('merge.py'), f('m4.json'), f('m5.json'), f('p2b.json')])
        sh([h('prune.py'), f('m5.json'), f('m5p.json'), f('prune5.json')] + DN)
    if start <= 5:
        sh([h('restore.py'), f('m5p.json'), f('seed.json'), f('m6.json'), f('restored.json')])
    if start <= 6 and P.get('seed_mode'):            # restored pieces go in as rippable router seeds, not fixed copper
        sh(R + ['--model', f('m5p.json'), '--seed', f('restored.json'), '--nets', ','.join(coll), '--order', 'short',
                '--rip', str(P.get('rip', 3)), '--pops', str(P.get('pops', 150000)), '--out', f('p3.json'),
                '--checkpoint', f('p3.ckpt.json')], f('p3.log'))
        sh([h('merge.py'), f('m5p.json'), f('m7.json'), f('p3.json')])
        sh([h('prune.py'), f('m7.json'), f('final.json'), f('prune7.json')] + coll + DN + SD)
    elif start <= 6:
        sh(R + ['--model', f('m6.json'), '--nets', ','.join(coll), '--order', 'short', '--rip', '2', '--out', f('p3.json'),
                '--checkpoint', f('p3.ckpt.json')], f('p3.log'))
        sh([h('merge.py'), f('m6.json'), f('m7.json'), f('p3.json')])
        sh([h('prune.py'), f('m7.json'), f('final.json'), f('prune7.json')] + coll + DN + SD)


if __name__ == '__main__':
    main()
