"""4-layer study, step 1: how the Rev 4 board uses its six layers (read from rev4_model.json, board 4a2e0821)."""
import json, math, collections, sys
M = json.load(open(sys.argv[1] if len(sys.argv) > 1 else 'rev4_model.json'))
L = ['Top Layer', 'L2-GND', 'L3-SIG', 'L4-SIG', 'L5-VCC3V3', 'Bottom Layer']
ln = collections.defaultdict(float); nets_on = collections.defaultdict(set)
for t in M['tracks']:
    d = math.hypot(t['x2'] - t['x1'], t['y2'] - t['y1']); ln[t['layer']] += d; nets_on[t['layer']].add(t['net'])
print('track length per layer (mm) and nets:')
for l in L: print('  %-13s %7.1f mm  %3d nets' % (l, ln[l], len(nets_on[l])))
spans = collections.Counter(tuple(v['span']) for v in M['vias'])
print('via spans:'); [print('  %-60s %d' % ('>'.join(s), n)) for s, n in spans.most_common()]
# nets per layer set
netlayers = collections.defaultdict(set)
for t in M['tracks']: netlayers[t['net']].add(t['layer'])
padnets = collections.defaultdict(list)
for p in M['pads']:
    if p['net']: padnets[p['net']].append(p)
multi = [n for n, ps in padnets.items() if len(ps) >= 2]
print('nets with >=2 pads:', len(multi))
inner = [n for n in multi if netlayers[n] & {'L3-SIG', 'L4-SIG'}]
l2l5 = [n for n in multi if netlayers[n] & {'L2-GND', 'L5-VCC3V3'}]
outer_only = [n for n in multi if netlayers[n] and netlayers[n] <= {'Top Layer', 'Bottom Layer'}]
print('nets routed on L3/L4: %d; with tracks on L2/L5: %d; outer-only: %d' % (len(inner), len(l2l5), len(outer_only)))
print('L2 track nets:', sorted(nets_on['L2-GND'])[:40])
print('L5 track nets:', sorted(nets_on['L5-VCC3V3'])[:60])
# BGA facts
for ref in ('U1', 'U3', 'U2', 'U8', 'U4'):
    ps = [p for p in M['pads'] if p['ref'] == ref]
    if not ps: continue
    xs = sorted(set(round(p['x'], 3) for p in ps)); 
    used = [p for p in ps if p['net'] and not p['net'].startswith('Net' + ref) and p['net'] not in ('GND',)]
    pitch = min((b - a for a, b in zip(xs, xs[1:]) if b - a > 0.05), default=0)
    print('%s: %d pads, pitch %.3f, pad %.3fx%.3f, layers %s, non-GND nets %d' % (ref, len(ps), pitch, ps[0]['w'], ps[0]['h'], ps[0]['layers'], len(set(p['net'] for p in used))))
