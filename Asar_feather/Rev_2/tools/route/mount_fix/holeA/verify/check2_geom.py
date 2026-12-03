"""Check 2 (geometry, my own measurement on exact KiCad pad polygons): Level 1 copper keepout at hole A, clearance of
every changed object to every other-net object on its layer (Rules6: 0.0762 general, SDRAM inner 0.10, SDRAM-CLK
inner 0.20, NPTH 0.25), hole-to-hole 0.24, board edge, solder-mask slivers (Rules6 expansions, sliver 0.10), via
types, via-in-pad, NO-PLUG tight rule for the new through via."""
import collections
import math

from geo import Cap, Poly, dist, point_dist, grow_poly_rect
import world as W

SDRAM = set('CAS# RAS# WE# CKE LDQM UDQM SDRAM-CS# SDRAM-CLK A0 A1 A2 A3 A4 A5 A6 A7 A8 A9 A10 A11 A12 BS0 BS1'.split())
SDRAM |= {'D%d' % i for i in range(16)} | {'SDRAM-D%d' % i for i in range(16)}
MASK_EXP = {'R130': 0.035, 'R133': 0.035, 'C3': 0.02, 'U2': 0.035, 'U1': 0.0, 'X3': 0.04}
DEF_MASK = 0.05
findings = []


def req(a, b, layer):
    r = 0.0762
    inner = layer in ('L3-SIG', 'L4-SIG')
    for o in (a, b):
        if inner and o.net == 'SDRAM-CLK':
            r = max(r, 0.2)
        elif inner and o.net in SDRAM:
            r = max(r, 0.1)
    return r


base, bholes, bvias = W.build(False)
after, aholes, avias = W.build(True)
edge = W.outline()
H = W.HOLE_A

# ---------- keepout ----------
print('== Level 1 keepout at hole A (2.54, 2.54): outer copper within r 3.2, nearest first')
for name, objs in (('BASE', base), ('AFTER', after)):
    for side in ('Top Layer', 'Bottom Layer'):
        near = []
        for o in objs:
            if o.layer != side:
                continue
            d = point_dist(H, o)
            if d < 3.2:
                near.append((round(d, 4), o.id, o.net))
        near.sort()
        print('  %s %s: %d within 3.2; nearest: %s' % (name, side, len(near), near[:6]))
        if name == 'AFTER':
            inside = [n for n in near if n[0] < 2.50]
            if inside:
                findings.append(('BLOCK', 'keepout', side, inside))
            m = near[0][0] if near else 99
            print('    -> min %.4f  (target > 2.50, prefer >= 2.60): %s' % (m, 'PASS' if m >= 2.5 else 'FAIL'))
# mask openings of the nearest Top pads
print('  mask openings (grown by 0.05) nearest to the hole, AFTER Top:')
mo = []
for o in after:
    if o.layer == 'Top Layer' and o.kind == 'pad':
        g = grow_poly_rect(o, MASK_EXP.get(o.ref, DEF_MASK)) if len(o.outline) == 4 else Poly(o.outline, o.holes, MASK_EXP.get(o.ref, DEF_MASK))
        mo.append((round(point_dist(H, g), 4), o.id))
mo.sort()
print('   ', mo[:4])

# ---------- clearance of changed objects ----------
print()
print('== clearance: every changed object vs every other object on its layer (AFTER)')
by_layer = collections.defaultdict(list)
for o in after:
    by_layer[o.layer].append(o)
worst = {}
shorts = []
for o in after:
    if not o.changed:
        continue
    for p in by_layer[o.layer]:
        if p is o:
            continue
        if p.changed and id(p) < id(o):
            continue            # each changed pair once
        if getattr(o, 'vi', -1) >= 0 and getattr(p, 'vi', -2) == getattr(o, 'vi', -1):
            continue
        r = req(o, p, o.layer)
        d = dist(o, p, cap=0.6)
        if d > 0.6:
            continue
        if p.net != o.net:
            key = o.id
            if key not in worst or d - r < worst[key][0] - worst[key][1]:
                worst[key] = (d, r, p.id)
            if d < r - 1e-6:
                findings.append(('BLOCK', 'clearance', o.id, p.id, round(d, 4), r))
        elif d < 1e-6 and o.net == p.net:
            pass
for k, (d, r, pid) in sorted(worst.items(), key=lambda kv: kv[1][0] - kv[1][1]):
    print('  %-75s min %.4f (rule %.4f) to %s' % (k[:75], d, r, pid))
print('  changed objects without any other-net object within 0.6:',
      sum(1 for o in after if o.changed and o.id not in worst))

# ---------- NPTH ----------
print()
print('== NPTH (Clearance_NPTH_Track 0.25): changed copper vs NPTH hole walls; whole-board minimum for reference')
npth = [h for h in aholes if h['kind'] == 'npth']
mins = []
for o in after:
    for h in npth:
        d = point_dist((h['x'], h['y']), o) - h['r']
        if d < 1.5:
            mins.append((round(d, 4), o.id, h['id'], o.changed))
mins.sort()
print('  whole-board nearest 3:', mins[:3])
ch = [m for m in mins if m[3]]
print('  changed nearest:', ch[:3])
for m in mins:
    if m[0] < 0.25 - 1e-6:
        findings.append(('BLOCK', 'npth', m))

# ---------- hole to hole ----------
print()
print('== hole-to-hole 0.24 (new via holes vs every drill; stacked microvias at one centre allowed if spans only share an end layer)')
hh = []
for h in aholes:
    if not h['changed'] or h['kind'] != 'via':
        continue
    for g in aholes:
        if g is h or (g['changed'] and g.get('vi', -1) < h.get('vi', -1) and g['kind'] == 'via'):
            continue
        c = math.hypot(h['x'] - g['x'], h['y'] - g['y'])
        e = c - h['r'] - g['r']
        if c < 1e-6:
            shared = [L for L in h['span'] if L in g['span']]
            ok = len(shared) == 0 or (len(shared) == 1 and (shared[0] in (h['span'][0], h['span'][-1])) and (shared[0] in (g['span'][0], g['span'][-1])))
            hh.append((0.0, h['id'], g['id'], 'stacked ' + ('OK' if ok else 'OVERLAP')))
            if not ok:
                findings.append(('BLOCK', 'stack overlap', h['id'], g['id']))
            continue
        if e < 0.6:
            hh.append((round(e, 4), h['id'], g['id'], ''))
            if e < 0.24 - 1e-6:
                findings.append(('BLOCK', 'hole2hole', h['id'], g['id'], round(e, 4)))
hh.sort()
for x in [x for x in hh if x[3]]:
    print('  ', x)
seen=set()
for x in [x for x in hh if not x[3]]:
    k=x[1].split(' 0.')[0]
    if k in seen: continue
    seen.add(k); print('   nearest non-stacked for', x)

# ---------- board edge ----------
print()
print('== board edge: changed copper vs outline; base board minimum for reference (no BoardOutlineClearance rule in Rules6)')
def edist(o):
    return min(dist(o, s, cap=3.0) for s in edge)
bmin = min((edist(o), o.id) for o in base if o.kind in ('track', 'via', 'pad') and o.bb[0] < 3 or o.bb[1] < 3 or o.bb[2] > 47.8 or o.bb[3] > 19.8)
print('  base board min copper-to-edge: %.4f %s' % bmin)
cm = sorted((round(edist(o), 4), o.id) for o in after if o.changed)
print('  changed min:', cm[:3])

# ---------- mask slivers ----------
print()
print('== solder-mask web (MinimumSolderMaskSliver 0.10) between moved pads\' openings and every Top opening')
def opening(o):
    e = MASK_EXP.get(o.ref, DEF_MASK)
    if len(o.outline) == 4:
        return grow_poly_rect(o, e)
    return Poly(o.outline, o.holes, e)
tops = [o for o in after if o.layer == 'Top Layer' and o.kind == 'pad']
ops = {id(o): opening(o) for o in tops}
webs = []
for o in tops:
    if not o.changed:
        continue
    for p in tops:
        if p is o or (p.changed and id(p) < id(o)):
            continue
        g = dist(ops[id(o)], ops[id(p)], cap=0.4)
        if g < 0.4:
            webs.append((round(g, 4), o.id, p.id))
            if 0 < g < 0.1 - 1e-6:
                findings.append(('BLOCK', 'mask sliver', o.id, p.id, round(g, 4)))
webs.sort()
for w in webs[:12]:
    print('  ', w)
# base webs of the same pads (reference)
print('  base webs of the same pads:')
btops = [o for o in base if o.layer == 'Top Layer' and o.kind == 'pad']
bops = {id(o): opening(o) for o in btops}
bw = []
for o in btops:
    if o.ref not in W.TF:
        continue
    for p in btops:
        if p is o:
            continue
        g = dist(bops[id(o)], bops[id(p)], cap=0.4)
        if g < 0.4:
            bw.append((round(g, 4), o.id, p.id))
bw.sort()
for w in bw[:8]:
    print('  ', w)

# ---------- vias: types, in-pad, NO-PLUG ----------
print()
print('== vias: types exist on the base board; via-in-pad; NO-PLUG tight rule for through vias')
types = collections.Counter((v['size'], v['hole'], v['span'][0], v['span'][-1]) for v in bvias)
for v in avias:
    if not v['changed']:
        continue
    t = (v['size'], v['hole'], v['span'][0], v['span'][-1])
    print('  NEW via %-13s (%.3f,%.3f) %.2f/%.2f %s-%s: type on board x%d' % (v['net'], v['x'], v['y'], v['size'], v['hole'],
                                                                         v['span'][0], v['span'][-1], types.get(t, 0)))
    if types.get(t, 0) == 0:
        findings.append(('BLOCK', 'via type not on board', t))
# in-pad: which SMD pads does each new via's outer land overlap?
smd = [o for o in after if o.kind == 'pad' and o.attr == 1]
def inpad(vlist, objs_smd, sel):
    res = []
    for v in vlist:
        if not sel(v):
            continue
        for L in (v['span'][0], v['span'][-1]):
            if L not in ('Top Layer', 'Bottom Layer'):
                continue
            land = Cap((v['x'], v['y']), (v['x'], v['y']), v['size'] / 2)
            for p in objs_smd:
                if p.layer != L:
                    continue
                d = dist(land, p, cap=0.2)
                if d <= 0:
                    centre_in = p.inside((v['x'], v['y']))
                    res.append((v, p, centre_in, d))
    return res
for v, p, ci, d in inpad(avias, smd, lambda v: v['changed']):
    print('  NEW via %s (%.3f,%.3f) %s-%s in/over pad %s (centre inside: %s)' % (v['net'], v['x'], v['y'], v['span'][0], v['span'][-1], p.id, ci))
    if v['span'] == W.STACK:
        findings.append(('BLOCK', 'through via in pad', v, p.id))
# base precedent: Top-L2 0.30/0.15 lasers in 0201 / LED0603 pads
bsmd = [o for o in base if o.kind == 'pad' and o.attr == 1]
prec = collections.Counter()
for v, p, ci, d in inpad(bvias, bsmd, lambda v: v['span'][0] == 'Top Layer' and v['span'][-1] == 'L2-GND'):
    fp = [f for f in W.K['fps'] if f['ref'] == p.ref][0]['fpid']
    if ci:
        prec[fp] += 1
print('  base precedent, Top-L2 laser centred inside an SMD pad, by footprint:', dict(prec))
# through vias (new) NO-PLUG tight: land to SMD copper >= 0.0762 and hole edge to SMD mask opening >= 0.10
for v in avias:
    if not v['changed'] or v['span'] != W.STACK:
        continue
    for L in ('Top Layer', 'Bottom Layer'):
        land = Cap((v['x'], v['y']), (v['x'], v['y']), v['size'] / 2)
        hole = Cap((v['x'], v['y']), (v['x'], v['y']), v['hole'] / 2)
        dl = min((dist(land, p, cap=2), p.id) for p in smd if p.layer == L)
        dm = min((dist(hole, opening(p), cap=2), p.id) for p in smd if p.layer == L)
        print('  NEW through via %s (%.3f,%.3f) %s: land-to-SMD-copper %.4f (%s) [>=0.0762], hole-to-mask-opening %.4f (%s) [>=0.10]' % (
            v['net'], v['x'], v['y'], L, dl[0], dl[1], dm[0], dm[1]))
        if dl[0] < 0.0762 or dm[0] < 0.10:
            findings.append(('BLOCK', 'NO-PLUG tight', v, L, dl, dm))
    # also vs PTH pads (mask opening of TH pads): report
print()
print('CHECK2 findings:', findings if findings else 'none')
