"""Static check of the three generated x3_rot DelphiScripts (read-only; the mount_fix pas_check.py method).

    python -B pas_check_x3.py              (exit 0 = PASS)
    python -B pas_check_x3.py --control    (seeds 10 defects in memory: must FAIL, exit 1)

1. Identifiers: every identifier in AsarX3Place_R3.pas, FeatherCopper_X3Rot_R3.pas and AsarX3Keepout_R3.pas is
   declared in that file (routine, parameter, Var), a Pascal keyword, or appears in the PROVEN corpus: the scripts that
   ran on this board (mount_fix's corpus plus AsarMountPlace, FeatherCopper_MountFix, AsarMountSilk, AsarSeriesRBodies)
   and the two Fab B Rev 2 X3 scripts that ran on Fab B in the same Altium (FabB_X3Place, FabB_X3Keepout2: the
   Chr(92) TargetPath/GuardBoard pattern, CompAt, the keep-out fill). Member names (after a '.') must appear as member
   names in the corpus. An undeclared name halts DelphiScript before any Try/Except, so this is a hard gate.
   Signatures (review F1, 2026-12-06): every Var parameter type must be one the corpus passes by Var (double,
   boolean, string), never an interface; a function result must be a type the corpus returns, or an IPCB_ interface
   (the corpus returns six kinds: Pad, Arc, Component, Net, Board, Track; Nil-on-miss finders).
2. Scopes: no case-insensitive duplicate among a routine's parameters + locals, no local/parameter shadowing a global
   or a routine of the same file, no Pascal-reserved word as a name; Begin/Try/Case vs End balance.
3. Guards and hygiene: TargetPath built from Chr(92) (Rev_2/Asar_feather.PrjPcb/asar_feather.PcbDoc), used on
   DM_FullPath AND on the board FileName, once each; no backslash, no 'Rev_1', no drive-letter or home path in any file;
   LF only, printable ASCII; each .PrjScr names its .pas; the only AsarX3*/FeatherCopper_X3Rot* scripts left in tools/
   are the three current ones (no superseded revision can be run by mistake).
4. Content: place script = parts.json (+ work/bodies_measured.json), the R80 laser found by ViaOne and every use of it
   behind a Nil test (precondition before PreProcess, move, re-measure); copper script = plan.json (every V/T line and every
   removal condition, numerically; X3Placed targets = parts.json; no part write); keep-out script = keepouts.json.
5. Board facts: every rip key is found exactly once under emit_copper's own match in model_base AND model_parts (the
   board after PlaceX3Turn); the copper script's re-run guard via is not on that board; with the copper applied
   (model_placed) no Bottom copper comes within the keep-out script's pre-check distance of a box (pads with 0.10 mm
   extra for the BoundingRectangle trap), and X3's own pads are reported."""
import json
import math
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
TOOLS = os.path.normpath(os.path.join(HERE, '..', '..'))
FABB = os.path.normpath(os.path.join(TOOLS, '..', '..', '..', 'Zulu_A7_Fab_B', 'Rev_1_1', 'tools'))
sys.path.insert(0, os.path.join(HERE, '..', 'mount_fix'))
import pas_check as PC                                                     # noqa: E402

PLACE, COPPER, KEEP = 'AsarX3Place_R3.pas', 'FeatherCopper_X3Rot_R3.pas', 'AsarX3Keepout_R3.pas'
GEN = [PLACE, COPPER, KEEP]
CORPUS = [os.path.join(TOOLS, f) for f in PC.CORPUS + ['AsarMountPlace.pas', 'FeatherCopper_MountFix.pas',
                                                       'AsarMountSilk.pas', 'AsarSeriesRBodies.pas']] + \
         [os.path.join(FABB, f) for f in ('FabB_X3Place.pas', 'FabB_X3Keepout2.pas')]
LAYER = PC.LAYER
BS = chr(92)
TARGET = "    Result := S + 'Rev_2' + S + 'Asar_feather.PrjPcb' + S + 'asar_feather.PcbDoc';"
E = 0.002
FAILS = []


def fail(msg):
    FAILS.append(msg)
    print('  FAIL ' + msg)


def r4(v):
    return '%.4f' % v


def var_params(code):
    """[(routine, names, type)] of every Var/Out parameter group in the routine headers of stripped code"""
    out = []
    for h in re.finditer(r'(?im)^\s*(function|procedure)\s+([A-Za-z_]\w*)\s*\(([^)]*)\)', code):
        for grp in h.group(3).split(';'):
            m = re.match(r'(?is)\s*(var|out)\s+(.*?):\s*([A-Za-z_]\w*)\s*$', grp)
            if m:
                out.append((h.group(2), m.group(2).strip(), m.group(3).lower()))
    return out


def results(code):
    """[(function, result type)] of stripped code"""
    return [(h.group(1), h.group(3).lower()) for h in
            re.finditer(r'(?im)^\s*function\s+([A-Za-z_]\w*)\s*(\([^)]*\))?\s*:\s*([A-Za-z_]\w*)\s*;', code)]


def main():
    control = '--control' in sys.argv
    corpus_bare, corpus_member = set(), set()
    for f in CORPUS:
        b, mbr = PC.idents(PC.strip(open(f, encoding='latin1').read()))
        corpus_bare |= b
        corpus_member |= mbr
    print('== corpus: %d proven scripts, %d bare / %d member identifiers' % (len(CORPUS), len(corpus_bare), len(corpus_member)))
    srcs = {}
    for f in GEN:
        raw = open(os.path.join(TOOLS, f), 'rb').read()
        if b'\r' in raw:
            fail('%s has CR bytes (expected LF only)' % f)
        if any((c < 32 and c not in (10,)) or c > 126 for c in raw):
            fail('%s has non-printable or non-ASCII bytes' % f)
        srcs[f] = raw.decode('latin1')
        prj = os.path.join(TOOLS, f[:-4] + '.PrjScr')
        if not os.path.exists(prj) or open(prj).read() != '[Design]\nVersion=1.0\n\n[Document1]\nDocumentPath=%s\n' % f:
            fail('%s: PrjScr missing or not the one-file form' % f)
    if control:
        print('== CONTROL run: 10 seeded defects, expect FAIL')
        s = srcs[PLACE]
        s = s.replace('    NBad := NBad + 1;', '    NBadd := NBad + 1;', 1)                          # undeclared name
        s = s.replace('    pnet : String;', '    pnet : String;\n    nbad : Integer;', 1)             # local shadows a global
        s = s.replace("PadOk('X3', '5', 'SD-CLK', 49.4250, 12.6548,", "PadOk('X3', '5', 'SD-CLK', 49.4250, 12.6578,", 1)
        s = s.replace("BodyOk('X3', 38.3499,", "BodyOk('X3', 38.3399,", 1)
        s = s.replace('Lo, Hi : TLayer) : IPCB_Via;', 'Lo, Hi : TLayer; Var Found : IPCB_Via) : IPCB_Via;', 1)  # Var interface
        s = s.replace('    If OldV <> Nil Then' + chr(10), '    If NViaHit = 1 Then' + chr(10), 1)        # move not Nil-guarded
        srcs[PLACE] = s
        s = srcs[KEEP]
        s = s.replace('O.InPolygon', 'O.InPolygone', 1)                                         # unknown member
        s = s.replace("x0 := 42.500000;", "x0 := 42.400000;", 1)                               # keep-out box moved
        srcs[KEEP] = s
        s = srcs[COPPER]
        lit = BS + 'Rev_1' + BS + 'Asar_feather.PrjPcb' + BS + 'asar_feather.PcbDoc'
        s = s.replace('Pos(TargetPath, Doc.DM_FullPath)', "Pos('%s', Doc.DM_FullPath)" % lit, 1)  # literal Rev_1 guard
        s = s.replace('V(N, 49.4250, 11.5550,', 'V(N, 49.4250, 11.5650,', 1)                    # plan mismatch
        srcs[COPPER] = s

    corpus_var, corpus_res = set(), set()
    for f in CORPUS:
        c = PC.strip(open(f, encoding='latin1').read())
        corpus_var |= {t for _, _, t in var_params(c)}
        corpus_res |= {t for _, t in results(c)}
    print('== corpus signatures: Var parameter types %s; function result types %s' % (sorted(corpus_var), sorted(corpus_res)))

    print('\n== 1/2. identifiers and scopes')
    for f in GEN:
        code = PC.strip(srcs[f])
        globs, rts = PC.routines(code)
        declared = {g.lower() for g in globs}
        rnames = {r[0].lower() for r in rts}
        declared |= rnames
        for name, params, locs, _ in rts:
            declared |= {p.lower() for p in params + locs}
        bare, member = PC.idents(code)
        unknown = sorted(n for n in bare - PC.KEYWORDS - declared - {'_s_'} if n not in corpus_bare and n not in corpus_member)
        unknown_m = sorted(n for n in member if n not in corpus_member)
        nd = 0
        gl = [g.lower() for g in globs]
        for name, params, locs, _ in rts:
            names = [x.lower() for x in params + locs]
            dup = sorted({x for x in names if names.count(x) > 1})
            if dup:
                fail('%s %s: duplicate names (case-insensitive) %s' % (f, name, dup))
            sh = sorted({x for x in names if x in gl or x in rnames})
            if sh:
                fail('%s %s: parameter/local shadows a global or routine %s' % (f, name, sh))
            bad = sorted({x for x in names + [name.lower()] if x in PC.RESERVED_AS_NAME})
            if bad:
                fail('%s %s: reserved word used as a name %s' % (f, name, bad))
            nd += len(names)
        if len(set(gl)) != len(gl):
            fail('%s: duplicate globals %s' % (f, gl))
        if len(rnames) != len(rts):
            fail('%s: duplicate routine names' % f)
        if unknown:
            fail('%s: identifiers neither declared nor in the proven corpus: %s' % (f, unknown))
        if unknown_m:
            fail('%s: member names not used in the proven corpus: %s' % (f, unknown_m))
        for rt, names, t in var_params(code):
            if t not in corpus_var or t.startswith('ipcb_') or t in ('idocument', 'iserverdocument'):
                fail('%s %s: Var parameter %s : %s is not a Var type the proven corpus uses %s' % (f, rt, names, t, sorted(corpus_var)))
        for rt, t in results(code):
            if t not in corpus_res and not t.startswith('ipcb_'):
                fail('%s %s: function result type %s is not one the proven corpus returns' % (f, rt, t))
        toks = re.findall(r'\b(begin|try|case|end)\b', code, flags=re.I)
        opens = sum(1 for t in toks if t.lower() in ('begin', 'try', 'case'))
        ends = sum(1 for t in toks if t.lower() == 'end')
        if opens != ends:
            fail('%s: %d Begin/Try/Case vs %d End' % (f, opens, ends))
        print('  %-28s %d routines, %d globals, %d params+locals; %d bare + %d member identifiers, unknown %d/%d; '
              'Begin/Try %d = End %d' % (f, len(rts), len(globs), nd, len(bare), len(member), len(unknown), len(unknown_m), opens, ends))

    print('\n== 3. guards and hygiene')
    for f in GEN:
        s = srcs[f]
        n_tp = s.count('Function TargetPath : String;')
        n_chr = s.count('    S := Chr(92);')
        n_res = s.count(TARGET)
        n_dm = s.count('Pos(TargetPath, Doc.DM_FullPath) = 0')
        n_fn = s.count('Pos(TargetPath, Result.FileName) = 0') + s.count('Pos(TargetPath, Brd.FileName) = 0')
        print('  %-28s TargetPath %d (Chr(92) %d, path %d); guards DM_FullPath %d, FileName %d' % (f, n_tp, n_chr, n_res, n_dm, n_fn))
        if (n_tp, n_chr, n_res, n_dm, n_fn) != (1, 1, 1, 1, 1):
            fail('%s: board guard is not exactly one Chr(92) TargetPath used once on DM_FullPath and once on FileName' % f)
        if BS in s:
            fail('%s contains a backslash (a literal path)' % f)
        if 'Rev_1' in s:
            fail('%s mentions Rev_1' % f)
        if re.search(r'\b[A-Za-z]:[/' + re.escape(BS) + r']', s):                 # a drive-letter path
            fail('%s contains an absolute local path' % f)
        if 'DO NOT SAVE' not in s and f != COPPER:
            fail('%s has no DO NOT SAVE report' % f)
        if f != COPPER:
            for kw in ('PreProcess', 'PostProcess'):
                if s.count('PCBServer.' + kw) != 1:
                    fail('%s: PCBServer.%s count %d' % (f, kw, s.count('PCBServer.' + kw)))

    live = sorted(f for f in os.listdir(TOOLS) if (f.startswith('AsarX3') or f.startswith('FeatherCopper_X3Rot')) and
                  f.endswith(('.pas', '.PrjScr')))
    want_live = sorted(GEN + [f[:-4] + '.PrjScr' for f in GEN])
    print('  x3_rot scripts in tools/: %s' % live)
    if live != want_live:
        fail('tools/ holds x3_rot scripts other than the current three (superseded revision left runnable?): %s' % live)

    parts = {p['ref']: p for p in json.load(open(os.path.join(HERE, 'parts.json')))}
    plan = json.load(open(os.path.join(HERE, 'plan.json')))
    ko = json.load(open(os.path.join(HERE, 'keepouts.json')))
    bodies = json.load(open(os.path.join(HERE, 'work', 'bodies_measured.json')))

    print('\n== 4a. place script vs parts.json and bodies_measured.json')
    s = srcs[PLACE]
    pads = re.findall(r"^\s*PadOk\('([^']+)', '([^']+)', '([^']*)', ([\d.]+), ([\d.]+), ([\d.]+), True, '(FROM|TO)'\);", s, re.M)
    got = {}
    for ref, pn, net, x, y, tol, w in pads:
        if (ref, pn, w) in got:
            fail('PadOk %s-%s %s twice' % (ref, pn, w))
        got[(ref, pn, w)] = (net, float(x), float(y), float(tol))
    n_need = 0
    for ref, p in parts.items():
        for w, side, tol in (('FROM', p['from'], 0.002), ('TO', p['to'], 0.001)):
            for pn, (x, y) in side['pads'].items():
                n_need += 1
                g = got.get((ref, pn, w))
                if g is None or g[0] != p['nets'][pn] or abs(g[1] - x) > 0.00051 or abs(g[2] - y) > 0.00051 or g[3] != tol:
                    fail('place %s %s-%s: script %s, parts.json (%s, %.4f, %.4f, tol %.3f)' % (w, ref, pn, g, p['nets'][pn], x, y, tol))
    if len(pads) != n_need:
        fail('place: %d PadOk lines, parts.json has %d pad positions' % (len(pads), n_need))
    x3, r80 = parts['X3'], parts['R80']
    pre = re.findall(r"^\s*PreComp\('(\w+)', '([^']+)', (\d+), ([\d.]+), ([\d.]+), ([\d.]+), (True|False)\);", s, re.M)
    want_pre = {('X3', x3['pattern'], len(x3['from']['pads']), x3['from']['rot'], x3['from']['origin'][0], x3['from']['origin'][1], 'True'),
                ('R80', r80['pattern'], len(r80['from']['pads']), r80['from']['rot'], 0.0, 0.0, 'False')}
    got_pre = {(a, b, int(c), float(d), float(e), float(f_), g) for a, b, c, d, e, f_, g in pre}
    if got_pre != want_pre:
        fail('place: PreComp lines %s differ from parts.json %s' % (sorted(got_pre), sorted(want_pre)))
    for ref, p in (('X3', x3), ('R80', r80)):
        a, b = p['orient_pads']
        t = p['to']['pads']
        pat = "    Place('%s', %.1f, '%s', '%s', %s, %s, %s, %s);" % (ref, p['to']['rot'], a, b, r4(t[a][0]), r4(t[a][1]), r4(t[b][0]), r4(t[b][1]))
        if s.count(pat) != 1:
            fail('place: Place line for %s missing or wrong (%s)' % (ref, pat.strip()))
    org = x3['to']['origin']
    ca = "CompAt('X3', 'DM3D-SF', 270.0, %s, %s, 0.002)" % (r4(org[0]), r4(org[1]))
    if x3['to']['rot'] != 270.0 or s.count(ca) != 2:
        fail('place: CompAt X3 rotation 270 at the TO origin not used twice (already-placed test + after-check)')
    vm = r80['vias_moved'][0]
    for tag, (x, y), want in (('old', vm['from'], ['OldV', 'OldV']), ('new', vm['to'], ['NewV'])):
        got_v = re.findall(r"^    (\w+) := ViaOne\('%s', %s, %s, %s, %s, eMidLayer4, eBottomLayer\);$" % (
            re.escape(vm['net']), r4(x), r4(y), r4(vm['size']), r4(vm['hole'])), s, re.M)
        if got_v != want:
            fail('place: ViaOne at the %s laser centre assigned to %s (want %s)' % (tag, got_v, want))
    if 'ViaCount' in s or any(t.startswith('ipcb_') for _, _, t in var_params(PC.strip(s))):
        fail('place: the R2 ViaCount / Var-interface pattern is back')
    i_pre, i_pp = s.find('    If OldV = Nil Then' + chr(10)), s.find('    PCBServer.PreProcess;')
    i_mv = s.find('    If OldV <> Nil Then' + chr(10) + '    Begin' + chr(10) + '        N := OldV.Net;')
    if not (0 < i_pre < i_pp < i_mv) or s.count('OldV.Net') != 1 or s.count('    If NewV = Nil Then Fail(') != 1 or \
            s.count('    If NViaHit <> 1 Then Result := Nil;') != 1:
        fail('place: the R80 laser is not Nil-guarded (precondition before PreProcess, move, re-measure)')
    for tag, (x, y) in (('new', vm['to']), ('old', vm['from'])):
        if s.count('AnyViaAt(%s, %s)' % (r4(x), r4(y))) != 1:
            fail('place: AnyViaAt at the %s laser centre missing' % tag)
    if s.count('NewV.X := Brd.XOrigin + MMsToCoord(%s); NewV.Y := Brd.YOrigin + MMsToCoord(%s);' % (r4(vm['to'][0]), r4(vm['to'][1]))) != 1 or \
            s.count('NewV.LowLayer := eMidLayer4; NewV.HighLayer := eBottomLayer;') != 1 or s.count('Brd.RemovePCBObject(OldV);') != 1:
        fail('place: the laser move (remove old, add at the new centre, span L5-Bottom) is not as planned')
    for ref in ('X3', 'R80'):
        b = bodies[ref][0]
        for w, box in (('FROM', b['box']), ('TO', b['after'])):
            pat = "BodyOk('%s', %s, %s, %s, %s, '%s');" % ((ref,) + tuple(r4(v) for v in box) + (w,))
            if s.count(pat) != 1:
                fail('place: body check %s %s missing or wrong (%s)' % (ref, w, pat))
    if max(abs(a - b) for a, b in zip(bodies['X3'][0]['after'], x3['body_box'])) > 0.005:
        fail('place: measured X3 body after the turn differs from parts.json body_box by > 0.005')
    if 'C.NameOn := False;' not in s or 'C.CommentOn := False;' not in s or x3['NameOn'] or r80['NameOn']:
        fail('place: designators/comments must stay hidden')
    if 'C.Layer :=' in s:
        fail('place: no side change is planned, but the script writes C.Layer')
    print('  %d PadOk lines (%d FROM @0.002, %d TO @0.001) all = parts.json; PreComp %d; Place 2; laser move; bodies FROM/TO 4'
          % (len(pads), sum(1 for p in pads if p[6] == 'FROM'), sum(1 for p in pads if p[6] == 'TO'), len(pre)))

    print('\n== 4b. copper script vs plan.json')
    s = srcs[COPPER]
    vl = re.findall(r'^\s*V\(N, ([-\d.]+), ([-\d.]+), ([-\d.]+), ([-\d.]+), (\w+), (\w+)\);', s, re.M)
    tl = re.findall(r'^\s*T\(N, (\w+), ([-\d.]+), ([-\d.]+), ([-\d.]+), ([-\d.]+), ([-\d.]+)\);', s, re.M)
    nr, nrv = len(plan['remove']), len(plan['remove_vias'])
    counts = (len(vl), len(tl), s.count('Kill.Add(K)'), s.count('hit := True'))
    print('  %d V lines, %d T lines, %d Kill.Add(K), %d hit := True (plan add %d/%d, remove %d/%d)' % (
        counts + (len(plan['vias']), len(plan['tracks']), nr, nrv)))
    if counts != (len(plan['vias']), len(plan['tracks']), nr, nrv):
        fail('copper script counts differ from plan.json')
    if 'If Kill.Count <> %d Then' % nr not in s or 'If KillV.Count <> %d Then' % nrv not in s or 'Moved 0 parts' not in s:
        fail('copper script: removal count guards or the 0-moves message missing')
    if re.search(r'\.(X|Y|Rotation|Layer)\s*:=\s*Cm|Cm\.(X|Y|Rotation|Layer)\s*:=|BeginModify|MoveByXY|\.Rotation\s*:=', s):
        fail('copper script writes a part (only PlaceX3Turn may move parts)')
    want_v = sorted((r4(v['x']), r4(v['y']), r4(v['size']), r4(v['hole']), tuple(sorted([LAYER[v['from']], LAYER[v['to']]]))) for v in plan['vias'])
    got_v = sorted((a, b, c, d, tuple(sorted([e_, f_]))) for a, b, c, d, e_, f_ in vl)
    if want_v != got_v:
        fail('copper script vias differ from plan.json vias')
    want_t = sorted(tuple(sorted([(r4(t['x1']), r4(t['y1'])), (r4(t['x2']), r4(t['y2']))])) + (LAYER[t['layer']], r4(t['w'])) for t in plan['tracks'])
    got_t = sorted(tuple(sorted([(x1, y1), (x2, y2)])) + (lay, w) for lay, w, x1, y1, x2, y2 in tl)
    if want_t != got_t:
        fail('copper script tracks differ from plan.json tracks')
    rem = re.findall(r"If \(nm = '([^']*)'\) And \(K\.Layer = (\w+)\) And \(Abs\(tw - ([\d.]+)\) < 0\.002\) And "
                     r"\(\(\(Abs\(x - ([\d.]+)\) < 0\.002\) And \(Abs\(y - ([\d.]+)\) < 0\.002\) And "
                     r"\(Abs\(x2 - ([\d.]+)\) < 0\.002\) And \(Abs\(y2 - ([\d.]+)\) < 0\.002\)\)", s)
    want_r = sorted((r['net'], LAYER[r['layer']], r4(r['w'])) + tuple(sorted([(r4(r['x1']), r4(r['y1'])), (r4(r['x2']), r4(r['y2']))]))
                    for r in plan['remove'])
    got_r = sorted((n, lay, w) + tuple(sorted([(a, b), (c, d)])) for n, lay, w, a, b, c, d in rem)
    if want_r != got_r:
        fail('copper script track removals differ from plan.json remove (%d parsed)' % len(rem))
    rv = re.findall(r"If \(nm = '([^']*)'\) And \(Abs\(tw - ([\d.]+)\) < 0\.002\) And \(Abs\(x - ([\d.]+)\) < 0\.002\) "
                    r"And \(Abs\(y - ([\d.]+)\) < 0\.002\) And \(KV\.LowLayer = (\w+)\) And \(KV\.HighLayer = (\w+)\)", s)
    want_rv = sorted((v['net'], r4(v['hole']), r4(v['x']), r4(v['y']), LAYER[v['span'][0]], LAYER[v['span'][-1]]) for v in plan['remove_vias'])
    got_rv = sorted(rv)
    if want_rv != got_rv:
        fail('copper script via removals differ from plan.json remove_vias (%d parsed)' % len(rv))
    x3t, r80t = x3['to']['pads'], r80['to']['pads']
    for ref, pn, (x, y) in (('X3', '1', x3t['1']), ('X3', '8', x3t['8']), ('R80', '1', r80t['1'])):
        pat = "If (Pd.Name = '%s') And (Abs(CoordToMMs(Pd.X - Brd.XOrigin) - %s) < 0.002) And (Abs(CoordToMMs(Pd.Y - Brd.YOrigin) - %s) < 0.002) Then cnt := cnt + 1;" % (pn, r4(x), r4(y))
        if s.count(pat) != 1:
            fail('copper: X3Placed test for %s-%s missing or wrong' % (ref, pn))
    if s.count('Missing := X3Placed;') != 1:
        fail('copper: X3Placed is not called before the copper goes in')
    gm = re.findall(r'If \(Abs\(O\.X - Brd\.XOrigin - MMsToCoord\(([-\d.]+)\)\) < 300\) And \(Abs\(O\.Y - Brd\.YOrigin - MMsToCoord\(([-\d.]+)\)\) < 300\)', s)
    print('  vias %s, tracks %s, track removals %s, via removals %s; X3Placed targets = parts.json; re-run guard via %s' % (
        'equal' if want_v == got_v else 'DIFFER', 'equal' if want_t == got_t else 'DIFFER',
        'equal' if want_r == got_r else 'DIFFER', 'equal' if want_rv == got_rv else 'DIFFER', gm))
    if len(gm) != 1:
        fail('copper: re-run guard via not found once')

    print('\n== 4c. keep-out script vs keepouts.json')
    s = srcs[KEEP]
    kb = re.findall(r"If k = (\d) Then Begin Result := '(\w+)'; x0 := ([\d.]+); y0 := ([\d.]+); x1 := ([\d.]+); y1 := ([\d.]+); End;", s)
    got_k = {n.lower(): [float(a), float(b), float(c), float(d)] for _, n, a, b, c, d in kb}
    if set(got_k) != set(ko['areas']) or any(max(abs(a - b) for a, b in zip(got_k[k], ko['areas'][k])) > 1e-6 for k in ko['areas']):
        fail('keep-out boxes %s differ from keepouts.json %s' % (got_k, ko['areas']))
    n = len(ko['areas'])
    for pat, need in (('F.Layer := eBottomLayer;', 1), ('F.IsKeepout := True;', 1), ('F.Rotation := 0;', 1),
                      ('For k := 1 To %d Do' % n, 4), ("If O.Component.Name.Text = 'X3' Then own := True;", 1),
                      ('If O.HighLayer = eBottomLayer Then', 1), ('(Not O.InPolygon)', 1), ('If F.IsKeepout And (F.Layer = eBottomLayer) Then', 1),
                      (ca, 1), ('    CheckCopper;' + chr(10), 1)):
        if s.count(pat) != need:
            fail('keep-out script: %r found %d times (want %d)' % (pat, s.count(pat), need))
    if 'eTopLayer' in s:
        fail('keep-out script mentions eTopLayer (the areas are Bottom)')
    lim = float(re.search(r'lim := ([\d.]+) \+ r;', s).group(1))
    print('  %d boxes = keepouts.json; Bottom fills, IsKeepout; X3 own pads exempt; via test HighLayer = eBottomLayer; pre-check %.4f mm'
          % (len(kb), lim))
    if lim < 0.0762:
        fail('keep-out pre-check distance %.4f is below the 3 mil Clearance rule' % lim)

    print('\n== 5. board facts (models)')
    base = json.load(open(os.path.join(HERE, 'model_base.json')))
    mparts = json.load(open(os.path.join(HERE, 'model_parts.json')))
    placed = json.load(open(os.path.join(HERE, 'model_placed.json')))
    span_l = lambda v: (LAYER[v['span'][0]], LAYER[v['span'][-1]])
    for tag, M in (('model_base', base), ('model_parts', mparts)):
        bad = 0
        for r in plan['remove']:
            hits = [t for t in M['tracks'] if t['net'] == r['net'] and t['layer'] == r['layer'] and abs(t['w'] - r['w']) < E and (
                (abs(t['x1'] - r['x1']) < E and abs(t['y1'] - r['y1']) < E and abs(t['x2'] - r['x2']) < E and abs(t['y2'] - r['y2']) < E) or
                (abs(t['x1'] - r['x2']) < E and abs(t['y1'] - r['y2']) < E and abs(t['x2'] - r['x1']) < E and abs(t['y2'] - r['y1']) < E))]
            if len(hits) != 1:
                bad += 1
                fail('%s: rip track %s %s (%.4f,%.4f)-(%.4f,%.4f) matches %d times' % (tag, r['net'], r['layer'], r['x1'], r['y1'], r['x2'], r['y2'], len(hits)))
        board_hits = set()
        for r in plan['remove_vias']:
            for i, v in enumerate(M['vias']):
                if v['net'] == r['net'] and abs(v['hole'] - r['hole']) < E and abs(v['x'] - r['x']) < E and abs(v['y'] - r['y']) < E \
                        and span_l(v) == (LAYER[r['span'][0]], LAYER[r['span'][-1]]):
                    board_hits.add(i)
        if len(board_hits) != nrv:
            bad += 1
            fail('%s: the %d via removal lines hit %d board vias' % (tag, nrv, len(board_hits)))
        print('  %s: %d rip tracks each found exactly once, %d rip-via lines hit %d vias -> %s' % (
            tag, nr, nrv, len(board_hits), 'OK' if not bad else 'FAIL'))
    if gm:
        gx, gy = float(gm[0][0]), float(gm[0][1])
        on = [v for v in mparts['vias'] if abs(v['x'] - gx) < 0.01 and abs(v['y'] - gy) < 0.01]
        free = [v for v in plan['vias'] if not any(abs(v['x'] - r['x']) < 0.02 and abs(v['y'] - r['y']) < 0.02 for r in plan['remove_vias'])]
        print('  re-run guard via (%.4f, %.4f) = first plan via off a ripped site %s; vias there after PlaceX3Turn: %d' % (
            gx, gy, (free[0]['net'], free[0]['x'], free[0]['y']) if free else None, len(on)))
        if on or not free or (abs(free[0]['x'] - gx) > 1e-4 or abs(free[0]['y'] - gy) > 1e-4):
            fail('copper re-run guard via would refuse a first run (or is not the first free plan via)')

    def seg_box(a, b, box):
        n_ = max(1, int(math.hypot(b[0] - a[0], b[1] - a[1]) / 0.005))
        best = 1e9
        for k in range(n_ + 1):
            x = a[0] + (b[0] - a[0]) * k / n_
            y = a[1] + (b[1] - a[1]) * k / n_
            best = min(best, math.hypot(max(box[0] - x, x - box[2], 0), max(box[1] - y, y - box[3], 0)))
        return best

    def rect_box(cx, cy, hx, hy, box):
        return math.hypot(max(box[0] - (cx + hx), (cx - hx) - box[2], 0), max(box[1] - (cy + hy), (cy - hy) - box[3], 0))
    worst = {}
    for k, box in ko['areas'].items():
        rows = []
        for t in placed['tracks']:
            if t['layer'] == 'Bottom Layer':
                rows.append((seg_box((t['x1'], t['y1']), (t['x2'], t['y2']), box) - t['w'] / 2, 'track %s' % t['net'], lim))
        for v in placed['vias']:
            if v['span'][-1] == 'Bottom Layer':
                rows.append((math.hypot(max(box[0] - v['x'], v['x'] - box[2], 0), max(box[1] - v['y'], v['y'] - box[3], 0)) - v['size'] / 2,
                             'via %s (%.3f, %.3f)' % (v['net'], v['x'], v['y']), lim))
        own = []
        for p in placed['pads']:
            if 'Bottom Layer' in p['layers']:
                g = rect_box(p['x'], p['y'], p['w'] / 2, p['h'] / 2, box)
                if p['ref'] == 'X3':
                    own.append((round(g, 3), 'X3-%s' % p['pad']))
                else:
                    rows.append((g, 'pad %s-%s' % (p['ref'], p['pad']), lim + 0.10))
        rows.sort()
        worst[k] = rows[0]
        fails = [r for r in rows if r[0] < r[2]]
        print('  %s %s: nearest Bottom copper %.3f (%s); %d object(s) under the pre-check; X3 own pads nearest %s' % (
            k, box, rows[0][0], rows[0][1], len(fails), sorted(own)[:2]))
        if fails:
            fail('keep-out %s: %d Bottom object(s) the script pre-check would reject: %s' % (k, len(fails), fails[:4]))
        if min(own)[0] < lim:
            fail('keep-out %s: an X3 pad lies within %.3f of the box (it would hit DRC although the script exempts it)' % (k, lim))

    print('\nPAS CHECK X3: %s (%d failures)' % ('PASS' if not FAILS else 'FAIL', len(FAILS)))
    sys.exit(1 if FAILS else 0)


if __name__ == '__main__':
    main()
