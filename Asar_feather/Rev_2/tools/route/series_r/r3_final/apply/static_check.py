"""Static self-check of the series-R apply scripts (2026-11-30). Reads files only; touches no board.

    python static_check.py

Parses every coordinate / name out of tools/AsarSeriesR*.pas and the existing copper script
r3_final/FeatherCopper_SeriesR3.pas and compares them with the r3_final JSON deliverables. Prints PASS / FAIL per item
and exits 1 on any FAIL. Items:
  common   one-file .PrjScr per script, Rev_2 board guard, PreProcess/PostProcess pairing, ASCII/LF, no reserved word
           used as a name, every member/call name already present in a proven project script (undeclared = fatal)
  place    16 data rows == parts.json (ref, rotation, pad 1, pad 2, nets) == altium_apply.json parts; U3 balls == ECO rows;
           pad 1/2 offsets follow the R0201 rotation convention; 0.005 mm tolerance; NameOn/CommentOn False
  class    SDRAM_DATA, SDRAM-D0..15 added, D0..15 kept == altium_apply.json net_class
  silk     every coordinate == silk_edits.json (south from/to, north from) and silk_final.json (north gone, no tick);
           U3 identity == the saved board's Components6 (read only)
  bodies   AddBody procedure == AsarBodies3D.pas byte for byte; 16 lines == altium_apply.json; each box == the R0201
           0.60 x 0.30 body turned with the part and centred on it; height == body_heights.json; Ready() pads == parts.json
  conn     AsarSeriesRConn.pas == AsarRebuildConn.pas except header, guard and the Try-wrapped log write
  copper   FeatherCopper_SeriesR3.pas (read, not regenerated): guard Rev_2, R83 move == moves.json / plan_emit.json,
           353 tracks / 84 vias == plan_emit.json as multisets, 503 / 97 removal matchers == plan_emit.json
  gates    silk_gate_final.py PASS, rules_impact.py 0 violations
"""
import collections
import json
import os
import re
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
R3 = os.path.normpath(os.path.join(HERE, '..'))
TOOLS = os.path.normpath(os.path.join(R3, '..', '..', '..'))
REV2 = os.path.normpath(os.path.join(TOOLS, '..'))
PCB = os.path.join(REV2, 'Asar_feather.PrjPcb', 'asar_feather.PcbDoc')
BS = chr(92)
GUARD = BS + 'Rev_2' + BS + 'Asar_feather.PrjPcb' + BS + 'asar_feather.PcbDoc'
SCRIPTS = {'AsarSeriesRPlace': 'SeriesRPlace', 'AsarSeriesRClass': 'SeriesRClass', 'AsarSeriesRSilk': 'SeriesRSilk',
           'AsarSeriesRBodies': 'SeriesRBodies', 'AsarSeriesRConn': 'RebuildConnections'}
PROVEN = ['AsarLedPlace', 'AsarRebuildConn', 'AsarBodies3D', 'AsarLedDots', 'AsarPin1Dots', 'AsarFinalTouch',
          'AsarFinalTouch2', 'AsarCCArtwork', 'AsarU2Pin1', 'AsarX4Fix', 'AsarX4Fix2', 'AsarX4Fix3', 'AsarX4Fix4',
          'AsarCleanDead', 'AsarLtcPlace3', 'AsarTpsPlace', 'AsarLedLabels', 'FeatherSilkFix2', 'FeatherSilkFix4',
          'FeatherBoard', 'FeatherRules3', 'FeatherRemove3', 'AsarX1Place']
LAYER = {'eTopLayer': 'Top Layer', 'eMidLayer1': 'L3-SIG', 'eMidLayer2': 'L4-SIG', 'eMidLayer3': 'L2-GND',
         'eMidLayer4': 'L5-VCC3V3', 'eBottomLayer': 'Bottom Layer'}
STACK = ['Top Layer', 'L2-GND', 'L3-SIG', 'L4-SIG', 'L5-VCC3V3', 'Bottom Layer']
RESERVED = {'near', 'far', 'index', 'name', 'message', 'type', 'label', 'object', 'set', 'file', 'string', 'at',
            'on', 'in', 'is', 'as', 'to', 'do', 'of', 'or', 'and', 'not', 'div', 'mod', 'shl', 'shr', 'xor'}
NUM = r'(-?\d+(?:\.\d+)?)'

results = []


def item(name, ok, detail=''):
    results.append((name, bool(ok)))
    print('%-4s %-46s %s' % ('PASS' if ok else 'FAIL', name, detail))


def ld(p):
    return json.load(open(p))


def rd(p):
    return open(p, newline='').read()


def strip_pas(src):
    """remove { } comments and '...' strings (DelphiScript has no // in these files, but drop them too)"""
    src = re.sub(r'\{[^}]*\}', ' ', src)
    src = re.sub(r"'(?:[^']|'')*'", "''", src)
    src = re.sub(r'//[^\n]*', ' ', src)
    return src


def declared_names(src):
    """names the script declares itself: procedures, functions, parameters, variables"""
    s = strip_pas(src)
    names = set(re.findall(r'(?i)\b(?:Procedure|Function)\s+([A-Za-z_]\w*)', s))
    for m in re.finditer(r'(?is)\b(?:Procedure|Function)\s+\w+\s*\(([^)]*)\)', s):
        for grp in m.group(1).split(';'):
            names.update(n.strip() for n in grp.split(':')[0].replace('Var ', '').split(',') if n.strip())
    for m in re.finditer(r'(?is)\bVar\b(.*?)\bBegin\b', s):
        for ln in m.group(1).split(';'):
            if ':' in ln:
                names.update(n.strip() for n in ln.split(':')[0].split(',') if re.match(r'^\w+$', n.strip()))
    return {n for n in names if n}


KEYWORDS = {'begin', 'end', 'var', 'procedure', 'function', 'if', 'then', 'else', 'while', 'do', 'for', 'to', 'downto',
            'and', 'or', 'not', 'nil', 'true', 'false', 'exit', 'result', 'try', 'except', 'finally', 'array', 'of',
            'div', 'mod', 'string', 'integer', 'double', 'boolean', 'case', 'repeat', 'until', 'const'}


def identifiers(src):
    s = strip_pas(src)
    s = re.sub(r'\$[0-9A-Fa-f]+', ' ', s)
    s = re.sub(r'#\d+', ' ', s)
    return set(re.findall(r'\b[A-Za-z_]\w*\b', s))


def common():
    corpus = set()
    for n in PROVEN:
        p = os.path.join(TOOLS, n + '.pas')
        if os.path.exists(p):
            corpus |= identifiers(rd(p))
    corpus |= identifiers(rd(os.path.join(R3, 'FeatherCopper_SeriesR3.pas')))
    corpus_l = {c.lower() for c in corpus}
    for scr, proc in SCRIPTS.items():
        pas, prj = os.path.join(TOOLS, scr + '.pas'), os.path.join(TOOLS, scr + '.PrjScr')
        if not (os.path.exists(pas) and os.path.exists(prj)):
            item('%s files exist' % scr, False)
            continue
        src = rd(pas)
        item('%s .PrjScr one-file' % scr, rd(prj) == '[Design]\nVersion=1.0\n\n[Document1]\nDocumentPath=%s.pas\n' % scr)
        item('%s printable ASCII + LF (no control chars)' % scr, all(c == '\n' or 32 <= ord(c) < 127 for c in src))
        item('%s Rev_2 guard' % scr, GUARD in src and 'Rev_1' not in strip_pas(src).replace("''", ''),
             'guard %s' % ('Brd.FileName' if 'Brd.FileName' in src else 'Doc.DM_FullPath'))
        item('%s procedure %s' % (scr, proc), re.search(r'(?m)^Procedure %s;' % proc, src) is not None)
        s = strip_pas(src)
        pre, post = s.count('PCBServer.PreProcess'), s.count('PCBServer.PostProcess')
        item('%s PreProcess/PostProcess paired' % scr, pre == post and (pre > 0 or scr == 'AsarSeriesRConn'), '%d/%d' % (pre, post))
        mine = declared_names(src)
        bad_res = sorted(n for n in mine if n.lower() in RESERVED)
        item('%s no reserved word as a name' % scr, not bad_res, ' '.join(bad_res))
        unknown = sorted(i for i in identifiers(src) - mine if i.lower() not in KEYWORDS and i.lower() not in corpus_l)
        item('%s every API name used before' % scr, not unknown, ('unknown: ' + ' '.join(unknown)) if unknown else
             '(%d names checked against %d proven scripts)' % (len(identifiers(src) - mine), len(PROVEN) + 1))
        b = len(re.findall(r'(?i)\bBegin\b', s)) + len(re.findall(r'(?i)\bTry\b', s)) + len(re.findall(r'(?i)\bCase\b', s))
        e = len(re.findall(r'(?i)\bEnd\b', s))
        item('%s Begin/End balanced' % scr, b == e, '%d/%d' % (b, e))


def place():
    src = rd(os.path.join(TOOLS, 'AsarSeriesRPlace.pas'))
    P = ld(os.path.join(R3, 'parts.json'))
    A = ld(os.path.join(R3, 'altium_apply.json'))
    rows = {}
    pat = (r"Rf\[(\d+)\] := '(\w+)'; Ro\[\1\] := (\d+); AX\[\1\] := %s; AY\[\1\] := %s; BX\[\1\] := %s; BY\[\1\] := %s; "
           r"N1\[\1\] := '([\w-]+)'; N2\[\1\] := '([\w-]+)'; Ball\[\1\] := '(\w+)';") % (NUM, NUM, NUM, NUM)
    for m in re.finditer(pat, src):
        rows[int(m.group(1))] = dict(ref=m.group(2), rot=int(m.group(3)), pad1=[float(m.group(4)), float(m.group(5))],
                                     pad2=[float(m.group(6)), float(m.group(7))], net1=m.group(8), net2=m.group(9), ball=m.group(10))
    item('place: 16 data rows parsed', sorted(rows) == list(range(16)), '%d rows' % len(rows))
    eco = {}
    for r in A['eco_rows']:
        m = re.match(r'Change U3-(\w+) net (D\d+) -> (SDRAM-D\d+)', r['row'])
        if m:
            eco[m.group(3)] = (m.group(1), m.group(2), r['apply'])
    bad = []
    ap = {p['ref']: p for p in A['parts']}
    for i, p in enumerate(P):
        r = rows.get(i)
        if not r:
            bad.append('%s missing' % p['ref'])
            continue
        if r['ref'] != p['ref'] or r['rot'] != p['rot'] or r['net1'] != p['net1'] or r['net2'] != p['net2']:
            bad.append('%s name/rot/net' % p['ref'])
        if any(abs(a - b) > 1e-9 for a, b in zip(r['pad1'] + r['pad2'], p['pad1'] + p['pad2'])):
            bad.append('%s pads %s %s vs %s %s' % (p['ref'], r['pad1'], r['pad2'], p['pad1'], p['pad2']))
        q = ap[p['ref']]
        if (q['rotation'], q['pad1'], q['pad2'], q['net_pad1'], q['net_pad2'], q['layer']) != (p['rot'], p['pad1'], p['pad2'], p['net1'], p['net2'], 'Top'):
            bad.append('%s altium_apply.json differs from parts.json' % p['ref'])
        e = eco.get(p['net1'])
        if not e or e[0] != r['ball'] or e[1] != p['net2'] or not e[2]:
            bad.append('%s ball %s vs ECO %s' % (p['ref'], r['ball'], e))
        off = {90: ((0, -0.3), (0, 0.3)), 270: ((0, 0.3), (0, -0.3))}[p['rot']]
        if any(abs(p['pad%d' % (k + 1)][j] - ((p['cx'], p['cy'])[j] + off[k][j])) > 1e-6 for k in range(2) for j in range(2)):
            bad.append('%s pads do not follow the rotation convention' % p['ref'])
    item('place: rows == parts.json == altium_apply.json', not bad, '; '.join(bad))
    item('place: U3 balls == ECO "Change U3-.." rows (16)', len(eco) == 16 and not [b for b in bad if 'ball' in b])
    item('place: 0.005 mm tolerance, Top, R0201, 2 pads', '<= 0.005' in src and "'R0201'" in src and 'PadCount(Cm) <> 2' in src
         and 'eTopLayer' in src)
    item('place: NameOn/CommentOn False + rollback restores them', 'Cm.NameOn := False;' in src and 'Cm.CommentOn := False;' in src
         and 'Cm.NameOn := ONm[i];' in src and 'Cm.CommentOn := OCm[i];' in src)
    item('place: anchored on pad 1 (AsarLedPlace method)', "P1 := FindPad(Cm, '1');" in src and
         'Cm.X := Cm.X + (Brd.XOrigin + MMsToCoord(AX[i]) - FX);' in src and 'Cm.Y := Cm.Y + (Brd.YOrigin + MMsToCoord(AY[i]) - FY);' in src)
    item('place: does not touch R83', "'R83'" not in src)


def klass():
    src = rd(os.path.join(TOOLS, 'AsarSeriesRClass.pas'))
    A = ld(os.path.join(R3, 'altium_apply.json'))['net_class']
    ok = (A['SDRAM_DATA add'] == ['SDRAM-D%d' % i for i in range(16)] and A['SDRAM_DATA keeps'] == ['D%d' % i for i in range(16)])
    item('class: plan lists SDRAM-D0..15 add, D0..15 keep', ok)
    item('class: script adds SDRAM-D0..15 to SDRAM_DATA', "Cls.Name = 'SDRAM_DATA'" in src and 'For i := 0 To 15 Do' in src and
         "Cd.AddMemberByName('SDRAM-D' + IntToStr(i))" in src and 'eClassMemberKind_Net' in src)
    # IsMember takes the member OBJECT; IsMember('name') is always False on this build (Fab B docs/sync_altium_steps.md)
    item('class: IsMember gets the net object, never a string',
         "Cd.IsMember(NetByName('D' + IntToStr(i)))" in src and "Cd.IsMember(NetByName('SDRAM-D' + IntToStr(i)))" in src and
         'Cd.IsMember(N)' in src and not re.search(r"Cd\.IsMember\(\s*'", src))
    fab = os.path.join(TOOLS, '..', '..', '..', 'Zulu_A7_Fab_B', 'Rev_1_1', 'tools', 'FabB_SyncRules2.pas')
    item('class: proven API (FabB_SyncRules2 IsMember(NetByName)/AddMemberByName)',
         all(k in rd(fab) for k in ("Cls.IsMember(NetByName('SDRAM-D0'))", "Cls.AddMemberByName('SDRAM-D0')")) and
         all(k in rd(os.path.join(TOOLS, 'AsarLtcPlace3.pas')) for k in ('AddMemberByName', 'eClassMemberKind_Net', 'eClassObject')))


def components6():
    import olefile
    with olefile.OleFileIO(PCB) as f:
        d = f.openstream('Components6/Data').read().decode('latin-1')
    out = {}
    for r in d.split(chr(0)):
        if 'SOURCEDESIGNATOR=' in r:
            kv = dict(x.split('=', 1) for x in r.strip('|').split('|') if '=' in x)
            out[kv['SOURCEDESIGNATOR']] = kv
    return out


def mil(v):
    return float(v.replace('mil', '')) * 0.0254


def silk():
    src = rd(os.path.join(TOOLS, 'AsarSeriesRSilk.pas'))
    E = ld(os.path.join(R3, 'silk_edits.json'))
    F = ld(os.path.join(HERE, 'silk_final.json'))
    segs = [tuple(float(v) for v in m.groups()) for m in re.finditer(r'SameSeg\(O, %s, %s, %s, %s\)' % (NUM, NUM, NUM, NUM), src)]
    south, north = tuple(E[0]['from']), tuple(E[1]['from'])
    sw, se = tuple(E[0]['to'][0]), tuple(E[0]['to'][1])
    item('silk: south/north "from" == silk_edits.json', segs[:2] == [south, north], str(segs[:2]))
    item('silk: done-check pieces == silk_edits.json south "to"', segs[2:4] == [sw, se], str(segs[2:4]))
    trim = re.search(r'TS\.X2 := Brd\.XOrigin \+ MMsToCoord\(%s\)' % NUM, src)
    item('silk: south end 39.15 -> %s (== to[0] x2 %.2f)' % (trim.group(1) if trim else '?', sw[2]),
         trim and abs(float(trim.group(1)) - sw[2]) < 1e-9 and 'CloseTo(TS.X2 - Brd.XOrigin, %.2f)' % south[2] in src)
    new = re.search(r'Tr\.X1 := Brd\.XOrigin \+ MMsToCoord\(%s\); Tr\.Y1 := Brd\.YOrigin \+ MMsToCoord\(%s\);\s*'
                    r'Tr\.X2 := Brd\.XOrigin \+ MMsToCoord\(%s\); Tr\.Y2 := Brd\.YOrigin \+ MMsToCoord\(%s\);' % (NUM, NUM, NUM, NUM), src)
    newseg = tuple(float(v) for v in new.groups()) if new else None
    item('silk: new U3 piece == silk_edits.json to[1]', newseg == se, str(newseg))
    item('silk: new piece width 0.15 Top Overlay, owned by U3', 'Tr.Width := MMsToCoord(0.15);' in src and 'Tr.Layer := eTopOverlay;' in src
         and 'Cm.AddPCBObject(Tr);' in src)
    item('silk: north removed entirely (no tick)', 'Brd.RemovePCBObject(TN);' in src and '31.0,' not in src and '31.00' not in src)
    # a U3-owned primitive is detached from U3 first (AsarPin1Dots.pas, NoPmodX3Body2.pas), then from the board
    item('silk: north detached from U3 then board', re.search(r'Cm\.RemovePCBObject\(TN\);\s*Brd\.RemovePCBObject\(TN\);', src) is not None
         and 'Cm.RemovePCBObject' in rd(os.path.join(TOOLS, 'AsarPin1Dots.pas')))

    def has(seg):
        return any(x['kind'] == 'track' and all(abs(a - b) < 0.01 for a, b in zip(x['seg'][:4], seg)) for x in F)
    item('silk: silk_final.json has both south pieces, no north/tick', has(sw) and has(se) and not has(north) and
         not has((30.85, 15.58, 31.0, 15.58)) and not has(south))
    C6 = components6()['U3']
    want = re.search(r"Cm\.Pattern <> '([^']+)'.*?Cm\.Rotation - %s.*?Cm\.X - Brd\.XOrigin\) - %s.*?Cm\.Y - Brd\.YOrigin\) - %s" % (NUM, NUM, NUM), src, re.S)
    got = (C6['PATTERN'], float(C6['ROTATION']), round(mil(C6['X']), 4), round(mil(C6['Y']), 4), C6['LAYER'])
    item('silk: U3 identity == saved Components6', want and (want.group(1), float(want.group(2)), float(want.group(3)), float(want.group(4)), 'TOP') == got,
         str(got))


def bodies():
    src = rd(os.path.join(TOOLS, 'AsarSeriesRBodies.pas'))
    ref = rd(os.path.join(TOOLS, 'AsarBodies3D.pas'))
    A = ld(os.path.join(R3, 'altium_apply.json'))['bodies_3d']
    P = {p['ref']: p for p in ld(os.path.join(R3, 'parts.json'))}
    H = ld(os.path.join(TOOLS, 'body_heights.json'))['height_max_mm']['R0201']

    def proc(s):
        s = s.replace('\r\n', '\n')          # AsarBodies3D.pas is CRLF (emit_bodies.py output), the new scripts LF
        i = s.index('Procedure AddBody(')
        return s[i:s.index('End;', i) + 4]
    item('bodies: AddBody == AsarBodies3D.pas (text, EOL-normalised)', proc(src) == proc(ref),
         '%d lines identical' % len(proc(src).splitlines()))
    sig = re.search(r'Procedure AddBody\(Brd : IPCB_Board; Ref : String; X0, Y0, X1, Y1, H : Double; Bot : Boolean\);', ref)
    item('bodies: AddBody(Brd, Ref, X0, Y0, X1, Y1, H, Bot) semantics', sig and 'B.Layer := eMechanical13;' in ref and
         'ModelFactory_CreateExtruded(0, MMsToCoord(H)' in ref and 'Cm.AddPCBObject(B);' in ref and
         'Ct.AddPoint(Brd.XOrigin + MMsToCoord(X1), Brd.YOrigin + MMsToCoord(Y1));' in ref)
    lines = [ln for ln in src.splitlines() if ln.strip().startswith('AddBody(Brd,')]
    item('bodies: 16 lines == altium_apply.json bodies_3d', lines == A['addbody_lines'], '%d lines' % len(lines))
    bad = []
    for ln in lines:
        m = re.search(r"AddBody\(Brd, '(\w+)', %s, %s, %s, %s, %s, (False|True)\);" % (NUM, NUM, NUM, NUM, NUM), ln)
        ref_, x0, y0, x1, y1, h = m.group(1), *(float(m.group(k)) for k in range(2, 7))
        p = P[ref_]
        L, W = (0.30, 0.60) if p['rot'] in (90, 270) else (0.60, 0.30)
        exp = (p['cx'] - L / 2, p['cy'] - W / 2, p['cx'] + L / 2, p['cy'] + W / 2)
        if any(abs(a - b) > 1e-6 for a, b in zip((x0, y0, x1, y1), exp)) or abs(h - H) > 1e-9 or m.group(7) != 'False':
            bad.append('%s %s vs %s h %s' % (ref_, (x0, y0, x1, y1), tuple(round(v, 4) for v in exp), h))
    item('bodies: boxes == rotated 0.30 x 0.60 R0201 body centred on part, h %.2f, Top' % H, not bad and len(lines) == 16, '; '.join(bad))
    boxes = {}
    for ln in lines:
        m = re.search(r"AddBody\(Brd, '(\w+)', %s, %s, %s, %s," % (NUM, NUM, NUM, NUM), ln)
        boxes[m.group(1)] = tuple(float(m.group(k)) for k in range(2, 6))
    rd_ = {m.group(1): tuple(float(m.group(k)) for k in range(2, 10))
           for m in re.finditer(r"Check\('(\w+)', %s, %s, %s, %s, %s, %s, %s, %s\);" % ((NUM,) * 8), src)}
    badr = [r for r, p in P.items() if rd_.get(r) != tuple(p['pad1'] + p['pad2']) + boxes.get(r, ())]
    item('bodies: Check() pads == parts.json, boxes == AddBody lines (16)', len(rd_) == 16 and not badr, ' '.join(badr))
    item('bodies: adds only if all 16 have none; all 16 matching = nothing to do', 'If nMatch = 16 Then' in src and
         'If nNone <> 16 Then' in src and src.index('If nNone <> 16 Then') < src.index('PCBServer.PreProcess'))
    # the library footprint the ECO will use (the project's only PcbLib) already carries an R0201 body
    import olefile
    import struct
    with olefile.OleFileIO(os.path.join(REV2, 'Asar_feather.PrjPcb', 'asar_feather.PcbLib')) as f:
        d = f.openstream('R0201/Data').read()
    i = 4 + struct.unpack('<I', d[:4])[0]
    sub = {1: 1, 2: 6, 3: 1, 4: 1, 5: 2, 6: 1, 11: 1, 12: 1}
    lib = []
    while i < len(d):
        t = d[i]
        i += 1
        subs = []
        for _ in range(sub[t]):
            n = struct.unpack('<I', d[i:i + 4])[0]
            subs.append(d[i + 4:i + 4 + n])
            i += 4 + n
        if t == 12:
            b = subs[0]
            pl = struct.unpack('<I', b[18:22])[0]
            o = 22 + pl
            n = struct.unpack('<I', b[o:o + 4])[0]
            pts = [(struct.unpack('<d', b[o + 4 + 16 * k:o + 12 + 16 * k])[0] * 2.54e-6,
                    struct.unpack('<d', b[o + 12 + 16 * k:o + 20 + 16 * k])[0] * 2.54e-6) for k in range(n)]
            pr = dict(x.split('=', 1) for x in b[22:22 + pl].decode('latin-1').strip(chr(0)).strip('|').split('|') if '=' in x)
            lib.append((pts, pr))
    okl = (len(lib) == 1 and abs(min(p[0] for p in lib[0][0]) + 0.30) < 0.005 and abs(max(p[0] for p in lib[0][0]) - 0.30) < 0.005 and
           abs(min(p[1] for p in lib[0][0]) + 0.15) < 0.005 and abs(max(p[1] for p in lib[0][0]) - 0.15) < 0.005 and
           lib[0][1].get('V7_LAYER') == 'MECHANICAL13' and abs(float(lib[0][1]['OVERALLHEIGHT'].replace('mil', '')) * 0.0254 - H) < 0.001)
    item('bodies: PcbLib R0201 already has the same body (ECO brings it -> script says nothing to do)', okl,
         '%d body, %s' % (len(lib), lib[0][1].get('OVERALLHEIGHT') if lib else ''))


def conn():
    a = rd(os.path.join(TOOLS, 'AsarRebuildConn.pas'))
    b = rd(os.path.join(TOOLS, 'AsarSeriesRConn.pas'))
    ba = a[a.index('Procedure RebuildConnections;'):]
    bb = b[b.index('Procedure RebuildConnections;'):]
    ba2 = ba.replace(BS + 'Rev_1' + BS, BS + 'Rev_2' + BS)
    la, lb = ba2.splitlines(), bb.splitlines()
    import difflib
    diff = [d for d in difflib.unified_diff(la, lb, lineterm='', n=0) if d[:1] in '+-' and not d.startswith(('+++', '---'))]
    allowed = all(('SaveToFile' in d or 'Try' in d or 'Except' in d or "S := 'log" in d or d.strip() in ('+    End;',)
                   or 'ShowMessage(' in d) for d in diff)
    item('conn: body == AsarRebuildConn except guard + log Try + message', allowed, '%d changed lines' % len(diff))


def copper():
    src = rd(os.path.join(R3, 'FeatherCopper_SeriesR3.pas'))
    pe = ld(os.path.join(R3, 'plan_emit.json'))
    mv = ld(os.path.join(R3, 'moves.json'))[0]
    item('copper: Rev_2 guard', GUARD in src and (BS + 'Rev_1' + BS + 'Asar_feather.PrjPcb') not in src)
    m = re.search(r"R83.*?not at \(%s, %s\)" % (NUM, NUM), src)
    dx = re.search(r'Cm\.X := Cm\.X \+ MMsToCoord\(%s\);\s*Cm\.Y := Cm\.Y \+ MMsToCoord\(%s\);\s*Cm\.Rotation := %s;' % (NUM, NUM, NUM), src)
    p1 = re.search(r"If Pd\.Name = '1' Then\s*If \(Abs\(CoordToMMs\(Pd\.X - Brd\.XOrigin\) - %s\) > 0\.005\) Or \(Abs\(CoordToMMs\(Pd\.Y - Brd\.YOrigin\) - %s\)" % (NUM, NUM), src)
    ok = (m and dx and p1 and abs(float(m.group(1)) - mv['was']['x']) < 1e-9 and abs(float(m.group(2)) - mv['was']['y']) < 1e-9 and
          abs(float(dx.group(1)) - (mv['x'] - mv['was']['x'])) < 1e-6 and abs(float(dx.group(2)) - (mv['y'] - mv['was']['y'])) < 1e-6 and
          float(dx.group(3)) == mv['rot'] and [float(p1.group(1)), float(p1.group(2))] == mv['pad1'] and
          pe['moves'][0]['pad1'] == mv['pad1'])
    item('copper: R83 move == moves.json (34.2,6.3)->(29.25,4.75) rot 0, pad 1 (28.6,4.75)', ok,
         'dx %s dy %s rot %s' % (dx.group(1), dx.group(2), dx.group(3)) if dx else 'not parsed')
    # adds
    tracks, vias, net = [], [], None
    for ln in src.splitlines():
        n = re.match(r"\s*N := NetByName\('([^']+)'\);", ln)
        if n:
            net = n.group(1)
        t = re.match(r'\s*T\(N, (\w+), %s, %s, %s, %s, %s\);' % (NUM, NUM, NUM, NUM, NUM), ln)
        if t:
            tracks.append((net, LAYER[t.group(1)], round(float(t.group(2)), 4)) + tuple(sorted([(round(float(t.group(3)), 4), round(float(t.group(4)), 4)),
                                                                                             (round(float(t.group(5)), 4), round(float(t.group(6)), 4))])))
        v = re.match(r'\s*V\(N, %s, %s, %s, %s, (\w+), (\w+)\);' % (NUM, NUM, NUM, NUM), ln)
        if v:
            vias.append((net, round(float(v.group(1)), 4), round(float(v.group(2)), 4), round(float(v.group(3)), 4), round(float(v.group(4)), 4),
                         LAYER[v.group(5)], LAYER[v.group(6)]))
    et = [(t['net'], t['layer'], round(t['w'], 4)) + tuple(sorted([(round(t['x1'], 4), round(t['y1'], 4)), (round(t['x2'], 4), round(t['y2'], 4))]))
          for t in pe['tracks']]
    ev = [(v['net'], round(v['x'], 4), round(v['y'], 4), round(v['size'], 4), round(v['hole'], 4), v['from'], v['to']) for v in pe['vias']]
    dt = (collections.Counter(et) - collections.Counter(tracks)) + (collections.Counter(tracks) - collections.Counter(et))
    dv = (collections.Counter(ev) - collections.Counter(vias)) + (collections.Counter(vias) - collections.Counter(ev))
    item('copper: %d added tracks == plan_emit.json (353)' % len(tracks), len(tracks) == 353 and not dt, '%d differ' % sum(dt.values()))
    item('copper: %d added vias == plan_emit.json (84)' % len(vias), len(vias) == 84 and not dv, '%d differ' % sum(dv.values()))
    # removals
    rt = []
    for mm in re.finditer(r"If \(nm = '([^']+)'\) And \(K\.Layer = (\w+)\) And \(Abs\(tw - %s\) < 0\.002\) And \(\(\(Abs\(x - %s\) < 0\.002\) And "
                          r"\(Abs\(y - %s\) < 0\.002\) And \(Abs\(x2 - %s\) < 0\.002\) And \(Abs\(y2 - %s\) < 0\.002\)\)" % (NUM, NUM, NUM, NUM, NUM), src):
        g = mm.groups()
        rt.append((g[0], LAYER[g[1]], round(float(g[2]), 4)) + tuple(sorted([(round(float(g[3]), 4), round(float(g[4]), 4)), (round(float(g[5]), 4), round(float(g[6]), 4))])))
    er = [(t['net'], t['layer'], round(t['w'], 4)) + tuple(sorted([(round(t['x1'], 4), round(t['y1'], 4)), (round(t['x2'], 4), round(t['y2'], 4))]))
          for t in pe['remove']]
    d = (collections.Counter(er) - collections.Counter(rt)) + (collections.Counter(rt) - collections.Counter(er))
    item('copper: %d track removal matchers == plan_emit.json remove (503)' % len(rt), len(rt) == 503 and not d and 'Kill.Count <> 503' in src,
         '%d differ' % sum(d.values()))
    rv = []
    for mm in re.finditer(r"If \(nm = '([^']+)'\) And \(Abs\(tw - %s\) < 0\.002\) And \(Abs\(x - %s\) < 0\.002\) And \(Abs\(y - %s\) < 0\.002\) "
                          r"And \(KV\.LowLayer = (\w+)\) And \(KV\.HighLayer = (\w+)\)" % (NUM, NUM, NUM), src):
        g = mm.groups()
        rv.append((g[0], round(float(g[1]), 4), round(float(g[2]), 4), round(float(g[3]), 4), LAYER[g[4]], LAYER[g[5]]))
    erv = [(v['net'], round(v['hole'], 4), round(v['x'], 4), round(v['y'], 4), v['from'], v['to']) for v in pe['remove_vias']]
    d = (collections.Counter(erv) - collections.Counter(rv)) + (collections.Counter(rv) - collections.Counter(erv))
    item('copper: %d via removal matchers == plan_emit.json remove_vias (97)' % len(rv), len(rv) == 97 and not d and 'KillV.Count <> 97' in src,
         '%d differ' % sum(d.values()))
    pp = 'PCBServer.PreProcess' in strip_pas(src)
    print('INFO copper script has %sPCBServer.PreProcess/PostProcess (emit_copper.py pattern; not regenerated per instructions); '
          'its T() adds tracks with Brd.AddPCBObject only (net via .Net), V() also N.AddPCBObject' % ('' if pp else 'NO '))


def gates():
    for scr, want in (('silk_gate_final.py', 'silk_gate_final: PASS'), ('rules_impact.py', 'adds **0** violations')):
        r = subprocess.run([sys.executable, os.path.join(HERE, scr)], capture_output=True, text=True, cwd=HERE)
        item('gate: %s' % scr, r.returncode == 0 and want in r.stdout, 'exit %d' % r.returncode)


if __name__ == '__main__':
    print('== common')
    common()
    print('== place')
    place()
    print('== class')
    klass()
    print('== silk')
    silk()
    print('== bodies')
    bodies()
    print('== conn')
    conn()
    print('== copper (existing r3_final/FeatherCopper_SeriesR3.pas)')
    copper()
    print('== gates')
    gates()
    nf = sum(1 for _, ok in results if not ok)
    print('\nstatic_check: %d items, %s' % (len(results), 'ALL PASS' if not nf else '%d FAIL' % nf))
    sys.exit(1 if nf else 0)
