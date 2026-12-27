"""SI/PI study of a four-layer Asar, step 1: facts measured from the Rev 4 router model (board 4a2e0821).

Reads ../rev4_model.json (board-relative mm, origin lower-left). Writes measure.json and prints the tables used in
report.md. Read-only; nothing under Rev_4 is touched.

    python -B measure.py
"""
import json, math, collections, os, heapq

HERE = os.path.dirname(os.path.abspath(__file__))
M = json.load(open(os.path.join(HERE, '..', 'rev4_model.json')))
PADS, TR, VIAS = M['pads'], M['tracks'], M['vias']
REF6 = {'Top Layer': 'GND(L2)', 'L3-SIG': 'GND(L2)', 'L4-SIG': 'VCC3V3(L5)', 'Bottom Layer': 'VCC3V3(L5)'}
OUT = {}


def seglen(t):
    return math.hypot(t['x2'] - t['x1'], t['y2'] - t['y1'])


def pads_of(ref):
    return [p for p in PADS if p['ref'] == ref]


# ---------------------------------------------------------------- 1. U1 power balls and the VCC1V0 path
u1 = pads_of('U1')
cx = sum(p['x'] for p in u1) / len(u1); cy = sum(p['y'] for p in u1) / len(u1)
v1 = [p for p in u1 if p['net'] == 'VCC1V0']
OUT['u1_centre'] = (round(cx, 3), round(cy, 3))
OUT['u1_vcc1v0_balls'] = [(round(p['x'], 3), round(p['y'], 3)) for p in v1]
u7 = pads_of('U7')
u7v1 = [p for p in u7 if p['net'] == 'VCC1V0']
c84 = [p for p in pads_of('C84') if p['net'] == 'VCC1V0'][0]
l3o = [p for p in pads_of('L3') if p['net'] == 'VCC1V0'][0]
print('U1 centre (%.2f, %.2f); VCC1V0 balls:' % (cx, cy), OUT['u1_vcc1v0_balls'])
print('U7 VCC1V0 pad(s) (sense pin):', [(p['pad'], p['x'], p['y']) for p in u7v1], ' L3 out pad (%.2f, %.2f)  C84 (%.2f, %.2f)'
      % (l3o['x'], l3o['y'], c84['x'], c84['y']))
bc = (sum(p['x'] for p in v1) / len(v1), sum(p['y'] for p in v1) / len(v1))

# copper graph of VCC1V0: nodes = track ends, via centres, pad centres; edges = tracks (R = rho L / (w t)),
# vias (small R), pads joined to coincident track ends / vias.
RHO = 1.72e-8  # ohm m, 20 C


def net_graph(net, t_out=0.035e-3, t_in=0.0175e-3):
    nodes = {}
    def nid(x, y, layer):
        k = (round(x, 3), round(y, 3), layer)
        nodes.setdefault(k, len(nodes)); return nodes[k]
    E = collections.defaultdict(list)
    def add(a, b, r, L, lay):
        E[a].append((b, r, L, lay)); E[b].append((a, r, L, lay))
    for t in TR:
        if t['net'] != net: continue
        th = t_out if t['layer'] in ('Top Layer', 'Bottom Layer') else t_in
        L = seglen(t)
        r = RHO * L * 1e-3 / (t['w'] * 1e-3 * th)
        add(nid(t['x1'], t['y1'], t['layer']), nid(t['x2'], t['y2'], t['layer']), r, L, t['layer'])
    for v in VIAS:
        if v['net'] != net: continue
        sp = v['span']
        for a, b in zip(sp[:-1], sp[1:]):
            add(nid(v['x'], v['y'], a), nid(v['x'], v['y'], b), 0.3e-3, 0.0, 'via')
    # pads: connect pad centre to every node of the same layer inside the pad box
    keys = list(nodes.keys())
    padn = {}
    for p in PADS:
        if p['net'] != net: continue
        for lay in p['layers'] if p['layers'] != ['Multi-Layer'] else ['Top Layer', 'Bottom Layer']:
            a = nid(p['x'], p['y'], lay)
            padn[(p['ref'], p['pad'], lay)] = a
            for k in keys:
                if k[2] == lay and abs(k[0] - p['x']) <= p['w'] / 2 + 0.01 and abs(k[1] - p['y']) <= p['h'] / 2 + 0.01:
                    add(a, nodes[k], 0.0, 0.0, 'pad')
    return nodes, E, padn


def dijkstra(E, src, weight=1):
    d = {src: 0.0}; q = [(0.0, src)]; prev = {}
    while q:
        dd, a = heapq.heappop(q)
        if dd > d.get(a, 1e9): continue
        for b, r, L, lay in E[a]:
            w = (r, L)[weight]
            nd = dd + w
            if nd < d.get(b, 1e9):
                d[b] = nd; prev[b] = (a, L, lay); heapq.heappush(q, (nd, b))
    return d, prev


nodes, E, padn = net_graph('VCC1V0')
src = padn.get(('C84', [p['pad'] for p in pads_of('C84') if p['net'] == 'VCC1V0'][0], 'Bottom Layer'))
dR, _ = dijkstra(E, src, 0)
dL, prevL = dijkstra(E, src, 1)
rows = []
for p in v1:
    k = padn[('U1', p['pad'], 'Top Layer')]
    # length by layer along the shortest-length path
    bylay = collections.Counter(); a = k
    while a in prevL:
        b, L, lay = prevL[a]; bylay[lay] += L; a = b
    rows.append({'ball': p['pad'], 'x': p['x'], 'y': p['y'], 'path_mm': round(dL.get(k, -1), 2),
                 'R_tracks_mohm': round(1e3 * dR.get(k, -1), 2), 'by_layer': {l: round(v, 2) for l, v in bylay.items()}})
OUT['vcc1v0_paths_from_C84'] = rows
print('\nVCC1V0 copper path C84 -> U1 balls (Rev 4 TRACKS only; the V1_MID Bottom fill is not in the model):')
for r in rows: print('  ball %-4s path %6.2f mm  R(tracks, 1 oz outer / 0.5 oz inner, 20 C) %6.2f mOhm  %s' % (r['ball'], r['path_mm'], r['R_tracks_mohm'], r['by_layer']))
OUT['vcc1v0_straight_C84_to_ballcentroid_mm'] = round(math.hypot(bc[0] - c84['x'], bc[1] - c84['y']), 2)
OUT['vcc1v0_manhattan_C84_to_ballcentroid_mm'] = round(abs(bc[0] - c84['x']) + abs(bc[1] - c84['y']), 2)
print('  straight line C84 -> VCC1V0 ball centroid (%.2f, %.2f): %.2f mm, Manhattan %.2f mm' % (bc[0], bc[1], OUT['vcc1v0_straight_C84_to_ballcentroid_mm'], OUT['vcc1v0_manhattan_C84_to_ballcentroid_mm']))
vl = collections.Counter(); vw = collections.defaultdict(list)
for t in TR:
    if t['net'] == 'VCC1V0': vl[t['layer']] += seglen(t); vw[t['layer']].append(t['w'])
OUT['vcc1v0_track_len_by_layer'] = {k: round(v, 2) for k, v in vl.items()}
print('  VCC1V0 track length by layer:', {k: '%.1f mm, w %.2f-%.2f' % (v, min(vw[k]), max(vw[k])) for k, v in vl.items()})
vv = collections.Counter('>'.join(v['span']) for v in VIAS if v['net'] == 'VCC1V0')
print('  VCC1V0 vias:', dict(vv))

# ---------------------------------------------------------------- 2. power nets: lengths by layer (they all move in 4L)
print('\nPower nets, track length by layer in Rev 4 (all must move to Top/Bottom in A4, or to L3/Bottom in C4):')
for net in ('VCC1V0', 'VCC1V8', 'VCCADC', 'VU', 'VBATT', 'USB5V0', 'VCC3V3', 'FT-VCORE', 'FT-VPHY', 'FT-VPLL'):
    c = collections.Counter(); ws = collections.defaultdict(list)
    for t in TR:
        if t['net'] == net: c[t['layer']] += seglen(t); ws[t['layer']].append(t['w'])
    npads = sum(1 for p in PADS if p['net'] == net)
    OUT.setdefault('power_nets', {})[net] = {'pads': npads, 'len': {k: round(v, 1) for k, v in c.items()}}
    print('  %-9s pads %3d  ' % (net, npads) + '  '.join('%s %.1f mm (w %.2f-%.2f)' % (k.split()[0], v, min(ws[k]), max(ws[k])) for k, v in sorted(c.items())))

# ---------------------------------------------------------------- 3. SDRAM nets: layers, vias, reference changes
sd = sorted({p['net'] for p in PADS if p['ref'] == 'U3' and p['net'] and p['net'] not in ('GND', 'VCC3V3')})
sd_all = set(sd)
for p in PADS:
    if p['ref'].startswith('R') and p['net'] in sd_all:
        for q in PADS:
            if q['ref'] == p['ref'] and q['net'] != p['net']: sd_all.add(q['net'])
sd_all = sorted(sd_all)
print('\nSDRAM nets (%d incl. the U1-side halves of the 22 ohm DQ resistors):' % len(sd_all))
tab = []
for net in sd_all:
    c = collections.Counter(); refs = set()
    for t in TR:
        if t['net'] == net: c[t['layer']] += seglen(t); refs.add(REF6[t['layer']])
    vs = collections.Counter('>'.join(s[:1] + s[-1:]) for s in (v['span'] for v in VIAS if v['net'] == net))
    nv = sum(1 for v in VIAS if v['net'] == net)
    tab.append({'net': net, 'len': {k: round(v, 2) for k, v in c.items()}, 'total': round(sum(c.values()), 2), 'vias': nv,
                'refs': sorted(refs), 'inner_mm': round(c['L3-SIG'] + c['L4-SIG'], 2)})
OUT['sdram'] = tab
both = [r for r in tab if len(r['refs']) == 2]
inner = sum(r['inner_mm'] for r in tab); tot = sum(r['total'] for r in tab)
print('  nets %d, total %.0f mm, of it on L3/L4 %.0f mm (%.0f %%); nets referenced to BOTH GND(L2) and VCC3V3(L5) in Rev 4: %d'
      % (len(tab), tot, inner, 100 * inner / tot, len(both)))
for r in tab:
    if r['net'].startswith('D') or r['net'].startswith('SDRAM-D') or r['net'] in ('SDRAM-CLK',):
        print('    %-10s total %5.1f mm  vias %2d  refs %-22s %s' % (r['net'], r['total'], r['vias'], '+'.join(r['refs']), r['len']))

# ---------------------------------------------------------------- 4. USB pair
print('\nUSB pair segments:')
usb = [t for t in TR if t['net'] in ('USB_D_P', 'USB_D_N')]
for t in usb:
    pass
ul = collections.Counter((t['net'], t['layer'], t['w']) for t in usb)
for k, v in sorted(ul.items()): print('  %s %s w %.4f: %d segments' % (k[0], k[1], k[2], v))
for net in ('USB_D_P', 'USB_D_N'):
    print('  %s length %.2f mm, vias %d' % (net, sum(seglen(t) for t in usb if t['net'] == net), sum(1 for v in VIAS if v['net'] == net)))


def par_gap(a, b):
    """edge gap of two parallel axis-aligned or 45-degree segments if they overlap in projection, else None"""
    ax, ay = a['x2'] - a['x1'], a['y2'] - a['y1']; bx, by = b['x2'] - b['x1'], b['y2'] - b['y1']
    la, lb = math.hypot(ax, ay), math.hypot(bx, by)
    if la < 1e-6 or lb < 1e-6: return None
    ux, uy = ax / la, ay / la
    if abs(ux * by - uy * bx) / lb > 0.02: return None
    nx_, ny_ = -uy, ux
    d = abs((b['x1'] - a['x1']) * nx_ + (b['y1'] - a['y1']) * ny_)
    p1 = (b['x1'] - a['x1']) * ux + (b['y1'] - a['y1']) * uy; p2 = (b['x2'] - a['x1']) * ux + (b['y2'] - a['y1']) * uy
    ov = min(la, max(p1, p2)) - max(0, min(p1, p2))
    if ov <= 0.05: return None
    return d - (a['w'] + b['w']) / 2, ov


gaps = collections.Counter()
for a in usb:
    if a['net'] != 'USB_D_P': continue
    for b in usb:
        if b['net'] != 'USB_D_N' or b['layer'] != a['layer']: continue
        g = par_gap(a, b)
        if g and g[0] < 0.5: gaps[(a['layer'], round(g[0], 3), a['w'])] += g[1]
OUT['usb_coupled'] = {'%s gap %.3f w %.3f' % k: round(v, 2) for k, v in gaps.items()}
print('  coupled length by (layer, edge gap, width):', OUT['usb_coupled'])

# ---------------------------------------------------------------- 5. switch nodes and what lies next to / under them
SW = ['PWR_SW', 'PWR_SW1', 'PWR_SW2', 'PWR_SWAB3', 'PWR_SWCD3', 'NetL3_1']
print('\nSwitch nodes (all on Bottom in Rev 4): copper area and neighbours')
sens_prefix = ('AIN', 'ANALOG', 'NODE_P', 'VCCADC', 'GNDADC', 'AREF', 'PWR_FB', 'PWR_VC', 'PWR_PROG', 'PWR_CLPROG', 'FT-REF')
swinfo = {}
for net in SW:
    area = 0.0; boxes = []
    for p in PADS:
        if p['net'] == net:
            area += p['w'] * p['h']; boxes.append((p['x'] - p['w'] / 2, p['y'] - p['h'] / 2, p['x'] + p['w'] / 2, p['y'] + p['h'] / 2, p['layers'][0]))
    for t in TR:
        if t['net'] == net:
            area += seglen(t) * t['w']
            boxes.append((min(t['x1'], t['x2']) - t['w'] / 2, min(t['y1'], t['y2']) - t['w'] / 2, max(t['x1'], t['x2']) + t['w'] / 2, max(t['y1'], t['y2']) + t['w'] / 2, t['layer']))
    lays = sorted(set(b[4] for b in boxes))
    nv = sum(1 for v in VIAS if v['net'] == net)
    # Rev 4 signal tracks on L3/L4 (the layers that a 4L C4 must fold onto L3) inside the switch-node shadow + 0.3 mm
    near = collections.Counter()
    for t in TR:
        if t['layer'] not in ('L3-SIG', 'L4-SIG', 'Bottom Layer') or t['net'] in SW or t['net'] in ('GND',): continue
        for b in boxes:
            m = 0.3
            if (max(t['x1'], t['x2']) >= b[0] - m and min(t['x1'], t['x2']) <= b[2] + m and max(t['y1'], t['y2']) >= b[1] - m and min(t['y1'], t['y2']) <= b[3] + m):
                near[(t['layer'], t['net'])] += 1; break
    swinfo[net] = {'area_mm2': round(area, 2), 'layers': lays, 'vias': nv, 'neighbours_within_0.3mm': sorted('%s:%s' % k for k in near)}
    print('  %-9s area %5.2f mm2 layers %s vias %d' % (net, area, lays, nv))
    print('       Rev 4 tracks within 0.3 mm of its outline (L3/L4/Bottom):', sorted('%s:%s' % (k[0].split('-')[0], k[1]) for k in near))
OUT['switch_nodes'] = swinfo

# ---------------------------------------------------------------- 6. XADC and other sensitive nets
print('\nSensitive analog nets, track length by layer:')
for net in sorted({p['net'] for p in PADS if p['net'] and p['net'].startswith(sens_prefix)}):
    c = collections.Counter()
    for t in TR:
        if t['net'] == net: c[t['layer']] += seglen(t)
    nv = sum(1 for v in VIAS if v['net'] == net)
    OUT.setdefault('analog', {})[net] = {k: round(v, 2) for k, v in c.items()}
    print('  %-12s vias %2d  %s' % (net, nv, {k: round(v, 2) for k, v in c.items()}))

# ---------------------------------------------------------------- 7. layer-change sites of signal nets (stitching-cap demand)
sig_nets = {t['net'] for t in TR} - {'GND', 'VCC3V3', 'VCC1V0', 'VCC1V8', 'VU', 'VBATT', 'USB5V0', 'VCCADC'}
sites = collections.Counter()
for v in VIAS:
    if v['net'] in sig_nets:
        s = v['span']; sites['%s>%s' % (s[0], s[-1])] += 1
print('\nSignal-net via spans in Rev 4:', dict(sites))
# Rev 4 transitions between a GND-referenced layer (Top, L3) and a VCC3V3-referenced layer (L4, Bottom), per net:
# found by stacked chains: group vias of one net at one xy
stk = collections.defaultdict(set)
for v in VIAS:
    if v['net'] in sig_nets:
        for l in v['span']: stk[(v['net'], round(v['x'], 3), round(v['y'], 3))].add(l)
cross = 0; cross_sd = 0
for (net, x, y), ls in stk.items():
    g = ls & {'Top Layer', 'L3-SIG'}; p = ls & {'L4-SIG', 'Bottom Layer'}
    if g and p:
        cross += 1
        if net in sd_all: cross_sd += 1
OUT['rev4_gnd_to_vcc_ref_changes'] = {'all_signal_sites': cross, 'sdram_sites': cross_sd}
print('Rev 4 via sites where a signal goes from a GND-referenced layer (Top/L3) to a VCC3V3-referenced one (L4/Bottom): %d (SDRAM %d)' % (cross, cross_sd))
# bottom-side capacitors VCC3V3-GND (the stitching capacitors that exist): count and positions
dec = []
for ref in sorted({p['ref'] for p in PADS if p['ref'].startswith('C')}):
    ps = pads_of(ref)
    nets = {p['net'] for p in ps}
    if nets == {'GND', 'VCC3V3'}:
        dec.append((ref, ps[0]['layers'][0], round(sum(p['x'] for p in ps) / 2, 2), round(sum(p['y'] for p in ps) / 2, 2)))
OUT['vcc3v3_gnd_caps'] = dec
print('VCC3V3-GND capacitors: %d (Top %d, Bottom %d)' % (len(dec), sum(1 for d in dec if d[1] == 'Top Layer'), sum(1 for d in dec if d[1] == 'Bottom Layer')))
# distance from each Rev 4 SDRAM ref-change site to the nearest VCC3V3-GND capacitor
dd = []
for (net, x, y), ls in stk.items():
    if net in sd_all and (ls & {'Top Layer', 'L3-SIG'}) and (ls & {'L4-SIG', 'Bottom Layer'}):
        dd.append(min(math.hypot(x - d[2], y - d[3]) for d in dec))
if dd:
    dd.sort()
    OUT['sdram_refchange_to_cap_mm'] = {'n': len(dd), 'median': round(dd[len(dd) // 2], 2), 'max': round(dd[-1], 2)}
    print('  distance SDRAM ref-change site -> nearest VCC3V3-GND cap: median %.2f mm, max %.2f mm (n %d)' % (dd[len(dd) // 2], dd[-1], len(dd)))

# ---------------------------------------------------------------- 8. SDRAM by driver: U3-driven (DQ, fast read edge) vs FPGA-only
dq = [r for r in tab if r['net'].startswith('SDRAM-D') or (r['net'][0] == 'D' and r['net'][1:].isdigit())]
fp = [r for r in tab if r not in dq]
for name, grp in (('DQ (U3 drives reads, 0.3 ns raw / 0.54-1.06 ns with 22 ohm)', dq), ('address/control/clock (FPGA drives only)', fp)):
    tot = sum(r['total'] for r in grp); inn = sum(r['inner_mm'] for r in grp); nv = sum(r['vias'] for r in grp)
    OUT.setdefault('sdram_by_driver', {})[name] = {'nets': len(grp), 'total_mm': round(tot, 1), 'inner_mm': round(inn, 1), 'vias': nv}
    print('%-62s nets %2d, %5.1f mm, on L3/L4 %5.1f mm (%2.0f %%), vias %d' % (name, len(grp), tot, inn, 100 * inn / tot, nv))

# ---------------------------------------------------------------- 9. stitching-cap demand proxy for A4
# every Rev 4 SDRAM layer-change site (any span) is a place where an A4 route is likely to change between Top (GND ref)
# and Bottom (VCC3V3 ref); distance to the nearest VCC3V3-GND capacitor
sites = {}
for v in VIAS:
    if v['net'] in sd_all:
        sites[(v['net'], round(v['x'], 2), round(v['y'], 2))] = 1
far = []
for (net, x, y) in sites:
    d = min(math.hypot(x - c[2], y - c[3]) for c in dec)
    if d > 2.0: far.append((x, y, net, round(d, 2)))
# greedy 2 mm clusters
cl = []
for x, y, net, d in sorted(far):
    for c in cl:
        if math.hypot(x - c[0], y - c[1]) <= 2.0: c[2].append(net); break
    else: cl.append([x, y, [net]])
OUT['stitch_proxy'] = {'sdram_via_sites': len(sites), 'beyond_2mm_of_a_cap': len(far), 'clusters_2mm': [(round(c[0], 2), round(c[1], 2), sorted(set(c[2]))) for c in cl]}
print('\nSDRAM via sites in Rev 4: %d; more than 2 mm from any VCC3V3-GND capacitor: %d, in %d clusters (2 mm):' % (len(sites), len(far), len(cl)))
for c in cl: print('   (%.2f, %.2f) %s' % (c[0], c[1], sorted(set(c[2]))))

# ---------------------------------------------------------------- 10. A4 VCC1V0 island in the L3 VCC3V3 plane: split crossings (proxy)
# a 2 mm strip from C84 to the U1 core (y 9.7-11.7, x 6.7-21.5) and the 4.5 mm L4 jumper corridor
def crosses(t, y0, x0, x1):
    if (t['y1'] - y0) * (t['y2'] - y0) > 0 or t['y1'] == t['y2']: return False
    xc = t['x1'] + (y0 - t['y1']) * (t['x2'] - t['x1']) / (t['y2'] - t['y1'])
    return x0 <= xc <= x1
nc = collections.Counter()
for t in TR:
    if t['layer'] in ('Bottom Layer', 'L4-SIG') and t['net'] not in ('GND', 'VCC1V0', 'VCC3V3'):
        for yb in (9.7, 11.7):
            if crosses(t, yb, 6.7, 21.5): nc[(t['layer'], t['net'])] += 1
OUT['vcc1v0_island_crossings'] = {'tracks': sum(nc.values()), 'nets': sorted(set(k[1] for k in nc))}
print('\nRev 4 Bottom+L4 tracks crossing the edges of a 2 mm VCC1V0 strip (y 9.7-11.7, x 6.7-21.5): %d crossings, nets %s'
      % (sum(nc.values()), sorted(set(k[1] for k in nc))))

json.dump(OUT, open(os.path.join(HERE, 'measure.json'), 'w'), indent=1)
print('\nwrote measure.json')
