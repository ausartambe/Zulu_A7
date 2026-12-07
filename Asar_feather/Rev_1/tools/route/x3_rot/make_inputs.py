"""Write rip.json, fixed.json and route_cfg.json for route_x3.py (X3 turn, Asar Feather Rev 1). Read-only otherwise.

    python -B make_inputs.py

Every rip item is looked up in model_parts.json and must match exactly one object (net, layer, width, ends to 1e-4;
vias by net, centre, hole and span). The fixed copper is derived from the moved pads in model_parts.json.

RIP (minimal set; why each goes):
  * SD stubs that pointed at the old X3 pads: SD-CMD Bottom stub + its L3-L4/L4-L5/L5-Bottom stack, SD-DAT2 Bottom
    stub (its L4-L5/L5-Bottom stack stays: DAT2 restarts on its Bottom land), the SD-DAT3 L4 tail 13.675..15.075
    and its two lasers, the SD-DAT0 L4-L5/L5-Bottom lasers (its L4 staircase stays);
  * the X3-4 VCC3V3 in-pad laser at the old pad (37.75, 11.025);
  * the three old GND dog-bones at x 39.58 (through via + 0.2 stub): two clash with the new pads A and B, and all
    three stubs would end inside pad A or nowhere;
  * CHAN-CLK Bottom (39.45, 7.3)-(43.075, 3.425): crosses the new G3;
  * FLASH-D00 Bottom (40.15, 7.0)-(45.7, 12.525): crosses Hirose's long no-trace area;
  * ANALOG-IO1 through via (39.575, 12.85): its Bottom land sits in the small no-trace area.
FIXED (added as is):
  * in-pad L4-L5 + L5-Bottom laser stacks (0.30/0.15) on pads 1, 2, 3, 5, 7, 8 at x 48.80 (west end of the pads,
    so the L4 channel east of the column stays open), y = pad centre; pad 3 (SD-CMD) also gets a buried L3-L4
    (0.27/0.15) under its stack, the same 3-high stack the old CMD pad had, so CMD stays on L3 from the cut to its
    pad and crosses the L4 fan-in of the other five without a hop;
  * X3-4 VCC3V3: one L5-Bottom laser in pad at (48.80, pad y): the pin reaches the L5 VCC3V3 pour directly;
  * ANALOG-IO1: Top-L2 + L2-L3 lasers over a buried L3-L4 at the old via point: the Top track and the L4 track
    stay, and nothing of the net is left on the Bottom (no copper in the small no-trace area);
  * GND: the two kept through vias (45.575, 4.8) and (45.75, 16.72) keep their 0.2 mm stubs, which are extended
    on the Bottom into G4 and G1 (0.2 mm)."""
import json
import os

HERE = os.path.dirname(os.path.abspath(__file__))
STACK = ['Top Layer', 'L2-GND', 'L3-SIG', 'L4-SIG', 'L5-VCC3V3', 'Bottom Layer']
B, L3, L4, TOP = 'Bottom Layer', 'L3-SIG', 'L4-SIG', 'Top Layer'
L5, L2 = 'L5-VCC3V3', 'L2-GND'

RIP_T = [
    ('SD-CMD', B, 0.0762, 37.645, 12.62, 37.75, 12.6),
    ('SD-DAT2', B, 0.0762, 37.675, 14.95, 37.75, 14.875),
    ('SD-DAT3', L4, 0.0762, 37.9, 13.675, 37.9, 14.775),
    ('SD-DAT3', L4, 0.0762, 37.9, 14.775, 37.95, 14.825),
    ('SD-DAT3', L4, 0.0762, 37.95, 14.825, 37.95, 15.075),
    ('CHAN-CLK', B, 0.0762, 39.45, 7.3, 43.075, 3.425),
    ('FLASH-D00', B, 0.0762, 40.15, 7.0, 45.7, 12.525),
    ('GND', B, 0.2, 39.2249, 16.45, 39.58, 16.415),
    ('GND', B, 0.2, 39.2251, 8.855, 39.58, 8.85),
    ('GND', B, 0.2, 39.2249, 5.875, 39.58, 5.875),
]
RIP_V = [
    ('SD-CMD', 37.645, 12.62, 0.3, 0.15, L5, B),
    ('SD-CMD', 37.645, 12.62, 0.3, 0.15, L4, L5),
    ('SD-CMD', 37.645, 12.62, 0.27, 0.15, L3, L4),
    ('SD-DAT3', 37.9, 13.675, 0.3, 0.15, L5, B),
    ('SD-DAT3', 37.9, 13.675, 0.3, 0.15, L4, L5),
    ('SD-DAT0', 37.825, 7.8, 0.3, 0.15, L5, B),
    ('SD-DAT0', 37.825, 7.8, 0.3, 0.15, L4, L5),
    ('VCC3V3', 37.75, 11.025, 0.3, 0.15, L5, B),
    ('GND', 39.58, 16.415, 0.35, 0.2, TOP, B),
    ('GND', 39.58, 8.85, 0.35, 0.2, TOP, B),
    ('GND', 39.58, 5.875, 0.35, 0.2, TOP, B),
    ('ANALOG-IO1', 39.575, 12.85, 0.35, 0.2, TOP, B),
]
STACK_X = 48.80
SD_PADS = {'1': 'SD-DAT2', '2': 'SD-DAT3', '3': 'SD-CMD', '5': 'SD-CLK', '7': 'SD-DAT0', '8': 'SD-DAT1'}
GND_EXT = [((45.575, 5.155), 'G4', (48.75, 5.35)), ((46.375, 17.345), 'G1', (48.75, 17.2))]

# routing steps (route_x3.py). Points are (layer, x, y, radius). Blocks are (layer, x0, y0, x1, y1), painted only
# for that step. SD costs: L4 first, L3 next, Bottom only where an SD net starts there, Top never.
SD_COST = {TOP: 60.0, L3: 1.5, L4: 1.0, B: 2.5}
NO_BOT_UNDER_X3 = [B, 44.6, 4.9, 50.8, 18.0]          # SD nets stay off the Bottom under the socket (east of the long area)
EAST_CHANNEL = [L4, 48.96, 7.3, 50.8, 17.6]
SOUTH_WRAP = [L4, 46.2, 0.0, 50.8, 8.04]
WEST_FACE = [L4, 46.8, 8.16, 48.64, 16.25]
NORTH_END = [L4, 46.8, 16.11, 50.8, 18.6]


def main():
    M = json.load(open(os.path.join(HERE, 'model_parts.json')))

    def find_t(net, layer, w, x1, y1, x2, y2):
        ends = {(round(x1, 4), round(y1, 4)), (round(x2, 4), round(y2, 4))}
        hit = [t for t in M['tracks'] if t['net'] == net and t['layer'] == layer and abs(t['w'] - w) < 1e-4 and
               {(round(t['x1'], 4), round(t['y1'], 4)), (round(t['x2'], 4), round(t['y2'], 4))} == ends]
        assert len(hit) == 1, (net, layer, x1, y1, x2, y2, len(hit))
        return {k: hit[0][k] for k in ('net', 'layer', 'w', 'x1', 'y1', 'x2', 'y2')}

    def find_v(net, x, y, size, hole, fr, to):
        sp = STACK[STACK.index(fr):STACK.index(to) + 1]
        hit = [v for v in M['vias'] if v['net'] == net and abs(v['x'] - x) < 1e-4 and abs(v['y'] - y) < 1e-4 and
               abs(v['hole'] - hole) < 1e-4 and abs(v['size'] - size) < 1e-4 and v['span'] == sp]
        assert len(hit) == 1, (net, x, y, fr, to, len(hit))
        v = hit[0]
        return {'net': net, 'x': v['x'], 'y': v['y'], 'size': v['size'], 'hole': v['hole'], 'from': fr, 'to': to}
    rip = {'remove': [find_t(*r) for r in RIP_T], 'remove_vias': [find_v(*r) for r in RIP_V]}
    pads = {p['pad']: p for p in M['pads'] if p['ref'] == 'X3'}
    fx_v, fx_t = [], []
    for pn, net in sorted(SD_PADS.items()):
        p = pads[pn]
        assert p['net'] == net and p['layers'] == [B]
        assert p['x'] - p['w'] / 2 + 0.15 <= STACK_X <= p['x'] + p['w'] / 2 - 0.15
        fx_v.append({'net': net, 'x': STACK_X, 'y': p['y'], 'size': 0.3, 'hole': 0.15, 'from': L4, 'to': L5})
        fx_v.append({'net': net, 'x': STACK_X, 'y': p['y'], 'size': 0.3, 'hole': 0.15, 'from': L5, 'to': B})
        if net == 'SD-CMD':
            fx_v.append({'net': net, 'x': STACK_X, 'y': p['y'], 'size': 0.27, 'hole': 0.15, 'from': L3, 'to': L4})
    p4 = pads['4']
    assert p4['net'] == 'VCC3V3'
    fx_v.append({'net': 'VCC3V3', 'x': STACK_X, 'y': p4['y'], 'size': 0.3, 'hole': 0.15, 'from': L5, 'to': B})
    for fr, to, size in ((TOP, L2, 0.3), (L2, L3, 0.3), (L3, L4, 0.27)):
        fx_v.append({'net': 'ANALOG-IO1', 'x': 39.575, 'y': 12.85, 'size': size, 'hole': 0.15, 'from': fr, 'to': to})
    for a, gp, b in GND_EXT:
        g = pads[gp]
        assert g['net'] == 'GND' and abs(b[0] - g['x']) < g['w'] / 2 - 0.1 and abs(b[1] - g['y']) < g['h'] / 2 - 0.1
        assert any(t['net'] == 'GND' and t['layer'] == B and (round(t['x2'], 4), round(t['y2'], 4)) == a
                   for t in M['tracks']), a
        fx_t.append({'net': 'GND', 'layer': B, 'w': 0.2, 'x1': a[0], 'y1': a[1], 'x2': b[0], 'y2': b[1]})
    fixed = {'vias': fx_v, 'tracks': fx_t}

    def pt(l, x, y, r=0.03):
        return [l, x, y, r]
    to = {net: pt(L4, STACK_X, pads[pn]['y']) for pn, net in SD_PADS.items()}
    to['SD-CMD'] = pt(L3, STACK_X, pads['3']['y'])
    north = [EAST_CHANNEL, SOUTH_WRAP, NO_BOT_UNDER_X3]
    sd_win = [36.0, 5.6, 50.8, 17.8]                  # every SD search may use the whole fan-in bay
    south = [WEST_FACE, NORTH_END, NO_BOT_UNDER_X3]
    # FLASH-D00 stays on its own layer (Bottom) and walks round the long no-trace area: on L3 it would cut SD-CMD's
    # direct path, on L4 the wrapped fan-in. Then CHAN-CLK (Bottom, south of it), then SD-CMD alone on L3.
    steps = [
        {'net': 'FLASH-D00', 'from': pt(B, 40.15, 7.0), 'to': pt(B, 45.7, 12.525),
         'cost': {TOP: 60.0, L3: 60.0, L4: 60.0, B: 1.0}},
        {'net': 'CHAN-CLK', 'from': pt(B, 39.45, 7.3), 'to': pt(B, 43.075, 3.425),
         'cost': {TOP: 60.0, L3: 60.0, L4: 60.0, B: 1.0}},
        {'net': 'SD-CMD', 'from': pt(L3, 37.645, 12.62), 'to': to['SD-CMD'],
         'cost': {TOP: 60.0, L3: 1.0, L4: 60.0, B: 60.0}, 'win': sd_win},
        {'net': 'SD-DAT2', 'from': pt(B, 37.675, 14.95), 'to': to['SD-DAT2'], 'cost': SD_COST, 'blocks': north, 'win': sd_win},
        {'net': 'SD-DAT3', 'from': pt(L4, 37.95, 15.075), 'to': to['SD-DAT3'], 'cost': SD_COST, 'blocks': north, 'win': sd_win},
        {'net': 'SD-CLK', 'from': pt(B, 37.75, 9.95), 'to': to['SD-CLK'], 'cost': SD_COST, 'blocks': south, 'win': sd_win},
        {'net': 'SD-DAT0', 'from': pt(L4, 37.825, 7.8), 'to': to['SD-DAT0'], 'cost': SD_COST, 'blocks': south, 'win': sd_win},
        {'net': 'SD-DAT1', 'from': pt(B, 37.75, 6.625), 'to': to['SD-DAT1'], 'cost': SD_COST, 'blocks': south, 'win': sd_win},
    ]
    gcost = {TOP: 60.0, L3: 60.0, L4: 60.0, B: 1.0}
    for gp in ('6', 'G2', 'G3'):
        g = pads[gp]
        steps.append({'net': 'GND', 'from': pt(B, g['x'], g['y'], 0.03), 'plane': {B: ['through']}, 'cost': gcost,
                      'width': [0.2, 0.2], 'pad': 'X3-' + gp})
    cfg = {'pops': 1500000, 'out': 'plan_raw.json', 'steps': steps}
    for name, obj in (('rip.json', rip), ('fixed.json', fixed), ('route_cfg.json', cfg)):
        with open(os.path.join(HERE, name), 'w', newline='\n') as f:
            json.dump(obj, f, indent=1)
    print('rip: %d tracks, %d vias; fixed: %d tracks, %d vias; %d routing steps' % (
        len(rip['remove']), len(rip['remove_vias']), len(fx_t), len(fx_v), len(steps)))


if __name__ == '__main__':
    main()
