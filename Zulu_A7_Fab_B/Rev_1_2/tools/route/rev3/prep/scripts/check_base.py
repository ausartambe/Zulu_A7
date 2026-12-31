"""Exact checks of the Rev 3 routing base with the rev2 judge (tools/route/rev2/judge/judge.py, SDRAM-D0..15 in the
SDRAM rule set): full-board DRC of base_cur, base_new, after_rip_noko and after_rip_noko + the predicted USB pair
(NEW = not in base_cur), through vias in SMD pads, and usb_metrics of the pair now and predicted.

    python -B tools/route/rev3/prep/scripts/check_base.py        -> prep/check_base.json

Judge model limits (as the x3 / rev2 gates): drilled pads are circles of the model drill (X1 MS slots = 1.30 mm circles),
same-net via-to-drilled-pad holes are skipped, edge = router EDGE 0.40 for tracks / vias only (pads are not edge-checked).
"""
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
PREP = os.path.dirname(HERE)
TOOLS = os.path.abspath(os.path.join(PREP, '..', '..', '..'))
sys.path.insert(0, TOOLS)
sys.path.insert(0, os.path.join(TOOLS, 'route', 'rev2', 'judge'))
import router as R  # noqa: E402
import judge as J  # noqa: E402

R.SDRAM |= {'SDRAM-D%d' % i for i in range(16)}


def load(n):
    M = json.load(open(os.path.join(PREP, n)))
    for v in M['vias']:
        v['span'] = J.span(v)
    return M


def thru_in_smd(M):
    smd = [p for p in M['pads'] if not p['drill'] and p['layers']]
    out = []
    for v in M['vias']:
        if v['span'][0] == 'Top Layer' and v['span'][-1] == 'Bottom Layer':
            h = J.via_pad_hits(v, smd)
            if h:
                out.append('%s: %s' % (J.desc('v', v), h))
    return out


def main():
    KO = json.load(open(os.path.join(PREP, 'keepouts.json')))
    models = {}
    for n in ('base_cur.json', 'base_new.json', 'after_rip_noko.json'):
        models[n] = load(n)
    wp = dict(models['after_rip_noko.json'])
    wp['tracks'] = list(wp['tracks']) + [dict(t) for t in KO['usb_pair_predicted']]
    models['after_rip_noko + predicted USB pair'] = wp
    rep = {'_note': __doc__.split('\n\n')[0]}
    V0 = None
    for n, M in models.items():
        v = J.drc(M)
        if V0 is None:
            V0 = v
        new = sorted(s for k, s in v.items() if k not in V0)
        rep[n] = {'drc_total': len(v), 'drc_new_vs_base_cur': len(new), 'new': new,
                  'through_vias_in_smd_pads': thru_in_smd(M)}
        if n == 'base_cur.json':
            rep[n]['all'] = sorted(v.values())
        print('%-40s drc %3d  new %3d  thru-in-smd %d' % (n, len(v), len(new), len(rep[n]['through_vias_in_smd_pads'])))
        for s in new[:40]:
            print('     NEW', s)
    for n in ('base_cur.json', 'after_rip_noko + predicted USB pair'):
        u = J.usb_metrics(models[n])
        u.pop('geom', None)
        rep[n]['usb_metrics'] = u
        print('%-40s usb %s' % (n, u))
    json.dump(rep, open(os.path.join(PREP, 'check_base.json'), 'w', newline='\n'), indent=1)


if __name__ == '__main__':
    main()
