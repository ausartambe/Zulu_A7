"""tools/release_body_gate.py's verdict on a MODEL instead of a saved PcbDoc (same code path from body_check, same
EXEMPT list, same FAIL/WARN split), so the plan is judged before Altium touches the board. Read-only.

    python -B relgate_plan.py MODEL.json COMPS.json [gap]

Rev 1 copy of Rev_2/tools/route/mount_fix/holeC/relgate_plan.py (same depth: T = Rev_1/tools, whose body_check.py and
release_body_gate.py are byte-identical to Rev 2's).
"""
import json
import os
import sys

sys.dont_write_bytecode = True
T = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), '../../..'))
sys.path.insert(0, T)
import body_check  # noqa: E402
import release_body_gate as RG  # noqa: E402

M, D = json.load(open(sys.argv[1])), json.load(open(sys.argv[2]))
gap = float(sys.argv[3]) if len(sys.argv) > 3 else 0.10
fails, warns = list(body_check.mech_mismatch(D)), []
for c in D['comps']:
    p = c['pattern']
    if p in body_check.BODY or c['ref'] in D['mech'] or p in RG.EXEMPT or p in body_check.SPECIAL:
        continue
    fails.append('%s: footprint %s has no body model' % (c['ref'], p))
worst = {}
for r in body_check.check(body_check.build(M, D), None, gap):
    k = r[:4]
    if k not in worst or r[5] < worst[k][5]:
        worst[k] = r
for side, kind, a, b, pad, g in sorted(worst.values(), key=lambda r: r[5]):
    what = '%-6s %-13s %-10s %-10s %-4s %7.3f mm' % (side, kind, a, b, pad, g)
    (fails if g < 0 and kind != 'body_pad_max' else warns).append(what)
for f in fails:
    print('BODY GATE FAIL', f)
for w in warns:
    print('BODY GATE warn', w)
print('BODY GATE: %d fail, %d warn (gap %.2f mm) on %s + %s' % (len(fails), len(warns), gap,
                                                              os.path.basename(sys.argv[1]), os.path.basename(sys.argv[2])))
print('BODY_GATE PASS' if not fails else 'BODY_GATE FAIL')
sys.exit(1 if fails else 0)
