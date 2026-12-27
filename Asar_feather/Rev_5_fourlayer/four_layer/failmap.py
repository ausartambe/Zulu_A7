"""Where the open connections are after each routing pass.

For each finished pass: start model (runs/start_<stack>.json) + the router's plan (runs/plan_<run>.json) ->
islands (Rev_4/tools/route_conn.py) -> one line per open connection, drawn between the nearest pads of two islands.
Counts the opens by board region and writes runs/failmap.png and runs/failmap.json.

    python -B failmap.py
"""
import json
import os
import sys
from collections import Counter

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, '..', '..', 'Rev_4', 'tools'))
import route_conn as C  # noqa: E402

S6 = ['Top Layer', 'L2-GND', 'L3-SIG', 'L4-SIG', 'L5-VCC3V3', 'Bottom Layer']
STACK = {'CTRL6': S6,
         'A4': ['Top Layer', 'L2-GND', 'L3-PWR', 'Bottom Layer'],
         'C4': ['Top Layer', 'L2-GND', 'L3-SIG', 'Bottom Layer'],
         'B4': ['Top Layer', 'L2-SIG', 'L3-GND', 'Bottom Layer']}
RUNS = ['CTRL6', 'CTRL6_3mil_norip', 'C4_3mil_norip', 'B4_3mil_norip', 'A4_3mil_norip',
        'CTRL6_3mil', 'C4', 'C4_3mil', 'A4', 'A4_3mil',
        # re-placement trial (replace.py): runs/start_<stack>_R_<variant>.json, plan_<stack>_R_<variant>_3mil_norip.json
        'A4_R_UB_3mil_norip', 'A4_R_MV_3mil_norip', 'A4_R_UB_r90_3mil_norip', 'A4_R_UB_r270_3mil_norip',
        'CTRL6_R_UB_3mil_norip', 'CTRL6_R_MV_3mil_norip']

# board regions by x (mm), from the part extents in the model
REGIONS = [('power block + U2 (x<19.9)', 0, 19.9), ('U1 (x 19.9-28.9)', 19.9, 28.9),
           ('U1-U3 spine (x 28.9-31.8)', 28.9, 31.8), ('U3 (x 31.8-38.2)', 31.8, 38.2),
           ('east: U4, X5 (x>38.2)', 38.2, 99)]


def merged(run):
    stack_name = run.split('_')[0]
    S = STACK[stack_name]
    own = os.path.join(HERE, 'runs', 'start_%s.json' % run.replace('_3mil_norip', '').replace('_3mil', ''))
    M = json.load(open(own if os.path.exists(own) and run.startswith(('A4_', 'CTRL6_')) and 'R_' in run else
                       os.path.join(HERE, 'runs', 'start_%s.json' % stack_name)))
    P = json.load(open(os.path.join(HERE, 'runs', 'plan_%s.json' % run)))
    for v in P['vias']:
        a, b = sorted((S.index(v['from']), S.index(v['to'])))
        M['vias'].append(dict(v, span=S[a:b + 1]))
    M['tracks'] += P['tracks']
    return M


def opens(M):
    pads = M['pads']
    out = []
    for net, groups in C.islands(M).items():
        if len(groups) < 2:
            continue
        pts = [[(pads[i]['x'], pads[i]['y']) for i in g['pads']] for g in groups if g['pads']]
        # Prim over islands: join each island to the tree by its nearest pad pair
        tree, rest = [pts[0]], pts[1:]
        while rest:
            best = None
            for j, g in enumerate(rest):
                for t in tree:
                    for a in g:
                        for b in t:
                            d = (a[0] - b[0]) ** 2 + (a[1] - b[1]) ** 2
                            if best is None or d < best[0]:
                                best = (d, j, a, b)
            _, j, a, b = best
            out.append((net, a, b))
            tree.append(rest.pop(j))
    return out


def region(x):
    for name, lo, hi in REGIONS:
        if lo <= x < hi:
            return name
    return '?'


def main():
    res = {}
    for run in RUNS:
        if not os.path.exists(os.path.join(HERE, 'runs', 'plan_%s.json' % run)):
            continue
        o = opens(merged(run))
        res[run] = {'opens': len(o), 'by_region': Counter(region((a[0] + b[0]) / 2) for _, a, b in o),
                    'lines': o}
        print('%-18s opens %3d  ' % (run, len(o)) +
              '  '.join('%s %d' % (k.split(' (')[0], v) for k, v in sorted(res[run]['by_region'].items())))
    json.dump({k: {'opens': v['opens'], 'by_region': v['by_region'],
                   'lines': [[n, a, b] for n, a, b in v['lines']]} for k, v in res.items()},
              open(os.path.join(HERE, 'runs', 'failmap.json'), 'w'), indent=1)

    import matplotlib
    matplotlib.use('Agg')
    import matplotlib.pyplot as plt
    M = json.load(open(os.path.join(HERE, 'runs', 'start_CTRL6.json')))
    show = [r for r in ['CTRL6_3mil_norip', 'C4_3mil_norip', 'B4_3mil_norip', 'A4_3mil_norip'] if r in res]
    fig, axs = plt.subplots(len(show), 1, figsize=(10, 4.2 * len(show)))
    axs = axs if len(show) > 1 else [axs]
    for ax, run in zip(axs, show):
        ax.add_patch(plt.Rectangle((0, 0), 50.8, 22.86, fill=False, lw=1.2, color='k'))
        for p in M['pads']:
            ax.add_patch(plt.Rectangle((p['x'] - p['w'] / 2, p['y'] - p['h'] / 2), p['w'], p['h'],
                                       lw=0, color='0.75'))
        for _, a, b in res[run]['lines']:
            ax.plot([a[0], b[0]], [a[1], b[1]], color='#c0392b', lw=0.9)
        for name, lo, hi in REGIONS[1:]:
            ax.axvline(lo, color='0.5', lw=0.6, ls=':')
        ax.set_xlim(-0.5, 51.3)
        ax.set_ylim(-0.5, 23.4)
        ax.set_aspect('equal')
        ax.set_title('%s: %d open connections of 568 after one pass at 3 mil (no rip-up)' % (run.split('_')[0],
                                                                                         res[run]['opens']))
        ax.set_xlabel('x (mm)')
    fig.tight_layout()
    fig.savefig(os.path.join(HERE, 'runs', 'failmap.png'), dpi=130)


if __name__ == '__main__':
    main()
