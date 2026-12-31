"""emit_rev4_copper.py -- judge stage 2026-12-11 (Fab B Rev 4: JP3 / JP4 beside X3 as on no-PMOD; judged plan C,
tools/route/rev4/jtag/DECISION.md): tools/route/rev4/jtag/final/final_plan.json -> tools/FabBCopper_Rev4Jtag.pas /
.PrjScr (procedure CopperRev4Jtag) with tools/emit_delta.py UNCHANGED, then post-edits of the generated file only.
A copy of Rev_3 tools/route/rev3/ld6/final/emit_ld6_copper.py with its paths changed and these edits:
  1. the document guard: Rev_4's emit_delta.py still carries the Rev_2 "contains" guard (Pos(<Rev_2 path>, DM_FullPath)
     = 0) and the Rev_2 refusal message; here the guard becomes an ENDS-WITH test (case-insensitive) on
     \\Zulu_A7_Fab_B\\Rev_1_3\\Imported zulu_a7.PrjPcb\\zulu_a7_fab_b.PcbDoc and the message names Rev_1_3;
  2. the header's "(Fab B Rev 2)" becomes "(Fab B Rev 4)";
  3. the procedure emit_delta names PlaceRev4Jtag becomes CopperRev4Jtag (a distinct name keeps Altium's
     compiled-script cache apart from PlaceJtag4 in FabB4_JtagPlace.pas);
  4. NEW precondition (after the board is taken, before anything is read or removed): the seven movers JP3, JP4, C11,
     C12, C13, R34, R35 must sit at the origins / rotations / sides FabB4_JtagPlace > PlaceJtag4 gives them (0.002 mm,
     0.01 deg), else it refuses with nothing changed -- the plan's copper is drawn for the moved pads and would short
     the released pads if laid first.  API: Brd.GetPcbComponentByRefDes, C.X / C.Y / C.Rotation / C.Layer, as in the
     Rev_3 Place scripts that ran on this board;
  5. the closing message names the next steps of tools/route/rev4/jtag/APPLY.md instead of "Save only the PCB" (fix round
     2026-12-11: the title step is gone; the title is out of scope).
Before emitting it proves on final/base_moved.json (the copper on the board after PlaceJtag4: a placement moves no free
copper, so it is the released copper with only the seven movers' pads moved) that EVERY removal key selects exactly ONE
object (emit_delta refuses on any count mismatch) and that no added track / via key already exists.  After writing, it
reads the script back: its RT / RV tables and V / T calls must equal final_plan.json, every routine it calls must be
declared, no Rev_2 / contains-guard text is left, and the mover table equals final/placement.json "new".
OCTILINEAR ROUND 2026-12-11: final_plan.json is now final/octi_round.py's output (md5 136bf037, 104 added tracks, all
0 / 45 / 90 deg except the VU interface stub; the fix-round plan is kept as final/final_plan_v2.json, 6a7741f2).
    python -B tools/route/rev4/jtag/final/emit_rev4_copper.py [--force]
"""
import collections
import hashlib
import importlib.util
import json
import os
import re
import subprocess
import sys

sys.dont_write_bytecode = True
HERE = os.path.dirname(os.path.abspath(__file__))
TOOLS = os.path.abspath(os.path.join(HERE, '..', '..', '..', '..'))
PLAN = os.path.join(HERE, 'final_plan.json')
PLAN_MD5 = '136bf03725683c330466db0c77f0d661'          # octilinear round 2026-12-11 (fix round 6a7741f2, v1 ae140a8b)
CUR = os.path.join(HERE, 'base_moved.json')
CUR_MD5 = '273f5f2c0312ccc36f14b3bfea72df2a'
PLACEMENT = os.path.join(HERE, 'placement.json')
PLACEMENT_MD5 = 'fd9b01dc111b01d5abbaa062b7436d76'
EMIT_DELTA_MD5 = 'ca02c594'          # prefix; Rev_4 tools/emit_delta.py (Rev_3's with the Rev_2 guard)
NAME = 'Rev4Jtag'
PROC = 'CopperRev4Jtag'
MOVERS = ['JP3', 'JP4', 'C11', 'C12', 'C13', 'R34', 'R35']
BS = chr(92)
TARGET = BS + BS.join(['Zulu_A7_Fab_B', 'Rev_1_3', 'Imported zulu_a7.PrjPcb', 'zulu_a7_fab_b.PcbDoc'])
OLD2 = BS + BS.join(['Zulu_A7_Fab_B', 'Rev_1_1', 'Imported zulu_a7.PrjPcb', 'zulu_a7_fab_b.PcbDoc'])
f4 = lambda v: '%.4f' % v  # noqa: E731


def md5(p):
    return hashlib.md5(open(p, 'rb').read()).hexdigest()


def main():
    assert md5(PLAN) == PLAN_MD5, ('final_plan.json changed', md5(PLAN))
    assert md5(CUR) == CUR_MD5, ('base_moved.json changed', md5(CUR))
    assert md5(PLACEMENT) == PLACEMENT_MD5, ('placement.json changed', md5(PLACEMENT))
    assert md5(os.path.join(TOOLS, 'emit_delta.py')).startswith(EMIT_DELTA_MD5), 'tools/emit_delta.py changed'
    out = os.path.join(TOOLS, 'FabBCopper_%s.pas' % NAME)
    assert not os.path.exists(out) or '--force' in sys.argv, 'FabBCopper_%s.pas exists (use --force to regenerate)' % NAME
    spec = importlib.util.spec_from_file_location('emit_delta', os.path.join(TOOLS, 'emit_delta.py'))
    ed = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(ed)
    P, B, PL = json.load(open(PLAN)), json.load(open(CUR)), json.load(open(PLACEMENT))
    assert not P.get('moves'), 'final_plan.json must have moves []'
    assert PL['moved'] == MOVERS, PL['moved']
    bt = collections.Counter(ed.tkey(t) for t in B['tracks'])
    bv = collections.Counter(ed.vkey(v) for v in B['vias'])
    bad = [k for k in (ed.tkey(t) for t in P['remove']) if bt[k] != 1] + \
          [k for k in (ed.vkey(v) for v in P['remove_vias']) if bv[k] != 1]
    assert not bad, ('removal keys not unique on base_moved', bad)
    dup_add = [k for k in (ed.tkey(t) for t in P['tracks']) if bt[k]] + [k for k in (ed.vkey(v) for v in P['vias']) if bv[k]]
    assert not dup_add, ('added keys already on the board', dup_add)
    print('removal keys: %d tracks + %d vias, each exactly once on base_moved; added keys already on the board: %d'
          % (len(P['remove']), len(P['remove_vias']), len(dup_add)))
    r = subprocess.run([sys.executable, '-B', os.path.join(TOOLS, 'emit_delta.py'), PLAN, NAME], cwd=os.path.dirname(TOOLS),
                       capture_output=True, text=True, env=dict(os.environ, PYTHONDONTWRITEBYTECODE='1'))
    print(r.stdout.strip(), r.stderr.strip())
    assert r.returncode == 0
    s = open(out, newline='').read()
    # 1. guard + refusal message
    old = "    If (Pos('%s', Doc.DM_FullPath) = 0) Then" % OLD2
    assert s.count(old) == 1, 'guard line not found'
    s = s.replace(old, '    If Not TargetOK(Doc.DM_FullPath) Then')
    old_m = "        ShowMessage('Refusing: focus Zulu_A7_Fab_B%sRev_2%sImported zulu_a7.PrjPcb%szulu_a7_fab_b.PcbDoc first.');" % (BS, BS, BS)
    assert s.count(old_m) == 1, 'refusal message not found'
    s = s.replace(old_m, "        ShowMessage('Refusing: the focused document must end in %s (Fab B Rev 4); nothing changed.');" % TARGET)
    fn = ['Function TargetOK(S : String) : Boolean;', 'Var', '    GT, GU : String;', 'Begin',
          "    GT := UpperCase('%s');" % TARGET,
          '    GU := UpperCase(S);',
          '    Result := (Length(GU) >= Length(GT)) And (Copy(GU, Length(GU) - Length(GT) + 1, Length(GT)) = GT);', 'End;', '',
          # 4. mover precondition helpers
          'Function CuRotOff(A, B : Double) : Double;', 'Var', '    d : Double;', 'Begin', '    d := A - B;',
          '    While d < 0 Do d := d + 360;', '    While d >= 360 Do d := d - 360;', '    If d > 180 Then d := 360 - d;',
          '    Result := d;', 'End;', '',
          '{ returns an empty string when part Ref is on its side (Bot), at origin (X, Y) mm within 0.002 and rotation Rot within 0.01 deg; else a note }',
          'Function MoverMiss(Ref : String; Bot : Boolean; Rot, X, Y : Double) : String;', 'Var', '    C : IPCB_Component;',
          '    cx, cy : Double;', 'Begin', "    Result := '';", '    C := Brd.GetPcbComponentByRefDes(Ref);',
          "    If C = Nil Then Begin Result := ' ' + Ref + ' is not on the board;'; Exit; End;",
          "    If Bot And (C.Layer <> eBottomLayer) Then Begin Result := ' ' + Ref + ' is not on the Bottom side;'; Exit; End;",
          "    If (Not Bot) And (C.Layer <> eTopLayer) Then Begin Result := ' ' + Ref + ' is not on the Top side;'; Exit; End;",
          '    cx := CoordToMMs(C.X - Brd.XOrigin);', '    cy := CoordToMMs(C.Y - Brd.YOrigin);',
          '    If (Abs(cx - X) > 0.002) Or (Abs(cy - Y) > 0.002) Or (CuRotOff(C.Rotation, Rot) > 0.01) Then',
          "        Result := ' ' + Ref + ' at (' + FormatFloat('0.0000', cx) + ', ' + FormatFloat('0.0000', cy) + ') rot ' + "
          "FormatFloat('0.###', C.Rotation) + ';';",
          'End;', '']
    anchor = 'Function NetByName(AName : String) : IPCB_Net;'
    assert s.count(anchor) == 1
    s = s.replace(anchor, '\n'.join(fn) + '\n' + anchor)
    brd = '    Brd := PCBServer.GetCurrentPCBBoard;'
    assert s.count(brd) == 1
    mv = ["    Msg := '';"]
    for ref in MOVERS:
        n = PL['new'][ref]
        mv.append("    Msg := Msg + MoverMiss('%s', %s, %s, %s, %s);" % (
            ref, 'True' if n['layer'] == 'BOTTOM' else 'False', '%.1f' % n['rot'], f4(n['x']), f4(n['y'])))
    mv += ["    If Msg <> '' Then", '    Begin',
           "        ShowMessage('Refusing: run FabB4_JtagPlace > PlaceJtag4 first; not where it puts them:' + Msg + ' Nothing changed.');",
           '        Exit;', '    End;']
    s = s.replace(brd, brd + '\n' + '\n'.join(mv))
    # 2. header
    assert s.count('(Fab B Rev 2)') == 1
    s = s.replace('(Fab B Rev 2)', '(Fab B Rev 4)')
    s = s.replace('; do not edit by hand.', '; do not edit by hand.\n  Post-edited by tools/route/rev4/jtag/final/emit_rev4_copper.py: '
                  'document guard = ENDS-WITH ' + TARGET + ' (case-insensitive);\n  procedure Place%s renamed %s; refuses unless '
                  'the seven movers (JP3 JP4 C11 C12 C13 R34 R35) sit where PlaceJtag4 puts them;\n  closing message names the '
                  'next steps (tools/route/rev4/jtag/APPLY.md).' % (NAME, PROC), 1)
    # 3. procedure name
    assert s.count('Procedure Place%s;' % NAME) == 1 and s.count('Run Place%s with' % NAME) == 1
    s = s.replace('Procedure Place%s;' % NAME, 'Procedure %s;' % PROC).replace('Run Place%s with' % NAME, 'Run %s with' % PROC)
    assert s.count('Place%s' % NAME) == 1, 'only the header note may still name Place%s' % NAME
    # 5. closing message
    old_msg = ". Save only the PCB, then mark microvias.');"
    assert s.count(old_msg) == 1
    s = s.replace(old_msg, ". Next: Repour All, FabB4_Conn > RebuildConnRev4, FabB4_Check > CheckRev4, "
                           "then save the PCB and mark microvias (tools/route/rev4/jtag/APPLY.md).');")
    open(out, 'w', newline='\n').write(s)

    # read the generated script back: its tables / V / T calls must be exactly the plan
    INV = {v: k for k, v in ed.LAYER.items()}
    rt = re.findall(r"    RT\.Add\('([^']*)'\);", s)
    rv = re.findall(r"    RV\.Add\('([^']*)'\);", s)
    vs, ts, net = [], [], None
    for line in s.splitlines():
        m = re.match(r"    N := NetByName\('([^']*)'\);", line)
        if m:
            net = m.group(1)
        m = re.match(r'        V\(N, ([-\d.]+), ([-\d.]+), ([-\d.]+), ([-\d.]+), (\w+), (\w+)\);', line)
        if m:
            vs.append(ed.vkey(dict(net=net, x=float(m.group(1)), y=float(m.group(2)), size=float(m.group(3)),
                                   hole=float(m.group(4)), **{'from': INV[m.group(5)], 'to': INV[m.group(6)]})))
        m = re.match(r'        T\(N, (\w+), ([-\d.]+), ([-\d.]+), ([-\d.]+), ([-\d.]+), ([-\d.]+)\);', line)
        if m:
            ts.append(ed.tkey(dict(net=net, layer=INV[m.group(1)], w=float(m.group(2)), x1=float(m.group(3)),
                                   y1=float(m.group(4)), x2=float(m.group(5)), y2=float(m.group(6)))))
    C = collections.Counter
    assert C(rt) == C(ed.tkey(t) for t in P['remove']) and C(rv) == C(ed.vkey(v) for v in P['remove_vias'])
    assert C(vs) == C(ed.vkey(v) for v in P['vias']) and C(ts) == C(ed.tkey(t) for t in P['tracks'])
    assert len(vs) == len(P['vias']) and len(ts) == len(P['tracks']) and len(rt) == len(P['remove']) and len(rv) == len(P['remove_vias'])
    # the guard is the ENDS-WITH one, once; no Rev_2 / contains-guard text is left
    assert s.count('If Not TargetOK(Doc.DM_FullPath) Then') == 1 and 'Pos(' not in s and s.count('Procedure %s;' % PROC) == 1
    assert 'Rev_2' not in s and 'Rev 2' not in s and s.count(TARGET) == 3, 'Rev_2 text left or Rev_4 path count'
    # the mover table == placement.json "new", and it runs right after the board is taken, before any iterator
    mm = re.findall(r"    Msg := Msg \+ MoverMiss\('(\w+)', (True|False), ([\d.]+), ([\d.]+), ([\d.]+)\);", s)
    want = [(r_, 'True' if PL['new'][r_]['layer'] == 'BOTTOM' else 'False', '%.1f' % PL['new'][r_]['rot'],
             f4(PL['new'][r_]['x']), f4(PL['new'][r_]['y'])) for r_ in MOVERS]
    assert mm == want, mm
    body = s[s.index('Procedure %s;' % PROC):]
    assert body.index('MoverMiss(') < body.index('BoardIterator_Create') < body.index('RemovePCBObject')
    # every routine called is declared (an undeclared name halts DelphiScript before any handler runs)
    builtin = {'ShowMessage', 'IntToStr', 'FloatToStr', 'FormatFloat', 'CoordToMMs', 'MMsToCoord', 'MkSet', 'Abs', 'Copy',
               'Length', 'UpperCase', 'Chr', 'Round', 'GetWorkspace', 'If', 'And', 'Or', 'Not'}
    code = re.sub(r"'[^']*'", "''", re.sub(r'\{[^}]*\}', '', s))
    decl = set(re.findall(r'^(?:Function|Procedure) (\w+)', code, re.M))
    calls = set(re.findall(r'(?<![.\w])([A-Z]\w*)\s*\(', code))
    und = sorted(calls - decl - builtin)
    assert not und, ('undeclared routines', und)
    assert not re.search(r'\bNear\b', code), 'reserved word Near'
    assert '\r' not in s
    print('read back: %d RT + %d RV keys, %d V + %d T calls == final_plan.json; guard ENDS-WITH Rev_4; no Rev_2 text; '
          '7 mover preconditions == placement.json; 0 undeclared routines' % (len(rt), len(rv), len(vs), len(ts)))
    print('wrote', out, md5(out), 'and', os.path.join(TOOLS, 'FabBCopper_%s.PrjScr' % NAME),
          md5(os.path.join(TOOLS, 'FabBCopper_%s.PrjScr' % NAME)))


if __name__ == '__main__':
    main()
