"""Static check of the three generated mount_fix DelphiScripts (read-only).

    python -B pas_check.py              (exit 0 = PASS)
    python -B pas_check.py --control    (seeds 4 defects in memory: must FAIL, exit 1)

1. Identifiers: every identifier in AsarMountPlace.pas, FeatherCopper_MountFix.pas and AsarMountSilk.pas is either
   declared in that file (routine, parameter, Var) or a Pascal keyword, or appears in the PROVEN corpus (scripts that
   ran on this board): AsarC11Place, AsarLtcPlace3, AsarLedDots, AsarLedLabels, FeatherCopper_NpthFix, AsarNpthRules,
   AsarRebuildConn, FeatherSilk4, FeatherSilkFix4, AsarX1Clean -- the Rev_1/tools copies (Rev 1 copy of
   Rev_2/tools/route/mount_fix/pas_check.py, made by work/port_emit.py: Rev_1 guards, Rev 1 corpus with
   AsarRebuildConn.pas for Rev 2's AsarSeriesRConn.pas, control seeds a Rev_2 guard). Member names (after a '.') must appear as member names
   in the corpus. An undeclared name halts DelphiScript before any Try/Except, so this is a hard gate.
2. Scopes: no case-insensitive duplicate among a routine's parameters + locals, no local/parameter that shadows a
   global or a routine name of the same file, no Pascal-reserved word ('Near' etc.) used as a name.
3. Content: Rev_1 guards (DM_FullPath and Brd.FileName) and no Rev_2; copper script = plan.json (every V/T line and
   every removal condition, numerically), no part moves in it; placement script = parts.json (every FROM/TO pad);
   silk script = silk.json (every op and every owned primitive, old and new)."""
import json
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
TOOLS = os.path.normpath(os.path.join(HERE, '..', '..'))
GEN = ['AsarMountPlace.pas', 'FeatherCopper_MountFix.pas', 'AsarMountSilk.pas']
CORPUS = ['AsarC11Place.pas', 'AsarLtcPlace3.pas', 'AsarLedDots.pas', 'AsarLedLabels.pas', 'FeatherCopper_NpthFix.pas',
          'AsarNpthRules.pas', 'AsarRebuildConn.pas', 'FeatherSilk4.pas', 'FeatherSilkFix4.pas', 'AsarX1Clean.pas']
KEYWORDS = set('''and array begin case const div do downto else end except exit file finally for function if in
inherited is mod nil not of or procedure program record repeat result set shl shr string then to try type until
uses var while with xor true false integer double boolean real'''.split())
RESERVED_AS_NAME = KEYWORDS | {'near', 'far', 'label', 'goto', 'object', 'class', 'unit', 'interface',
                               'implementation', 'property', 'raise', 'on', 'as', 'at', 'out'}
GUARD = r"\Rev_1\Asar_feather.PrjPcb\asar_feather.PcbDoc"
LAYER = {'Top Layer': 'eTopLayer', 'Bottom Layer': 'eBottomLayer', 'L2-GND': 'eMidLayer3', 'L3-SIG': 'eMidLayer1',
         'L4-SIG': 'eMidLayer2', 'L5-VCC3V3': 'eMidLayer4'}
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
            j = n if j < 0 else j
            i = j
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
    """(bare, member) identifier sets; member = preceded by a '.'."""
    bare, member = set(), set()
    for m in re.finditer(r'(\.\s*)?\b([A-Za-z_]\w*)\b', code):
        name = m.group(2)
        if re.fullmatch(r'\d', name[0]):
            continue
        (member if m.group(1) else bare).add(name.lower())
    return bare, member


def routines(code):
    """[(name, params, locals, body)] plus globals; simple top-level parse of this generator's output."""
    heads = list(re.finditer(r'(?im)^\s*(function|procedure)\s+([A-Za-z_]\w*)\s*(\(([^)]*)\))?', code))
    glob_end = heads[0].start() if heads else len(code)
    globs = decl_names(code[:glob_end])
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
        head_part = chunk[:bm.start()] if bm else chunk
        locs = decl_names(head_part)
        out.append((h.group(2), params, locs, chunk[bm.start():] if bm else ''))
    return globs, out


def decl_names(txt):
    names = []
    m = re.search(r'(?is)\bvar\b(.*)', txt)
    if not m:
        return names
    for line in m.group(1).split(';'):
        if ':' in line and ':=' not in line:
            lhs = line.split(':')[0]
            names += [p.strip() for p in lhs.split(',') if re.fullmatch(r'\s*[A-Za-z_]\w*\s*', p)]
    return names


def main():
    corpus_bare, corpus_member = set(), set()
    for f in CORPUS:
        b, mbr = idents(strip(open(os.path.join(TOOLS, f), encoding='latin1').read()))
        corpus_bare |= b
        corpus_member |= mbr
    print('== corpus: %d proven scripts, %d bare / %d member identifiers' % (len(CORPUS), len(corpus_bare),
                                                                             len(corpus_member)))
    srcs = {}
    for f in GEN:
        raw = open(os.path.join(TOOLS, f), 'rb').read()
        if b'\r' in raw:
            fail('%s has CR bytes (expected LF only, as written)' % f)
        srcs[f] = raw.decode('latin1')
    if '--control' in sys.argv:
        # CONTROL: seeded defects the checker must catch (undeclared name, unknown member, case clash, Rev_2 guard)
        print('== CONTROL run: 4 seeded defects, expect FAIL with >= 4 failures')
        srcs['AsarMountPlace.pas'] = srcs['AsarMountPlace.pas'].replace('NBad := NBad + 1;', 'NBadd := NBad + 1;', 1)
        srcs['AsarMountSilk.pas'] = srcs['AsarMountSilk.pas'].replace('O.XCenter', 'O.XCentre', 1)
        srcs['AsarMountSilk.pas'] = srcs['AsarMountSilk.pas'].replace('    ax, ay, bx, by : Double;',
                                                                      '    ax, ay, bx, by : Double;\n    c : Integer;', 1)
        srcs['FeatherCopper_MountFix.pas'] = srcs['FeatherCopper_MountFix.pas'].replace(r"\Rev_1\Asar", r"\Rev_2\Asar", 1)
        prj = os.path.join(TOOLS, f[:-4] + '.PrjScr')
        if not os.path.exists(prj) or ('DocumentPath=' + f) not in open(prj).read():
            fail('%s: PrjScr missing or does not point at the .pas' % f)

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
        unknown = sorted(n for n in bare - KEYWORDS - declared - {'_s_'} if n not in corpus_bare and
                         n not in corpus_member)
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
        if unknown:
            fail('%s: identifiers neither declared nor in the proven corpus: %s' % (f, unknown))
        if unknown_m:
            fail('%s: member names not used in the proven corpus: %s' % (f, unknown_m))
        print('  %-28s %d routines, %d globals, %d params+locals; %d bare + %d member identifiers, unknown %d/%d'
              % (f, len(rts), len(globs), nd, len(bare), len(member), len(unknown), len(unknown_m)))
        # Begin/End balance (Begin + Try + Case open; End closes)
        toks = re.findall(r'\b(begin|try|case|end)\b', code, flags=re.I)
        opens = sum(1 for t in toks if t.lower() in ('begin', 'try', 'case'))
        ends = sum(1 for t in toks if t.lower() == 'end')
        if opens != ends:
            fail('%s: %d Begin/Try/Case vs %d End' % (f, opens, ends))
        # every routine starts the board guard before touching anything (entry routines only)

    print('\n== 3. content')
    for f in GEN:
        s = srcs[f]
        if 'Rev_2' in s:
            fail('%s mentions Rev_2' % f)
        n_dm = s.count("Pos('%s', Doc.DM_FullPath) = 0" % GUARD)
        n_fn = s.count("Pos('%s', Brd.FileName) = 0" % GUARD)
        print('  %-28s guards: DM_FullPath %d, Brd.FileName %d' % (f, n_dm, n_fn))
        if n_dm != 1:
            fail('%s: DM_FullPath Rev_1 guard count %d' % (f, n_dm))
        if f != 'FeatherCopper_MountFix.pas' and n_fn != 1:
            fail('%s: Brd.FileName Rev_1 guard count %d' % (f, n_fn))
        for kw in ('PreProcess', 'PostProcess'):
            if f != 'FeatherCopper_MountFix.pas' and s.count('PCBServer.' + kw) != 1:
                fail('%s: PCBServer.%s count %d' % (f, kw, s.count('PCBServer.' + kw)))

    # copper script vs plan.json
    plan = json.load(open(os.path.join(HERE, 'plan.json')))
    s = srcs['FeatherCopper_MountFix.pas']
    vl = re.findall(r'^\s*V\(N, ([-\d.]+), ([-\d.]+), ([-\d.]+), ([-\d.]+), (\w+), (\w+)\);', s, re.M)
    tl = re.findall(r'^\s*T\(N, (\w+), ([-\d.]+), ([-\d.]+), ([-\d.]+), ([-\d.]+), ([-\d.]+)\);', s, re.M)
    print('  copper: %d V lines, %d T lines, %d Kill.Add(K), %d hit := True (plan add %d/%d, remove %d/%d)'
          % (len(vl), len(tl), s.count('Kill.Add(K)'), s.count('hit := True'), len(plan['vias']),
             len(plan['tracks']), len(plan['remove']), len(plan['remove_vias'])))
    if (len(vl), len(tl), s.count('Kill.Add(K)'), s.count('hit := True')) != (37, 52, 82, 42):
        fail('copper script counts are not 37 V / 52 T / 82 track removals / 42 via removals')
    if (len(plan['vias']), len(plan['tracks']), len(plan['remove']), len(plan['remove_vias'])) != (37, 52, 82, 42):
        fail('plan.json counts changed')
    if re.search(r'\bCm\.|\.Rotation\b|GetPcbComponentByRefDes|C\.X :=|C\.Layer :=', s):
        fail('copper script contains a part move')
    if 'Moved 0 parts' not in s or "If Kill.Count <> 82 Then" not in s or "If KillV.Count <> 42 Then" not in s:
        fail('copper script: removal count guards or the 0-moves message missing')
    span_layers = {}

    def r4(v):
        return '%.4f' % v
    want_v = sorted((r4(v['x']), r4(v['y']), r4(v['size']), r4(v['hole']), LAYER[v['from']], LAYER[v['to']])
                    for v in plan['vias'])
    got_v = sorted(tuple(x) for x in vl)
    # emit_copper orders the span low/high by its own map; compare as unordered layer pairs
    nv = lambda t: (t[0], t[1], t[2], t[3], tuple(sorted(t[4:])))
    if sorted(map(nv, want_v)) != sorted(map(nv, got_v)):
        fail('copper script vias differ from plan.json add_vias')
    want_t = sorted(tuple(sorted([(r4(t['x1']), r4(t['y1'])), (r4(t['x2']), r4(t['y2']))])) + (LAYER[t['layer']], r4(t['w']))
                    for t in plan['tracks'])
    got_t = sorted(tuple(sorted([(x1, y1), (x2, y2)])) + (lay, w) for lay, w, x1, y1, x2, y2 in tl)
    if want_t != got_t:
        fail('copper script tracks differ from plan.json add_tracks')
    rem_lines = re.findall(r"If \(nm = '([^']*)'\) And \(K\.Layer = (\w+)\) And \(Abs\(tw - ([\d.]+)\) < 0\.002\) And "
                           r"\(\(\(Abs\(x - ([\d.]+)\) < 0\.002\) And \(Abs\(y - ([\d.]+)\) < 0\.002\) And "
                           r"\(Abs\(x2 - ([\d.]+)\) < 0\.002\) And \(Abs\(y2 - ([\d.]+)\) < 0\.002\)\)", s)
    want_r = sorted((r['net'], LAYER[r['layer']], r4(r['w'])) + tuple(sorted([(r4(r['x1']), r4(r['y1'])),
                                                                                  (r4(r['x2']), r4(r['y2']))]))
                    for r in plan['remove'])
    got_r = sorted((n, lay, w) + tuple(sorted([(a, b), (c, d)])) for n, lay, w, a, b, c, d in rem_lines)
    if want_r != got_r:
        fail('copper script track removals differ from plan.json remove (%d parsed)' % len(rem_lines))
    rv_lines = re.findall(r"If \(nm = '([^']*)'\) And \(Abs\(tw - ([\d.]+)\) < 0\.002\) And \(Abs\(x - ([\d.]+)\) < 0\.002\) "
                          r"And \(Abs\(y - ([\d.]+)\) < 0\.002\) And \(KV\.LowLayer = (\w+)\) And \(KV\.HighLayer = (\w+)\)", s)
    want_rv = sorted((v['net'], r4(v['hole']), r4(v['x']), r4(v['y']), tuple(sorted([LAYER[v['span'][0]], LAYER[v['span'][-1]]])))
                     for v in plan['remove_vias'])
    got_rv = sorted((n, h, x, y, tuple(sorted([lo, hi]))) for n, h, x, y, lo, hi in rv_lines)
    if want_rv != got_rv:
        fail('copper script via removals differ from plan.json remove_vias (%d parsed)' % len(rv_lines))
    print('  copper script vs plan.json: vias %s, tracks %s, track removals %s, via removals %s' % (
        'equal' if sorted(map(nv, want_v)) == sorted(map(nv, got_v)) else 'DIFFER', 'equal' if want_t == got_t else 'DIFFER',
        'equal' if want_r == got_r else 'DIFFER', 'equal' if want_rv == got_rv else 'DIFFER'))

    # placement script vs parts.json
    parts = json.load(open(os.path.join(HERE, 'parts.json')))
    s = srcs['AsarMountPlace.pas']
    checks = re.findall(r"Check\('([^']+)', '([^']+)', ([\d.]+), ([\d.]+), (True|False), '(FROM|TO)'\);", s)
    got = {(d, p, w): (float(x), float(y), b == 'True') for d, p, x, y, b, w in checks}
    nbad = 0
    npads = 0
    for prt in parts:
        for w, side in (('FROM', prt['from']), ('TO', prt['to'])):
            bot = side['layer'].lower().startswith('bottom')
            for pn, (x, y) in side['pads'].items():
                npads += 1
                g = got.get((prt['ref'], pn, w))
                if g is None or abs(g[0] - x) > 0.00051 or abs(g[1] - y) > 0.00051 or g[2] != bot:
                    nbad += 1
                    fail('AsarMountPlace %s %s-%s: script %s, parts.json (%.4f, %.4f, bottom=%s)' % (w, prt['ref'], pn, g, x, y, bot))
        if not re.search(r"NeedSide\('%s', %s, %d\);" % (prt['ref'], 'True' if prt['from']['layer'].lower().startswith('bottom') else 'False',
                                                         len(prt['from']['pads'])), s):
            fail('AsarMountPlace: NeedSide line for %s missing or wrong' % prt['ref'])
        pl = re.search(r"Place\('%s', (True|False), ([\d.]+), '([^']+)', '([^']+)', ([\d.]+), ([\d.]+), ([\d.]+), ([\d.]+)\);"
                       % prt['ref'], s)
        if not pl:
            fail('AsarMountPlace: Place line for %s missing' % prt['ref'])
            continue
        tob, rot, p1, p2 = pl.group(1) == 'True', float(pl.group(2)), pl.group(3), pl.group(4)
        if tob != prt['to']['layer'].lower().startswith('bottom') or abs(rot - prt['to']['rot']) > 0.01:
            fail('AsarMountPlace: Place %s side/rotation differ from parts.json' % prt['ref'])
        for k, pn in ((5, p1), (7, p2)):
            x, y = prt['to']['pads'][pn]
            if abs(float(pl.group(k)) - x) > 0.00051 or abs(float(pl.group(k + 1)) - y) > 0.00051:
                fail('AsarMountPlace: Place %s anchor %s off parts.json' % (prt['ref'], pn))
        if prt.get('NameOn') or prt.get('CommentOn'):
            fail('parts.json asks NameOn/CommentOn True for %s; the script sets False' % prt['ref'])
    if len(checks) != npads:
        fail('AsarMountPlace has %d Check lines, parts.json has %d pad positions' % (len(checks), npads))
    print('  placement script vs parts.json: %d parts, %d FROM/TO pad checks, %d differ; Place lines %d'
          % (len(parts), len(checks), nbad, len(re.findall(r"^\s*Place\('", s, re.M))))

    # silk script vs silk.json
    silk = json.load(open(os.path.join(HERE, 'silk.json')))
    ops = [e for e in silk if e['op'] == 'move' and e['owner'] is None]
    owned = [e for e in silk if e['op'] == 'move' and e['owner'] is not None]
    others = [e for e in silk if e['op'] != 'move']
    s = srcs['AsarMountSilk.pas']
    ok = True
    for op in ops:
        if op['kind'] != 'text' or op.get('applied_by') != 'AsarMountSilk':
            ok = False
            fail('silk.json free op is not a text applied by AsarMountSilk: %s' % op)
            continue
        o, nw = op['old'], op['new']
        for tag, g in (('old', o), ('new', nw)):
            pat = "FreeTexts('%s', %.4f, %.4f, %.4f, %.4f, %.1f)" % (o['text'], g['x'], g['y'], o['h'], o['stroke'], o['rot'])
            if pat not in s:
                ok = False
                fail('AsarMountSilk: %s %s position missing (%s)' % (o['text'], tag, pat))
        if (nw['h'], nw['stroke'], nw['rot'], nw['text']) != (o['h'], o['stroke'], o['rot'], o['text']):
            fail('silk.json op %s changes more than the position; the script only moves it' % o['text'])
        if ('XLocation := Brd.XOrigin + MMsToCoord(%.4f)' % nw['x']) not in s or \
                ('YLocation := Brd.YOrigin + MMsToCoord(%.4f)' % nw['y']) not in s:
            ok = False
            fail('AsarMountSilk: %s new XLocation/YLocation write missing' % o['text'])
    for e in owned:
        if not e.get('applied_by', '').startswith('AsarMountPlace'):
            fail('silk.json owned %s %s not marked as moved by AsarMountPlace' % (e['owner'], e['kind']))
        for tag in ('old', 'new'):
            g = e[tag]
            if e['kind'] == 'arc':
                pat = "OwnedArcs('%s', %.4f, %.4f, %.4f, %.4f), %d" % (e['owner'], g['x'], g['y'], g['r'], g['w'],
                                                                      1 if tag == 'new' else 0)
            else:
                pat = "OwnedTracks('%s', %.4f, %.4f, %.4f, %.4f, %.4f), %d" % (e['owner'], g['x1'], g['y1'], g['x2'],
                                                                             g['y2'], g['w'], 1 if tag == 'new' else 0)
            if pat not in s:
                ok = False
                fail('AsarMountSilk: owned %s %s %s check missing (%s)' % (e['owner'], e['kind'], tag, pat))
    if s.count('Found.BeginModify') != len(ops) or s.count('Found.EndModify') != len(ops):
        fail('AsarMountSilk: BeginModify/EndModify count differs from silk ops')
    n_owned = len(re.findall(r'Want\(Owned', s))
    if n_owned != 2 * len(owned):
        fail('AsarMountSilk: %d owned checks, silk.json has %d owned primitives (want 2 each)' % (n_owned, len(owned)))
    print('  silk script vs silk.json: %d scripted op(s), %d owned primitives (old + new each, %d Want lines), '
          '%d no-op notes: %s' % (len(ops), len(owned), n_owned, len(others), 'all present' if ok else 'DIFFER'))
    print('\nPAS CHECK: %s (%d failures)' % ('PASS' if not FAILS else 'FAIL', len(FAILS)))
    sys.exit(1 if FAILS else 0)


if __name__ == '__main__':
    main()
