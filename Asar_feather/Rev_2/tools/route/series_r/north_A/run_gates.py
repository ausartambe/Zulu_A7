"""Run every gate on plan.json / model_placed.json and write gates.txt (stdout of each tool, verbatim).

    python run_gates.py
Reference model for the plan: model_parts.json (base, bits 0-7 re-netted, the 16 resistor pads, copper unchanged).
hole_gate.py adds the plan's vias to the model's but removes none, and needs from/to: it gets model_parts_hg.json
(model_parts with the plan's remove_vias taken out, from/to added)."""
import json
import os
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
TOOLS = os.path.normpath(os.path.join(HERE, '..', '..', '..'))
PY = sys.executable
REFS = ['R119', 'R120', 'R121', 'R122', 'R123', 'R124', 'R125', 'R126']


def run(title, args, out):
    p = subprocess.run([PY] + args, cwd=HERE, capture_output=True, text=True)
    txt = p.stdout + (p.stderr if p.returncode not in (0, 1) else '')
    out.append('=' * 100 + '\n$ python ' + ' '.join(os.path.relpath(a, HERE) if os.path.isabs(a) else a for a in args) +
               '\n' + txt.rstrip() + '\n[exit %d]\n' % p.returncode)
    print('%-28s exit %d  %s' % (title, p.returncode, (txt.strip().splitlines() or [''])[-1][:110]))
    return p.returncode


def main():
    M = json.load(open(os.path.join(HERE, 'model_parts.json')))
    P = json.load(open(os.path.join(HERE, 'plan.json')))
    gone = {(v['net'], round(v['x'], 3), round(v['y'], 3), v['from'], v['to']) for v in P['remove_vias']}
    M['vias'] = [v for v in M['vias'] if (v['net'], round(v['x'], 3), round(v['y'], 3), v['span'][0], v['span'][-1]) not in gone]
    for v in M['vias']:
        v['from'], v['to'] = v['span'][0], v['span'][-1]
    json.dump(M, open(os.path.join(HERE, 'model_parts_hg.json'), 'w'))   # hole_gate adds plan vias, removes none
    out = []
    t = os.path.join
    run('route_check 3 mil', [t(TOOLS, 'route_check.py'), 'plan.json', 'model_parts.json', '--clear', '0.0762'], out)
    run('hole_gate', [t(TOOLS, 'hole_gate.py'), 'plan.json', 'model_parts_hg.json'], out)
    run('vip_check', [t(TOOLS, 'route', 'thru_vip_noplug', 'vip_check.py'), 'model_parts.json', '--plan', 'plan.json'], out)
    run('vip_tight', [t(TOOLS, 'route', 'thru_vip_noplug', 'vip_tight.py'), 'model_parts.json', '--plan', 'plan.json'], out)
    run('newpad_gate', ['newpad_gate.py', 'model_placed.json'] + REFS, out)
    run('pad_gate', [t(TOOLS, 'pad_gate.py'), 'model_placed.json'] + REFS, out)
    run('body_check (--refs)', [t(TOOLS, 'body_check.py'), 'model_placed.json', '--comps', 'comps_with_parts.json',
                                '--refs', ','.join(REFS)], out)
    run('part_gate', ['part_gate.py', 'model_placed.json'], out)
    run('angle_gate', ['angle_gate.py', 'plan.json'], out)
    run('metrics', ['metrics.py', 'model_placed.json'], out)
    run('route_conn (placed)', [t(TOOLS, 'route_conn.py'), 'model_placed.json'], out)
    open(os.path.join(HERE, 'gates.txt'), 'w').write('\n'.join(out))


if __name__ == '__main__':
    main()
