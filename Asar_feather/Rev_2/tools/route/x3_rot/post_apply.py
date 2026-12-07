"""Post-apply proofs of the X3 turn on the SAVED board (read-only; one python process at a time).

    python -B post_apply.py SAVED_MODEL.json SAVED_COMPS.json          (exit 0 = all PASS)

SAVED_MODEL.json: route_model.py's extract of the saved, microvia-marked board (ASAR_MODEL=<this path>, KiCad python).
SAVED_COMPS.json: comps_from_board.py OUT.json tools/route/x3_rot/body_mech_x3.json (KiCad python), i.e. the saved
                  board's parts with X3's body outline re-derived for Bottom rotation 270.
  1. compare_saved (npth_fix/compare_saved.py): saved pads / tracks / vias = model_placed.json  -> MATCH
  2. body_mech X3 re-derivation: X3 in SAVED_COMPS is BOTTOM / 270 / DM3D-SF and its pad extent in SAVED_MODEL equals
     body_mech_x3.json X3 pad_ext (0.002 mm), so the turned body outline (pad_ext + off) applies to the saved board
  3. gates_x3.py on the saved model + comps: Level 1 at holes A-D (strict, every outer object and body), keep-outs,
     edge, ANALOG, via-in-pad, mask web, dangling ends, SI lengths, lasers (expect 1368)
  4. release_body_gate verdict (mount_fix/holeC/relgate_plan.py, the release gate's own code path) on the saved
     model + comps -> BODY_GATE PASS (the 5 pre-existing U7/L3 and X2/C101/C102/C139 warnings stay warnings)
Then install body_mech_x3.json as tools/body_mech.json (owner go-ahead) and run tools/release_body_gate.py."""
import json
import os
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
FAILS = []


def run(title, args):
    print('== %s' % title)
    r = subprocess.run([sys.executable, '-B'] + args, cwd=HERE, capture_output=True, text=True)
    out = (r.stdout + r.stderr).replace(chr(92), '/').strip().splitlines()
    for line in out[-12:]:
        print('  ' + line)
    return r.returncode, out


def main():
    if len(sys.argv) != 3:
        raise SystemExit(__doc__)
    model, comps = (os.path.abspath(a) for a in sys.argv[1:3])
    rc, out = run('1 compare_saved vs model_placed.json', [os.path.join('..', 'npth_fix', 'compare_saved.py'), model, 'model_placed.json'])
    if not any('MATCH' in line and 'MISMATCH' not in line for line in out):
        FAILS.append('compare_saved is not MATCH')
    print('== 2 body_mech X3 re-derivation')
    M = json.load(open(model))
    C = json.load(open(comps))
    mech = json.load(open(os.path.join(HERE, 'body_mech_x3.json')))['X3']
    pads = [p for p in M['pads'] if p['ref'] == 'X3']
    ext = [min(p['x'] - p['w'] / 2 for p in pads), min(p['y'] - p['h'] / 2 for p in pads),
           max(p['x'] + p['w'] / 2 for p in pads), max(p['y'] + p['h'] / 2 for p in pads)]
    cx = [c for c in C['comps'] if c['ref'] == 'X3']
    e = max(abs(a - b) for a, b in zip(ext, mech['pad_ext']))
    print('  saved X3 pad extent %s vs body_mech_x3 %s: max diff %.4f; comps X3 %s; comps mech X3 rot %s' % (
        [round(v, 4) for v in ext], mech['pad_ext'], e, cx, C['mech'].get('X3', {}).get('rot')))
    if len(pads) != 14 or e > 0.002:
        FAILS.append('saved X3 pad extent differs from body_mech_x3.json')
    if len(cx) != 1 or (cx[0]['layer'], float(cx[0]['rot']), cx[0]['pattern']) != ('BOTTOM', 270.0, 'DM3D-SF'):
        FAILS.append('SAVED_COMPS X3 is not BOTTOM / 270 / DM3D-SF')
    if C['mech'].get('X3') != mech:
        FAILS.append('SAVED_COMPS was not built with body_mech_x3.json')
    rc, out = run('3 gates_x3.py on the saved board', ['gates_x3.py', model, comps])
    if rc != 0:
        FAILS.append('gates_x3 on the saved board: exit %d' % rc)
    rc, out = run('4 release_body_gate verdict', [os.path.join('..', 'mount_fix', 'holeC', 'relgate_plan.py'), model, comps])
    if rc != 0 or not any('BODY_GATE PASS' in line for line in out):
        FAILS.append('release_body_gate verdict is not PASS')
    print('\nPOST_APPLY: %s %s' % ('PASS' if not FAILS else 'FAIL', FAILS))
    sys.exit(1 if FAILS else 0)


if __name__ == '__main__':
    main()
