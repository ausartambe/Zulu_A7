"""place_ne.py -- placement step of the Fab B Rev 5 STEMMA QT NORTH-EAST study.  Needs NE_SCRATCH.  Read-only on the project; writes only <out_dir>.

    python -B place_ne.py <spec.json> <out_dir>

spec.json (every key optional; {} = the unmodified board):
  "j1_d": -2.54                   J1 moves this far in y (mm); NEGATIVE = SOUTH.  Pads, pin-1 dot, outline and body ride along.
  "x5": "NE_E_0.40" | {"x":65.8,"y":21.6,"rot":90}     new STEMMA QT connector, Top.  rot 90 mouth EAST (pin 1 = south end),
                                  rot 180 mouth NORTH (pin 1 = east end).  Named sites: r5lib.SITES.
  "x5_nets": {"3":"I2C-SDA","4":"I2C-SCL"}    default pins 1 GND, 2 VCC3V3, 3 I2C-SDA, 4 I2C-SCL, MP1/MP2 GND; for the
                                  Pmod-tap alternative give {"3":"PMOD-4","4":"PMOD-3"} (pull-up nets to match)
  "parts": {"R26": {"x":..,"y":..,"rot":180}, "R93": .., "R94": ..}   existing parts to re-place (origins; same side; rot multiple of 90)
  "new_parts": [{"ref":"R137","pattern":"R0201","x":..,"y":..,"rot":0,"layer":"BOTTOM",
                 "nets":{"1":"I2C-SDA","2":"VCC3V3"}}, ...]    cloned from a part with the same footprint on this board
                                  (R0201, R0402, C0201, C0402 ...).  Free designators: R137, R138; C159 and up (checked).
  "drop_nets": ["FT-PWREN#", "UART_FT_DTR#"]          only these two; U2-60 / U2-43 become no-net
  "pin_map": {"P19":"I2C-SDA", "M19":"I2C-SCL", "M18":"LED2"}        new net of a U1 ball ("" = unused)
  "silk_moves": [{"text":"GND","from":[60.09,2.411],"to":[x,y]}]     free overlay texts
Writes into <out_dir>:
  base_moved.json   base.json with the moved / new pads and new pad nets; tracks and vias UNTOUCHED (the plan rips them)
  model.json        ROUTER input: base_moved minus all copper that the spec makes illegal (listed in rip_min.json): copper of
                    dropped nets, copper that now touches a pad of another net or sits closer than the rule to a moved / new
                    pad, then nothing else.  Dead stubs are NOT pruned here.
  rip_min.json      {"remove": [...], "remove_vias": [...]} = base_moved - model, in plan format
  comps.json        parts for tools/body_check.py (--comps), incl. X5's body entry
  placement.json    spec, placements before / after, pads, pin changes, warnings (the gate rebuilds everything from "spec")
"""
import json
import math
import os
import sys

sys.dont_write_bytecode = True
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, 'harness'))
import r5lib as L  # noqa: E402
import judge as J  # noqa: E402

JL = L.JL
R = J.R


def min_rip(B, pads_changed):
    """tracks / vias of B in conflict with the changed pads: other net and gap < clearance, or a hole too near a TH hole"""
    rt, rv = [], []
    live = {p['net'] for p in B['pads'] if p['net']}
    hit_v = set()
    for t in B['tracks']:
        bad = t['net'] not in live
        for p in pads_changed:
            if bad:
                break
            if p['net'] and p['net'] == t['net'] or t['layer'] not in J.pad_layers(p):
                continue
            bad = J.gap('p', p, 't', t) < max(R.clearance(t['net'], t['layer']), R.clearance(p['net'], t['layer'])) - 1e-4
        if bad:
            rt.append(t)
    for i, v in enumerate(B['vias']):
        bad = v['net'] not in live
        for p in pads_changed:
            if bad:
                break
            same = bool(p['net']) and p['net'] == v['net']
            if not same and set(v['span']) & set(J.pad_layers(p)):
                bad = J.gap('p', p, 'v', v) < R.CLEAR - 1e-4
            if p['drill'] > 0 and not bad:
                bad = math.hypot(p['x'] - v['x'], p['y'] - v['y']) - p['drill'] / 2 - v['hole'] / 2 < 0.24 - 1e-4
            if v['span'] == L.STACK and not p['drill'] and not bad and same:
                bad = J.gap('p', p, 'v', v) < -1e-6 or J.C.pad_point(p, v['x'], v['y']) - v['size'] / 2 < -1e-6
        if bad:
            hit_v.add(i)
    xy = {(B['vias'][i]['net'], round(B['vias'][i]['x'], 3), round(B['vias'][i]['y'], 3)) for i in hit_v}
    for i, v in enumerate(B['vias']):
        if i in hit_v or (v['net'], round(v['x'], 3), round(v['y'], 3)) in xy:     # a stack goes as one
            rv.append(v)
    return rt, rv


def place(spec, out):
    b = L.build(spec)
    B = b['base_moved']
    b0 = {(p['ref'], p['pad']): p for p in L.load_base()['pads']}
    changed = [p for p in B['pads'] if JL.pk(p) != (JL.pk(b0[(p['ref'], p['pad'])]) if (p['ref'], p['pad']) in b0 else None)]
    rt, rv = min_rip(B, changed) if changed else ([], [])
    it, iv = {id(t) for t in rt}, {id(v) for v in rv}
    model = dict(B, tracks=[t for t in B['tracks'] if id(t) not in it], vias=[v for v in B['vias'] if id(v) not in iv])
    os.makedirs(out, exist_ok=True)

    def w(name, o, **k):
        json.dump(o, open(os.path.join(out, name), 'w', newline='\n'), **k)
    w('base_moved.json', B)
    w('model.json', model)
    w('rip_min.json', {'remove': rt, 'remove_vias': rv}, indent=0)
    w('comps.json', b['comps'], indent=0)
    rep = {'spec': spec, 'base_md5': L.BASE_MD5, 'current': b['cur'], 'new': b['new'], 'added': b['added'], 'pin_changes': b['pin_changes'],
           'dropped': b['drop'], 'x5_nets': b['x5_nets'], 'warnings': b['warnings'],
           'changed_pads': {'%s-%s' % (p['ref'], p['pad']): {k: p[k] for k in ('net', 'x', 'y', 'w', 'h', 'layers')} for p in changed}}
    w('placement.json', rep, indent=1)
    return b, rep, rt, rv


def main():
    if len(sys.argv) != 3:
        print(__doc__)
        return 2
    spec = json.load(open(sys.argv[1]))
    b, rep, rt, rv = place(spec, sys.argv[2])
    for r, n in b['new'].items():
        c = b['cur'][r]
        print('%-5s (%.4f, %.4f) r%.0f -> (%.4f, %.4f) r%.0f %s' % (r, c['x'], c['y'], c['rot'], n['x'], n['y'], n['rot'], n['layer']))
    for r, n in b['added'].items():
        print('%-5s NEW %s (%.4f, %.4f) r%.0f %s' % (r, n['pattern'], n['x'], n['y'], n['rot'], n['layer']))
    for c in b['pin_changes']:
        print('pin %s: %s -> %s' % tuple(x or '(none)' for x in c))
    nets = {}
    for o in rt + rv:
        nets[o['net']] = nets.get(o['net'], 0) + 1
    print('minimum rip: %d tracks + %d vias: %s' % (len(rt), len(rv), nets))
    print('wrote %s' % sys.argv[2])
    return 0


if __name__ == '__main__':
    sys.exit(main())
