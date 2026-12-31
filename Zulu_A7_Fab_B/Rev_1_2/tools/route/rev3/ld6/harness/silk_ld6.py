"""silk_ld6.py -- solder-mask and silkscreen helpers for gate_ld6.py (Fab B Rev 3 LD6 move). Read-only on the project.

Mask: fix1/sliver.py's PcbDoc reader and opening builder, unchanged.  The PcbDoc's Pads6 record of a moved pad still
holds its OLD rotation and side, so patch_pcb() gives LD6 / R136 their new pad rotation and, for a flip to the
bottom, their Bottom side (size, tenting) before sliver.build() runs; build()'s own size check then proves the model
pad and the patched record agree.  Expansions come from the PcbDoc's Rules6 (SolderMaskExpansion_LD6 / _R84 = 0,
_U2 0.035, _U1 0, the board 0.05 ...), as sliver.py does.
Silk: route/x2_label_swap/geom.py (run as it is) on the current PcbDoc's overlay with a model's pads and bodies;
route/rev3/silk/rev3_silk.py's ink-box model, gap functions and full_check.  The overlay LD6 owns (its cathode dot)
is moved with LD6 (ld6lib.owned_move); the free "LD6" label is put at the spot under test.  Two metrics as in
rev3_silk.py / fix1/silk_fix1.py: copper (the DRC's Silk To Solder Mask, measured to pad copper) and opening (pad +
the Rules6 mask expansion of that pad; stricter).
"""
import json
import math
import os
import subprocess
import sys

sys.dont_write_bytecode = True
import ld6lib as L  # noqa: E402

sys.path.insert(0, L.REV3 + '/silk')
sys.path.insert(0, L.REV3 + '/fix1')
import rev3_silk as S  # noqa: E402
import sliver as SL  # noqa: E402


# ------------------------------------------------------------------------------------------------ mask
def patch_pcb(P, cur, new):
    """sliver read_pcb() result with the movers' pad records turned / flipped to the new placement"""
    pads = dict(P['pads'])
    for key, rec in P['pads'].items():
        ref = key[0]
        if ref not in new:
            continue
        c, n = cur[ref], new[ref]
        rec = dict(rec, per={k: dict(v) for k, v in rec['per'].items()})
        local = (rec['rot'] - c['rot']) if c['layer'] == 'TOP' else (c['rot'] - rec['rot'])
        if n['layer'] == 'TOP':
            rec['rot'], on = (n['rot'] + local) % 360.0, ('Top',)
        else:
            rec['rot'], on = (n['rot'] - local) % 360.0, ('Bottom',)
        if on != tuple(rec['on']):
            src = rec['on'][0]
            rec['per'][on[0]] = dict(rec['per'][src])
            rec['tent_top'], rec['tent_bottom'] = rec['tent_bottom'], rec['tent_top']
        rec['on'] = on
        pads[key] = rec
    return dict(P, pads=pads)


def webs(M, P, limit=0.11):
    O, warn, via = SL.build(M, P)
    rows, ov = SL.webs(O, limit)
    return {'rows': rows, 'overlaps': ov, 'warn': warn, 'via': via, 'rule': P['sliver_min'], 'O': O}


def web_key(r):
    return (r[1], frozenset((r[2], r[5])))


def web_str(r):
    return '%.4f %s %s/%s' % (r[0], r[1], r[2], r[5])


# ------------------------------------------------------------------------------------------------ silk
def run_geom(model_path, comps_path, out_json):
    r = subprocess.run([sys.executable, '-B', L.GEOM_PY, L.PCB, model_path, comps_path, L.TOOLS, out_json], cwd=L.TOOLS,
                       capture_output=True, text=True, env=dict(os.environ, PYTHONDONTWRITEBYTECODE='1'))
    if r.returncode:
        raise RuntimeError('geom.py failed: %s' % r.stderr[-2000:])
    G = json.load(open(out_json))
    for p in G['pads']:
        p['cu'] = [p['x'] - p['w'] / 2, p['y'] - p['h'] / 2, p['x'] + p['w'] / 2, p['y'] + p['h'] / 2]
    return G


def set_mask(G, P):
    """replace geom.py's fixed expansion table by the PcbDoc's Rules6 expansion of every pad (and side)"""
    for p in G['pads']:
        rec = P['pads'][(p['ref'], p['pad'])]
        et, eb, name = SL.pad_expansion(P, p['ref'])
        if rec['mask_mode'] == 2:
            et = eb = rec['mask_manual']
            name = 'pad manual'
        e = et if p['side'] == 'Top' else eb
        c = p['cu']
        p['mask'] = [c[0] - e, c[1] - e, c[2] + e, c[3] + e]
        p['mask_e'], p['mask_rule'] = round(e, 4), name


def apply_moves(G, cur, new, label=None, dot=None):
    """move LD6-owned overlay with LD6, put the free LD6 label at `label`, optionally the dot at `dot`"""
    info = {'owned_moved': []}
    for a in G['arcs']:
        if a['ref'] in L.MOVERS:
            assert a['ref'] == 'LD6' and a['layer'] == L.TOP, ('owned arc not modelled', a)
            f = (a['cx'], a['cy'])
            if dot is not None:
                a['cx'], a['cy'] = float(dot['x']), float(dot['y'])
            else:
                a['cx'], a['cy'] = L.owned_move(a['cx'], a['cy'], 'LD6', new, cur)
            info['owned_moved'].append(('arc', [round(v, 4) for v in f], [round(a['cx'], 4), round(a['cy'], 4)]))
    for s in G['tracks']:
        if s['ref'] in L.MOVERS:
            assert s['layer'] == L.TOP and new[s['ref']]['layer'] == 'TOP', ('owned overlay track of a flipped part', s)
            s['x1'], s['y1'] = L.owned_move(s['x1'], s['y1'], s['ref'], new, cur)
            s['x2'], s['y2'] = L.owned_move(s['x2'], s['y2'], s['ref'], new, cur)
            info['owned_moved'].append(('track', s['ref']))
    labs = [t for t in G['texts'] if t['kind'] == 'free' and t['text'] == 'LD6' and t['layer'] == L.TOP]
    assert len(labs) == 1, labs
    lab = labs[0]
    info['label_from'] = (round(lab['x'], 4), round(lab['y'], 4), lab['rot'])
    if label is not None:
        lab['x'], lab['y'] = float(label['x']), float(label['y'])
        lab['rot'] = float(label.get('rot', lab['rot'])) % 360.0
        if 'height' in label:
            lab['h'] = float(label['height'])
        if 'width' in label:
            lab['stroke'] = float(label['width'])
    info['label_idx'] = lab['idx']
    return info


def _pad_dist(cx, cy, p):
    """centre of a disc -> pad copper (0 inside)"""
    if p['shape'] == 'circle':
        return max(0.0, math.hypot(cx - p['x'], cy - p['y']) - min(p['w'], p['h']) / 2)
    return S.circ_box(cx, cy, 0.0, p['cu'])


def dot_report(G, outer):
    S.DOT_R = outer
    a = [x for x in G['arcs'] if x['ref'] == 'LD6']
    assert len(a) == 1, a
    a = a[0]
    near = sorted((_pad_dist(a['cx'], a['cy'], p) - outer, '%s-%s' % (p['ref'], p['pad'])) for p in G['pads'] if p['side'] == 'Top')
    T = S.shown_texts(G, {})
    out = {'at': [round(a['cx'], 4), round(a['cy'], 4)], 'outer_radius': round(outer, 4),
           'nearest_pads_copper_edge': [(round(g, 4), w) for g, w in near[:3]],
           'k_is_nearest': near[0][1] == 'LD6-K', 'lead_mm': round(near[1][0] - near[0][0], 4)}
    for metric in ('copper', 'opening'):
        gs = S.dot_gaps(G, a['cx'], a['cy'], 'LD6', T, metric)
        rel = [g for g in gs if g[2] > 0]
        w = min(rel, key=lambda g: g[0] - g[2])
        out['worst_' + metric] = (round(w[0], 4), w[1], w[2])
        out['below_rule_' + metric] = [(round(g, 4), what) for g, what, rule in rel if g < rule - 1e-4]
        out['over_body'] = [(round(g, 4), what) for g, what, rule in gs if rule == 0.0 and g < 0]
    own = G['bodies'].get('Top', {}).get('LD6', [])
    out['own_body_gap'] = round(min(S.circ_box(a['cx'], a['cy'], outer, b) for b in own), 4) if own else None
    return out


def label_report(G, idx):
    T = S.shown_texts(G, {})
    t = [u for u in T if u['idx'] == idx][0]
    b = S.box_of(t)
    out = {'at': [round(t['x'], 4), round(t['y'], 4)], 'rot': t['rot'], 'h': round(t['h'], 4), 'stroke': round(t['stroke'], 4),
           'ink_box': [round(v, 4) for v in b]}
    for metric in ('copper', 'opening'):
        gs = S.text_gaps(G, t, [u for u in T if u['idx'] != idx], metric)
        rel = [g for g in gs if g[2] > 0]
        w = min(rel, key=lambda g: g[0] - g[2])
        out['worst_' + metric] = (round(w[0], 4), w[1], w[2])
        out['below_rule_' + metric] = [(round(g, 4), what) for g, what, rule in rel if g < rule - 1e-4]
        out['over_body'] = [(round(g, 4), what) for g, what, rule in gs if rule == 0.0 and g < 0]
    side = 'Top' if t['layer'] == L.TOP else 'Bottom'
    parts = {}
    for p in G['pads']:
        if p['side'] == side and p['ref']:
            g = S.bgap(b, p['cu'])
            parts[p['ref']] = min(parts.get(p['ref'], 9e9), g)
    for r, bs in G['bodies'].get(side, {}).items():
        for bb in bs:
            parts[r] = min(parts.get(r, 9e9), S.bgap(b, bb))
    near = sorted((round(g, 4), r) for r, g in parts.items())
    out['nearest_parts'] = near[:4]
    ld6 = G['bodies'].get('Top', {}).get('LD6', [])
    out['gap_to_LD6_body'] = round(min(S.bgap(b, bb) for bb in ld6), 4) if ld6 else None
    return out


def full(G, metric):
    return S.full_check(G, S.shown_texts(G, {}), metric)
