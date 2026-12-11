"""Planner A: run tools/router.py unchanged with dearer vias (fewer layer hops on the long JTAG branches) and an
optional extra keep-out list, on a router model built from a composed plan result + the place_jtag KO pads.

    python -B tools/route/rev4/jtag/A/route_drv.py <plan_result.json> <out_route.json> <nets> [--via-scale S]
                                                    [--pops N] [--ko ko.json] [--margin M]

ko.json: [{"name", "layer", "box": [x0, y0, x1, y1]}] extra no-net obstacle pads (e.g. U2's body interior on Top, so
no branch runs between U2's pin ring and its exposed pad)."""
import argparse
import json
import os
import sys

sys.dont_write_bytecode = True
HERE = os.path.dirname(os.path.abspath(__file__))
TOOLS = 'C:/Users/tambe/Documents/Electronics/Zulu_A7/Zulu_A7_Fab_B/Rev_4/tools'
sys.path.insert(0, TOOLS)
import router as R  # noqa: E402


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('result')
    ap.add_argument('out')
    ap.add_argument('nets')
    ap.add_argument('--via-scale', type=float, default=3.0)
    ap.add_argument('--pops', type=int, default=2000000)
    ap.add_argument('--ko', default='')
    ap.add_argument('--margin', type=float, default=2.5)
    ap.add_argument('--seed', default='')
    a = ap.parse_args()
    Mr = json.load(open(a.result))
    MK = json.load(open(os.path.join(HERE, 'place', 'model.json')))
    pads = [p for p in Mr['pads'] if p.get('ref') != 'KO'] + [p for p in MK['pads'] if p.get('ref') == 'KO']
    if a.ko:
        for i, k in enumerate(json.load(open(a.ko))):
            x0, y0, x1, y1 = k['box']
            pads.append({'ref': 'KO', 'pad': 'A%d_%s' % (i, k['name']), 'net': '', 'x': (x0 + x1) / 2, 'y': (y0 + y1) / 2,
                         'shape': 'rect', 'w': x1 - x0, 'h': y1 - y0, 'layers': [k['layer']], 'drill': 0.0, 'plated': False})
    model = dict(Mr, pads=pads)
    for v in model['vias']:
        if 'span' not in v:
            v['span'] = R.STACK[R.STACK.index(v['from']):R.STACK.index(v['to']) + 1]
    mp = a.out.replace('.json', '_model.json')
    json.dump(model, open(mp, 'w'))
    for k in list(R.VIA_COST):
        R.VIA_COST[k] = R.VIA_COST[k] * a.via_scale
    print('via costs', R.VIA_COST, flush=True)
    sys.argv = ['router.py', '--model', mp, '--out', a.out, '--nets', a.nets, '--rip', '0', '--pops', str(a.pops),
                '--margin', str(a.margin), '--checkpoint', a.out.replace('.json', '.partial.json')] + \
               (['--seed', a.seed] if a.seed else [])
    R.main()


if __name__ == '__main__':
    main()
