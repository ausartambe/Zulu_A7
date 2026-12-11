"""build_plan.py -- planner A (Fab B Rev 3 LD6 move): writes the twin plan (emit format on base_moved, moves [])
    python -B build_plan.py <design.json> <out_plan.json>
design.json: {"remove_tracks": [[net, layer, w, x1, y1, x2, y2], ...]   (matched against the CURRENT board, copied exactly)
              "remove_vias":   [[net, x, y, from, to], ...]
              "paths":  [{"net", "layer", "w", "pts": [[x, y], ...]}, ...]   (one track per consecutive pair)
              "vias":   [{"net", "x", "y", "size", "hole", "from", "to"}, ...]}
Removal entries are looked up on route/rev3/fix2/model_saved_eco.json and written exactly as the board has them
(endpoint order included), so compose_plan / emit_delta match them one to one; a missing or ambiguous one stops."""
import json
import sys

sys.dont_write_bytecode = True
CUR = 'C:/Users/tambe/Documents/Electronics/Zulu_A7/Zulu_A7_Fab_B/Rev_3/tools/route/rev3/fix2/model_saved_eco.json'
STACK = ['Top Layer', 'L2-GND', 'L3-SIG', 'L4-SIG', 'L5-VCC3V3', 'Bottom Layer']


def main():
    D = json.load(open(sys.argv[1]))
    M = json.load(open(CUR))
    rem = []
    for net, layer, w, x1, y1, x2, y2 in D.get('remove_tracks', []):
        hit = [t for t in M['tracks'] if t['net'] == net and t['layer'] == layer and abs(t['w'] - w) < 1e-4 and
               ({(round(t['x1'], 4), round(t['y1'], 4)), (round(t['x2'], 4), round(t['y2'], 4))} ==
                {(round(x1, 4), round(y1, 4)), (round(x2, 4), round(y2, 4))})]
        assert len(hit) == 1, ('remove track not found exactly once', net, layer, x1, y1, x2, y2, len(hit))
        rem.append({k: hit[0][k] for k in ('net', 'layer', 'w', 'x1', 'y1', 'x2', 'y2')})
    remv = []
    for net, x, y, fr, to in D.get('remove_vias', []):
        hit = [v for v in M['vias'] if v['net'] == net and abs(v['x'] - x) < 1e-4 and abs(v['y'] - y) < 1e-4 and
               v['span'][0] == fr and v['span'][-1] == to]
        assert len(hit) == 1, ('remove via not found exactly once', net, x, y, fr, to, len(hit))
        v = hit[0]
        remv.append({'net': v['net'], 'x': v['x'], 'y': v['y'], 'size': v['size'], 'hole': v['hole'], 'span': list(v['span'])})
    tracks = []
    for p in D.get('paths', []):
        pts = p['pts']
        for a, b in zip(pts, pts[1:]):
            tracks.append({'net': p['net'], 'layer': p['layer'], 'w': p['w'], 'x1': round(a[0], 4), 'y1': round(a[1], 4),
                           'x2': round(b[0], 4), 'y2': round(b[1], 4)})
    vias = [{'net': v['net'], 'x': round(v['x'], 4), 'y': round(v['y'], 4), 'size': v['size'], 'hole': v['hole'],
             'from': v['from'], 'to': v['to']} for v in D.get('vias', [])]
    out = {'_comment': D.get('_comment', ''), 'moves': [], 'remove': rem, 'remove_vias': remv, 'tracks': tracks, 'vias': vias}
    json.dump(out, open(sys.argv[2], 'w', newline='\n'), indent=1)
    print('plan: remove %d tracks + %d vias, add %d tracks + %d vias -> %s' % (len(rem), len(remv), len(tracks), len(vias), sys.argv[2]))


if __name__ == '__main__':
    main()
