"""Gates for the delivered D5 result (Bottom-side R124) that the board tools do not cover for a Bottom part (read-only).
    python gates_final.py

  newpad   R124 pads >= 0.0762 to every other-net copper on Bottom (tracks, vias reaching Bottom, pads, holes)
  silk     R124 pads >= 0.26 to printing Bottom Overlay silk (silk_bottom.json from bot_silk_dump.py) and Top silk n/a
  body     R124 0.66 x 0.36 box >= 0.26 to every other Bottom body (body_check bodies, nominal) and not under a body
  angles   every plan track at 0/45/90
  dangling no SDRAM-D5 / D5 track end touching nothing, no via stack joining < 2 layers (round-1 gates.py logic)
  lengths  SDRAM-D5 U3-D9 -> R124-1 and D5 U1-W3 -> R124-2 along the copper (via spans 0), D5 before (U1 -> U3) on base
"""
import json
import math
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
SR = os.path.normpath(os.path.join(HERE, '..'))
TOOLS = os.path.normpath(os.path.join(SR, '..', '..'))
sys.path.insert(0, TOOLS)
sys.path.insert(0, os.path.join(HERE, 'top_row'))
import body_check  # noqa: E402
import route_conn as C  # noqa: E402
from gates import net_graph_len, dangling  # noqa: E402  (round-1 north_B gates, copied to top_row/)

REF = 'R124'


def rect(p):
    return (p['x'] - p['w'] / 2, p['y'] - p['h'] / 2, p['x'] + p['w'] / 2, p['y'] + p['h'] / 2)


def gap(a, b):
    return math.hypot(max(a[0] - b[2], b[0] - a[2], 0), max(a[1] - b[3], b[1] - a[3], 0))


def main():
    M = json.load(open(os.path.join(HERE, 'model_placed.json')))
    P = json.load(open(os.path.join(HERE, 'plan.json')))
    ok = True
    new = [p for p in M['pads'] if p['ref'] == REF]
    rows = []
    for p in new:
        for t in M['tracks']:
            if t['layer'] == 'Bottom Layer' and t['net'] != p['net']:
                rows.append((C.pad_seg(p, (t['x1'], t['y1'], t['x2'], t['y2'])) - t['w'] / 2, '%s-%s' % (REF, p['pad']), 'track ' + t['net']))
        for v in M['vias']:
            if 'Bottom Layer' in v['span'] and v['net'] != p['net']:
                rows.append((C.pad_point(p, v['x'], v['y']) - v['size'] / 2, '%s-%s' % (REF, p['pad']), 'via ' + v['net']))
        for q in M['pads']:
            if q is p or q['net'] == p['net'] or not (q['drill'] or 'Bottom Layer' in (q['layers'] or [])):
                continue
            rows.append((gap(rect(p), rect(q)), '%s-%s' % (REF, p['pad']), 'pad %s-%s %s' % (q['ref'], q['pad'], q['net'])))
    rows.sort()
    print('== newpad (R124 pads >= 0.0762 to other-net Bottom copper)')
    for r in rows[:6]:
        print('  %.4f  %-7s %s' % r)
    bad = [r for r in rows if r[0] < 0.0762]
    print('  %s' % ('FAIL %d' % len(bad) if bad else 'PASS (min %.4f)' % rows[0][0]))
    ok &= not bad
    S = json.load(open(os.path.join(HERE, 'silk_bottom.json')))
    print('== silk (R124 pads >= 0.26 to printing Bottom Overlay silk; %d Bottom silk objects on the board)' % len(S))
    g = min((gap(rect(p), tuple(s['box'])) for p in new for s in S), default=99.0)
    print('  nearest Bottom silk %.3f mm -> %s' % (g, 'PASS' if g >= 0.26 else 'FAIL'))
    ok &= g >= 0.26
    D = json.load(open(os.path.join(HERE, 'comps_north.json')))
    bot = body_check.build(M, D)['Bottom']
    box = (33.50 - 0.18, 14.15 - 0.33, 33.50 + 0.18, 14.15 + 0.33)
    rows = sorted((gap(box, b), r) for r, v in bot.items() if r != REF for b in v['body'])
    print('== body (0.66 x 0.36 box >= 0.26 to every other Bottom body, nominal)')
    for r in rows[:4]:
        print('  %.4f  %s' % r)
    print('  %s' % ('PASS (min %.4f)' % rows[0][0] if rows[0][0] >= 0.26 else 'FAIL'))
    ok &= rows[0][0] >= 0.26
    bad = []
    for t in P['tracks']:
        a = math.degrees(math.atan2(t['y2'] - t['y1'], t['x2'] - t['x1'])) % 45
        if min(a, 45 - a) > 0.05:
            bad.append(t)
    print('== angles (plan tracks at 0/45/90)\n  %s (%d plan tracks)' % ('FAIL %d' % len(bad) if bad else 'PASS', len(P['tracks'])))
    ok &= not bad
    d_ok, _ = dangling(M, {'SDRAM-D5', 'D5'})
    ok &= d_ok
    B = json.load(open(os.path.join(SR, 'model_base.json')))
    print('== lengths (centre to centre along the copper; via spans count 0, via stacks passed in brackets)')
    ball = [p for p in M['pads'] if p['ref'] == 'U3' and p['pad'] == 'D9'][0]
    u1 = [p for p in M['pads'] if p['ref'] == 'U1' and p['net'] == 'D5'][0]
    a, av = net_graph_len(M, 'SDRAM-D5', ball, [p for p in new if p['pad'] == '1'][0])
    b, bv = net_graph_len(M, 'D5', u1, [p for p in new if p['pad'] == '2'][0])
    c, cv = net_graph_len(B, 'D5', [p for p in B['pads'] if p['ref'] == 'U1' and p['net'] == 'D5'][0],
                          [p for p in B['pads'] if p['ref'] == 'U3' and p['pad'] == 'D9'][0])
    print('  SDRAM-D5 U3-D9 -> R124-1: %.3f mm [%d stacks]' % (a, av))
    print('  D5 U1-W3 -> R124-2:      %.3f mm [%d stacks]' % (b, bv))
    print('  D5 before (U1-W3 -> U3-D9, base): %.3f mm [%d stacks]; after, ball to ball excluding R124: %.3f mm' % (c, cv, a + b))
    print('  SDRAM-D5 %s (hard limit 3.0 mm, target 2.0)' % ('PASS' if a <= 3.0 else 'FAIL'))
    ok &= a <= 3.0
    json.dump([dict(bit=5, ref=REF, sdram_mm=a, sdram_stacks=av, dn_after_mm=b, dn_after_stacks=bv, dn_before_mm=c,
                    dn_before_stacks=cv)], open(os.path.join(HERE, 'lengths.json'), 'w'), indent=1)
    print('GATES_FINAL %s' % ('PASS' if ok else 'FAIL'))


if __name__ == '__main__':
    main()
