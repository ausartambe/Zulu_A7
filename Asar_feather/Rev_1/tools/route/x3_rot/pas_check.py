"""Static check of the three generated X3-turn DelphiScripts (read-only). Port of mount_fix/pas_check.py.

    python -B pas_check.py              (exit 0 = PASS)
    python -B pas_check.py --control    (seeds 7 defects in memory: must FAIL, exit 1)

1. Identifiers: every identifier in AsarX3Place_R1.pas, FeatherCopper_X3Rot_R1.pas and AsarX3Keepout_R1.pas is
   declared in that file (routine, parameter, Var), a Pascal keyword, or appears in the PROVEN corpus (scripts that
   ran): the mount_fix corpus (AsarC11Place, AsarLtcPlace3, AsarLedDots, AsarLedLabels, FeatherCopper_NpthFix,
   AsarNpthRules, AsarRebuildConn, FeatherSilk4, FeatherSilkFix4, AsarX1Clean), the mount fix's own AsarMountPlace,
   FeatherCopper_MountFix and AsarMountSilk, AsarBodies3D (3D bodies), AsarDumpCopper (fills, IsKeepout),
   AsarFinalTouch (via BeginModify), all Rev_1/tools; and Fab B Rev_2 FabB_X3Place / FabB_X3Body / FabB_X3Keepout2
   (the X3 keep-out fill and body-box recipe that ran on that board), read-only by relative path. Member names
   (after a '.') must appear as member names in the corpus. An undeclared name halts DelphiScript before any
   Try/Except, so this is a hard gate.
2. Scopes: no case-insensitive duplicate among a routine's parameters + locals, no local/parameter that shadows a
   global or a routine of the same file, no Pascal-reserved word used as a name; Begin/Try/Case vs End balance.
3. Guards: no backslash byte anywhere (the path is built with Chr(92)), exactly one TargetPath building
   \\Asar_feather\\Rev_1\\Asar_feather.PrjPcb\\asar_feather.PcbDoc from Chr(92), one GuardBoard testing
   Doc.DM_FullPath and Result.FileName, each entry procedure calls GuardBoard once and exits on Nil; copper and
   keep-out scripts also require X3Placed; no 'Rev_2'; each .PrjScr points at its .pas; LF only.
4. Content: copper script = plan.json (every V/T line, every removal condition, the two count guards, the guard
   via) with no part move; placement script = parts.json (14 + 2 pads FROM and TO, both origins and rotations, the
   two Place lines, the body boxes = comps_base / comps_after mech X3, the R80 laser FROM / TO and the 0.10 mm
   modify); keep-out script = keepouts.json (every box, Bottom, IsKeepout True, X3 own-pad exemption)."""
import json
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
TOOLS = os.path.normpath(os.path.join(HERE, '..', '..'))
FABB = os.path.normpath(os.path.join(TOOLS, '..', '..', '..', 'Zulu_A7_Fab_B', 'Rev_1_1', 'tools'))
GEN = {'AsarX3Place_R1.pas': 'X3PlaceR1', 'FeatherCopper_X3Rot_R1.pas': 'PlaceX3Rot_R1',
       'AsarX3Keepout_R1.pas': 'X3KeepoutR1'}
CORPUS = [os.path.join(TOOLS, f + '.pas') for f in (
    'AsarC11Place', 'AsarLtcPlace3', 'AsarLedDots', 'AsarLedLabels', 'FeatherCopper_NpthFix', 'AsarNpthRules',
    'AsarRebuildConn', 'FeatherSilk4', 'FeatherSilkFix4', 'AsarX1Clean', 'AsarMountPlace', 'FeatherCopper_MountFix',
    'AsarMountSilk', 'AsarBodies3D', 'AsarDumpCopper', 'AsarFinalTouch')] + \
    [os.path.join(FABB, f + '.pas') for f in ('FabB_X3Place', 'FabB_X3Body', 'FabB_X3Keepout2')]
KEYWORDS = set('''and array begin case const div do downto else end except exit file finally for function if in
inherited is mod nil not of or procedure program record repeat result set shl shr string then to try type until
uses var while with xor true false integer double boolean real'''.split())
RESERVED_AS_NAME = KEYWORDS | {'near', 'far', 'label', 'goto', 'object', 'class', 'unit', 'interface',
                               'implementation', 'property', 'raise', 'on', 'as', 'at', 'out'}
TARGET = "Result := S + 'Asar_feather' + S + 'Rev_1' + S + 'Asar_feather.PrjPcb' + S + 'asar_feather.PcbDoc';"
LAYER = {'Top Layer': 'eTopLayer', 'Bottom Layer': 'eBottomLayer', 'L2-GND': 'eMidLayer3', 'L3-SIG': 'eMidLayer1',
         'L4-SIG': 'eMidLayer2', 'L5-VCC3V3': 'eMidLayer4'}
STACK = ['Top Layer', 'L2-GND', 'L3-SIG', 'L4-SIG', 'L5-VCC3V3', 'Bottom Layer']
FAILS = []


def fail(msg):
    FAILS.append(msg)
    print('  FAIL ' + msg)


def strip(src):
    """Remove { } and (* *) comments, // comments and '...' strings (kept as a placeholder token)."""
    out, i, n = [], 0, len(src)
    while i < n:
        c = src[i]
        if c == '{':
            j = src.index('}', i)
            out.append(' ' * (j - i + 1))
            i = j + 1
        elif src.startswith('(*', i):
            j = src.index('*)', i)
            out.append(' ' * (j - i + 2))
            i = j + 2
        elif src.startswith('//', i):
            j = src.find('\n', i)
            i = n if j < 0 else j
        elif c == "'":
            j = i + 1
            while True:
                j = src.index("'", j)
                if j + 1 < n and src[j + 1] == "'":
                    j += 2
                    continue
                break
            out.append(' _S_ ')
            i = j + 1
        else:
            out.append(c)
            i += 1
    return ''.join(out)


def idents(code):
    bare, member = set(), set()
    for m in re.finditer(r'(\.\s*)?\b([A-Za-z_]\w*)\b', code):
        (member if m.group(1) else bare).add(m.group(2).lower())
    return bare, member


def decl_names(txt):
    names = []
    m = re.search(r'(?is)\bvar\b(.*)', txt)
    if not m:
        return names
    for line in m.group(1).split(';'):
        if ':' in line and ':=' not in line:
            names += [p.strip() for p in line.split(':')[0].split(',') if re.fullmatch(r'\s*[A-Za-z_]\w*\s*', p)]
    return names


def routines(code):
    heads = list(re.finditer(r'(?im)^\s*(function|procedure)\s+([A-Za-z_]\w*)\s*(\(([^)]*)\))?', code))
    globs = decl_names(code[:heads[0].start() if heads else len(code)])
    out = []
    for k, h in enumerate(heads):
        end = heads[k + 1].start() if k + 1 < len(heads) else len(code)
        chunk = code[h.end():end]
        params = []
        if h.group(4):
            for grp in h.group(4).split(';'):
                grp = re.sub(r'(?i)^\s*(var|const|out)\s+', '', grp.strip())
                if ':' in grp:
                    params += [p.strip() for p in grp.split(':')[0].split(',') if p.strip()]
        bm = re.search(r'(?im)^\s*begin\b', chunk)
        locs = decl_names(chunk[:bm.start()] if bm else chunk)
        out.append((h.group(2), params, locs, chunk[bm.start():] if bm else ''))
    return globs, out


def body_of(src, name):
    m = re.search(r'(?m)^Procedure %s;\s*$' % re.escape(name), src)
    if not m:
        return ''
    nxt = re.search(r'(?im)^(function|procedure)\s', src[m.end():])
    return src[m.end():m.end() + nxt.start()] if nxt else src[m.end():]


def r4(v):
    return '%.4f' % v


def span(v):
    return v['span'] if 'span' in v else STACK[STACK.index(v['from']):STACK.index(v['to']) + 1]


def main():
    control = '--control' in sys.argv
    corpus_bare, corpus_member = set(), set()
    for f in CORPUS:
        b, mbr = idents(strip(open(f, encoding='latin1').read()))
        corpus_bare |= b
        corpus_member |= mbr
    print('== corpus: %d proven scripts (%d Rev_1/tools, %d Fab B Rev_2), %d bare / %d member identifiers' % (
        len(CORPUS), sum(1 for f in CORPUS if f.startswith(TOOLS)), sum(1 for f in CORPUS if f.startswith(FABB)),
        len(corpus_bare), len(corpus_member)))
    srcs, raws = {}, {}
    for f in GEN:
        raw = open(os.path.join(TOOLS, f), 'rb').read()
        raws[f] = raw
        srcs[f] = raw.decode('latin1')
        prj = os.path.join(TOOLS, f[:-4] + '.PrjScr')
        if not os.path.exists(prj) or ('DocumentPath=' + f) not in open(prj).read():
            fail('%s: PrjScr missing or does not point at the .pas' % f)
    if control:
        print('== CONTROL run: 7 seeded defects, expect FAIL with >= 7 failures')
        P, C, K = 'AsarX3Place_R1.pas', 'FeatherCopper_X3Rot_R1.pas', 'AsarX3Keepout_R1.pas'
        srcs[P] = srcs[P].replace('NBad := NBad + 1;', 'NBadd := NBad + 1;', 1)                     # undeclared
        srcs[K] = srcs[K].replace('F.IsKeepout := True;', 'F.IsKeepOutt := True;', 1)                # unknown member
        srcs[C] = srcs[C].replace('    hit : Boolean;', '    hit : Boolean;\n    HIT : Integer;', 1)  # case clash
        srcs[C] = srcs[C].replace("S := Chr(92);", "S := '" + chr(92) + "';", 1)                      # backslash guard
        srcs[P] = srcs[P].replace("'Rev_1' + S", "'Rev_2' + S", 1)                                   # wrong revision
        srcs[K] = re.sub(r"(x0 := )([\d.]+)(;)", lambda m: m.group(1) + '%.6f' % (float(m.group(2)) + 0.01) + m.group(3),
                         srcs[K], count=1)                                                          # wrong box
        srcs[P] = re.sub(r"(Check\('X3', '1', )([\d.]+)", lambda m: m.group(1) + '%.6f' % (float(m.group(2)) + 0.01),
                         srcs[P], count=1)                                                          # wrong pad

    print('\n== 1/2. identifiers and scopes')
    for f in GEN:
        code = strip(srcs[f])
        globs, rts = routines(code)
        declared = {g.lower() for g in globs}
        rnames = {r[0].lower() for r in rts}
        declared |= rnames
        for name, params, locs, _ in rts:
            declared |= {p.lower() for p in params + locs}
        bare, member = idents(code)
        unknown = sorted(n for n in bare - KEYWORDS - declared - {'_s_'} if n not in corpus_bare and n not in corpus_member)
        unknown_m = sorted(n for n in member if n not in corpus_member)
        nd = 0
        for name, params, locs, _ in rts:
            names = [x.lower() for x in params + locs]
            dup = sorted({x for x in names if names.count(x) > 1})
            if dup:
                fail('%s %s: duplicate names (case-insensitive) %s' % (f, name, dup))
            sh = sorted({x for x in names if x in {g.lower() for g in globs} or x in rnames})
            if sh:
                fail('%s %s: parameter/local shadows a global or routine %s' % (f, name, sh))
            bad = sorted({x for x in names + [name.lower()] if x in RESERVED_AS_NAME})
            if bad:
                fail('%s %s: reserved word used as a name %s' % (f, name, bad))
            nd += len(names)
        gl = [g.lower() for g in globs]
        if len(set(gl)) != len(gl):
            fail('%s: duplicate globals %s' % (f, gl))
        if len(rnames) != len(rts):
            fail('%s: a routine name is defined twice' % f)
        if unknown:
            fail('%s: identifiers neither declared nor in the proven corpus: %s' % (f, unknown))
        if unknown_m:
            fail('%s: member names not used in the proven corpus: %s' % (f, unknown_m))
        toks = re.findall(r'\b(begin|try|case|end)\b', code, flags=re.I)
        opens = sum(1 for t in toks if t.lower() in ('begin', 'try', 'case'))
        ends = sum(1 for t in toks if t.lower() == 'end')
        if opens != ends:
            fail('%s: %d Begin/Try/Case vs %d End' % (f, opens, ends))
        print('  %-28s %d routines, %d globals, %d params+locals; %d bare + %d member identifiers, unknown %d/%d; '
              'Begin/Try/Case %d = End %d' % (f, len(rts), len(globs), nd, len(bare), len(member), len(unknown),
                                              len(unknown_m), opens, ends))

    print('\n== 3. guards')
    for f, entry in GEN.items():
        s = srcs[f]
        if chr(92) in s or (not control and b'\\' in raws[f]):
            fail('%s contains a backslash (the path must be built with Chr(92))' % f)
        if b'\r' in raws[f]:
            fail('%s has CR bytes' % f)
        if 'Rev_2' in s:
            fail('%s mentions Rev_2' % f)
        n_tp = s.count(TARGET)
        n_chr = s.count('S := Chr(92);')
        n_dm = s.count('Pos(TargetPath, Doc.DM_FullPath) = 0')
        n_fn = s.count('Pos(TargetPath, Result.FileName) = 0')
        body = body_of(s, entry)
        n_call = body.count("Brd := GuardBoard('%s');" % entry)
        n_nil = body.count('If Brd = Nil Then Exit;')
        n_lit = len(re.findall(r"Pos\('", s))
        need_placed = entry != 'X3PlaceR1'
        n_placed = body.count('If Not X3Placed Then')
        print('  %-28s TargetPath %d (Chr(92) %d), DM_FullPath %d, Brd.FileName %d, %s: GuardBoard %d + Nil exit %d, '
              'X3Placed %d, literal Pos guards %d' % (f, n_tp, n_chr, n_dm, n_fn, entry, n_call, n_nil, n_placed, n_lit))
        if (n_tp, n_chr, n_dm, n_fn, n_call, n_nil, n_lit) != (1, 1, 1, 1, 1, 1, 0):
            fail('%s: guard structure differs' % f)
        if need_placed and n_placed != 1:
            fail('%s: X3Placed precondition missing' % f)
        first = re.search(r'\S.*', body.split('Begin', 1)[1]).group(0) if 'Begin' in body else ''
        if not first.startswith("Brd := GuardBoard("):
            fail('%s: %s does not start with the guard (%s)' % (f, entry, first))
        if 'X3Placed' in s and "CompAt('X3', 'DM3D-SF', 270, 44.074998, 11.454892, 0.002) And CompAt('R80', 'R0402', 90, " \
                               "40.850000, 3.799986, 0.002)" not in s:
            fail('%s: X3Placed is not X3 rot 270 at (44.074998, 11.454892) and R80 at (40.85, 3.799986)' % f)

    print('\n== 4. content')
    plan = json.load(open(os.path.join(HERE, 'plan.json')))
    s = srcs['FeatherCopper_X3Rot_R1.pas']
    vl = re.findall(r'^\s*V\(N, ([-\d.]+), ([-\d.]+), ([-\d.]+), ([-\d.]+), (\w+), (\w+)\);', s, re.M)
    tl = re.findall(r'^\s*T\(N, (\w+), ([-\d.]+), ([-\d.]+), ([-\d.]+), ([-\d.]+), ([-\d.]+)\);', s, re.M)
    nP = (len(plan['vias']), len(plan['tracks']), len(plan['remove']), len(plan['remove_vias']))
    nS = (len(vl), len(tl), s.count('Kill.Add(K)'), s.count('hit := True'))
    print('  copper: %d V, %d T, %d track keys, %d via keys; plan add %d/%d, remove %d/%d' % (nS + nP))
    if nS != nP:
        fail('copper script counts differ from plan.json')
    if "If Kill.Count <> %d Then" % nP[2] not in s or "If KillV.Count <> %d Then" % nP[3] not in s:
        fail('copper script: removal count guards missing')
    if re.search(r'\bC\.\w+\s*:=|\.Rotation\s*:=|C\.BeginModify|PCBServer\.PreProcess', s):
        fail('copper script contains a part move')
    if 'Moved 0 parts' not in s:
        fail('copper script: 0-moves message missing')
    rmv = plan['remove_vias']
    free = [v for v in plan['vias'] if not any(abs(v['x'] - r['x']) < 0.02 and abs(v['y'] - r['y']) < 0.02 for r in rmv)]
    gv = "MMsToCoord(%.4f)) < 300) And (Abs(O.Y - Brd.YOrigin - MMsToCoord(%.4f)) < 300)" % (free[0]['x'], free[0]['y'])
    if gv not in s:
        fail('copper script guard via is not the first plan via off the removal sites')
    want_v = sorted((r4(v['x']), r4(v['y']), r4(v['size']), r4(v['hole']), tuple(sorted((LAYER[v['from']], LAYER[v['to']]))))
                    for v in plan['vias'])
    got_v = sorted((x, y, sz, h, tuple(sorted((lo, hi)))) for x, y, sz, h, lo, hi in vl)
    want_t = sorted(tuple(sorted([(r4(t['x1']), r4(t['y1'])), (r4(t['x2']), r4(t['y2']))])) + (LAYER[t['layer']], r4(t['w']))
                    for t in plan['tracks'])
    got_t = sorted(tuple(sorted([(x1, y1), (x2, y2)])) + (lay, w) for lay, w, x1, y1, x2, y2 in tl)
    rem_lines = re.findall(r"If \(nm = '([^']*)'\) And \(K\.Layer = (\w+)\) And \(Abs\(tw - ([\d.]+)\) < 0\.002\) And "
                           r"\(\(\(Abs\(x - ([\d.]+)\) < 0\.002\) And \(Abs\(y - ([\d.]+)\) < 0\.002\) And "
                           r"\(Abs\(x2 - ([\d.]+)\) < 0\.002\) And \(Abs\(y2 - ([\d.]+)\) < 0\.002\)\)", s)
    want_r = sorted((r['net'], LAYER[r['layer']], r4(r['w'])) + tuple(sorted([(r4(r['x1']), r4(r['y1'])),
                                                                                  (r4(r['x2']), r4(r['y2']))]))
                    for r in plan['remove'])
    got_r = sorted((n, lay, w) + tuple(sorted([(a, b), (c, d)])) for n, lay, w, a, b, c, d in rem_lines)
    rv_lines = re.findall(r"If \(nm = '([^']*)'\) And \(Abs\(tw - ([\d.]+)\) < 0\.002\) And \(Abs\(x - ([\d.]+)\) < 0\.002\) "
                          r"And \(Abs\(y - ([\d.]+)\) < 0\.002\) And \(KV\.LowLayer = (\w+)\) And \(KV\.HighLayer = (\w+)\)", s)
    want_rv = sorted((v['net'], r4(v['hole']), r4(v['x']), r4(v['y']), tuple(sorted([LAYER[span(v)[0]], LAYER[span(v)[-1]]])))
                     for v in rmv)
    got_rv = sorted((n, h, x, y, tuple(sorted([lo, hi]))) for n, h, x, y, lo, hi in rv_lines)
    res = [want_v == got_v, want_t == got_t, want_r == got_r, want_rv == got_rv]
    for ok, what in zip(res, ('vias', 'tracks', 'track removals', 'via removals')):
        if not ok:
            fail('copper script %s differ from plan.json' % what)
    print('  copper script vs plan.json: vias %s, tracks %s, track removals %s, via removals %s; guard via %s (%.4f, %.4f)' % (
        tuple('equal' if r else 'DIFFER' for r in res) + (free[0]['net'], free[0]['x'], free[0]['y'])))
    # nets: every V/T line sits under the NetByName of its own net
    blocks = re.findall(r"N := NetByName\('([^']+)'\);(.*?)(?=N := NetByName|\Z)", s, re.S)
    netv = sorted((n, x, y) for n, blk in blocks for x, y in re.findall(r'^\s*V\(N, ([-\d.]+), ([-\d.]+),', blk, re.M))
    want_nv = sorted((v['net'], r4(v['x']), r4(v['y'])) for v in plan['vias'])
    nett = sorted((n, lay, w) for n, blk in blocks for lay, w in re.findall(r'^\s*T\(N, (\w+), ([-\d.]+),', blk, re.M))
    want_nt = sorted((t['net'], LAYER[t['layer']], r4(t['w'])) for t in plan['tracks'])
    if netv != want_nv or nett != want_nt:
        fail('copper script: a V/T line sits under the wrong net')

    # placement script vs parts.json and the body boxes
    parts = {p['ref']: p for p in json.load(open(os.path.join(HERE, 'parts.json')))}
    s = srcs['AsarX3Place_R1.pas']
    checks = re.findall(r"Check\('([^']+)', '([^']+)', ([\d.]+), ([\d.]+), '(FROM|TO)'\);", s)
    got = {(d, p, w): (float(x), float(y)) for d, p, x, y, w in checks}
    nbad = npads = 0
    for ref, prt in parts.items():
        for w, side in (('FROM', prt['from']), ('TO', prt['to'])):
            if side['layer'] != 'Bottom':
                fail('%s %s side is not Bottom' % (ref, w))
            for pn, (x, y) in side['pads'].items():
                npads += 1
                g = got.get((ref, pn, w))
                if g is None or abs(g[0] - x) > 0.0000051 or abs(g[1] - y) > 0.0000051:
                    nbad += 1
                    fail('AsarX3Place_R1 %s %s-%s: script %s, parts.json (%.6f, %.6f)' % (w, ref, pn, g, x, y))
        n = len(prt['from']['pads'])
        if "n := NPadsOf('%s');\n    If n <> %d Then" % (ref, n) not in s:
            fail('AsarX3Place_R1: pad-count guard for %s (%d) missing' % (ref, n))
        pl = re.search(r"Place\('%s', ([\d.]+), '([^']+)', '([^']+)', ([\d.]+), ([\d.]+), ([\d.]+), ([\d.]+)\);" % ref, s)
        if not pl:
            fail('AsarX3Place_R1: Place line for %s missing' % ref)
            continue
        if abs(float(pl.group(1)) - prt['to']['rot']) > 0.01 or pl.group(2) != prt['anchor'] or pl.group(3) != prt['check_pad']:
            fail('AsarX3Place_R1: Place %s rotation / anchor / check pad differ from parts.json' % ref)
        for k, pn in ((4, pl.group(2)), (6, pl.group(3))):
            x, y = prt['to']['pads'][pn]
            if abs(float(pl.group(k)) - x) > 0.0000051 or abs(float(pl.group(k + 1)) - y) > 0.0000051:
                fail('AsarX3Place_R1: Place %s pad %s target off parts.json' % (ref, pn))
    x3 = parts['X3']
    for tag, rot, (ox, oy) in (('FROM', x3['from']['rot'], x3['origin_from']), ('TO', x3['to']['rot'], x3['origin_to'])):
        ca_ = re.findall(r"CompAt\('X3', 'DM3D-SF', %d, ([\d.]+), ([\d.]+), 0\.002\)" % rot, s)
        if not ca_ or any(abs(float(gx) - ox) > 1e-5 or abs(float(gy) - oy) > 1e-5 for gx, gy in ca_):
            fail('AsarX3Place_R1: X3 %s origin / rotation guard differs from parts.json (%s)' % (tag, ca_))
    cb = json.load(open(os.path.join(HERE, 'comps_base.json')))['mech']['X3']['bodies'][0]
    ca = json.load(open(os.path.join(HERE, 'comps_after.json')))['mech']['X3']['bodies'][0]
    for tag, b in (('FROM', cb), ('TO', ca)):
        pat = "Bodies('X3', nm, %.6f, %.6f, %.6f, %.6f);" % tuple(b)
        m = re.findall(r"Bodies\('X3', nm, ([\d.]+), ([\d.]+), ([\d.]+), ([\d.]+)\);", s)
        if not any(max(abs(float(a) - c) for a, c in zip(g, b)) < 0.0005 for g in m):
            fail('AsarX3Place_R1: X3 %s body box %s missing (%s)' % (tag, b, pat))
    vm = parts['R80']['via_move']
    for x, y, want in ((vm['x'], vm['y'], 1), (vm['x'], vm['to_y'], 0), (vm['x'], vm['to_y'], 1), (vm['x'], vm['y'], 0)):
        if 'If LasersAt(%.4f, %.4f) <> %d Then' % (x, y, want) not in s:
            fail('AsarX3Place_R1: R80 laser check (%.4f, %.4f) <> %d missing' % (x, y, want))
    if 'V.Y := V.Y + MMsToCoord(%.4f);' % vm['dy'] not in s:
        fail('AsarX3Place_R1: R80 laser modify by %.4f missing' % vm['dy'])
    if s.count('PCBServer.PreProcess') != 1 or s.count('PCBServer.PostProcess') != 1:
        fail('AsarX3Place_R1: PreProcess/PostProcess count')
    if s.count('V.BeginModify') != 1 or s.count('V.EndModify') != 1:
        fail('AsarX3Place_R1: via modify count')
    if len(checks) != npads:
        fail('AsarX3Place_R1 has %d Check lines, parts.json has %d pad positions' % (len(checks), npads))
    print('  placement script vs parts.json: %d parts, %d FROM/TO pad checks, %d differ; Place lines %d; body boxes FROM %s '
          'TO %s; R80 laser 4 checks + 1 modify' % (len(parts), len(checks), nbad,
                                                    len(re.findall(r"^\s*Place\('", s, re.M)), cb, ca))

    # keep-out script vs keepouts.json
    ko = json.load(open(os.path.join(HERE, 'keepouts.json')))
    s = srcs['AsarX3Keepout_R1.pas']
    kl = re.findall(r"If k = (\d+) Then Begin Result := '([^']+)'; x0 := ([\d.]+); y0 := ([\d.]+); x1 := ([\d.]+); "
                    r"y1 := ([\d.]+); End;", s)
    want_k = [(str(i), k['name']) + tuple('%.6f' % v for v in k['box']) for i, k in enumerate(ko['keepouts'], 1)]
    got_k = [(i, n, '%.6f' % float(a), '%.6f' % float(b), '%.6f' % float(c), '%.6f' % float(d)) for i, n, a, b, c, d in kl]
    if want_k != got_k:
        fail('keep-out boxes differ from keepouts.json: %s vs %s' % (got_k, want_k))
    nk = len(ko['keepouts'])
    for pat in ('F.Layer := eBottomLayer;', 'F.IsKeepout := True;', 'For k := 1 To %d Do' % nk,
                "If O.Component.Name.Text = 'X3' Then own := True;", 'If F.IsKeepout And (F.Layer = eBottomLayer) Then',
                'lim := 0.0895 + r;'):
        if pat not in s:
            fail('AsarX3Keepout_R1: "%s" missing' % pat)
    if s.count('PCBServer.PreProcess') != 1 or s.count('PCBServer.PostProcess') != 1:
        fail('AsarX3Keepout_R1: PreProcess/PostProcess count')
    if s.count('Brd.AddPCBObject(F);') != 1:
        fail('AsarX3Keepout_R1: AddPCBObject count')
    print('  keep-out script vs keepouts.json: %d boxes %s; Bottom, IsKeepout, X3 own-pad exemption present' % (
        len(kl), 'equal' if want_k == got_k else 'DIFFER'))
    print('\nPAS CHECK: %s (%d failures)' % ('PASS' if not FAILS else 'FAIL', len(FAILS)))
    sys.exit(1 if FAILS else 0)


if __name__ == '__main__':
    main()
