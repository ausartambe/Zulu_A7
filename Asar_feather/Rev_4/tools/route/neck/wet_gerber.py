"""Gerber wetting measure of the 2026-12-25 release review (cold read, wet.py); its tokenising fixed the same day (see parse()):
parse() / bbox() / render() rasterise a Gerber at 2.5 um; used by neck_wet.py."""
import re, sys, math, csv
import numpy as np
TOKEN = re.compile(r'%([^%]*)%|([^*%]+)\*')    # an extended (%...%) block, or one '*'-terminated word command


def macro_prims(body):
    """Primitives of an aperture macro with literal values only (Altium writes one macro per aperture, e.g.
    ROUNDEDRECTD21): ('c', exposure, diameter, cx, cy), ('r', exposure, w, h, cx, cy, rot), ('o', exposure, [pts], rot)."""
    out = []
    for c in body:
        v = c.split(',')
        if v[0] == '0':
            continue                                   # macro comment
        try:
            f = [float(t) for t in v]
        except ValueError:
            raise ValueError('aperture macro with variables or expressions: %r' % c)
        if f[0] == 1:
            if len(f) > 5 and f[5] != 0 and (f[3], f[4]) != (0, 0):
                raise ValueError('rotated off-centre macro circle is not supported: %r' % c)
            out.append(('c', int(f[1]), f[2], f[3], f[4]))
        elif f[0] == 21:
            out.append(('r', int(f[1]), f[2], f[3], f[4], f[5], f[6]))
        elif f[0] == 4:
            n = int(f[2])
            out.append(('o', int(f[1]), [(f[3 + 2 * i], f[4 + 2 * i]) for i in range(n + 1)], f[5 + 2 * n]))
        else:
            raise ValueError('aperture macro primitive %d is not supported: %r' % (f[0], c))
    return out


def parse(path):
    """Draws, flashes and regions of an RS-274X file with 4 decimal places (Altium mm 4:4).
    Fix of 2026-12-25 (neck check finding COP-1 / N1 / PKG-1): the first version split the whole file on '*', so a
    word command right after an extended block ('%LPD*%D10*' -> '%D10') was taken for part of that block and dropped.
    Altium selects D10 (0.20 mm) only once, right after '%LPD*%', so every 0.20 mm draw and 4 of 136 GBL regions were
    lost. Extended blocks and word commands are now read apart, and aperture macros are rendered.
    The fix check of the same day (T3): coordinates are read as mm with 4 integer and 4 decimal digits, leading zeros
    omitted, so a file must declare exactly that (%FSLAX44Y44*% and %MOMM*%); image transforms, a negative image, a
    draw with a non-round aperture and a flash inside a region stop the parse instead of being misread."""
    ap = {}; macros = {}; cur = None; x = y = 0.0; pol = 1; prims = []; region = None; fs = mo = None
    txt = open(path).read().replace('\r', '').replace('\n', '')
    for m in TOKEN.finditer(txt):
        if m.group(1) is not None:                     # extended command block
            cmds = [c.strip() for c in m.group(1).split('*') if c.strip()]
            if not cmds:
                continue
            head = cmds[0]
            if head.startswith('AM'):
                macros[head[2:]] = cmds[1:]
            elif head.startswith('ADD'):
                a = re.match(r'ADD(\d+)([A-Za-z_.$][\w.$]*)(?:,(.*))?$', head)
                if not a:
                    raise ValueError('aperture definition not understood: %r' % head)
                name, par = a.group(2), a.group(3)
                if name in ('C', 'R', 'O', 'P'):
                    ap[int(a.group(1))] = (name, [float(v) for v in par.split('X')] if par else [])
                elif name in macros:
                    if par:
                        raise ValueError('aperture macro with parameters: %r' % head)
                    ap[int(a.group(1))] = ('M', macro_prims(macros[name]))
                else:
                    raise ValueError('aperture %r uses an undefined macro' % head)
            elif head == 'LPD':
                pol = 1
            elif head == 'LPC':
                pol = 0
            elif head.startswith('FS'):
                fs = head
            elif head.startswith('MO'):
                mo = head
            elif head == 'IPPOS':
                pass
            elif head[:2] in ('SR', 'AB', 'LM', 'LR', 'LS', 'IP', 'OF', 'SF', 'MI', 'IR', 'AS', 'KO'):
                raise ValueError('Gerber feature not supported by this reader: %r' % head)
            continue                                   # TF, TA, TO, TD and other attributes
        s = m.group(2).strip()
        if not s or s.startswith('G04') or s in ('G75', 'G74', 'G71', 'G70', 'G90', 'M02', 'M00'):
            continue
        if s == 'G36':
            region = []; continue
        if s == 'G37':
            if region and len(region) > 2:
                prims.append(('region', pol, list(region)))
            region = None; continue
        d = re.match(r'^(?:G54)?D(\d+)$', s)
        if d and int(d.group(1)) >= 10:
            cur = int(d.group(1)); continue
        c = re.match(r'^(G0?1)?(?:X(-?\d+))?(?:Y(-?\d+))?(?:D0?([123]))?$', s)
        if not (c and (c.group(1) or c.group(2) or c.group(3) or c.group(4))):
            raise ValueError('Gerber command not understood: %r' % s)
        if not (c.group(2) or c.group(3) or c.group(4)):
            continue                                   # a bare G01
        if fs != 'FSLAX44Y44' or mo != 'MOMM':
            raise ValueError('coordinate format %r / units %r: this reader needs FSLAX44Y44 and MOMM' % (fs, mo))
        nx = int(c.group(2)) / 1e4 if c.group(2) else x
        ny = int(c.group(3)) / 1e4 if c.group(3) else y
        op = c.group(4) or '1'
        if region is not None:
            if op == '3':
                raise ValueError('flash inside a region: %r' % s)
            if op == '2':
                if len(region) > 2:
                    prims.append(('region', pol, list(region)))
                region = [(nx, ny)]
            else:
                region.append((nx, ny))
        else:
            if cur is None:
                if op != '2':
                    raise ValueError('draw or flash before any aperture is selected: %r' % s)
            elif op == '1':
                if ap[cur][0] != 'C':
                    raise ValueError('draw with a non-round aperture D%d %r' % (cur, ap[cur]))
                prims.append(('draw', pol, ap[cur], x, y, nx, ny))
            elif op == '3':
                prims.append(('flash', pol, ap[cur], nx, ny))
        x, y = nx, ny
    return prims


def ap_radius(a):
    sh, par = a
    if sh == 'M':
        r = 0.0
        for q in par:
            if q[0] == 'c':
                r = max(r, math.hypot(q[3], q[4]) + q[2] / 2)
            elif q[0] == 'r':
                r = max(r, math.hypot(abs(q[4]) + q[2] / 2, abs(q[5]) + q[3] / 2))
            else:
                r = max([r] + [math.hypot(px, py) for px, py in q[2]])
        return r
    if sh == 'C':
        return par[0] / 2
    return math.hypot(par[0], par[1] if len(par) > 1 else par[0]) / 2


def bbox(p):
    if p[0] == 'region':
        xs = [q[0] for q in p[2]]; ys = [q[1] for q in p[2]]; return min(xs), min(ys), max(xs), max(ys)
    r = ap_radius(p[2])
    if p[0] == 'flash': return p[3] - r, p[4] - r, p[3] + r, p[4] + r
    return min(p[3], p[5]) - r, min(p[4], p[6]) - r, max(p[3], p[5]) + r, max(p[4], p[6]) + r
def poly_mask(pts, X, Y):
    inside = np.zeros(X.shape, bool)
    for (ax, ay), (bx, by) in zip(pts, pts[1:] + pts[:1]):
        cond = (ay > Y) != (by > Y)
        with np.errstate(divide='ignore', invalid='ignore'):
            xi = (bx - ax) * (Y - ay) / (by - ay) + ax
        inside ^= cond & (X < xi)
    return inside


def rot90(px, py, rot):
    k = round(rot / 90.0)
    if abs(rot - 90 * k) > 1e-6:
        raise ValueError('aperture macro rotation %r is not a multiple of 90 degrees' % rot)
    for _ in range(k % 4):
        px, py = -py, px
    return px, py


def flash_mask(a, cx, cy, X, Y):
    sh, par = a
    if sh == 'C':
        return (X - cx) ** 2 + (Y - cy) ** 2 <= (par[0] / 2) ** 2
    if sh == 'R':
        w, h = (par[0], par[1]) if len(par) >= 2 else (par[0], par[0])
        return (abs(X - cx) <= w / 2) & (abs(Y - cy) <= h / 2)
    if sh == 'O':                                      # obround: a stadium, round on its short sides
        w, h = (par[0], par[1]) if len(par) >= 2 else (par[0], par[0])
        r = min(w, h) / 2
        hx, hy = (w / 2 - r, 0.0) if w >= h else (0.0, h / 2 - r)
        dx = np.clip(X - cx, -hx, hx) - (X - cx); dy = np.clip(Y - cy, -hy, hy) - (Y - cy)
        return dx * dx + dy * dy <= r * r
    if sh == 'M':
        m = np.zeros(X.shape, bool)
        for q in par:
            if q[0] == 'c':
                ox, oy = q[3], q[4]
                k = (X - cx - ox) ** 2 + (Y - cy - oy) ** 2 <= (q[2] / 2) ** 2
            elif q[0] == 'r':
                w, h = q[2], q[3]
                ox, oy = rot90(q[4], q[5], q[6])
                if round(q[6] / 90.0) % 2:
                    w, h = h, w
                k = (abs(X - cx - ox) <= w / 2) & (abs(Y - cy - oy) <= h / 2)
            else:
                k = poly_mask([(cx + px, cy + py) for px, py in (rot90(u, v, q[3]) for u, v in q[2])], X, Y)
            m = (m | k) if q[1] else (m & ~k)
        return m
    raise ValueError('flash with aperture %r is not supported' % sh)


def render(prims, x0, y0, x1, y1, res=0.0025):
    nx = int(round((x1 - x0) / res)); ny = int(round((y1 - y0) / res))
    X, Y = np.meshgrid(x0 + (np.arange(nx) + 0.5) * res, y0 + (np.arange(ny) + 0.5) * res)
    img = np.zeros((ny, nx), bool)
    for p in prims:
        b = p[-1]
        if b[2] < x0 or b[0] > x1 or b[3] < y0 or b[1] > y1: continue
        if p[0] == 'region':
            pts = p[2]; inside = np.zeros_like(img)
            for (ax, ay), (bx, by) in zip(pts, pts[1:] + pts[:1]):
                cond = (ay > Y) != (by > Y)
                with np.errstate(divide='ignore', invalid='ignore'):
                    xi = (bx - ax) * (Y - ay) / (by - ay) + ax
                inside ^= cond & (X < xi)
            m = inside
        elif p[0] == 'flash':
            m = flash_mask(p[2], p[3], p[4], X, Y)
        else:
            (sh, par), ax, ay, bx, by = p[2], p[3], p[4], p[5], p[6]
            r = par[0] / 2
            dx, dy = bx - ax, by - ay; L = dx * dx + dy * dy
            t = np.clip(((X - ax) * dx + (Y - ay) * dy) / L, 0, 1) if L > 0 else 0
            m = (X - ax - t * dx) ** 2 + (Y - ay - t * dy) ** 2 <= r * r
        img = (img | m) if p[1] else (img & ~m)
    return img
