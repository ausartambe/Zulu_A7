"""sim_r6.py -- run the emitted DelphiScript files without Altium: a parser / translator for the Pascal subset they use and a mock of
the PCB API, filled from a board read by pcbdoc_r6 (read-only).  Port of Rev_5 tools/route/rev5/apply/sim_altium.py: parser and runtime
are the same, the mock also knows fills, regions, keep-outs, polygon copper, text anchors, pad nets and connection lines.

Not Altium.  What it proves: the files parse (a ';' before Else, an unbalanced Begin, a missing ')' stop it), every name is declared or one
of the API names listed here, And / Or evaluate both sides as DelphiScript does (so a Nil on the right-hand side fails), and the scripts'
own arithmetic and checks reach the stated dialog on the real board data.  What it cannot prove: how Altium itself behaves (ECO, rotation
side effects, text boxes, whether an object survives the save).  prove_rev6.py calibrates it with scripts that are known to pass on this
board in Altium.
"""
import re

KW = set('and array as begin case const div do downto else end except exit finally for function if in is mod nil not of or procedure repeat '
         'then to try type until uses var while with xor true false shl shr'.split())
TYPES = set('string integer double boolean tcoord tlayer tcoordrect tpolysegment tstringlist tinterfacelist idocument ipcb_board ipcb_boarditerator '
            'ipcb_groupiterator ipcb_component ipcb_pad ipcb_track ipcb_via ipcb_arc ipcb_text ipcb_net ipcb_polygon ipcb_componentbody '
            'ipcb_connection ipcb_fill ipcb_primitive'.split())
TOK = re.compile(r"\s+|\{[^}]*\}|//[^\n]*|(?P<str>(?:'(?:[^'\n]|'')*'|#\d+)+)|(?P<num>\d+\.\d+|\d+)|(?P<id>[A-Za-z_]\w*)|(?P<op>:=|<>|<=|>=|[-+*/=<>()\[\];:,.])")


class PascalError(Exception):
    pass


class Halt(Exception):
    pass


# --------------------------------------------------------------------------------------------------- translator
class Parser:
    def __init__(self, src, builtins):
        self.t, p = [], 0
        while p < len(src):
            m = TOK.match(src, p)
            if not m:
                raise PascalError('line %d: cannot read %r' % (src.count('\n', 0, p) + 1, src[p:p + 20]))
            for k in ('str', 'num', 'id', 'op'):
                if m.group(k) is not None:
                    self.t.append((k, m.group(k), src.count('\n', 0, p) + 1))
            p = m.end()
        self.t.append(('eof', '', 0))
        self.i, self.b = 0, builtins
        self.g, self.f, self.ids = {}, {}, set()                       # globals, functions (name -> (is function, [(param, is var)]))
        self.out = []

    def err(self, m):
        raise PascalError('line %d near %r: %s' % (self.t[self.i][2], self.t[self.i][1], m))

    def pk(self, *w):
        k, v, _ = self.t[self.i]
        return k in ('id', 'op') and v.lower() in w

    def eat(self, *w):
        if not self.pk(*w):
            self.err('expected %s' % '/'.join(w))
        self.i += 1
        return self.t[self.i - 1][1]

    def ident(self):
        k, v, _ = self.t[self.i]
        if k != 'id' or v.lower() in KW:
            self.err('a name expected')
        self.i += 1
        return v.lower()

    def names(self):
        n = [self.ident()]
        while self.pk(','):
            self.i += 1
            n.append(self.ident())
        return n

    def vars(self):
        out = []
        while self.t[self.i][0] == 'id' and self.t[self.i][1].lower() not in KW:
            n = self.names()
            self.eat(':')
            self.type()
            self.eat(';')
            for x in n:
                if x in out:
                    self.err('%s declared twice' % x)
                out.append(x)
        return out

    def type(self):
        t = self.ident()
        if t not in TYPES:
            self.err('unknown type ' + t)
        return t

    def unit(self):
        while not self.t[self.i][0] == 'eof':
            if self.pk('var'):
                self.i += 1
                for n in self.vars():
                    if n in self.g or n in self.f:
                        self.err('%s declared twice' % n)
                    self.g[n] = 1
            elif self.pk('procedure', 'function'):
                self.routine()
            else:
                self.err('declaration expected')
        return '\n'.join(['%s = None' % ('g_' + n) for n in self.g] + self.out)

    def routine(self):
        isf = self.eat('procedure', 'function').lower() == 'function'
        n = self.ident()
        if n in self.f or n in self.g:
            self.err('%s declared twice' % n)
        ps = []
        if self.pk('('):
            self.i += 1
            while True:
                v = self.pk('var')
                if v:
                    self.i += 1
                ns = self.names()
                self.eat(':')
                self.type()
                ps += [(x, v) for x in ns]
                if self.pk(';'):
                    self.i += 1
                    continue
                self.eat(')')
                break
        if isf:
            self.eat(':')
            self.type()
        self.eat(';')
        self.f[n] = (isf, ps)
        lo = []
        if self.pk('var'):
            self.i += 1
            lo = self.vars()
        cl = [x for x in lo + [p[0] for p in ps] if x in self.f]
        if cl:
            self.err('local name hides routine ' + str(cl))
        self.loc, self.cur, self.isf = set(lo) | {p[0] for p in ps} | ({'result'} if isf else set()), n, isf
        self.ret = 'return (%s,)' % ', '.join((['l_result'] if isf else ['None']) + ['l_' + p for p, v in ps if v])
        head = ['def f_%s(%s):' % (n, ', '.join('l_' + p for p, _ in ps)), '    global _dummy' + ''.join(', g_' + g for g in self.g if g not in self.loc)]
        head += ['    l_%s = _U' % x for x in lo] + (['    l_result = _U'] if isf else [])
        self.eat('begin')
        body = self.block('end')
        self.eat(';')
        self.out += head + ['    ' + x for x in body] + ['    ' + self.ret, '']

    def block(self, *stop):
        out = []
        while True:
            if self.pk(*stop):
                self.i += 1
                return out or ['pass']
            if self.pk(';'):
                self.i += 1
                continue
            out += self.stmt()
            if not self.pk(';', *stop):
                self.err("';' expected")

    def stmt(self):
        ind = lambda b: ['    ' + x for x in (b or ['pass'])]  # noqa: E731
        if self.pk('begin'):
            self.i += 1
            return self.block('end')
        if self.pk('if'):
            self.i += 1
            c = self.expr()
            self.eat('then')
            a = [] if self.pk('else', ';', 'end') else self.stmt()
            out = ['if _b(%s):' % c] + ind(a)
            if self.pk('else'):
                self.i += 1
                out += ['else:'] + ind(self.stmt())
            return out
        if self.pk('while'):
            self.i += 1
            c = self.expr()
            self.eat('do')
            return ['while _b(%s):' % c] + ind(self.stmt())
        if self.pk('for'):
            self.i += 1
            v = self.var(self.ident())
            self.eat(':=')
            a = self.expr()
            self.eat('to')
            b = self.expr()
            self.eat('do')
            return ['for %s in range(%s, (%s) + 1):' % (v, a, b)] + ind(self.stmt())
        if self.pk('try'):
            self.i += 1
            a = self.block('finally')
            b = self.block('end')
            return ['try:'] + ind(a) + ['finally:'] + ind(b)
        if self.pk('exit'):
            self.i += 1
            return [self.ret]
        # assignment or call
        e, kind = self.primary(True)
        if self.pk(':='):
            self.i += 1
            v = self.expr()
            if kind == 'var':
                return ['%s = %s' % (e, v)]
            if kind == 'member':
                o, m = e
                return ['_set(%s, %r, %s)' % (o, m, v)]
            self.err('cannot assign')
        if kind == 'member':
            return ['_get(%s, %r)' % e]
        if kind == 'var':
            self.err('a variable is no statement')
        return [e]

    def var(self, n):
        self.ids.add(n)
        if n in self.loc:
            return 'l_' + n
        if n in self.g:
            return 'g_' + n
        self.err('UNDECLARED name ' + n)

    def args(self):
        """( a, b ) -> source list and, for each, the plain variable it is (for Var parameters)"""
        out = []
        self.eat('(')
        while not self.pk(')'):
            j = self.i
            e = self.expr()
            out.append((e, e if self.i == j + 1 and re.fullmatch(r'[lg]_\w+', e) else None))
            if self.pk(','):
                self.i += 1
            elif not self.pk(')'):
                self.err("',' or ')' expected")
        self.i += 1
        return out

    def call(self, n, a):
        isf, ps = self.f[n]
        if len(ps) != len(a):
            self.err('%s takes %d arguments, got %d' % (n, len(ps), len(a)))
        vs = [k for k, (_, v) in enumerate(ps) if v]
        for k in vs:
            if a[k][1] is None:
                self.err('argument %d of %s must be a variable' % (k + 1, n))
        c = 'f_%s(%s)' % (n, ', '.join(('_o(%s)' if k not in vs else '%s') % x[0] for k, x in enumerate(a)))
        if not vs:
            return '%s[0]' % c
        return '((_r_%s := %s), %s, _r_%s[0])[-1]' % (n, c, ', '.join('(%s := _r_%s[%d])' % (a[k][1], n, j + 1) for j, k in enumerate(vs)), n)

    def primary(self, stmt=False):
        n = self.ident()
        if n in self.loc or n in self.g:
            e, kind = self.var(n), 'var'
        elif n in self.f:
            self.ids.add(n)
            e, kind = self.call(n, self.args() if self.pk('(') else []), 'call'
        elif n in self.b:
            self.ids.add(n)
            a = self.args() if self.pk('(') else None
            e, kind = ('b_%s' % n if a is None else 'b_%s(%s)' % (n, ', '.join(x[0] for x in a))), 'call'
        else:
            self.err('UNDECLARED name ' + n)
        while self.pk('.', '['):
            if kind == 'member':
                e = '_get(%s, %r)' % e
            if self.pk('['):
                self.err('index on a value')
            self.i += 1
            m = self.t[self.i][1].lower()
            self.i += 1
            self.ids.add('.' + m)
            if self.pk('('):
                e, kind = '_call(%s, %r, %s)' % (e, m, ', '.join(x[0] for x in self.args())), 'call'
            elif self.pk('['):
                self.i += 1
                x = self.expr()
                self.eat(']')
                e, kind = '_call(%s, %r, %s)' % (e, m, x), 'call'
            else:
                e, kind = (e, m), 'member'
        if stmt:
            return e, kind
        return '_get(%s, %r)' % e if kind == 'member' else e

    def factor(self):
        k, v, _ = self.t[self.i]
        if k == 'num':
            self.i += 1
            return v
        if k == 'str':
            self.i += 1
            out = ''
            for p in re.findall(r"'(?:[^']|'')*'|#\d+", v):
                out += chr(int(p[1:])) if p[0] == '#' else p[1:-1]     # '' inside stays two quotes below
            return repr(re.sub("''", "'", out))
        if self.pk('('):
            self.i += 1
            e = self.expr()
            self.eat(')')
            return '(%s)' % e
        if self.pk('not'):
            self.i += 1
            return '(not _b(%s))' % self.factor()
        if self.pk('-'):
            self.i += 1
            return '(-%s)' % self.factor()
        if self.pk('true', 'false', 'nil'):
            return {'true': 'True', 'false': 'False', 'nil': 'None'}[self.eat('true', 'false', 'nil').lower()]
        return self.primary()

    def term(self):
        e = self.factor()
        while self.pk('*', '/', 'and', 'div', 'mod'):
            o = self.eat('*', '/', 'and', 'div', 'mod').lower()
            r = self.factor()
            e = '_and(%s, %s)' % (e, r) if o == 'and' else '(%s %s %s)' % (e, {'*': '*', '/': '/', 'div': '//', 'mod': '%'}[o], r)
        return e

    def simple(self):
        e = self.term()
        while self.pk('+', '-', 'or'):
            o = self.eat('+', '-', 'or').lower()
            r = self.term()
            e = '_or(%s, %s)' % (e, r) if o == 'or' else ('_add(%s, %s)' % (e, r) if o == '+' else '(%s - %s)' % (e, r))
        return e

    def expr(self):
        e = self.simple()
        if self.pk('=', '<>', '<', '>', '<=', '>='):
            o = self.eat('=', '<>', '<', '>', '<=', '>=')
            e = '_cmp(%s, %r, %s)' % (e, o, self.simple())
        return e


# --------------------------------------------------------------------------------------------------- runtime
class _Undef:
    def __repr__(self):
        return '<uninitialised>'


_U = _Undef()


def _o(v):
    if v is _U:
        raise Halt('uninitialised variable used')
    return v


def _b(v):
    if not isinstance(_o(v), bool):
        raise Halt('condition is %r' % (v,))
    return v


def _and(a, b):
    return _b(a) and _b(b)


def _or(a, b):
    return _b(a) or _b(b)


def _add(a, b):
    _o(a), _o(b)
    if isinstance(a, str) != isinstance(b, str):
        raise Halt('string + number: %r + %r' % (a, b))
    return a + b


def _cmp(a, o, b):
    _o(a), _o(b)
    if o in ('=', '<>'):
        if (isinstance(a, str) != isinstance(b, str)) and a is not None and b is not None:
            raise Halt('compare %r with %r' % (a, b))
        e = (a is b) if isinstance(a, Obj) or isinstance(b, Obj) else a == b
        return e if o == '=' else not e
    return {'<': a < b, '>': a > b, '<=': a <= b, '>=': a >= b}[o]


class Obj:
    """members are lower-case; methods start with m_; w = writable"""
    w = ()

    def get(self, n):
        if hasattr(self, 'm_' + n):
            return getattr(self, 'm_' + n)()
        if n.startswith('_') or not hasattr(self, n):
            raise Halt('%s has no member %s' % (type(self).__name__, n))
        return getattr(self, n)


def _get(o, n):
    _o(o)
    if o is None:
        raise Halt('Nil.%s' % n)
    return o.get(n)


def _call(o, n, *a):
    _o(o)
    if o is None:
        raise Halt('Nil.%s(...)' % n)
    if not hasattr(o, 'm_' + n):
        raise Halt('%s has no method %s' % (type(o).__name__, n))
    return getattr(o, 'm_' + n)(*[_o(x) for x in a])


def _set(o, n, v):
    _o(v)
    if o is None or o is _U:
        raise Halt('Nil.%s := ' % n)
    if n not in o.w:
        raise Halt('%s.%s is not writable in the mock' % (type(o).__name__, n))
    if hasattr(o, 's_' + n):
        getattr(o, 's_' + n)(v)
    else:
        setattr(o, n, v)


class Rec(Obj):
    def __init__(self, **k):
        self.__dict__.update(k)


def rect(x0, y0, x1, y1):
    return Rec(left=x0, bottom=y0, right=x1, top=y1)


def free(o):
    """a list after Free: every further use is an error (o.v is None), a second Free too"""
    if o.v is None:
        raise Halt('a list is freed twice')
    o.v = None
    if hasattr(o, 'ix'):
        o.ix = None


class Strings(Obj):
    w = ('sorted',)

    def __init__(self):
        self.v, self.sorted, self.ix = [], False, {}

    def m_add(self, s):
        assert isinstance(s, str)
        if self.sorted and s.lower() in self.ix:
            return -1
        self.ix.setdefault(s.lower(), len(self.v))
        self.v.append(s)
        return len(self.v) - 1

    def m_insert(self, i, s):
        self.v.insert(i, s)

    def m_indexof(self, s):
        return self.ix.get(s.lower(), -1)

    def m_strings(self, i):
        return self.v[i]

    def m_count(self):
        return len(self.v)

    def m_free(self):
        free(self)

    def m_savetofile(self, p):
        self.path = p


class IList(Obj):
    def __init__(self):
        self.v = []

    def m_add(self, o):
        self.v.append(o)

    def m_items(self, i):
        return self.v[i]

    def m_count(self):
        return len(self.v)

    def m_free(self):
        free(self)


class Net(Obj):
    def __init__(self, n):
        self.name, self.members = n, set()

    def m_addpcbobject(self, o):
        if o.net is self:                                             # of an object on another net: no effect, the saved board shows it
            self.members.add(id(o))

    def m_connectivelyinvalidate(self):
        pass


NUMBER = {'track': 4, 'arc': 1, 'pad': 2, 'via': 3, 'text': 5, 'fill': 6, 'region': 11, 'body': 12, 'poly': 10, 'conn': 7}


class Prim(Obj):
    kind = None
    comp = None
    net = None
    iskeepout = False
    inpolygon = False

    def m_objectid(self):
        return self.kind

    def m_incomponent(self):
        return self.comp is not None

    def m_component(self):
        return self.comp

    def m_beginmodify(self):
        pass

    m_endmodify = m_graphicallyinvalidate = m_beginmodify


class Track(Prim):
    kind, w = 'track', ('x1', 'y1', 'x2', 'y2', 'layer', 'width', 'net')

    def m_boundingrectangle(self):
        h = (self.width + 1) // 2
        return rect(min(self.x1, self.x2) - h, min(self.y1, self.y2) - h, max(self.x1, self.x2) + h, max(self.y1, self.y2) + h)


class Via(Prim):
    kind, w = 'via', ('x', 'y', 'size', 'holesize', 'lowlayer', 'highlayer', 'net')


class Arc(Prim):
    kind = 'arc'

    def m_boundingrectangle(self):
        h = self.radius + (self.linewidth + 1) // 2
        return rect(self.xcenter - h, self.ycenter - h, self.xcenter + h, self.ycenter + h)


class Pad(Prim):
    kind, w = 'pad', ('net',)

    def s_net(self, n):
        """a pad moved to another net leaves the old one; it is kept by the save only after Net.AddPCBObject"""
        if self.net is not None:
            self.net.members.discard(id(self))
        self.net = n

    def m_boundingrectangle(self):
        w, h = (self.ysize, self.xsize) if self.rotation % 180 else (self.xsize, self.ysize)
        return rect(self.x - w // 2, self.y - h // 2, self.x + w // 2, self.y + h // 2)


class Text(Prim):
    kind, w = 'text', ('text', 'xlocation', 'ylocation')

    def m_boundingrectangle(self):
        return self.box(self)


class Fill(Prim):
    kind, w = 'fill', ('x1location', 'y1location', 'x2location', 'y2location', 'rotation', 'layer', 'iskeepout')

    def m_boundingrectangle(self):
        return rect(min(self.x1location, self.x2location), min(self.y1location, self.y2location), max(self.x1location, self.x2location), max(self.y1location, self.y2location))


class Region(Prim):
    kind = 'region'

    def m_boundingrectangle(self):
        return rect(min(p[0] for p in self.pts), min(p[1] for p in self.pts), max(p[0] for p in self.pts), max(p[1] for p in self.pts))


class Conn(Prim):
    kind = 'conn'
    layer = 56


class Poly(Prim):
    kind = 'poly'

    def m_segments(self, i):
        return Rec(vx=self.pts[i][0], vy=self.pts[i][1])

    def m_pointcount(self):
        return len(self.pts)

    def m_boundingrectangle(self):
        return rect(min(p[0] for p in self.pts), min(p[1] for p in self.pts), max(p[0] for p in self.pts), max(p[1] for p in self.pts))


class Body(Prim):
    kind = 'body'

    def m_boundingrectangle(self):
        return rect(*self.box)


class Iter(Obj):
    def __init__(self, objs):
        self.objs, self.kinds, self.layers = objs, None, None

    def m_addfilter_objectset(self, s):
        self.kinds = s

    def m_addfilter_layerset(self, s):
        self.layers = s

    def m_addfilter_method(self, s):
        pass

    def m_firstpcbobject(self):
        if self.kinds is None:
            raise Halt('iterator without an object filter')
        self.l = [o for o in self.objs if o.kind in self.kinds and (self.layers in (None, 'all') or o.layer in self.layers)]
        self.k = -1
        return self.m_nextpcbobject()

    def m_nextpcbobject(self):
        self.k += 1
        return self.l[self.k] if self.k < len(self.l) else None


class Comp(Prim):
    kind, w = 'comp', ('rotation', 'x', 'y', 'layer', 'nameon', 'commenton')

    def __init__(self):
        self.prims = []

    def m_groupiterator_create(self):
        return Iter(self.prims)

    def m_groupiterator_destroy(self, i):
        pass

    def each(self, f):
        """apply f to every point of the part"""
        for p in self.prims:
            if p.kind == 'body':
                q = [f(a, b) for a in (p.box[0], p.box[2]) for b in (p.box[1], p.box[3])]
                p.box = (min(a[0] for a in q), min(a[1] for a in q), max(a[0] for a in q), max(a[1] for a in q))
            elif p.kind == 'arc':
                p.xcenter, p.ycenter = f(p.xcenter, p.ycenter)
            elif p.kind == 'track':
                (p.x1, p.y1), (p.x2, p.y2) = f(p.x1, p.y1), f(p.x2, p.y2)
            elif p.kind == 'fill':
                (p.x1location, p.y1location), (p.x2location, p.y2location) = f(p.x1location, p.y1location), f(p.x2location, p.y2location)
            elif p.kind == 'region':
                p.pts = [f(a, b) for a, b in p.pts]
            elif p.kind == 'text':
                p.xlocation, p.ylocation = f(p.xlocation, p.ylocation)
            else:
                p.x, p.y = f(p.x, p.y)

    def s_x(self, v):
        d = v - self.x
        self.each(lambda a, b: (a + d, b))
        self.x = v

    def s_y(self, v):
        d = v - self.y
        self.each(lambda a, b: (a, b + d))
        self.y = v

    def s_rotation(self, v):
        k = (v - self.rotation) % 360
        if k % 90:
            raise Halt('rotation step %r' % k)
        for _ in range(int(k // 90)):
            self.each(lambda a, b: (self.x - (b - self.y), self.y + (a - self.x)))
        for p in self.prims:
            if p.kind == 'pad':
                p.rotation = (p.rotation + v - self.rotation) % 360
        self.rotation = v % 360


class Board(Obj):
    def __init__(self, path):
        self.filename, self.objs, self.comps, self.nets, self.conns = path, [], {}, {}, []
        self.xorigin = self.yorigin = 0

    def m_boarditerator_create(self):
        return Iter(self.objs + self.conns + [n for n in self.nets.values()] + list(self.comps.values()) + [p for c in self.comps.values() for p in c.prims])

    def m_boarditerator_destroy(self, i):
        pass

    def m_getpcbcomponentbyrefdes(self, r):
        return self.comps.get(r)

    def m_removepcbobject(self, o):
        if o.kind == 'conn':
            self.conns = [q for q in self.conns if q is not o]
            return
        n = len(self.objs)
        self.objs = [q for q in self.objs if q is not o]
        if len(self.objs) != n - 1:
            raise Halt('RemovePCBObject: not a free board object')

    def m_addpcbobject(self, o):
        if any(q is o for q in self.objs[-1:]):
            raise Halt('AddPCBObject twice')
        need = {'track': 'x1 y1 x2 y2 layer width', 'via': 'x y size holesize lowlayer highlayer', 'fill': 'x1location y1location x2location y2location rotation layer'}[o.kind]
        miss = [k for k in need.split() if not hasattr(o, k)]
        if miss:
            raise Halt('AddPCBObject: %s without %s' % (o.kind, miss))
        o.fresh = True
        self.objs.append(o)

    def m_viewmanager_fullupdate(self):
        pass

    def m_connectivelyvalidatenets(self):
        self.conns = list(self.conns) + [c for c in self.opens() if c is not None]

    def opens(self):
        """what Altium's analysis would find open; a test sets it"""
        return []


Net.kind = 'net'
Net.layer = 0


class Server(Obj):
    def __init__(self, world):
        self.world, self.depth = world, 0

    def m_preprocess(self):
        self.depth += 1

    def m_postprocess(self):
        self.depth -= 1

    def m_getcurrentpcbboard(self):
        return self.world.board

    def m_pcbobjectfactory(self, kind, a, b):
        o = {'track': Track, 'via': Via, 'fill': Fill}[next(iter(kind)) if isinstance(kind, set) else kind]()
        o.net = None
        if o.kind == 'via':
            o.layer = 74
        return o


class World:
    """one Altium session: the current board, the focused path, the dialogs shown"""

    def __init__(self, board, focus=None):
        self.board, self.focus, self.msgs = board, focus or board.filename, []

    def builtins(self):
        E = {'etoplayer': 1, 'emidlayer1': 2, 'emidlayer2': 3, 'emidlayer3': 4, 'emidlayer4': 5, 'ebottomlayer': 32, 'etopoverlay': 33,
             'ebottomoverlay': 34, 'emechanical1': 57, 'etrackobject': 'track', 'eviaobject': 'via', 'earcobject': 'arc', 'epadobject': 'pad',
             'etextobject': 'text', 'enetobject': 'net', 'epolyobject': 'poly', 'ecomponentbodyobject': 'body', 'econnectionobject': 'conn',
             'ecomponentobject': 'comp', 'efillobject': 'fill', 'eregionobject': 'region', 'emultilayer': 74, 'emechanical13': 69, 'alllayers': 'all', 'eprocessall': 1, 'enodimension': 0, 'ecreate_default': 0}

        def fmt(p, v):
            d = p.split('.')[1]
            s = '%.*f' % (len(d), v)
            if '#' in d:
                s = s.rstrip('0').rstrip('.')
            return '0' if s in ('-0',) else s

        def mk(cls):
            class F(Obj):
                def m_create(self):
                    return cls()
            return F()
        W = self
        doc = Rec(dm_fullpath=W.focus)
        E.update(mkset=lambda *a: set(a), inttostr=lambda v: str(int_(v)), floattostr=lambda v: '%.15g' % v, formatfloat=fmt, abs=abs, round=round,
                 chr=chr, uppercase=str.upper, length=len, copy=lambda s, i, n: s[max(i - 1, 0):max(i - 1, 0) + n],
                 coordtomms=lambda v: v / 10000 * 0.0254, mmstocoord=lambda v: int(round(v / 0.0254 * 10000)), layer2string=str,
                 showmessage=lambda s: W.msgs.append(s), tstringlist=mk(Strings), tinterfacelist=mk(IList), getworkspace=Rec(dm_focuseddocument=doc),
                 pcbserver=Server(W))
        return E

    def run(self, src, proc):
        """run procedure proc of the script text; returns the dialogs it showed"""
        b = self.builtins()
        p = Parser(src, set(b))
        code = p.unit()
        if proc.lower() not in p.f:
            raise PascalError('no procedure ' + proc)
        ns = dict(_U=_U, _o=_o, _b=_b, _and=_and, _or=_or, _add=_add, _cmp=_cmp, _get=_get, _call=_call, _set=_set, _dummy=None)
        ns.update({'b_' + k: v for k, v in b.items()})
        self.code, self.ids = code, p.ids
        exec(compile(code, proc, 'exec'), ns)
        n = len(self.msgs)
        ns['f_' + proc.lower()]()
        assert b['pcbserver'].depth == 0, 'PreProcess / PostProcess not balanced'
        return self.msgs[n:]


def int_(v):
    if isinstance(v, str) and v in NUMBER:                            # ObjectId
        return NUMBER[v]
    if not isinstance(_o(v), int) or isinstance(v, bool):
        raise Halt('IntToStr(%r)' % (v,))
    return v


# --------------------------------------------------------------------------------------------------- the board from a PcbDoc
def title_box(t):
    """Altium's box of the two title texts as read back on this board in Rev 4 / 5; '9' taken as wide as '7' and '8'"""
    tab = {'REV 2.': (42.352, 14.975, 49.150, 16.275), 'ZULU A7': (40.120, 3.590, 49.144, 5.250)}
    k = t.text if t.text in tab else t.text[:-1]
    if k not in tab:
        raise Halt('no box known for the text %r' % t.text)
    return rect(*[int(round(v / 0.0254 * 10000)) for v in tab[k]])


def make_board(doc, path, mil):
    """doc = pcbdoc_r6.Doc; mil = pcbdoc_r6.mil; path = what Altium calls the file"""
    B = Board(path)
    B.nets = {n: Net(n) for n in doc.nets}

    def net(o, n):
        o.net = B.nets[n] if n else None
        if n:
            o.net.members.add(id(o))
    for r in doc.refs:
        c, o = doc.comp[r], Comp()
        o.name, o.pattern, o.layer = Rec(text=r), c['PATTERN'], {'TOP': 1, 'BOTTOM': 32}[c['LAYER']]
        o.x, o.y, o.rotation = mil(c['X']), mil(c['Y']), float(c['ROTATION']) % 360
        o.nameon, o.commenton = c['NAMEON'] == 'TRUE', c['COMMENTON'] == 'TRUE'
        B.comps[r] = o
    MAKE = {'track': Track, 'via': Via, 'arc': Arc, 'pad': Pad, 'text': Text, 'fill': Fill, 'region': Region, 'body': Body}
    for kind, cls in MAKE.items():
        for p in doc.o[{'region': 'sregion'}.get(kind, kind)]:
            o = cls()
            o.layer, o.inpolygon, o.src = p.layer, p.poly is not None, p
            if kind in ('track', 'via', 'arc', 'pad', 'fill', 'region'):
                net(o, p.net)
            o.iskeepout = kind not in ('body', 'region', 'pad') and p.style[0][2] == 2
            if kind == 'track':
                (o.x1, o.y1), (o.x2, o.y2), o.width = p.pts[0], p.pts[1], p.nums[0]
            elif kind == 'via':
                (o.x, o.y), (o.size, o.holesize, o.lowlayer, o.highlayer) = p.pts[0], p.nums
            elif kind == 'arc':
                (o.xcenter, o.ycenter), o.radius, o.linewidth = p.pts[0], p.nums[0], p.nums[1]
            elif kind == 'pad':
                b = p.raw[4]
                (o.x, o.y), o.name, o.rotation = p.pts[0], p.name, p.nums[0]
                o.xsize, o.ysize = (int.from_bytes(b[k:k + 4], 'little') for k in (21, 25))
            elif kind == 'text':
                (o.xlocation, o.ylocation), o.text = p.pts[0], p.name
                o.size, o.width, o.rotation, o.mirrorflag, o.usettfonts, o.box = p.nums[0], p.nums[1], p.nums[2], bool(p.nums[3]), False, title_box
            elif kind == 'fill':
                (o.x1location, o.y1location), (o.x2location, o.y2location), o.rotation = p.pts[0], p.pts[1], p.nums[0]
            elif kind == 'region':
                o.pts = [tuple(int(v) for v in q) for q in p.pts]
            else:
                o.box = (min(q[0] for q in p.pts), min(q[1] for q in p.pts), max(q[0] for q in p.pts), max(q[1] for q in p.pts))
            o.comp = B.comps[p.ref] if p.ref else None
            (B.objs if o.comp is None else o.comp.prims).append(o)
    B.conns = []
    return B


def add_conn(B, net):
    c = Conn()
    c.net, c.x1, c.y1, c.x2, c.y2, c.layer1, c.layer2 = B.nets[net], 0, 0, 10000, 10000, 1, 32
    B.conns.append(c)
    return c


def snapshot(B):
    """everything a script could change, as comparable text, for 'nothing was changed'"""
    nm = lambda n: n.name if n is not None else ''  # noqa: E731
    out = []
    for o in B.objs + [p for c in B.comps.values() for p in c.prims]:
        out.append('|'.join('%s=%s' % (k, nm(v) if k == 'net' else v.name.text if k == 'comp' and v is not None else v) for k, v in sorted(o.__dict__.items()) if k not in ('src', 'box') or o.kind == 'body' and k == 'box'))
    out += ['%s %s' % (r, (c.x, c.y, c.rotation, c.layer, c.nameon, c.commenton)) for r, c in B.comps.items()]
    return sorted(out) + sorted('%s %d' % (n, len(x.members)) for n, x in B.nets.items()) + ['%d conns' % len(B.conns)]
