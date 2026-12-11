s = open('cand.py').read()
s = s.replace("vias = [v for v in M['vias'] if BOT in v['span']]\n", """vias = [v for v in M['vias'] if BOT in v['span']]
VB = defaultdict(list)
for i, v in enumerate(vias):
    for gx in range(int(v['x']) - 2, int(v['x']) + 3):
        for gy in range(int(v['y']) - 2, int(v['y']) + 3):
            VB[(gx, gy)].append(i)
PB = defaultdict(list)
for p in others:
    for gx in range(int(p['x']) - 3, int(p['x']) + 4):
        for gy in range(int(p['y']) - 3, int(p['y']) + 4):
            PB[(gx, gy)].append(p)
# same-net Bottom anchor points for link-length estimate
ANCH = defaultdict(list)
for t in tracks:
    ANCH[t['net']].append(('t', t))
for v in vias:
    ANCH[v['net']].append(('v', v))
POWER = {'VCC1V0', 'VU', 'USB5V0', 'VBATT', 'VCC1V8', 'GND'}
""", 1)
s = s.replace("        for p in others:\n            if abs(p['x'] - px) > 3 or abs(p['y'] - py) > 3:\n                continue\n",
              "        for p in PB.get((int(px), int(py)), []):\n")
s = s.replace("        for i, v in enumerate(vias):\n            if abs(v['x'] - px) > 2 or abs(v['y'] - py) > 2:\n                continue\n",
              "        for i in VB.get((int(px), int(py)), []):\n            v = vias[i]\n")
s = s.replace("        keep += linked\n", """        keep += linked
        if not linked and net != 'VCC3V3':
            best = 99.0
            for k, o in ANCH[net]:
                d = (pt_seg(px, py, o['x1'], o['y1'], o['x2'], o['y2']) if k == 't' else math.hypot(o['x'] - px, o['y'] - py))
                best = min(best, d)
            link += best
""")
s = s.replace("    bad_p, rip_t, rip_v, tv_in, keep = [], set(), set(), [], 0\n", "    bad_p, rip_t, rip_v, tv_in, keep, link = [], set(), set(), [], 0, 0.0\n")
s = s.replace("return dict(bad_pads=sorted(set(bad_p)), rip_t=len(rip_t),", "return dict(link=link, pw=sum(1 for i in rip_t if tracks[i]['net'] in POWER), bad_pads=sorted(set(bad_p)), rip_t=len(rip_t),")
s = s.replace("res.append((s['rip_t'] + 2 * s['rip_v'] - s['linked'], ox, oy, rot, s))",
              "res.append((s['rip_t'] + 4 * s['pw'] + 2 * s['rip_v'] - s['linked'] + 0.5 * s['link'], ox, oy, rot, s))")
s = s.replace("print('cost %5.1f  centroid (%.3f, %.3f) rot %3d  rip tracks %d vias %d  linked pads %d/%d  nets %s' % (\n            r[0], r[1], r[2], r[3], r[4]['rip_t'], r[4]['rip_v'], r[4]['linked'], len(off), r[4]['nets']))",
              "print('cost %5.1f  centroid (%.3f, %.3f) rot %3d  rip tracks %d (power %d) vias %d  linked pads %d/%d  link est %.2f mm  nets %s' % (\n            r[0], r[1], r[2], r[3], r[4]['rip_t'], r[4]['pw'], r[4]['rip_v'], r[4]['linked'], len(off), r[4]['link'], r[4]['nets']))")
open('cand.py', 'w', newline='').write(s)
