"""j1silk.py -- silkscreen / mask helpers for gate_j1.py (Fab B Rev 4 J1 move + 2.70 in cut).  Read-only on the project.

Reuses the JTAG harness (silk_jtag.py: patch_pcb, webs, set_mask, apply_change, x2_labels, full; silkgeo.py: the ink-box
model, text_gaps, dot_gaps, full_check, search) unchanged; only run_geom() is re-written here so that geom.py reads the
SCRATCH PcbDoc given to it (silk_jtag.run_geom reads the live file).  The post-JTAG overlay is the pre-JTAG file's
overlay with the JTAG step applied exactly as gate_jtag.py applies it (owned overlay of JP3 / JP4 / C11 / C12 / C13 /
R34 / R35 moved, X3 / R34 / JP3 / JP4 designators hidden, title unchanged); then the J1 step: owned overlay of every
J1-step mover moved (J1's pin-1 dot arc is J1-owned in the PcbDoc and in the 2X06 library footprint), the title
re-lettered (and re-anchored) and the Bottom 'REV' text added.
Bottom Overlay texts are MIRRORED: a rot-0 mirrored text's ink runs -x from its anchor (silkgeo.box_of).
"""
import json
import os
import subprocess
import sys

sys.dont_write_bytecode = True
import j1lib as L  # noqa: E402

if L.JTAG_HARNESS not in sys.path:
    sys.path.insert(1, L.JTAG_HARNESS)
import silk_jtag as SK  # noqa: E402
import silkgeo as S  # noqa: E402

GEOM_PY = L.TOOLS + '/route/x2_label_swap/geom.py'
REV_IDX = 10 ** 6


def run_geom(pcb, model_path, comps_path, out_json, model):
    """geom.py on the given PcbDoc (a scratch copy) + this model's pads / bodies; pad copper boxes, and the board-only
    Bottom land (layer_wh) of the JP pads, as silk_jtag.run_geom"""
    r = subprocess.run([sys.executable, '-B', GEOM_PY, pcb, model_path, comps_path, L.TOOLS, out_json], cwd=L.TOOLS,
                       capture_output=True, text=True, env=dict(os.environ, PYTHONDONTWRITEBYTECODE='1'))
    if r.returncode:
        raise RuntimeError('geom.py failed: %s' % r.stderr[-2000:])
    lf(out_json)
    G = json.load(open(out_json))
    lw = {(p['ref'], p['pad']): p['layer_wh'] for p in model['pads'] if p.get('layer_wh')}
    for p in G['pads']:
        x = lw.get((p['ref'], p['pad']), {}).get('Bottom Layer') if p['side'] == 'Bottom' else None
        if x:
            p['w'], p['h'] = float(x[0]), float(x[1])
        p['cu'] = [p['x'] - p['w'] / 2, p['y'] - p['h'] / 2, p['x'] + p['w'] / 2, p['y'] + p['h'] / 2]
    return G


def lf(path):
    """rewrite a file a project tool wrote in text mode (CRLF on Windows) with LF line ends"""
    b = open(path, 'rb').read()
    if b'\r\n' in b:
        open(path, 'wb').write(b.replace(b'\r\n', b'\n'))


def apply_jtag(G, mode):
    """the JTAG step on a pre-JTAG overlay (mode 'patched'); nothing on a saved post-JTAG file"""
    if mode == 'saved':
        return {'problems': [], 'hidden': [], 'owned_moved': [], 'title': None}
    js = L.jtag_state()
    return SK.apply_change(G, js['cur'], js['new'], {'hide_designators': js['spots'].get('hide_designators', []),
                                                    'title': js['spots'].get('title')})


def apply_j1(G, cur, new, spots):
    """the J1 step: movers' owned overlay, extra hidden designators, title re-letter / re-anchor, the Bottom REV text ->
    info (problems listed; the caller FAILs on them)"""
    info = SK.apply_change(G, cur, new, {'hide_designators': spots.get('hide_designators', [])})
    info['title'] = None
    info['rev'] = None
    ts = [t for t in G['texts'] if t['kind'] == 'free' and t['layer'] == L.TOP_OVL and t['text'] == L.TITLE_FROM]
    tt = spots.get('title')
    if len(ts) != 1:
        info['problems'].append('title: %d free Top Overlay texts read %r (need exactly 1)' % (len(ts), L.TITLE_FROM))
    else:
        t = ts[0]
        if abs(t['x'] - L.TITLE_AT[0]) > 0.01 or abs(t['y'] - L.TITLE_AT[1]) > 0.01:
            info['problems'].append('title %r at (%.4f, %.4f), expected %s' % (L.TITLE_FROM, t['x'], t['y'], L.TITLE_AT))
        before = {'text': t['text'], 'x': round(t['x'], 4), 'y': round(t['y'], 4), 'rot': t['rot'], 'h': round(t['h'], 4),
                  'stroke': round(t['stroke'], 4), 'box': [round(v, 4) for v in S.box_of(t)]}
        if tt is not None:
            t['text'] = tt.get('text', t['text'])
            t['x'], t['y'] = float(tt.get('x', t['x'])), float(tt.get('y', t['y']))
            if 'h' in tt or 'stroke' in tt:
                info['problems'].append('title: height / stroke changes are not modelled by the scripts (keep 1.30 / 0.18)')
        after = {'text': t['text'], 'x': round(t['x'], 4), 'y': round(t['y'], 4), 'rot': t['rot'], 'h': round(t['h'], 4),
                 'stroke': round(t['stroke'], 4), 'box': [round(v, 4) for v in S.box_of(t)], 'idx': t['idx']}
        info['title'] = {'before': before, 'after': after, 'changed': tt is not None}
    rv = spots.get('rev')
    if rv is not None:
        layer = rv.get('layer', 'Bottom Overlay')
        if layer != 'Bottom Overlay' or not rv.get('mirrored', True) or float(rv.get('rot', 0.0)) != 0.0:
            info['problems'].append('rev: only a rot-0 MIRRORED Bottom Overlay text is modelled (%s)' % rv)
        t = dict(idx=REV_IDX, layer=L.BOT_OVL, text=rv.get('text', L.REV_TEXT), x=float(rv['x']), y=float(rv['y']),
                 h=float(rv.get('h', 1.30)), stroke=float(rv.get('stroke', 0.18)), rot=0.0, kind='free', shown=True, ref=None,
                 mirrored=1)
        G['texts'].append(t)
        info['rev'] = {'text': t['text'], 'x': t['x'], 'y': t['y'], 'h': t['h'], 'stroke': t['stroke'], 'mirrored': True,
                       'box': [round(v, 4) for v in S.box_of(t)], 'idx': REV_IDX}
    return info


def text_report(G, idx, metric_rules=('copper', 'opening')):
    """every gap of the shown text idx in both metrics -> {metric: (worst gap, what, rule), below: [...]}, bodies hit"""
    T = S.shown_texts(G, {})
    t = [u for u in T if u['idx'] == idx][0]
    others = [u for u in T if u['idx'] != idx]
    out = {'box': [round(v, 4) for v in S.box_of(t)]}
    for metric in metric_rules:
        gs = S.text_gaps(G, t, others, metric)
        ruled = [g for g in gs if g[2] > 0]
        w = S.worst(ruled)
        out['worst_' + metric] = (round(w[0], 4), w[1])
        out['below_' + metric] = [(round(g, 4), what) for g, what, rule in ruled if g < rule - 1e-4]
        out['bodies_hit'] = [(round(g, 4), what) for g, what, rule in gs if rule == 0.0 and g < 0]
        out['edge_' + metric] = round([g for g in gs if g[1] == 'board edge'][0][0], 4)
    return out


def dot_report(G, owner='J1'):
    """the owner's full-circle overlay dot(s): centre, gap to its own pin and the worst gap, both metrics"""
    T = S.shown_texts(G, {})
    rows = []
    for a in G['arcs']:
        if a.get('ref') != owner or a['layer'] != L.TOP_OVL:
            continue
        r = {'at': [round(a['cx'], 4), round(a['cy'], 4)], 'r': round(a['r'], 4), 'w': round(a['w'], 4)}
        for metric in ('copper', 'opening'):
            gs = [g for g in S.dot_gaps(G, a['cx'], a['cy'], owner, T, metric) if g[2] > 0]
            w = S.worst(gs)
            r['worst_' + metric] = (round(w[0], 4), w[1])
            r['below_' + metric] = [(round(g, 4), what) for g, what, rule in gs if g < rule - 1e-4]
        own = sorted((S.circ_box(a['cx'], a['cy'], S.DOT_R, p['cu']), '%s-%s' % (p['ref'], p['pad'])) for p in G['pads']
                     if p['side'] == 'Top')
        r['nearest_pad_copper'] = [(round(g, 4), n) for g, n in own[:2]]
        rows.append(r)
    return rows


def overlay_extent(G):
    """shown overlay texts (ink boxes), overlay tracks / arcs: the largest x of each layer's ink, with the object"""
    out = []
    for t in S.shown_texts(G, {}):
        b = S.box_of(t)
        out.append((round(b[2], 4), 'text %r@(%.3f,%.3f) layer %d' % (t['text'], t['x'], t['y'], t['layer'])))
    for s in G['tracks']:
        if not s.get('deleted'):
            out.append((round(max(s['x1'], s['x2']) + s['w'] / 2, 4), 'track %s layer %d' % (s['ref'], s['layer'])))
    for a in G['arcs']:
        out.append((round(a['cx'] + a['r'] + a['w'] / 2, 4), 'arc %s layer %d' % (a['ref'], a['layer'])))
    for f in G['fills']:
        out.append((round(max(f['x1'], f['x2']), 4), 'fill %s layer %d' % (f['ref'], f['layer'])))
    return sorted(out, reverse=True)
