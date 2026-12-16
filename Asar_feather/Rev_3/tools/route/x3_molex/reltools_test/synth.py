"""Synthetic Rev 3 board states for the release-tool tests (2026-12-16). Reads only: ../T0/model_placed.json and
../T0/comps_after.json (geometry right, copper wrong: the board before any re-route) and the board outline that the last
mating-gate run dumped from the Rev 2 PcbDoc (../../mating_gate/board.json; Rev 3 keeps that outline).

The gates take a PcbDoc and read it through KiCad. Here only that reading step is replaced: feed() makes
release_body_gate._kicad write the two model files and mating_gate.read return the same state in its own board format;
every check after that is the release code itself.
"""
import contextlib
import copy
import io
import json
import os
import sys

sys.dont_write_bytecode = True
HERE = os.path.dirname(os.path.abspath(__file__))
JOB = os.path.dirname(HERE)
TOOLS = os.path.dirname(os.path.dirname(JOB))
ROOT = os.path.dirname(TOOLS)
OUT = os.path.join(HERE, 'out')
sys.path.insert(0, JOB)
sys.path.insert(0, TOOLS)
import body_check  # noqa: E402
import mating_gate as MG  # noqa: E402
import pattern as P  # noqa: E402
import release_body_gate as BG  # noqa: E402

XF, YC = 51.00, 11.43
ORIGIN = (XF - 7.025, YC)
ASIDE = ('C3', 'C12', 'C146', 'R80')        # still under or against the socket in T0 (SPEC.md: the only parts that move)
OUTLINE = json.load(open(os.path.join(TOOLS, 'route', 'mating_gate', 'board.json')))['outline']


def state(aside=True):
    """(M, D) of T0; aside = without the four parts the plans still have to move (their new places are not known here)."""
    M = json.load(open(os.path.join(JOB, 'T0', 'model_placed.json')))
    D = json.load(open(os.path.join(JOB, 'T0', 'comps_after.json')))
    D['mech'] = {k: v for k, v in json.load(open(os.path.join(TOOLS, 'body_mech.json'))).items() if k != '_note'}
    if aside:
        M['pads'] = [p for p in M['pads'] if p['ref'] not in ASIDE]
        D['comps'] = [c for c in D['comps'] if c['ref'] not in ASIDE]
    return M, D


def x3(M, D, dx=0.0, dy=0.0, turn=False):
    """The same state with X3 shifted and/or turned 180 degrees about its origin."""
    M, D = copy.deepcopy(M), copy.deepcopy(D)
    for p in M['pads']:
        if p['ref'] == 'X3':
            if turn:
                p['x'], p['y'] = 2 * ORIGIN[0] - p['x'], 2 * ORIGIN[1] - p['y']
            p['x'], p['y'] = round(p['x'] + dx, 4), round(p['y'] + dy, 4)
    if turn:
        c = next(c for c in D['comps'] if c['ref'] == 'X3')
        c['rot'] = (c['rot'] + 180) % 360
    return M, D


def board(M, D):
    """(M, D) in mating_gate's own board format (what its --read run writes to board.json)"""
    fps = []
    for c in D['comps']:
        pads = []
        for p in M['pads']:
            L = p['layers'] or body_check.STACK
            if p['ref'] != c['ref'] or not ('Top Layer' in L or 'Bottom Layer' in L):
                continue
            pads.append({'pad': p['pad'], 'xy': [p['x'], p['y']],
                         'box': [round(p['x'] - p['w'] / 2, 4), round(p['y'] - p['h'] / 2, 4),
                                 round(p['x'] + p['w'] / 2, 4), round(p['y'] + p['h'] / 2, 4)],
                         'top': 'Top Layer' in L, 'bottom': 'Bottom Layer' in L, 'drill': p['drill']})
        fps.append({'ref': c['ref'], 'pattern': c['pattern'], 'side': 'Top' if c['layer'] == 'TOP' else 'Bottom',
                    'rot': c['rot'], 'pos': [0, 0], 'pads': pads})
    return {'pcb': 'synthetic', 'outline': OUTLINE, 'outlines': 1, 'fps': fps}


def feed(M, D):
    """Point both gates' reading step at (M, D)."""
    def kicad(script, *args, env=None):
        name, what = ('model.json', M) if os.path.basename(script) == 'route_model.py' else ('comps.json', D)
        with open(os.path.join(OUT, name), 'w', newline='\n') as f:
            json.dump(what, f)
    BG._kicad = kicad
    MG.read = lambda pcb, out: board(M, D)


def run(M, D):
    """(mating results or None, mating text, body-gate error or None, body text) from the release entry points gate()"""
    os.makedirs(OUT, exist_ok=True)
    feed(M, D)
    mt, bt = io.StringIO(), io.StringIO()
    res = err = None
    with contextlib.redirect_stdout(mt):
        try:
            res = MG.gate('synthetic.PcbDoc', out=OUT)
        except RuntimeError as e:
            print(e)
    with contextlib.redirect_stdout(bt):
        try:
            BG.gate('synthetic.PcbDoc', out=OUT)
        except RuntimeError as e:
            err = str(e)
            print(e)
    return res, mt.getvalue(), err, bt.getvalue()


def clean():
    """Leave nothing in out/ that could be taken for a release file: the gates' working files go, the rest is renamed"""
    for n in sorted(os.listdir(OUT)):
        p = os.path.join(OUT, n)
        if n in ('model.json', 'comps.json', 'result.json', 'board.json') or n.endswith('.csv'):
            os.remove(p)
        elif not n.startswith('synthetic_'):
            os.replace(p, os.path.join(OUT, 'synthetic_' + n))
