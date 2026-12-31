"""r5lib.py -- shared constants and the placement engine of the Fab B Rev 5 STEMMA QT study (place_ne.py, gate_ne.py).
NE study (2026-12-16): J1 moves SOUTH (j1_d < 0), X5 sits in the NORTH-EAST corner.  Base = Rev 4 + the two TCK tracks.
Read-only on the project: native records come from scratch copies of the PcbDocs (md5-checked), never from the live files.

Frames: board mm, x east, y north, origin at the SW corner.  A part is (x, y, rot, layer) of its Altium component origin;
pad = origin + R(rot) . (lx, s*ly), s = -1 on BOTTOM (jtaglib).  X5 = JST-SM04B-SRSS-TB of the sister board's PcbLib: mouth
at local -Y, pads 1-4 at local (-1.5 .. +1.5, +2.395) 0.60 x 1.55, tabs MP1 / MP2 at (-+2.80, -1.48) 1.20 x 1.80, housing
x +-3.0, y -2.18 (mouth face) .. +2.07, top 2.95 mm.  rot 90 = mouth EAST, pin 1 at the SOUTH end; rot 0 = mouth SOUTH,
pin 1 at the WEST end; rot 180 = mouth NORTH (pin 1 EAST); rot 270 = mouth WEST (pin 1 NORTH).
"""
import hashlib
import json
import os
import shutil
import sys
import threading

sys.dont_write_bytecode = True
HARNESS = os.path.dirname(os.path.abspath(__file__)).replace(chr(92), '/')
NE = os.path.dirname(HARNESS)
TOOLS = os.path.abspath(NE + '/../../..').replace(chr(92), '/')
ROOT = os.path.dirname(TOOLS)
SISTER = os.path.abspath(ROOT + '/../../Zulu_A7_no_pmod/Rev_3').replace(chr(92), '/')
if not os.environ.get('NE_SCRATCH'):
    raise SystemExit('set NE_SCRATCH to a scratch folder (board copies, base cache and work files go to $NE_SCRATCH/harness)')
SCRATCH = os.path.abspath(os.environ['NE_SCRATCH']).replace(chr(92), '/') + '/harness'
for _p in (TOOLS, HARNESS):
    if _p not in sys.path:
        sys.path.insert(0, _p)
import jtaglib as JL  # noqa: E402
import sliver as SL  # noqa: E402
import silk_jtag as SK  # noqa: E402

BASE = NE + '/base.json'                     # Rev 4 copper + TCK_FIX, proven by harness/prove_base.py
BASE_MD5 = 'd4db42c783471f5720803e716b9705f5'
COUNTS = (902, 5727, 2055)
TCK_FIX = [((9.600, 20.875), (9.005, 20.875)), ((9.005, 20.875), (8.880, 21.000))]     # L3-SIG 0.0762, FabB5_TckFix on the live board
REV4_MD5 = '4ab7ce28cb7ca568449b1161e50ce5f9'
PCBS = {'rev4': ([ROOT + '/backups/zulu_a7_fab_b.PcbDoc.pre-rev5',            # never the live board: it holds plan D
                  os.path.dirname(ROOT) + '/Rev_1_3/Imported zulu_a7.PrjPcb/zulu_a7_fab_b.PcbDoc'], REV4_MD5),
        'sister_rev3': ([SISTER + '/Imported zulu_a7.PrjPcb/Zulu_a7_no_pmod.PcbDoc'], '661482566444257d69feddf68a83f94e')}
W, H = 68.58, 25.40
STACK = JL.STACK
X5_PATTERN = 'JST-SM04B-SRSS-TB'
X5_PINS = {'1': 'GND', '2': 'VCC3V3', '3': 'I2C-SDA', '4': 'I2C-SCL', 'MP1': 'GND', 'MP2': 'GND'}
X5_BODY = (-3.0, -2.18, 3.0, 2.07)             # housing, local frame at rot 0 (JST eSH.pdf p.1 / p.3)
X5_HEIGHT = 2.95
X5_PLUG_OUT = 2.0                              # SHR-04V-S stands this far out of the mouth face (JST 6.25 mated depth - 4.25)
J1_BODY = (62.59, 5.08, 67.67, 20.32)
J1_HEIGHT = 8.51
PMOD_W = 20.32                                 # Digilent Pmod spec 510-002 p.3: module "should be 0.8 in wide", connector centred
SITES = {'NE_E_0.40': dict(x=65.80, y=21.60, rot=90.0), 'NE_E_0.30': dict(x=65.90, y=21.60, rot=90.0),
         'NE_N_0.40': dict(x=64.78, y=22.62, rot=180.0)}
DROPPABLE = {'FT-PWREN#': 'U2-60', 'UART_FT_DTR#': 'U2-43'}
USB_HASH = '8e4660cf3c4d702dc00fb57ce9212718'


def md5(p):
    return hashlib.md5(open(p, 'rb').read()).hexdigest()


def pcb(which='rev4'):
    """scratch copy of a PcbDoc (copied once, md5-checked)"""
    srcs, want = PCBS[which]
    dst = SCRATCH + '/' + which + '.PcbDoc'
    if not os.path.exists(dst) or md5(dst) != want:
        src = next((p for p in srcs if os.path.exists(p) and md5(p) == want), None)
        if src is None:
            raise SystemExit('no file with md5 %s among %s' % (want, srcs))
        os.makedirs(SCRATCH, exist_ok=True)
        tmp = '%s.%d_%d' % (dst, os.getpid(), threading.get_ident())
        shutil.copyfile(src, tmp)
        if md5(tmp) != want:
            raise SystemExit('copy of %s is damaged' % src)
        try:
            os.replace(tmp, dst)
        except PermissionError:                       # another process holds the same finished copy open
            os.remove(tmp)
    return dst


def load_base():
    if md5(BASE) != BASE_MD5:
        raise SystemExit('base.json md5 %s != %s' % (md5(BASE), BASE_MD5))
    M = json.load(open(BASE))
    for v in M['vias']:
        v['span'] = JL.span(v)
    return M


_PL = {}


def placements(which='rev4'):
    if which not in _PL:
        _PL[which] = JL.placements(pcb(which))
    return _PL[which]


def local_of(pads, c):
    """{pad: (lx, ly, w0, h0)} of one part from its pads and its Components6 placement c"""
    d = {}
    for p in pads:
        lx, ly = JL.pad_local(p['x'], p['y'], c['x'], c['y'], c['rot'], c['layer'])
        w0, h0 = (p['w'], p['h']) if int(round(c['rot'] / 90.0)) % 2 == 0 else (p['h'], p['w'])
        d[p['pad']] = (round(lx, 4), round(ly, 4), w0, h0)
    return d


_X5 = {}


def x5_native():
    """the sister board's released X5: pad records (sliver form), local pads, owned overlay in the local frame"""
    if _X5:
        return _X5
    path = pcb('sister_rev3')
    P = SL.read_pcb(path)
    c = placements('sister_rev3')['X5']
    loc, recs = {}, {}
    for (ref, pad), r in P['pads'].items():
        if ref != 'X5':
            continue
        lx, ly = JL.pad_local(r['x'], r['y'], c['x'], c['y'], c['rot'], c['layer'])
        loc[pad] = (round(lx, 4), round(ly, 4), round(r['per']['Top']['sx'], 4), round(r['per']['Top']['sy'], 4))
        recs[pad] = dict(r, rot=(r['rot'] - c['rot']) % 360.0)
        if int(round(recs[pad]['rot'] / 90.0)) % 2:
            a = loc[pad]
            loc[pad] = (a[0], a[1], a[3], a[2])
    ink = {'tracks': [], 'arcs': []}
    import olefile
    import struct
    f = olefile.OleFileIO(path)
    refs = [q.get('SOURCEDESIGNATOR') for q in JL.components(path)]
    U = JL.U

    def I(b, o):
        return struct.unpack('<i', b[o:o + 4])[0] * U

    def lp(x, y):
        a, b = JL.pad_local(x, y, c['x'], c['y'], c['rot'], c['layer'])
        return round(a, 4), round(b, 4)
    for t, (b,) in JL._recs(f.openstream('Tracks6/Data').read(), 1):
        ci = struct.unpack('<H', b[7:9])[0]
        if b[0] == 33 and ci != 0xFFFF and refs[ci] == 'X5':
            ink['tracks'].append((lp(I(b, 13), I(b, 17)), lp(I(b, 21), I(b, 25)), round(I(b, 29), 4)))
    for t, (b,) in JL._recs(f.openstream('Arcs6/Data').read(), 1):
        ci = struct.unpack('<H', b[7:9])[0]
        if b[0] == 33 and ci != 0xFFFF and refs[ci] == 'X5':
            ink['arcs'].append((lp(I(b, 13), I(b, 17)), round(I(b, 21), 4), round(I(b, 41), 4)))
    f.close()
    _X5.update(loc=loc, recs=recs, ink=ink, place=c)
    return _X5


def rot_box(b, x, y, rot, layer='TOP'):
    pts = [JL.pad_world(px, py, x, y, rot, layer) for px in (b[0], b[2]) for py in (b[1], b[3])]
    return (min(p[0] for p in pts), min(p[1] for p in pts), max(p[0] for p in pts), max(p[1] for p in pts))


SPEC_KEYS = {'_note', 'j1_d', 'x5', 'parts', 'new_parts', 'pin_map', 'drop_nets', 'x5_nets', 'silk_moves'}


def build(spec, base=None):
    """spec -> dict(base_moved, comps, cur, new, added, patch(P) -> sliver records, problems, warnings, ink)"""
    unknown = set(spec) - SPEC_KEYS
    if unknown:
        raise ValueError('unknown spec keys %s (allowed %s)' % (sorted(unknown), sorted(SPEC_KEYS)))
    M = base or load_base()
    place = placements()
    cur, new, warn = {}, {}, []
    parts = {k: dict(v) for k, v in (spec.get('parts') or {}).items()}
    d = float(spec.get('j1_d', 0.0))
    if 'J1' in parts:
        raise ValueError('move J1 with j1_d only')
    if abs(d) > 1e-9:
        parts['J1'] = {'y': place['J1']['y'] + d}
    byref = {}
    for p in M['pads']:
        byref.setdefault(p['ref'], []).append(p)
    base_pads = {(p['ref'], p['pad']): p for p in M['pads']}
    moved = {}
    for ref, s in sorted(parts.items()):
        if ref not in place or ref not in byref:
            raise ValueError('%s is not on the board' % ref)
        c = {k: place[ref][k] for k in ('x', 'y', 'rot', 'layer')}
        n = {'x': round(float(s.get('x', c['x'])), 5), 'y': round(float(s.get('y', c['y'])), 5),
             'rot': float(s.get('rot', c['rot'])) % 360.0, 'layer': str(s.get('layer', c['layer'])).upper()}
        if set(s) - {'x', 'y', 'rot', 'layer'}:
            raise ValueError('%s: unknown part keys %s' % (ref, set(s)))
        if n['layer'] != c['layer']:
            raise ValueError('%s: side change not modelled' % ref)
        if not JL.is_quarter(n['rot']):
            raise ValueError('%s: rot must be a multiple of 90' % ref)
        LOC = {ref: local_of(byref[ref], c)}
        for q in JL.place_pads(base_pads, LOC, ref, n['x'], n['y'], n['rot'], n['layer']):
            moved[(ref, q['pad'])] = q
        cur[ref], new[ref] = c, n
    pads = [dict(moved.get((p['ref'], p['pad']), p)) for p in M['pads']]
    # ---- nets: dropped status inputs, then the pin map
    drop = list(spec.get('drop_nets') or [])
    for net in drop:
        if net not in DROPPABLE:
            raise ValueError('drop_nets may only hold %s' % sorted(DROPPABLE))
    pm = {str(k).replace('U1-', ''): v for k, v in (spec.get('pin_map') or {}).items()}
    pin_changes = []
    for p in pads:
        if p['net'] in drop:
            if p['ref'] == 'U1':
                pin_changes.append(['U1-' + p['pad'], p['net'], pm.get(p['pad'], '')])
            p['net'] = pm.get(p['pad'], '') if p['ref'] == 'U1' else ''
            if p['ref'] == 'U1':
                pm.pop(p['pad'], None)
        elif p['ref'] == 'U1' and p['pad'] in pm:
            pin_changes.append(['U1-' + p['pad'], p['net'], pm[p['pad']]])
            p['net'] = pm.pop(p['pad'])
    if pm:
        raise ValueError('pin_map names unknown balls %s' % sorted(pm))
    # ---- new parts
    added = {}
    rows = []
    x5 = spec.get('x5')
    xnets = dict(X5_PINS)
    xnets.update({str(k): v for k, v in (spec.get('x5_nets') or {}).items()})
    if x5:
        s = dict(SITES[x5]) if isinstance(x5, str) else dict(x5)
        n = {'x': float(s['x']), 'y': float(s['y']), 'rot': float(s.get('rot', 90.0)) % 360.0, 'layer': str(s.get('layer', 'TOP')).upper()}
        if n['layer'] != 'TOP' or not JL.is_quarter(n['rot']):
            raise ValueError('X5: Top side, quarter turns only')
        added['X5'] = dict(n, pattern=X5_PATTERN, src=None)
        loc = x5_native()['loc']
        for pad in ('1', '2', '3', '4', 'MP1', 'MP2'):
            rows.append(('X5', pad, xnets[pad], loc[pad], n, 'rect'))
    for q in spec.get('new_parts') or []:
        ref, pat = q['ref'], q['pattern']
        if ref in place or ref in added:
            raise ValueError('%s already exists' % ref)
        src = next((r for r in sorted(place) if place[r]['pattern'] == pat and r in byref and JL.is_quarter(place[r]['rot']) and
                    (r[0] == ref[0])), None)
        if src is None:
            raise ValueError('no part with footprint %s (first letter %s) on the board to clone' % (pat, ref[0]))
        n = {'x': float(q['x']), 'y': float(q['y']), 'rot': float(q.get('rot', 0.0)) % 360.0, 'layer': str(q.get('layer', 'BOTTOM')).upper()}
        if not JL.is_quarter(n['rot']) or n['layer'] not in ('TOP', 'BOTTOM'):
            raise ValueError('%s: bad rot / layer' % ref)
        loc = local_of(byref[src], place[src])
        if set(q['nets']) != set(loc):
            raise ValueError('%s: nets must name pads %s' % (ref, sorted(loc)))
        added[ref] = dict(n, pattern=pat, src=src)
        for pad in sorted(loc):
            rows.append((ref, pad, q['nets'][pad], loc[pad], n, byref[src][0]['shape']))
    for ref, pad, net, (lx, ly, w0, h0), n, shape in rows:
        px, py = JL.pad_world(lx, ly, n['x'], n['y'], n['rot'], n['layer'])
        w, h = (w0, h0) if int(round(n['rot'] / 90.0)) % 2 == 0 else (h0, w0)
        pads.append({'ref': ref, 'pad': pad, 'net': net, 'x': round(px, 4), 'y': round(py, 4), 'shape': shape, 'w': round(w, 4),
                     'h': round(h, 4), 'layers': ['Top Layer' if n['layer'] == 'TOP' else 'Bottom Layer'], 'drill': 0.0, 'plated': False})
    Bm = {'board': dict(M['board']), 'planes': dict(M['planes']), 'pads': pads, 'tracks': M['tracks'], 'vias': M['vias']}
    # ---- comps for body_check (every part of the PcbDoc + the new ones)
    mech = json.load(open(HARNESS + '/body_mech.json'))
    mech.pop('_note', None)
    if 'X5' in added:
        ps = [p for p in pads if p['ref'] == 'X5']
        e = (min(p['x'] - p['w'] / 2 for p in ps), min(p['y'] - p['h'] / 2 for p in ps),
             max(p['x'] + p['w'] / 2 for p in ps), max(p['y'] + p['h'] / 2 for p in ps))
        b = rot_box(X5_BODY, added['X5']['x'], added['X5']['y'], added['X5']['rot'])
        mech['X5'] = {'side': 'Top', 'pattern': X5_PATTERN, 'off': [round(b[i] - e[i], 4) for i in range(4)]}
    comps = []
    for ref, c in place.items():
        n = new.get(ref, c)
        comps.append({'ref': ref, 'layer': n['layer'], 'rot': n['rot'], 'pattern': c['pattern'], 'height': 0.0})
    for ref, n in added.items():
        comps.append({'ref': ref, 'layer': n['layer'], 'rot': n['rot'], 'pattern': n['pattern'], 'height': 0.0})

    def patch(P):
        """sliver.read_pcb(rev4) -> the same with the movers turned and the new parts' pad records added"""
        Q = SK.patch_pcb(P, cur, new, {})
        recs = dict(Q['pads'])
        for ref, n in added.items():
            if ref == 'X5':
                src_r = {pad: (r, r['rot']) for pad, r in x5_native()['recs'].items()}
                for pad, (r, local) in src_r.items():
                    recs[(ref, pad)] = dict(r, ref=ref, pad=pad, rot=(n['rot'] + local) % 360.0)
                continue
            c = place[n['src']]
            for (r0, pad), r in P['pads'].items():
                if r0 != n['src']:
                    continue
                local = (r['rot'] - c['rot']) if c['layer'] == 'TOP' else (c['rot'] - r['rot'])
                per = r['per'] if c['layer'] == n['layer'] else {'Top': r['per']['Bottom'], 'Bottom': r['per']['Top']}
                on = r['on'] if c['layer'] == n['layer'] else ('Top',) if n['layer'] == 'TOP' else ('Bottom',)
                recs[(ref, pad)] = dict(r, ref=ref, pad=pad, per=per, on=on,
                                        rot=((n['rot'] + local) if n['layer'] == 'TOP' else (n['rot'] - local)) % 360.0)
        return dict(Q, pads=recs)
    ink = {'tracks': [], 'arcs': []}
    if 'X5' in added:
        n = added['X5']
        for a, b, w in x5_native()['ink']['tracks']:
            (x1, y1), (x2, y2) = (JL.pad_world(u[0], u[1], n['x'], n['y'], n['rot'], 'TOP') for u in (a, b))
            ink['tracks'].append(dict(layer=33, ref='X5', x1=x1, y1=y1, x2=x2, y2=y2, w=w))
        for c0, r, w in x5_native()['ink']['arcs']:
            cx, cy = JL.pad_world(c0[0], c0[1], n['x'], n['y'], n['rot'], 'TOP')
            ink['arcs'].append(dict(layer=33, ref='X5', cx=cx, cy=cy, r=r, a0=0.0, a1=360.0, w=w))
    return {'base_moved': Bm, 'comps': {'comps': comps, 'mech': mech}, 'cur': cur, 'new': new, 'added': added, 'patch': patch,
            'ink': ink, 'pin_changes': pin_changes, 'drop': drop, 'x5_nets': xnets, 'warnings': warn, 'j1_d': d}
