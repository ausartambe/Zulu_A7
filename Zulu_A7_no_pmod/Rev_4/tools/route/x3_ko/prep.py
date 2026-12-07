"""no-PMOD Rev 4 (2026-12-03): X3 (3M 2908-05WB-MG) contact-spring slot keep-outs + the copper that breaks them.

    python tools/route/x3_ko/prep.py

Port of Fab B Rev 2's tools/route/x3_3m/prep/scripts/prep.py (master 39411a8) with the review's correction applied:
the slot boxes start at x 9.30 (3M's 405.06 pt datum puts the slot mouths at x 9.356; minus the 0.05 mm drawing
tolerance), not 9.45. X3 is already placed (8.90, 12.70) rot 90 Top on this board, so nothing moves.

Inputs (read-only):
  tools/route/x3_ko/base_model.json      board f13a8769 as tools/route_model.py reads it (a frozen copy of
                                         tools/route/release_gate/model.json, md5 117717d8; a release run rewrites that)
Outputs (this folder):
  keepouts.json        the 9 Top keep-out boxes Altium gets (X3STRIP + SLOT1-8) and the router-only G1/G2 rings
  conflicts.json       every Top object within 0.09 mm of a box (gap per box row) + G-ring / edge findings
  rip.json             {remove, remove_vias, tracks: [], vias: [], moves: []} relative to the board copper
  after_rip_noko.json  base - rip (pure board model)
  after_rip.json       after_rip_noko + the keep-outs as no-net pads (ref 'KO'): THE ROUTER START MODEL
  opens.json           open connections after the rip
Rules: no THROUGH via whose land overlaps an SMD pad (owner); new copper >= 0.40 mm from the V-scored edge; no Top
copper within 0.09 mm (Clearance rule) of a keep-out box; through vias >= 0.63 mm from G1/G2 (Rev 4 pass 3).
"""
import json
import math
import os
import sys
from collections import Counter, defaultdict

HERE = os.path.dirname(os.path.abspath(__file__))
TOOLS = os.path.dirname(os.path.dirname(HERE))
sys.path.insert(0, TOOLS)
import route_conn as C  # noqa: E402
import router as R  # noqa: E402
import prune_stubs as PS  # noqa: E402

BASE = os.path.join(TOOLS, 'route', 'x3_ko', 'base_model.json')   # frozen copy of release_gate/model.json (f13a8769, md5 117717d8); a release run rewrites release_gate/
BOARD_MD5 = 'f13a87691605f29b8f749591b8dc76ac'
STACK = R.STACK
X3_ORIGIN = (8.90, 12.70)               # rot 90, Top; footprint +Y (mouth) = board -X
PAD_Y = [10.76, 11.86, 12.96, 14.06, 15.16, 16.26, 17.36, 18.46]   # X3-1..8 centres (asserted against the model)
STRIP_BOARD = (3.50, 19.35, 16.30, 19.95)   # 3M sheet-3 prohibition area x 3.40..16.30; fill 0.10 east of G2
SLOT_HALF = 0.33                        # measured half-width 0.30 + 0.03 drawing tolerance
SLOT_X = (9.30, 12.95)                  # mouth 9.356 - 0.05; tip-cap apex 12.75 (+0.20 over-cover, as on Fab B)
SLOT2_X = (9.30, 13.35)                 # slot 2 (contact 2 sits 0.40 to the rear): apex 13.15
SLOT_GEOMETRY = ("TS-2197-02 sheet 2 (bottom view), on 3M's own rear datum y 405.06 pt (where the 12.90 REF, 13.90 REF "
                 "+ 1.30 and 14.20 / 15.20 dimensions start): each contact-spring slot is 0.60 mm wide (half 0.30), "
                 "centred on its contact, and runs from its mouth (spring-root) line at 355.80 pt = board x 9.356 to "
                 "the apex of its rounded inner (spring-tip) cap at 380.94 pt = board x 12.75 (slot 2: 13.15). Box = "
                 "x 9.30 (mouth - 0.05 drawing tolerance) .. 12.95 (slot 2 13.35), y = contact y +- 0.33. Fab B Rev 2's "
                 "released boxes started at 9.45 (403.92 pt shell line); its review corrected the datum.")
G_RING = 0.63
KO_RING = 0.54                          # router KO on L5: G pad grown 0.54, router keeps 0.09 -> >= 0.63
EDGE_MIN = 0.40
CLR = 0.09
W, H = 60.96, 25.4


def slot_boxes():
    out = []
    for k, y in enumerate(PAD_Y, 1):
        x0, x1 = SLOT2_X if k == 2 else SLOT_X
        out.append(('SLOT%d' % k, (x0, round(y - SLOT_HALF, 4), x1, round(y + SLOT_HALF, 4))))
    return out


def box_of(p):
    return (p['x'] - p['w'] / 2, p['y'] - p['h'] / 2, p['x'] + p['w'] / 2, p['y'] + p['h'] / 2)


def boxpad(b, ref='KO', pad='', layers=('Top Layer',)):
    return {'ref': ref, 'pad': pad, 'net': '', 'x': round((b[0] + b[2]) / 2, 4), 'y': round((b[1] + b[3]) / 2, 4),
            'shape': 'rect', 'w': round(b[2] - b[0], 4), 'h': round(b[3] - b[1], 4), 'layers': list(layers),
            'drill': 0.0, 'plated': False}


def grow(b, d):
    return (b[0] - d, b[1] - d, b[2] + d, b[3] + d)


def tseg(t):
    return (t['x1'], t['y1'], t['x2'], t['y2'])


def gap_pad_track(p, t):
    return C.pad_seg(p, tseg(t)) - t['w'] / 2


def gap_pad_via(p, v):
    return C.pad_point(p, v['x'], v['y']) - v['size'] / 2


def is_through(v):
    return v['span'][0] == 'Top Layer' and v['span'][-1] == 'Bottom Layer'


def vkind(v):
    if is_through(v):
        return 'through'
    return '%s-%s' % (v['span'][0].split('-')[0].replace(' Layer', ''), v['span'][-1].split('-')[0].replace(' Layer', ''))


def tdesc(t):
    return '%s %s w%.4f (%.4f,%.4f)-(%.4f,%.4f)' % (t['net'], t['layer'], t['w'], t['x1'], t['y1'], t['x2'], t['y2'])


def vdesc(v):
    return '%s (%.4f,%.4f) %s %.2f/%.2f' % (v['net'], v['x'], v['y'], vkind(v), v['size'], v['hole'])


def keepouts(x3):
    g1 = box_of(x3['G1'])
    g2 = box_of(x3['G2'])
    KO = [{'name': 'X3STRIP', 'box': STRIP_BOARD, 'layers': ['Top Layer'], 'board_keepout': True,
           'why': '3M pattern prohibition area (TS-2197-02 sheet 3, x 3.40..16.30), under the shell GND flange; the '
                  'fill starts 0.10 east of G2 so the 0.09 clearance rule does not hit G2'}]
    for n, b in slot_boxes():
        KO.append({'name': n, 'box': b, 'layers': ['Top Layer'], 'board_keepout': True,
                   'why': 'open contact-spring slot: no Top copper, no via with a Top land (a deflecting spring can '
                          'wear through the mask)'})
    for n, g in (('G1RING', g1), ('G2RING', g2)):
        KO.append({'name': n, 'box': tuple(round(c, 4) for c in grow(g, KO_RING)), 'layers': ['L5-VCC3V3'],
                   'board_keepout': False,
                   'why': 'router only: through vias >= %.2f mm from %s (load-bearing lock joint, solder wicking)'
                          % (G_RING, n[:2])})
    return KO, g1, g2


def main():
    import hashlib
    pcb = os.path.join(os.path.dirname(TOOLS), 'Imported zulu_a7.PrjPcb', 'Zulu_a7_no_pmod.PcbDoc')
    md5 = hashlib.md5(open(pcb, 'rb').read()).hexdigest()
    base = json.load(open(BASE))
    for v in base['vias']:
        v['span'] = list(v['span'])
    x3 = {p['pad']: p for p in base['pads'] if p['ref'] == 'X3'}
    assert sorted(x3) == sorted(['1', '2', '3', '4', '5', '6', '7', '8', 'G1', 'G2', 'G3', 'G4']), sorted(x3)
    for k, y in enumerate(PAD_Y, 1):
        assert abs(x3[str(k)]['y'] - y) < 1e-3, (k, x3[str(k)]['y'], y)
    KO, g1, g2 = keepouts(x3)
    json.dump({'_note': 'X3 keepouts (board frame, mm, x0 y0 x1 y1). board_keepout: true = the 9 Top keep-out fills '
               'NoPmodX3Keepout draws (Altium Clearance 0.09 mm applies to them). Router: no-net pads with ref KO in '
               'after_rip.json (EDGE 0.40). Judge: no Top copper within 0.09 mm of a board_keepout box; through vias '
               '>= 0.63 mm (land edge) from G1/G2.', 'slot_geometry': SLOT_GEOMETRY, 'keepouts': KO,
               'edge_min_mm': EDGE_MIN, 'g_ring_mm': G_RING, 'clearance_mm': CLR, 'g1': g1, 'g2': g2},
              open(os.path.join(HERE, 'keepouts.json'), 'w', newline='\n'), indent=1)

    T, V = base['tracks'], base['vias']
    rows = []                                   # one row per (object, box) within CLR
    rip_t, rip_v = set(), set()
    reasons_t, reasons_v = defaultdict(list), defaultdict(list)
    for k in KO:
        if not k['board_keepout']:
            continue
        kp = boxpad(k['box'])
        for i, t in enumerate(T):
            if t['layer'] == 'Top Layer':
                g = gap_pad_track(kp, t)
                if g < CLR - 1e-4:
                    rows.append({'box': k['name'], 'kind': 'track', 'obj': tdesc(t), 'net': t['net'], 'gap': round(g, 4)})
                    reasons_t[i].append('%.3f from %s' % (g, k['name']))
                    rip_t.add(i)
        for i, v in enumerate(V):
            if 'Top Layer' in v['span']:
                g = gap_pad_via(kp, v)
                if g < CLR - 1e-4:
                    rows.append({'box': k['name'], 'kind': 'via ' + vkind(v), 'obj': vdesc(v), 'net': v['net'],
                                 'gap': round(g, 4)})
                    reasons_v[i].append('%.3f from %s' % (g, k['name']))
                    rip_v.add(i)
        for p in base['pads']:
            if 'Top Layer' in p['layers'] and p['ref'] != 'X3':
                a, b = k['box'], box_of(p)          # pad bounding box (conservative for rounded pads)
                g = math.hypot(max(a[0] - b[2], b[0] - a[2], 0), max(a[1] - b[3], b[1] - a[3], 0))
                if g < CLR - 1e-4:
                    rows.append({'box': k['name'], 'kind': 'pad', 'obj': '%s-%s' % (p['ref'], p['pad']), 'net': p['net'],
                                 'gap': round(g, 4)})
    n_obj = len(rip_t) + len(rip_v)
    # a ripped via takes its stack partners (same net, same point)
    partner = defaultdict(list)
    for i, v in enumerate(V):
        partner[(v['net'], round(v['x'], 4), round(v['y'], 4))].append(i)
    for i in list(rip_v):
        v = V[i]
        for j in partner[(v['net'], round(v['x'], 4), round(v['y'], 4))]:
            if j not in rip_v:
                rip_v.add(j)
                reasons_v[j].append('stack partner of %s' % vdesc(v))
    # independent audits of the base: through vias near G1/G2, through vias in SMD pads
    ring = []
    for gname, g in (('G1', g1), ('G2', g2)):
        gp = boxpad(g)
        for v in V:
            if is_through(v):
                d = gap_pad_via(gp, v)
                if d < G_RING - 1e-4:
                    ring.append('%s %.3f from %s' % (vdesc(v), d, gname))
    smd = [p for p in base['pads'] if not p['drill'] and p['layers']]
    thr_in_pad = []
    for v in V:
        if is_through(v):
            for p in smd:
                if set(p['layers']) & {'Top Layer', 'Bottom Layer'} and C.pad_point(p, v['x'], v['y']) < v['size'] / 2 - 1e-4:
                    thr_in_pad.append('%s in %s-%s' % (vdesc(v), p['ref'], p['pad']))
    rip = {'_meta': {'board': 'Zulu_a7_no_pmod.PcbDoc md5 %s' % md5, 'model': 'tools/route/x3_ko/base_model.json',
                     'apply_to': 'the board as it is (X3 already placed); match keys as emit_delta'},
           'remove': [T[i] for i in sorted(rip_t)], 'remove_vias': [V[i] for i in sorted(rip_v)],
           'tracks': [], 'vias': [], 'moves': []}
    json.dump(rip, open(os.path.join(HERE, 'rip.json'), 'w'), indent=1)
    ar = dict(base)
    ar['tracks'] = [t for i, t in enumerate(T) if i not in rip_t]
    ar['vias'] = [v for i, v in enumerate(V) if i not in rip_v]
    json.dump(ar, open(os.path.join(HERE, 'after_rip_noko.json'), 'w'))
    model = dict(ar)
    model['pads'] = ar['pads'] + [boxpad(k['box'], 'KO', k['name'], k['layers']) for k in KO]
    json.dump(model, open(os.path.join(HERE, 'after_rip.json'), 'w'))

    dt, dv, _, _ = PS.analyse(ar)
    isl_b = C.islands(base)
    isl = C.islands(ar)
    oc = C.open_count(isl)
    opens = []
    for net, gs in sorted(isl.items()):
        if len(gs) < 2:
            continue
        desc = []
        for g in gs:
            pads = ['%s-%s' % (ar['pads'][i]['ref'], ar['pads'][i]['pad']) for i in g['pads']]
            pts = [(ar['pads'][i]['x'], ar['pads'][i]['y']) for i in g['pads']]
            for i in g['tracks']:
                t = ar['tracks'][i]
                pts += [(t['x1'], t['y1']), (t['x2'], t['y2'])]
            for i in g['vias']:
                pts.append((ar['vias'][i]['x'], ar['vias'][i]['y']))
            xs, ys = [q[0] for q in pts], [q[1] for q in pts]
            desc.append({'pads': pads[:40], 'n_pads': len(pads), 'tracks': len(g['tracks']), 'vias': len(g['vias']),
                         'plane': g['plane'],
                         'bbox': [round(min(xs), 3), round(min(ys), 3), round(max(xs), 3), round(max(ys), 3)]})
        opens.append({'net': net, 'open_connections': len(gs) - 1, 'islands': desc})
    json.dump({'base_open': sum(C.open_count(isl_b).values()), 'after_rip_open': sum(oc.values()),
               'after_rip_open_by_net': oc, 'opens': opens}, open(os.path.join(HERE, 'opens.json'), 'w'), indent=1)
    summ = {'board_md5': md5, 'board_md5_expected': BOARD_MD5, 'objects_in_clearance': n_obj,
            'box_rows': len(rows), 'rows_by_box': dict(sorted(Counter(r['box'] for r in rows).items())),
            'rip_tracks': len(rip_t), 'rip_vias': len(rip_v), 'rip_through_vias': sum(1 for i in rip_v if is_through(V[i])),
            'rip_by_net': dict(sorted(Counter([T[i]['net'] for i in rip_t] + [V[i]['net'] for i in rip_v]).items())),
            'dead_after_rip': {'tracks': len(dt), 'vias': len(dv)},
            'base_through_vias_lt_0.63_from_G1G2': ring, 'base_through_vias_in_smd_pads': thr_in_pad}
    json.dump({'summary': summ, 'rows': sorted(rows, key=lambda r: (r['box'], r['gap'])),
               'rip_reasons': {'tracks': {tdesc(T[i]): reasons_t[i] for i in sorted(rip_t)},
                               'vias': {vdesc(V[i]): reasons_v[i] for i in sorted(rip_v)}},
               'dead_after_rip': {'tracks': dt, 'vias': dv}},
              open(os.path.join(HERE, 'conflicts.json'), 'w'), indent=1)
    print(json.dumps(summ, indent=1))
    for r in sorted(rows, key=lambda r: (r['box'], r['gap'])):
        print('  %-8s %-14s gap %+.3f  %s' % (r['box'], r['kind'], r['gap'], r['obj']))
    print('opens after rip: %d on %d nets: %s' % (sum(oc.values()), len(oc), dict(oc)))


if __name__ == '__main__':
    main()
