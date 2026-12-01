"""Tables for docs/sdram_si.md from ../results/results_<set>.json (asar_sim.py). Prints Markdown."""
import json, os, sys
HERE = os.path.dirname(os.path.abspath(__file__))
RES = os.path.join(os.path.dirname(HERE), 'results')


def load(*names):
    out = []
    for n in names:
        p = os.path.join(RES, 'results_%s.json' % n)
        if os.path.exists(p):
            out += json.load(open(p))
    return out


def pct(x):
    return '%.0f %%' % (100 * x) if x < 10 else '%.0f %%' % (100 * x) if x < 1e8 else 'no table row'


def main():
    which = sys.argv[1] if len(sys.argv) > 1 else 'all'
    R = [r for r in load(which) if 'error' not in r]
    E = [r for r in load(which) if 'error' in r]
    print('cases %d, errors %d' % (len(R), len(E)))
    for e in E:
        print('ERROR', e['net'], e['scenario'], e['corner'], e['pkg'], e['error'][:200])
    idx = {(r['net'], r['scenario'], r['corner'], r['stack'], r['pkg']): r for r in R}
    nets = ['D%d' % i for i in range(16)]

    print('\n### Read, per net, nominal FBGA package (1.5 nH / 0.6 pF), PCBWay stack\n')
    print('| Net | U3 ball | U1 ball | Route mm | Vias | typ ball Vmin / Vmax | typ ball budget | max ball Vmin / Vmax | max ball budget | max die budget | verdict |')
    print('|---|---|---|---:|---:|---|---:|---|---:|---:|---|')
    for n in nets:
        t, m = idx.get((n, 'read', 'typ', 'fab', 'bga_L1.5')), idx.get((n, 'read', 'max', 'fab', 'bga_L1.5'))
        if not t or not m:
            continue
        worst = max(t['ball_budget'], m['ball_budget'])
        v = 'PASS' if worst <= 1 else 'FAIL'
        print('| %s | %s | %s | %.1f | %d | %+.2f / %.2f | %s | %+.2f / %.2f | %s | %s | %s |' % (
            n, t['u3_ball'], t['u1_ball'], t['len_mm'], t['vias'], t['ball_vmin'], t['ball_vmax'], pct(t['ball_budget']),
            m['ball_vmin'], m['ball_vmax'], pct(m['ball_budget']), pct(m['die_budget']), v))

    print('\n### Read, package sweep: worst DS181 budget at the U1 ball over typ+max (die in brackets)\n')
    keys = ['bga_L1.0', 'bga_L1.5', 'bga_L2.0', 'bga_L3.0', 'bga_C0.4', 'bga_C1.0', 'tsop']
    print('| Net | ' + ' | '.join(keys) + ' |')
    print('|---|' + '---:|' * len(keys))
    fails = {k: [] for k in keys}
    for n in nets:
        cells = []
        for k in keys:
            g = [idx.get((n, 'read', c, 'fab', k)) for c in ('typ', 'max')]
            g = [x for x in g if x]
            if not g:
                cells.append('-')
                continue
            b, d = max(x['ball_budget'] for x in g), max(x['die_budget'] for x in g)
            if b > 1:
                fails[k].append(n)
            cells.append('%s%s (%s)' % ('**' if b > 1 else '', pct(b) + ('**' if b > 1 else ''), pct(d)))
        print('| %s | %s |' % (n, ' | '.join(cells)))
    print()
    for k in keys:
        print('- %s: ball fails %d/16 %s' % (k, len(fails[k]), ', '.join(fails[k])))

    g = [r for r in R if r['scenario'] == 'read' and r['stack'] == 'pcbdoc']
    if g:
        print('\n### Read, PcbDoc-stack constants (inner Z0 ~49 ohm), nominal package\n')
        bad = sorted({r['net'] for r in g if r['ball_budget'] > 1}, key=lambda s: int(s[1:]))
        print('worst ball budget %s (%s), worst die %s; ball fails: %s' % (
            pct(max(r['ball_budget'] for r in g)), max(g, key=lambda r: r['ball_budget'])['net'],
            pct(max(r['die_budget'] for r in g)), ', '.join(bad) or 'none'))

    W = [r for r in R if r['scenario'] == 'write']
    if W:
        print('\n### Write (U1 DRIVE 8 SLOW -> U3), limit 4.6 V / -1.0 V\n')
        for k in ('bga_L1.0', 'bga_L1.5', 'tsop'):
            for c in ('typ', 'max'):
                g = [r for r in W if r['pkg'] == k and r['corner'] == c]
                if not g:
                    continue
                print('- %s %s: Vmax %.2f V (%s), Vmin %+.2f V (%s), %s' % (
                    k, c, max(max(r['die_vmax'], r['ball_vmax']) for r in g), max(g, key=lambda r: max(r['die_vmax'], r['ball_vmax']))['net'],
                    min(min(r['die_vmin'], r['ball_vmin']) for r in g), min(g, key=lambda r: min(r['die_vmin'], r['ball_vmin']))['net'],
                    'PASS' if all(r['write_pass'] for r in g) else 'FAIL'))
    other = [r for r in R if r['scenario'] == 'read' and r['pkg'].startswith('rser')]
    if other:
        print('\n### Read with a series R at the U3 ball\n')
        for k in sorted({r['pkg'] for r in other}):
            g = [r for r in other if r['pkg'] == k]
            print('- %s: worst ball %s (%s), worst die %s, ball Vmin %.2f' % (
                k, pct(max(r['ball_budget'] for r in g)), max(g, key=lambda r: r['ball_budget'])['net'],
                pct(max(r['die_budget'] for r in g)), min(r['ball_vmin'] for r in g)))


if __name__ == '__main__':
    main()
