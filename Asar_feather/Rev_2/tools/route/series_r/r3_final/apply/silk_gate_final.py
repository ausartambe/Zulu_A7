"""Silk gate on the FINAL U3 silk (2026-11-30): r3_final/silk.json with the north 0.15 mm corner tick removed, because
the owner accepted the review's advice to delete the north segment entirely (tools/AsarSeriesRSilk.pas does that).

    python silk_gate_final.py            (writes apply/silk_final.json, then gates it against r3_final/model_placed.json)

Same tests as r3_final/silkgate.py (whose part (c) still expects the tick), with exact segment distances:
 (a) every new / moved pad (R119-R134, R83) >= 0.26 mm from every printing Top Overlay object of silk_final.json;
 (b) every edited silk piece (the two south pieces) >= 0.26 mm from every Top pad of model_placed.json;
 (c) trim rules: west edge, pin-1 chamfer, east edge and both south pieces present; the north segment AND its tick gone;
     every other silk object of silk_orig.json unchanged.
Exit 1 on any failure."""
import json
import math
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
R3 = os.path.normpath(os.path.join(HERE, '..'))
TOOLS = os.path.normpath(os.path.join(R3, '..', '..', '..'))
sys.path.insert(0, TOOLS)
import route_conn as C  # noqa: E402

TOP = 'Top Layer'
REFS = ['R%d' % n for n in range(119, 135)] + ['R83']
TICK = [30.85, 15.58, 31.0, 15.58]
NORTH = [30.85, 15.58, 33.90, 15.58]
CLEAR = 0.26


def load(p):
    return json.load(open(p))


def same(seg, ref, tol=0.01):
    a = list(seg[:4])
    b = [a[2], a[3], a[0], a[1]]
    return all(abs(x - y) < tol for x, y in zip(a, ref)) or all(abs(x - y) < tol for x, y in zip(b, ref))


def bgap(a, b):
    dx = max(a[0] - b[2], b[0] - a[2])
    dy = max(a[1] - b[3], b[1] - a[3])
    return max(dx, dy) if dx < 0 and dy < 0 else math.hypot(max(dx, 0), max(dy, 0))


def pt_box(x, y, b):
    return math.hypot(max(b[0] - x, x - b[2], 0), max(b[1] - y, y - b[3], 0))


def seg_box(s, b):
    if pt_box(s[0], s[1], b) == 0 or pt_box(s[2], s[3], b) == 0:
        return 0.0
    e = [(b[0], b[1], b[2], b[1]), (b[2], b[1], b[2], b[3]), (b[2], b[3], b[0], b[3]), (b[0], b[3], b[0], b[1])]
    return min(C.seg_seg(tuple(s[:4]), q) for q in e)


def pbox(p):
    return (p['x'] - p['w'] / 2, p['y'] - p['h'] / 2, p['x'] + p['w'] / 2, p['y'] + p['h'] / 2)


def gap(s, b):
    if s['kind'] == 'track':
        return seg_box(s['seg'], b) - s['seg'][4] / 2
    return bgap(s['box'], b)


def build():
    S = load(os.path.join(R3, 'silk.json'))
    out = [s for s in S if not (s['kind'] == 'track' and same(s['seg'], TICK))]
    if len(S) - len(out) != 1:
        raise SystemExit('expected exactly one north tick in silk.json, removed %d' % (len(S) - len(out)))
    json.dump(out, open(os.path.join(HERE, 'silk_final.json'), 'w'), indent=1)
    return S, out


def main():
    S0, S = build()
    O = load(os.path.join(R3, 'silk_orig.json'))
    E = load(os.path.join(R3, 'silk_edits.json'))
    M = load(os.path.join(R3, 'model_placed.json'))
    fails = 0
    print('silk_final.json: %d objects (silk.json %d, north tick removed)' % (len(S), len(S0)))
    rows = []
    for p in M['pads']:
        if p['ref'] in REFS:
            b = pbox(p)
            g, k = min((gap(s, b), s['kind'] + ' ' + str([round(v, 3) for v in (s['seg'][:4] if s['kind'] == 'track' else s['box'])]))
                       for s in S)
            rows.append((round(g, 4), p['ref'] + '-' + p['pad'], k))
    rows.sort()
    bad_a = [r for r in rows if r[0] < CLEAR]
    print('(a) %d new / moved pads to final silk (>= %.2f): min %.4f (%s, %s); %d below' % (
        len(rows), CLEAR, rows[0][0], rows[0][1], rows[0][2], len(bad_a)))
    for r in rows[:6]:
        print('     %.4f %-7s %s' % r)
    fails += len(bad_a)
    if len(rows) != 34:
        print('     FAIL: expected 34 pads (16 x 2 + R83 x 2), got %d' % len(rows))
        fails += 1
    print('(b) edited silk pieces to every Top pad (>= %.2f):' % CLEAR)
    pieces = [E[0]['to'][0], E[0]['to'][1]]
    for t in pieces:
        s = {'kind': 'track', 'seg': list(t) + [0.15]}
        g, n = min((gap(s, pbox(p)), '%s-%s' % (p['ref'], p['pad'])) for p in M['pads'] if TOP in (p['layers'] or [TOP]))
        print('     piece %s nearest pad %s %.4f %s' % (t, n, g, 'ok' if g >= CLEAR else 'FAIL'))
        fails += g < CLEAR
    print('(c) trim rules (north segment deleted entirely, no tick):')
    for nm, seg in (('west edge', [30.85, 7.28, 30.85, 15.58]), ('pin-1 chamfer', [30.85, 8.08, 31.65, 7.28]),
                    ('south west piece', [30.85, 7.28, 31.65, 7.28]), ('south east piece', [35.87, 7.28, 39.15, 7.28]),
                    ('east edge', [39.15, 7.28, 39.15, 15.56])):
        ok = any(x['kind'] == 'track' and same(x['seg'], seg) for x in S)
        print('     %-17s %s: %s' % (nm, seg, 'present' if ok else 'MISSING'))
        fails += not ok
    for nm, seg in (('north segment', NORTH), ('north NW tick', TICK), ('south full segment', [30.85, 7.28, 39.15, 7.28])):
        gone = not any(x['kind'] == 'track' and same(x['seg'], seg) for x in S)
        print('     %-17s %s: %s' % (nm, seg, 'gone' if gone else 'STILL THERE'))
        fails += not gone
    edited = [e['from'] for e in E]
    untouched = [s for s in O if not (s['kind'] == 'track' and any(same(s['seg'], f) for f in edited))]
    kept = sum(1 for s in untouched if s in S)
    print('     other silk objects unchanged: %d of %d' % (kept, len(untouched)))
    fails += kept != len(untouched)
    print('silk_gate_final: %s' % ('PASS' if not fails else 'FAIL %d' % fails))
    return fails


if __name__ == '__main__':
    sys.exit(1 if main() else 0)
