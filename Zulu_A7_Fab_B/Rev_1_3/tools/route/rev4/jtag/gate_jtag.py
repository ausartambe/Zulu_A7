"""gate_jtag.py -- gate for the Fab B Rev 4 JTAG-row change (JP3 / JP4 into one 1x6 row beside X3, the bottom parts it
displaces moved, as no-PMOD Rev 4 2026-11-25).  Read-only on the project: every output goes to <out_dir>.

    python -B tools/route/rev4/jtag/gate_jtag.py <tag> <base_moved.json> <twin_plan.json> <spots.json> <out_dir>

  base_moved.json  from place_jtag.py: the CURRENT board (tools/route/illustration/base.json, PcbDoc e7c1957d) with only
                   the movers' pads relocated (JP3, JP4, C11, C12, C13, R34, R35) and the JP Bottom land in
                   "layer_wh".  The placement is derived back from these pads; placement.json beside it is
                   cross-checked when present.  KO keep-out pads (place_jtag's model.json) are stripped if present.
  twin_plan.json   copper delta on base_moved, emit format, "moves": [] (remove, remove_vias, tracks, vias).
  spots.json       {"hide_designators": ["X3", "R34", "JP3", "JP4"], "title": "ZULU A7 2.2"}; both REQUIRED once JP3 or
                   JP4 moves (FAIL otherwise), optional on a null run ({}).  Fix round 2026-12-11 (owner): the title is
                   out of scope of this step, so "title" = "ZULU A7 2.2" means UNCHANGED (the gate then proves the text,
                   anchor and box are untouched); "ZULU A7 2.7" (the plan-C re-lettering) is still accepted.
Exit 0 when every check is PASS or WARN, 1 on any FAIL (2 on bad arguments).  Outputs: gate.json (all numbers), gate.txt
(one line per check), the CLI outputs (route_check_official.txt, widthcheck.txt, judge.txt + judge/, prune.txt,
route_conn.txt, body_check.txt, body_check_current.txt), route_check_edge0.40.txt, result_model.json, comps_jtag.json,
base_moved_gate.json, base_moved_ko.json, sliver.txt, silk.txt, geom_cur.json, geom_res.json.

Built from Rev_3 ld6/gate_ld6.py (+ fix1 / final gates) with the CURRENT board = illustration/base.json (bb513e6c).
Checks (FAIL rule):
  inputs            CURRENT model md5 bb513e6c (FAIL), PcbDoc md5 e7c1957d (WARN), twin moves [] (FAIL), comps.json ==
                    the PcbDoc's Components6 (side / rotation / footprint of every part) (FAIL)
  placement         footprint model re-calibrated on the board (FAIL > 0.0002); every mover's pads are an Altium
                    placement (derived origin / rot / side re-placed within 0.0002) (FAIL); side unchanged, JP3 / JP4
                    TOP (FAIL); placement.json agrees (FAIL); moved JP3 / JP4 carry the 1.30 Bottom land (FAIL);
                    spec parts at no-PMOD sites agree with the no-PMOD board within 0.001 (FAIL); a moved part off
                    its TARGET site (WARN)
  base_moved        identical to CURRENT except the movers' pads (FAIL)
  route_check       official CLI, edge 0.30 (FAIL on rc != 0)
  route_check_0.40  in process, edge 0.40, SDRAM-D nets with the SDRAM rules, X3 keep-outs as obstacles (0.09), NEW
                    copper only (FAIL)
  widthcheck        CLI on the plan with the board's Width rules (FAIL on any violation)
  judge             Rev 4 copy of the rev2 judge vs CURRENT: emit problems, opens, drc_new, through via in an SMD pad,
                    more duplicate tracks / vias than CURRENT (FAIL)
  drc_sdram         in-process exact DRC with the SDRAM-D patch, result vs CURRENT: new (FAIL)
  prune_stubs       CLI and in process on the result: dead tracks / vias (FAIL)
  route_conn        CLI on the result: open connections (FAIL)
  bottom_land       Bottom copper of a JP pad's net that touches its 1.524 land but not the real 1.30 Bottom land (FAIL)
  ownership         SDRAM / USB nets touched (FAIL); new track on L2 / L5 (FAIL); added copper cluster touching no
                    pad, no kept copper and no own plane (FAIL); nets outside the expected list (WARN)
  sdram             every SDRAM net (U3 + series R119-R134, derived from the pads) has exactly CURRENT's copper (FAIL)
  jtag              header pin -> nearest existing net copper (branch) and net length change per JTAG net; a JTAG
                    header pin with no path (FAIL); TCK branch > 30 mm (WARN)
  via_types         new vias only 0.30/0.15 lasers on Top-L2, L2-L3, L4-L5, L5-Bot, 0.27/0.15 buried L3-L4,
                    0.35/0.20 through (FAIL)
  edge_new          new tracks / vias and the moved pads >= 0.40 from the board edge (FAIL)
  copper_margin     every moved pad (per-layer land) / new track / new via to other-net copper on a shared layer:
                    < clearance FAIL, < 0.10 WARN
  hole_hole         new vias and moved TH holes vs every hole sharing a layer (TH holes: every layer, any net) >= 0.24
                    (FAIL); disjoint-span pairs listed
  through_over_smd  no through-via land overlapping an SMD pad anywhere (FAIL); new tangent ones WARN
  via_in_smd_new    microvias newly inside an SMD pad (allowed; listed; WARN when not fully inside the pad)
  g_ring            through-via land edge >= 0.63 from X3 G1 / G2 copper: new ones (FAIL), old ones not worse (FAIL);
                    TH holes nearer than 0.63 listed (info: no-PMOD has the same JP4-1)
  keepouts          Top copper overlapping an X3 keep-out (PcbDoc fills + no-PMOD KEEP list) not on CURRENT (FAIL);
                    new Top copper within 0.09 of one (FAIL)
  usb               USB_D_P/N geometry hash, P = N lengths, min gap not below CURRENT (FAIL); no new via / void
                    through L2 within 0.10 of the pair (FAIL)
  lasers            counts after (Top-L2, L2-L3, L4-L5, L5-Bot), buried, through: the mark_microvias --expect number
  planeweb          L2 / L5 plane-net objects off the main pour not more than CURRENT (FAIL)
  relief            JP3-3 (L2) / JP4-3 (L5) thermal spokes (model): 0 FAIL, < 4 WARN; any other TH plane pad losing
                    spokes WARN
  body_check        CLI, comps with the movers' rotations, like for like with CURRENT: new overlap (< 0) FAIL, new
                    finding < 0.10 WARN (the release body gate's FAIL / WARN split)
  comp_clearance    movers' bodies to every other body on their side >= Altium Component Clearance (0.254; X2 0.05)
                    (FAIL); JP pad extents (no 3D body) listed
  sliver            mask webs with the board's Rules6 (JP Bottom land patched): any web < 0.10 FAIL; a moved pad's
                    opening merged with another net's opening (no dam) FAIL; new webs < 0.11 WARN
  silk              copper metric (the board's Silk To Solder Mask rule, CLEARANCETOEXPOSEDCOPPER: 0.254 to exposed
                    pad copper; the JP Bottom land at 1.30): a finding CURRENT does not have (FAIL); opening metric (pad
                    + Rules6 mask expansion, stricter; the released board carries 19 such findings at DRC 0): new
                    findings WARN; X2 labels 1V0 .. C11 >= 0.254 from every pad in BOTH metrics (FAIL); once JP3 / JP4
                    move: X3, R34, JP3, JP4 designators hidden and the title recorded, unchanged ZULU A7 2.2 (text, anchor
                    and box identical) or re-lettered 2.2 -> 2.7 at the same anchor (FAIL); a shown designator of a turned
                    bottom part (FAIL)
Clearances are measured with the JP pads at 1.524 on EVERY layer (route_check, judge, drc_sdram, route_check_0.40:
conservative on Bottom by 0.112, as no-PMOD routed them); the 1.30 Bottom land is used by the mask, silk, bottom_land,
copper_margin (per-layer) and relief checks.  On base_moved with the owner's placement and 1.524 Bottom lands the mask
model finds 7 Bottom webs < 0.10 (JP vs C11, C12, C13, C149, R35), the count no-PMOD's docs/jtag_top.md reports; 1.30
clears all 7.
"""
import argparse
import contextlib
import hashlib
import heapq
import io
import json
import math
import os
import subprocess
import sys
from collections import Counter, OrderedDict, defaultdict

sys.dont_write_bytecode = True
os.environ['PYTHONDONTWRITEBYTECODE'] = '1'
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, 'harness'))
import jtaglib as L  # noqa: E402

TOOLS = L.TOOLS
sys.path.insert(1, TOOLS)
import judge as J  # noqa: E402  (harness copy: TOOLS = Rev_4)
import route_conn as C  # noqa: E402
import router as R  # noqa: E402
import prune_stubs as PS  # noqa: E402
import compose_plan as CP  # noqa: E402
import body_check as BC  # noqa: E402
import silk_jtag as SK  # noqa: E402
import relief as RF  # noqa: E402

PY = sys.executable
STACK = R.STACK
W, H = 69.85, 25.4
EDGE_NEW = 0.40
AIM = 0.10
HOLE = 0.24
CC_RULE, CC_X2 = 0.254, 0.05
SS = 0.254


def run(cmd, out_txt):
    r = subprocess.run(cmd, cwd=TOOLS, capture_output=True, text=True, env=dict(os.environ, PYTHONDONTWRITEBYTECODE='1'))
    txt = r.stdout + (('\n[stderr]\n' + r.stderr) if r.stderr.strip() else '')
    open(out_txt, 'w', newline='\n').write(txt)
    return r.returncode, txt


def layers_of(k, o):
    if k == 'p':
        return set(J.pad_layers(o))
    if k == 't':
        return {o['layer']}
    return set(o['span'])


def near_box(a, b, d):
    return a[0] - d <= b[2] and b[0] - d <= a[2] and a[1] - d <= b[3] and b[1] - d <= a[3]


def edge_gap_pt(x, y, r):
    g = min(x - r, y - r, W - x - r, H - y - r)
    for cx, cy in ((0, 0), (W, 0), (0, H), (W, H)):
        if abs(x - cx) < 1.2 + r and abs(y - cy) < 1.2 + r:
            g = min(g, -1)
    return g


def edge_gap_pad(p):
    g = min(p['x'] - p['w'] / 2, p['y'] - p['h'] / 2, W - p['x'] - p['w'] / 2, H - p['y'] - p['h'] / 2)
    for cx, cy in ((0, 0), (W, 0), (0, H), (W, H)):
        if abs(p['x'] - cx) < 1.2 + p['w'] / 2 and abs(p['y'] - cy) < 1.2 + p['h'] / 2:
            g = min(g, -1)
    return g


def pt_rect(px, py, p):
    return math.hypot(max(abs(px - p['x']) - p['w'] / 2, 0), max(abs(py - p['y']) - p['h'] / 2, 0))


def via_pad_overlap(v, p):
    """>0: the via land overlaps the pad copper by that much; <=0: gap"""
    r = v['size'] / 2
    if C.pad_round(p):
        d = math.hypot(v['x'] - p['x'], v['y'] - p['y']) - min(p['w'], p['h']) / 2
    else:
        d = pt_rect(v['x'], v['y'], p)
    return r - d


def via_inside_margin(v, p):
    """>= 0: the via land lies fully inside the pad copper with this margin"""
    r = v['size'] / 2
    if C.pad_round(p):
        return min(p['w'], p['h']) / 2 - math.hypot(v['x'] - p['x'], v['y'] - p['y']) - r
    return min(p['w'] / 2 - abs(v['x'] - p['x']), p['h'] / 2 - abs(v['y'] - p['y'])) - r


def slot_gap(v, p):
    """real X1 shell slot 0.60 x 1.30 (long along y) vs a hole of diameter v['hole'] (gate3.py)"""
    yy = min(max(v['y'], p['y'] - 0.35), p['y'] + 0.35)
    return math.hypot(p['x'] - v['x'], yy - v['y']) - 0.30 - v['hole'] / 2


def box_gap(b, k, o):
    """gap from an axis box (x0, y0, x1, y1) to a copper object (pad / track / via), <= 0 when they overlap"""
    q = {'ref': 'BOX', 'pad': '', 'shape': 'rect', 'x': (b[0] + b[2]) / 2, 'y': (b[1] + b[3]) / 2, 'w': b[2] - b[0],
         'h': b[3] - b[1], 'net': '', 'layers': ['Top Layer'], 'drill': 0.0}
    return J.gap('p', q, k, o)


def multiset_diff(A, B, key):
    """items of A not matched in B (multiset)"""
    c = Counter(key(o) for o in B)
    out = []
    for o in A:
        k = key(o)
        if c[k] > 0:
            c[k] -= 1
        else:
            out.append(o)
    return out


class Gate:
    def __init__(self):
        self.checks = OrderedDict()

    def put(self, name, status, summary, **data):
        self.checks[name] = dict(status=status, summary=summary, **data)

    def verdict(self):
        st = [c['status'] for c in self.checks.values()]
        return 'FAIL' if 'FAIL' in st else 'PASS'


# ---------------------------------------------------------------------------------------------------- net graph
def branch_lengths(Res, kept_t, kept_v, net, start_key):
    """shortest copper path (mm, along tracks; vias / pad contacts 0) from pad start_key to the nearest EXISTING copper
    of the net (a kept track / via, or another pad of the net) -> (length, what was reached, path items) or None"""
    pads = [p for p in Res['pads'] if p['net'] == net]
    tracks = [t for t in Res['tracks'] if t['net'] == net]
    vias = [v for v in Res['vias'] if v['net'] == net]
    objs = [('p', p) for p in pads] + [('t', t) for t in tracks] + [('v', v) for v in vias]
    lay = [layers_of(k, o) for k, o in objs]
    bb = [J.bbox(k, o) for k, o in objs]
    adj = defaultdict(list)

    def link(a, b, w):
        adj[a].append((b, w))
        adj[b].append((a, w))

    def node(i, end=None):
        return (i, end)
    for i, (k, o) in enumerate(objs):
        if k == 't':
            link(node(i, 0), node(i, 1), L.tlen(o))

    def along(t, x, y):
        dx, dy = t['x2'] - t['x1'], t['y2'] - t['y1']
        LL = dx * dx + dy * dy
        s = 0.0 if LL == 0 else max(0.0, min(1.0, ((x - t['x1']) * dx + (y - t['y1']) * dy) / LL))
        n = math.sqrt(LL)
        return s * n, (1 - s) * n

    def attach_point(i, t, x, y, other):
        """connect node `other` to track i at the point of t nearest (x, y)"""
        a, b = along(t, x, y)
        link(other, node(i, 0), a)
        link(other, node(i, 1), b)
    for i in range(len(objs)):
        ki, oi = objs[i]
        for j in range(i + 1, len(objs)):
            kj, oj = objs[j]
            if not (lay[i] & lay[j]) or not near_box(bb[i], bb[j], 0.01):
                continue
            if J.gap(ki, oi, kj, oj) > 1e-4:
                continue
            if ki == 't' and kj == 't':
                done = False
                for (a, ta, ia), (b, tb, ib) in (((i, oi, 'i'), (j, oj, 'j')), ((j, oj, 'j'), (i, oi, 'i'))):
                    for e, (x, y) in enumerate(((ta['x1'], ta['y1']), (ta['x2'], ta['y2']))):
                        if C.seg_dist(tb['x1'], tb['y1'], tb['x2'], tb['y2'], x, y) <= tb['w'] / 2 + ta['w'] / 2 + 1e-4:
                            attach_point(b, tb, x, y, node(a, e))
                            done = True
                if not done:                      # crossing bodies: a junction node between them
                    jn = ('x', i, j)
                    attach_point(i, oi, (oj['x1'] + oj['x2']) / 2, (oj['y1'] + oj['y2']) / 2, jn)
                    attach_point(j, oj, (oi['x1'] + oi['x2']) / 2, (oi['y1'] + oi['y2']) / 2, jn)
                continue
            if ki == 't' or kj == 't':
                ti, t = (i, oi) if ki == 't' else (j, oj)
                xi, (kx, x) = (j, (kj, oj)) if ki == 't' else (i, (ki, oi))
                ends_in = [e for e, (px, py) in enumerate(((t['x1'], t['y1']), (t['x2'], t['y2'])))
                           if J.gap('t', dict(t, x1=px, y1=py, x2=px, y2=py), kx, x) <= 1e-4]
                if ends_in:
                    for e in ends_in:
                        link(node(xi), node(ti, e), 0.0)
                else:
                    attach_point(ti, t, x['x'], x['y'], node(xi))
                continue
            link(node(i), node(j), 0.0 if 'p' in (ki, kj) else math.hypot(oi['x'] - oj['x'], oi['y'] - oj['y']))
    start = [i for i, (k, o) in enumerate(objs) if k == 'p' and (o['ref'], o['pad']) == start_key]
    if not start:
        return None

    def existing(n):
        if n[0] == 'x':
            return existing((n[1], None)) or existing((n[2], None))
        k, o = objs[n[0]]
        if k == 'p':
            return (o['ref'], o['pad']) != start_key
        if k == 't':
            return kept_t[L.tk(o)] > 0
        return kept_v[L.vk(o)] > 0
    src = node(start[0])
    dist, prev = {src: 0.0}, {}
    hq = [(0.0, 0, src)]
    cnt = 1
    while hq:
        d, _, n = heapq.heappop(hq)
        if d > dist.get(n, 9e9) + 1e-12:
            continue
        if n != src and existing(n):
            path = []
            m = n
            while m in prev:
                path.append(m)
                m = prev[m]
            items = sorted({objs[x[0]][0] + str(x[0]) for x in path if x[0] != 'x'})
            k, o = objs[n[0]] if n[0] != 'x' else objs[n[1]]
            return round(d, 4), J.desc(k, o), len(items)
        for m, w in adj[n]:
            nd = d + w
            if nd < dist.get(m, 9e9) - 1e-12:
                dist[m] = nd
                prev[m] = n
                heapq.heappush(hq, (nd, cnt, m))
                cnt += 1
    return None


def main():
    ap = argparse.ArgumentParser(description='Fab B Rev 4 JTAG-row gate')
    ap.add_argument('tag')
    ap.add_argument('base_moved')
    ap.add_argument('twin')
    ap.add_argument('spots')
    ap.add_argument('out')
    a = ap.parse_args()
    out = os.path.abspath(a.out)
    os.makedirs(out, exist_ok=True)
    bn_path, twin_path, spots_path = os.path.abspath(a.base_moved), os.path.abspath(a.twin), os.path.abspath(a.spots)
    g = Gate()
    rep = OrderedDict(tag=a.tag, base_moved=bn_path, twin=twin_path, spots=spots_path)

    # ================================================================ inputs
    P = json.load(open(twin_path))
    Bc = json.load(open(L.CURRENT))
    Bn, nko = L.strip_ko(json.load(open(bn_path)))
    spots = json.load(open(spots_path))
    for M in (Bc, Bn):
        for v in M['vias']:
            v['span'] = L.span(v)
    for k in ('remove', 'remove_vias', 'tracks', 'vias'):
        P.setdefault(k, [])
    md = {'current_model': L.md5(L.CURRENT), 'pcb': L.md5(L.PCB), 'base_moved': L.md5(bn_path), 'twin': L.md5(twin_path),
          'spots': L.md5(spots_path)}
    bad = []
    if md['current_model'] != L.CURRENT_MD5:
        bad.append('CURRENT model md5 %s != %s' % (md['current_model'], L.CURRENT_MD5))
    if P.get('moves'):
        bad.append('twin plan has moves (must be [] on base_moved)')
    place = L.placements(L.PCB)
    D0 = json.load(open(L.COMPS))
    for c in D0['comps']:
        q = place.get(c['ref'])
        if q is None or q['layer'] != c['layer'] or q['pattern'] != c['pattern'] or \
                abs((q['rot'] - c['rot'] + 180) % 360 - 180) > 1e-3:
            bad.append('comps.json %s %s/%s/%s != Components6 %s' % (c['ref'], c['layer'], c['rot'], c['pattern'], q))
    if len(D0['comps']) != len(place):
        bad.append('comps.json has %d parts, Components6 %d' % (len(D0['comps']), len(place)))
    st = 'FAIL' if bad else ('WARN' if md['pcb'] != L.PCB_MD5 else 'PASS')
    g.put('inputs', st, 'current %s, pcb %s%s, base_moved %s%s, twin %s (%d+%d removed, %d+%d added), spots %s; comps.json == '
          'Components6 for %d parts' % (md['current_model'][:8], md['pcb'][:8], '' if md['pcb'] == L.PCB_MD5 else ' (NOT e7c1957d)',
                                        md['base_moved'][:8], ' (%d KO pads stripped)' % nko if nko else '', md['twin'][:8],
                                        len(P['remove']), len(P['remove_vias']), len(P['tracks']), len(P['vias']),
                                        md['spots'][:8], len(place)), md5=md, problems=bad)
    if bad:
        return finish(g, rep, out)
    bg_path = out + '/base_moved_gate.json'
    json.dump(Bn, open(bg_path, 'w', newline='\n'))

    # ================================================================ placement
    cal, LOC, place = L.calibrate(Bc)
    cur = {r: {k: place[r][k] for k in ('x', 'y', 'rot', 'layer')} for r in L.MOVERS}
    new = L.derive(Bn, LOC)
    probs, warns = [], []
    if cal['mismatches'] or cal['max_err_mm'] > 2e-4:
        probs.append('footprint model does not reproduce the board: %s' % cal['mismatches'][:4])
    bp = {(p['ref'], p['pad']): p for p in Bc['pads']}
    nb = {(p['ref'], p['pad']): p for p in Bn['pads']}
    for ref in L.MOVERS:
        n = new[ref]
        if n['err'] > 2e-4:
            probs.append('%s pads are no quarter-turn placement of its footprint (best error %.5f)' % (ref, n['err']))
        for q in L.place_pads(bp, LOC, ref, n['x'], n['y'], n['rot'], n['layer']):
            p = nb[(q['ref'], q['pad'])]
            if abs(p['x'] - q['x']) > 2e-4 or abs(p['y'] - q['y']) > 2e-4 or abs(p['w'] - q['w']) > 2e-4 or \
                    abs(p['h'] - q['h']) > 2e-4 or p['layers'] != q['layers'] or p['net'] != q['net']:
                probs.append('%s-%s in base_moved %s is not the Altium placement %s' % (
                    q['ref'], q['pad'], {k: p[k] for k in ('x', 'y', 'w', 'h', 'layers')}, {k: q[k] for k in ('x', 'y', 'w', 'h', 'layers')}))
        if n['layer'] != cur[ref]['layer']:
            probs.append('%s changes side %s -> %s (not modelled)' % (ref, cur[ref]['layer'], n['layer']))
    moved_refs = [r for r in L.MOVERS if abs(new[r]['x'] - cur[r]['x']) > 2e-4 or abs(new[r]['y'] - cur[r]['y']) > 2e-4
                  or new[r]['rot'] != cur[r]['rot']]
    row_moved = any(r in moved_refs for r in L.TH_MOVERS)
    lands = {}
    for k, p in nb.items():
        if p.get('layer_wh'):
            if k[0] not in L.TH_MOVERS or set(p['layer_wh']) != {'Bottom Layer'}:
                probs.append('layer_wh on %s-%s %s: only the JP3 / JP4 Bottom land is part of this change' % (k[0], k[1], p['layer_wh']))
            else:
                lands[k] = tuple(p['layer_wh']['Bottom Layer'])
    if row_moved:
        for k in [k for k in nb if k[0] in L.TH_MOVERS]:
            lw = lands.get(k)
            if not lw or abs(lw[0] - L.JP_BOTTOM_LAND) > 1e-4 or abs(lw[1] - L.JP_BOTTOM_LAND) > 1e-4:
                probs.append('%s-%s Bottom land %s, the change needs %.2f (local pad stack)' % (k[0], k[1], lw, L.JP_BOTTOM_LAND))
    pl_path = os.path.join(os.path.dirname(bn_path), 'placement.json')
    pl = json.load(open(pl_path)) if os.path.exists(pl_path) else None
    if pl:
        for ref in L.MOVERS:
            q, n = pl['new'][ref], new[ref]
            if abs(q['x'] - n['x']) > 2e-4 or abs(q['y'] - n['y']) > 2e-4 or q['rot'] != n['rot'] or q['layer'] != n['layer']:
                probs.append('placement.json %s %s != pads %s' % (ref, q, n))
    off_target = []
    for ref in moved_refs:
        t, n = L.TARGET[ref], new[ref]
        if abs(t['x'] - n['x']) > 1e-3 or abs(t['y'] - n['y']) > 1e-3 or t['rot'] != n['rot']:
            off_target.append('%s at (%.4f, %.4f) rot %.0f, target (%.4f, %.4f) rot %.0f' % (ref, n['x'], n['y'], n['rot'], t['x'], t['y'], t['rot']))
    if off_target:
        warns.append('moved parts off the owner\'s target sites: %s' % off_target)
    npc = L.nopmod_check(LOC, {r: new[r] for r in moved_refs})
    if npc['max_err_mm'] > 1e-3:
        probs.append('no-PMOD cross-check %.4f mm > 0.001' % npc['max_err_mm'])
    rep['placement'] = {'current': cur, 'new': new, 'moved': moved_refs, 'lands': {'%s-%s' % k: v for k, v in lands.items()},
                        'placement_json': pl_path if pl else None, 'calibration': {k: v for k, v in cal.items() if k != 'mismatches'},
                        'nopmod': {r: {k: v for k, v in x.items() if not k.endswith('_pads')} for r, x in npc['parts'].items()}}
    g.put('placement', 'FAIL' if probs else ('WARN' if warns else 'PASS'),
          'moved %s; %s; footprint model %d pads max %.5f; no-PMOD max %.5f%s' % (
              moved_refs or 'nothing', ', '.join('%s (%.4f, %.4f) r%.0f' % (r, new[r]['x'], new[r]['y'], new[r]['rot']) for r in moved_refs) or '-',
              cal['pads_checked'], cal['max_err_mm'], npc['max_err_mm'], ' (placement.json agrees)' if pl and not probs else ''),
          problems=probs, warnings=warns, jp_bottom_lands={'%s-%s' % k: v for k, v in sorted(lands.items())},
          jp_bottom_ring=sorted({round((v[0] - 1.016) / 2, 4) for v in lands.values()}))

    # ================================================================ base_moved == CURRENT but the movers' pads
    mover_keys = {k for k in bp if k[0] in L.MOVERS}
    other_c = Counter(L.pk(p) for p in Bc['pads'] if (p['ref'], p['pad']) not in mover_keys)
    other_n = Counter(L.pk(p) for p in Bn['pads'] if (p['ref'], p['pad']) not in mover_keys)
    probs = []
    if other_c != other_n:
        probs.append('pads other than the movers differ: %s' % list((other_c - other_n) + (other_n - other_c))[:6])
    if Counter(L.tk(t) for t in Bc['tracks']) != Counter(L.tk(t) for t in Bn['tracks']):
        probs.append('tracks differ from CURRENT')
    if Counter(L.vk(v) for v in Bc['vias']) != Counter(L.vk(v) for v in Bn['vias']):
        probs.append('vias differ from CURRENT')
    if Bc['board'] != Bn['board'] or Bc['planes'] != Bn['planes']:
        probs.append('board / planes differ')
    if sorted(k for k in nb if k[0] in L.MOVERS) != sorted(mover_keys):
        probs.append('mover pad set differs')
    for k in mover_keys:
        a_, b_ = bp[k], nb[k]
        if (a_['net'], a_['drill'], a_['shape'], a_['plated']) != (b_['net'], b_['drill'], b_['shape'], b_['plated']):
            probs.append('%s-%s net / drill / shape changed' % k)
    moved_pads = sorted('%s-%s' % k for k in mover_keys if (round(bp[k]['x'], 4), round(bp[k]['y'], 4), round(bp[k]['w'], 4),
                                                            round(bp[k]['h'], 4)) != (round(nb[k]['x'], 4), round(nb[k]['y'], 4),
                                                                                      round(nb[k]['w'], 4), round(nb[k]['h'], 4)))
    g.put('base_moved', 'FAIL' if probs else 'PASS', 'only the movers\' pads may differ from CURRENT; %d moved pads%s' % (
        len(moved_pads), ' (%s)' % ', '.join(moved_pads) if len(moved_pads) <= 8 else ''),
        problems=probs, moved_pads=moved_pads, counts=[len(Bn['pads']), len(Bn['tracks']), len(Bn['vias'])])

    # ================================================================ official CLIs
    rc, txt = run([PY, '-B', 'route_check.py', twin_path, bg_path], out + '/route_check_official.txt')
    tail = txt.strip().splitlines()[-3:]
    g.put('route_check', 'PASS' if rc == 0 else 'FAIL', 'official CLI, edge 0.30: ' + ' | '.join(tail), rc=rc)
    rc, txt = run([PY, '-B', 'widthcheck.py', L.PCB, twin_path, L.EXTRA_CLASSES], out + '/widthcheck.txt')
    tail = txt.strip().splitlines()[-1:]
    nbad = sum(1 for l in txt.splitlines() if l.startswith('WIDTH '))
    g.put('widthcheck', 'PASS' if rc == 0 and nbad == 0 and 'width violations 0 ' in txt else 'FAIL',
          ' | '.join(tail), rc=rc, violations=nbad)
    rc, txt = run([PY, '-B', L.HARNESS + '/judge.py', bg_path, L.CURRENT, twin_path, out + '/judge'], out + '/judge.txt')
    try:
        jo = json.load(open(out + '/judge/judge.json'))
    except (OSError, ValueError):
        g.put('judge', 'FAIL', 'judge did not run: rc %d %s' % (rc, txt[-400:]))
        return finish(g, rep, out)
    jres = os.path.join(out, 'judge', 'result.json')
    dup_t_cur = sum(c - 1 for c in Counter(J.tkey(t) for t in Bc['tracks']).values() if c > 1)
    dup_v_cur = sum(c - 1 for c in Counter(J.vkey(v) for v in Bc['vias']).values() if c > 1)
    jbad = []
    if rc != 0:
        jbad.append('judge rc %d' % rc)
    if jo['emit_problems']:
        jbad.append('emit problems %d' % len(jo['emit_problems']))
    if jo['open_exact']:
        jbad.append('open %d %s' % (jo['open_exact'], jo['open_nets_exact']))
    if jo['drc_new']:
        jbad.append('drc_new %d' % len(jo['drc_new']))
    if jo['through_via_in_smd_pad_result']:
        jbad.append('through via in SMD pad %d' % len(jo['through_via_in_smd_pad_result']))
    if jo['dup_tracks_result'] > dup_t_cur or jo['dup_vias_result'] > dup_v_cur:
        jbad.append('duplicates tracks %d (current %d), vias %d (current %d)' % (jo['dup_tracks_result'], dup_t_cur,
                                                                               jo['dup_vias_result'], dup_v_cur))
    g.put('judge', 'FAIL' if jbad else 'PASS', 'drc %s; drc_new %d, emit problems %d, open %d, through-in-SMD %d, dup t/v %d/%d (current %d/%d)' % (
        jo['drc_counts'], len(jo['drc_new']), len(jo['emit_problems']), jo['open_exact'],
        len(jo['through_via_in_smd_pad_result']), jo['dup_tracks_result'], jo['dup_vias_result'], dup_t_cur, dup_v_cur),
        problems=jbad + jo['drc_new'][:12], drc_new=jo['drc_new'][:60], emit_problems=jo['emit_problems'][:20],
        uvia_in_smd_pad_new=jo['uvia_in_smd_pad_new'], counts=jo['counts'])
    rc, txt = run([PY, '-B', 'prune_stubs.py', jres], out + '/prune.txt')
    ptail = txt.strip().splitlines()[-1:]
    rc2, txt2 = run([PY, '-B', 'route_conn.py', jres], out + '/route_conn.txt')
    ctail = txt2.strip().splitlines()[:2]

    # ================================================================ result model (compose_plan.apply), == judge's
    Res = CP.apply(Bn, P)
    for v in Res['vias']:
        v['span'] = L.span(v)
    Rj = json.load(open(jres))
    same_j = (Counter(L.tk(t) for t in Res['tracks']) == Counter(L.tk(t) for t in Rj['tracks']) and
              Counter(L.vk(v) for v in Res['vias']) == Counter(L.vk(v) for v in Rj['vias']))
    res_path = out + '/result_model.json'
    json.dump(Res, open(res_path, 'w', newline='\n'))
    dt, dv, _, _ = PS.analyse(Res)
    oc = C.open_count(C.islands(Res))
    pbad = []
    if not same_j:
        pbad.append('compose_plan.apply result != judge result (a removal matched differently)')
    if dt or dv or not ptail or not ptail[0].startswith('0 tracks, 0 vias dead'):
        pbad.append('dead copper: %d tracks %d vias' % (len(dt), len(dv)))
    g.put('prune_stubs', 'FAIL' if pbad else 'PASS', ' | '.join(ptail) + '; in process dead %d/%d; result == judge result: %s' % (
        len(dt), len(dv), same_j), problems=pbad + [J.desc('t', t) for t in dt][:6] + [J.desc('v', v) for v in dv][:6],
        dead=[J.desc('t', t) for t in dt][:40] + [J.desc('v', v) for v in dv][:40])
    copen = sum(oc.values())
    g.put('route_conn', 'PASS' if copen == 0 and ctail and ctail[0].startswith('open connections 0 ') else 'FAIL',
          ' | '.join(ctail) + '; in process %d %s' % (copen, {k: v for k, v in oc.items() if v}), open=copen,
          problems=['open %s %d' % kv for kv in sorted(oc.items()) if kv[1]][:12])

    # ================================================================ in-process route_check edge 0.40 + keep-outs + SDRAM DRC
    kos, _ = L.x3_keepouts()
    ko_path = out + '/base_moved_ko.json'
    Bko = dict(Bn)
    Bko['pads'] = Bn['pads'] + L.ko_pads(kos)
    json.dump(Bko, open(ko_path, 'w', newline='\n'))
    sd_nets, sd_series = L.sdram_nets(Bc)
    R.SDRAM |= set(sd_nets)
    import route_check as RCK
    R.EDGE = EDGE_NEW
    buf = io.StringIO()
    argv = sys.argv[:]
    sys.argv[:] = ['route_check.py', twin_path, ko_path]
    with contextlib.redirect_stdout(buf):
        rcc = RCK.main()
    sys.argv[:] = argv
    R.EDGE = 0.30
    open(out + '/route_check_edge0.40.txt', 'w', newline='\n').write(buf.getvalue())
    lines = buf.getvalue().strip().splitlines()
    viol = [l.strip() for l in lines if l.startswith('  ')]
    g.put('route_check_0.40', 'PASS' if rcc == 0 else 'FAIL', 'in process, edge 0.40, SDRAM rules on %d derived SDRAM nets, '
          '%d X3 keep-outs as obstacles: %s' % (len(sd_nets), len(kos), ' | '.join(lines[-3:])), problems=viol[:12], violations=viol[:40])
    v_res, v_cur = J.drc(Res), J.drc(Bc)
    newd = {k: s for k, s in v_res.items() if k not in v_cur}
    g.put('drc_sdram', 'FAIL' if newd else 'PASS', 'exact DRC with SDRAM rules on every SDRAM net: current %d, result %d, new %d, '
          'fixed %d' % (len(v_cur), len(v_res), len(newd), sum(1 for k in v_cur if k not in v_res)),
          problems=sorted(newd.values())[:12], new=sorted(newd.values())[:40])

    # ================================================================ JP Bottom land: contact with the real 1.30 land
    objs = [('p', p) for p in Res['pads']] + [('t', t) for t in Res['tracks']] + [('v', v) for v in Res['vias']]
    lay = {id(o): layers_of(k, o) for k, o in objs}
    bb = {id(o): J.bbox(k, o) for k, o in objs}
    lbad, lrows = [], []
    for p in Res['pads']:
        if not (p.get('layer_wh') or {}).get('Bottom Layer'):
            continue
        q = L.pad_on_layer(p, 'Bottom Layer')
        for k, o in objs:
            if o is p or (o.get('net') or '') != p['net'] or 'Bottom Layer' not in lay[id(o)]:
                continue
            if not near_box(bb[id(o)], bb[id(p)], 0.05):
                continue
            g_full, g_land = J.gap('p', p, k, o), J.gap('p', q, k, o)
            if g_full <= 1e-4:
                lrows.append(('%s-%s' % (p['ref'], p['pad']), J.desc(k, o), round(g_land, 4)))
                if g_land > 1e-4:
                    lbad.append('%s-%s Bottom contact %s reaches the 1.524 land but misses the %.2f land by %.4f' % (
                        p['ref'], p['pad'], J.desc(k, o), q['w'], g_land))
    g.put('bottom_land', 'FAIL' if lbad else 'PASS', '%d pads with a Bottom land; %d same-net Bottom contacts, %d only on the 1.524 '
          'annulus' % (sum(1 for p in Res['pads'] if p.get('layer_wh')), len(lrows), len(lbad)), problems=lbad, contacts=lrows)

    # ================================================================ ownership: what was removed / added, by net
    rem_t = multiset_diff(Bc['tracks'], Res['tracks'], L.tk)
    rem_v = multiset_diff(Bc['vias'], Res['vias'], L.vk)
    add_t = multiset_diff(Res['tracks'], Bc['tracks'], L.tk)
    add_v = multiset_diff(Res['vias'], Bc['vias'], L.vk)
    kept_t = Counter(L.tk(t) for t in Bc['tracks']) - Counter(L.tk(t) for t in rem_t)
    kept_v = Counter(L.vk(v) for v in Bc['vias']) - Counter(L.vk(v) for v in rem_v)
    probs, warns = [], []
    nets_touched = sorted({o['net'] for o in rem_t + rem_v + add_t + add_v})
    sd_touched = sorted(set(nets_touched) & set(sd_nets))
    usb_touched = sorted(set(nets_touched) & set(L.USB_NETS))
    if sd_touched:
        probs.append('SDRAM nets touched: %s' % sd_touched)
    if usb_touched:
        probs.append('USB nets touched: %s' % usb_touched)
    unexpected = sorted(set(nets_touched) - L.EXPECTED_NETS - set(sd_nets) - set(L.USB_NETS))
    if unexpected:
        warns.append('nets outside the expected list touched: %s' % unexpected)
    for t in add_t:
        if t['layer'] in ('L2-GND', 'L5-VCC3V3'):
            probs.append('added track on a plane layer (L2/L5 are polygons: Repour-only changes): %s' % J.desc('t', t))
    added = [('t', t) for t in add_t] + [('v', v) for v in add_v]
    added_ids = {id(o): i for i, (_, o) in enumerate(added)}
    parent = list(range(len(added)))

    def find(i):
        while parent[i] != i:
            parent[i] = parent[parent[i]]
            i = parent[i]
        return i
    pads_touched, exist_touched = defaultdict(set), defaultdict(list)
    for i, (ka, x) in enumerate(added):
        for kb, y in objs:
            if y is x or (y.get('net') or '') != x['net'] or not (lay[id(x)] & lay[id(y)]):
                continue
            if not near_box(bb[id(x)], bb[id(y)], 0.01) or J.gap(ka, x, kb, y) > 1e-4:
                continue
            if kb == 'p':
                pads_touched[i].add((y['ref'], y['pad']))
            elif id(y) in added_ids:
                parent[find(i)] = find(added_ids[id(y)])
            else:
                exist_touched[i].append(J.desc(kb, y))
    clusters = defaultdict(list)
    for i in range(len(added)):
        clusters[find(i)].append(i)
    cl_rep = []
    plane_of = {net: lay_ for lay_, net in Res['planes'].items()}
    for root, idx in clusters.items():
        net = added[idx[0]][1]['net']
        pt = set().union(*(pads_touched[i] for i in idx))
        et = sorted(set(sum((exist_touched[i] for i in idx), [])))
        on_plane = any(added[i][0] == 'v' and plane_of.get(net) in added[i][1]['span'] for i in idx)
        if not pt and not et and not on_plane:
            probs.append('added %s cluster of %d items touches no pad, no kept copper and no own plane (%s)' % (
                net, len(idx), J.desc(*added[idx[0]])))
        cl_rep.append({'net': net, 'items': len(idx), 'pads': sorted('%s-%s' % k for k in pt), 'plane': on_plane,
                       'existing_copper_touched': et[:8]})
    by_net = {}
    for n in nets_touched:
        by_net[n] = {'removed_t': sum(1 for t in rem_t if t['net'] == n), 'removed_v': sum(1 for v in rem_v if v['net'] == n),
                     'added_t': sum(1 for t in add_t if t['net'] == n), 'added_v': sum(1 for v in add_v if v['net'] == n)}
    g.put('ownership', 'FAIL' if probs else ('WARN' if warns else 'PASS'),
          'removed %d tracks + %d vias, added %d tracks + %d vias on %d nets %s in %d added cluster(s)' % (
              len(rem_t), len(rem_v), len(add_t), len(add_v), len(nets_touched), nets_touched if len(nets_touched) <= 16 else
              nets_touched[:16] + ['...'], len(clusters)), problems=probs, warnings=warns, by_net=by_net, clusters=cl_rep,
          removed=[J.desc('t', t) for t in rem_t] + [J.desc('v', v) for v in rem_v],
          added=[J.desc('t', t) for t in add_t] + [J.desc('v', v) for v in add_v], nets_touched=nets_touched)

    # ================================================================ SDRAM copper unchanged
    sd_c = (Counter(L.tk(t) for t in Bc['tracks'] if t['net'] in sd_nets), Counter(L.vk(v) for v in Bc['vias'] if v['net'] in sd_nets))
    sd_r = (Counter(L.tk(t) for t in Res['tracks'] if t['net'] in sd_nets), Counter(L.vk(v) for v in Res['vias'] if v['net'] in sd_nets))
    sd_pad_moved = sorted('%s-%s' % k for k in mover_keys if bp[k]['net'] in sd_nets)
    sbad = []
    if sd_c != sd_r:
        sbad.append('SDRAM copper changed: %d track / %d via keys differ' % (
            sum(((sd_c[0] - sd_r[0]) + (sd_r[0] - sd_c[0])).values()), sum(((sd_c[1] - sd_r[1]) + (sd_r[1] - sd_c[1])).values())))
    if sd_pad_moved:
        sbad.append('a moved pad is on an SDRAM net: %s' % sd_pad_moved)
    g.put('sdram', 'FAIL' if sbad else 'PASS', '%d SDRAM nets (U3 %d + series %s..%s): %d tracks / %d vias, identical to CURRENT: %s' % (
        len(sd_nets), len(sd_nets) - len(sd_series), sd_series[0][0] if sd_series else '-', sd_series[-1][0] if sd_series else '-',
        sum(sd_r[0].values()), sum(sd_r[1].values()), not sbad), problems=sbad, nets=sd_nets, series=sd_series)

    # ================================================================ JTAG nets: header branch, net length change
    jrows, jbad, jwarn = {}, [], []
    for (ref, pad), net in sorted(L.HEADER_PADS.items()):
        if net not in L.JTAG_NETS:
            continue
        ln_c = sum(L.tlen(t) for t in Bc['tracks'] if t['net'] == net)
        ln_r = sum(L.tlen(t) for t in Res['tracks'] if t['net'] == net)
        br = branch_lengths(Res, kept_t, kept_v, net, (ref, pad))
        jrows[net] = {'pin': '%s-%s' % (ref, pad), 'branch_mm': br[0] if br else None, 'reaches': br[1] if br else None,
                      'path_items': br[2] if br else None, 'net_len_current_mm': round(ln_c, 3), 'net_len_result_mm': round(ln_r, 3),
                      'net_len_change_mm': round(ln_r - ln_c, 3),
                      'vias_current': sum(1 for v in Bc['vias'] if v['net'] == net), 'vias_result': sum(1 for v in Res['vias'] if v['net'] == net)}
        if br is None:
            jbad.append('%s-%s (%s): no copper path to the rest of the net' % (ref, pad, net))
        elif net == 'TCK' and br[0] > L.TCK_STUB_WARN:
            jwarn.append('TCK branch %.2f mm > %.0f mm' % (br[0], L.TCK_STUB_WARN))
    g.put('jtag', 'FAIL' if jbad else ('WARN' if jwarn else 'PASS'), '; '.join(
        '%s %s branch %s mm, net %+.2f mm (%.2f -> %.2f)' % (n, r['pin'], r['branch_mm'], r['net_len_change_mm'], r['net_len_current_mm'],
                                                         r['net_len_result_mm']) for n, r in jrows.items()),
        problems=jbad, warnings=jwarn, nets=jrows)

    # ================================================================ via types, edge
    vbad = [J.desc('v', v) for v in add_v if L.vtype(v) is None]
    g.put('via_types', 'FAIL' if vbad else 'PASS', 'new vias by type %s' % dict(Counter(L.vtype(v) or 'NOT ALLOWED' for v in add_v)),
          problems=vbad)
    eb, emin = [], 99.0
    mp = [p for p in Res['pads'] if '%s-%s' % (p['ref'], p['pad']) in moved_pads]
    items = [('t', t, min(edge_gap_pt(t['x1'], t['y1'], t['w'] / 2), edge_gap_pt(t['x2'], t['y2'], t['w'] / 2))) for t in add_t] + \
            [('v', v, edge_gap_pt(v['x'], v['y'], v['size'] / 2)) for v in add_v] + [('p', p, edge_gap_pad(p)) for p in mp]
    for k, o, e in items:
        emin = min(emin, e)
        if e < EDGE_NEW - 1e-4:
            eb.append((J.desc(k, o), round(e, 4)))
    g.put('edge_new', 'FAIL' if eb else 'PASS', 'new / moved copper to the board edge: min %s (rule %.2f)' % (
        round(emin, 4) if items else 'n/a', EDGE_NEW), problems=eb, min_by_item=sorted((round(e, 4), J.desc(k, o)) for k, o, e in items)[:6])

    # ================================================================ copper margins of moved pads (per layer) / new copper
    margins, mfail, mwarn = [], [], []
    mitems = [('p', p, l) for p in mp for l in J.pad_layers(p)] + [('t', t, None) for t in add_t] + [('v', v, None) for v in add_v]
    for ka, x0, l0 in mitems:
        rows = []
        for kb, y0 in objs:
            if y0 is x0:
                continue
            nx, ny = x0.get('net') or '', y0.get('net') or ''
            if nx and nx == ny:
                continue
            if ka == 'p' and kb == 'p' and x0['ref'] == y0['ref']:
                continue
            sh = (lay[id(x0)] & lay[id(y0)]) if l0 is None else ({l0} & lay[id(y0)])
            if not sh or not near_box(bb[id(x0)], bb[id(y0)], 0.6):
                continue
            for l in sh:
                x = L.pad_on_layer(x0, l) if ka == 'p' else x0
                y = L.pad_on_layer(y0, l) if kb == 'p' else y0
                gp = J.gap(ka, x, kb, y)
                clr = max(R.clearance(nx, l), R.clearance(ny, l))
                rows.append((round(gp, 4), clr, '%s on %s' % (J.desc(kb, y), l)))
        rows.sort()
        d = J.desc(ka, x0) + ('' if l0 is None else ' [%s]' % l0)
        margins.append({'item': d, 'nearest': [(r[0], r[2]) for r in rows[:2]]})
        for gp, clr, w in rows:
            if gp < clr - 1e-4:
                mfail.append((d, gp, w, clr))
            elif gp < AIM - 1e-4:
                mwarn.append((d, gp, w))
    mins = min((m['nearest'][0][0] for m in margins if m['nearest']), default=None)
    g.put('copper_margin', 'FAIL' if mfail else ('WARN' if mwarn else 'PASS'),
          '%d moved-pad layers / new items, min gap to other nets %s (rule %.2f, aim %.2f): %d below rule, %d below aim' % (
              len(mitems), mins, R.CLEAR, AIM, len(mfail), len(mwarn)), problems=mfail[:12], warnings=mwarn[:12],
          below_rule=mfail, below_aim=mwarn, items=margins)

    # ================================================================ hole to hole (new vias, moved TH holes)
    holes = [('v', v) for v in Res['vias']] + [('p', p) for p in Res['pads'] if p['drill'] > 0]
    nk = Counter(L.vk(v) for v in add_v)
    moved_th = [p for p in mp if p['drill'] > 0]
    subjects = [('v', v) for v in Res['vias'] if nk[L.vk(v)] > 0] + [('p', p) for p in moved_th]
    shared, disjoint, mn_sh, seen = [], [], 99.0, set()

    def hole_of(k, o):
        return o['hole'] if k == 'v' else o['drill']

    def span_of(k, o):
        return set(o['span']) if k == 'v' else set(STACK)
    for ks, s in subjects:
        for kh, o in holes:
            if o is s or abs(o['x'] - s['x']) > 2.5 or abs(o['y'] - s['y']) > 2.5:
                continue
            if ks == 'v' and kh == 'v' and abs(o['x'] - s['x']) < 1e-6 and abs(o['y'] - s['y']) < 1e-6:
                continue                                          # a stack at one point (Altium exempts it)
            if kh == 'p' and o['ref'] == 'X1' and o['pad'] in ('MS1', 'MS2'):
                gp = slot_gap({'x': s['x'], 'y': s['y'], 'hole': hole_of(ks, s)}, o)
            elif ks == 'p' and s['ref'] == 'X1' and s['pad'] in ('MS1', 'MS2'):
                gp = slot_gap({'x': o['x'], 'y': o['y'], 'hole': hole_of(kh, o)}, s)
            else:
                gp = math.hypot(o['x'] - s['x'], o['y'] - s['y']) - hole_of(kh, o) / 2 - hole_of(ks, s) / 2
            share = bool(span_of(kh, o) & span_of(ks, s))
            ds, do = J.desc(ks, s), J.desc(kh, o)
            key = tuple(sorted((ds, do)))
            if key in seen:
                continue
            seen.add(key)
            if share:
                mn_sh = min(mn_sh, gp)
                if gp < HOLE - 1e-4:
                    shared.append((ds, do, round(gp, 4)))
            elif gp < HOLE - 1e-4:
                disjoint.append((ds, do, round(gp, 4)))
    g.put('hole_hole', 'FAIL' if shared else 'PASS', '%d new vias + %d moved TH holes: min hole gap on a shared layer %s (rule %.2f); '
          '%d disjoint-span pairs < %.2f (listed)' % (sum(nk.values()), len(moved_th), round(mn_sh, 4) if mn_sh < 99 else 'n/a', HOLE,
                                                     len(disjoint), HOLE), problems=shared[:12], shared_below=shared, disjoint_below=disjoint)

    # ================================================================ through via vs SMD pads, via in SMD pad
    smd_r = [p for p in Res['pads'] if not p['drill'] and p['layers']]
    smd_c = [p for p in Bc['pads'] if not p['drill'] and p['layers']]

    def through_rows(M, smd):
        over, touch = [], []
        for v in M['vias']:
            if v['span'] != STACK:
                continue
            for p in smd:
                if abs(p['x'] - v['x']) > 2.5 or abs(p['y'] - v['y']) > 2.5 or not set(p['layers']) & set(v['span']):
                    continue
                d = via_pad_overlap(v, p)
                if d > 1e-6:
                    over.append((J.desc('v', v), '%s-%s' % (p['ref'], p['pad']), round(d, 4)))
                elif d > -0.001:
                    touch.append((J.desc('v', v), '%s-%s' % (p['ref'], p['pad']), round(d, 4)))
        return over, touch
    ov_r, to_r = through_rows(Res, smd_r)
    ov_c, to_c = through_rows(Bc, smd_c)
    new_touch = [r for r in to_r if r not in to_c]
    g.put('through_over_smd', 'FAIL' if ov_r else ('WARN' if new_touch else 'PASS'),
          'through-via lands overlapping an SMD pad: %d (current %d); tangent %d (current %d), new tangent %d' % (
              len(ov_r), len(ov_c), len(to_r), len(to_c), len(new_touch)), problems=ov_r[:12], warnings=new_touch, overlap=ov_r)

    def uvia_pairs(M, smd):
        outp = {}
        for v in M['vias']:
            if v['span'] == STACK:
                continue
            for p in smd:
                if abs(p['x'] - v['x']) > 2.5 or abs(p['y'] - v['y']) > 2.5 or not set(p['layers']) & set(v['span']):
                    continue
                if via_pad_overlap(v, p) > 1e-4:
                    outp[(L.vk(v), p['ref'], p['pad'])] = (J.desc('v', v), '%s-%s(%s)' % (p['ref'], p['pad'], p['net']),
                                                            round(via_inside_margin(v, p), 4))
        return outp
    uv_r, uv_c = uvia_pairs(Res, smd_r), uvia_pairs(Bc, smd_c)
    uv_new = [uv_r[k] for k in uv_r if k not in uv_c]
    partial = [r for r in uv_new if r[2] < -1e-4]
    g.put('via_in_smd_new', 'WARN' if partial else 'PASS',
          'microvia-in-SMD-pad pairs: current %d, result %d, new %d (%d not fully inside the pad)' % (
              len(uv_c), len(uv_r), len(uv_new), len(partial)), warnings=partial, new=uv_new,
          gone=[uv_c[k] for k in uv_c if k not in uv_r])

    # ================================================================ X3 G1 / G2 rings (through vias)
    gpads = [p for p in Res['pads'] if p['ref'] == 'X3' and p['pad'] in ('G1', 'G2')]

    def ring_rows(M):
        rows = {}
        for v in M['vias']:
            if v['span'] != STACK:
                continue
            for p in gpads:
                d = pt_rect(v['x'], v['y'], p) - v['size'] / 2
                if d < L.G_RING - 1e-4:
                    rows[(L.vk(v), p['pad'])] = (round(d, 4), J.desc('v', v))
        return rows
    rr, rc_ = ring_rows(Res), ring_rows(Bc)
    gbad = ['%s %.4f from %s' % (dv[1], dv[0], k[1]) for k, dv in rr.items() if k not in rc_ or dv[0] < rc_[k][0] - 1e-6]
    th_near = sorted((round(pt_rect(p['x'], p['y'], q) - p['drill'] / 2, 4), '%s-%s hole' % (p['ref'], p['pad']), q['pad'])
                     for p in Res['pads'] if p['drill'] > 0 and p['ref'] != 'X3' for q in gpads
                     if pt_rect(p['x'], p['y'], q) - p['drill'] / 2 < L.G_RING)
    g.put('g_ring', 'FAIL' if gbad else 'PASS', 'through vias with the land edge < %.2f from X3 G1/G2: %d (current %d); TH holes '
          'nearer than %.2f: %s' % (L.G_RING, len(rr), len(rc_), L.G_RING, th_near or 'none'), problems=gbad, th_holes_near=th_near)

    # ================================================================ X3 keep-outs
    def ko_hits(M, clearance):
        rows = []
        for k_ in kos:
            if k_['layers'] != ['Top Layer']:
                continue
            for kind, o in [('t', t) for t in M['tracks'] if t['layer'] == 'Top Layer'] + \
                           [('v', v) for v in M['vias'] if 'Top Layer' in v['span']] + \
                           [('p', p) for p in M['pads'] if 'Top Layer' in J.pad_layers(p) and p['ref'] != 'X3']:
                b = J.bbox(kind, o)
                if not near_box(b, k_['box'], clearance + 0.01):
                    continue
                gp = box_gap(k_['box'], kind, o)
                if gp < clearance - 1e-4:
                    rows.append((k_['name'], J.desc(kind, o), round(gp, 4)))
        return rows
    ov_res, ov_cur = ko_hits(Res, 1e-4), ko_hits(Bc, 1e-4)
    ov_new = [r for r in ov_res if r not in ov_cur]
    newc = {'tracks': add_t, 'vias': add_v, 'pads': mp}
    near_new = ko_hits(newc, 0.09)
    kbad = ['overlap %s' % (r,) for r in ov_new] + ['new copper within 0.09: %s' % (r,) for r in near_new]
    min_new = min((r[2] for r in ko_hits(newc, 5.0)), default=None)
    g.put('keepouts', 'FAIL' if kbad else 'PASS', '%d Top keep-outs (%s): Top copper overlapping one %d (current %d), new %d; new / moved '
          'copper within 0.09: %d (nearest %s)' % (sum(1 for k_ in kos if k_['layers'] == ['Top Layer']),
                                                  ', '.join(k_['name'] for k_ in kos if k_['layers'] == ['Top Layer']),
                                                  len(ov_res), len(ov_cur), len(ov_new), len(near_new), min_new),
          problems=kbad[:12], overlaps_current=ov_cur, keepouts=kos)

    # ================================================================ USB pair + L2 reference
    ub, ur = J.usb_metrics(Bc), J.usb_metrics(Res)
    h_c = hashlib.md5(json.dumps(ub['geom']).encode()).hexdigest()
    h_r = hashlib.md5(json.dumps(ur['geom']).encode()).hexdigest()
    pair = [t for t in Res['tracks'] if t['net'] in L.USB_NETS]

    def pair_gap_pt(x, y):
        return min(C.seg_dist(t['x1'], t['y1'], t['x2'], t['y2'], x, y) - t['w'] / 2 for t in pair)

    def l2_voids(M):
        o = []
        for v in M['vias']:
            if v['net'] == 'GND' or 'L2-GND' not in v['span']:
                continue
            c = 0.175 if v['span'] == STACK else 0.09
            gp = pair_gap_pt(v['x'], v['y']) - (v['size'] / 2 + c)
            if gp < AIM - 1e-4:
                o.append((J.desc('v', v), round(gp, 4)))
        for p in M['pads']:
            if p['net'] == 'GND' or 'L2-GND' not in J.pad_layers(p) or not p['drill']:
                continue
            gp = pair_gap_pt(p['x'], p['y']) - max(p['w'], p['h']) / 2 - 0.09
            if gp < AIM:
                o.append(('pad %s-%s' % (p['ref'], p['pad']), round(gp, 4)))
        for t in M['tracks']:
            if t['layer'] == 'L2-GND' and t['net'] != 'GND':
                o.append(('L2 track ' + J.desc('t', t), 0))
        return o
    l2r, l2c = l2_voids(Res), l2_voids(Bc)
    l2new = [x for x in l2r if x[0] not in {y[0] for y in l2c}]
    ubad = []
    if h_r != h_c:
        ubad.append('geometry hash %s != current %s' % (h_r, h_c))
    if abs(ur['P_mm'] - ub['P_mm']) > 1e-4 or abs(ur['N_mm'] - ub['N_mm']) > 1e-4:
        ubad.append('lengths P %.4f N %.4f (current %.4f / %.4f)' % (ur['P_mm'], ur['N_mm'], ub['P_mm'], ub['N_mm']))
    if ur['min_gap_mm'] < ub['min_gap_mm'] - 1e-6:
        ubad.append('pair gap %.4f < %.4f' % (ur['min_gap_mm'], ub['min_gap_mm']))
    if l2new:
        ubad.append('new L2 voids / vias within %.2f of the pair: %s' % (AIM, l2new))
    g.put('usb', 'FAIL' if ubad else 'PASS', 'hash %s (current %s), P %.4f N %.4f, min gap %.4f; L2 voids within %.2f: %d (current %d), new %d' % (
        h_r, h_c, ur['P_mm'], ur['N_mm'], ur['min_gap_mm'], AIM, len(l2r), len(l2c), len(l2new)),
        problems=ubad, current={k: v for k, v in ub.items() if k != 'geom'}, result={k: v for k, v in ur.items() if k != 'geom'},
        geom_hash=h_r, l2_new=l2new)

    # ================================================================ lasers and via totals
    def vcount(M):
        c = Counter(L.vtype(v) or 'other' for v in M['vias'])
        lz = sum(v for k, v in c.items() if k.startswith('laser'))
        return {'lasers': lz, 'by_type': dict(sorted(c.items())), 'total': len(M['vias'])}
    vc, vr = vcount(Bc), vcount(Res)
    g.put('lasers', 'FAIL' if vr['by_type'].get('other') else 'PASS',
          'lasers %d -> %d (mark_microvias --expect %d); %s; buried %d -> %d, through %d -> %d; vias %d -> %d' % (
              vc['lasers'], vr['lasers'], vr['lasers'],
              ', '.join('%s %d -> %d' % (k.replace('laser ', ''), vc['by_type'].get(k, 0), vr['by_type'].get(k, 0))
                        for k in ('laser Top-L2', 'laser L2-L3', 'laser L4-L5', 'laser L5-Bot')),
              vc['by_type'].get('buried L3-L4', 0), vr['by_type'].get('buried L3-L4', 0), vc['by_type'].get('through', 0),
              vr['by_type'].get('through', 0), vc['total'], vr['total']), current=vc, result=vr, expect=vr['lasers'])

    # ================================================================ planes
    import planeweb as PW
    with contextlib.redirect_stdout(io.StringIO()):
        pwr, pwc = PW.run(Res, 'result'), PW.run(Bc, 'current')
    pbad = []
    for layer in pwr:
        for mode in pwr[layer]:
            a_, b_ = len(pwr[layer][mode]['objects_off_main']), len(pwc[layer][mode]['objects_off_main'])
            if a_ > b_:
                pbad.append('%s %s: %d plane-net objects off the main pour (current %d): %s' % (
                    layer, mode, a_, b_, pwr[layer][mode]['objects_off_main']))

    def pws(x):
        return {ly: {m: {k: (len(v) if isinstance(v, list) else v) for k, v in r.items()} for m, r in res.items()} for ly, res in x.items()}
    g.put('planeweb', 'FAIL' if pbad else 'PASS', 'L2 main %.2f -> %.2f mm2, L5 main %.2f -> %.2f mm2 (raw); off-main objects %d -> %d' % (
        pwc['L2-GND']['raw']['main_area_mm2'], pwr['L2-GND']['raw']['main_area_mm2'], pwc['L5-VCC3V3']['raw']['main_area_mm2'],
        pwr['L5-VCC3V3']['raw']['main_area_mm2'], sum(len(pwc[l][m]['objects_off_main']) for l in pwc for m in pwc[l]),
        sum(len(pwr[l][m]['objects_off_main']) for l in pwr for m in pwr[l])), problems=pbad, current=pws(pwc), result=pws(pwr))

    # ================================================================ thermal relief of the header plane pins
    sr, sc = RF.spokes(Res), RF.spokes(Bc)
    rbad, rwarn = [], []
    for key in ('JP3-3', 'JP4-3'):
        r_ = sr.get(key)
        if r_ is None:
            rbad.append('%s not on its plane layer' % key)
        elif r_['ok'] == 0:
            rbad.append('%s: no thermal spoke reaches the %s pour (model)' % (key, r_['layer']))
        elif r_['ok'] < 4:
            rwarn.append('%s: %d of 4 spokes on %s (model): %s' % (key, r_['ok'], r_['layer'],
                                                                   [(s['dir'], s['nearest'], s['clear_margin']) for s in r_['spokes'] if not s['ok']]))
    for key, r_ in sr.items():
        if key in ('JP3-3', 'JP4-3'):
            continue
        if key in sc and r_['ok'] < sc[key]['ok']:
            (rbad if r_['ok'] == 0 else rwarn).append('%s spokes %d -> %d on %s (model)' % (key, sc[key]['ok'], r_['ok'], r_['layer']))
    g.put('relief', 'FAIL' if rbad else ('WARN' if rwarn else 'PASS'), 'thermal spokes (model, 0.15 / gap 0.20): JP3-3 %s on L2 %s -> %s, '
          'JP4-3 %s on L5 %s -> %s; other TH plane pads losing spokes %d' % (
              sr.get('JP3-3', {}).get('at'), sc.get('JP3-3', {}).get('ok'), sr.get('JP3-3', {}).get('ok'), sr.get('JP4-3', {}).get('at'),
              sc.get('JP4-3', {}).get('ok'), sr.get('JP4-3', {}).get('ok'),
              sum(1 for k, r_ in sr.items() if k in sc and k not in ('JP3-3', 'JP4-3') and r_['ok'] < sc[k]['ok'])),
          problems=rbad, warnings=rwarn, result={k: sr[k] for k in ('JP3-3', 'JP4-3') if k in sr},
          current={k: sc[k] for k in ('JP3-3', 'JP4-3') if k in sc})

    # ================================================================ bodies
    D = json.load(open(L.COMPS))
    for c in D['comps']:
        if c['ref'] in new:
            c['rot'], c['layer'] = new[c['ref']]['rot'], new[c['ref']]['layer']
    comps_new = out + '/comps_jtag.json'
    json.dump(D, open(comps_new, 'w', newline='\n'))
    rc, txt = run([PY, '-B', 'body_check.py', res_path, '--comps', comps_new], out + '/body_check.txt')
    rc0, txt0 = run([PY, '-B', 'body_check.py', L.CURRENT, '--comps', L.COMPS], out + '/body_check_current.txt')

    def findings(t_):
        rows = {}
        for l in t_.strip().splitlines():
            if l.startswith(('Top', 'Bottom')):
                f = l.split()
                rows[tuple(f[:-1])] = float(f[-1])
        return rows
    f_res, f_cur = findings(txt), findings(txt0)
    new_f = {k: v for k, v in f_res.items() if k not in f_cur or v < f_cur[k] - 1e-6}
    bbad = ['%s %.3f%s' % (' '.join(k), v, '' if k not in f_cur else ' (current %.3f)' % f_cur[k]) for k, v in new_f.items() if v < 0]
    bwarn = ['%s %.3f%s' % (' '.join(k), v, '' if k not in f_cur else ' (current %.3f)' % f_cur[k]) for k, v in new_f.items() if v >= 0]
    g.put('body_check', 'FAIL' if bbad else ('WARN' if bwarn else 'PASS'), 'findings %d (current %d): new or worse %d (%d overlaps), gone %d' % (
        len(f_res), len(f_cur), len(new_f), len(bbad), sum(1 for k in f_cur if k not in f_res)), problems=bbad, warnings=bwarn,
        gone=[' '.join(k) for k in f_cur if k not in f_res])

    def cc(M, DD):
        parts = BC.build(M, DD)
        sides = {c['ref']: ('Top' if c['layer'] == 'TOP' else 'Bottom') for c in DD['comps']}
        rows = {}
        for ref in L.MOVERS:
            s = sides[ref]
            mine = parts[s].get(ref, {}).get('body', [])
            lst = []
            if mine:
                for other, v in parts[s].items():
                    if other.split('[')[0] == ref:
                        continue
                    rule = CC_X2 if other.startswith('X2') else CC_RULE
                    for x in mine:
                        for y in v['body']:
                            lst.append((round(BC.gap(x, y), 4), other, rule))
            else:                                    # no body (JP3 / JP4 exempt): pad extent, both sides (guess)
                for side in ('Top', 'Bottom'):
                    pe = [b for b, _ in parts[side].get(ref, {}).get('pads', [])]
                    if not pe:
                        continue
                    e = BC.ext(pe)
                    for other, v in parts[side].items():
                        if other.split('[')[0] == ref:
                            continue
                        for y in v['body']:
                            lst.append((round(BC.gap(e, y), 4), '%s (%s, pad extent)' % (other, side), CC_X2 if other.startswith('X2') else CC_RULE))
            lst.sort(key=lambda r: r[0] - r[2])
            rows[ref] = {'side': s, 'body': [[round(u, 4) for u in b] for b in mine], 'nearest': lst[:3],
                         'below_rule': [r for r in lst if r[0] < r[2] - 1e-4]}
        return rows
    ccr, ccc = cc(Res, D), cc(Bc, D0)
    cbad = [(ref, r) for ref, v in ccr.items() if v['body'] for r in v['below_rule'] if r not in ccc[ref]['below_rule']]
    cinfo = [(ref, r) for ref, v in ccr.items() if not v['body'] for r in v['below_rule']]
    g.put('comp_clearance', 'FAIL' if cbad else 'PASS', 'movers\' bodies below Altium Component Clearance (%.3f, X2 %.2f), new: %d; '
          'nearest %s; JP3/JP4 have no body (exempt), pad extents below the rule: %d (listed, guess at Altium\'s no-body case)' % (
              CC_RULE, CC_X2, len(cbad), {r: v['nearest'][:1] for r, v in ccr.items() if v['body']}, len(cinfo)),
          problems=cbad, jp_pad_extent=cinfo, result=ccr, current=ccc)

    # ================================================================ solder-mask webs
    import sliver as SL
    P0 = SL.read_pcb(L.PCB)
    Pn = SK.patch_pcb(P0, cur, {r: new[r] for r in moved_refs}, lands)
    wc = SK.webs(Bc, P0)
    wr = SK.webs(Res, Pn)
    kc = {SK.web_key(r): r for r in wc['rows']}
    kr = {SK.web_key(r): r for r in wr['rows']}
    below_c = [r for r in wc['rows'] if r[0] < wc['rule'] - SL.EPS]
    below_r = [r for r in wr['rows'] if r[0] < wr['rule'] - SL.EPS]
    newweb = [SK.web_str(r) for k, r in sorted(kr.items(), key=lambda kv: kv[1][0]) if k not in kc or abs(kc[k][0] - r[0]) > 1e-6]
    gone = [SK.web_str(r) for k, r in sorted(kc.items(), key=lambda kv: kv[1][0]) if k not in kr or abs(kr[k][0] - r[0]) > 1e-6]
    mover_rows = []
    for side in SL.SIDES:
        for o in [o for o in wr['O'][side] if o['ref'] in moved_refs or (o['ref'], o['pad']) in lands]:
            best = []
            for q in wr['O'][side]:
                if q is o or abs(q['x'] - o['x']) > 2.5 or abs(q['y'] - o['y']) > 2.5:
                    continue
                best.append((round(SL.gap(o, q), 4), '%s-%s' % (q['ref'], q['pad']), q['net']))
            best.sort()
            mover_rows.append({'pad': '%s-%s' % (o['ref'], o['pad']), 'net': o['net'], 'side': side, 'e': round(o['e'], 4),
                               'rule': o['rule'], 'kind': o['kind'], 'nearest_webs': [b[:2] for b in best if b[0] >= SL.TOUCH][:3],
                               'merged_with': [b[1:] for b in best if b[0] < SL.TOUCH]})
    sbad = []
    if below_r:
        sbad.append('%d webs below %.3f: %s' % (len(below_r), wr['rule'], [SK.web_str(r) for r in below_r[:6]]))
    if wr['warn']:
        sbad.append('pad size mismatch model vs patched PcbDoc record: %s' % wr['warn'][:6])
    merged = [(m['pad'], q) for m in mover_rows for q in m['merged_with'] if q[1] != m['net']]
    if merged:
        sbad.append('a moved pad\'s mask opening merges with another net\'s opening (no dam): %s' % merged)
    lines = ['sliver rule %.4f; current: %d webs < 0.11 (%d < rule), result: %d < 0.11 (%d < rule); merged pairs %d / %d' % (
        wr['rule'], len(wc['rows']), len(below_c), len(wr['rows']), len(below_r), wc['overlaps'], wr['overlaps'])]
    lines += ['  RESULT %s%s' % (SK.web_str(r), '  < RULE' if r[0] < wr['rule'] - SL.EPS else '') for r in wr['rows']]
    lines += ['  NEW/CHANGED ' + s for s in newweb] + ['  GONE ' + s for s in gone]
    lines += ['  mover %s' % m for m in mover_rows]
    open(out + '/sliver.txt', 'w', newline='\n').write('\n'.join(lines) + '\n')
    g.put('sliver', 'FAIL' if sbad else ('WARN' if newweb else 'PASS'),
          'webs < 0.10: %d (current %d); < 0.11: %d (current %d); new or changed < 0.11: %d; moved / re-landed pad openings %d' % (
              len(below_r), len(below_c), len(wr['rows']), len(wc['rows']), len(newweb), len(mover_rows)),
          problems=sbad, warnings=newweb[:12], new_or_changed=newweb, gone=gone, movers=mover_rows)

    # ================================================================ silk
    bres_path = out + '/result_model.json'
    Gc = SK.run_geom(L.CURRENT, L.COMPS, out + '/geom_cur.json', Bc)
    Gr = SK.run_geom(bres_path, comps_new, out + '/geom_res.json', Res)
    SK.set_mask(Gc, P0)
    SK.set_mask(Gr, Pn)
    info = SK.apply_change(Gr, cur, new, spots)
    lines, sbad, swarn = [], list(info['problems']), []
    fc, fr = {}, {}
    for metric in ('copper', 'opening'):
        fc[metric], fr[metric] = SK.full(Gc, metric), SK.full(Gr, metric)
        nw = [f for f in fr[metric] if f not in fc[metric]]
        lines.append('%s metric: current %d findings, result %d, new %d' % (metric, len(fc[metric]), len(fr[metric]), len(nw)))
        lines += ['  NEW %s | %s | %.4f' % f for f in nw]
        if nw:
            (sbad if metric == 'copper' else swarn).append('%d new %s-metric silk findings: %s' % (len(nw), metric, nw))
    x2c, x2r = SK.x2_labels(Gc), SK.x2_labels(Gr)
    for name, r_ in x2r.items():
        if 'problem' in r_:
            sbad.append('X2 label %s: %s' % (name, r_['problem']))
            continue
        for metric in ('copper', 'opening'):
            if r_['below_' + metric]:
                sbad.append('X2 label %s below 0.254 (%s): %s' % (name, metric, r_['below_' + metric]))
    hide = set(spots.get('hide_designators', []))
    if row_moved:
        miss = sorted(set(L.HIDE_REQUIRED) - hide)
        if miss:
            sbad.append('JP3 / JP4 moved but the spot file does not hide %s (X3 / R34 / JP3 / JP4 designators must be hidden)' % miss)
        if spots.get('title') not in (L.TITLE_FROM, L.TITLE_TO):
            sbad.append('JP3 / JP4 moved but the spot file records no title: spots title %r, need %r (unchanged) or %r' % (
                spots.get('title'), L.TITLE_FROM, L.TITLE_TO))
    elif spots.get('title') not in (None, L.TITLE_FROM, L.TITLE_TO):
        sbad.append('spots title %r: the title is %r (unchanged) or %r' % (spots.get('title'), L.TITLE_FROM, L.TITLE_TO))
    # owner 2026-12-11: the title is out of scope of the JTAG step ("ZULU A7" Top / "REV 2.7" Bottom comes later).  An
    # unchanged title must leave the text, its anchor and its box exactly as they are.
    title_unchanged = bool(info['title']) and info['title']['to'] == info['title']['from']
    if title_unchanged and (info['title']['box_after'] != info['title']['box_before'] or info['title']['from'] != L.TITLE_FROM):
        sbad.append('title recorded unchanged but its text / box changed: %s' % info['title'])
    shown_movers = {t['ref']: t['shown'] for t in Gr['texts'] if t['kind'] == 'designator' and t['ref'] in set(L.MOVERS) | {'X3'}}
    for name, r_ in x2r.items():
        lines.append('X2 label %s: %s' % (name, json.dumps(r_)))
    lines.append('designators shown after: %s' % shown_movers)
    lines.append('title: %s' % json.dumps(info['title']))
    lines.append('owned overlay moved: %s' % info['owned_moved'])
    open(out + '/silk.txt', 'w', newline='\n').write('\n'.join(lines) + '\n')
    x2min = {m: min(((r_['worst_' + m][0], n) for n, r_ in x2r.items() if 'problem' not in r_), default=None) for m in ('copper', 'opening')}
    jpmin = {m: min(((r_['jp_' + m][0], n, r_['jp_' + m][1]) for n, r_ in x2r.items() if 'problem' not in r_ and r_['jp_' + m]),
                    default=None) for m in ('copper', 'opening')}
    g.put('silk', 'FAIL' if sbad else ('WARN' if swarn else 'PASS'),
          'findings copper %d->%d, opening %d->%d; X2 labels worst copper %s opening %s, to JP pads copper %s opening %s; hidden %s; '
          'title %s' % (len(fc['copper']), len(fr['copper']), len(fc['opening']), len(fr['opening']), x2min['copper'], x2min['opening'],
                        jpmin['copper'], jpmin['opening'], [h[0] for h in info['hidden']] or 'none',
                        ('unchanged %r at (%.2f, %.2f) h %.2f stroke %.2f, box %s == %s' % (
                            info['title']['from'], info['title']['x'], info['title']['y'], info['title']['h'], info['title']['stroke'],
                            info['title']['box_before'], info['title']['box_after']) if title_unchanged else
                         '%r -> %r at (%.2f, %.2f) h %.2f stroke %.2f' % (info['title']['from'], info['title']['to'], info['title']['x'],
                                                                        info['title']['y'], info['title']['h'], info['title']['stroke'])
                         if info['title'] else 'unchanged')),
          problems=sbad, warnings=swarn, x2_labels=x2r, x2_labels_current=x2c, hidden=info['hidden'], title=info['title'],
          designators_shown_after=shown_movers, owned_moved=info['owned_moved'])
    return finish(g, rep, out)


def finish(g, rep, out):
    rep['verdict'] = g.verdict()
    rep['checks'] = g.checks
    json.dump(rep, open(out + '/gate.json', 'w', newline='\n'), indent=1, default=str)
    lines = ['gate_jtag %s: %s' % (rep['tag'], rep['verdict'])]
    for name, c in g.checks.items():
        lines.append('%-4s %-17s %s' % (c['status'], name, c['summary']))
        for k in ('problems', 'warnings'):
            for p in (c.get(k) or [])[:8]:
                lines.append('       %s: %s' % (k[:-1], p))
    open(out + '/gate.txt', 'w', newline='\n').write('\n'.join(lines) + '\n')
    print('\n'.join(lines))
    return 1 if rep['verdict'] == 'FAIL' else 0


if __name__ == '__main__':
    sys.exit(main())
