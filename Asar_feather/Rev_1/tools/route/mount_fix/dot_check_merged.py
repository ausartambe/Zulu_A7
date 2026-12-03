"""tools/route/led_port/dot_check.py on the four pin-1 / cathode dots that move in the merged mount_fix (LD3, LD4, LD5
with hole A, U4 with hole D), before (control) and after.  Read-only.
    python -B dot_check_merged.py
REV 1 COPY (2026-12-02): byte-identical logic to Rev_2/tools/route/mount_fix/dot_check_merged.py. Every path is
relative to this file, so here TOOLS = Rev_1/tools: Rev 1's dot_check.py (byte-identical to Rev 2's), board_pictures,
picture_dump.json (its 24 overlay lines equal the f1c7daee PcbDoc's, checked 2026-12-02), the Rev 1 PcbDoc,
body_gate/comps.json and this folder's model_base / model_placed / comps_after / silk / parts.

The environment dot_check judges against is brought to the merged state:
  * DOTS: every Top Overlay dot of the board, read from the PcbDoc (silk_decode), not dot_check's hard-coded list
    (that list predates LD5/LD6); after = silk.json's owned moves applied; the dot under test is left out (its own
    entry would read -0.40).
  * overlay lines (picture_dump.json): component-owned lines of the moved parts follow their part (U10 pin-1 tick by
    U10's rigid turn, U4 outline -0.55 x); for the U4 dot its own outline is left out in both runs (0.251 before and
    after: a rigid move cannot change it, as holeD/dot_check_moved.py).
  * printed texts: the free 'X1' moves (2.25, 17.35) -> (5.00, 14.00) with silk.json; all others stay.
  * pads and bodies: model_placed.json + comps_after.json (after), model_base.json + ../body_gate/comps.json
    (control).
PASS needs dot_check's PASS for all four dots after; the control prints the base for comparison."""
import json as _json
import math
import os
import sys

sys.dont_write_bytecode = True
HERE = os.path.dirname(os.path.abspath(__file__))
TOOLS = os.path.normpath(os.path.join(HERE, '..', '..'))
sys.path.insert(0, os.path.join(TOOLS, 'route', 'led_port'))
sys.path.insert(0, HERE)
import dot_check  # noqa: E402
import silk_decode  # noqa: E402

PCB = os.path.normpath(os.path.join(TOOLS, '..', 'Asar_feather.PrjPcb', 'asar_feather.PcbDoc'))
SILK = _json.load(open(os.path.join(HERE, 'silk.json')))
PARTS = {p['ref']: p for p in _json.load(open(os.path.join(HERE, 'parts.json')))}
TEST = ['LD3', 'LD4', 'LD5', 'U4']


def rigid(ref):
    """(x, y) -> moved (x, y) for a Top part that stays on Top: from its two orientation pads (FROM -> TO)."""
    p = PARTS[ref]
    a, b = p['orient_pads']
    fa, fb = p['from']['pads'][a], p['from']['pads'][b]
    ta, tb = p['to']['pads'][a], p['to']['pads'][b]
    th = math.atan2(tb[1] - ta[1], tb[0] - ta[0]) - math.atan2(fb[1] - fa[1], fb[0] - fa[0])
    c, s = math.cos(th), math.sin(th)

    def f(x, y):
        dx, dy = x - fa[0], y - fa[1]
        return round(ta[0] + c * dx - s * dy, 4), round(ta[1] + s * dx + c * dy, 4)
    return f


def dots(after):
    d = {a['owner']: (a['x'], a['y']) for a in silk_decode.decode(PCB)['arcs'] if a['layer'] == 'Top Overlay' and a['owner']}
    if after:
        for e in SILK:
            if e['op'] == 'move' and e['kind'] == 'arc' and e['owner']:
                assert d[e['owner']] == (e['old']['x'], e['old']['y']), e
                d[e['owner']] = (e['new']['x'], e['new']['y'])
    return d


class Shim(object):
    """json stand-in for dot_check: picture_dump.json's owned lines follow their parts (after) / own outline dropped"""
    def __init__(self, after, drop):
        self.after, self.drop = after, drop

    def load(self, f):
        d = _json.load(f)
        if isinstance(d, dict) and 'silk' in d:
            out = []
            for s in d['silk']:
                if s['owner'] == self.drop:
                    continue
                if self.after and s['owner'] in PARTS and s['side'] == 'top':
                    t = rigid(s['owner'])
                    s = dict(s)
                    (s['x1'], s['y1']), (s['x2'], s['y2']) = t(s['x1'], s['y1']), t(s['x2'], s['y2'])
                out.append(s)
            d['silk'] = out
        return d

    def __getattr__(self, k):
        return getattr(_json, k)


_read_texts = dot_check.read_texts


def texts_after(pcb, md5):
    out = []
    moves = [e for e in SILK if e['op'] == 'move' and e['kind'] == 'text' and e['owner'] is None]
    for t in _read_texts(pcb, md5):
        for e in moves:
            if t['side'] == 'top' and t['text'] == e['old']['text'] and abs(t['x'] - e['old']['x']) < 0.005 and \
                    abs(t['y'] - e['old']['y']) < 0.005:
                dx, dy = e['new']['x'] - e['old']['x'], e['new']['y'] - e['old']['y']
                t = dict(t)
                t['x'], t['y'] = t['x'] + dx, t['y'] + dy
                b = t['box']
                t['box'] = [b[0] + dx, b[1] + dx, b[2] + dy, b[3] + dy]
        out.append(t)
    return out


def run(after):
    model = os.path.join(HERE, 'model_placed.json') if after else os.path.join(HERE, 'model_base.json')
    os.environ['COMPS'] = os.path.join(HERE, 'comps_after.json') if after else \
        os.path.normpath(os.path.join(TOOLS, 'route', 'body_gate', 'comps.json'))
    dot_check.read_texts = texts_after if after else _read_texts
    allds = dots(after)
    print('%s (%s, %s):' % ('AFTER' if after else 'BASE control', os.path.basename(model), os.path.basename(os.environ['COMPS'])))
    for ref in TEST:
        x, y = allds[ref]
        dot_check.DOTS = {k: v for k, v in allds.items() if k != ref}
        dot_check.json = Shim(after, 'U4' if ref == 'U4' else None)
        sys.argv = ['dot_check', model, PCB, str(x), str(y)]
        print('  %-4s' % ref, end=' ')
        sys.stdout.flush()
        dot_check.main()


if __name__ == '__main__':
    import io
    import contextlib
    run(False)
    buf = io.StringIO()
    with contextlib.redirect_stdout(buf):
        run(True)
    txt = buf.getvalue()
    print(txt, end='')
    n_pass = sum(1 for ln in txt.splitlines() if ln.rstrip().endswith('PASS'))
    print('DOT CHECK MERGED: %s (%d of %d dots PASS after)' % ('PASS' if n_pass == len(TEST) else 'FAIL', n_pass, len(TEST)))
    sys.exit(0 if n_pass == len(TEST) else 1)
