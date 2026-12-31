"""compare_rev6.py -- does a saved PcbDoc hold the Rev 5 board plus exactly the planned change?  Read only.

    python -B altium/compare_rev6.py [BOARD.PcbDoc] --stage eco|final --plan PLANDIR [--unmarked]
    python -B altium/compare_rev6.py --calibrate          the same comparison on pairs of real Altium saves (see calibrate())

Every object of the two files is compared with its whole record (pcbdoc_r6.py says which few bytes are masked): components, pads (name,
number, size, shape, net, position, paste and mask), tracks, vias, arcs, texts, fills and keep-outs, regions, 3D bodies, polygons, rules,
classes, differential pairs, nets, parameters, board outline and layer stack (Board6, BoardRegions), and every other stream of the file.
What the plan does not explain is printed as DIFF, one line each.  Exit 0 only when there is none.

Stages (cumulative)
  base     the Rev 5 board itself
  eco      after the ECO and its save: X3 is the Molex at the 3M's origin (8.90, 12.70) rotation 90, its net pins connected; X3, JP3 and
           JP4 texts as tools/x3_molex_sch.py writes them.  X3-B without a net and the ratsnest are notes here: the scripts follow.
  placed, copper     after FabB6_Place / FabB6_Copper, if the operator saved there (rescue only; no step of RUN_ORDER.md saves there)
  final    everything: place, copper, keep-outs, planes poured again, no open connection, and every 0.30/0.15 laser marked as a
           microvia.  --unmarked: the save before tools/mark_microvias.py (the new lasers may be unmarked).
The poured copper of the two planes is different by design once the vias moved: its cut-out count is printed, not judged (DRC and the
release gates judge it).
"""
import argparse
import collections
import os
import re
import sys

sys.dont_write_bytecode = True
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import pcbdoc_r6 as D  # noqa: E402
import plan_r6 as R  # noqa: E402

STAGES = ('base', 'eco', 'placed', 'copper', 'final')
TOL = 0.0005 / D.U                                                   # a part the scripts placed: 0.5 um; Altium rounds each point to 1 unit
BODY_TOL = 0.001 / D.U                                               # 3D body outlines: the library holds 7.0245 x 6.5495 for 7.025 x 6.55
Ctr = collections.Counter
LIB_FIELDS = {'HEIGHT': '50.3937mil', 'DESCRIPTION': 'Molex 503398-1892 microSD push-push socket, 1.28 mm high; land pattern per Molex SD-503398-003 '
              'sheet 2; GCT MEM2080-00-128-00-A fits the same pads'}
# streams that Altium rewrites on every save, or that the object comparison covers
OWN = {s + e for s in ('Tracks6', 'Vias6', 'Arcs6', 'Pads6', 'Texts6', 'Fills6', 'Regions6', 'ShapeBasedRegions6', 'ComponentBodies6',
                       'ShapeBasedComponentBodies6', 'Components6', 'Nets6', 'Board6', 'Rules6', 'Classes6', 'DifferentialPairs6', 'Polygons6',
                       'Connections6', 'PrimitiveParameters', 'WideStrings6', 'PrimitiveGuids', 'UniqueIDPrimitiveInformation',
                       'PadViaLibraryCache', 'PadViaCacheLibraryLinksSection', 'DrillManager', 'Texts', 'LettersGeometry')
       for e in ('/Data', '/Header', '')} | {'FileHeader', 'FileHeaderSix'}
BOARD_MASK = re.compile(r'DATE|TIME|FILENAME|HASHKEY#\d+|HASHVALUE#\d+|.*USEDBYPRIMS')


class Want(object):
    """one expected new object: test(o) returns a list of faults, empty when o is it"""

    def __init__(self, kind, ref, name, what, test, net=None):
        self.kind, self.ref, self.name, self.what, self.test, self.net = kind, ref, name, what, test, net


class Change(object):
    """what may differ from the base board: objects gone, objects wanted, component fields, parameters"""

    def __init__(self):
        self.gone, self.want, self.comp, self.param, self.notes = [], [], {}, {}, []
        self.repour, self.rats_ok, self.marked = False, False, True

    def drop(self, objs):
        self.gone += list(objs)

    # ---------------------------------------------------------------- a part moved and turned
    def moved(self, B, ref, go, dr, org, rot):
        """part ref: every primitive taken through go (units -> units) and turned by dr degrees"""
        for k in B.o:
            for o in B.of(k, ref):
                self.drop([o])
                self.want.append(Want(k, ref, o.name, 'moved ' + D.show(o), self._moved_test(o, go, dr)))
        self.comp.setdefault(ref, {}).update(X=org[0], Y=org[1], ROTATION=rot)

    @staticmethod
    def _moved_test(o, go, dr):
        pts = [go(x, y) for x, y in o.pts]
        nums = list(o.nums)
        if o.kind == 'pad':
            nums[0] = round((nums[0] + dr) % 360, 6)
        if o.kind == 'arc' and nums[2] != 'full':
            nums[2], nums[3] = (nums[2] + dr) % 360, (nums[3] + dr) % 360

        def test(q):
            f = []
            if (q.layer, q.net, q.poly) != (o.layer, o.net, o.poly):
                f.append('layer / net %s %s, expected %s %s' % (D.LAYER.get(q.layer, q.layer), q.net, D.LAYER.get(o.layer, o.layer), o.net))
            if o.kind != 'text' and not D.shape_near(pts, q.pts, TOL):          # the hidden designator and comment are laid out by Altium
                f.append('at %s, expected %s' % (D.show(q), ', '.join('(%.4f, %.4f)' % (D.mm(x), D.mm(y)) for x, y in pts[:4])))
            if len(q.nums) != len(nums) or any(a != b if isinstance(a, str) or isinstance(b, str) else abs(a - b) > 1e-6 for a, b in zip(q.nums, nums)):
                f.append('size or angle %s, expected %s' % (q.nums, tuple(nums)))
            if q.style != o.style:
                f.append('other properties differ')
            return f
        return test

    # ---------------------------------------------------------------- a part gets a library footprint
    def footprint(self, B, ref, prims, pattern, org, rot, nets, comment, bottom=False, body=True, maybe=(), comp=None, old_prims=True):
        """part ref becomes the footprint (prims) at org (units) / rot; nets: pad -> net; maybe: pads that may still lack it"""
        if old_prims:
            for k in B.o:
                self.drop(B.of(k, ref))
        c0 = B.comp[ref]
        flip = {1: 32, 33: 34, 35: 36, 37: 38} if bottom else {}

        def go(x, y):
            a, b = D.turn(x, -y if bottom else y, rot)
            return org[0] + a, org[1] + b
        old = {o.raw[4][86:94] + o.raw[4][101:103] for o in B.of('pad', ref)}      # paste / mask expansion as the rules gave the old pads
        assert len(old) == 1, 'the old pads of %s do not share one paste / mask expansion' % ref
        old = old.pop()
        for t, s in prims:
            b = s[4] if t == 2 else s[0]
            ly = flip.get(b[0], b[0])
            if t == 2:
                name = s[0][1:].decode('latin1')
                self.want.append(Want('pad', ref, name, 'pad %s-%s' % (ref, name),
                                      self._pad_test(ref, name, s, go(D.I4(b, 13), D.I4(b, 17)), ly, rot, nets.get(name, ''), name in maybe, old)))
            elif t in (1, 4):
                pts = [go(D.I4(b, 13), D.I4(b, 17))] + ([go(D.I4(b, 21), D.I4(b, 25))] if t == 4 else [])
                num = (D.I4(b, 29),) if t == 4 else (D.I4(b, 21), D.I4(b, 41), 'full', 'full')
                assert t == 4 or abs(abs(D.F8(b, 33) - D.F8(b, 25)) - 360) < 1e-6, 'an open arc in the footprint is not handled'
                kind = 'track' if t == 4 else 'arc'
                what = '%s of %s on %s at %s' % (kind, ref, D.LAYER.get(ly, ly), ', '.join('(%.4f, %.4f)' % (D.mm(x), D.mm(y)) for x, y in pts))
                self.want.append(Want(kind, ref, '', what, self._line_test(pts, num, ly)))
            elif t == 12:
                if body:
                    q0, _, prop, _, _ = D.outline(b, False)
                    prop = D.BODY_MASK.sub('', prop)
                    prop = prop.replace('BODYPROJECTION=0', 'BODYPROJECTION=1') if bottom else prop
                    for k in ('body', 'cbody'):
                        self.want.append(Want(k, ref, '', '3D body of %s' % ref, self._body_test([go(x, y) for x, y in q0], prop, ly, k)))
            else:
                raise AssertionError('footprint primitive type %d is not handled' % t)
        for nm, flags in ((ref, (0, 1)), (comment, (1, 0))):
            t0 = [o for o in B.of('text', ref) if o.nums[4:] == flags]
            assert len(t0) == 1, '%s: designator / comment text' % ref
            self.want.append(Want('text', ref, nm, 'hidden text %r of %s' % (nm, ref), self._text_test(t0[0], rot - float(c0['ROTATION']))))
        d = self.comp.setdefault(ref, {})
        d.update(PATTERN=pattern, X=org[0], Y=org[1], ROTATION=rot)
        d.update(comp or {})
        assert c0['NAMEON'] == c0['COMMENTON'] == 'FALSE'

    def _pad_test(self, ref, name, s, p, ly, rot, net, maybe, old):
        b = s[4]

        def test(q):
            z, f = q.raw[4], []
            if q.net != net:
                if maybe and q.net == '':
                    self.notes.append('%s-%s has no net yet (expected %s): PlaceRev6 sets it' % (ref, name, net))
                else:
                    f.append('net %r, expected %r' % (q.net, net))
            if not D.near(q.pts[0], p, TOL):
                f.append('at (%.4f, %.4f), expected (%.4f, %.4f)' % (D.mm(q.pts[0][0]), D.mm(q.pts[0][1]), D.mm(p[0]), D.mm(p[1])))
            if q.layer != ly or z[21:52] != b[21:52] or abs((q.nums[0] - D.F8(b, 52) - rot + 180) % 360 - 180) > 1e-6:
                f.append('layer, size, shape, hole or rotation: is %s' % D.show(q))
            if z[60:62] != b[60:62] or list(q.raw[1:4]) + [q.raw[5]] != list(s[1:4]) + [s[5]]:
                f.append('plating flag or the records beside the pad')
            if z[86:94] + z[101:103] != old:
                f.append('paste / mask expansion %.4f / %.4f (modes %s), expected %.4f / %.4f' % (
                    D.mm(D.I4(z, 86)), D.mm(D.I4(z, 90)), z[101:103].hex(), D.mm(D.I4(old, 0)), D.mm(D.I4(old, 4))))
            return f
        return test

    @staticmethod
    def _line_test(pts, num, ly):
        return lambda q: [] if q.layer == ly and q.net == '' and q.poly is None and q.style[0][2] != 2 and q.nums == num and \
            D.shape_near(pts, q.pts, TOL) else ['is %s' % D.show(q)]

    @staticmethod
    def _body_test(pts, prop, ly, k):
        def test(q):
            f = [] if q.layer == ly and D.shape_near(pts, q.pts, BODY_TOL) else ['is %s' % D.show(q)]
            g = D.BODY_MASK.sub('', D.outline(q.raw[0], k == 'body')[2])
            if g != prop:
                f.append('properties %s' % sorted(set(g.split('|')) ^ set(prop.split('|'))))
            return f
        return test

    @staticmethod
    def _text_test(t0, dr=0.0):
        """a hidden text keeps all its properties; its angle (nums[2]) stays or turns with the part by dr (Altium turned that of X3, 2026-12-16)"""
        turned = t0.nums[:2] + ((t0.nums[2] + dr) % 360.0,) + t0.nums[3:]
        return lambda q: [] if (q.layer, q.net, q.style) == (t0.layer, t0.net, t0.style) and q.nums in (t0.nums, turned) else \
            ['side, size or properties of the text changed: %s' % D.show(q)]

    # ---------------------------------------------------------------- free texts, copper, keep-out fills
    def text(self, o, name=None, at=None):
        """free text o gets another string and / or another anchor"""
        self.drop([o])
        nm, p = name or o.name, o.pts[0] if at is None else (D.units(at[0]), D.units(at[1]))

        def test(q):
            f = [] if D.near(q.pts[0], p, 2) else ['at (%.4f, %.4f), expected (%.4f, %.4f)' % tuple(D.mm(v) for v in q.pts[0] + tuple(p))]
            return f + ([] if (q.layer, q.net, q.poly, q.nums, q.style) == (o.layer, o.net, o.poly, o.nums, o.style) else
                        ['side, size, rotation or properties changed: %s' % D.show(q)])
        self.want.append(Want('text', '', nm, 'text %r at (%.4f, %.4f)' % (nm, D.mm(p[0]), D.mm(p[1])), test))

    @staticmethod
    def loose(o):
        """the remaining properties of a script-made object, without what Altium adds later: bytes 42-43 of a track or fill are a number it
        hands out (1, 2, 3 or none on the base), a via's rule values are worked out at the next recalculation"""
        return D.blank(o.style[0], (42, 44)) if o.kind in ('track', 'fill') else D.soft(o)[0]

    def _cu_test(self, net, ly, pts, nums, styles):
        def test(q):
            ok = q.net == net and q.layer == ly and q.poly is None and D.shape_near(pts, q.pts, 2) and len(q.nums) == len(nums) and \
                all(abs(a - b) <= 2 for a, b in zip(q.nums, nums))
            return (['is %s' % D.show(q)] if not ok else []) + (['lies there, but with other properties than the copper of the board'] if ok and self.loose(q) not in styles else [])
        return test

    def copper(self, B, rt, rv, at, av):
        self.drop(rt)
        self.drop(rv)
        ts, vs = collections.defaultdict(set), collections.defaultdict(set)
        for o in B.routed():
            ts[o.layer].add(self.loose(o))
        for o in B.o['via']:
            vs[tuple(round(D.mm(v), 4) for v in o.nums[:2]) + tuple(o.nums[2:])].add(self.loose(o))
        for t in at:
            p = [(D.units(t['x1']), D.units(t['y1'])), (D.units(t['x2']), D.units(t['y2']))]
            self.want.append(Want('track', '', '', 'added track %s %s %.4f (%.4f, %.4f)-(%.4f, %.4f)' % (t['net'], t['layer'], t['w'], t['x1'], t['y1'], t['x2'], t['y2']),
                                  self._cu_test(t['net'], D.CODE[t['layer']], p, (D.units(t['w']),), ts[D.CODE[t['layer']]]), t['net']))
        for v in av:
            lo, hi = D.CODE[v['from']], D.CODE[v['to']]
            self.want.append(Want('via', '', '', 'added via %s (%.4f, %.4f) %s-%s' % (v['net'], v['x'], v['y'], v['from'], v['to']),
                                  self._cu_test(v['net'], 74, [(D.units(v['x']), D.units(v['y']))], (D.units(v['size']), D.units(v['hole']), lo, hi), vs[(v['size'], v['hole'], lo, hi)]), v['net']))

    def fills(self, old, new, like):
        self.drop(old)
        st, ly = {self.loose(o) for o in like}, like[0].layer

        def test_for(p):
            def test(q):
                f = [] if q.layer == ly and q.net == '' and D.shape_near(p, q.pts, 2) and q.nums == (0.0,) else ['is %s' % D.show(q)]
                return f + ([] if self.loose(q) in st else ['keep-out kind / restriction flags %s, expected %s' % (q.raw[0][44:47].hex(), like[0].raw[0][44:47].hex())])
            return test
        for b in new:
            p = [(D.units(b[0]), D.units(b[1])), (D.units(b[2]), D.units(b[3]))]
            self.want.append(Want('fill', '', '', 'keep-out fill %s [%s]' % (D.LAYER[ly], ', '.join('%.4f' % v for v in b)), test_for(p)))


# ------------------------------------------------------------------------------------------------------------ the comparison
def short(v):
    v = str(v)
    return v if len(v) < 70 else v[:67] + '...'


def key(o):
    return (o.kind, o.ref, o.net, o.poly, o.layer, o.name, o.pts, o.nums, o.style)


def laser(o):
    return (o.nums[2], o.nums[3]) in D.LASER_SPANS and D.mm(o.nums[1]) < 0.1501


def primitives(B, N, ch, bad, info):
    gone = {id(o) for o in ch.gone}
    for kind in D.STREAM:
        pool = collections.defaultdict(list)
        for o in N.o[kind]:
            pool[key(o)].append(o)
        miss, kept = [], []
        for o in B.o[kind]:
            if id(o) in gone:
                continue
            q = pool.get(key(o))
            if q:
                kept.append((o, q.pop()))
            else:
                miss.append(o)
        left = [o for v in pool.values() for o in v]
        if kind == 'via' and miss:                                    # only Altium's cached rule values differ (one side has none yet)
            same = collections.defaultdict(list)
            for o in left:
                same[(o.net, o.pts, o.nums, D.soft(o))].append(o)
            for o in list(miss):
                q = next((q for q in same[(o.net, o.pts, o.nums, D.soft(o))] if D.cached(q) != D.cached(o)), None)
                if q:
                    same[(o.net, o.pts, o.nums, D.soft(o))].remove(q)
                    kept.append((o, q))
                    miss = [x for x in miss if x is not o]
                    left = [x for x in left if x is not q]
        by = collections.defaultdict(list)
        for o in left:
            by[(o.ref, o.name)].append(o)
        hits, rest = [], []
        for w in (w for w in ch.want if w.kind == kind):              # exact hits first, then the one wrong candidate
            c = by[(w.ref, w.name)]
            h = next((o for o in c if (w.net is None or o.net == w.net) and not w.test(o)), None)
            if h is None:
                rest.append(w)
            else:
                c[:] = [o for o in c if o is not h]
                hits.append(h)
        for w in rest:
            c = by[(w.ref, w.name)]
            if (w.ref or w.name) and len(c) == 1:
                bad.append('%s: %s' % (w.what, '; '.join(w.test(c[0]))))
                c.clear()
            else:
                bad.append('missing: ' + w.what)
        left = [o for v in by.values() for o in v]
        if kind in ('region', 'sregion') and (ch.repour or ch.rats_ok):              # the two poured planes
            pm, pl = [o for o in miss if o.poly is not None], [o for o in left if o.poly is not None]
            ident = lambda o: (o.poly, o.net, o.layer)                # noqa: E731
            if Ctr(map(ident, pm)) == Ctr(map(ident, pl)):
                miss, left = [o for o in miss if o.poly is None], [o for o in left if o.poly is None]
                if kind == 'sregion' and pm:
                    info.append('plane copper poured again: ' + ', '.join('%s %s %d -> %d cut-outs' % (
                        D.LAYER[o.layer], o.net, o.nums[0], sum(q.nums[0] for q in pl if ident(q) == ident(o))) for o in pm))
        for o in list(miss):                                          # pair what is left for a readable message
            c = [q for q in left if (q.ref, q.name) == (o.ref, o.name) and (o.ref or o.name)]
            if len(c) == 1 and sum((q.ref, q.name) == (o.ref, o.name) for q in miss) == 1:
                q = c[0]
                d = [n for n, a, b in (('net', o.net, q.net), ('layer', o.layer, q.layer), ('place', o.pts, q.pts), ('size / angle', o.nums, q.nums),
                                       ('properties', o.style, q.style), ('polygon', o.poly, q.poly)) if a != b]
                if kind == 'text' and o.ref and d == ['place'] and N.comp.get(o.ref, {}).get('COMMENTON' if o.nums[4] else 'NAMEON') == 'FALSE':
                    ch.notes.append('hidden text %r of %s was laid out again' % (o.name, o.ref))
                else:
                    bad.append('changed (%s): %s -> %s' % (', '.join(d), D.show(o), D.show(q)))
                miss.remove(o)
                left.remove(q)
        bad += ['missing: ' + D.show(o) for o in miss] + ['not planned: ' + D.show(o) for o in left]
        if kind == 'via':
            bad += ['microvia mark %s -> %s: %s' % (o.mark, q.mark, D.show(q)) for o, q in kept if o.mark != q.mark and not (ch.marked and laser(q) and q.mark == 1)]
            wrong = [q for q in hits + left if q.mark != (1 if laser(q) else 0)]
            un = [q for q in wrong if laser(q) and q.mark == 0]
            bad += ['microvia mark %s on %s' % (q.mark, D.show(q)) for q in wrong if not (laser(q) and q.mark == 0)]
            if un and ch.marked:
                bad.append('%d new laser vias are not marked as microvias (run tools/mark_microvias.py), first %s' % (len(un), D.show(un[0])))
            elif un:
                ch.notes.append('%d new laser vias not marked yet' % len(un))
            info.append('vias %d, of them lasers %d, marked %d' % (len(N.o['via']), sum(map(laser, N.o['via'])), sum(o.mark == 1 for o in N.o['via'])))
            raw = sum(not D.cached(o) for o in N.o['via'])
            if raw:
                ch.notes.append('%d vias carry no cached rule values (mask, plane clearance) yet; Altium works them out by itself' % raw)
        if kind == 'track':
            info.append('routed tracks %d' % len(N.routed()))
        if kind == 'pad':
            info.append('pads %d, components %d' % (len(N.o['pad']), len(N.refs)))


def components(B, N, ch, bad):
    for r in sorted(set(B.comp) ^ set(N.comp)):
        bad.append('component %s %s' % (r, 'is gone' if r in B.comp else 'is new'))
    both = [x for x in B.refs if x in N.comp]
    for r in both:
        a, b, w = B.comp[r], N.comp[r], ch.comp.get(r, {})
        for k in sorted(set(a) | set(b) | set(w)):
            u, v = a.get(k), b.get(k)
            if k not in w:
                if u != v:
                    bad.append('component %s %s: %r -> %r' % (r, k, short(u), short(v)))
            elif k in ('X', 'Y'):
                if abs(D.mil(v) - w[k]) > 2:
                    bad.append('%s origin %s %.4f, expected %.4f' % (r, k, D.mm(D.mil(v)), D.mm(w[k])))
            elif k == 'ROTATION':
                if abs((float(v) - w[k] + 180) % 360 - 180) > 1e-6:
                    bad.append('%s rotation %g, expected %g' % (r, float(v), w[k]))
            elif v != w[k]:
                bad.append('%s %s is %r, expected %r' % (r, k, short(v), short(w[k])))
    pa, pb = B.params(), N.params()
    for r in both:
        w = ch.param.get(r, {})
        for k in sorted(set(pa[r]) | set(pb[r]) | {('', n) for n in w}):
            v = pb[r].get(k)
            e = w[k[1]] if k[0] == '' and k[1] in w else pa[r].get(k)
            if v != e:
                bad.append('parameter %s %s%s: %r, expected %r' % (r, k[0] and k[0] + ' ', k[1], v if v is None else short(v), e if e is None else short(e)))


def tables(B, N, bad):
    f = lambda L: {n['NAME']: {k: v for k, v in n.items() if k not in ('ROUTEDLENGTH', 'DELAYTOTAL')} for n in L}             # noqa: E731
    x, y = f(B.netrecs), f(N.netrecs)
    bad += ['net %s %s' % (n, 'is gone' if n in x else 'is new') for n in sorted(set(x) ^ set(y))]
    bad += ['net %s: properties changed' % n for n in sorted(set(x) & set(y)) if x[n] != y[n]]

    def named(X, stream, pre):
        L = D.texts(X.S.get(stream + '/Data', b''), pre)
        for c in L:
            if stream == 'Polygons6' and c.get('NET', '').isdigit():
                k = int(c['NET'])
                c['NET'] = X.nets[k] if k < len(X.nets) else 'net number %d, not on the board' % k
            if stream == 'Classes6':
                c['MEMBERS'] = tuple(sorted(c.pop(k) for k in [k for k in c if re.fullmatch(r'M\d+', k)]))
        return L
    for stream, pre, what in (('Polygons6', 0, 'polygon'), ('Classes6', 0, 'class'), ('Rules6', 2, 'rule'), ('DifferentialPairs6', 0, 'differential pair')):
        x, y = [Ctr(tuple(sorted(c.items())) for c in named(X, stream, pre)) for X in (B, N)]
        if x != y:
            nm = lambda c: '%s%s' % (dict(c).get('NAME'), '' if what != 'class' else ' (%d members)' % len(dict(c)['MEMBERS']))        # noqa: E731
            m, e = sorted((x - y).elements(), key=str), sorted((y - x).elements(), key=str)
            bad.append('%s: %d changed, gone or new: was %s; is %s' % (what, max(len(m), len(e)), [nm(c) for c in m][:6], [nm(c) for c in e][:6]))


def others(B, N, ch, bad):
    d = sorted(k for k in set(B.board) | set(N.board) if B.board.get(k) != N.board.get(k) and not BOARD_MASK.fullmatch(k))
    if d:
        bad.append('board record (outline, layer stack, origin, grids): %d fields changed: %s' % (
            len(d), ', '.join('%s %r -> %r' % (k, short(B.board.get(k)), short(N.board.get(k))) for k in d[:6])))
    for s in sorted(set(B.S) | set(N.S)):
        if s in OWN or B.S.get(s) == N.S.get(s):
            continue
        if s == 'Design Rule Checker Options6/Data':
            x, y = [[{k: v for k, v in c.items() if k != 'REPORTFILENAME'} for c in D.texts(X.S.get(s, b''))] for X in (B, N)]
            if x != y:
                bad.append('the DRC options changed')
        elif re.match(r'\w*Violation/', s):
            if s.endswith('/Data'):
                ch.notes.append('stored DRC marks %s: %d -> %d bytes' % (s.split('/')[0], len(B.S.get(s, b'')), len(N.S.get(s, b''))))
        else:
            bad.append('stream %s: %s -> %s bytes' % (s, len(B.S[s]) if s in B.S else 'none', len(N.S[s]) if s in N.S else 'none'))
    if N.rats:
        t = '%d connections open in the file: %s' % (len(N.rats), ', '.join('%s %d' % q for q in sorted(Ctr(N.rats).items())))
        (ch.notes if ch.rats_ok else bad).append(t)


def check(B, N, ch):
    """(differences, notes, info) between board N and base B + change ch"""
    bad, info = [], []
    ch.notes = []
    primitives(B, N, ch, bad, info)
    components(B, N, ch, bad)
    tables(B, N, bad)
    others(B, N, ch, bad)
    return bad, sorted(set(ch.notes)), info


def sch_texts():
    """what tools/x3_molex_sch.py writes into the sheets; the PcbDoc carries the same after the ECO"""
    import x3_molex_sch as S
    return S.DESCRIPTION, {k: v[1] for k, v in S.PARAMS.items() if k != 'Comment'}, S.PARAMS['Comment'][1], S.JP_DESC, S.JP_NOTE


def units2(p):
    return p[0] / D.U, p[1] / D.U


def change(pl, stage, marked=True):
    """the planned difference from the Rev 5 board at a stage, from plan_r6.Plan"""
    B, ch, n = pl.B, Change(), STAGES.index(stage)
    if n >= 1:
        desc, par, comment, jd, jn = sch_texts()
        eco = n == 1
        ch.footprint(B, 'X3', pl.prims, R.PATTERN, units2(pl.org_eco if eco else pl.org), R.ROT_ECO if eco else R.ROT, pl.net, comment, maybe=('B',) if eco else (),
                     comp={'SOURCEDESCRIPTION': desc[1], 'HEIGHT': LIB_FIELDS['HEIGHT'], 'FOOTPRINTDESCRIPTION': LIB_FIELDS['DESCRIPTION']})
        ch.param['X3'] = par
        for r in ('JP3', 'JP4'):
            a, p = B.comp[r]['SOURCEDESCRIPTION'], B.params()[r][('', 'NOTE')]
            assert a.count(jd[0]) == 1 and p.count(jn[0]) == 1, '%s texts of the base board are not those x3_molex_sch.py replaces' % r
            ch.comp[r] = {'SOURCEDESCRIPTION': a.replace(jd[0], jd[1])}
            ch.param[r] = {'NOTE': p.replace(jn[0], jn[1])}
    ch.rats_ok = 1 <= n < 4
    if n >= 2:
        for m in pl.moves:
            ch.moved(B, m['ref'], lambda x, y, m=m: units2(m['go'](x * D.U, y * D.U)), m['rot1'] - m['rot0'], units2(m['org1']), m['rot1'])
        ch.text(pl.rev_text, R.REV_NEW)
        for s in pl.silk_moves:
            ch.text(s['obj'], at=s['to'])
    if n >= 3:
        ch.copper(B, pl.rt, pl.rv, pl.at, pl.av)
    if n >= 4:
        ch.fills(pl.ko_old, pl.fills, pl.ko_old)
        ch.repour = True
    ch.marked = marked or n < 3
    return ch


# ------------------------------------------------------------------------------------------------------------ calibration on real saves
def calibrate():
    """The comparison must be silent on real pairs of Altium saves whose difference is known, and must speak when part of it is withheld:
      1 Rev 5 live against itself            2 the last Rev 5 step (one track added, marks)
      3 Rev 5 north-east step: 8 parts moved, 4 of them turned, 167 tracks / 42 vias out, 141 / 23 in, planes poured
      4 Asar Rev 3 ECO: Hirose -> MOLEX-503398-1892 (Bottom, no body in that library yet)
      5 Asar Rev 3 final: X3 + 5 parts moved, X3 body, text, 2 -> 13 keep-out fills, copper, planes poured; then marked
      6 X5, which an ECO brought onto this board from the project library (Top, rotation 90, with its 3D body), against that library"""
    j = os.path.join
    r5, as3 = j(R.REPO, 'Zulu_A7_Fab_B', 'Rev_1_4'), j(R.REPO, 'Asar_feather', 'Rev_3')
    f5 = lambda t: j(r5, 'backups', 'zulu_a7_fab_b.PcbDoc.' + t)                                   # noqa: E731
    out = []

    def say(n, what, res, want_bad=0):
        bad, notes, info = res
        good = len(bad) >= want_bad if want_bad else not bad
        out.append(good)
        print('%s %d %s: %d differences%s' % ('ok  ' if good else 'FAIL', n, what, len(bad), ' (%d or more expected)' % want_bad if want_bad else ''))
        for b in bad[:12 if not good else 2 if want_bad else 0]:
            print('       ' + b[:300])
        if not want_bad:
            print('       ' + '; '.join(info + notes)[:500])
    live = D.Doc(j(r5, R.PRJ, 'zulu_a7_fab_b.PcbDoc'))
    say(1, 'Rev 5 live against itself', check(live, live, Change()))
    c6, ch = D.Doc(f5('pre-c6-rev5')), Change()
    have = set(map(D.tkey, c6.routed()))
    t = [o for o in live.routed() if D.tkey(o) not in have]
    ch.copper(c6, [], [], [as_track(o) for o in t], [])
    say(2, 'Rev 5 last step, %d track added' % len(t), check(c6, live, ch))
    a, b, E = D.Doc(f5('pre-ne')), D.Doc(f5('pre-microvia-ne')), R.load_json(j(r5, 'tools', 'route', 'rev5', 'apply_ne', 'expected_ne.json'))
    ne = {'X5': {'NOTE': b.params()['X5'][('', 'NOTE')]}}            # a parameter of X5 was edited in the same step
    say(3, 'Rev 5 north-east step (X5 NOTE told from the save)', check(a, b, ne_change(a, E, ne)))
    say(3, '  the same, the move of J1 withheld', check(a, b, ne_change(a, E, ne, 'J1')), 15)
    pre, eco, fin, done = [D.Doc(p) for p in (j(as3, 'backups', 'asar_feather.PcbDoc.pre-x3-molex'), j(as3, 'backups', 'asar_feather.PcbDoc.after-eco'),
                                              j(as3, 'backups', 'asar_feather.PcbDoc.x3-molex.pre-microvia'), j(as3, 'Asar_feather.PrjPcb', 'asar_feather.PcbDoc'))]
    prims = D.footprint(j(as3, 'Asar_feather.PrjPcb', 'asar_feather.PcbLib'), R.PATTERN)
    c, ch = pre.comp['X3'], Change()
    ch.footprint(pre, 'X3', prims, R.PATTERN, (D.mil(c['X']), D.mil(c['Y'])), 270.0, R.P.NETS, R.MPN, bottom=True, body=False, comp={
        'SOURCEDESCRIPTION': 'microSD socket, push-push, Molex 503398-1892', 'HEIGHT': LIB_FIELDS['HEIGHT'], 'FOOTPRINTDESCRIPTION': LIB_FIELDS['DESCRIPTION'],
        'SOURCEFOOTPRINTLIBRARY': 'asar_feather.PcbLib'})
    ch.rats_ok = True
    pa, pb = pre.params(), eco.params()                             # parameters: told from the save, for every part the Asar ECO touched
    ch.param = {r: {k[1]: pb[r].get(k) for k in set(pa[r]) | set(pb[r]) if pa[r].get(k) != pb[r].get(k)} for r in ('X3', 'U1', 'JP3', 'JP4')}
    say(4, 'Asar ECO (parameters told from the save: %s)' % ', '.join('%s %s' % (r, k) for r in ch.param for k in sorted(ch.param[r])), check(pre, eco, ch))
    A = R.load_json(j(as3, 'tools', 'route', 'x3_molex', 'final', 'plan.json'))
    for q, marked in ((fin, False), (done, True)):
        ch = Change()
        for r in ('X3', 'C12', 'C146', 'C3', 'C9', 'R80'):
            u, v = eco.comp[r], q.comp[r]
            o0, o1, dr = (D.mil(u['X']), D.mil(u['Y'])), (D.mil(v['X']), D.mil(v['Y'])), float(v['ROTATION']) - float(u['ROTATION'])
            ch.moved(eco, r, lambda x, y, o0=o0, o1=o1, dr=dr: tuple(s + t for s, t in zip(o1, D.turn(x - o0[0], y - o0[1], dr))), dr, o1, float(v['ROTATION']))
        Z = Change()
        Z.footprint(eco, 'X3', prims, R.PATTERN, (D.units(43.975), D.units(11.43)), 270.0, R.P.NETS, R.MPN, bottom=True, old_prims=False)
        ch.want += [w for w in Z.want if w.kind in ('body', 'cbody')]               # AsarX3Body_MX1 drew the body there
        ch.text(next(o for o in eco.o['text'] if o.ref == '' and o.name == 'REV2'), 'REV3')
        ch.copper(eco, find(eco.routed(), A['remove']), find(eco.o['via'], A['remove_vias']), A['tracks'], A['vias'])
        ch.fills(eco.o['fill'], [[D.mm(v) for p in o.pts for v in p] for o in q.o['fill']], eco.o['fill'])
        ch.repour, ch.marked = True, marked
        say(5, 'Asar final%s' % (', marked' if marked else ', before mark_microvias'), check(eco, q, ch))
    k = next(i for i, w in enumerate(ch.want) if w.kind == 'fill')
    ch.want.pop(k)
    ch.gone = [o for o in ch.gone if o.kind != 'via']
    say(5, '  the same, one new fill and the via removals withheld', check(eco, q, ch), 40)
    ch, c, x5 = Change(), live.comp['X5'], 'JST-SM04B-SRSS-TB'
    prims = D.footprint(j(r5, R.PRJ, 'zulu_a7.PcbLib'), x5)
    ch.footprint(live, 'X5', prims, x5, (D.mil(c['X']), D.mil(c['Y'])), float(c['ROTATION']), {p.name: p.net for p in live.of('pad', 'X5')},
                 next(o.name for o in live.of('text', 'X5') if o.nums[4] == 1))
    say(6, 'X5 of Rev 5 against its library footprint, %d primitives' % len(prims), check(live, live, ch))
    print('CALIBRATION %s' % ('PASS' if all(out) else 'FAIL'))
    return 0 if all(out) else 1


def as_track(o):
    (a, b), (c, d) = o.pts
    return dict(net=o.net, layer=D.LAYER[o.layer], w=D.mm(o.nums[0]), x1=D.mm(a), y1=D.mm(b), x2=D.mm(c), y2=D.mm(d))


def find(objs, lst):
    """board objects of plan entries given in mm with 4 decimals"""
    out = []
    for e in lst:
        for o in objs:
            if o.net != e['net']:
                continue
            p = [D.mm(v) for q in o.pts for v in q]
            if o.kind == 'track':
                ok = D.LAYER[o.layer] == e['layer'] and any(max(abs(s - t) for s, t in zip(p, z)) < 2e-4 for z in (
                    (e['x1'], e['y1'], e['x2'], e['y2']), (e['x2'], e['y2'], e['x1'], e['y1'])))
            else:
                ok = max(abs(p[0] - e['x']), abs(p[1] - e['y'])) < 2e-4 and (D.LAYER[o.nums[2]], D.LAYER[o.nums[3]]) == (e['span'][0], e['span'][-1])
            if ok and not any(o is q for q in out):
                out.append(o)
                break
        else:
            raise R.PlanError('calibration: %s not found' % e)
    return out


def ne_change(a, E, param, skip=None):
    ch, nm = Change(), {v: k for k, v in D.SHORT.items()}
    ch.param = param
    for r, p in E['parts'].items():
        if r == skip:
            continue
        c = a.comp[r]
        o0, o1, dr = (D.mil(c['X']), D.mil(c['Y'])), (D.units(p['x']), D.units(p['y'])), p['rot'] - float(c['ROTATION'])
        ch.moved(a, r, lambda x, y, o0=o0, o1=o1, dr=dr: tuple(s + t for s, t in zip(o1, D.turn(x - o0[0], y - o0[1], dr))), dr, o1, p['rot'])
    tr, vi = {D.tkey(o): o for o in a.routed()}, {D.vkey(o): o for o in a.o['via']}
    at, av = [], []
    for k in E['keys']['at']:
        n, ly, *q = k.split('|')
        at.append(dict(zip(('w', 'x1', 'y1', 'x2', 'y2'), (int(v) / 1e4 for v in q)), net=n, layer=D.LAYER[nm[ly]]))
    for k in E['keys']['av']:
        n, x, y, h, s, lo, hi = k.split('|')
        av.append(dict(net=n, x=int(x) / 1e4, y=int(y) / 1e4, hole=int(h) / 1e4, size=int(s) / 1e4, **{'from': D.LAYER[nm[lo]], 'to': D.LAYER[nm[hi]]}))
    ch.copper(a, [tr[k] for k in E['keys']['rt']], [vi[k] for k in E['keys']['rv']], at, av)
    ch.repour, ch.marked = True, False
    return ch


def main():
    ap = argparse.ArgumentParser(description=__doc__.split('\n')[0])
    ap.add_argument('board', nargs='?', default=R.LIVE)
    ap.add_argument('--stage', choices=STAGES)
    ap.add_argument('--plan')
    ap.add_argument('--unmarked', action='store_true')
    ap.add_argument('--calibrate', action='store_true')
    a = ap.parse_args()
    if a.calibrate:
        return calibrate()
    if not a.stage or not a.plan:
        ap.error('--stage and --plan are needed')
    try:
        pl = R.Plan(a.plan)
        N = D.Doc(a.board)
        bad, notes, info = check(pl.B, N, change(pl, a.stage, not a.unmarked))
    except (R.PlanError, ValueError, KeyError, OSError) as e:
        print('CANNOT COMPARE: %s: %s' % (type(e).__name__, e))
        return 2
    print('%s md5 %s, stage %s%s, plan %s (%s)' % (os.path.basename(a.board), D.md5(a.board), a.stage, ' unmarked' if a.unmarked else '', pl.name, pl.stamp))
    for t, L in (('     ', info), ('note ', notes), ('DIFF ', bad)):
        for x in L[:200]:
            print(t + x)
    if len(bad) > 200:
        print('DIFF ... %d more' % (len(bad) - 200))
    print('STAGE %s %s' % (a.stage, 'MATCH: the Rev 5 board plus exactly the plan' if not bad else 'MISMATCH: %d differences beyond the plan' % len(bad)))
    return 1 if bad else 0


if __name__ == '__main__':
    sys.exit(main())
