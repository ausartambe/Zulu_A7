"""Exact checks of the routing base (TARGET's rev2 judge with SDRAM-D0..15 in the SDRAM rule set):
full-board DRC of base_cur, base_new and after_rip_noko (NEW = not in base_cur), through vias in SMD pads.
    python tools/route/x3_3m/prep/scripts/check_base.py   -> prep/check_base.json"""
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
PREP = os.path.dirname(HERE)
TOOLS = os.path.dirname(os.path.dirname(os.path.dirname(PREP)))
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
    rep = {}
    V0 = None
    for n in ('base_cur.json', 'base_new.json', 'after_rip_noko.json'):
        M = load(n)
        v = J.drc(M)
        if V0 is None:
            V0 = v
        new = sorted(s for k, s in v.items() if k not in V0)
        rep[n] = {'drc_total': len(v), 'drc_new_vs_base_cur': len(new), 'new': new,
                  'through_vias_in_smd_pads': thru_in_smd(M)}
        print(n, 'drc', len(v), 'new', len(new), 'thru-in-smd', len(rep[n]['through_vias_in_smd_pads']))
    json.dump(rep, open(os.path.join(PREP, 'check_base.json'), 'w'), indent=1)


if __name__ == '__main__':
    main()
