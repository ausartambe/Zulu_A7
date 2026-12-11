"""gate_ld6.py -- gate for the Fab B Rev 3 LD6 move (LD6 to the west of X1, R136 with it; U2 stays).  Read-only on the
project: every output goes to <out_dir>.

    python -B tools/route/rev3/ld6/gate_ld6.py <tag> <base_moved.json> <twin_plan.json> <out_dir> [--spots spots.json]

  base_moved.json  from place_ld6.py: the CURRENT board (route/rev3/fix2/model_saved_eco.json, PcbDoc 5482fda2) with
                   only LD6 / R136 pads relocated.  The new placement is derived from these pads; a placement.json
                   beside it (place_ld6.py) is cross-checked when present.
  twin_plan.json   copper delta on base_moved, emit format, "moves": [] (remove, remove_vias, tracks, vias).
  spots.json       {"label": {"x", "y", "rot", "height", "width"}, "dot": {"x", "y"}}, both optional:
                     label = the free "LD6" Top Overlay text's new anchor (stroke font; height / width = text height /
                             stroke width, default the board's 0.80 / 0.15 and they must stay that);
                     dot   = only to OVERRIDE the cathode dot; by default it rides with LD6 (rotated about the origin).
                   Without --spots the label stays where it is now (37.14, 19.60).
Exit 0 when every check is PASS or WARN, 1 on any FAIL (2 on bad arguments).  Outputs: gate.json (all numbers),
gate.txt (one line per check), the CLI outputs (route_check_official.txt, widthcheck.txt, judge.txt + judge/,
prune.txt, route_conn.txt, body_check.txt, body_check_current.txt), result_model.json, comps_ld6.json,
route_check_edge0.40.txt, sliver.txt, silk.txt, geom_cur.json, geom_res.json.

Built from fix1/gate_fix1.py + final/gate3.py with the CURRENT board = fix2/model_saved_eco.json.  Checks (FAIL rule):
  inputs            CURRENT model md5 4fbc32e5 (FAIL if not), PcbDoc md5 5482fda2 (WARN if not), twin moves [] (FAIL)
  placement         LD6 / R136 pads of base_moved are an Altium placement (re-placed from the derived origin / rot /
                    side within 0.0002), LD6 on TOP, rot a multiple of 90; placement.json agrees (FAIL otherwise)
  base_moved        identical to CURRENT except the four LD6 / R136 pads (FAIL)
  route_check       official CLI, edge 0.30 (FAIL on rc != 0)
  route_check_0.40  in process, edge 0.40, SDRAM-D nets with the SDRAM rules, NEW copper only (FAIL)
  widthcheck        CLI on the plan with the board's Width rules (FAIL on any violation)
  judge             rev2 judge vs CURRENT: emit problems, opens, drc_new, through via in an SMD pad, more duplicate
                    tracks / vias than CURRENT (FAIL)
  drc_sdram         in-process exact DRC with the SDRAM-D patch, result vs CURRENT: new (FAIL)
  prune_stubs       CLI and in process on the result: dead tracks / vias (FAIL)
  route_conn        CLI on the result: open connections (FAIL)
  ownership         removed copper only from the old LD6 / R136 list; kept stacks (U2-54 source, U2 VCC3V3 feed) kept;
                    added copper only on FT-RXTX-LED / NetLD6_A / VCC3V3, touches no pad but LD6 / R136 (and U2-54/55
                    for FT-RXTX-LED), each added cluster touches an LD6 / R136 pad; no new track on L2 / L5; no
                    SDRAM net touched (FAIL)
  via_types         new vias only 0.30/0.15 lasers on Top-L2, L2-L3, L4-L5, L5-Bot, 0.27/0.15 buried L3-L4,
                    0.35/0.20 through (FAIL)
  edge_new          new tracks / vias and the moved pads >= 0.40 from the board edge (FAIL)
  copper_margin     every moved pad / new track / new via to other-net copper on a shared layer: < clearance FAIL,
                    < 0.10 WARN (aim for >= 0.10 where free)
  hole_hole         new vias vs every hole sharing a layer >= 0.24 (FAIL); disjoint pairs listed
  through_over_smd  no through-via land overlapping an SMD pad anywhere (FAIL); new tangent ones WARN
  via_in_smd_new    microvias newly inside an SMD pad (allowed; listed; WARN when not fully inside the pad)
  usb               USB_D_P/N geometry hash 5d6a7101..., P = N = 14.7263, min gap not below CURRENT (FAIL);
                    no new via / void through L2 within 0.10 of the pair (FAIL)
  lasers            counts after (Top-L2, L2-L3, L4-L5, L5-Bot), buried, through: the mark_microvias --expect number
  planeweb          L2 / L5 plane-net objects off the main pour not more than CURRENT (FAIL)
  body_check        CLI, Rev 3 rotations with LD6 / R136 updated, like for like with CURRENT (15): new finding FAIL
  comp_clearance    LD6 / R136 body to every other body on its side >= Altium Component Clearance (0.254; X2 0.05)
  sliver            mask webs with the board's Rules6 (LD6 / R84 1:1): any web < 0.10 FAIL; a moved pad's opening
                    merged with another net's opening (no dam) FAIL; new webs < 0.11 WARN
  silk              both metrics: no silk finding that CURRENT does not have (FAIL); dot: LD6-K the nearest pad, lead
                    >= 0.05, nothing under 0.254, off other bodies (FAIL); label: nothing under 0.254, off bodies,
                    <= 1.00 from LD6's body, the board's text size (FAIL); LD6 not the nearest part to the label WARN
"""
import argparse
import contextlib
import hashlib
import io
import json
import math
import os
import subprocess
import sys
from collections import Counter, OrderedDict

sys.dont_write_bytecode = True
os.environ['PYTHONDONTWRITEBYTECODE'] = '1'
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, 'harness'))
import ld6lib as L  # noqa: E402

TOOLS = L.TOOLS
sys.path.insert(0, TOOLS)
sys.path.insert(0, TOOLS + '/route/rev2/judge')
import route_conn as C  # noqa: E402
import router as R  # noqa: E402
import prune_stubs as PS  # noqa: E402
import judge as J  # noqa: E402
import compose_plan as CP  # noqa: E402
import body_check as BC  # noqa: E402
import silk_ld6 as SK  # noqa: E402

PY = sys.executable
STACK = R.STACK
W, H = 69.85, 25.4
EDGE_NEW = 0.40
AIM = 0.10
HOLE = 0.24
MIN_LEAD = 0.05
LABEL_MAX_GAP = 1.00
CC_RULE, CC_X2 = 0.254, 0.05
SS = 0.254
VIA_TYPES = {('Top Layer', 'L2-GND', 0.30, 0.15): 'laser Top-L2', ('L2-GND', 'L3-SIG', 0.30, 0.15): 'laser L2-L3',
             ('L4-SIG', 'L5-VCC3V3', 0.30, 0.15): 'laser L4-L5', ('L5-VCC3V3', 'Bottom Layer', 0.30, 0.15): 'laser L5-Bot',
             ('L3-SIG', 'L4-SIG', 0.27, 0.15): 'buried L3-L4', ('Top Layer', 'Bottom Layer', 0.35, 0.20): 'through'}


def run(cmd, out_txt):
    r = subprocess.run(cmd, cwd=TOOLS, capture_output=True, text=True, env=dict(os.environ, PYTHONDONTWRITEBYTECODE='1'))
    txt = r.stdout + (('\n[stderr]\n' + r.stderr) if r.stderr.strip() else '')
    open(out_txt, 'w', newline='\n').write(txt)
    return r.returncode, txt


def tlen(t):
    return math.hypot(t['x2'] - t['x1'], t['y2'] - t['y1'])


def vtype(v):
    s = L.span(v)
    return VIA_TYPES.get((s[0], s[-1], round(v['size'], 4), round(v['hole'], 4)))


def is_laser(v):
    t = vtype(v)
    return bool(t) and t.startswith('laser')


def layers_of(k, o):
    if k == 'p':
        return set(J.pad_layers(o))
    if k == 't':
        return {o['layer']}
    return set(o['span'])


def bbox(k, o):
    return J.bbox(k, o)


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
    """real X1 shell slot 0.60 x 1.30 (long along y) vs a via hole (gate3.py)"""
    yy = min(max(v['y'], p['y'] - 0.35), p['y'] + 0.35)
    return math.hypot(p['x'] - v['x'], yy - v['y']) - 0.30 - v['hole'] / 2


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


def main():
    ap = argparse.ArgumentParser(description='Fab B Rev 3 LD6 move gate')
    ap.add_argument('tag')
    ap.add_argument('base_moved')
    ap.add_argument('twin')
    ap.add_argument('out')
    ap.add_argument('--spots', default=None)
    a = ap.parse_args()
    out = os.path.abspath(a.out)
    os.makedirs(out, exist_ok=True)
    bn_path, twin_path = os.path.abspath(a.base_moved), os.path.abspath(a.twin)
    g = Gate()
    rep = OrderedDict(tag=a.tag, base_moved=bn_path, twin=twin_path, spots=os.path.abspath(a.spots) if a.spots else None)

    # ================================================================ inputs
    P = json.load(open(twin_path))
    Bc = json.load(open(L.CURRENT))
    Bn = json.load(open(bn_path))
    spots = json.load(open(a.spots)) if a.spots else {}
    for M in (Bc, Bn):
        for v in M['vias']:
            v['span'] = L.span(v)
    for k in ('remove', 'remove_vias'):
        P.setdefault(k, [])
    md = {'current_model': L.md5(L.CURRENT), 'pcb': L.md5(L.PCB), 'base_moved': L.md5(bn_path), 'twin': L.md5(twin_path)}
    bad = []
    if md['current_model'] != L.CURRENT_MD5:
        bad.append('CURRENT model md5 %s != %s' % (md['current_model'], L.CURRENT_MD5))
    if P.get('moves'):
        bad.append('twin plan has moves (must be [] on base_moved)')
    st = 'FAIL' if bad else ('WARN' if md['pcb'] != L.PCB_MD5 else 'PASS')
    g.put('inputs', st, 'current %s, pcb %s%s, base_moved %s, twin %s (%d+%d removed, %d+%d added)' % (
        md['current_model'][:8], md['pcb'][:8], '' if md['pcb'] == L.PCB_MD5 else ' (NOT 5482fda2)', md['base_moved'][:8],
        md['twin'][:8], len(P['remove']), len(P['remove_vias']), len(P['tracks']), len(P['vias'])), md5=md, problems=bad)
    if bad:
        return finish(g, rep, out)

    # ================================================================ placement
    cur = L.derive(Bc)
    new = L.derive(Bn)
    probs = []
    bp = {(p['ref'], p['pad']): p for p in Bc['pads']}
    nb = {(p['ref'], p['pad']): p for p in Bn['pads']}
    for ref in L.MOVERS:
        n = new[ref]
        if n['angle_off_quarter'] > 1e-3:
            probs.append('%s pads are turned %.4f deg off a quarter turn' % (ref, n['angle_off_quarter']))
        for q in L.place_pads(bp, ref, n['x'], n['y'], n['rot'], n['layer']):
            p = nb[(q['ref'], q['pad'])]
            if abs(p['x'] - q['x']) > 2e-4 or abs(p['y'] - q['y']) > 2e-4 or abs(p['w'] - q['w']) > 2e-4 or \
                    abs(p['h'] - q['h']) > 2e-4 or p['layers'] != q['layers'] or p['net'] != q['net']:
                probs.append('%s-%s in base_moved %s is not the Altium placement %s' % (
                    q['ref'], q['pad'], {k: p[k] for k in ('x', 'y', 'w', 'h', 'layers')}, {k: q[k] for k in ('x', 'y', 'w', 'h', 'layers')}))
    if new['LD6']['layer'] != 'TOP':
        probs.append('LD6 is not on TOP')
    pl_path = os.path.join(os.path.dirname(bn_path), 'placement.json')
    pl = json.load(open(pl_path)) if os.path.exists(pl_path) else None
    dot0, label0, _ = L.ld6_silk()
    dot_new = L.owned_move(dot0['cx'], dot0['cy'], 'LD6', new, cur) if new['LD6']['layer'] == 'TOP' else None
    if pl:
        for ref in L.MOVERS:
            q = pl['new'][ref]
            n = new[ref]
            if abs(q['x'] - n['x']) > 2e-4 or abs(q['y'] - n['y']) > 2e-4 or q['rot'] != n['rot'] or q['layer'] != n['layer']:
                probs.append('placement.json %s %s != pads %s' % (ref, q, n))
        if dot_new and (abs(pl['dot']['x'] - dot_new[0]) > 2e-4 or abs(pl['dot']['y'] - dot_new[1]) > 2e-4):
            probs.append('placement.json dot %s != %s' % (pl['dot'], dot_new))
    rep['placement'] = {'current': cur, 'new': new, 'placement_json': pl_path if pl else None,
                        'dot_rides_to': [round(v, 4) for v in dot_new] if dot_new else None,
                        'dot_override': spots.get('dot')}
    g.put('placement', 'FAIL' if probs else 'PASS', 'LD6 (%.4f, %.4f) r%.0f %s, R136 (%.4f, %.4f) r%.0f %s; dot -> %s%s' % (
        new['LD6']['x'], new['LD6']['y'], new['LD6']['rot'], new['LD6']['layer'], new['R136']['x'], new['R136']['y'],
        new['R136']['rot'], new['R136']['layer'], rep['placement']['dot_rides_to'],
        ' (placement.json agrees)' if pl and not probs else ''), problems=probs)
    if new['LD6']['layer'] != 'TOP':
        return finish(g, rep, out)

    # ================================================================ base_moved == CURRENT but the movers' pads
    pk = lambda p: (p['ref'], p['pad'], p['net'], round(p['x'], 4), round(p['y'], 4), round(p['w'], 4), round(p['h'], 4),  # noqa: E731
                    tuple(p['layers']), round(p['drill'], 4), p['shape'])
    other_c = Counter(pk(p) for p in Bc['pads'] if (p['ref'], p['pad']) not in L.MOVER_PADS)
    other_n = Counter(pk(p) for p in Bn['pads'] if (p['ref'], p['pad']) not in L.MOVER_PADS)
    probs = []
    if other_c != other_n:
        probs.append('pads other than LD6/R136 differ: %s' % list((other_c - other_n) + (other_n - other_c))[:6])
    if Counter(L.tk(t) for t in Bc['tracks']) != Counter(L.tk(t) for t in Bn['tracks']):
        probs.append('tracks differ from CURRENT')
    if Counter(L.vk(v) for v in Bc['vias']) != Counter(L.vk(v) for v in Bn['vias']):
        probs.append('vias differ from CURRENT')
    if Bc['board'] != Bn['board'] or Bc['planes'] != Bn['planes']:
        probs.append('board / planes differ')
    if sorted((p['ref'], p['pad']) for p in Bn['pads'] if p['ref'] in L.MOVERS) != sorted(L.MOVER_PADS):
        probs.append('LD6/R136 pad set differs')
    moved_pads = sorted('%s-%s' % k for k in L.MOVER_PADS if (round(bp[k]['x'], 4), round(bp[k]['y'], 4), tuple(bp[k]['layers']))
                        != (round(nb[k]['x'], 4), round(nb[k]['y'], 4), tuple(nb[k]['layers'])))
    g.put('base_moved', 'FAIL' if probs else 'PASS', 'only LD6/R136 pads may differ from CURRENT; moved: %s' % (moved_pads or 'none'),
          problems=probs, moved_pads=moved_pads, counts=[len(Bn['pads']), len(Bn['tracks']), len(Bn['vias'])])

    # ================================================================ official CLIs
    rc, txt = run([PY, '-B', 'route_check.py', twin_path, bn_path], out + '/route_check_official.txt')
    tail = txt.strip().splitlines()[-3:]
    g.put('route_check', 'PASS' if rc == 0 else 'FAIL', 'official CLI, edge 0.30: ' + ' | '.join(tail), rc=rc)
    rc, txt = run([PY, '-B', 'widthcheck.py', L.PCB, twin_path, L.EXTRA_CLASSES], out + '/widthcheck.txt')
    tail = txt.strip().splitlines()[-1:]
    nbad = sum(1 for l in txt.splitlines() if l.startswith('WIDTH '))
    g.put('widthcheck', 'PASS' if rc == 0 and nbad == 0 and 'width violations 0 ' in txt else 'FAIL',
          ' | '.join(tail), rc=rc, violations=nbad)
    rc, txt = run([PY, '-B', TOOLS + '/route/rev2/judge/judge.py', bn_path, L.CURRENT, twin_path, out + '/judge'],
                  out + '/judge.txt')
    jo = json.load(open(out + '/judge/judge.json'))
    jres = os.path.join(out, 'judge', 'result.json')
    # duplicates on CURRENT (the judge counts them on its result only)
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
        problems=jbad, drc_new=jo['drc_new'][:40], emit_problems=jo['emit_problems'][:20],
        uvia_in_smd_pad_new=jo['uvia_in_smd_pad_new'], counts=jo['counts'])
    rc, txt = run([PY, '-B', 'prune_stubs.py', jres], out + '/prune.txt')
    ptail = txt.strip().splitlines()[-1:]
    rc2, txt2 = run([PY, '-B', 'route_conn.py', jres], out + '/route_conn.txt')
    ctail = txt2.strip().splitlines()[:1]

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
        len(dt), len(dv), same_j), problems=pbad,
        dead=[J.desc('t', t) for t in dt][:20] + [J.desc('v', v) for v in dv][:20])
    copen = sum(oc.values())
    g.put('route_conn', 'PASS' if copen == 0 and ctail and ctail[0].startswith('open connections 0 ') else 'FAIL',
          ' | '.join(ctail) + '; in process %d %s' % (copen, {k: v for k, v in oc.items() if v}), open=copen)

    # ================================================================ in-process route_check edge 0.40 + SDRAM DRC
    R.SDRAM |= {'SDRAM-D%d' % i for i in range(16)}
    import route_check as RC
    R.EDGE = EDGE_NEW
    buf = io.StringIO()
    argv = sys.argv[:]
    sys.argv[:] = ['route_check.py', twin_path, bn_path]
    with contextlib.redirect_stdout(buf):
        rcc = RC.main()
    sys.argv[:] = argv
    R.EDGE = 0.30
    open(out + '/route_check_edge0.40.txt', 'w', newline='\n').write(buf.getvalue())
    lines = buf.getvalue().strip().splitlines()
    g.put('route_check_0.40', 'PASS' if rcc == 0 else 'FAIL', 'in process, edge 0.40, SDRAM-D rules: ' + ' | '.join(lines[-3:]),
          violations=[l.strip() for l in lines if l.startswith('  ')][:20])
    v_res, v_cur = J.drc(Res), J.drc(Bc)
    newd = {k: s for k, s in v_res.items() if k not in v_cur}
    g.put('drc_sdram', 'FAIL' if newd else 'PASS', 'exact DRC with SDRAM-D rules: current %d, result %d, new %d, fixed %d' % (
        len(v_cur), len(v_res), len(newd), sum(1 for k in v_cur if k not in v_res)), new=sorted(newd.values())[:30])

    # ================================================================ ownership: what was removed / added
    rem_t = multiset_diff(Bc['tracks'], Res['tracks'], L.tk)
    rem_v = multiset_diff(Bc['vias'], Res['vias'], L.vk)
    add_t = multiset_diff(Res['tracks'], Bc['tracks'], L.tk)
    add_v = multiset_diff(Res['vias'], Bc['vias'], L.vk)
    allow_t, allow_v = Counter(L.old_track_keys()), Counter(L.old_via_keys())
    probs = []
    have_t, have_v = Counter(L.tk(t) for t in Bc['tracks']), Counter(L.vk(v) for v in Bc['vias'])
    for k in allow_t:
        assert have_t[k] == 1, ('old LD6 track not on CURRENT exactly once', k)
    for k in allow_v:
        assert have_v[k] == 1, ('old LD6 via not on CURRENT exactly once', k)
    for k in L.keep_via_keys():
        assert have_v[k] == 1, ('kept via not on CURRENT', k)
    for t in rem_t:
        if allow_t[L.tk(t)] <= 0:
            probs.append('removed track not in the old LD6/R136 list: %s' % J.desc('t', t))
        allow_t[L.tk(t)] -= 1
    for v in rem_v:
        if allow_v[L.vk(v)] <= 0:
            probs.append('removed via not in the old LD6/R136 list: %s' % J.desc('v', v))
        allow_v[L.vk(v)] -= 1
    res_v = Counter(L.vk(v) for v in Res['vias'])
    for k in L.keep_via_keys():
        if res_v[k] < 1:
            probs.append('kept via removed: %s' % (k,))
    for t in add_t:
        if t['net'] not in L.ALLOWED_NETS:
            probs.append('added track on net %s: %s' % (t['net'], J.desc('t', t)))
        if t['layer'] in ('L2-GND', 'L5-VCC3V3'):
            probs.append('added track on a plane layer (L2/L5 are polygons: Repour-only changes): %s' % J.desc('t', t))
    for v in add_v:
        if v['net'] not in L.ALLOWED_NETS:
            probs.append('added via on net %s: %s' % (v['net'], J.desc('v', v)))
    # contact analysis of the added copper
    added = [('t', t) for t in add_t] + [('v', v) for v in add_v]
    added_ids = {id(o) for _, o in added}
    objs = [('p', p) for p in Res['pads']] + [('t', t) for t in Res['tracks']] + [('v', v) for v in Res['vias']]
    lay = {id(o): layers_of(k, o) for k, o in objs}
    bb = {id(o): bbox(k, o) for k, o in objs}

    def touches(ka, x, kb, y):
        if not (lay[id(x)] & lay[id(y)]) or not near_box(bb[id(x)], bb[id(y)], 0.01):
            return False
        return J.gap(ka, x, kb, y) <= 1e-4
    parent = list(range(len(added)))

    def find(i):
        while parent[i] != i:
            parent[i] = parent[parent[i]]
            i = parent[i]
        return i
    pads_touched, exist_touched = {}, {}
    for i, (ka, x) in enumerate(added):
        pads_touched[i], exist_touched[i] = set(), []
        for kb, y in objs:
            if y is x or (y.get('net') or '') != x['net']:
                continue
            if not touches(ka, x, kb, y):
                continue
            if kb == 'p':
                pads_touched[i].add((y['ref'], y['pad']))
            elif id(y) in added_ids:
                j = next(jj for jj, (_, z) in enumerate(added) if z is y)
                parent[find(i)] = find(j)
            else:
                exist_touched[i].append(J.desc(kb, y))
    clusters = {}
    for i in range(len(added)):
        clusters.setdefault(find(i), []).append(i)
    cl_rep = []
    for root, idx in clusters.items():
        net = added[idx[0]][1]['net']
        pt = set().union(*(pads_touched[i] for i in idx))
        et = sorted(set(sum((exist_touched[i] for i in idx), [])))
        ok_pads = L.MOVER_PADS | L.SOURCE_PADS.get(net, set())
        bad_pads = sorted('%s-%s' % k for k in pt - ok_pads)
        if bad_pads:
            probs.append('added %s copper touches other pads: %s' % (net, bad_pads))
        if not (pt & L.MOVER_PADS):
            probs.append('added %s cluster of %d items touches no LD6/R136 pad (%s)' % (net, len(idx), J.desc(*added[idx[0]])))
        cl_rep.append({'net': net, 'items': len(idx), 'pads': sorted('%s-%s' % k for k in pt), 'existing_copper_touched': et[:12]})
    nets_touched = sorted({o['net'] for o in rem_t + rem_v + add_t + add_v})
    sdram = sorted(set(nets_touched) & (R.SDRAM | {'SDRAM-D%d' % i for i in range(16)}))
    if sdram:
        probs.append('SDRAM nets touched: %s' % sdram)
    g.put('ownership', 'FAIL' if probs else 'PASS',
          'removed %d tracks + %d vias, added %d tracks + %d vias on %s in %d cluster(s); %d problem(s)' % (
              len(rem_t), len(rem_v), len(add_t), len(add_v), nets_touched or 'no net', len(clusters), len(probs)),
          problems=probs, removed=[J.desc('t', t) for t in rem_t] + [J.desc('v', v) for v in rem_v],
          added=[J.desc('t', t) for t in add_t] + [J.desc('v', v) for v in add_v], clusters=cl_rep, nets_touched=nets_touched)

    # ================================================================ via types, edge
    vbad = [J.desc('v', v) for v in add_v if vtype(v) is None]
    g.put('via_types', 'FAIL' if vbad else 'PASS', 'new vias by type %s' % dict(Counter(vtype(v) or 'NOT ALLOWED' for v in add_v)),
          bad=vbad)
    eb, emin = [], 99.0
    items = [('t', t, min(edge_gap_pt(t['x1'], t['y1'], t['w'] / 2), edge_gap_pt(t['x2'], t['y2'], t['w'] / 2))) for t in add_t] + \
            [('v', v, edge_gap_pt(v['x'], v['y'], v['size'] / 2)) for v in add_v] + \
            [('p', p, edge_gap_pad(p)) for p in Res['pads'] if '%s-%s' % (p['ref'], p['pad']) in moved_pads]
    for k, o, e in items:
        emin = min(emin, e)
        if e < EDGE_NEW - 1e-4:
            eb.append((J.desc(k, o), round(e, 4)))
    g.put('edge_new', 'FAIL' if eb else 'PASS', 'new / moved copper to the board edge: min %s (rule %.2f)' % (
        round(emin, 4) if items else 'n/a', EDGE_NEW), below=eb)

    # ================================================================ copper margins of new / moved copper
    mitems = [('p', p) for p in Res['pads'] if '%s-%s' % (p['ref'], p['pad']) in moved_pads] + added
    margins, mfail, mwarn = [], [], []
    for ka, x in mitems:
        rows = []
        for kb, y in objs:
            if y is x:
                continue
            nx, ny = x.get('net') or '', y.get('net') or ''
            if nx and nx == ny:
                continue
            if ka == 'p' and kb == 'p' and x['ref'] == y['ref']:
                continue
            sh = lay[id(x)] & lay[id(y)]
            if not sh or not near_box(bb[id(x)], bb[id(y)], 0.6):
                continue
            gp = J.gap(ka, x, kb, y)
            clr = max(max(R.clearance(nx, l), R.clearance(ny, l)) for l in sh)
            rows.append((round(gp, 4), clr, J.desc(kb, y)))
        rows.sort()
        d = J.desc(ka, x)
        margins.append({'item': d, 'nearest': [(r[0], r[2]) for r in rows[:3]]})
        for gp, clr, w in rows:
            if gp < clr - 1e-4:
                mfail.append((d, gp, w, clr))
            elif gp < AIM - 1e-4:
                mwarn.append((d, gp, w))
    mins = min((m['nearest'][0][0] for m in margins if m['nearest']), default=None)
    g.put('copper_margin', 'FAIL' if mfail else ('WARN' if mwarn else 'PASS'),
          '%d moved/new items, min gap to other nets %s (rule %.2f, aim %.2f): %d below rule, %d below aim' % (
              len(mitems), mins, R.CLEAR, AIM, len(mfail), len(mwarn)), below_rule=mfail, below_aim=mwarn, items=margins)

    # ================================================================ hole to hole (new vias)
    holes = [('v', v) for v in Res['vias']] + [('p', p) for p in Res['pads'] if p['drill'] > 0]
    nk = {L.vk(v) for v in add_v}
    shared, disjoint, mn_sh, seen = [], [], 99.0, set()
    for v in Res['vias']:
        if L.vk(v) not in nk:
            continue
        for kind, o in holes:
            if abs(o['x'] - v['x']) > 1.5 or abs(o['y'] - v['y']) > 1.5:
                continue
            if kind == 'v':
                if abs(o['x'] - v['x']) < 1e-6 and abs(o['y'] - v['y']) < 1e-6:
                    continue
                gp = math.hypot(o['x'] - v['x'], o['y'] - v['y']) - o['hole'] / 2 - v['hole'] / 2
                share = bool(set(o['span']) & set(v['span']))
                d = J.desc('v', o)
            else:
                if o['ref'] == 'X1' and o['pad'] in ('MS1', 'MS2'):
                    gp = slot_gap(v, o)
                else:
                    gp = math.hypot(o['x'] - v['x'], o['y'] - v['y']) - o['drill'] / 2 - v['hole'] / 2
                share = True
                d = '%s-%s(%s)' % (o['ref'], o['pad'], o['net'])
            key = tuple(sorted((J.desc('v', v), d)))
            if key in seen:
                continue
            seen.add(key)
            if share:
                mn_sh = min(mn_sh, gp)
                if gp < HOLE - 1e-4:
                    shared.append((J.desc('v', v), d, round(gp, 4)))
            elif gp < HOLE - 1e-4:
                disjoint.append((J.desc('v', v), d, round(gp, 4)))
    g.put('hole_hole', 'FAIL' if shared else 'PASS', 'new vias: min hole gap on a shared layer %s (rule %.2f); %d disjoint-span pairs < %.2f (listed)' % (
        round(mn_sh, 4) if mn_sh < 99 else 'n/a', HOLE, len(disjoint), HOLE), shared_below=shared, disjoint_below=disjoint)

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
              len(ov_r), len(ov_c), len(to_r), len(to_c), len(new_touch)), overlap=ov_r, new_tangent=new_touch)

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
              len(uv_c), len(uv_r), len(uv_new), len(partial)), new=uv_new, partial=partial,
          gone=[uv_c[k] for k in uv_c if k not in uv_r])

    # ================================================================ USB pair + L2 reference
    ub, ur = J.usb_metrics(Bc), J.usb_metrics(Res)
    h_c = hashlib.md5(json.dumps(ub['geom']).encode()).hexdigest()
    h_r = hashlib.md5(json.dumps(ur['geom']).encode()).hexdigest()
    pair = [t for t in Res['tracks'] if t['net'] in ('USB_D_P', 'USB_D_N')]

    def pair_gap_pt(x, y):
        return min(C.seg_dist(t['x1'], t['y1'], t['x2'], t['y2'], x, y) - t['w'] / 2 for t in pair)

    def l2_voids(M):
        o = []
        for v in M['vias']:
            if v['net'] == 'GND' or 'L2-GND' not in v['span']:
                continue
            c = 0.175 if v['span'] == STACK else 0.09           # planeweb.py's antipad model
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
    near_top = []
    for t in add_t:
        if t['layer'] != 'Top Layer':
            continue
        gp = min(C.seg_seg((t['x1'], t['y1'], t['x2'], t['y2']), (u['x1'], u['y1'], u['x2'], u['y2'])) - t['w'] / 2 - u['w'] / 2
                 for u in pair)
        if gp < 0.20:
            near_top.append((J.desc('t', t), round(gp, 4)))
    ubad = []
    if h_r != L.USB_HASH or h_r != h_c:
        ubad.append('geometry hash %s (current %s, expected %s)' % (h_r, h_c, L.USB_HASH))
    if abs(ur['P_mm'] - L.USB_LEN) > 1e-4 or abs(ur['N_mm'] - L.USB_LEN) > 1e-4:
        ubad.append('lengths P %.4f N %.4f' % (ur['P_mm'], ur['N_mm']))
    if ur['min_gap_mm'] < ub['min_gap_mm'] - 1e-6:
        ubad.append('pair gap %.4f < %.4f' % (ur['min_gap_mm'], ub['min_gap_mm']))
    if l2new:
        ubad.append('new L2 voids / vias within %.2f of the pair: %s' % (AIM, l2new))
    g.put('usb', 'FAIL' if ubad else 'PASS', 'hash %s, P %.4f N %.4f, min gap %.4f; L2 voids within %.2f: %d (current %d), new %d; new Top copper within 0.20: %d' % (
        h_r, ur['P_mm'], ur['N_mm'], ur['min_gap_mm'], AIM, len(l2r), len(l2c), len(l2new), len(near_top)),
        problems=ubad, current={k: v for k, v in ub.items() if k != 'geom'}, result={k: v for k, v in ur.items() if k != 'geom'},
        geom_hash=h_r, l2_new=l2new, l2_result=l2r, new_top_within_0_20=near_top)

    # ================================================================ lasers and via totals
    def vcount(M):
        c = Counter(vtype(v) or 'other' for v in M['vias'])
        lz = sum(v for k, v in c.items() if k.startswith('laser'))
        return {'lasers': lz, 'by_type': dict(sorted(c.items())), 'total': len(M['vias'])}
    vc, vr = vcount(Bc), vcount(Res)
    g.put('lasers', 'PASS', 'lasers %d -> %d (mark_microvias --expect %d); %s; through %d -> %d, buried %d -> %d' % (
        vc['lasers'], vr['lasers'], vr['lasers'],
        ', '.join('%s %d' % (k.replace('laser ', ''), vr['by_type'].get(k, 0)) for k in ('laser Top-L2', 'laser L2-L3', 'laser L4-L5', 'laser L5-Bot')),
        vc['by_type'].get('through', 0), vr['by_type'].get('through', 0), vc['by_type'].get('buried L3-L4', 0),
        vr['by_type'].get('buried L3-L4', 0)), current=vc, result=vr, expect=vr['lasers'])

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
    g.put('planeweb', 'FAIL' if pbad else 'PASS', 'L2 main %.2f -> %.2f mm2, L5 main %.2f -> %.2f mm2 (raw); off-main objects not increased' % (
        pwc['L2-GND']['raw']['main_area_mm2'], pwr['L2-GND']['raw']['main_area_mm2'], pwc['L5-VCC3V3']['raw']['main_area_mm2'],
        pwr['L5-VCC3V3']['raw']['main_area_mm2']), problems=pbad, current=pws(pwc), result=pws(pwr))

    # ================================================================ bodies
    D = json.load(open(L.COMPS_REV3))
    for c in D['comps']:
        if c['ref'] in new:
            c['rot'], c['layer'] = new[c['ref']]['rot'], new[c['ref']]['layer']
    comps_new = out + '/comps_ld6.json'
    json.dump(D, open(comps_new, 'w', newline='\n'))
    rc, txt = run([PY, '-B', 'body_check.py', res_path, '--comps', comps_new], out + '/body_check.txt')
    rc0, txt0 = run([PY, '-B', 'body_check.py', L.CURRENT, '--comps', L.COMPS_REV3], out + '/body_check_current.txt')
    f_res = sorted(l for l in txt.strip().splitlines() if l.startswith(('Top', 'Bottom')))
    f_cur = sorted(l for l in txt0.strip().splitlines() if l.startswith(('Top', 'Bottom')))
    only_r = [l for l in f_res if l not in f_cur]
    g.put('body_check', 'FAIL' if only_r else 'PASS', 'findings %d (current %d): new %d, gone %d' % (
        len(f_res), len(f_cur), len(only_r), len([l for l in f_cur if l not in f_res])),
        new=only_r, gone=[l for l in f_cur if l not in f_res], result_lines=f_res)
    D0 = json.load(open(L.COMPS_REV3))

    def cc(M, DD):
        parts = BC.build(M, DD)
        sides = {c['ref']: ('Top' if c['layer'] == 'TOP' else 'Bottom') for c in DD['comps']}
        rows = {}
        for ref in L.MOVERS:
            s = sides[ref]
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
            rows[ref] = {'side': s, 'body': [[round(u, 4) for u in b] for b in mine], 'nearest': lst[:4],
                         'below_rule': [r for r in lst if r[0] < r[2] - 1e-4]}
        return rows
    ccr, ccc = cc(Res, D), cc(Bc, D0)
    cbad = sum((v['below_rule'] for v in ccr.values()), [])
    g.put('comp_clearance', 'FAIL' if cbad else 'PASS', 'LD6 nearest body %s; R136 nearest body %s (Altium Component Clearance %.3f, X2 %.2f)' % (
        ccr['LD6']['nearest'][:1], ccr['R136']['nearest'][:1], CC_RULE, CC_X2), below_rule=cbad, result=ccr, current=ccc)

    # ================================================================ solder-mask webs
    P0 = SK.SL.read_pcb(L.PCB)
    Pn = SK.patch_pcb(P0, cur, new)
    buf = io.StringIO()
    wc = SK.webs(Bc, P0)
    wr = SK.webs(Res, Pn)
    kc = {SK.web_key(r): r for r in wc['rows']}
    kr = {SK.web_key(r): r for r in wr['rows']}
    below_c = [r for r in wc['rows'] if r[0] < wc['rule'] - SK.SL.EPS]
    below_r = [r for r in wr['rows'] if r[0] < wr['rule'] - SK.SL.EPS]
    newweb = [SK.web_str(r) for k, r in sorted(kr.items(), key=lambda kv: kv[1][0]) if k not in kc or abs(kc[k][0] - r[0]) > 1e-6]
    gone = [SK.web_str(r) for k, r in sorted(kc.items(), key=lambda kv: kv[1][0]) if k not in kr or abs(kr[k][0] - r[0]) > 1e-6]
    mover_rows = []
    for side in SK.SL.SIDES:
        mv = [o for o in wr['O'][side] if o['ref'] in L.MOVERS]
        for o in mv:
            best = []
            for q in wr['O'][side]:
                if q is o or abs(q['x'] - o['x']) > 2.5 or abs(q['y'] - o['y']) > 2.5:
                    continue
                best.append((round(SK.SL.gap(o, q), 4), '%s-%s' % (q['ref'], q['pad']), q['net']))
            best.sort()
            mover_rows.append({'pad': '%s-%s' % (o['ref'], o['pad']), 'net': o['net'], 'side': side, 'e': round(o['e'], 4),
                               'rule': o['rule'], 'nearest_webs': [b[:2] for b in best if b[0] >= SK.SL.TOUCH][:3],
                               'merged_with': [b[1:] for b in best if b[0] < SK.SL.TOUCH]})
    wwarn = [w for w in wr['warn'] if w.split('-')[0] in L.MOVERS] + [w for w in wr['warn'] if w not in wc['warn']]
    sbad = []
    if below_r:
        sbad.append('%d webs below %.3f' % (len(below_r), wr['rule']))
    if wwarn:
        sbad.append('pad size mismatch model vs patched PcbDoc record: %s' % wwarn)
    # sliver.py counts overlapping openings as one merged opening (no web): for a mover that is no mask dam at all
    merged = [(m['pad'], q) for m in mover_rows for q in m['merged_with'] if q[1] != m['net']]
    if merged:
        sbad.append('a moved pad\'s mask opening merges with another net\'s opening (no dam): %s' % merged)
    lines = ['sliver rule %.4f; current: %d webs < 0.11 (%d < rule), result: %d < 0.11 (%d < rule); overlaps %d / %d' % (
        wr['rule'], len(wc['rows']), len(below_c), len(wr['rows']), len(below_r), wc['overlaps'], wr['overlaps'])]
    lines += ['  RESULT %.4f %-6s %-10s %-14s %-10s %s%s' % (r[0], r[1], r[2], r[3], r[5], r[6], '  < RULE' if r[0] < wr['rule'] - SK.SL.EPS else '')
              for r in wr['rows']]
    lines += ['  NEW/CHANGED ' + s for s in newweb] + ['  GONE ' + s for s in gone]
    lines += ['  mover %s' % m for m in mover_rows]
    open(out + '/sliver.txt', 'w', newline='\n').write('\n'.join(lines) + '\n')
    g.put('sliver', 'FAIL' if sbad else ('WARN' if newweb else 'PASS'),
          'webs < 0.10: %d (current %d); < 0.11: %d (current %d); new or changed < 0.11: %d' % (
              len(below_r), len(below_c), len(wr['rows']), len(wc['rows']), len(newweb)),
          problems=sbad, new_or_changed=newweb, gone=gone, movers=mover_rows,
          rules_movers={m['pad']: (m['rule'], m['e']) for m in mover_rows})

    # ================================================================ silk
    Gc = SK.run_geom(L.CURRENT, L.COMPS_REV3, out + '/geom_cur.json')
    Gr = SK.run_geom(res_path, comps_new, out + '/geom_res.json')
    SK.set_mask(Gc, P0)
    SK.set_mask(Gr, Pn)
    lab_spot = spots.get('label')
    SK.apply_moves(Gc, cur, cur)
    info = SK.apply_moves(Gr, cur, new, lab_spot, spots.get('dot'))
    outer = dot0['r'] + dot0['w'] / 2
    lines, sbad, swarn = [], [], []
    fc, fr = {}, {}
    for metric in ('copper', 'opening'):
        fc[metric], fr[metric] = SK.full(Gc, metric), SK.full(Gr, metric)
        nw = [f for f in fr[metric] if f not in fc[metric]]
        lines.append('%s metric: current %d findings, result %d, new %d' % (metric, len(fc[metric]), len(fr[metric]), len(nw)))
        lines += ['  NEW %s | %s | %.4f' % f for f in nw]
        if nw:
            sbad.append('%d new %s-metric silk findings' % (len(nw), metric))
    dr, lr = SK.dot_report(Gr, outer), SK.label_report(Gr, info['label_idx'])
    if not dr['k_is_nearest']:
        sbad.append('dot nearest pad is %s, not LD6-K' % dr['nearest_pads_copper_edge'][0][1])
    elif dr['lead_mm'] < MIN_LEAD - 1e-6:
        sbad.append('dot lead over the next pad %.4f < %.2f' % (dr['lead_mm'], MIN_LEAD))
    for metric in ('copper', 'opening'):
        if dr['below_rule_' + metric]:
            sbad.append('dot %s metric below 0.254: %s' % (metric, dr['below_rule_' + metric]))
        if lr['below_rule_' + metric]:
            sbad.append('label %s metric below 0.254: %s' % (metric, lr['below_rule_' + metric]))
    if dr['over_body']:
        sbad.append('dot over a body: %s' % dr['over_body'])
    if dr['own_body_gap'] is not None and dr['own_body_gap'] < 0:
        swarn.append('dot under LD6 body (%.4f)' % dr['own_body_gap'])
    if lr['over_body']:
        sbad.append('label over a body: %s' % lr['over_body'])
    if lr['gap_to_LD6_body'] is None or lr['gap_to_LD6_body'] > LABEL_MAX_GAP:
        sbad.append('label %s mm from LD6 body (max %.2f)' % (lr['gap_to_LD6_body'], LABEL_MAX_GAP))
    if lr['nearest_parts'] and lr['nearest_parts'][0][1] != 'LD6':
        swarn.append('nearest part to the label is %s (LD6 at %s)' % (lr['nearest_parts'][0], lr['gap_to_LD6_body']))
    if abs(lr['h'] - round(label0['h'], 4)) > 1e-4 or abs(lr['stroke'] - round(label0['stroke'], 4)) > 1e-4:
        sbad.append('label size h %.4f / stroke %.4f is not the board\'s LD6 text (%.4f / %.4f)' % (
            lr['h'], lr['stroke'], label0['h'], label0['stroke']))
    lines.append('dot %s' % json.dumps(dr))
    lines.append('label %s' % json.dumps(lr))
    lines.append('label font on the board: %s, stroke font type %d, h %.4f, stroke %.4f, mirrored %d' % (
        label0['font_kind'], label0['stroke_font_type'], label0['h'], label0['stroke'], label0['mirrored']))
    open(out + '/silk.txt', 'w', newline='\n').write('\n'.join(lines) + '\n')
    g.put('silk', 'FAIL' if sbad else ('WARN' if swarn else 'PASS'),
          'findings copper %d->%d, opening %d->%d; dot %s K nearest %s lead %.4f worst copper %.4f opening %.4f; label %s worst copper %.4f opening %.4f, %.4f from LD6 body' % (
              len(fc['copper']), len(fr['copper']), len(fc['opening']), len(fr['opening']), dr['at'], dr['k_is_nearest'],
              dr['lead_mm'], dr['worst_copper'][0], dr['worst_opening'][0], lr['at'], lr['worst_copper'][0],
              lr['worst_opening'][0], lr['gap_to_LD6_body'] if lr['gap_to_LD6_body'] is not None else -1),
          problems=sbad, warnings=swarn, dot=dr, label=lr, moved_overlay=info['owned_moved'],
          label_font={k: (round(label0[k], 4) if isinstance(label0[k], float) else label0[k])
                      for k in ('font_kind', 'stroke_font_type', 'h', 'stroke', 'mirrored')})
    return finish(g, rep, out)


def finish(g, rep, out):
    rep['verdict'] = g.verdict()
    rep['checks'] = g.checks
    json.dump(rep, open(out + '/gate.json', 'w', newline='\n'), indent=1, default=str)
    lines = ['gate_ld6 %s: %s' % (rep['tag'], rep['verdict'])]
    for name, c in g.checks.items():
        lines.append('%-4s %-17s %s' % (c['status'], name, c['summary']))
        for k in ('problems', 'below_rule', 'warnings'):
            for p in (c.get(k) or [])[:8]:
                lines.append('       %s: %s' % (k, p))
    open(out + '/gate.txt', 'w', newline='\n').write('\n'.join(lines) + '\n')
    print('\n'.join(lines))
    return 1 if rep['verdict'] == 'FAIL' else 0


if __name__ == '__main__':
    sys.exit(main())
