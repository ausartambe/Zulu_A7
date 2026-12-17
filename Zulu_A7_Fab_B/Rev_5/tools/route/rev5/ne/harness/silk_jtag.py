"""silk_jtag.py -- solder-mask and silkscreen helpers for gate_jtag.py (Fab B Rev 4 JTAG row).  Read-only on the project.

Mask: harness/sliver.py (Rev 3 fix1/sliver.py, re-calibrated on Rev 4: 964 of 964 released GTS/GBS flashes matched).
The PcbDoc's Pads6 record of a moved pad still holds its OLD rotation and pad stack, so patch_pcb() gives each moved part
its new pad rotation (R34 0 -> 90; the bottom-side rule of silk_ld6.patch_pcb) and JP3 / JP4 their board-only
Bottom land (layer_wh in the model, 1.30 mm) before sliver.build() runs; build()'s size check then proves the model pad
and the patched record agree.  Expansions come from the PcbDoc's Rules6 (board 0.05; U2 0.035, X3 0.04, U1 0).
Silk: route/x2_label_swap/geom.py (run as it is) on the PcbDoc's overlay with a model's pads and bodies; silkgeo.py
(Rev 3 rev3_silk.py functions) for ink boxes, gaps and full_check.  Owned overlay rides with its part
(jtaglib.owned_point); designators the spot file hides are taken off; the title text is re-lettered.  Two metrics:
copper (the DRC's Silk To Solder Mask, to exposed pad copper) and opening (pad + the Rules6 mask expansion; stricter).
"""
# NE study copy (2026-12-16): paths relative.  Was: Rev 5 STEMMA harness copy (2026-12-15) of the Rev 4 file of the same name: paths re-pointed to Rev_5 / scratch copies.
import json
import os
import subprocess
import sys

sys.dont_write_bytecode = True
import jtaglib as L  # noqa: E402
import silkgeo as S  # noqa: E402
import sliver as SL  # noqa: E402


# ------------------------------------------------------------------------------------------------ mask
def patch_pcb(P, cur, new, land):
    """sliver read_pcb() result with the movers' pad records turned to the new placement (same side) and the Bottom
    land of the pads in `land` ({(ref, pad): (w, h)}) replaced"""
    pads = dict(P['pads'])
    for key, rec in P['pads'].items():
        ref = key[0]
        if ref not in new and key not in land:
            continue
        rec = dict(rec, per={k: dict(v) for k, v in rec['per'].items()})
        if ref in new:
            c, n = cur[ref], new[ref]
            assert c['layer'] == n['layer'], 'a mover that changes side is not modelled'
            local = (rec['rot'] - c['rot']) if c['layer'] == 'TOP' else (c['rot'] - rec['rot'])
            rec['rot'] = ((n['rot'] + local) if n['layer'] == 'TOP' else (n['rot'] - local)) % 360.0
        if key in land:
            rec['per']['Bottom']['sx'], rec['per']['Bottom']['sy'] = land[key]
        pads[key] = rec
    return dict(P, pads=pads)


def webs(M, P, limit=0.11):
    O, warn, via = SL.build(M, P)
    rows, ov = SL.webs(O, limit)
    return {'rows': rows, 'overlaps': ov, 'warn': warn, 'via': via, 'rule': P['sliver_min'], 'O': O}


def web_key(r):
    return (r[1], frozenset((r[2], r[5])))


def web_str(r):
    return '%.4f %s %s(%s)/%s(%s)' % (r[0], r[1], r[2], r[3], r[5], r[6])


# ------------------------------------------------------------------------------------------------ silk
def run_geom(model_path, comps_path, out_json, model):
    """geom.py on the PcbDoc overlay + this model's pads / bodies; pads get their copper box, and a pad with a
    board-only Bottom land (layer_wh) gets that size on its Bottom side"""
    r = subprocess.run([sys.executable, '-B', L.GEOM_PY, L.PCB, model_path, comps_path, L.TOOLS, out_json], cwd=L.TOOLS,
                       capture_output=True, text=True, env=dict(os.environ, PYTHONDONTWRITEBYTECODE='1'))
    if r.returncode:
        raise RuntimeError('geom.py failed: %s' % r.stderr[-2000:])
    G = json.load(open(out_json))
    lw = {(p['ref'], p['pad']): p['layer_wh'] for p in model['pads'] if p.get('layer_wh')}
    for p in G['pads']:
        x = lw.get((p['ref'], p['pad']), {}).get('Bottom Layer') if p['side'] == 'Bottom' else None
        if x:
            p['w'], p['h'] = float(x[0]), float(x[1])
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


def apply_change(G, cur, new, spots):
    """hide the designators spots['hide_designators'] names (first, so a hidden text of a turned part is no problem),
    move movers' owned overlay with them, re-letter the title (spots['title']) -> info dict (problems listed there;
    the caller FAILs on them)"""
    info = {'owned_moved': [], 'hidden': [], 'problems': [], 'title': None}
    for ref in spots.get('hide_designators', []):
        ds = [t for t in G['texts'] if t.get('ref') == ref and t['kind'] == 'designator']
        if len(ds) != 1:
            info['problems'].append('hide %s: %d designator texts on the board' % (ref, len(ds)))
            continue
        info['hidden'].append((ref, 'was shown' if ds[0]['shown'] else 'was already hidden'))
        ds[0]['shown'] = False
    moved = {r for r in new if (abs(new[r]['x'] - cur[r]['x']) > 2e-4 or abs(new[r]['y'] - cur[r]['y']) > 2e-4 or
                                abs((new[r]['rot'] - cur[r]['rot'] + 180) % 360 - 180) > 1e-6)}
    for t in G['texts']:
        if t.get('ref') in moved:
            c, n = cur[t['ref']], new[t['ref']]
            f = (round(t['x'], 4), round(t['y'], 4), t['rot'])
            t['x'], t['y'] = L.owned_point(t['x'], t['y'], c, n)
            t['rot'] = (t['rot'] + n['rot'] - c['rot']) % 360.0
            if t['shown'] and abs(n['rot'] - c['rot']) > 1e-6 and t['layer'] == L.BOT_OVL:
                info['problems'].append('%s %s text is shown and its part turns: a turned mirrored text is not '
                                        'modelled (hide it)' % (t['ref'], t['kind']))
                t['shown'] = False
            info['owned_moved'].append(('text', t['ref'], t['kind'], t['shown'], f, (round(t['x'], 4), round(t['y'], 4), t['rot'])))
    for s in G['tracks'] + G['fills']:
        if s.get('ref') in moved:
            c, n = cur[s['ref']], new[s['ref']]
            s['x1'], s['y1'] = L.owned_point(s['x1'], s['y1'], c, n)
            s['x2'], s['y2'] = L.owned_point(s['x2'], s['y2'], c, n)
            info['owned_moved'].append(('track/fill', s['ref']))
    for a in G['arcs']:
        if a.get('ref') in moved:
            c, n = cur[a['ref']], new[a['ref']]
            a['cx'], a['cy'] = L.owned_point(a['cx'], a['cy'], c, n)
            info['owned_moved'].append(('arc', a['ref']))
    if spots.get('title') is not None:
        ts = [t for t in G['texts'] if t['kind'] == 'free' and t['layer'] == L.TOP_OVL and t['text'] == L.TITLE_FROM]
        if len(ts) != 1:
            info['problems'].append('title: %d free Top Overlay texts read %r (need exactly 1)' % (len(ts), L.TITLE_FROM))
        else:
            t = ts[0]
            if abs(t['x'] - L.TITLE_AT[0]) > 0.01 or abs(t['y'] - L.TITLE_AT[1]) > 0.01:
                info['problems'].append('title %r at (%.4f, %.4f), expected %s' % (L.TITLE_FROM, t['x'], t['y'], L.TITLE_AT))
            info['title'] = {'idx': t['idx'], 'from': t['text'], 'to': spots['title'], 'x': round(t['x'], 4),
                             'y': round(t['y'], 4), 'rot': t['rot'], 'h': round(t['h'], 4), 'stroke': round(t['stroke'], 4),
                             'box_before': [round(v, 4) for v in S.box_of(t)]}
            t['text'] = spots['title']
            info['title']['box_after'] = [round(v, 4) for v in S.box_of(t)]
    return info


def x2_labels(G):
    """the X2 row labels under the JTAG row: worst gap per label, both metrics, and the gap to each JP pad"""
    T = S.shown_texts(G, {})
    out = {}
    for name in L.X2_LABELS:
        ts = [t for t in T if t['kind'] == 'free' and t['layer'] == L.TOP_OVL and t['text'] == name and
              abs(t['y'] - L.X2_LABEL_Y) < 0.01]
        if len(ts) != 1:
            out[name] = {'problem': '%d free Top texts %r at y %.3f' % (len(ts), name, L.X2_LABEL_Y)}
            continue
        t = ts[0]
        r = {'at': [round(t['x'], 4), round(t['y'], 4)], 'box': [round(v, 4) for v in S.box_of(t)]}
        for metric in ('copper', 'opening'):
            gs = [g for g in S.text_gaps(G, t, [u for u in T if u['idx'] != t['idx']], metric) if g[2] > 0]
            w = min(gs, key=lambda g: g[0] - g[2])
            r['worst_' + metric] = (round(w[0], 4), w[1], w[2])
            r['below_' + metric] = [(round(g, 4), what) for g, what, rule in gs if g < rule - 1e-4]
            jp = [(round(S.pad_box_gap(p, S.box_of(t), metric), 4), '%s-%s' % (p['ref'], p['pad']))
                  for p in G['pads'] if p['side'] == 'Top' and p['ref'] in L.TH_MOVERS]
            r['jp_' + metric] = min(jp) if jp else None
        out[name] = r
    return out


def full(G, metric):
    return S.full_check(G, S.shown_texts(G, {}), metric)
