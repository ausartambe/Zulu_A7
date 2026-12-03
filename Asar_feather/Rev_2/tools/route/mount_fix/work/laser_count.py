"""Laser-via candidate count, read-only: the saved PcbDoc through tools/mark_microvias.py's own parser (read_stream +
mark_stream, which only builds a copy in memory; nothing is written), against the same classes counted in
model_base.json and model_placed.json. Proves the --expect number for the apply step.
    python -B work/laser_count.py"""
import collections
import json
import os
import sys

sys.dont_write_bytecode = True
HERE = os.path.dirname(os.path.abspath(__file__))
MF = os.path.dirname(HERE)
TOOLS = os.path.normpath(os.path.join(MF, '..', '..'))
sys.path.insert(0, TOOLS)
import mark_microvias as mm  # noqa: E402

PCB = os.path.normpath(os.path.join(TOOLS, '..', 'Asar_feather.PrjPcb', 'asar_feather.PcbDoc'))
PAIRS = {frozenset(p) for p in (('Top Layer', 'L2-GND'), ('L2-GND', 'L3-SIG'), ('L4-SIG', 'L5-VCC3V3'),
                                 ('L5-VCC3V3', 'Bottom Layer'))}


def model_count(path):
    M = json.load(open(path))
    c = collections.Counter()
    for v in M['vias']:
        sp = frozenset((v['span'][0], v['span'][-1]))
        if sp in PAIRS and any(abs(v['size'] - a) < 1e-4 and abs(v['hole'] - b) < 1e-4 for a, b in mm.LASER):
            c[tuple(sorted(sp))] += 1
    return c


_, cand, regular, counts = mm.mark_stream(mm.read_stream(PCB, 'Vias6/Data'))
print('saved board %s: %d laser candidates (%d still regular, %d already microvia)' % (os.path.basename(PCB), cand,
                                                                                    regular, cand - regular))
for pair in sorted(counts):
    print('  %-22s %d' % (mm.pair_label(pair), counts[pair]))
b = model_count(os.path.join(MF, 'model_base.json'))
p = model_count(os.path.join(MF, 'model_placed.json'))
print('model_base   %d  %s' % (sum(b.values()), dict(b)))
print('model_placed %d  %s' % (sum(p.values()), dict(p)))
ok = cand == sum(b.values())
print('saved board count == model_base count: %s; expected after the fix = %d (net %+d) -> mark_microvias --expect %d'
      % (ok, sum(p.values()), sum(p.values()) - sum(b.values()), sum(p.values())))
print('LASER COUNT: %s' % ('PASS' if ok and sum(p.values()) == 1354 else 'FAIL'))
sys.exit(0 if ok and sum(p.values()) == 1354 else 1)
