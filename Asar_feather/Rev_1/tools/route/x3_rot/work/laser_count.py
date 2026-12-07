"""Laser-via candidate count for the X3 turn, read-only (port of mount_fix/work/laser_count.py): the saved Rev 1
PcbDoc through Rev_1/tools/mark_microvias.py's own parser (read_stream + mark_stream build a copy in memory; nothing
is written) against the same classes counted in model_base.json and model_placed.json, and the plan arithmetic
(base - removed lasers + added lasers; R80's laser is moved by X3PlaceR1, so it keeps its marking and counts 0).
Prints the mark_microvias --expect number for the apply step.
    python -B work/laser_count.py"""
import collections
import json
import os
import sys

sys.dont_write_bytecode = True
HERE = os.path.dirname(os.path.abspath(__file__))
X3R = os.path.dirname(HERE)
TOOLS = os.path.normpath(os.path.join(X3R, '..', '..'))
sys.path.insert(0, TOOLS)
import mark_microvias as mm  # noqa: E402

PCB = os.path.normpath(os.path.join(TOOLS, '..', 'Asar_feather.PrjPcb', 'asar_feather.PcbDoc'))
STACK = ['Top Layer', 'L2-GND', 'L3-SIG', 'L4-SIG', 'L5-VCC3V3', 'Bottom Layer']
PAIRS = {frozenset(p) for p in (('Top Layer', 'L2-GND'), ('L2-GND', 'L3-SIG'), ('L4-SIG', 'L5-VCC3V3'),
                                 ('L5-VCC3V3', 'Bottom Layer'))}
SAVED = 1366


def is_laser(sp, size, hole):
    return frozenset((sp[0], sp[-1])) in PAIRS and len(sp) == 2 and \
        any(abs(size - a) < 1e-4 and abs(hole - b) < 1e-4 for a, b in mm.LASER)


def model_count(path):
    M = json.load(open(path))
    c = collections.Counter()
    for v in M['vias']:
        if is_laser(v['span'], v['size'], v['hole']):
            c[tuple(sorted((v['span'][0], v['span'][-1])))] += 1
    return c


def plan_span(v):
    return STACK[STACK.index(v['from']):STACK.index(v['to']) + 1]


assert os.path.dirname(os.path.abspath(mm.__file__)) == TOOLS and 'Rev_1' in PCB
_, cand, regular, counts = mm.mark_stream(mm.read_stream(PCB, 'Vias6/Data'))
print('saved Rev 1 board: %d laser candidates (%d still regular, %d already microvia)' % (cand, regular, cand - regular))
for pair in sorted(counts):
    print('  %-22s %d' % (mm.pair_label(pair), counts[pair]))
b = model_count(os.path.join(X3R, 'model_base.json'))
p = model_count(os.path.join(X3R, 'model_placed.json'))
plan = json.load(open(os.path.join(X3R, 'plan.json')))
rm = sum(is_laser(plan_span(v), v['size'], v['hole']) for v in plan['remove_vias'])
add = sum(is_laser(plan_span(v), v['size'], v['hole']) for v in plan['vias'])
print('model_base   %d  %s' % (sum(b.values()), dict(sorted(b.items()))))
print('model_placed %d  %s' % (sum(p.values()), dict(sorted(p.items()))))
arith = sum(b.values()) - rm + add
ok = cand == sum(b.values()) == SAVED and regular == 0
print('saved board count == model_base count == %d, none still regular: %s' % (SAVED, ok))
print('plan: %d lasers removed, %d added -> %d - %d + %d = %d; model_placed %d -> mark_microvias --expect %d' % (
    rm, add, sum(b.values()), rm, add, arith, sum(p.values()), sum(p.values())))
good = ok and arith == sum(p.values())
print('LASER COUNT: %s (expect %d)' % ('PASS' if good else 'FAIL', sum(p.values())))
sys.exit(0 if good else 1)
