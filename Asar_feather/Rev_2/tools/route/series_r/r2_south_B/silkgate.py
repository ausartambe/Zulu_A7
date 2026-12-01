"""Silk gate on the TRIMMED silk (silk.json, south_A/silk_dump.py format, edits from silk_edits.json):
 (a) every new / moved pad (REFs) >= 0.26 from every printing Top Overlay object (exact segment distance for tracks);
 (b) every edited silk piece >= 0.26 from every Top pad on the board (no new silk-to-mask violation);
 (c) the kept pieces honour the owner's trim rules (west end >= 30.85-31.65 kept, east piece >= 0.5 mm ending at 39.15,
     west edge, chamfer and north segment untouched).
    python silkgate.py model_placed.json REF [REF ...]"""
from common import *
import route_conn as C
M = load(sys.argv[1]); refs = set(sys.argv[2:])
S = load(os.path.join(HERE, 'silk.json')); E = load(os.path.join(HERE, 'silk_edits.json'))
O = load(os.path.join(HERE, 'silk_orig.json'))


def bgap(a, b):
    dx = max(a[0] - b[2], b[0] - a[2]); dy = max(a[1] - b[3], b[1] - a[3])
    return max(dx, dy) if dx < 0 and dy < 0 else math.hypot(max(dx, 0), max(dy, 0))


def pt_box(x, y, b):
    return math.hypot(max(b[0] - x, x - b[2], 0), max(b[1] - y, y - b[3], 0))


def seg_box(s, b):
    if pt_box(s[0], s[1], b) == 0 or pt_box(s[2], s[3], b) == 0: return 0.0
    e = [(b[0], b[1], b[2], b[1]), (b[2], b[1], b[2], b[3]), (b[2], b[3], b[0], b[3]), (b[0], b[3], b[0], b[1])]
    return min(C.seg_seg(tuple(s[:4]), q) for q in e)


def pbox(p):
    return (p['x'] - p['w'] / 2, p['y'] - p['h'] / 2, p['x'] + p['w'] / 2, p['y'] + p['h'] / 2)


def gap(s, b):
    if s['kind'] == 'track':
        return seg_box(s['seg'], b) - s['seg'][4] / 2
    return bgap(s['box'], b)


fails = 0
rows = []
for p in M['pads']:
    if p['ref'] in refs:
        b = pbox(p)
        g, k = min((gap(s, b), s['kind'] + ' ' + str([round(v, 3) for v in (s['seg'][:4] if s['kind'] == 'track' else s['box'])])) for s in S)
        rows.append((round(g, 4), p['ref'] + '-' + p['pad'], k))
rows.sort()
print('(a) new / moved pads to trimmed silk (>= 0.26):')
for r in rows[:10]: print('   %.4f %-7s %s' % r)
fails += sum(1 for r in rows if r[0] < 0.26)
print('(b) edited silk pieces to every Top pad (>= 0.26):')
for e in E:
    for t in e['to']:
        s = {'kind': 'track', 'seg': t + [0.15]}
        g, n = min((gap(s, pbox(p)), '%s-%s' % (p['ref'], p['pad'])) for p in M['pads'] if T in (p['layers'] or [T]))
        print('   piece %s  nearest pad %s %.4f %s' % (t, n, g, 'ok' if g >= 0.26 else 'FAIL'))
        fails += g < 0.26
print('(c) trim rules:')
for e in E:
    f = e['from']
    print('   from %s (length %.3f) -> %s; removed %.3f mm' % (f, abs(f[2] - f[0]) + abs(f[3] - f[1]), e['to'],
          abs(f[2] - f[0]) + abs(f[3] - f[1]) - sum(abs(t[2] - t[0]) + abs(t[3] - t[1]) for t in e['to'])))
south = [t for e in E if abs(e['from'][1] - 7.28) < 0.01 and abs(e['from'][3] - 7.28) < 0.01 for t in e['to']]
west_ok = any(min(t[0], t[2]) <= 30.85 + 1e-6 and max(t[0], t[2]) >= 31.65 - 1e-6 for t in south)
east_ok = any(max(t[0], t[2]) >= 39.15 - 1e-6 and abs(t[2] - t[0]) >= 0.5 for t in south)
untouched = [s for s in O if s['kind'] == 'track' and not any(all(abs(a - b) < 0.01 for a, b in zip(s['seg'][:4], e['from'])) for e in E)]
kept = sum(1 for s in untouched if any(x['kind'] == 'track' and x['seg'] == s['seg'] for x in S))
print('   south edge west piece covers 30.85-31.65: %s; east piece >= 0.5 mm ending at 39.15: %s' % (west_ok, east_ok))
print('   other silk tracks unchanged: %d of %d' % (kept, len(untouched)))
for nm, seg in (('west edge', [30.85, 7.28, 30.85, 15.58]), ('pin-1 chamfer', [30.85, 8.08, 31.65, 7.28]), ('north segment', [30.85, 15.58, 33.90, 15.58])):
    ok = any(x['kind'] == 'track' and all(abs(a - b) < 0.01 for a, b in zip(x['seg'][:4], seg)) for x in S)
    print('   %s %s: %s' % (nm, seg, 'kept' if ok else 'MISSING')); fails += not ok
fails += (not west_ok) + (not east_ok) + (kept != len(untouched))
print('silkgate: %s' % ('PASS' if not fails else 'FAIL %d' % fails))
sys.exit(1 if fails else 0)
