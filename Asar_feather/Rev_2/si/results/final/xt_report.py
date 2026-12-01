"""xt_report.py -- tables from coupled_results.json (coupled_sim.py). Per victim / aggressor / direction: the worst
noise over typ + max corners and quiet-low + quiet-high states, at every victim end (die and pin), labelled NEXT
(victim end on the aggressor driver's side) or FEXT. Margin vs LVCMOS33: quiet-low VIL 0.8 V - (V0 + noise up),
quiet-high (V0 - noise down) - VIH 2.0 V. Criterion: noise at a receiving die <= 330 mV (10 % of 3.3 V) and both
margins > 0. Writes xt_table.md."""
import json, os, re, collections
HERE = os.path.dirname(os.path.abspath(__file__))
R = [r for r in json.load(open(os.path.join(HERE, 'coupled_results.json'))) if 'error' not in r]
E = [r for r in json.load(open(os.path.join(HERE, 'coupled_results.json'))) if 'error' in r]
G = collections.OrderedDict()
for r in R:
    g = re.sub(r'_(typ|max)_(low|high)$', '', r['name'])
    G.setdefault(g, []).append(r)


def side(end):
    return 'U1' if end == 'U1' else ('U3' if end == 'U3' else 'far')


w = ['### Crosstalk, coupled-line model (worst of typ/max corner, quiet-low/quiet-high victim)', '',
     '| Case | model | coupled length on victim (mm @ min gap mm, layer) | victim end | NEXT/FEXT | die noise mV (up / down) | '
     'pin noise mV | worst margin to VIL/VIH mV | verdict |', '|---|---|---|---|---|---|---|---|---|']
rows = []
for g, rs in G.items():
    r0 = rs[0]
    vic, vdrv = r0['victim'][0], r0['victim'][1]
    agg_drv = {side(a[1]) for a in r0['aggressors']}
    vnets = set([vic, 'SDRAM-' + vic])
    cp = []
    for k, v in r0['coupling'].items():
        a, b, lay = k.split('|')
        if (a in vnets) != (b in vnets):
            other = b if a in vnets else a
            cp.append('%s %.2f @ %.3f %s' % (other, v['len'], v['min_gap'], lay.split('-')[0].replace(' Layer', '')))
    ends = sorted({k.split(':')[1] for k in r0['probes'] if k.split(':')[0] == vic})
    for e in ends:
        key = '%s:%s' % (vic, e)
        up = max(r['probes'][key]['die']['pos_mV'] for r in rs)
        dn = max(r['probes'][key]['die']['neg_mV'] for r in rs)
        pup = max(r['probes'][key]['pin']['pos_mV'] for r in rs)
        pdn = max(r['probes'][key]['pin']['neg_mV'] for r in rs)
        marg = []
        for r in rs:
            d = r['probes'][key]['die']
            if r['victim'][2] == 'low':
                marg.append(800 - (1e3 * d['v0'] + d['pos_mV']))
            else:
                marg.append(1e3 * d['v0'] - d['neg_mV'] - 2000)
        recv = e != vdrv
        ok = (not recv) or (max(up, dn) <= 330 and min(marg) > 0)
        lab = 'NEXT' if side(e) in agg_drv else 'FEXT'
        extra = ''
        if 'resid5_mV' in rs[0]['probes'][key]['die']:
            extra = ', +5 ns %.1f' % max(r['probes'][key]['die']['resid5_mV'] for r in rs)
        w.append('| %s | %s | %s | %s%s | %s | %.0f / %.0f%s | %.0f / %.0f | %.0f | %s |' % (
            g.replace('_' + r0['model'], ''), r0['model'], '; '.join(cp) or '-', e, ' (driver, quiet)' if not recv else '',
            lab, up, dn, extra, pup, pdn, min(marg), ('PASS' if ok else 'FAIL') if recv else '-'))
        rows.append(dict(case=g, model=r0['model'], end=e, recv=recv, kind=lab, up=up, dn=dn, margin=min(marg), ok=ok))
w.append('')
w.append('%d cases, %d errors' % (len(R), len(E)))
open(os.path.join(HERE, 'xt_table.md'), 'w', newline='\n').write('\n'.join(w) + '\n')
json.dump(rows, open(os.path.join(HERE, 'xt_summary.json'), 'w'), indent=1)
print('\n'.join(w))
