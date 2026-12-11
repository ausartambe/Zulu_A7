"""gate_j1.py -- gate for the Fab B Rev 4 J1-move + board-cut change (J1 1.27 mm west, outline 2.75 -> 2.70 in, the parts
in J1's new footprint re-placed and their nets re-routed, title 'ZULU A7' on Top + mirrored 'REV 2.7' on Bottom), on top
of the JTAG-row step.  Read-only on the project: every output goes to <out_dir>.

    python -B tools/route/rev4/j1/gate_j1.py <tag> <base_moved.json> <twin_plan.json> <spots.json> <out_dir> [--pcb <copy>]

  base_moved.json  from place_j1.py: CURRENT (the JTAG step's result model, jtag/final/gates/final3/result_model.json,
                   md5 024ff3fc) with only the movers' pads relocated, board.w = the new east edge and an "outline" block
                   (native records after the cut).  placement.json beside it is cross-checked when present.  KO keep-out
                   pads (place_j1's model.json) are stripped if present.
  twin_plan.json   copper delta on base_moved, emit format, "moves": [] (remove, remove_vias, tracks, vias); optional
                   "octi_exempt": [{"track": {...}, "why": "..."}] turns an off-45 FAIL on that added track into a WARN.
  spots.json       {"title": {"text": "ZULU A7", "x": 37.70, "y": 3.77},                         (Top, 1.30 / 0.18 kept)
                    "rev": {"text": "REV 2.7", "x": .., "y": .., "h": 1.30, "stroke": 0.18, "mirrored": true},
                    "hide_designators": [...] (optional)}
                   Both "title" and "rev" are REQUIRED once the outline is cut or J1 moves (FAIL otherwise); {} on a null
                   run (the gate then proves the title text, anchor and box are untouched).
  --pcb            a scratch copy of the saved post-JTAG PcbDoc, allowed only once jtag/final/APPLIED.txt exists.  Default:
                   a scratch copy of the pre-JTAG backup (e7c1957d) with the JTAG step patched in exactly as gate_jtag.py
                   does (Components6 sites, Pads6 rotation + JP 1.30 Bottom land, owned overlay, hidden designators).
                   The live PcbDoc is refused.
Exit 0 when every check is PASS or WARN, 1 on any FAIL (2 on bad arguments).  Outputs: gate.json (all numbers), gate.txt
(one line per check), the CLI outputs (route_check_official.txt, widthcheck.txt, judge.txt + judge/, prune.txt,
route_conn.txt, body_check.txt, body_check_current.txt), route_check_edge0.40.txt, result_model.json, comps_j1.json,
base_moved_gate.json, base_moved_ko.json, sliver.txt, silk.txt, geom_cur.json, geom_res.json, mating.json.

CURRENT = the post-JTAG board.  Every edge check uses the NEW outline (board.w of base_moved).
Checks (FAIL rule):
  inputs            CURRENT md5 024ff3fc, PcbDoc copy md5 e7c1957d (or a saved post-JTAG copy with APPLIED.txt), not the
                    live file, twin moves [], comps_jtag.json == the post-JTAG Components6 (side / rotation / footprint)
  placement         movers = parts whose pads differ from CURRENT: each an Altium placement of its footprint (re-derived
                    within 0.0002, the footprint model calibrated on every instance on the board), side unchanged,
                    placement.json agrees; J1 TOP rot 90; J1 moved by other than (-1.27, 0) WARN
  base_moved        identical to CURRENT except the movers' pads, the board width and the outline block
  outline           board.w == outline.east; Board6 vertices, layer-stack region and the 4 free Mechanical 1 edge tracks
                    on the new rectangle; L2 / L5 polygon pullback on every edge == the measured one (0.25), only the east
                    vertices moved
  route_check       official CLI, edge 0.30 (new outline), new copper
  route_check_0.40  in process, edge 0.40, SDRAM-D nets with the SDRAM rules, X3 keep-outs as obstacles, NEW copper
  widthcheck        CLI on the plan with the board's Width rules (scratch PcbDoc)
  judge             the JTAG harness judge vs CURRENT: emit problems, opens, drc_new (incl. edge 0.30 on the new
                    outline), through via in an SMD pad, more duplicates than CURRENT
  drc_sdram         in-process exact DRC with the SDRAM patch, result vs CURRENT: new
  prune_stubs       CLI and in process on the result: dead tracks / vias
  route_conn        CLI on the result: open connections
  ownership         SDRAM / USB nets touched; new track on L2 / L5; added cluster touching no pad, no kept copper, no own
                    plane (FAIL); nets outside the expected list (WARN)
  sdram             every SDRAM net has exactly CURRENT's copper
  pmod              per Pmod / JA net: copper length CURRENT -> result, series-R pads; info (no FAIL of its own)
  via_types         new vias only 0.30/0.15 lasers (Top-L2, L2-L3, L4-L5, L5-Bot), 0.27/0.15 buried L3-L4, 0.35/0.20 through
  edge_new          new tracks / vias and moved pads >= 0.40 from every edge of the NEW outline
  edge_all          EVERY copper object (pads incl. J1, tracks, vias) >= 0.40 from the NEW east edge and inside the
                    outline; the minimum per edge reported (the released board has copper 0.26 from the south edge:
                    unchanged objects on the other three edges are not judged)
  outside           nothing outside the new outline: shown overlay ink >= 0.254 inside the east edge, bodies (body_check
                    model) and J1's Mechanical 7 outline inside the east edge, plane polygons inside
  copper_margin     moved pads (per-layer land) / new tracks / new vias to other-net copper: < clearance FAIL, < 0.10 WARN
  hole_hole         new vias and moved TH holes vs every hole sharing a layer (TH holes: every layer) >= 0.24
  through_over_smd  no through-via land overlapping an SMD pad anywhere; new tangent ones WARN
  via_in_smd_new    microvias newly inside an SMD pad (allowed; WARN when not fully inside)
  hand_gap          J1 copper (exact: square pad 1, octagons) to every SMD pad copper, each side: < 0.50 FAIL, below the
                    Rev 2 minimum of that side (measured on CURRENT) WARN
  g_ring, keepouts  X3 rules (as gate_jtag)
  usb               USB_D_P/N hash 8e4660cf..., lengths, gap, L2 voids
  lasers            counts by type (the mark_microvias --expect number)
  octilinear        added tracks at 0 / 45 / 90 deg (> 0.01 deg off FAIL unless exempted in the plan: WARN); a junction of
                    an added track under 90 deg FAIL
  planeweb          L2 / L5 plane-net objects off the main pour not more than CURRENT (pour model on the new outline)
  relief            J1-5 / J1-11 (GND, L2), J1-6 / J1-12 (VCC3V3, L5), JP3-3, JP4-3 spokes: 0 FAIL, < 4 WARN; any other TH
                    plane pad losing spokes WARN
  body_check        CLI, like for like with CURRENT: new overlap FAIL, new finding WARN
  comp_clearance    movers' bodies to every other body on their side >= Altium Component Clearance (0.254; X2 0.05)
  sliver            mask webs (Rules6, movers' Pads6 rotation patched): < 0.10 FAIL; moved opening merged with another
                    net's FAIL; new < 0.11 WARN
  silk              copper metric: a finding CURRENT does not have FAIL; opening metric new WARN; X2 labels >= 0.254 in both
                    metrics; title 'ZULU A7' (Top) and 'REV 2.7' (Bottom, mirrored): >= 0.254 to copper AND to the mask
                    opening, to other silk, to the edge, off every body (FAIL); REV within 3 mm of J1's pads WARN
                    (soldering iron); J1 pin-1 dot moved with J1 by its offset, >= 0.254 copper metric, nearest pad J1-1
  mating            tools/mating_gate.py judge() on the KiCad dump of e7c1957d with the JTAG movers, the J1-step movers and
                    the new outline: any fail (J1 pin order, bodies / envelopes) FAIL; J1 outer column to the east edge
                    != 2.18 (+-0.001) FAIL; J1 body inside the outline
"""
import argparse
import contextlib
import copy
import hashlib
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
import j1lib as L  # noqa: E402
JL = L._jl()                                     # the JTAG harness (judge, sliver, silk_jtag, planeweb, relief ...)
TOOLS = L.TOOLS
if TOOLS not in sys.path:
    sys.path.insert(2, TOOLS)
import judge as J  # noqa: E402  (JTAG harness copy: TOOLS = Rev_4)
import route_conn as C  # noqa: E402
import router as R  # noqa: E402
import prune_stubs as PS  # noqa: E402
import compose_plan as CP  # noqa: E402
import body_check as BC  # noqa: E402
import silk_jtag as SK  # noqa: E402
import relief as RF  # noqa: E402
import j1silk as JS  # noqa: E402

PY = sys.executable
STACK = R.STACK
EDGE_NEW = 0.40
AIM = 0.10
HOLE = 0.24
CC_RULE, CC_X2 = 0.254, 0.05
SS = 0.254
J1_REL_TOL = 0.001
IRON = 3.0                       # REV text within this of J1's pads (Bottom): WARN (the owner's soldering iron)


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


def edge_gaps(b, W, H):
    """(west, south, east, north) gaps of a bbox to the outline rectangle (negative = past it)"""
    return (b[0], b[1], W - b[2], H - b[3])


def edge_gap_pt(x, y, r, W, H):
    g = min(x - r, y - r, W - x - r, H - y - r)
    for cx, cy in ((0, 0), (W, 0), (0, H), (W, H)):
        if abs(x - cx) < 1.2 + r and abs(y - cy) < 1.2 + r:
            g = min(g, -1)
    return g


def edge_gap_pad(p, W, H):
    g = min(p['x'] - p['w'] / 2, p['y'] - p['h'] / 2, W - p['x'] - p['w'] / 2, H - p['y'] - p['h'] / 2)
    for cx, cy in ((0, 0), (W, 0), (0, H), (W, H)):
        if abs(p['x'] - cx) < 1.2 + p['w'] / 2 and abs(p['y'] - cy) < 1.2 + p['h'] / 2:
            g = min(g, -1)
    return g


def pt_rect(px, py, p):
    return math.hypot(max(abs(px - p['x']) - p['w'] / 2, 0), max(abs(py - p['y']) - p['h'] / 2, 0))


def via_pad_overlap(v, p):
    r = v['size'] / 2
    if C.pad_round(p):
        d = math.hypot(v['x'] - p['x'], v['y'] - p['y']) - min(p['w'], p['h']) / 2
    else:
        d = pt_rect(v['x'], v['y'], p)
    return r - d


def via_inside_margin(v, p):
    r = v['size'] / 2
    if C.pad_round(p):
        return min(p['w'], p['h']) / 2 - math.hypot(v['x'] - p['x'], v['y'] - p['y']) - r
    return min(p['w'] / 2 - abs(v['x'] - p['x']), p['h'] / 2 - abs(v['y'] - p['y'])) - r


def slot_gap(v, p):
    yy = min(max(v['y'], p['y'] - 0.35), p['y'] + 0.35)
    return math.hypot(p['x'] - v['x'], yy - v['y']) - 0.30 - v['hole'] / 2


def box_gap(b, k, o):
    q = {'ref': 'BOX', 'pad': '', 'shape': 'rect', 'x': (b[0] + b[2]) / 2, 'y': (b[1] + b[3]) / 2, 'w': b[2] - b[0],
         'h': b[3] - b[1], 'net': '', 'layers': ['Top Layer'], 'drill': 0.0}
    return J.gap('p', q, k, o)


def multiset_diff(A, B, key):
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


def main():
    ap = argparse.ArgumentParser(description='Fab B Rev 4 J1-move / board-cut gate')
    ap.add_argument('tag')
    ap.add_argument('base_moved')
    ap.add_argument('twin')
    ap.add_argument('spots')
    ap.add_argument('out')
    ap.add_argument('--pcb', default=None)
    a = ap.parse_args()
    out = os.path.abspath(a.out)
    os.makedirs(out, exist_ok=True)
    bn_path, twin_path, spots_path = os.path.abspath(a.base_moved), os.path.abspath(a.twin), os.path.abspath(a.spots)
    g = Gate()
    rep = OrderedDict(tag=a.tag, base_moved=bn_path, twin=twin_path, spots=spots_path)

    # ================================================================ inputs
    bad = []
    if a.pcb:
        pcb = os.path.abspath(a.pcb)
        if pcb.replace('\\', '/').lower() == os.path.abspath(L.LIVE_PCB).replace('\\', '/').lower():
            print('REFUSED: the live PcbDoc may not be read; give a scratch copy')
            return 2
        if not os.path.exists(L.JTAG_APPLIED):
            print('REFUSED: --pcb needs %s (the JTAG move saved); use the default backup + patch' % L.JTAG_APPLIED)
            return 2
    else:
        pcb = L.scratch_pcb()
    P = json.load(open(twin_path))
    Bc = json.load(open(L.CURRENT))
    Bn, nko = JL.strip_ko(json.load(open(bn_path)))
    spots = json.load(open(spots_path))
    for M in (Bc, Bn):
        for v in M['vias']:
            v['span'] = JL.span(v)
    for k in ('remove', 'remove_vias', 'tracks', 'vias'):
        P.setdefault(k, [])
    W, H = Bn['board']['w'], Bn['board']['h']
    md = {'current_model': L.md5(L.CURRENT), 'pcb': L.md5(pcb), 'base_moved': L.md5(bn_path), 'twin': L.md5(twin_path),
          'spots': L.md5(spots_path), 'jtag_placement': L.md5(L.JTAG_PLACEMENT), 'jtag_comps': L.md5(L.JTAG_COMPS)}
    if md['current_model'] != L.CURRENT_MD5:
        bad.append('CURRENT model md5 %s != %s' % (md['current_model'], L.CURRENT_MD5))
    if not a.pcb and md['pcb'] != L.BACKUP_MD5:
        bad.append('scratch PcbDoc md5 %s != %s' % (md['pcb'], L.BACKUP_MD5))
    if P.get('moves'):
        bad.append('twin plan has moves (must be [] on base_moved)')
    if Bc['board'] != {'w': L.W_OLD, 'h': L.H}:
        bad.append('CURRENT board %s is not 69.85 x 25.40' % Bc['board'])
    if H != L.H or not (L.W_NEW - 1e-6 <= W <= L.W_OLD + 1e-6):
        bad.append('base_moved board %s: the east edge must lie in [68.58, 69.85], h 25.40' % Bn['board'])
    place, mode = L.placements_post(pcb)
    D0 = json.load(open(L.JTAG_COMPS))
    for c in D0['comps']:
        q = place.get(c['ref'])
        if q is None or q['layer'] != c['layer'] or q['pattern'] != c['pattern'] or \
                abs((q['rot'] - c['rot'] + 180) % 360 - 180) > 1e-3:
            bad.append('comps_jtag.json %s %s/%s/%s != post-JTAG Components6 %s' % (c['ref'], c['layer'], c['rot'], c['pattern'], q))
    if len(D0['comps']) != len(place):
        bad.append('comps_jtag.json has %d parts, Components6 %d' % (len(D0['comps']), len(place)))
    g.put('inputs', 'FAIL' if bad else 'PASS', 'current %s, pcb %s (%s), base_moved %s%s, twin %s (%d+%d removed, %d+%d added), '
          'spots %s; outline east %.4f (%.4f in); comps_jtag == post-JTAG Components6 for %d parts' % (
              md['current_model'][:8], md['pcb'][:8], mode, md['base_moved'][:8], ' (%d KO pads stripped)' % nko if nko else '',
              md['twin'][:8], len(P['remove']), len(P['remove_vias']), len(P['tracks']), len(P['vias']), md['spots'][:8], W, W / 25.4,
              len(place)), md5=md, problems=bad, pcb=pcb, pcb_mode=mode)
    if bad:
        return finish(g, rep, out)
    bg_path = out + '/base_moved_gate.json'
    json.dump(Bn, open(bg_path, 'w', newline='\n'))
    cut = W < L.W_OLD - 1e-6

    # ================================================================ placement
    bp = {(p['ref'], p['pad']): p for p in Bc['pads']}
    nb = {(p['ref'], p['pad']): p for p in Bn['pads']}
    probs, warns = [], []
    if set(bp) != set(nb):
        probs.append('pad set differs from CURRENT: %s' % sorted(set(bp) ^ set(nb))[:6])
    movers = sorted({k[0] for k in bp if k in nb and JL.pk(bp[k]) != JL.pk(nb[k])})
    cur = {r: {k: place[r][k] for k in ('x', 'y', 'rot', 'layer')} for r in movers}
    new, cal = {}, {'pads_checked': 0, 'max_err_mm': 0.0, 'mismatches': [], 'by_pattern_side_rot': {}}
    if movers:
        cal, LOC = L.calibrate(Bc, place, movers)
        if cal['mismatches'] or cal['max_err_mm'] > 2e-4:
            probs.append('footprint model does not reproduce the board: %s' % cal['mismatches'][:4])
        back = JL.derive(Bc, LOC, movers)
        for r in movers:
            if abs(back[r]['x'] - cur[r]['x']) > 2e-4 or abs(back[r]['y'] - cur[r]['y']) > 2e-4 or back[r]['rot'] != cur[r]['rot']:
                probs.append('%s: CURRENT pads give %s, post-JTAG Components6 %s' % (r, back[r], cur[r]))
        new = JL.derive(Bn, LOC, movers)
        for r in movers:
            n = new[r]
            if n['err'] > 2e-4:
                probs.append('%s pads are no quarter-turn placement of its footprint (best error %.5f)' % (r, n['err']))
            for q in JL.place_pads(bp, LOC, r, n['x'], n['y'], n['rot'], n['layer']):
                p = nb[(q['ref'], q['pad'])]
                if abs(p['x'] - q['x']) > 2e-4 or abs(p['y'] - q['y']) > 2e-4 or abs(p['w'] - q['w']) > 2e-4 or \
                        abs(p['h'] - q['h']) > 2e-4 or p['layers'] != q['layers'] or p['net'] != q['net']:
                    probs.append('%s-%s in base_moved is not the Altium placement' % (q['ref'], q['pad']))
            if n['layer'] != cur[r]['layer']:
                probs.append('%s changes side %s -> %s (not modelled)' % (r, cur[r]['layer'], n['layer']))
    pl_path = os.path.join(os.path.dirname(bn_path), 'placement.json')
    pl = json.load(open(pl_path)) if os.path.exists(pl_path) else None
    if pl:
        for r in movers:
            q = pl['new'].get(r)
            n = new[r]
            if q is None or abs(q['x'] - n['x']) > 2e-4 or abs(q['y'] - n['y']) > 2e-4 or q['rot'] != n['rot'] or q['layer'] != n['layer']:
                probs.append('placement.json %s %s != pads %s' % (r, q, n))
        if abs(pl.get('outline_east', W) - W) > 1e-6:
            probs.append('placement.json outline_east %s != board w %s' % (pl.get('outline_east'), W))
    j1d = None
    if 'J1' in new:
        n = new['J1']
        j1d = (round(n['x'] - cur['J1']['x'], 4), round(n['y'] - cur['J1']['y'], 4))
        if n['layer'] != 'TOP' or n['rot'] != 90.0:
            probs.append('J1 must stay TOP rot 90 (pin order, mating): %s' % n)
        if abs(j1d[0] - L.J1_DX) > 1e-4 or abs(j1d[1]) > 1e-4:
            warns.append('J1 moved by %s, the plan is (%.2f, 0.00) (the edge relation check decides)' % (j1d, L.J1_DX))
    elif cut:
        warns.append('outline cut but J1 not moved')
    rep['placement'] = {'current': cur, 'new': new, 'movers': movers, 'j1_delta': j1d,
                        'calibration': {k: v for k, v in cal.items() if k != 'mismatches'}, 'placement_json': pl_path if pl else None}
    g.put('placement', 'FAIL' if probs else ('WARN' if warns else 'PASS'),
          'movers %s; %s; footprint model %d pads max %.5f%s' % (
              movers or 'none', ', '.join('%s (%.4f, %.4f) r%.0f %s' % (r, new[r]['x'], new[r]['y'], new[r]['rot'], new[r]['layer'])
                                          for r in movers) or '-', cal['pads_checked'], cal['max_err_mm'],
              ' (placement.json agrees)' if pl and not probs else ''), problems=probs, warnings=warns)

    # ================================================================ base_moved == CURRENT but the movers' pads + outline
    mover_keys = {k for k in bp if k[0] in movers}
    probs = []
    if Counter(JL.pk(p) for p in Bc['pads'] if (p['ref'], p['pad']) not in mover_keys) != \
            Counter(JL.pk(p) for p in Bn['pads'] if (p['ref'], p['pad']) not in mover_keys):
        probs.append('pads other than the movers differ')
    if Counter(JL.tk(t) for t in Bc['tracks']) != Counter(JL.tk(t) for t in Bn['tracks']):
        probs.append('tracks differ from CURRENT')
    if Counter(JL.vk(v) for v in Bc['vias']) != Counter(JL.vk(v) for v in Bn['vias']):
        probs.append('vias differ from CURRENT')
    if Bc['planes'] != Bn['planes']:
        probs.append('planes differ')
    extra = sorted(set(Bn) - {'board', 'planes', 'pads', 'tracks', 'vias', 'outline'})
    if extra:
        probs.append('unknown keys in base_moved: %s' % extra)
    for k in mover_keys:
        a_, b_ = bp[k], nb[k]
        if (a_['net'], a_['drill'], a_['shape'], a_['plated']) != (b_['net'], b_['drill'], b_['shape'], b_['plated']):
            probs.append('%s-%s net / drill / shape changed' % k)
    moved_pads = sorted('%s-%s' % k for k in mover_keys if (round(bp[k]['x'], 4), round(bp[k]['y'], 4)) != (round(nb[k]['x'], 4), round(nb[k]['y'], 4))
                        or (round(bp[k]['w'], 4), round(bp[k]['h'], 4)) != (round(nb[k]['w'], 4), round(nb[k]['h'], 4)))
    g.put('base_moved', 'FAIL' if probs else 'PASS', 'only the movers\' pads, the board width and the outline block differ from '
          'CURRENT; %d moved pads; board %s -> %s' % (len(moved_pads), Bc['board'], Bn['board']), problems=probs, moved_pads=moved_pads,
          counts=[len(Bn['pads']), len(Bn['tracks']), len(Bn['vias'])])

    # ================================================================ outline (native records after the cut)
    probs = []
    nat = L.native_outline(pcb)
    exp = L.planned_outline(nat, L.W_OLD, W)
    ol = Bn.get('outline')
    if ol is None:
        if cut:
            probs.append('board cut to %.4f but base_moved has no outline block (run place_j1.py)' % W)
        ol = exp
    for key in ('board6', 'board_regions', 'mech1_tracks', 'polygons'):
        if json.dumps(ol.get(key), sort_keys=True) != json.dumps(exp[key], sort_keys=True):
            probs.append('outline %s %s != expected %s' % (key, json.dumps(ol.get(key))[:200], json.dumps(exp[key])[:200]))
    if abs(ol.get('east', W) - W) > 1e-6:
        probs.append('outline east %s != board w %s' % (ol.get('east'), W))
    rect = [[0.0, 0.0], [W, 0.0], [W, L.H], [0.0, L.H]]
    if [[round(x, 4), round(y, 4)] for x, y in exp['board6'][:4]] != [[round(x, 4), round(y, 4)] for x, y in rect] or \
            nat['board6_kinds'] != [0]:
        probs.append('Board6 after the cut %s is not the %.2f x 25.40 rectangle' % (exp['board6'], W))
    free_edges = [t for t in exp['mech1_tracks'] if t['free']]
    want = sorted([sorted([(0.0, 0.0), (W, 0.0)]), sorted([(W, 0.0), (W, L.H)]), sorted([(W, L.H), (0.0, L.H)]),
                   sorted([(0.0, L.H), (0.0, 0.0)])])
    got = sorted(sorted([(round(t['geom'][0], 4), round(t['geom'][1], 4)), (round(t['geom'][2], 4), round(t['geom'][3], 4))]) for t in free_edges)
    if len(exp['mech1_tracks']) != 4 or got != [[(round(x, 4), round(y, 4)) for x, y in s] for s in want]:
        probs.append('Mechanical 1 edge tracks after the cut %s are not the 4 sides of the new rectangle' % got)
    for r_ in exp['board_regions']:
        xs = sorted({round(p[0], 4) for p in r_['points']})
        if xs[-1] != round(W, 4) or len(r_['points']) != 4:
            probs.append('board region %s points %s' % (r_['name'], r_['points']))
    for name, pb in exp['plane_pullback'].items():
        if pb != exp['plane_pullback_old'][name]:
            probs.append('%s pullback %s != the measured %s' % (name, pb, exp['plane_pullback_old'][name]))
        if any(abs(v - L.PLANE_PULLBACK) > 1e-3 for v in pb.values()):
            probs.append('%s pullback %s is not the released %.2f mm on every edge' % (name, pb, L.PLANE_PULLBACK))
        if nat['polygons'][name]['kinds'] != [0]:
            probs.append('%s has arc vertices (not modelled)' % name)
    g.put('outline', 'FAIL' if probs else 'PASS', 'east %.4f; Board6 %s; region %s; Mech 1 edge tracks %d free; polygons %s; '
          'pullback %s (measured before %s)' % (
              W, exp['board6'][:4], [r_['points'] for r_ in exp['board_regions']], len(free_edges),
              {k: v['vertices'][:4] for k, v in exp['polygons'].items()}, exp['plane_pullback'], exp['plane_pullback_old']),
          problems=probs, expected=exp, native_before=nat)

    # ================================================================ official CLIs
    rc, txt = run([PY, '-B', 'route_check.py', twin_path, bg_path], out + '/route_check_official.txt')
    tail = txt.strip().splitlines()[-3:]
    g.put('route_check', 'PASS' if rc == 0 else 'FAIL', 'official CLI, edge 0.30 on the new outline: ' + ' | '.join(tail), rc=rc)
    rc, txt = run([PY, '-B', 'widthcheck.py', pcb, twin_path, JL.EXTRA_CLASSES], out + '/widthcheck.txt')
    tail = txt.strip().splitlines()[-1:]
    nbad = sum(1 for l in txt.splitlines() if l.startswith('WIDTH '))
    g.put('widthcheck', 'PASS' if rc == 0 and nbad == 0 and 'width violations 0 ' in txt else 'FAIL',
          ' | '.join(tail), rc=rc, violations=nbad)
    rc, txt = run([PY, '-B', L.JTAG_HARNESS + '/judge.py', bg_path, L.CURRENT, twin_path, out + '/judge'], out + '/judge.txt')
    for f in os.listdir(out + '/judge') if os.path.isdir(out + '/judge') else []:
        JS.lf(os.path.join(out, 'judge', f))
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
    Res = CP.apply({k: v for k, v in Bn.items() if k != 'outline'}, P)
    for v in Res['vias']:
        v['span'] = JL.span(v)
    Rj = json.load(open(jres))
    same_j = (Counter(JL.tk(t) for t in Res['tracks']) == Counter(JL.tk(t) for t in Rj['tracks']) and
              Counter(JL.vk(v) for v in Res['vias']) == Counter(JL.vk(v) for v in Rj['vias']))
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
        len(dt), len(dv), same_j), problems=pbad + [J.desc('t', t) for t in dt][:6] + [J.desc('v', v) for v in dv][:6])
    copen = sum(oc.values())
    g.put('route_conn', 'PASS' if copen == 0 and ctail and ctail[0].startswith('open connections 0 ') else 'FAIL',
          ' | '.join(ctail) + '; in process %d %s' % (copen, {k: v for k, v in oc.items() if v}), open=copen,
          problems=['open %s %d' % kv for kv in sorted(oc.items()) if kv[1]][:12])

    # ================================================================ in-process route_check edge 0.40 + keep-outs + SDRAM DRC
    kos, _ = JL.x3_keepouts(pcb)
    ko_path = out + '/base_moved_ko.json'
    Bko = {k: v for k, v in Bn.items() if k != 'outline'}
    Bko['pads'] = Bn['pads'] + JL.ko_pads(kos)
    json.dump(Bko, open(ko_path, 'w', newline='\n'))
    sd_nets, sd_series = JL.sdram_nets(Bc)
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
    g.put('route_check_0.40', 'PASS' if rcc == 0 else 'FAIL', 'in process, edge 0.40 on the new outline, SDRAM rules on %d derived '
          'SDRAM nets, %d X3 keep-outs as obstacles: %s' % (len(sd_nets), len(kos), ' | '.join(lines[-3:])), problems=viol[:12])
    v_res, v_cur = J.drc(Res), J.drc(Bc)
    newd = {k: s for k, s in v_res.items() if k not in v_cur}
    g.put('drc_sdram', 'FAIL' if newd else 'PASS', 'exact DRC (edge 0.30 on each model\'s own outline) with SDRAM rules: current %d, '
          'result %d, new %d, fixed %d' % (len(v_cur), len(v_res), len(newd), sum(1 for k in v_cur if k not in v_res)),
          problems=sorted(newd.values())[:12], new=sorted(newd.values())[:40])

    # ================================================================ ownership
    objs = [('p', p) for p in Res['pads']] + [('t', t) for t in Res['tracks']] + [('v', v) for v in Res['vias']]
    lay = {id(o): layers_of(k, o) for k, o in objs}
    bb = {id(o): J.bbox(k, o) for k, o in objs}
    rem_t = multiset_diff(Bc['tracks'], Res['tracks'], JL.tk)
    rem_v = multiset_diff(Bc['vias'], Res['vias'], JL.vk)
    add_t = multiset_diff(Res['tracks'], Bc['tracks'], JL.tk)
    add_v = multiset_diff(Res['vias'], Bc['vias'], JL.vk)
    kept_t = Counter(JL.tk(t) for t in Bc['tracks']) - Counter(JL.tk(t) for t in rem_t)
    probs, warns = [], []
    nets_touched = sorted({o['net'] for o in rem_t + rem_v + add_t + add_v})
    sd_touched = sorted(set(nets_touched) & set(sd_nets))
    usb_touched = sorted(set(nets_touched) & set(JL.USB_NETS))
    if sd_touched:
        probs.append('SDRAM nets touched: %s' % sd_touched)
    if usb_touched:
        probs.append('USB nets touched: %s' % usb_touched)
    # expected: the movers' nets and every net with copper within 2 mm of J1's old or new footprint
    j1_boxes = []
    for M_ in (Bc, Res):
        jp = [p for p in M_['pads'] if p['ref'] == 'J1']
        if jp:
            j1_boxes.append((min(p['x'] for p in jp) - 3.0, min(p['y'] for p in jp) - 3.0, max(p['x'] for p in jp) + 3.0,
                             max(p['y'] for p in jp) + 3.0))
    expected = {p['net'] for p in Res['pads'] if p['ref'] in movers} | {'GND', 'VCC3V3'}
    for k_, o in [('t', t) for t in Bc['tracks']] + [('v', v) for v in Bc['vias']]:
        if any(near_box(J.bbox(k_, o), b_, 0.0) for b_ in j1_boxes):
            expected.add(o['net'])
    unexpected = sorted(set(nets_touched) - expected - set(sd_nets) - set(JL.USB_NETS))
    if unexpected:
        warns.append('nets outside the expected list touched (not movers\' nets, no copper within 3 mm of J1): %s' % unexpected)
    for t in add_t:
        if t['layer'] in ('L2-GND', 'L5-VCC3V3'):
            probs.append('added track on a plane layer: %s' % J.desc('t', t))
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
    g.put('ownership', 'FAIL' if probs else ('WARN' if warns else 'PASS'),
          'removed %d tracks + %d vias, added %d tracks + %d vias on %d nets %s in %d added cluster(s)' % (
              len(rem_t), len(rem_v), len(add_t), len(add_v), len(nets_touched), nets_touched if len(nets_touched) <= 20 else
              nets_touched[:20] + ['...'], len(clusters)), problems=probs, warnings=warns, clusters=cl_rep,
          removed=[J.desc('t', t) for t in rem_t] + [J.desc('v', v) for v in rem_v],
          added=[J.desc('t', t) for t in add_t] + [J.desc('v', v) for v in add_v], nets_touched=nets_touched)

    # ================================================================ SDRAM copper unchanged
    sd_c = (Counter(JL.tk(t) for t in Bc['tracks'] if t['net'] in sd_nets), Counter(JL.vk(v) for v in Bc['vias'] if v['net'] in sd_nets))
    sd_r = (Counter(JL.tk(t) for t in Res['tracks'] if t['net'] in sd_nets), Counter(JL.vk(v) for v in Res['vias'] if v['net'] in sd_nets))
    sd_pad_moved = sorted('%s-%s' % k for k in mover_keys if bp[k]['net'] in sd_nets)
    sbad = []
    if sd_c != sd_r:
        sbad.append('SDRAM copper changed')
    if sd_pad_moved:
        sbad.append('a moved pad is on an SDRAM net: %s' % sd_pad_moved)
    g.put('sdram', 'FAIL' if sbad else 'PASS', '%d SDRAM nets: %d tracks / %d vias, identical to CURRENT: %s' % (
        len(sd_nets), sum(sd_r[0].values()), sum(sd_r[1].values()), not sbad), problems=sbad)

    # ================================================================ Pmod nets (info)
    pm = {}
    jnets = sorted({p['net'] for p in Res['pads'] if p['ref'] == 'J1'} - {'GND', 'VCC3V3'})
    ja = sorted({p['net'] for p in Res['pads'] if p['ref'] in ('R26', 'R27', 'R28', 'R29', 'R30', 'R31', 'R32', 'R33')} - set(jnets))
    for net in jnets + ja:
        lc = sum(JL.tlen(t) for t in Bc['tracks'] if t['net'] == net)
        lr = sum(JL.tlen(t) for t in Res['tracks'] if t['net'] == net)
        pm[net] = {'len_current': round(lc, 3), 'len_result': round(lr, 3), 'change': round(lr - lc, 3),
                   'vias': [sum(1 for v in Bc['vias'] if v['net'] == net), sum(1 for v in Res['vias'] if v['net'] == net)]}
    g.put('pmod', 'PASS', 'net copper length change (mm): %s' % (', '.join('%s %+.2f' % (n, r['change']) for n, r in pm.items()
                                                                            if abs(r['change']) > 1e-3) or 'none'), nets=pm)

    # ================================================================ via types, edge (new / moved), edge (every object)
    vbad = [J.desc('v', v) for v in add_v if JL.vtype(v) is None]
    g.put('via_types', 'FAIL' if vbad else 'PASS', 'new vias by type %s' % dict(Counter(JL.vtype(v) or 'NOT ALLOWED' for v in add_v)),
          problems=vbad)
    eb, emin = [], 99.0
    mp = [p for p in Res['pads'] if '%s-%s' % (p['ref'], p['pad']) in moved_pads]
    items = [('t', t, min(edge_gap_pt(t['x1'], t['y1'], t['w'] / 2, W, H), edge_gap_pt(t['x2'], t['y2'], t['w'] / 2, W, H))) for t in add_t] + \
            [('v', v, edge_gap_pt(v['x'], v['y'], v['size'] / 2, W, H)) for v in add_v] + [('p', p, edge_gap_pad(p, W, H)) for p in mp]
    for k, o, e in items:
        emin = min(emin, e)
        if e < EDGE_NEW - 1e-4:
            eb.append((J.desc(k, o), round(e, 4)))
    g.put('edge_new', 'FAIL' if eb else 'PASS', 'new / moved copper to the new outline: min %s (rule %.2f)' % (
        round(emin, 4) if items else 'n/a', EDGE_NEW), problems=eb, min_by_item=sorted((round(e, 4), J.desc(k, o)) for k, o, e in items)[:6])
    per_edge = {n_: (99.0, None) for n_ in ('west', 'south', 'east', 'north')}
    east_bad, outside = [], []
    for k, o in objs:
        gs = edge_gaps(J.bbox(k, o), W, H)
        for n_, gg in zip(('west', 'south', 'east', 'north'), gs):
            if gg < per_edge[n_][0]:
                per_edge[n_] = (round(gg, 4), J.desc(k, o))
        if gs[2] < EDGE_NEW - 1e-4:
            east_bad.append((round(gs[2], 4), J.desc(k, o)))
        if min(gs) < -1e-6:
            outside.append((round(min(gs), 4), J.desc(k, o)))
    east_bad.sort()
    j1pads = [p for p in Res['pads'] if p['ref'] == 'J1']
    j1e = min(W - (p['x'] + p['w'] / 2) for p in j1pads) if j1pads else None
    cur_east = min(L.W_OLD - J.bbox(k, o)[2] for k, o in [('p', p) for p in Bc['pads']] + [('t', t) for t in Bc['tracks']] + [('v', v) for v in Bc['vias']])
    g.put('edge_all', 'FAIL' if east_bad or outside else 'PASS',
          'every copper object to the new east edge x %.4f: min %s (rule %.2f; CURRENT to its edge %.4f); J1 pad copper to the east '
          'edge %s; per edge %s; outside the outline %d' % (W, per_edge['east'][0], EDGE_NEW, cur_east,
                                                            None if j1e is None else round(j1e, 4),
                                                            {k: v[0] for k, v in per_edge.items()}, len(outside)),
          problems=(['outside the outline: %s' % (x,) for x in outside[:8]] + ['< %.2f from the east edge: %s' % (EDGE_NEW, x) for x in east_bad[:8]]),
          per_edge=per_edge, east_below=east_bad[:60], outside=outside[:60], j1_pad_to_east=j1e)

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
                x = JL.pad_on_layer(x0, l) if ka == 'p' else x0
                y = JL.pad_on_layer(y0, l) if kb == 'p' else y0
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

    # ================================================================ hole to hole
    holes = [('v', v) for v in Res['vias']] + [('p', p) for p in Res['pads'] if p['drill'] > 0]
    nk = Counter(JL.vk(v) for v in add_v)
    moved_th = [p for p in mp if p['drill'] > 0]
    subjects = [('v', v) for v in Res['vias'] if nk[JL.vk(v)] > 0] + [('p', p) for p in moved_th]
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
                continue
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
                                                     len(disjoint), HOLE), problems=shared[:12], disjoint_below=disjoint)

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
              len(ov_r), len(ov_c), len(to_r), len(to_c), len(new_touch)), problems=ov_r[:12], warnings=new_touch)

    def uvia_pairs(M, smd):
        outp = {}
        for v in M['vias']:
            if v['span'] == STACK:
                continue
            for p in smd:
                if abs(p['x'] - v['x']) > 2.5 or abs(p['y'] - v['y']) > 2.5 or not set(p['layers']) & set(v['span']):
                    continue
                if via_pad_overlap(v, p) > 1e-4:
                    outp[(JL.vk(v), p['ref'], p['pad'])] = (J.desc('v', v), '%s-%s(%s)' % (p['ref'], p['pad'], p['net']),
                                                             round(via_inside_margin(v, p), 4))
        return outp
    uv_r, uv_c = uvia_pairs(Res, smd_r), uvia_pairs(Bc, smd_c)
    uv_new = [uv_r[k] for k in uv_r if k not in uv_c]
    partial = [r for r in uv_new if r[2] < -1e-4]
    g.put('via_in_smd_new', 'WARN' if partial else 'PASS',
          'microvia-in-SMD-pad pairs: current %d, result %d, new %d (%d not fully inside the pad)' % (
              len(uv_c), len(uv_r), len(uv_new), len(partial)), warnings=partial, new=uv_new)

    # ================================================================ hand-solder gap J1 <-> SMD pads (exact J1 copper)
    P_pre, P_post = L.post_pad_records(pcb, mode)
    j1shape = {k[1]: v['per']['Top']['shape'] for k, v in P_post['pads'].items() if k[0] == 'J1'}
    hg_c = L.hand_gap([p for p in Bc['pads'] if p['ref'] == 'J1'], j1shape, [p for p in smd_c if p['ref'] != 'J1'])
    hg_r = L.hand_gap(j1pads, j1shape, [p for p in smd_r if p['ref'] != 'J1'])
    hbad, hwarn, hrow = [], [], {}
    for side in ('Top Layer', 'Bottom Layer'):
        rc_ = [r for r in hg_c if r[3] == side]
        rr_ = [r for r in hg_r if r[3] == side]
        base = rc_[0][0] if rc_ else None
        hrow[side] = {'rev2_min': rc_[0] if rc_ else None, 'result_min': rr_[0] if rr_ else None, 'result_nearest': rr_[:6]}
        for r in rr_:
            if r[0] < L.HAND_GAP - 1e-4:
                hbad.append(r)
            elif base is not None and r[0] < base - 1e-4:
                hwarn.append(r + ('below the Rev 2 %s minimum %.4f' % (side.split()[0], base),))
    g.put('hand_gap', 'FAIL' if hbad else ('WARN' if hwarn else 'PASS'),
          'J1 copper (square pin 1, octagons) to SMD pad copper: Top min %s (Rev 2 %s), Bottom min %s (Rev 2 %s); < %.2f: %d' % (
              hrow['Top Layer']['result_min'][:3] if hrow['Top Layer']['result_min'] else None,
              hrow['Top Layer']['rev2_min'][0] if hrow['Top Layer']['rev2_min'] else None,
              hrow['Bottom Layer']['result_min'][:3] if hrow['Bottom Layer']['result_min'] else None,
              hrow['Bottom Layer']['rev2_min'][0] if hrow['Bottom Layer']['rev2_min'] else None, L.HAND_GAP, len(hbad)),
          problems=hbad[:12], warnings=hwarn[:12], sides=hrow)

    # ================================================================ X3 G1 / G2 rings, X3 keep-outs
    gpads = [p for p in Res['pads'] if p['ref'] == 'X3' and p['pad'] in ('G1', 'G2')]

    def ring_rows(M):
        rows = {}
        for v in M['vias']:
            if v['span'] != STACK:
                continue
            for p in gpads:
                d = pt_rect(v['x'], v['y'], p) - v['size'] / 2
                if d < JL.G_RING - 1e-4:
                    rows[(JL.vk(v), p['pad'])] = (round(d, 4), J.desc('v', v))
        return rows
    rr, rc_ = ring_rows(Res), ring_rows(Bc)
    gbad = ['%s %.4f from %s' % (dv[1], dv[0], k[1]) for k, dv in rr.items() if k not in rc_ or dv[0] < rc_[k][0] - 1e-6]
    g.put('g_ring', 'FAIL' if gbad else 'PASS', 'through vias with the land edge < %.2f from X3 G1/G2: %d (current %d)' % (
        JL.G_RING, len(rr), len(rc_)), problems=gbad)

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
    near_new = ko_hits({'tracks': add_t, 'vias': add_v, 'pads': mp}, 0.09)
    kbad = ['overlap %s' % (r,) for r in ov_new] + ['new copper within 0.09: %s' % (r,) for r in near_new]
    g.put('keepouts', 'FAIL' if kbad else 'PASS', 'X3 Top keep-outs: Top copper overlapping one %d (current %d), new %d; new / moved '
          'copper within 0.09: %d' % (len(ov_res), len(ov_cur), len(ov_new), len(near_new)), problems=kbad[:12])

    # ================================================================ USB pair + L2 reference
    ub, ur = J.usb_metrics(Bc), J.usb_metrics(Res)
    h_c = hashlib.md5(json.dumps(ub['geom']).encode()).hexdigest()
    h_r = hashlib.md5(json.dumps(ur['geom']).encode()).hexdigest()
    pair = [t for t in Res['tracks'] if t['net'] in JL.USB_NETS]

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
    if h_r != h_c or h_r != '8e4660cf3c4d702dc00fb57ce9212718':
        ubad.append('geometry hash %s (current %s, required 8e4660cf3c4d702dc00fb57ce9212718)' % (h_r, h_c))
    if abs(ur['P_mm'] - ub['P_mm']) > 1e-4 or abs(ur['N_mm'] - ub['N_mm']) > 1e-4:
        ubad.append('lengths P %.4f N %.4f (current %.4f / %.4f)' % (ur['P_mm'], ur['N_mm'], ub['P_mm'], ub['N_mm']))
    if ur['min_gap_mm'] < ub['min_gap_mm'] - 1e-6:
        ubad.append('pair gap %.4f < %.4f' % (ur['min_gap_mm'], ub['min_gap_mm']))
    if l2new:
        ubad.append('new L2 voids / vias within %.2f of the pair: %s' % (AIM, l2new))
    g.put('usb', 'FAIL' if ubad else 'PASS', 'hash %s (current %s), P %.4f N %.4f, min gap %.4f; L2 voids within %.2f: %d (current %d), new %d' % (
        h_r, h_c, ur['P_mm'], ur['N_mm'], ur['min_gap_mm'], AIM, len(l2r), len(l2c), len(l2new)), problems=ubad, geom_hash=h_r)

    # ================================================================ lasers and via totals
    def vcount(M):
        c = Counter(JL.vtype(v) or 'other' for v in M['vias'])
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

    # ================================================================ octilinear new copper, junction angles
    sys.path.insert(3, L.JTAG_FINAL)
    import fix_checks as FC
    ex = [x.get('track') for x in P.get('octi_exempt', [])]

    def off45(t):
        an = math.degrees(math.atan2(t['y2'] - t['y1'], t['x2'] - t['x1'])) % 360.0
        return abs(((an + 22.5) % 45.0) - 22.5)
    off = [(round(off45(t), 3), J.desc('t', t)) for t in add_t if JL.tlen(t) > 1e-6 and off45(t) > 0.01]
    off_ex = [o for o, t in zip(off, [t for t in add_t if JL.tlen(t) > 1e-6 and off45(t) > 0.01])
              if any(e and JL.tk(dict(e, net=t['net'])) == JL.tk(t) for e in ex)]
    off_bad = [o for o in off if o not in off_ex]
    jn = FC.junctions(Res, add_t) if add_t else []
    acute = [r for r in jn if r['min_angle'] < 90.0 - 0.01]
    short = [J.desc('t', t) for t in add_t if JL.tlen(t) < 0.06]
    g.put('octilinear', 'FAIL' if off_bad or acute else ('WARN' if off_ex or short else 'PASS'),
          '%d added tracks: off 0/45/90 %d (%d exempted), junctions of added tracks %d, under 90 deg %d; added tracks < 0.06 mm %d' % (
              len(add_t), len(off), len(off_ex), len(jn), len(acute), len(short)),
          problems=off_bad[:12] + ['acute %s' % (r,) for r in acute[:8]], warnings=off_ex + short[:8], junctions=jn[:40])

    # ================================================================ planes
    import planeweb as PW
    with contextlib.redirect_stdout(io.StringIO()):
        pwr, pwc = PW.run(Res, 'result'), PW.run(Bc, 'current')
    pbad = []
    for layer in pwr:
        for mode_ in pwr[layer]:
            a_, b_ = len(pwr[layer][mode_]['objects_off_main']), len(pwc[layer][mode_]['objects_off_main'])
            if a_ > b_:
                pbad.append('%s %s: %d plane-net objects off the main pour (current %d): %s' % (
                    layer, mode_, a_, b_, pwr[layer][mode_]['objects_off_main']))
    g.put('planeweb', 'FAIL' if pbad else 'PASS', 'pour model on each model\'s own outline: L2 main %.2f -> %.2f mm2, L5 main %.2f -> '
          '%.2f mm2 (raw); off-main objects %d -> %d' % (
              pwc['L2-GND']['raw']['main_area_mm2'], pwr['L2-GND']['raw']['main_area_mm2'], pwc['L5-VCC3V3']['raw']['main_area_mm2'],
              pwr['L5-VCC3V3']['raw']['main_area_mm2'], sum(len(pwc[l][m]['objects_off_main']) for l in pwc for m in pwc[l]),
              sum(len(pwr[l][m]['objects_off_main']) for l in pwr for m in pwr[l])), problems=pbad)

    # ================================================================ thermal relief
    sr, sc = RF.spokes(Res), RF.spokes(Bc)
    keyp = ('J1-5', 'J1-11', 'J1-6', 'J1-12', 'JP3-3', 'JP4-3')
    rbad, rwarn = [], []
    for key in keyp:
        r_ = sr.get(key)
        if r_ is None:
            rbad.append('%s not on its plane layer' % key)
        elif r_['ok'] == 0:
            rbad.append('%s: no thermal spoke reaches the %s pour (model)' % (key, r_['layer']))
        elif r_['ok'] < 4:
            rwarn.append('%s: %d of 4 spokes on %s (model): %s' % (key, r_['ok'], r_['layer'],
                                                                   [(s['dir'], s['nearest'], s['clear_margin']) for s in r_['spokes'] if not s['ok']]))
    for key, r_ in sr.items():
        if key in keyp:
            continue
        if key in sc and r_['ok'] < sc[key]['ok']:
            (rbad if r_['ok'] == 0 else rwarn).append('%s spokes %d -> %d on %s (model)' % (key, sc[key]['ok'], r_['ok'], r_['layer']))
    g.put('relief', 'FAIL' if rbad else ('WARN' if rwarn else 'PASS'), 'thermal spokes (model, 0.15 / gap 0.20): %s; other TH plane '
          'pads losing spokes %d' % (', '.join('%s %s->%s' % (k, sc.get(k, {}).get('ok'), sr.get(k, {}).get('ok')) for k in keyp),
                                     sum(1 for k, r_ in sr.items() if k in sc and k not in keyp and r_['ok'] < sc[k]['ok'])),
          problems=rbad, warnings=rwarn)

    # ================================================================ bodies
    D = json.load(open(L.JTAG_COMPS))
    for c in D['comps']:
        if c['ref'] in new:
            c['rot'], c['layer'] = new[c['ref']]['rot'], new[c['ref']]['layer']
    comps_new = out + '/comps_j1.json'
    json.dump(D, open(comps_new, 'w', newline='\n'))
    rc, txt = run([PY, '-B', 'body_check.py', res_path, '--comps', comps_new], out + '/body_check.txt')
    rc0, txt0 = run([PY, '-B', 'body_check.py', L.CURRENT, '--comps', L.JTAG_COMPS], out + '/body_check_current.txt')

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
        len(f_res), len(f_cur), len(new_f), len(bbad), sum(1 for k in f_cur if k not in f_res)), problems=bbad, warnings=bwarn)
    parts_r = BC.build(Res, D)
    parts_c = BC.build(Bc, D0)

    def cc(parts, refs):
        rows = {}
        for ref in refs:
            s = 'Top' if D['comps'][[c['ref'] for c in D['comps']].index(ref)]['layer'] == 'TOP' else 'Bottom'
            mine = parts[s].get(ref, {}).get('body', [])
            lst = []
            for other, v in parts[s].items():
                if other.split('[')[0] == ref:
                    continue
                rule = CC_X2 if other.startswith('X2') else CC_RULE
                for x in mine:
                    for y in v['body']:
                        lst.append((round(BC.gap(x, y), 4), other, rule))
            lst.sort(key=lambda r: r[0] - r[2])
            rows[ref] = {'side': s, 'body': [[round(u, 4) for u in b] for b in mine], 'nearest': lst[:3],
                         'below_rule': [r for r in lst if r[0] < r[2] - 1e-4]}
        return rows
    ccr, ccc = cc(parts_r, movers), cc(parts_c, movers)
    cbad = [(ref, r) for ref, v in ccr.items() for r in v['below_rule'] if r not in ccc[ref]['below_rule']]
    g.put('comp_clearance', 'FAIL' if cbad else 'PASS', 'movers\' bodies below Altium Component Clearance (%.3f, X2 %.2f), new: %d; '
          'nearest %s' % (CC_RULE, CC_X2, len(cbad), {r: v['nearest'][:1] for r, v in ccr.items()}), problems=cbad, result=ccr)

    # ================================================================ outside the outline: bodies, J1's Mechanical 7 outline, silk ink
    obad = []
    body_east = []
    for side in ('Top', 'Bottom'):
        for ref, v in parts_r[side].items():
            for b_ in v['body']:
                body_east.append((round(W - b_[2], 4), side, ref))
                if b_[2] > W + 1e-6:
                    obad.append('%s body %s past the east edge by %.4f' % (ref, [round(u, 3) for u in b_], b_[2] - W))
    body_east.sort()
    mech7 = []
    if pl and pl.get('owned_primitives_ride_along'):
        dxj = j1d[0] if j1d else 0.0
        for o in pl['owned_primitives_ride_along']:
            if o['layer'] == 'Mechanical 7':
                mech7.append(round(o['box'][2] + dxj, 4))
    if mech7 and max(mech7) > W + 1e-6:
        obad.append('J1 Mechanical 7 outline reaches x %.4f past the edge %.4f' % (max(mech7), W))

    # ================================================================ solder-mask webs
    import sliver as SL
    js = L.jtag_state()
    P_res = SK.patch_pcb(P_post, cur, {r: new[r] for r in movers}, {})
    wc = SK.webs(Bc, P_post)
    wr = SK.webs(Res, P_res)
    kc = {SK.web_key(r): r for r in wc['rows']}
    kr = {SK.web_key(r): r for r in wr['rows']}
    below_c = [r for r in wc['rows'] if r[0] < wc['rule'] - SL.EPS]
    below_r = [r for r in wr['rows'] if r[0] < wr['rule'] - SL.EPS]
    newweb = [SK.web_str(r) for k, r in sorted(kr.items(), key=lambda kv: kv[1][0]) if k not in kc or abs(kc[k][0] - r[0]) > 1e-6]
    gone = [SK.web_str(r) for k, r in sorted(kc.items(), key=lambda kv: kv[1][0]) if k not in kr or abs(kr[k][0] - r[0]) > 1e-6]
    mover_rows = []
    for side in SL.SIDES:
        for o in [o for o in wr['O'][side] if o['ref'] in movers]:
            best = []
            for q in wr['O'][side]:
                if q is o or abs(q['x'] - o['x']) > 2.5 or abs(q['y'] - o['y']) > 2.5:
                    continue
                best.append((round(SL.gap(o, q), 4), '%s-%s' % (q['ref'], q['pad']), q['net']))
            best.sort()
            mover_rows.append({'pad': '%s-%s' % (o['ref'], o['pad']), 'net': o['net'], 'side': side,
                               'nearest_webs': [b[:2] for b in best if b[0] >= SL.TOUCH][:3],
                               'merged_with': [b[1:] for b in best if b[0] < SL.TOUCH]})
    sbad = []
    if below_r:
        sbad.append('%d webs below %.3f: %s' % (len(below_r), wr['rule'], [SK.web_str(r) for r in below_r[:6]]))
    if wr['warn']:
        sbad.append('pad size mismatch model vs patched PcbDoc record: %s' % wr['warn'][:6])
    merged = [(m['pad'], q) for m in mover_rows for q in m['merged_with'] if q[1] != m['net']]
    if merged:
        sbad.append('a moved pad\'s mask opening merges with another net\'s opening (no dam): %s' % merged)
    lines = ['sliver rule %.4f; current: %d webs < 0.11 (%d < rule), result: %d < 0.11 (%d < rule)' % (
        wr['rule'], len(wc['rows']), len(below_c), len(wr['rows']), len(below_r))]
    lines += ['  NEW/CHANGED ' + s for s in newweb] + ['  GONE ' + s for s in gone] + ['  mover %s' % m for m in mover_rows]
    open(out + '/sliver.txt', 'w', newline='\n').write('\n'.join(lines) + '\n')
    g.put('sliver', 'FAIL' if sbad else ('WARN' if newweb else 'PASS'),
          'webs < 0.10: %d (current %d); < 0.11: %d (current %d); new or changed < 0.11: %d; moved pad openings %d' % (
              len(below_r), len(below_c), len(wr['rows']), len(wc['rows']), len(newweb), len(mover_rows)),
          problems=sbad, warnings=newweb[:12], new_or_changed=newweb, gone=gone)

    # ================================================================ silk
    Gc = JS.run_geom(pcb, L.CURRENT, L.JTAG_COMPS, out + '/geom_cur.json', Bc)
    Gr = JS.run_geom(pcb, res_path, comps_new, out + '/geom_res.json', Res)
    SK.set_mask(Gc, P_post)
    SK.set_mask(Gr, P_res)
    i_c = JS.apply_jtag(Gc, mode)
    i_r = JS.apply_jtag(Gr, mode)
    info = JS.apply_j1(Gr, cur, new, spots)
    lines, sbad, swarn = [], list(i_c['problems']) + list(i_r['problems']) + list(info['problems']), []
    fc, fr = {}, {}
    for metric in ('copper', 'opening'):
        fc[metric], fr[metric] = SK.full(Gc, metric), SK.full(Gr, metric)
        nw = [f for f in fr[metric] if f not in fc[metric]]
        lines.append('%s metric: current %d findings, result %d, new %d' % (metric, len(fc[metric]), len(fr[metric]), len(nw)))
        lines += ['  NEW %s | %s | %.4f' % f for f in nw]
        if nw:
            (sbad if metric == 'copper' else swarn).append('%d new %s-metric silk findings: %s' % (len(nw), metric, nw[:6]))
    x2r = SK.x2_labels(Gr)
    for name, r_ in x2r.items():
        if 'problem' in r_:
            sbad.append('X2 label %s: %s' % (name, r_['problem']))
            continue
        for metric in ('copper', 'opening'):
            if r_['below_' + metric]:
                sbad.append('X2 label %s below 0.254 (%s): %s' % (name, metric, r_['below_' + metric]))
    changing = cut or bool(movers)
    tinfo, rinfo = info['title'], info['rev']
    trep = rrep = None
    if changing:
        if spots.get('title') is None or spots['title'].get('text') != L.TITLE_TO:
            sbad.append('the change needs spots "title" {"text": %r, "x", "y"} (Top): got %r' % (L.TITLE_TO, spots.get('title')))
        if spots.get('rev') is None or spots['rev'].get('text') != L.REV_TEXT:
            sbad.append('the change needs spots "rev" {"text": %r, "x", "y", mirrored Bottom}: got %r' % (L.REV_TEXT, spots.get('rev')))
    elif spots.get('title') is not None or spots.get('rev') is not None:
        swarn.append('null placement with a title / rev change in the spot file')
    if tinfo and not tinfo['changed'] and (tinfo['before'] != {k: v for k, v in tinfo['after'].items() if k != 'idx'} or
                                           tinfo['before']['text'] != L.TITLE_FROM):
        sbad.append('title recorded unchanged but its text / box changed: %s' % tinfo)
    if tinfo and tinfo['changed']:
        trep = JS.text_report(Gr, tinfo['after']['idx'])
        for metric in ('copper', 'opening'):
            if trep['below_' + metric]:
                sbad.append('title %r below 0.254 (%s): %s' % (tinfo['after']['text'], metric, trep['below_' + metric]))
        if trep['bodies_hit']:
            sbad.append('title over a Top body: %s' % trep['bodies_hit'])
    if rinfo:
        rrep = JS.text_report(Gr, rinfo['idx'])
        for metric in ('copper', 'opening'):
            if rrep['below_' + metric]:
                sbad.append('REV text below 0.254 (%s): %s' % (metric, rrep['below_' + metric]))
        if rrep['bodies_hit']:
            sbad.append('REV text under a Bottom body (not readable): %s' % rrep['bodies_hit'])
        jb = [p for p in Gr['pads'] if p['ref'] == 'J1' and p['side'] == 'Bottom']
        if jb:
            import silkgeo as S
            jg = min(S.pad_box_gap(p, rinfo['box'], 'copper') for p in jb)
            rrep['gap_to_j1_pads'] = round(jg, 4)
            if jg < IRON:
                swarn.append('REV text %.2f mm from J1\'s pads (Bottom): the soldering iron works there' % jg)
    dots_c, dots_r = JS.dot_report(Gc), JS.dot_report(Gr)
    if len(dots_r) != 1 or len(dots_c) != 1:
        sbad.append('J1 pin-1 dot: %d on CURRENT, %d after (need 1)' % (len(dots_c), len(dots_r)))
    else:
        dc, dr_ = dots_c[0], dots_r[0]
        jdx = (j1d or (0.0, 0.0))
        if abs(dr_['at'][0] - dc['at'][0] - jdx[0]) > 1e-3 or abs(dr_['at'][1] - dc['at'][1] - jdx[1]) > 1e-3:
            sbad.append('J1 dot moved %s, J1 moved %s' % ([round(dr_['at'][i] - dc['at'][i], 4) for i in (0, 1)], jdx))
        if dr_['below_copper']:
            sbad.append('J1 dot below 0.254 (copper): %s' % dr_['below_copper'])
        if dr_['below_opening']:
            swarn.append('J1 dot below 0.254 (opening): %s' % dr_['below_opening'])
        if dr_['nearest_pad_copper'][0][1] != 'J1-1':
            sbad.append('J1 dot nearest pad is %s, not J1-1' % (dr_['nearest_pad_copper'],))
    ext_r = JS.overlay_extent(Gr)
    ink_east = [e for e in ext_r if e[0] > W - SS + 1e-4]
    for e in ink_east:
        obad.append('overlay ink %s reaches x %.4f (east edge %.4f - 0.254)' % (e[1], e[0], W))
    g.put('outside', 'FAIL' if obad else 'PASS', 'bodies nearest the east edge %s; J1 Mechanical 7 east x %s; overlay ink east-most %s; '
          'polygons east %s (edge %.4f)' % (body_east[:2], max(mech7) if mech7 else 'n/a', ext_r[:1],
                                             sorted({v[0] for p in exp['polygons'].values() for v in p['vertices']})[-1], W),
          problems=obad[:12], bodies_east=body_east[:6])
    lines.append('title: %s' % json.dumps(tinfo))
    lines.append('title gaps: %s' % json.dumps(trep))
    lines.append('rev: %s' % json.dumps(rinfo))
    lines.append('rev gaps: %s' % json.dumps(rrep))
    lines.append('J1 dot current %s' % json.dumps(dots_c))
    lines.append('J1 dot result  %s' % json.dumps(dots_r))
    lines.append('owned overlay moved: %s' % info['owned_moved'])
    for name, r_ in x2r.items():
        lines.append('X2 label %s: %s' % (name, json.dumps(r_)))
    open(out + '/silk.txt', 'w', newline='\n').write('\n'.join(lines) + '\n')
    g.put('silk', 'FAIL' if sbad else ('WARN' if swarn else 'PASS'),
          'findings copper %d->%d, opening %d->%d; title %s%s; rev %s%s; J1 dot %s' % (
              len(fc['copper']), len(fr['copper']), len(fc['opening']), len(fr['opening']),
              ('%r at (%.2f, %.2f) box %s' % (tinfo['after']['text'], tinfo['after']['x'], tinfo['after']['y'], tinfo['after']['box'])) if tinfo else None,
              (' worst copper %s opening %s' % (trep['worst_copper'], trep['worst_opening'])) if trep else ' (unchanged)',
              ('%r at (%.2f, %.2f) h %.2f / %.2f mirrored box %s' % (rinfo['text'], rinfo['x'], rinfo['y'], rinfo['h'], rinfo['stroke'],
                                                                     rinfo['box'])) if rinfo else 'none',
              (' worst copper %s opening %s, to J1 %s' % (rrep['worst_copper'], rrep['worst_opening'], rrep.get('gap_to_j1_pads'))) if rrep else '',
              ('at %s worst copper %s opening %s' % (dots_r[0]['at'], dots_r[0]['worst_copper'], dots_r[0]['worst_opening'])) if dots_r else None),
          problems=sbad, warnings=swarn, title=tinfo, title_gaps=trep, rev=rinfo, rev_gaps=rrep, dot=dots_r, dot_current=dots_c)

    # ================================================================ mating (J1 pin order, Pmod edge relation, envelopes)
    import mating_gate as MG
    bcur = json.load(open(L.MATING_BOARD_CUR))
    bd = copy.deepcopy(bcur)
    PLJ = json.load(open(L.JTAG_PLACEMENT))
    jm = {r: PLJ['new'][r] for r in PLJ['new']}

    def move_fp(fp, n, padpos):
        fp['pos'], fp['rot'] = [n['x'], n['y']], float(n['rot'])
        for p in fp['pads']:
            q = padpos['%s-%s' % (fp['ref'], p['pad'])]
            hw, hh = (p['box'][2] - p['box'][0]) / 2, (p['box'][3] - p['box'][1]) / 2
            if abs(2 * hw - q['w']) > 1e-3 or abs(2 * hh - q['h']) > 1e-3:
                hw, hh = hh, hw
            p['xy'] = [q['x'], q['y']]
            p['box'] = [round(q['x'] - hw, 4), round(q['y'] - hh, 4), round(q['x'] + hw, 4), round(q['y'] + hh, 4)]
    resp = {'%s-%s' % (p['ref'], p['pad']): p for p in Res['pads']}
    for fp in bd['fps']:
        if fp['ref'] in jm and fp['ref'] not in movers:
            move_fp(fp, jm[fp['ref']], PLJ['pads'])
        if fp['ref'] in movers:
            move_fp(fp, new[fp['ref']], resp)
    bd['outline'] = [[W if abs(x - L.W_OLD) < 1e-3 else x, y] for x, y in bd['outline']]
    table, heights = MG.load_table(), MG.heights_table()
    mres, mfails, mwarns = MG.judge(bd, table, heights, name='rev4_j1', quiet=True)
    mbad = list(mfails)
    j1m = mres.get('J1') or {}
    j1fp = next(f for f in bd['fps'] if f['ref'] == 'J1')
    outer = max(p['xy'][0] for p in j1fp['pads'] if p['pad'] in ('7', '8', '9', '10', '11', '12'))
    inner = max(p['xy'][0] for p in j1fp['pads'] if p['pad'] in ('1', '2', '3', '4', '5', '6'))
    oxs = [x for x, _ in bd['outline']]
    rel = round(max(oxs) - outer, 4)
    if abs(rel - L.J1_EDGE_REL) > J1_REL_TOL:
        mbad.append('J1 outer column (pins 7-12) %.4f mm from the east edge, Rev 2 %.2f: a Pmod module no longer sits as before' % (rel, L.J1_EDGE_REL))
    if not inner < outer:
        mbad.append('J1 pins 7-12 are not the east (edge) column: inner %.4f outer %.4f' % (inner, outer))
    A, t_, resid, mirror = MG.placed(j1fp, table['footprints'][j1fp['pattern']])
    jbody = MG.connector_bodies(j1fp, table['footprints'][j1fp['pattern']], A, t_)
    jbx = max(b[1][2] for b in jbody)
    if jbx > max(oxs) + 1e-6:
        mbad.append('J1 body reaches x %.4f past the edge %.4f' % (jbx, max(oxs)))
    json.dump({'fails': mfails, 'warns': mwarns, 'J1': j1m, 'outline': bd['outline'], 'j1_outer_to_edge': rel,
               'j1_body_east': jbx}, open(out + '/mating.json', 'w', newline='\n'), indent=1, default=str)
    g.put('mating', 'FAIL' if mbad else ('WARN' if mwarns else 'PASS'),
          'mating_gate judge on the KiCad dump with the JTAG + J1-step movers and the outline %s: fails %d, warns %d; J1 side %s, fit '
          'residual %s, mates %s; J1 outer column to the east edge %.4f (Rev 2 %.2f); J1 body east x %.4f (%.4f inside)' % (
              [round(max(oxs), 4), round(max(y for _, y in bd['outline']), 4)], len(mfails), len(mwarns), j1m.get('side'),
              j1m.get('fit_residual'), j1m.get('mates'), rel, L.J1_EDGE_REL, jbx, max(oxs) - jbx),
          problems=mbad[:12], warnings=mwarns[:8])
    return finish(g, rep, out)


def finish(g, rep, out):
    rep['verdict'] = g.verdict()
    rep['checks'] = g.checks
    json.dump(rep, open(out + '/gate.json', 'w', newline='\n'), indent=1, default=str)
    lines = ['gate_j1 %s: %s' % (rep['tag'], rep['verdict'])]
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
