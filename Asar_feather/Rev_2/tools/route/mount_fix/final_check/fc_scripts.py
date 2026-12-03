"""Independent review of the three mount_fix DelphiScripts on both revisions (read-only outside this folder).

    python -B fc_scripts.py          -> fc_scripts.txt (tee)

1. FeatherCopper_MountFix.pas: re-emitted here with the project's own tools/emit_copper.py (its HERE redirected into
   final_check/regen_<rev>/), then diffed line by line against the shipped script; every Kill/KillV/V/T line is also
   parsed and compared with plan.json (net, layer id, width, ends, via span) through emit_copper's LAYER table and the
   Board6 layer names of the saved PcbDoc.
2. AsarMountPlace.pas: every NeedSide/Check/Place call parsed and compared with parts.json (side, pad count, FROM/TO
   pad, rotation, orientation pads); guard strings per revision.
3. AsarMountSilk.pas: every Want(...) parsed against silk.json, FreeTexts guard values against the raw board text.
4. Identifiers: every identifier used in the three scripts must be declared in the script itself, be a DelphiScript
   keyword/builtin, or appear in the proven scripts named in the task (AsarC11Place, AsarLtcPlace3, AsarLedDots,
   AsarLedLabels, FeatherCopper_NpthFix); identifiers found only in the wider corpus used by pas_check are listed.
5. .PrjScr files, line endings, non-ASCII bytes, Rev_1 vs Rev_2 differences.
"""
# 2026-12-02 privacy fix (public repository): the local absolute paths are computed at run time, not written.
import os as _os
_ASAR = _os.path.abspath(_os.path.join(_os.path.dirname(_os.path.abspath(__file__)), '..', '..', '..', '..', '..')).replace(chr(92), '/') + '/'   # Asar_feather/
import collections
import difflib
import importlib.util
import json
import os
import re
import sys

sys.dont_write_bytecode = True
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import fc_raw  # noqa: E402

BASE = _ASAR
FAIL, NOTE = [], []


def fail(m):
    FAIL.append(m)
    print('  FAIL', m)


def note(m):
    NOTE.append(m)
    print('  NOTE', m)


def strip_pas(src):
    """remove { } comments, // comments and string literals (kept as '')"""
    out, i, n = [], 0, len(src)
    while i < n:
        c = src[i]
        if c == '{':
            j = src.find('}', i)
            i = j + 1
            out.append(' ')
            continue
        if src.startswith('//', i):
            j = src.find('\n', i)
            i = n if j < 0 else j
            continue
        if c == "'":
            j = i + 1
            while True:
                k = src.find("'", j)
                if k + 1 < n and src[k + 1] == "'":
                    j = k + 2
                    continue
                break
            out.append("''")
            i = k + 1
            continue
        out.append(c)
        i += 1
    return ''.join(out)


def idents(src):
    return re.findall(r'[A-Za-z_][A-Za-z0-9_]*', strip_pas(src))


KEYWORDS = set('''begin end var function procedure if then else while do for to downto repeat until and or not xor div mod
result exit nil true false string integer double boolean array of const try except finally with case break continue
in shl shr'''.split())


def declared(src):
    s = strip_pas(src)
    d = set()
    for m in re.finditer(r'(?is)\b(?:procedure|function)\s+([A-Za-z_]\w*)\s*(\(([^)]*)\))?', s):
        d.add(m.group(1).lower())
        if m.group(3):
            for part in m.group(3).split(';'):
                names = part.split(':')[0].replace('Var ', '').replace('var ', '')
                for nm in names.split(','):
                    nm = nm.strip()
                    if nm:
                        d.add(nm.lower().split()[-1])
    for m in re.finditer(r'(?is)\bvar\b(.*?)\bbegin\b', s):
        for line in m.group(1).split(';'):
            if ':' in line:
                for nm in line.split(':')[0].split(','):
                    nm = nm.strip()
                    if re.match(r'^[A-Za-z_]\w*$', nm):
                        d.add(nm.lower())
    return d


def load_emit(rev, outdir):
    p = BASE + rev + '/tools/emit_copper.py'
    spec = importlib.util.spec_from_file_location('emit_copper_' + rev, p)
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    m.HERE = outdir
    return m


for rev in ('Rev_2', 'Rev_1'):
    T = BASE + rev + '/tools/'
    MF = T + 'route/mount_fix/'
    print('\n==================== %s' % rev)
    plan = json.load(open(MF + 'plan.json'))
    parts = json.load(open(MF + 'parts.json'))
    silk = json.load(open(MF + 'silk.json'))
    raw = fc_raw.decode(BASE + rev + '/Asar_feather.PrjPcb/asar_feather.PcbDoc')
    guard = '\\%s\\Asar_feather.PrjPcb\\asar_feather.PcbDoc' % rev
    other = '\\%s\\' % ('Rev_1' if rev == 'Rev_2' else 'Rev_2')
    src = {n: open(T + n + '.pas', 'rb').read() for n in ('AsarMountPlace', 'FeatherCopper_MountFix', 'AsarMountSilk')}
    for n, b in src.items():
        crlf = b.count(b'\r\n')
        nonascii = sum(1 for x in b if x > 127)
        txt = b.decode('latin1')
        g = txt.count(guard)
        o = txt.count(other)
        print('  %-24s %6d bytes, CRLF %d, non-ASCII %d, guard %s x%d, other-rev paths %d' % (n, len(b), crlf, nonascii, guard, g, o))
        if nonascii:
            fail('%s %s has non-ASCII bytes' % (rev, n))
        if o:
            fail('%s %s mentions the other revision path %s' % (rev, n, other))
        need = 1 if n == 'FeatherCopper_MountFix' else 2
        if g < need:
            fail('%s %s: board guard %s found %d times (want >= %d)' % (rev, n, guard, g, need))
        pj = open(T + n + '.PrjScr', 'rb').read().decode('latin1')
        m = re.search(r'DocumentPath=(.*)', pj)
        ok = m and m.group(1).strip() == n + '.pas'
        print('  %-24s .PrjScr -> %s %s' % (n, m.group(1).strip() if m else None, 'OK' if ok else 'WRONG'))
        if not ok:
            fail('%s %s.PrjScr does not point at %s.pas' % (rev, n, n))
        for mm in re.finditer(r"Pos\('([^']*)', (Doc\.DM_FullPath|Brd\.FileName)\)", txt):
            if mm.group(1) != guard and not mm.group(1).endswith(guard):
                fail('%s %s guard string %r' % (rev, n, mm.group(1)))
    # ---------------------------------------------------------------- 1. copper: re-emit with the project's emitter
    print('\n  [copper] re-emit with %s/tools/emit_copper.py' % rev)
    outdir = os.path.join(HERE, 'regen_' + rev)
    os.makedirs(outdir, exist_ok=True)
    em = load_emit(rev, outdir)
    sys.argv = ['emit_copper.py', MF + 'plan.json', 'MountFix']
    import io
    import contextlib
    with contextlib.redirect_stdout(io.StringIO()):
        em.main()
    gen = open(os.path.join(outdir, 'FeatherCopper_MountFix.pas'), encoding='latin1').read().split('\n')
    if rev == 'Rev_2':
        gen = [l.replace('\\Rev_1\\', '\\Rev_2\\') for l in gen]
    ship = src['FeatherCopper_MountFix'].decode('latin1').split('\n')
    # ignore comment-only header lines (between { ... } at the top) for the comparison
    def body(lines):
        s = '\n'.join(lines)
        s = re.sub(r'(?s)\{.*?\}', '', s)
        return [l for l in s.split('\n') if l.strip()]
    d = list(difflib.unified_diff(body(gen), body(ship), lineterm='', n=0))
    print('  code lines (comments removed): emitted %d, shipped %d, differing lines %d' % (len(body(gen)), len(body(ship)), len([x for x in d if x[:1] in '+-' and not x.startswith(('+++', '---'))])))
    for x in d[:20]:
        print('     ' + x)
    if [x for x in d if x[:1] in '+-' and not x.startswith(('+++', '---'))]:
        fail('%s FeatherCopper_MountFix.pas differs from a fresh emit_copper run (beyond the guard)' % rev)
    # parse every line against the plan
    LAY = em.LAYER
    b6 = raw['board6']
    lname = {'eTopLayer': 'Top Layer', 'eBottomLayer': 'Bottom Layer', 'eMidLayer1': b6.get('LAYER2NAME'), 'eMidLayer2': b6.get('LAYER3NAME'),
             'eMidLayer3': b6.get('LAYER4NAME'), 'eMidLayer4': b6.get('LAYER5NAME')}
    for k, v in LAY.items():
        if k in ('Top', 'Bottom'):
            continue
        if lname[v] != k:
            fail('%s emit_copper LAYER %s -> %s, but Board6 names %s %s' % (rev, k, v, v, lname[v]))
    print('  emit_copper LAYER table vs Board6 names: %s' % ', '.join('%s=%s' % (v, lname[v]) for v in sorted(set(LAY.values()))))
    txt = src['FeatherCopper_MountFix'].decode('latin1')
    kills = re.findall(r"If \(nm = '([^']*)'\) And \(K\.Layer = (\w+)\) And \(Abs\(tw - ([\d.]+)\) < 0\.002\) And \(\(\(Abs\(x - ([\d.]+)\) < 0\.002\) And \(Abs\(y - ([\d.]+)\) < 0\.002\) And \(Abs\(x2 - ([\d.]+)\) < 0\.002\) And \(Abs\(y2 - ([\d.]+)\) < 0\.002\)\) Or", txt)
    killv = re.findall(r"If \(nm = '([^']*)'\) And \(Abs\(tw - ([\d.]+)\) < 0\.002\) And \(Abs\(x - ([\d.]+)\) < 0\.002\) And \(Abs\(y - ([\d.]+)\) < 0\.002\) And \(KV\.LowLayer = (\w+)\) And \(KV\.HighLayer = (\w+)\)", txt)
    vs, ts, cur = [], [], None
    for line in txt.split('\n'):
        m = re.match(r"\s*N := NetByName\('([^']*)'\);", line)
        if m:
            cur = m.group(1)
        m = re.match(r'\s*V\(N, ([\d.]+), ([\d.]+), ([\d.]+), ([\d.]+), (\w+), (\w+)\);', line)
        if m:
            vs.append((cur,) + tuple(float(x) for x in m.groups()[:4]) + m.groups()[4:])
        m = re.match(r'\s*T\(N, (\w+), ([\d.]+), ([\d.]+), ([\d.]+), ([\d.]+), ([\d.]+)\);', line)
        if m:
            ts.append((cur, m.group(1)) + tuple(float(x) for x in m.groups()[1:]))
    pk = collections.Counter((r['net'], LAY[r['layer']], round(r['w'], 4), round(r['x1'], 4), round(r['y1'], 4), round(r['x2'], 4), round(r['y2'], 4)) for r in plan['remove'])
    sk = collections.Counter((a, b, round(float(c), 4), round(float(d_), 4), round(float(e), 4), round(float(f), 4), round(float(g), 4)) for a, b, c, d_, e, f, g in kills)
    pv = collections.Counter((r['net'], round(r['hole'], 4), round(r['x'], 4), round(r['y'], 4), LAY[r['span'][0]], LAY[r['span'][-1]]) for r in plan['remove_vias'])
    sv = collections.Counter((a, round(float(b), 4), round(float(c), 4), round(float(d_), 4), e, f) for a, b, c, d_, e, f in killv)
    pV = collections.Counter((v['net'], round(v['x'], 4), round(v['y'], 4), round(v['size'], 4), round(v['hole'], 4), LAY[v['from']], LAY[v['to']]) for v in plan['vias'])
    sV = collections.Counter((a, round(b, 4), round(c, 4), round(d_, 4), round(e, 4), f, g) for a, b, c, d_, e, f, g in vs)
    pT = collections.Counter((t['net'], LAY[t['layer']], round(t['w'], 4), round(t['x1'], 4), round(t['y1'], 4), round(t['x2'], 4), round(t['y2'], 4)) for t in plan['tracks'])
    sT = collections.Counter((a, b, round(c, 4), round(d_, 4), round(e, 4), round(f, 4), round(g, 4)) for a, b, c, d_, e, f, g in ts)
    for nm, A, B in (('track removals', pk, sk), ('via removals', pv, sv), ('new vias', pV, sV), ('new tracks', pT, sT)):
        print('  %-15s plan %3d  script %3d  missing %d  extra %d' % (nm, sum(A.values()), sum(B.values()), sum((A - B).values()), sum((B - A).values())))
        if A != B:
            fail('%s %s: script != plan (%s / %s)' % (rev, nm, list((A - B).elements())[:3], list((B - A).elements())[:3]))
    m = re.search(r'If Kill\.Count <> (\d+) Then', txt)
    m2 = re.search(r'If KillV\.Count <> (\d+) Then', txt)
    print('  guards: Kill.Count <> %s, KillV.Count <> %s; removals happen only after both lists are complete: %s' % (
        m.group(1), m2.group(1), txt.index('KillV.Count <> ') < txt.index('RemovePCBObject')))
    if int(m.group(1)) != len(plan['remove']) or int(m2.group(1)) != len(plan['remove_vias']):
        fail('%s count guards do not match the plan' % rev)
    if not txt.index('KillV.Count <> ') < txt.index('RemovePCBObject'):
        fail('%s copper script removes something before both guards passed' % rev)
    # the first-via guard runs before anything else and before any removal
    gpos = txt.find("this plan''s first via is already on the board")
    if gpos < 0 or gpos > txt.find('Kill := TInterfaceList.Create'):
        fail('%s first-via guard missing or late' % rev)
    # ------------------------------------------------------------------- 2. placement script
    print('\n  [place] AsarMountPlace.pas vs parts.json')
    txt = src['AsarMountPlace'].decode('latin1')
    need = re.findall(r"NeedSide\('(\w+)', (True|False), (\d+)\);", txt)
    chk = re.findall(r"Check\('(\w+)', '(\w+)', ([\d.]+), ([\d.]+), (True|False), '(FROM|TO)'\);", txt)
    plc = re.findall(r"Place\('(\w+)', (True|False), ([\d.]+), '(\w+)', '(\w+)', ([\d.]+), ([\d.]+), ([\d.]+), ([\d.]+)\);", txt)
    P = {p['ref']: p for p in parts}
    rawpads = collections.defaultdict(dict)
    for p in raw['pads']:
        rawpads[p['ref']][p['pad']] = p
    ok = True
    for ref, bot, n in need:
        p = P.get(ref)
        if not p or (bot == 'True') != (p['from']['layer'] == 'Bottom') or int(n) != len(p['from']['pads']) or int(n) != len([q for q in rawpads[ref] if q]):
            fail('%s NeedSide %s %s %s vs plan/board' % (rev, ref, bot, n))
            ok = False
    if sorted(r for r, _, _ in need) != sorted(P):
        fail('%s NeedSide refs %s != parts %s' % (rev, sorted(r for r, _, _ in need), sorted(P)))
    fc = collections.Counter()
    for ref, pn, x, y, bot, what in chk:
        p = P[ref]
        side = p['from' if what == 'FROM' else 'to']
        fc[what] += 1
        X, Y = side['pads'][pn]
        if abs(float(x) - X) > 1e-4 or abs(float(y) - Y) > 1e-4 or (bot == 'True') != (side['layer'] == 'Bottom'):
            fail('%s Check %s-%s %s %s,%s %s vs plan %s,%s %s' % (rev, ref, pn, what, x, y, bot, X, Y, side['layer']))
    want = sum(len(p['from']['pads']) for p in parts)
    print('  NeedSide %d, Check FROM %d, Check TO %d (plan pads %d), Place %d' % (len(need), fc['FROM'], fc['TO'], want, len(plc)))
    if fc['FROM'] != want or fc['TO'] != want:
        fail('%s Check counts FROM %d TO %d, plan pads %d' % (rev, fc['FROM'], fc['TO'], want))
    for ref, tobot, rot, p1, p2, x1, y1, x2, y2 in plc:
        p = P[ref]
        t = p['to']
        e = [(tobot == 'True') == (t['layer'] == 'Bottom'), abs(float(rot) - t['rot']) < 1e-6, [p1, p2] == p['orient_pads'],
             abs(float(x1) - t['pads'][p1][0]) < 1e-4, abs(float(y1) - t['pads'][p1][1]) < 1e-4,
             abs(float(x2) - t['pads'][p2][0]) < 1e-4, abs(float(y2) - t['pads'][p2][1]) < 1e-4]
        if not all(e):
            fail('%s Place %s args %s vs plan' % (rev, ref, (tobot, rot, p1, p2, x1, y1, x2, y2)))
        # orientation pads must distinguish the four quarter turns (and the mirror for flips)
        dx = t['pads'][p2][0] - t['pads'][p1][0]
        dy = t['pads'][p2][1] - t['pads'][p1][1]
        if abs(dx) < 0.01 and abs(dy) < 0.01:
            fail('%s Place %s orientation pads coincide' % (rev, ref))
    # order inside Place: layer first, then rotation, then translate by the anchor pad
    body_place = txt[txt.index('Procedure Place('):txt.index('Procedure PlaceMount;')]
    i_layer = body_place.index('C.Layer := eBottomLayer')
    i_rot = body_place.index('C.Rotation := Rot')
    i_tr = body_place.index('C.X := C.X + MMsToCoord(X1 - ax)')
    print('  Place(): layer set at %d, rotation at %d, anchor translation at %d (chars) -> order %s' % (
        i_layer, i_rot, i_tr, 'OK' if i_layer < i_rot < i_tr else 'WRONG'))
    if not i_layer < i_rot < i_tr:
        fail('%s Place() order is not layer -> rotation -> translate' % rev)
    pm = txt[txt.index('Procedure PlaceMount;'):]
    if not (pm.index('If NBad > 0 Then') < pm.index('PCBServer.PreProcess') < pm.index("Place('")):
        fail('%s PlaceMount changes something before the guard verdict' % rev)
    if 'C.NameOn := False' not in body_place or 'C.CommentOn := False' not in body_place:
        fail('%s Place() does not hide designator/comment' % rev)
    # ------------------------------------------------------------------- 3. silk script
    print('\n  [silk] AsarMountSilk.pas vs silk.json and the raw board')
    txt = src['AsarMountSilk'].decode('latin1')
    arcs = re.findall(r"Want\(OwnedArcs\('(\w+)', ([\d.]+), ([\d.]+), ([\d.]+), ([\d.]+)\), (\d), '", txt)
    trks = re.findall(r"Want\(OwnedTracks\('(\w+)', ([\d.]+), ([\d.]+), ([\d.]+), ([\d.]+), ([\d.]+)\), (\d), '", txt)
    frees = re.findall(r"Want\(FreeTexts\('([^']*)', ([\d.]+), ([\d.]+), ([\d.]+), ([\d.]+), ([\d.]+)\), (\d), '", txt)
    moves = re.findall(r"Found\.(XLocation|YLocation) := Brd\.(XOrigin|YOrigin) \+ MMsToCoord\(([\d.]+)\);", txt)
    exp_a, exp_t = collections.Counter(), collections.Counter()
    for s in silk:
        if s['op'] != 'move' or not s.get('owner'):
            continue
        if s['kind'] == 'arc':
            exp_a[(s['owner'], s['new']['x'], s['new']['y'], s['new']['r'], s['new']['w'], 1)] += 1
            exp_a[(s['owner'], s['old']['x'], s['old']['y'], s['old']['r'], s['old']['w'], 0)] += 1
        else:
            exp_t[(s['owner'], s['new']['x1'], s['new']['y1'], s['new']['x2'], s['new']['y2'], s['new']['w'], 1)] += 1
            exp_t[(s['owner'], s['old']['x1'], s['old']['y1'], s['old']['x2'], s['old']['y2'], s['old']['w'], 0)] += 1
    got_a = collections.Counter((r, float(x), float(y), float(rr), float(w), int(n)) for r, x, y, rr, w, n in arcs)
    got_t = collections.Counter((r, float(a), float(b), float(c), float(d_), float(w), int(n)) for r, a, b, c, d_, w, n in trks)
    print('  owned arcs: plan %d checks, script %d, equal %s; owned tracks: plan %d, script %d, equal %s' % (
        sum(exp_a.values()), sum(got_a.values()), exp_a == got_a, sum(exp_t.values()), sum(got_t.values()), exp_t == got_t))
    if exp_a != got_a or exp_t != got_t:
        fail('%s silk owned-primitive checks differ from silk.json' % rev)
    fx = [s for s in silk if s['op'] == 'move' and s['kind'] == 'text'][0]
    rt = [t for t in raw['texts'] if t['L'] == 33 and t['comp'] is None and t['text'] == fx['old']['text']]
    print('  free texts named %r on Top Overlay in the board: %s' % (fx['old']['text'], [(round(t['x'], 4), round(t['y'], 4), round(t['h'], 4), round(t['stroke'], 4), t['rot']) for t in rt]))
    for txt_, x, y, h, w, r, n in frees:
        print('  FreeTexts guard %r (%s,%s) h %s w %s rot %s want %s' % (txt_, x, y, h, w, r, n))
    old_ok = any(t for t in frees if float(t[1]) == fx['old']['x'] and float(t[2]) == fx['old']['y'] and t[6] == '1' and
                 abs(float(t[3]) - fx['old']['h']) < 1e-6 and abs(float(t[4]) - fx['old']['stroke']) < 1e-6)
    new_ok = any(t for t in frees if float(t[1]) == fx['new']['x'] and float(t[2]) == fx['new']['y'] and t[6] == '0')
    mv = {k: float(v) for k, _, v in moves}
    print('  X1 move target in script %s, plan (%s, %s); old-place guard %s, new-place guard %s' % (mv, fx['new']['x'], fx['new']['y'], old_ok, new_ok))
    if not (old_ok and new_ok and abs(mv.get('XLocation', -1) - fx['new']['x']) < 1e-6 and abs(mv.get('YLocation', -1) - fx['new']['y']) < 1e-6):
        fail('%s silk X1 move/guards do not match silk.json' % rev)
    if len(rt) != 1 or abs(rt[0]['x'] - fx['old']['x']) > 0.005 or abs(rt[0]['y'] - fx['old']['y']) > 0.005 or abs(rt[0]['h'] - fx['old']['h']) > 0.005 or abs(rt[0]['stroke'] - fx['old']['stroke']) > 0.005 or abs(rt[0]['rot']) > 0.01:
        fail('%s free X1 text on the board does not satisfy the FreeTexts guard' % rev)
    ms = txt[txt.index('Procedure MoveMountSilk;'):]
    if not (ms.index('If NBad > 0 Then') < ms.index('PCBServer.PreProcess') < ms.index('Found.BeginModify')):
        fail('%s MoveMountSilk modifies before the guard verdict' % rev)

    # ------------------------------------------------------------------- 4. identifiers
    print('\n  [identifiers] against the proven scripts named in the task')
    proven5 = ['AsarC11Place', 'AsarLtcPlace3', 'AsarLedDots', 'AsarLedLabels', 'FeatherCopper_NpthFix']
    wider = ['AsarNpthRules', 'AsarSeriesRConn', 'AsarRebuildConn', 'FeatherSilk4', 'FeatherSilkFix4', 'AsarX1Clean']
    corpus5, corpusW = set(), set()
    for nm in proven5:
        p_ = T + nm + '.pas'
        if not os.path.exists(p_):
            p_ = BASE + 'Rev_2/tools/' + nm + '.pas'
        corpus5 |= {w.lower() for w in idents(open(p_, encoding='latin1').read())}
    for nm in wider:
        for r_ in (rev, 'Rev_2', 'Rev_1'):
            p_ = BASE + r_ + '/tools/' + nm + '.pas'
            if os.path.exists(p_):
                corpusW |= {w.lower() for w in idents(open(p_, encoding='latin1').read())}
                break
    for n, b in src.items():
        s = b.decode('latin1')
        dec = declared(s)
        used = collections.Counter(w.lower() for w in idents(s))
        unknown = sorted(w for w in used if w not in dec and w not in KEYWORDS and w not in corpus5)
        only_wide = [w for w in unknown if w in corpusW]
        missing = [w for w in unknown if w not in corpusW]
        print('  %-24s identifiers %d, declared %d, not in the 5 proven scripts: %s' % (n, len(used), len(dec), unknown or '-'))
        if only_wide:
            note('%s %s uses API names found only in the wider corpus (%s), not in the 5 scripts the task names: %s' % (
                rev, n, ', '.join(wider), only_wide))
        if missing:
            fail('%s %s uses identifiers found in no proven script and not declared: %s' % (rev, n, missing))

# ---------------------------------------------------------------- 5. Rev_1 vs Rev_2 scripts
print('\n==================== Rev_1 vs Rev_2 scripts (guard/path normalised)')
for n in ('AsarMountPlace', 'FeatherCopper_MountFix', 'AsarMountSilk'):
    a = open(BASE + 'Rev_2/tools/' + n + '.pas', encoding='latin1').read().replace('Rev_2', 'Rev_X').replace('AsarSeriesRConn', 'RCONN')
    b = open(BASE + 'Rev_1/tools/' + n + '.pas', encoding='latin1').read().replace('Rev_1', 'Rev_X').replace('AsarRebuildConn', 'RCONN')
    a2 = [l for l in re.sub(r'(?s)\{.*?\}', '', a).split('\n') if l.strip()]
    b2 = [l for l in re.sub(r'(?s)\{.*?\}', '', b).split('\n') if l.strip()]
    d = [x for x in difflib.unified_diff(a2, b2, lineterm='', n=0) if x[:1] in '+-' and not x.startswith(('+++', '---'))]
    print('  %-24s code lines differing after normalisation: %d' % (n, len(d)))
    for x in d[:6]:
        print('     ' + x)
    if d:
        note('Rev_1/Rev_2 %s differ in %d code lines beyond the guard' % (n, len(d)))

print('\n=== fc_scripts: %d FAIL, %d NOTE' % (len(FAIL), len(NOTE)))
for f in FAIL:
    print('  FAIL', f)
for n_ in NOTE:
    print('  NOTE', n_)
