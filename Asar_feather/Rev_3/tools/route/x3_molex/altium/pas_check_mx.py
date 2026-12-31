"""Static check of the six generated MX1 DelphiScripts of one plan (read-only).

    python -B pas_check_mx.py PLANDIR OUTDIR              exit 0 = PASS
    python -B pas_check_mx.py PLANDIR OUTDIR --control    seeds one defect at a time in memory; the checker must FAIL on
                                                          every one: exit 1 = all caught (expected), 2 = one slipped through

1. Names. API = every identifier the PROVEN scripts use without declaring it (they ran in this Altium). In each generated
   routine every bare identifier must be a local, parameter, global, earlier routine, keyword or an API name, judged per
   routine; every member name (after a '.') must be a member name of a proven script. An undeclared name halts
   DelphiScript before any Try/Except runs. Routines must be defined before use and called with the right argument count.
2. Signatures. A Var parameter may only be a type the proven scripts pass by Var, never an interface; function results are
   types they return or an IPCB_ interface. No duplicate / shadowing / reserved names; Begin-Try-Case = End.
3. Hygiene. LF, printable ASCII, no backslash, no drive or home path, no other revision in the code, the Chr(92) guard on the
   focused document and on the board or library file name, string literals up to 250 characters, matching .PrjScr, file
   names used nowhere else in the project, Try/Finally around Pre/PostProcess, SAVE and DO NOT SAVE reports, no
   SendMessageToRobots, CurrentComponent after the last AddPCBObject in the library script.
4. Content against design.json, plan.json, the harness models and the frozen board, parsed back from the script text:
   pads FROM / TO, moves, body boxes, silk, copper keys (run against model_base.json the way the script would), totals,
   keep-out fills.
"""
import collections
import json
import math
import os
import re
import struct
import sys

import common_mx as C
import pattern as P
import silk_mx as S

sys.path.insert(0, os.path.join(C.ROUTE, 'mount_fix'))
import pas_check as PC  # noqa: E402

ROOT = os.path.normpath(os.path.join(C.REV, '..', '..'))
R2 = os.path.join(ROOT, 'Asar_feather', 'Rev_2', 'tools')
CORPUS = [os.path.join(R2, f) for f in PC.CORPUS + [
    'AsarMountPlace.pas', 'FeatherCopper_MountFix.pas', 'AsarMountSilk.pas', 'AsarSeriesRBodies.pas', 'AsarX3Place_R3.pas',
    'FeatherCopper_X3Rot_R3.pas', 'AsarX3Keepout_R3.pas', 'AsarTapeoutFix.pas', 'AsarBodies3D.pas', 'AsarPin1Dots.pas',
    'AsarLibU2Pin1.pas', 'AsarX4Morph.pas']] + [
    os.path.join(ROOT, 'Zulu_A7_Fab_B', 'Rev_1_1', 'tools', f) for f in ('FabB_X3Place.pas', 'FabB_X3Body.pas', 'FabB_X3Keepout2.pas')] + [
    os.path.join(ROOT, 'Zulu_A7_Fab_B', 'Rev_1_4', 'tools', 'FabB5_Title.pas'),
    os.path.join(ROOT, 'Zulu_A7_no_pmod', 'Rev_4', 'tools', 'NoPmodX3_3M.pas')]
KW = PC.KEYWORDS | {'nil', 'result'}
BLT = {'real', 'char', 'variant', 'cardinal'}
NUM = r'(-?[\d.]+)'
ILAYER = {v: k for k, v in C.LAYER.items()}


def routine_list(code):
    """[(name, params, locals, body, header end, start)] in file order, with the globals"""
    globs, rts = PC.routines(code)
    heads = [h for h in re.finditer(r'(?im)^\s*(function|procedure)\s+([A-Za-z_]\w*)\s*(\(([^)]*)\))?', code)]
    return globs, [(r[0], r[1], r[2], r[3], h.group(0)) for r, h in zip(rts, heads)]


def bare_of(code):
    return {m.group(2).lower() for m in re.finditer(r'(\.\s*)?\b([A-Za-z_]\w*)\b', code) if not m.group(1)}


def member_of(code):
    return {m.group(2).lower() for m in re.finditer(r'(\.\s*)\b([A-Za-z_]\w*)\b', code)}


def var_params(code):
    out = []
    for h in re.finditer(r'(?im)^\s*(function|procedure)\s+([A-Za-z_]\w*)\s*\(([^)]*)\)', code):
        for grp in h.group(3).split(';'):
            m = re.match(r'(?is)\s*(var|out)\s+(.*?):\s*([A-Za-z_]\w*)\s*$', grp)
            if m:
                out.append((h.group(2), m.group(2).strip(), m.group(3).lower()))
    return out


def results(code):
    return [(h.group(1), h.group(3).lower()) for h in
            re.finditer(r'(?im)^\s*function\s+([A-Za-z_]\w*)\s*(\([^)]*\))?\s*:\s*([A-Za-z_]\w*)\s*;', code)]


_corpus = {}


def corpus():
    if not _corpus:
        api, mem, var, res = set(), set(), set(), set()
        for f in CORPUS:
            code = PC.strip(open(f, encoding='latin1').read())
            g, rts = PC.routines(code)
            decl = {x.lower() for x in g} | {r[0].lower() for r in rts}
            for _, pa, lo, _ in rts:
                decl |= {x.lower() for x in pa + lo}
            decl |= {m.lower() for m in re.findall(r'(?m)^\s*(?:Const\s+)?([A-Za-z_]\w*)\s*=\s*-?[\d.]+\s*;', code)}         # constants
            api |= bare_of(code) - decl - KW - {'_s_'}
            mem |= member_of(code)
            var |= {t for _, _, t in var_params(code)}
            res |= {t for _, t in results(code)}
        _corpus.update(api=api, mem=mem, var=var, res=res)
    return _corpus


def calls(body, names):
    """[(name, argument count)] of every call of one of `names` (lower case) in stripped code"""
    out = []
    for m in re.finditer(r'(?<![.\w])([A-Za-z_]\w*)\b', body):
        n = m.group(1).lower()
        if n not in names:
            continue
        j = m.end()
        while j < len(body) and body[j] in ' \n':
            j += 1
        if j >= len(body) or body[j] != '(':
            out.append((n, 0))
            continue
        depth, k, cnt = 0, j, 1
        while k < len(body):
            c = body[k]
            depth += c == '('
            depth -= c == ')'
            if depth == 0:
                break
            cnt += depth == 1 and c == ','
            k += 1
        out.append((n, cnt))
    return out


def literals(src):
    """string literals of the code outside comments"""
    out, i, n = [], 0, len(src)
    while i < n:
        if src[i] == '{':
            i = src.index('}', i) + 1
        elif src[i] == "'":
            j = i + 1
            while not (src[j] == "'" and src[j:j + 2] != "''"):
                j += 2 if src[j:j + 2] == "''" else 1
            out.append(src[i + 1:j])
            i = j + 1
        else:
            i += 1
    return out


def check_names(f, src, bad):
    co, code = corpus(), PC.strip(src)
    globs, rts = routine_list(code)
    gl, rn = [g.lower() for g in globs], [r[0].lower() for r in rts]
    npar = {r[0].lower(): len(r[1]) for r in rts}
    if len(set(gl)) != len(gl) or len(set(rn)) != len(rn) or set(gl) & set(rn):
        bad.append('%s: duplicate global or routine names' % f)
    unk = member_of(code) - co['mem']
    if unk:
        bad.append('%s: member names no proven script uses: %s' % (f, sorted(unk)))
    tot = 0
    for k, (name, params, locs, body, head) in enumerate(rts):
        own = [x.lower() for x in params + locs]
        tot += len(own)
        if len(set(own)) != len(own):
            bad.append('%s %s: duplicate parameter/local names' % (f, name))
        if set(own) & (set(gl) | set(rn)):
            bad.append('%s %s: shadows a global or routine: %s' % (f, name, sorted(set(own) & (set(gl) | set(rn)))))
        if set(own + [name.lower()]) & PC.RESERVED_AS_NAME:
            bad.append('%s %s: reserved word as a name: %s' % (f, name, sorted(set(own + [name.lower()]) & PC.RESERVED_AS_NAME)))
        known = set(own) | set(gl) | set(rn[:k + 1]) | KW | co['api'] | {'_s_'}
        u = bare_of(body) - known
        if u:
            bad.append('%s %s: undeclared here (or used before its definition): %s' % (f, name, sorted(u)))
        idle = [x for x in locs if x.lower() not in bare_of(body)]
        if idle:
            bad.append('%s %s: local declared but never used: %s' % (f, name, idle))
        for n, c in calls(body, set(rn)):
            if n == name.lower() and c == 0:
                continue
            if npar[n] != c:
                bad.append('%s %s: %s called with %d arguments, it takes %d' % (f, name, n, c, npar[n]))
    types = {t.lower() for t in re.findall(r':\s*([A-Za-z_]\w*)\s*[;)]', code)}
    u = types - co['api'] - KW - BLT
    if u:
        bad.append('%s: type names no proven script uses: %s' % (f, sorted(u)))
    for rt, names, t in var_params(code):
        if t not in co['var'] or t.startswith('ipcb_') or t in ('idocument', 'tinterfacelist'):
            bad.append('%s %s: Var parameter %s : %s (proven Var types %s)' % (f, rt, names, t, sorted(co['var'])))
    for rt, t in results(code):
        if t not in co['res'] and not t.startswith('ipcb_'):
            bad.append('%s %s: function result type %s is not proven' % (f, rt, t))
    tk = [t.lower() for t in re.findall(r'\b(begin|try|case|end)\b', code, flags=re.I)]
    if tk.count('end') * 2 != len(tk):
        bad.append('%s: %d Begin/Try/Case vs %d End' % (f, len(tk) - tk.count('end'), tk.count('end')))
    if code.count('(') != code.count(')'):
        bad.append('%s: parentheses do not balance' % f)
    return '%d routines, %d globals, %d params+locals' % (len(rts), len(gl), tot)


def check_hygiene(key, f, src, raw, prj, bad):
    code = PC.strip(src)
    if b'\r' in raw or any((c < 32 and c != 10) or c > 126 for c in raw):
        bad.append('%s: CR, control or non-ASCII bytes' % f)
    if C.BS in src or re.search(r'\b[A-Za-z]:/', src) or re.search(r'(?i)/users/|/home/', src):
        bad.append('%s: a backslash, drive letter or home path' % f)
    lit = literals(src)
    if any(re.search(r'Rev_[0-24-9]', s) for s in lit):
        bad.append('%s: another revision in a string' % f)
    if any(len(s) > 250 for s in lit):
        bad.append('%s: a string literal over 250 characters' % f)
    leaf = 'asar_feather.PcbLib' if key == 'lib' else 'asar_feather.PcbDoc'
    if src.count('    S := Chr(92);') != 1 or src.count(
            "    Result := S + 'Asar_feather' + S + 'Rev_3' + S + 'Asar_feather.PrjPcb' + S + '%s';" % leaf) != 1:
        bad.append('%s: TargetPath is not the one Chr(92) path of Rev_3 %s' % (f, leaf))
    second = 'If Not EndsWithTarget(Result.Board.FileName) Then' if key == 'lib' else 'If Not EndsWithTarget(Result.FileName) Then'
    if src.count('If Not EndsWithTarget(Doc.DM_FullPath) Then') != 1 or src.count(second) != 1:
        bad.append('%s: the path guard is not applied once to the focused document and once to the file name' % f)
    proc = C.PROC[key]
    _, rts = routine_list(code)
    if rts[-1][0] != proc or [r[0] for r in rts if not r[1]].count(proc) != 1:
        bad.append('%s: the entry procedure %s is not the last routine' % (f, proc))
    main = src[src.rindex('Procedure %s;' % proc):]
    first = [l.strip() for l in main[main.index('Begin'):].split('\n')[1:3]]
    want = ['Lib := LibOrNil;', 'If Lib = Nil Then Exit;'] if key == 'lib' else ["Brd := GuardBoard('%s');" % proc, 'If Brd = Nil Then Exit;']
    if first != want:
        bad.append('%s: %s does not start with the path guard' % (f, proc))
    if prj != '[Design]\nVersion=1.0\n\n[Document1]\nDocumentPath=%s\n' % f:
        bad.append('%s: the .PrjScr is missing or is not the one-file form' % f)
    if not any(s.startswith('DO NOT SAVE') for s in lit) or not any(re.match(r'SAVE\b', s) for s in lit) or not any(
            s.startswith('Refusing') for s in lit):
        bad.append('%s: SAVE / DO NOT SAVE / Refusing reports are not all there' % f)
    if 'SendMessageToRobots' in src:
        bad.append('%s: SendMessageToRobots' % f)
    a, b = code.count('PCBServer.PreProcess'), code.count('PCBServer.PostProcess')
    n = {'lib': 0, 'place': 1, 'body': 1, 'copper': 0, 'keepout': 1, 'conn': 0}[key]
    if (a, b, len(re.findall(r'(?i)\bfinally\b', code))) != (n, n, n):
        bad.append('%s: PreProcess / Finally / PostProcess counts %d / %d, expected %d' % (f, a, b, n))
    if n and not code.index('PCBServer.PreProcess') < code.index('Finally') < code.index('PCBServer.PostProcess'):
        bad.append('%s: PostProcess is not in the Finally part' % f)
    if key == 'lib':
        if main.index('Lib.RegisterComponent(Fp);') > main.index('MPad(Fp,') or main.index('Lib.CurrentComponent := Fp;') < main.rindex('MDot(Fp,') \
                or code.count('CurrentComponent') != 1:
            bad.append('%s: order is not RegisterComponent, primitives, CurrentComponent' % f)
    elif key in ('place', 'copper', 'keepout'):
        ref = main.index("'Refusing (%s): ' + IntToStr(NBad)" % proc)
        chg = [m.start() for m in re.finditer(r'PreProcess|RemovePCBObject|\n    [VT]\(N,|Place\(', main)]
        if min(chg) < ref:
            bad.append('%s: a change comes before the precondition verdict' % f)


def elsewhere(names):
    """other files of these names in the project (a second copy would be a stale Altium cache trap)"""
    hit = []
    for d, sub, files in os.walk(ROOT):
        sub[:] = [s for s in sub if s not in ('.git', 'History', '__pycache__', 'node_modules') and not s.startswith('.')]
        hit += [os.path.join(d, f) for f in files if f in names]
    return hit


def near(a, b, e=1.01e-4):
    return all(abs(x - y) <= e for x, y in zip(a, b))


def check_lib(pl, s, bad):
    pads = re.findall(r"^    MPad\(Fp, '(\w+)', %s, %s, %s, %s\);" % ((NUM,) * 4), s, re.M)
    chk = re.findall(r"^            ChkPad\(Chk, '(\w+)', %s, %s, %s, %s\);" % ((NUM,) * 4), s, re.M)
    if pads != chk:
        bad.append('lib: the ChkPad lines differ from the MPad lines')
    got = {p[0]: tuple(map(float, p[1:])) for p in pads}
    if set(got) != set(P.PADS) or len(pads) != 14:
        bad.append('lib: pad names %s' % sorted(got))
        return
    for n, (x, y, dx, dy) in got.items():                         # through the board map against pattern.board
        a, b = C.to_board(pl.org, x - dx / 2, y - dy / 2), C.to_board(pl.org, x + dx / 2, y + dy / 2)
        if not near((min(a[0], b[0]), min(a[1], b[1]), max(a[0], b[0]), max(a[1], b[1])), pl.B['pads'][n], 2e-4):
            bad.append('lib: pad %s does not land on pattern.board' % n)
    if not near((got['1'][0] * -1, got['1'][1]), (-2.38, -5.625)) or got['8'][0] > got['1'][0]:
        bad.append('lib: pin 1 is not at the +X end (the DM3D-SF frame)')
    lines = re.findall(r'^    MLine\(Fp, (\w+), %s, %s, %s, %s, %s\);' % ((NUM,) * 5), s, re.M)
    arcs = re.findall(r'^    MDot\(Fp, (\w+), %s, %s, %s, %s\);' % ((NUM,) * 4), s, re.M)
    for k, w in ((1, len(pads)), (2, len(lines)), (3, len(arcs))):
        if s.count('If CountOf(Chk, %d) <> %d Then' % (k, w)) != 1:
            bad.append('lib: the count check of kind %d is not %d' % (k, w))
    lay = collections.Counter(l[0] for l in lines)
    m3 = sorted(tuple(map(float, l[2:])) for l in lines if l[0] == 'eMechanical3')
    bx = C.fp_box(P.BODY)
    if lay['eMechanical3'] != 4 or not near((min(min(l[0], l[2]) for l in m3), min(min(l[1], l[3]) for l in m3),
                                             max(max(l[0], l[2]) for l in m3), max(max(l[1], l[3]) for l in m3)), bx):
        bad.append('lib: Mechanical 3 is not the nominal body outline')
    if set(lay) != {'eMechanical3', 'eMechanical7', 'eTopOverlay'} or sorted(a[0] for a in arcs) != ['eMechanical7', 'eTopOverlay']:
        bad.append('lib: layers %s / arcs %s' % (dict(lay), arcs))
    if 'Fp.Height := MMsToCoord(1.28);' not in s or "Fp.Name := 'MOLEX-503398-1892';" not in s or 'SD-503398-003' not in s:
        bad.append('lib: name, height or drawing number')
    dot = [a for a in arcs if a[0] == 'eTopOverlay'][0]
    w = {float(l[1]) for l in lines if l[0] == 'eTopOverlay'}
    if w != {S.SILK_W} or (float(dot[1]), float(dot[2])) != (S.DOT_R, S.DOT_W):
        bad.append('lib: silk widths')
    geo = {'dot': (float(dot[3]), float(dot[4])), 'lines': [tuple(map(float, l[2:])) for l in lines if l[0] == 'eTopOverlay']}
    sb = S.judge(pl, geo, quiet=True)
    if sb:
        bad.append('lib: silk rule broken at the planned position: %s' % sb)
    return 'pads 14, lines %s, arcs %d, silk clear' % (dict(lay), len(arcs))


def check_place(pl, s, M, bad):
    rx = r"^    PadOk\('(\w+)', '(\w+)', '([^']*)', %s, %s, (0\.00[12]), (True|False), '(FROM|TO)'\);" % ((NUM,) * 2)
    rows = re.findall(rx, s, re.M)
    base = {(p['ref'], p['pad']): p for p in pl.base['pads'] if p['ref'] != 'X2'}
    plc = {(p['ref'], p['pad']): p for p in M['pads'] if p['ref'] != 'X2'}
    refs = ['X3'] + sorted(pl.des['moves'])
    want = {(r, n, w) for (r, n) in plc if r in refs for w in ('FROM', 'TO')}
    if len(rows) != len(want) or {(r[0], r[1], r[7]) for r in rows} != want:
        bad.append('place: %d PadOk lines, %d pad positions needed' % (len(rows), len(want)))
        return
    d = (pl.org[0] - C.ECO_ORG[0], pl.org[1] - C.ECO_ORG[1])
    for ref, n, net, x, y, tol, bot, w in rows:
        q = plc[(ref, n)]
        t = (q['x'], q['y'])
        if w == 'FROM':
            t = (q['x'] - d[0], q['y'] - d[1]) if ref == 'X3' else (base[(ref, n)]['x'], base[(ref, n)]['y'])
        if not near((float(x), float(y)), t, 2.1e-4) or net != q['net'] or tol != ('0.002' if w == 'FROM' else '0.001') or \
                (bot == 'True') != ('Bottom Layer' in q['layers']):
            bad.append('place: PadOk %s %s-%s %s (%s, %s) differs from the model %s %s' % (w, ref, n, net, x, y, q['net'], t))
    ca = load_json(pl.dir, 'comps_after.json')
    after = {c['ref']: c for c in ca['comps']}
    pre = re.findall(r"^    PreComp\('(\w+)', '([^']+)', (\d+), (True|False), %s, %s, %s, (True|False)\);" % ((NUM,) * 3), s, re.M)
    for ref, pat, np, bot, rot, x, y, org in pre:
        c = pl.comps[ref]
        wr = (C.PATTERN, 14, 270.0) if ref == 'X3' else (c['pattern'], sum(1 for k in base if k[0] == ref), c['rot'] % 360)
        if (pat, int(np), float(rot)) != wr or (org == 'True') != (ref == 'X3') or (ref == 'X3' and not near((float(x), float(y)), C.ECO_ORG)):
            bad.append('place: PreComp %s' % ref)
    pls = re.findall(r"^        Place\('(\w+)', %s, '(\w+)', '(\w+)', %s, %s, %s, %s\);" % ((NUM,) * 5), s, re.M)
    if [p[0] for p in pls] != refs or sorted(p[0] for p in pre) != sorted(refs):
        bad.append('place: parts placed %s, parts pre-checked %s, design %s' % ([p[0] for p in pls], [p[0] for p in pre], refs))
    for ref, rot, a, b, x1, y1, x2, y2 in pls:
        t = plc[(ref, a)], plc[(ref, b)]
        if not near(map(float, (x1, y1, x2, y2)), (t[0]['x'], t[0]['y'], t[1]['x'], t[1]['y']), 2.1e-4) or float(rot) != float(after[ref]['rot']):
            bad.append('place: Place line of %s' % ref)
    bod = re.findall(r"^    BodyOk\('(\w+)', %s, %s, %s, %s, '(FROM|TO)'\);" % ((NUM,) * 4), s, re.M)
    real = {r: box for r, lay, box, h, pr in C.board_bodies() if r in refs}
    for ref in refs[1:]:
        g = {b[5]: tuple(map(float, b[1:5])) for b in bod if b[0] == ref}
        if set(g) != {'FROM', 'TO'} or not near(g['FROM'], real[ref]):
            bad.append('place: body FROM box of %s' % ref)
            continue
        cen = []                                  # the body keeps its offset from the pad centre, turned with the part
        for w, src in (('FROM', base), ('TO', plc)):
            ps = [src[k] for k in src if k[0] == ref]
            cen.append((sum(p['x'] for p in ps) / len(ps), sum(p['y'] for p in ps) / len(ps)))
        q = int(round((float(after[ref]['rot']) - pl.comps[ref]['rot']) / 90)) % 4
        o = ((g['FROM'][0] + g['FROM'][2]) / 2 - cen[0][0], (g['FROM'][1] + g['FROM'][3]) / 2 - cen[0][1])
        sz = (g['FROM'][2] - g['FROM'][0], g['FROM'][3] - g['FROM'][1])
        for _ in range(q):
            o, sz = (-o[1], o[0]), sz[::-1]
        w = (cen[1][0] + o[0] - sz[0] / 2, cen[1][1] + o[1] - sz[1] / 2, cen[1][0] + o[0] + sz[0] / 2, cen[1][1] + o[1] + sz[1] / 2)
        if not near(g['TO'], w, 1.1e-3):
            bad.append('place: body TO box of %s is %s, expected %s' % (ref, g['TO'], tuple(round(v, 4) for v in w)))
    npad = len(want) // 2
    for pat, n in (("If NPadOk <> %d Then Fail('before" % npad, 1), ("If NPadOk <> %d Then Fail('after" % npad, 1), ('        EP.Net := G;', 1),
                   ('        G.AddPCBObject(EP);', 1), ("        TT.Text := 'REV3';", 1), ("FreeText('REV2', 5.4500, 12.2500, na, nall)", 2),
                   ("FreeText('REV3', 5.4500, 12.2500, na, nall)", 2), ("If NBodies('X3') <> 0 Then", 1), ('    C.NameOn := False;', 1),
                   ("CompAt('X3', 'MOLEX-503398-1892', 270.0, %s, %s, 0.002)" % (C.f4(pl.org[0]), C.f4(pl.org[1])), 1),
                   ("            If P.Name = 'B' Then EP := P;", 1)):
        if s.count(pat) != n:
            bad.append('place: %r found %d times, expected %d' % (pat, s.count(pat), n))
    if len(re.findall(r'^    Hidden\(', s, re.M)) != len(refs) or 'C.Layer :=' in s:
        bad.append('place: hidden-name checks, or a side change')
    return '%d pads FROM + TO, %d parts, %d body boxes' % (npad, len(pls), len(bod))


def load_json(d, n):
    with open(os.path.join(d, n)) as f:
        return json.load(f)


def check_body(pl, s, bad):
    g = re.findall(r'^        AddBody\(Cm, %s, %s, %s, %s, %s\);' % ((NUM,) * 5), s, re.M)
    r = re.findall(r"^    BodyOk\('X3', %s, %s, %s, %s, 'after'\);" % ((NUM,) * 4), s, re.M)
    bm = load_json(pl.dir, 'body_mech_x3.json')['X3']['bodies'][0]
    if len(g) != 1 or len(r) != 1 or not near(map(float, g[0][:4]), bm) or g[0][:4] != r[0] or float(g[0][4]) != P.HEIGHT_MAX:
        bad.append('body: AddBody / BodyOk %s %s against body_mech_x3.json %s' % (g, r, bm))
    for pat in ('B.Layer := eMechanical13;', 'B.BodyProjection := eBoardSide_Bottom;', 'B.ModelFactory_CreateExtruded(0, MMsToCoord(H), $808080);',
                '    Cm.AddPCBObject(B);', '    Brd.AddPCBObject(B);', '    If n <> 0 Then',
                "CompAt('X3', 'MOLEX-503398-1892', 270.0, %s, %s, 0.002)" % (C.f4(pl.org[0]), C.f4(pl.org[1]))):
        if s.count(pat) != 1:
            bad.append('body: %r found %d times' % (pat, s.count(pat)))
    return 'box and height = body_mech_x3.json'


def check_placed_guard(pl, key, s, bad):
    """NotPlaced of the copper and keep-out scripts = the harness model"""
    M = load_json(pl.dir, 'model_placed.json')
    at = {(p['ref'], p['pad']): p for p in M['pads']}
    rows = re.findall(r"^    PadOk\('(\w+)', '(\w+)', '([^']*)', %s, %s, 0\.002, (?:True|False), 'placed'\);" % ((NUM,) * 2), s, re.M)
    n = sum(1 for k in at if k[0] in pl.des['moves'])
    if len(rows) != n or s.count('    want := %d;' % n) != 1 or s.count('why := NotPlaced;') != 1 or any(
            not near((float(x), float(y)), (at[(r, p)]['x'], at[(r, p)]['y']), 2.1e-4) or at[(r, p)]['net'] != t for r, p, t, x, y in rows):
        bad.append('%s: the NotPlaced test differs from the model' % key)


def check_copper(pl, s, M, bad):
    plan, r4 = pl.plan, C.f4
    vl = re.findall(r'^    V\(N, %s, %s, %s, %s, (\w+), (\w+)\);' % ((NUM,) * 4), s, re.M)
    tl = re.findall(r'^    T\(N, (\w+), %s, %s, %s, %s, %s\);' % ((NUM,) * 5), s, re.M)
    net, got_v, got_t = None, [], []
    for line in s.split('\n'):
        m = re.match(r"    N := NetByName\('([^']+)'\);$", line)
        if m:
            net = m.group(1)
        if re.match(r'    V\(N,', line):
            got_v.append((net,) + tuple(line[9:-2].split(', ')))
        if re.match(r'    T\(N,', line):
            got_t.append((net,) + tuple(line[9:-2].split(', ')))
    want_v = [(v['net'], r4(v['x']), r4(v['y']), r4(v['size']), r4(v['hole']), C.LAYER[v['from']], C.LAYER[v['to']]) for v in plan['vias']]
    want_t = [(t['net'], C.LAYER[t['layer']], r4(t['w']), r4(t['x1']), r4(t['y1']), r4(t['x2']), r4(t['y2'])) for t in plan['tracks']]
    if sorted(got_v) != sorted(want_v) or sorted(got_t) != sorted(want_t) or len(vl) != len(want_v) or len(tl) != len(want_t):
        bad.append('copper: the objects added differ from plan.json (%d/%d vias, %d/%d tracks)' % (len(got_v), len(want_v), len(got_t), len(want_t)))
    # the key functions, run on the base model and on the placed model as Altium will run them
    keys_t, keys_v, net = [], [], None
    for line in s.split('\n'):
        m = re.match(r"    If nm = '([^']+)' Then$", line)
        if m:
            net = m.group(1)
        m = re.match(r"        If \(K\.Layer = (\w+)\) And Eq\(w, %s\) And Ends\(a1, b1, a2, b2, %s, %s, %s, %s\) Then Result := (\d+);" % ((NUM,) * 5), line)
        if m:
            keys_t.append((net, ILAYER[m.group(1)]) + tuple(map(float, m.groups()[1:6])) + (int(m.group(7)),))
        m = re.match(r"        If Eq\(x, %s\) And Eq\(y, %s\) And Eq\(s, %s\) And Eq\(h, %s\) And \(K\.LowLayer = (\w+)\) And \(K\.HighLayer = (\w+)\) Then Result := (\d+);" % ((NUM,) * 4), line)
        if m:
            keys_v.append((net,) + tuple(map(float, m.groups()[:4])) + (ILAYER[m.group(5)], ILAYER[m.group(6)], int(m.group(7))))
    e = 0.002

    def scan(Q):
        c = collections.Counter()
        for t in Q['tracks']:
            a = (t['x1'], t['y1'], t['x2'], t['y2'])
            k = 0
            for q in keys_t:
                if q[0] == t['net'] and q[1] == t['layer'] and abs(q[2] - t['w']) < e and any(
                        all(abs(u - v) < e for u, v in zip(a, b)) for b in (q[3:7], q[5:7] + q[3:5])):
                    k = q[7]
            c[('T', k)] += k > 0
        for v in Q['vias']:
            k = 0
            for q in keys_v:
                if q[0] == v['net'] and (v['span'][0], v['span'][-1]) == q[5:7] and all(
                        abs(a - b) < e for a, b in zip((v['x'], v['y'], v['size'], v['hole']), q[1:5])):
                    k = q[7]
            c[('V', k)] += k > 0
        return +c
    rt, rv, at, av = (len(plan[k]) for k in ('remove', 'remove_vias', 'tracks', 'vias'))
    rem = {('T', i): 1 for i in range(1, rt + 1)}
    rem.update({('V', i): 1 for i in range(1, rv + 1)})
    add = {('T', 10000 + i): 1 for i in range(1, at + 1)}
    add.update({('V', 10000 + i): 1 for i in range(1, av + 1)})
    b, a = scan(pl.base), scan(M)
    if dict(b) != rem:
        bad.append('copper: run on model_base.json the keys find %s, not every removal once and nothing else' % dict(
            {k: v for k, v in b.items() if rem.get(k) != v} or {k: 0 for k in rem if k not in b}))
    if dict(a) != add:
        bad.append('copper: run on model_placed.json the keys find %s, not every addition once and nothing else' % dict(
            {k: v for k, v in a.items() if add.get(k) != v} or {k: 0 for k in add if k not in a}))
    nt, nv = len(pl.base['tracks']), len(pl.base['vias'])
    for pat in ("    Counts('before', %d, %d, %d, %d, 0, 0);" % (nt, nv, rt, rv), "    Counts('after', %d, %d, 0, 0, %d, %d);" % (
            len(M['tracks']), len(M['vias']), at, av), 'If (Kill.Count <> %d) Or (KillV.Count <> %d) Then' % (rt, rv)):
        if s.count(pat) != 1:
            bad.append('copper: %r found %d times' % (pat, s.count(pat)))
    need = re.findall(r"^    NeedNet\('([^']+)'\);", s, re.M)
    if need != sorted({o['net'] for k in ('tracks', 'vias') for o in plan[k]}):
        bad.append('copper: NeedNet list')
    if re.search(r'BeginModify|\.Rotation\s*:=|Cm\.', s):
        bad.append('copper: the copper script writes a part')
    return '-%dt -%dv +%dt +%dv; keys find every removal once on the base, every addition once on the placed model' % (rt, rv, at, av)


def board_fills(path=C.BASE_PCB):
    import silk_decode as SD
    d = SD.load(path)
    return [(s[0], tuple(v * C.U for v in struct.unpack_from('<4i', s, 13))) for _, (s,) in SD.split_bin(d['Fills6/Data'], 1)]


def check_keepout(pl, s, M, bad):
    import emit_keepout as K
    kb = re.findall(r"^    If k = (\d+) Then Begin Result := '([\w-]+)'; x0 := %s; y0 := %s; x1 := %s; y1 := %s; End;" % ((NUM,) * 4), s, re.M)
    new = [(n, tuple(map(float, r))) for _, n, *r in kb if not n.startswith('HIROSE')]
    old = [tuple(map(float, r)) for _, n, *r in kb if n.startswith('HIROSE')]
    if [int(k[0]) for k in kb] != list(range(1, len(kb) + 1)) or len(old) != 2 or not kb[-1][1].startswith('HIROSE'):
        bad.append('keepout: box numbering')
    real = sorted(f[1] for f in board_fills())
    if len(real) != 2 or not all(near(a, b) for a, b in zip(sorted(old), real)):
        bad.append('keepout: the two old boxes %s are not the fills of the saved board %s' % (old, real))
    areas = [tuple(a) for a in load_json(pl.dir, 'keepouts.json')['areas']]
    for n, r in new:
        a = areas[int(re.match(r'KO(\d+)', n).group(1)) - 1]
        if not (a[0] - 1e-4 <= r[0] < r[2] <= a[2] + 1e-4 and a[1] - 1e-4 <= r[1] < r[3] <= a[3] + 1e-4):
            bad.append('keepout: %s reaches outside its Molex area' % n)
    cov = K.union_area([r for _, r in new]) / K.union_area(areas)
    if cov < 0.97 or {int(re.match(r'KO(\d+)', n).group(1)) for n, _ in new} != set(range(1, len(areas) + 1)):
        bad.append('keepout: the fills cover %.1f %% of the Molex areas' % (100 * cov))
    worst = min((fn(r)[0], what, n) for what, fn in K.bottom_copper(M) for n, r in new)
    own = min((K.gap_rect(r, b), 'X3-' + p, n) for p, b in pl.B['pads'].items() for n, r in new)
    oth = min((K.gap_rect(r, (p['x'] - p['w'] / 2, p['y'] - p['h'] / 2, p['x'] + p['w'] / 2, p['y'] + p['h'] / 2)), '%s-%s' % (p['ref'], p['pad']), n)
              for p in M['pads'] if p['ref'] != 'X3' and 'Bottom Layer' in p['layers'] for n, r in new)
    if min(worst[0], own[0], oth[0]) < 0.0762:
        bad.append('keepout: copper under the 0.0762 Clearance rule of a fill: %s %s %s' % (worst, own, oth))
    n = len(new)
    for pat, k in (('For k := 1 To %d Do' % n, 3), ('For k := %d To %d Do' % (n + 1, n + 2), 3), ('F.IsKeepout := True;', 1), ('F.Layer := eBottomLayer;', 1),
                   ('If NFill <> 2 Then Fail(', 1), ('If NFill <> %d Then Fail(' % n, 1), ('If F <> Nil Then Brd.RemovePCBObject(F);', 1),
                   ('    CheckCopper;', 1), ("(O.Component.Name.Text = 'X3')", 1)):
        if s.count(pat) != k:
            bad.append('keepout: %r found %d times, expected %d' % (pat, s.count(pat), k))
    if 'eTopLayer' in s:
        bad.append('keepout: mentions the Top layer')
    return '%d fills, %.1f %% of the areas; nearest track/via %.4f, own pad %.4f, other pad %.4f' % (n, 100 * cov, worst[0], own[0], oth[0])


def run(pl, M, srcs, raws, prjs, quiet=False):
    bad, lines = [], []
    for key, f in C.NAMES.items():
        s = srcs[key]
        try:
            lines.append('%-30s %s' % (f, check_names(f, s, bad)))
            check_hygiene(key, f, s, raws[key], prjs[key], bad)
        except Exception as ex:                                          # a defect may break the parse: that is a FAIL
            bad.append('%s: cannot be parsed (%s: %s)' % (f, type(ex).__name__, ex))
    for key, fn in (('lib', lambda: check_lib(pl, srcs['lib'], bad)), ('place', lambda: check_place(pl, srcs['place'], M, bad)),
                    ('body', lambda: check_body(pl, srcs['body'], bad)), ('copper', lambda: check_copper(pl, srcs['copper'], M, bad)),
                    ('keepout', lambda: check_keepout(pl, srcs['keepout'], M, bad))):
        try:
            lines.append('%-8s content: %s' % (key, fn()))
            if key in ('copper', 'keepout'):
                check_placed_guard(pl, key, srcs[key], bad)
        except Exception as ex:
            bad.append('%s content: cannot be parsed (%s: %s)' % (key, type(ex).__name__, ex))
    if not quiet:
        for l in lines:
            print('  ' + l)
    return bad


def defects(pl, srcs):
    """[(what, script key, old text, new text)]: one change each, taken from the real script text"""
    mv = [m for m in pl.moves] or None
    v0 = re.search(r'^    V\(N, ([\d.]+),', srcs['copper'], re.M)
    k0 = re.search(r"^        If \(K\.Layer = \w+\) And Eq\(w, [\d.]+\) And Ends\(a1, b1, a2, b2, ([\d.]+),", srcs['copper'], re.M)
    D = [('undeclared name', 'place', '    NBad := NBad + 1;', '    NBadd := NBad + 1;'),
         ('local declared in another routine only', 'copper', '    why : String;\nBegin', 'Begin'),
         ('unknown member', 'keepout', 'O.InPolygon', 'O.InPolygone'),
         ('interface passed by Var', 'keepout', 'Function NN(O : IPCB_Primitive)', 'Function NN(Var O : IPCB_Primitive)'),
         ('wrong argument count', 'copper', "    Counts('before', ", "    Counts("),
         ('local shadows a global', 'body', '    n : Integer;\nBegin', '    n, nbad : Integer;\nBegin'),
         ('missing End', 'conn', '    Brd.BoardIterator_Destroy(It);\n    Brd.Conn', '    Begin\n    Brd.BoardIterator_Destroy(It);\n    Brd.Conn'),
         ('another revision in the guard', 'copper', "S + 'Rev_3' + S", "S + 'Rev_2' + S"),
         ('a literal path', 'lib', 'Chr(92)', "'" + C.BS + "'"),
         ('CurrentComponent before the pads', 'lib', '    Lib.RegisterComponent(Fp);\n', '    Lib.RegisterComponent(Fp);\n    Lib.CurrentComponent := Fp;\n'),
         ('footprint pad moved 0.02', 'lib', "MPad(Fp, 'G4', -6.4800,", "MPad(Fp, 'G4', -6.5000,"),
         ('pads A and B swapped', 'lib', "MPad(Fp, 'A',", "MPad(Fp, 'BB',"),
         ('silk line into the G3 opening', 'lib', '    MLine(Fp, eTopOverlay, 0.150, 6.8350,', '    MLine(Fp, eTopOverlay, 0.150, 6.4350,'),
         ('X3-B without its net', 'place', "PadOk('X3', 'B', 'GND',", "PadOk('X3', 'B', '',"),
         ('wrong silk text', 'place', "TT.Text := 'REV3';", "TT.Text := 'REV 3';"),
         ('net set without AddPCBObject', 'place', '        G.AddPCBObject(EP);\n', ''),
         ('body 1.28 high', 'body', ', 1.40);', ', 1.28);'),
         ('body on Top', 'body', 'eBoardSide_Bottom', 'eBoardSide_Top'),
         ('new via moved 0.01', 'copper', v0.group(0), v0.group(0).replace(v0.group(1), C.f4(float(v0.group(1)) + 0.01))),
         ('removal key moved 0.01', 'copper', k0.group(0), k0.group(0).replace('b2, ' + k0.group(1), 'b2, ' + C.f4(float(k0.group(1)) + 0.01))),
         ('wrong total', 'copper', "Counts('after', ", "Counts('after', 1"),
         ('old fill box moved', 'keepout', 'x0 := 42.5000; y0 := 7.8050;', 'x0 := 42.4000; y0 := 7.8050;'),
         ('fill onto pad G2', 'keepout', 'x0 := 40.1000; y0 := 17.4000; x1 := 47.6000;', 'x0 := 40.1000; y0 := 17.4000; x1 := 47.7000;'),
         ('fill on the wrong layer', 'keepout', 'F.Layer := eBottomLayer;', 'F.Layer := eTopLayer;'),
         ('no DO NOT SAVE report', 'place', "'DO NOT SAVE (", "'CHECK ("),
         ('CR line ends', 'conn', '\n', '\r\n')]
    if mv:
        m = mv[0]
        a = m['orient'][0]
        t = "PadOk('%s', '%s', '%s', %s," % (m['ref'], a, m['nets'][a], C.f4(m['to'][a][0]))
        D.append(('TO pad of %s moved 0.01' % m['ref'], 'place', t, t.replace(C.f4(m['to'][a][0]), C.f4(m['to'][a][0] + 0.01))))
        D.append(('part missing from the placement', 'place', re.search(r"^        Place\('%s'.*\n" % m['ref'], srcs['place'], re.M).group(0), ''))
    return D


def main():
    pl, out = C.Plan(sys.argv[1]), os.path.abspath(sys.argv[2])
    M = load_json(pl.dir, 'model_placed.json')
    raws, srcs, prjs = {}, {}, {}
    for key, f in C.NAMES.items():
        raws[key] = open(os.path.join(out, f), 'rb').read()
        srcs[key] = raws[key].decode('latin1')
        p = os.path.join(out, f[:-4] + '.PrjScr')
        prjs[key] = open(p, 'rb').read().decode('latin1') if os.path.exists(p) else ''
    co = corpus()
    print('corpus: %d proven scripts, %d API names, %d member names; Var types %s' % (len(CORPUS), len(co['api']), len(co['mem']), sorted(co['var'])))
    print('plan %s: %s' % (pl.name, C.stamp(pl)))
    if '--control' not in sys.argv:
        bad = run(pl, M, srcs, raws, prjs)
        for h in elsewhere(set(C.NAMES.values())):
            rel = os.path.relpath(h, C.REV).replace(C.BS, '/')
            key = [k for k, v in C.NAMES.items() if v == os.path.basename(h)][0]
            same = open(h, 'rb').read() == raws[key]
            print('  also at %s: %s' % (rel, 'identical' if same else 'DIFFERENT'))
            if not same or not rel.startswith('tools/'):
                bad.append('%s exists elsewhere and differs (Altium caches a script by its file name): %s' % (os.path.basename(h), rel))
        for b in bad:
            print('  FAIL ' + b)
        print('PAS_CHECK_MX: %s (%d)' % ('PASS' if not bad else 'FAIL', len(bad)))
        sys.exit(1 if bad else 0)
    base = run(pl, M, srcs, raws, prjs, quiet=True)
    if base:
        raise SystemExit('the scripts do not pass on this plan (stale? run emit_all.py again), so a control run says nothing: ' + base[0][:160])
    missed, n = [], 0
    for what, key, old, new in defects(pl, srcs):
        if old not in srcs[key]:
            print('  NOT SEEDED  %-42s (text not in %s for this plan)' % (what, C.NAMES[key]))
            missed.append(what)
            continue
        n += 1
        s2 = dict(srcs)
        s2[key] = srcs[key].replace(old, new) if what == 'CR line ends' else srcs[key].replace(old, new, 1)
        r2 = dict(raws)
        r2[key] = s2[key].encode('latin1')
        new_bad = [b for b in run(pl, M, s2, r2, prjs, quiet=True) if b not in base]
        print('  %-7s %-42s %s' % ('caught' if new_bad else 'MISSED', what, (new_bad or [''])[0][:150]))
        if not new_bad:
            missed.append(what)
    print('PAS_CHECK_MX CONTROL: %s: %d seeded defects, %d missed %s' % ('FAIL as it must' if not missed else 'NOT GOOD', n, len(missed), missed or ''))
    sys.exit(2 if missed else 1)


if __name__ == '__main__':
    main()
