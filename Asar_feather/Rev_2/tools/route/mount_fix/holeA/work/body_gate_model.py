"""release_body_gate.gate() on a router MODEL + comps file instead of the saved PcbDoc (the delta is not saved yet).
Same classification: FAIL = body overlap (nominal or max), body over another part's pad, footprint without a body model,
connector mech mismatch; WARN = gaps under --gap and body_pad_max.
    python body_gate_model.py <model.json> <comps.json> [gap]"""
import json, os, sys
sys.dont_write_bytecode = True
TOOLS = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..', '..', '..'))
sys.path.insert(0, TOOLS)
import body_check  # noqa: E402
import release_body_gate as RBG  # noqa: E402
M, D = json.load(open(sys.argv[1])), json.load(open(sys.argv[2]))
gap = float(sys.argv[3]) if len(sys.argv) > 3 else 0.10
fails, warns = list(body_check.mech_mismatch(D)), []
for c in D['comps']:
    p = c['pattern']
    if p in body_check.BODY or c['ref'] in D['mech'] or p in RBG.EXEMPT or p in body_check.SPECIAL:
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
print('BODY GATE: %d fail, %d warn (gap %.2f mm) on %s' % (len(fails), len(warns), gap, os.path.basename(sys.argv[1])))
sys.exit(1 if fails else 0)
