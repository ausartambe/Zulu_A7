"""X2 housing grouping check for the Rev 3 tooling change (2026-12-09). READ-ONLY: writes nothing, prints only.

    python -B tools/route/x2_runs/x2_runs_check.py [--moved PATH] [--board-json PATH]

Runs the body gate (release_body_gate.judge on body_check.build) and the mating gate (mating_gate.judge) of THIS
tools folder on three boards, all in memory:

  rev2    the released board as saved: tools/route/release_gate/model.json + comps.json and
          tools/route/mating_gate/board.json (zulu_a7_fab_b.PcbDoc md5 e7c1957d, read 2026-12-07 10:09);
  moved   the Rev 3 what-if model: --moved (default tools/route/rev3/prep/base_new.json when it exists, else the
          investigation's model_rev3_moved.json path given on the command line): X1 and X4 +2.54 mm, X2 pads 10/30 at
          x 26.67, nothing else moved (LD6/R136/R84/R86 still at their Rev 2 spots, so their real overlaps with the
          new X1 show up); the mating what-if applies the same moves to board.json;
  owner   the owner's Rev 3 decisions applied to the rev2 board: X1 +2.54, X4 +2.00, X2 pads 10/30 at x 26.67,
          LD6 at (35.50, 20.00) rot 180 (K west (34.70, 20.00), A east (36.30, 20.00)), R136 at (37.30, 19.70) rot 180,
          bottom R84 at (32.10, 20.20) rot 0 and R86 at (31.60, 22.80) rot 90 (the investigation's free spots).
For every board it prints the X2 housings both gates build, every FAIL line, the warning count and whether a housing
reaches into X1's or X4's x span (their pad extent on that board): a housing built across a landing.
"""
import argparse
import copy
import json
import os
import sys

sys.dont_write_bytecode = True
HERE = os.path.dirname(os.path.abspath(__file__))
TOOLS = os.path.dirname(os.path.dirname(HERE))
sys.path.insert(0, TOOLS)
import body_check  # noqa: E402
import mating_gate  # noqa: E402
import release_body_gate  # noqa: E402

GATE = os.path.join(TOOLS, 'route', 'release_gate')
BOARD_JSON = os.path.join(TOOLS, 'route', 'mating_gate', 'board.json')
PREP = os.path.join(TOOLS, 'route', 'rev3', 'prep', 'base_new.json')

# (ref, pad) -> new centre, for the X2 pads; whole-part shifts; whole-part re-placements (pad -> centre, new rot)
X2_PADS = {'10': 26.67, '30': 26.67}
SHIFT_MOVED = {'X1': (2.54, 0.0), 'X4': (2.54, 0.0)}
SHIFT_OWNER = {'X1': (2.54, 0.0), 'X4': (2.00, 0.0)}
PLACE_OWNER = {
    'LD6': (180.0, {'K': (34.70, 20.00), 'A': (36.30, 20.00)}),
    'R136': (180.0, {'1': (37.60, 19.70), '2': (37.00, 19.70)}),
    'R84': (0.0, {'1': (31.45, 20.20), '2': (32.75, 20.20)}),
    'R86': (90.0, {'1': (31.60, 22.15), '2': (31.60, 23.45)}),
}


def turned(old_rot, new_rot):
    return round(abs(new_rot - old_rot)) % 180 == 90


def model_variant(M, D, shift, place):
    M, D = copy.deepcopy(M), copy.deepcopy(D)
    rot = {c['ref']: c for c in D['comps']}
    for p in M['pads']:
        if p['ref'] in shift:
            p['x'] += shift[p['ref']][0]
            p['y'] += shift[p['ref']][1]
        if p['ref'] == 'X2' and p['pad'] in X2_PADS:
            p['x'] = X2_PADS[p['pad']]
        if p['ref'] in place:
            r, xy = place[p['ref']]
            p['x'], p['y'] = xy[p['pad']]
            if turned(rot[p['ref']]['rot'], r):
                p['w'], p['h'] = p['h'], p['w']
    for ref, (r, _) in place.items():
        rot[ref]['rot'] = r
    return M, D


def board_variant(B, shift, place):
    B = copy.deepcopy(B)
    for f in B['fps']:
        moves = {}
        if f['ref'] in shift:
            dx, dy = shift[f['ref']]
            moves = {p['pad']: (p['xy'][0] + dx, p['xy'][1] + dy) for p in f['pads']}
            f['pos'] = [f['pos'][0] + dx, f['pos'][1] + dy]
        if f['ref'] == 'X2':
            moves = {p['pad']: (X2_PADS[p['pad']], p['xy'][1]) for p in f['pads'] if p['pad'] in X2_PADS}
        swap = False
        if f['ref'] in place:
            r, xy = place[f['ref']]
            moves = dict(xy)
            swap = turned(f['rot'], r)
            f['rot'] = r
            f['pos'] = [sum(v[0] for v in xy.values()) / len(xy), sum(v[1] for v in xy.values()) / len(xy)]
        for p in f['pads']:
            if p['pad'] not in moves:
                continue
            w, h = p['box'][2] - p['box'][0], p['box'][3] - p['box'][1]
            if swap:
                w, h = h, w
            x, y = moves[p['pad']]
            p['xy'] = [round(x, 4), round(y, 4)]
            p['box'] = [round(x - w / 2, 4), round(y - h / 2, 4), round(x + w / 2, 4), round(y + h / 2, 4)]
    return B


def landings(pads):
    """{ref: (x0, x1)} pad-extent x span of X1 and X4, from (x, w) pairs."""
    out = {}
    for ref, x, w in pads:
        if ref in ('X1', 'X4'):
            lo, hi = out.get(ref, (1e9, -1e9))
            out[ref] = (min(lo, x - w / 2), max(hi, x + w / 2))
    return out


def across(b, land):
    hit = [r for r, (lo, hi) in sorted(land.items()) if b[0] < hi and b[2] > lo]
    return (' ACROSS %s' % '/'.join(hit)) if hit else ''


def body(name, M, D):
    land = landings((p['ref'], p['x'], p['w']) for p in M['pads'])
    houses = sorted((k, v['body'][0]) for k, v in body_check.build(M, D)['Bottom'].items() if k.startswith('X2['))
    print('  body gate   X2 housings: %s' % '; '.join('%s x %.2f..%.2f y %.2f..%.2f%s' % (
        k, b[0], b[2], b[1], b[3], across(b, land)) for k, b in houses))
    try:
        fails, warns = release_body_gate.judge(M, D, 0.10, name, quiet=True)
    except RuntimeError:
        fails, warns = [], []
        worst = {}
        for r in body_check.check(body_check.build(M, D), None, 0.10):
            k = r[:4]
            if k not in worst or r[5] < worst[k][5]:
                worst[k] = r
        for side, kind, a, b, pad, g in sorted(worst.values(), key=lambda r: r[5]):
            what = '%-6s %-13s %-10s %-10s %-4s %7.3f mm' % (side, kind, a, b, pad, g)
            (fails if g < 0 else warns).append(what)
        fails = release_body_gate.unmodelled(D) + fails
    for f in fails:
        print('  body gate   FAIL', f)
    x2w = [w for w in warns if 'X2[' in w]
    print('  body gate   %s: %d fail, %d warn (%d involve an X2 housing)' % ('PASS' if not fails else 'FAIL', len(fails),
                                                                         len(warns), len(x2w)))
    return fails, warns


def mating(name, B):
    T = mating_gate.load_table()
    H = mating_gate.heights_table()
    fp = next(f for f in B['fps'] if f['ref'] == 'X2')
    fit = mating_gate.placed(fp, T['footprints']['ZULU-DIP37'])
    land = landings((f['ref'], p['xy'][0], p['box'][2] - p['box'][0]) for f in B['fps'] for p in f['pads'])
    houses = mating_gate.connector_bodies(fp, T['footprints']['ZULU-DIP37'], fit[0], fit[1])
    print('  mating gate X2 housings: %s' % '; '.join('%s x %.2f..%.2f y %.2f..%.2f%s' % (
        w, b[0], b[2], b[1], b[3], across(b, land)) for w, b in houses))
    res, fails, warns = mating_gate.judge(B, T, H, name, quiet=True)
    for f in fails:
        print('  mating gate FAIL', f[:400])
    for r in ('X1', 'X4'):
        R = res[r]
        print('  mating gate %s ok=%s edge=%s face_out=%s grip=%s' % (r, R['ok'], R.get('edge_compass'),
                                                                     R.get('face_out'), R.get('grip_out')))
    print('  mating gate %s: %d fail, %d warn' % ('PASS' if not fails else 'FAIL', len(fails), len(warns)))
    return fails, warns


def main():
    ap = argparse.ArgumentParser(description=__doc__.split('\n')[0])
    ap.add_argument('--moved', default=PREP if os.path.exists(PREP) else None,
                    help='Rev 3 what-if router model (pads moved, nothing ripped)')
    ap.add_argument('--board-json', default=BOARD_JSON)
    a = ap.parse_args()
    M = json.load(open(os.path.join(GATE, 'model.json')))
    D = json.load(open(os.path.join(GATE, 'comps.json')))
    B = json.load(open(a.board_json))
    print('tools: %s' % os.path.relpath(TOOLS, os.path.dirname(os.path.dirname(os.path.dirname(TOOLS)))).replace(os.sep, '/'))
    print('== rev2: the released board (release_gate model/comps, mating_gate board.json %s)' % os.path.basename(B['pcb']))
    body('rev2', M, D)
    mating('rev2', B)
    if a.moved:
        Mm = json.load(open(a.moved))
        Mx, _ = model_variant(M, D, SHIFT_MOVED, {})
        key = lambda p: (p['ref'], p['pad'])  # noqa: E731
        same = {key(p): (round(p['x'], 3), round(p['y'], 3)) for p in Mx['pads']} == \
            {key(p): (round(p['x'], 3), round(p['y'], 3)) for p in Mm['pads']}
        print('== moved: %s (pads %s the in-memory rev2 + X1/X4 +2.54 + X2-10/30 model)' % (
            os.path.basename(a.moved), '==' if same else 'DIFFER FROM'))
        body('moved', Mm, D)
        mating('moved', board_variant(B, SHIFT_MOVED, {}))
    print('== owner: rev2 + X1 +2.54, X4 +2.00, X2-10/30 at 26.67, LD6/R136/R84/R86 at the decided spots')
    Mo, Do = model_variant(M, D, SHIFT_OWNER, PLACE_OWNER)
    body('owner', Mo, Do)
    mating('owner', board_variant(B, SHIFT_OWNER, PLACE_OWNER))
    return 0


if __name__ == '__main__':
    sys.exit(main())
