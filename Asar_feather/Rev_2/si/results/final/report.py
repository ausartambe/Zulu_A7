"""Tables for summary.md from results_all.json (placed_sim.py output) + ../results_all.json (R = 0 baseline, same copper).
Writes tables.md and per_net.csv."""
import json, os, csv
HERE = os.path.dirname(os.path.abspath(__file__))
R = [r for r in json.load(open(os.path.join(HERE, 'results_all.json'))) if 'error' not in r]
B = {(r['net'], r['scenario'], r['corner'], r['pkg']): r for r in json.load(open(os.path.join(HERE, '..', 'results_all.json')))
     if r['stack'] == 'fab' and 'error' not in r}
NETS = ['D%d' % i for i in range(16)]
PK = ['bga_L1.0', 'bga_L1.5', 'bga_L3.0']
P = {(r['net'], r['scenario'], r['corner'], r['pkg'], r['rpkg']): r for r in R if r['mode'] == 'placed'}
BASE = {(r['net'], r['corner']): r for r in R if r['mode'] == 'base'}


def pct(x):
    if x > 1e6:
        return 'beyond'
    return '%.0f %%' % (100 * x) if x >= 0.1 else '%.1f %%' % (100 * x)


def f(x):
    return '%.2f' % x if x is not None else '-'


def delay(r):
    ds = []
    for k, v in r['die_cross'].items():
        d = r['drv_cross'][k]
        if v['last'] is not None and d['first'] is not None:
            ds.append((v['last'] - d['first']) * 1000)
    return sum(ds) / len(ds) if ds else None


out = []
w = out.append
w('### Read, nominal FBGA 1.5 nH, 0201 package model (typ / max)')
w('')
w('| Net | R | U3-U1 balls | feed / line mm | ball Vmin / Vmax (max) | ball budget typ / max | die Vmin / Vmax (max) | '
  'die budget typ / max | ringback die (ball) max V | die 10-90 typ / max ns | R = 0 ball budget max | verdict |')
w('|---|---|---|---|---|---|---|---|---|---|---|---|')
for n in NETS:
    t, m = P[(n, 'read', 'typ', 'bga_L1.5', 'parts')], P[(n, 'read', 'max', 'bga_L1.5', 'parts')]
    b0 = B[(n, 'read', 'max', 'bga_L1.5')]
    fl = '%.2f / %.2f' % (m['feed_mm'], m['line_mm']) if 'feed_mm' in m else '- / %.2f' % m['len_mm']
    ok = all(P[(n, 'read', c, k, 'parts')]['pass'] for c in ('typ', 'max') for k in PK)
    w('| %s | %s | %s-%s | %s | %.2f / %.2f | %s / %s | %.2f / %.2f | %s / %s | %.2f (%.2f) | %s / %s | %s | %s |' % (
        n, m.get('ref', 'none'), m['u3_ball'], m['u1_ball'], fl, m['ball_vmin'], m['ball_vmax'], pct(t['ball_budget']),
        pct(m['ball_budget']), m['die_vmin'], m['die_vmax'], pct(t['die_budget']), pct(m['die_budget']), m['die_ringback'],
        m['ball_ringback'], f(t['die_t10_90_ns']), f(m['die_t10_90_ns']), pct(b0['ball_budget']),
        '**PASS**' if ok else '**FAIL**'))
w('')
w('Verdict: PASS = ball and die DS181 Table 4 usage <= 100 % and no die ringback into 0.8-2.0 V, at typ and max, '
  'for all three U3 packages (1.0 / 1.5 / 3.0 nH).')
w('')
w('### Read, worst DS181 usage at the U1 ball over typ + max, per U3 package (die in brackets)')
w('')
w('| Net | R | 1.0 nH | 1.5 nH | 3.0 nH | worst ball Vmin | worst die Vmin |')
w('|---|---|---|---|---|---|---|')
for n in NETS:
    cells, vm, vd = [], 9, 9
    for k in PK:
        rs = [P[(n, 'read', c, k, 'parts')] for c in ('typ', 'max')]
        bb, dd = max(r['ball_budget'] for r in rs), max(r['die_budget'] for r in rs)
        vm = min(vm, min(r['ball_vmin'] for r in rs))
        vd = min(vd, min(r['die_vmin'] for r in rs))
        s = '%s (%s)' % (pct(bb), pct(dd))
        cells.append('**%s**' % s if bb > 1 or dd > 1 else s)
    w('| %s | %s | %s | %.2f | %.2f |' % (n, P[(n, 'read', 'max', 'bga_L1.5', 'parts')].get('ref', 'none'),
                                       ' | '.join(cells), vm, vd))
fails = {k: [n for n in NETS if any(P[(n, 'read', c, k, 'parts')]['ball_budget'] > 1 or
                                    P[(n, 'read', c, k, 'parts')]['die_budget'] > 1 for c in ('typ', 'max'))] for k in PK}
w('| **fails** | | %s | | |' % ' | '.join('%d/16' % len(fails[k]) for k in PK))
w('')
w('### Write (U1 drives DRIVE 8 SLOW, U3 receives), limit 4.6 V / -1.0 V at U3 ball and die')
w('')
w('| Net | R | ball Vmin / Vmax typ | ball Vmin / Vmax max | die Vmin / Vmax max | worst of 3 pkgs Vmin / Vmax | '
  'ringback die max V | die 10-90 typ / max ns | verdict |')
w('|---|---|---|---|---|---|---|---|---|')
for n in NETS:
    t, m = P[(n, 'write', 'typ', 'bga_L1.5', 'parts')], P[(n, 'write', 'max', 'bga_L1.5', 'parts')]
    rs = [P[(n, 'write', c, k, 'parts')] for c in ('typ', 'max') for k in PK]
    vmn = min(min(r['ball_vmin'], r['die_vmin']) for r in rs)
    vmx = max(max(r['ball_vmax'], r['die_vmax']) for r in rs)
    ok = all(r['pass'] for r in rs)
    w('| %s | %s | %.2f / %.2f | %.2f / %.2f | %.2f / %.2f | %.2f / %.2f | %.2f | %s / %s | %s |' % (
        n, m.get('ref', 'none'), t['ball_vmin'], t['ball_vmax'], m['ball_vmin'], m['ball_vmax'], m['die_vmin'],
        m['die_vmax'], vmn, vmx, max(r['die_ringback'] for r in rs), f(t['die_t10_90_ns']), f(m['die_t10_90_ns']),
        'PASS' if ok else 'FAIL'))
w('')
w('### 0201 package model check (placed bits, 1.5 nH, max corner): ideal R vs ESL 0.5 nH / 0.05 pF / 2 x 0.08 pF')
w('')
w('| Net | read ball Vmin ideal / parts | read ball usage ideal / parts | write U3 ball Vmin ideal / parts |')
w('|---|---|---|---|')
for n in NETS:
    if (n, 'read', 'max', 'bga_L1.5', 'ideal') not in P:
        continue
    a, b = P[(n, 'read', 'max', 'bga_L1.5', 'ideal')], P[(n, 'read', 'max', 'bga_L1.5', 'parts')]
    c, d = P[(n, 'write', 'max', 'bga_L1.5', 'ideal')], P[(n, 'write', 'max', 'bga_L1.5', 'parts')]
    w('| %s | %.3f / %.3f | %s / %s | %.3f / %.3f |' % (n, a['ball_vmin'], b['ball_vmin'], pct(a['ball_budget']),
                                                        pct(b['ball_budget']), c['ball_vmin'], d['ball_vmin']))
w('')
w('### Delay, 1.4 V at driver die to last 1.4 V crossing at receiver die, mean of 3 edges, 1.5 nH (ps)')
w('')
w('| Net | R | read typ | read max | write typ | write max | read typ, base copper R = 0 |')
w('|---|---|---|---|---|---|---|')
DL = {}
for n in NETS:
    vals = [delay(P[(n, s, c, 'bga_L1.5', 'parts')]) for s in ('read', 'write') for c in ('typ', 'max')]
    DL[n] = vals
    w('| %s | %s | %s | %.0f |' % (n, P[(n, 'read', 'max', 'bga_L1.5', 'parts')].get('ref', 'none'),
                                  ' | '.join('%.0f' % v for v in vals), delay(BASE[(n, 'typ')])))
for lane, bits in (('low byte D0-D7', NETS[:8]), ('high byte D8-D15', NETS[8:])):
    for i, lab in enumerate(('read typ', 'read max', 'write typ', 'write max')):
        v = [DL[n][i] for n in bits]
        w('- %s, %s: spread %.0f ps (%.0f-%.0f)' % (lane, lab, max(v) - min(v), min(v), max(v)))
open(os.path.join(HERE, 'tables.md'), 'w', newline='\n').write('\n'.join(out) + '\n')

with open(os.path.join(HERE, 'per_net.csv'), 'w', newline='') as fh:
    cw = csv.writer(fh)
    cols = ['net', 'scenario', 'corner', 'pkg', 'rpkg', 'ref', 'r_ohm', 'u3_ball', 'u1_ball', 'feed_mm', 'line_mm', 'len_mm',
            'vias', 'ball_vmin', 'ball_vmax', 'die_vmin', 'die_vmax', 'ball_budget', 'die_budget', 'die_ringback',
            'ball_ringback', 'die_t10_90_ns', 'ball_t10_90_ns', 'write_pass', 'pass']
    cw.writerow(cols)
    for r in R:
        if r['mode'] == 'placed':
            cw.writerow([r.get(c, '') for c in cols])
print('\n'.join(out))
