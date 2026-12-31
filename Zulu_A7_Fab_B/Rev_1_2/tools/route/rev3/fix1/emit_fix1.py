"""emit_fix1.py -- generate the Altium scripts of Fab B Rev 3 fix 1 from fix1_plan.json (2026-12-10).

    python -B tools/route/rev3/fix1/emit_fix1.py [--force]

Writes (tools/):
  FabB3_Fix1.pas / .PrjScr       procedure Fix1: LD6 translation + SolderMaskExpansion_LD6 / _R84 (0 mm) + mask-cache
                                 refresh; preconditions on the CURRENT saved board before any change; post-check; DO NOT
                                 SAVE on any miss.
  FabB3_Fix1Check.pas / .PrjScr  procedure Fix1Check: read-only probe (positions, rules, dominant rule per pad, caches,
                                 control pads X1-1 / U2-49 / C148-1 keep their old rules). Run after Fix1 and after reopen.
  FabB3_Fix1Conn.pas / .PrjScr   procedure RebuildConnF1: FabB3_RebuildConn.pas with its own procedure name and log
                                 (tools/route/rev3/fix1/connections_after_fix1.txt), so Altium's compiled-script cache and
                                 the Rev 3 log are not reused.
No copper script: the plan's copper delta is empty (FabBCopper_Rev3Fix1 would be a no-op), asserted below.
Then reads every script back against the plan (read_back()).
"""
import hashlib
import json
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
R3 = os.path.dirname(HERE)
TOOLS = os.path.abspath(os.path.join(R3, '..', '..'))
sys.path.insert(0, os.path.join(R3, 'final'))
import emit_rev3_scripts as E3  # noqa: E402  (GUARD / HELPERS / PADS strings; its main() is not run)

STAMP = '2026-12-10'
PLAN_P = os.path.join(HERE, 'fix1_plan.json')
PLAN_MD5 = '4a910b3710abc3b769a99a23e4f045c6'
LOG = 'C:' + chr(92).join(['', 'Users', 'tambe', 'Documents', 'Electronics', 'Zulu_A7', 'Zulu_A7_Fab_B', 'Rev_3', 'tools',
                           'route', 'rev3', 'fix1', 'connections_after_fix1.txt'])
OLD_LD6 = (35.5, 20.0)
LD6_PADS_OLD = {'K': ('FT-RXTX-LED', 34.6999, 20.0), 'A': ('NetLD6_A', 36.3001, 20.0)}
R84_PADS = {'1': ('LED2', 32.8, 20.15), '2': ('N$LD2A', 31.5, 20.15)}
DOT_OLD = (33.725, 19.975)
CONTROLS = [('X1', '1', 'SolderMaskExpansion'), ('X1', 'MH2', 'SolderMaskExpansion'), ('X1', 'MH1', 'SolderMaskExpansion'),
            ('U2', '49', 'SolderMaskExpansion_U2'), ('R81', '1', 'SolderMaskExpansion'), ('R136', '1', 'SolderMaskExpansion')]
f4 = lambda v: '%.4f' % v  # noqa: E731


def md5(p):
    return hashlib.md5(open(p, 'rb').read()).hexdigest()


def write(name, header, body, proc):
    pas = os.path.join(TOOLS, name + '.pas')
    if os.path.exists(pas) and '--force' not in sys.argv:
        raise SystemExit('%s exists (use --force to regenerate)' % pas)
    text = header.rstrip() + '\n' + body
    assert 'Procedure %s;' % proc in text
    assert '\r' not in text
    open(pas, 'w', newline='\n').write(text)
    open(os.path.join(TOOLS, name + '.PrjScr'), 'w', newline='\n').write(
        '[Design]\nVersion=1.0\n\n[Document1]\nDocumentPath=%s.pas\n' % name)
    print('%-22s %5d lines  md5 %s  procedure %s' % (name + '.pas', text.count('\n') + 1, md5(pas)[:8], proc))
    return text


VARS = """
Var
    Brd    : IPCB_Board;
    Bad    : String;
    NBad   : Integer;
    NPadOk : Integer;
    Info   : String;
"""

EXTRA = r"""
Function RuleCount(AName : String) : Integer;
Var
    It : IPCB_BoardIterator;
    R  : IPCB_Rule;
Begin
    Result := 0;
    It := Brd.BoardIterator_Create;
    It.AddFilter_ObjectSet(MkSet(eRuleObject));
    It.AddFilter_LayerSet(AllLayers);
    It.AddFilter_Method(eProcessAll);
    R := It.FirstPCBObject;
    While R <> Nil Do
    Begin
        If R.Name = AName Then Result := Result + 1;
        R := It.NextPCBObject;
    End;
    Brd.BoardIterator_Destroy(It);
End;

Function FindRule(AName : String) : IPCB_Rule;
Var
    It : IPCB_BoardIterator;
    R  : IPCB_Rule;
Begin
    Result := Nil;
    It := Brd.BoardIterator_Create;
    It.AddFilter_ObjectSet(MkSet(eRuleObject));
    It.AddFilter_LayerSet(AllLayers);
    It.AddFilter_Method(eProcessAll);
    R := It.FirstPCBObject;
    While R <> Nil Do
    Begin
        If R.Name = AName Then Result := R;
        R := It.NextPCBObject;
    End;
    Brd.BoardIterator_Destroy(It);
End;

Function OwnArc(Cm : IPCB_Component; Var Na : Integer) : IPCB_Arc;
Var
    GI : IPCB_GroupIterator;
    O  : IPCB_Arc;
Begin
    Result := Nil;
    Na := 0;
    GI := Cm.GroupIterator_Create;
    GI.AddFilter_ObjectSet(MkSet(eArcObject));
    O := GI.FirstPCBObject;
    While O <> Nil Do
    Begin
        If O.Layer = eTopOverlay Then
        Begin
            Result := O;
            Na := Na + 1;
        End;
        O := GI.NextPCBObject;
    End;
    Cm.GroupIterator_Destroy(GI);
End;

{ LD6's cathode dot: exactly one LD6-owned Top Overlay arc, r 0.10 / w 0.20; 1 = at (X1, Y1), 2 = at (X2, Y2), 0 = neither }
Function DotWhere(X1, Y1, X2, Y2 : Double; Var Where : String) : Integer;
Var
    C  : IPCB_Component;
    A  : IPCB_Arc;
    na : Integer;
Begin
    Result := 0;
    Where := '';
    C := Brd.GetPcbComponentByRefDes('LD6');
    If C = Nil Then Begin Where := 'LD6 not found'; Exit; End;
    A := OwnArc(C, na);
    If (A = Nil) Or (na <> 1) Then Begin Where := 'LD6 owns ' + IntToStr(na) + ' Top Overlay arcs, expected 1 (its cathode dot)'; Exit; End;
    Where := FmtXY(MX(A.XCenter), MY(A.YCenter)) + ' r ' + FormatFloat('0.000', CoordToMMs(A.Radius)) + ' w ' +
             FormatFloat('0.000', CoordToMMs(A.LineWidth));
    If (Abs(CoordToMMs(A.Radius) - 0.1) > 0.002) Or (Abs(CoordToMMs(A.LineWidth) - 0.2) > 0.002) Then Exit;
    If (Abs(MX(A.XCenter) - X1) <= 0.001) And (Abs(MY(A.YCenter) - Y1) <= 0.001) Then Result := 1
    Else If (Abs(MX(A.XCenter) - X2) <= 0.001) And (Abs(MY(A.YCenter) - Y2) <= 0.001) Then Result := 2;
End;

{ name of the dominant SolderMaskExpansion rule of pad Ref-PName ('' if none / no pad) }
Function DomRule(Ref, PName : String) : String;
Var
    C : IPCB_Component;
    P : IPCB_Pad;
    R : IPCB_Rule;
Begin
    Result := '';
    C := Brd.GetPcbComponentByRefDes(Ref);
    If C = Nil Then Exit;
    P := FindPad(C, PName);
    If P = Nil Then Exit;
    R := Brd.FindDominantRuleForObject(P, eRule_SolderMaskExpansion);
    If R <> Nil Then Result := R.Name;
End;

{ the pad's solder-mask cache: -1 = no pad, else the validity (eCacheInvalid / eCacheManual / other = valid) }
Function MaskCache(Ref, PName : String; Var V : Double) : Integer;
Var
    C : IPCB_Component;
    P : IPCB_Pad;
Begin
    Result := -1;
    V := -1;
    C := Brd.GetPcbComponentByRefDes(Ref);
    If C = Nil Then Exit;
    P := FindPad(C, PName);
    If P = Nil Then Exit;
    Result := P.Cache.SolderMaskExpansionValid;
    V := CoordToMMs(P.Cache.SolderMaskExpansion);
End;

Function MaskInfo(Ref, PName : String) : String;
Var
    k : Integer;
    v : Double;
Begin
    k := MaskCache(Ref, PName, v);
    Result := Ref + '-' + PName + ': ' + DomRule(Ref, PName) + ', cache ';
    If k = eCacheInvalid Then Result := Result + 'not yet recomputed'
    Else If k = eCacheManual Then Result := Result + 'MANUAL ' + FormatFloat('0.0000', v)
    Else Result := Result + FormatFloat('0.0000', v) + ' mm';
End;
"""

PLACE = r"""
Procedure PreHidden(Ref : String; NP : Integer);
Var
    C : IPCB_Component;
Begin
    C := Brd.GetPcbComponentByRefDes(Ref);
    If C = Nil Then Exit;
    If C.NameOn Then Fail('before: ' + Ref + ' designator is shown (the Rev 3 silk plan assumes it hidden)');
    If C.CommentOn Then Fail('before: ' + Ref + ' comment is shown (the Rev 3 silk plan assumes it hidden)');
    If PadCount(C) <> NP Then Fail('before: ' + Ref + ' has ' + IntToStr(PadCount(C)) + ' pads, expected ' + IntToStr(NP));
End;

Procedure PlaceXY(Ref : String; X, Y : Double);
Var
    C : IPCB_Component;
Begin
    C := Brd.GetPcbComponentByRefDes(Ref);
    C.BeginModify;
    C.X := Brd.XOrigin + MMsToCoord(X);
    C.Y := Brd.YOrigin + MMsToCoord(Y);
    C.EndModify;
End;
"""

MASK_APPLY = r"""
Procedure AddMaskRule(AName, Ref : String);
Var
    R : IPCB_Rule;
Begin
    R := PCBServer.PCBRuleFactory(eRule_SolderMaskExpansion);
    R.Name := AName;
    R.Scope1Expression := 'InComponent(''' + Ref + ''')';
    R.Scope2Expression := 'All';
    R.Expansion := MMsToCoord(0.0);
    R.NetScope := eNetScope_AnyNet;
    R.LayerKind := eRuleLayerKind_SameLayer;
    Brd.AddPCBObject(R);
End;

{ mark the pads' solder-mask caches invalid so the new rule reaches them (FeatherMaskCache / FabB_SyncRules2 pattern) }
Function RefreshMask(Ref : String) : Integer;
Var
    C  : IPCB_Component;
    GI : IPCB_GroupIterator;
    P  : IPCB_Pad;
    Ch : TPadCache;
Begin
    Result := 0;
    C := Brd.GetPcbComponentByRefDes(Ref);
    If C = Nil Then Exit;
    GI := C.GroupIterator_Create;
    GI.AddFilter_ObjectSet(MkSet(ePadObject));
    P := GI.FirstPCBObject;
    While P <> Nil Do
    Begin
        If P.Cache.SolderMaskExpansionValid <> eCacheManual Then
        Begin
            Ch := P.Cache;
            Ch.SolderMaskExpansionValid := eCacheInvalid;
            P.BeginModify;
            P.Cache := Ch;
            P.EndModify;
            Result := Result + 1;
        End;
        P := GI.NextPCBObject;
    End;
    C.GroupIterator_Destroy(GI);
End;

Procedure PreMask(Ref, PName : String);
Var
    k : Integer;
    v : Double;
Begin
    If DomRule(Ref, PName) <> 'SolderMaskExpansion' Then
        Fail('before: ' + Ref + '-' + PName + ' mask rule is "' + DomRule(Ref, PName) + '", expected SolderMaskExpansion (All, 0.05)');
    k := MaskCache(Ref, PName, v);
    If k = eCacheManual Then Fail('before: ' + Ref + '-' + PName + ' has a MANUAL mask expansion (a rule would not reach it)');
End;
"""

POSTRULE = r"""
Procedure PostRule(AName, Ref : String);
Var
    R : IPCB_Rule;
Begin
    If RuleCount(AName) <> 1 Then Fail('after: ' + IntToStr(RuleCount(AName)) + ' rules named ' + AName + ', expected 1');
    R := FindRule(AName);
    If R = Nil Then Exit;
    If R.Scope1Expression <> 'InComponent(''' + Ref + ''')' Then Fail('after: ' + AName + ' scope 1 is ' + R.Scope1Expression);
    If R.Scope2Expression <> 'All' Then Fail('after: ' + AName + ' scope 2 is ' + R.Scope2Expression);
    If Abs(CoordToMMs(R.Expansion)) > 0.0001 Then Fail('after: ' + AName + ' expansion reads ' + FloatToStr(CoordToMMs(R.Expansion)));
End;
"""


def fix1_script(P):
    m = P['moves'][0]
    new = (m['x'], m['y'])
    dot_new = (DOT_OLD[0] + m['dx'], round(DOT_OLD[1] + m['dy'], 4))
    rl = P['mask_rules']
    hdr = """{ FabB3_Fix1.pas -- GENERATED %s by tools/route/rev3/fix1/emit_fix1.py from fix1_plan.json (md5 %s); do not
  edit by hand. Fab B Rev 3 fix 1: the four Minimum Solder Mask Sliver violations (LD6-K / X1-1 0.034, LD6-A / X1-MH2
  0.034, LD6-K / X1-MH2 0.048, R84-2 / X1-MH1 0.066 Bottom).
    - LD6 Top LED0603 rot 180: origin %s -> %s (pure translation, %+.2f mm in y); its pads, its cathode dot
      (an LD6-owned Top Overlay arc, %s -> %s) and its hidden designator / comment ride along. No copper changes:
      the track ends and the FT-RXTX-LED via-in-pad stay inside the pads (fix1/gates).
    - new rules %s and %s: SolderMaskExpansion, scope InComponent, All, AnyNet, SameLayer, expansion 0 (1:1 openings,
      as SolderMaskExpansion_U1); a script-created rule lands at priority 1, above SolderMaskExpansion (All, 0.05).
      Then the 4 pads' mask caches are marked invalid so the rules reach them.
  Preconditions (nothing changes unless all hold): LD6 footprint, side, origin, rotation, hidden texts, 2 pads with
  their nets and places, its dot; R84 on the Bottom with pads 1/2 in place; neither rule exists; SolderMaskExpansion
  (All) is there once at 0.05; the 4 pads' dominant mask rule is SolderMaskExpansion and none is MANUAL.
  After: LD6 origin and pads (0.001 mm), R84 pads, the dot (moved with LD6, or left: either is legal), both rules read
  back; a miss is DO NOT SAVE. Dominant rule and cache per pad are reported (FabB3_Fix1Check checks them).
  RUN: focus the Rev 3 PcbDoc, Run Script FabB3_Fix1.PrjScr > Fix1; then FabB3_Fix1Check, FabB3_Fix1Conn, save. }
""" % (STAMP, PLAN_MD5[:8], E3_xy(OLD_LD6), E3_xy(new), m['dy'], E3_xy(DOT_OLD), E3_xy(dot_new), rl[0]['name'], rl[1]['name'])
    L = []
    a = L.append
    a('Procedure Fix1;')
    a('Var')
    a('    Why   : String;')
    a('    W     : String;')
    a('    C     : IPCB_Component;')
    a('    R     : IPCB_Rule;')
    a('    nC, k : Integer;')
    a('Begin')
    a("    Brd := GuardBoard('Fix1');")
    a('    If Brd = Nil Then Exit;')
    a("    Bad := '';")
    a('    NBad := 0;')
    a('    NPadOk := 0;')
    a("    Info := '';")
    a("    If CompOk('LD6', 'LED0603', False, 180.0, %s, %s, 0.002, Why) Then" % (f4(new[0]), f4(new[1])))
    a('    Begin')
    a("        ShowMessage('Fix1: LD6 is already at %s; nothing changed (was this script run before?).');" % E3_xy(new))
    a('        Exit;')
    a('    End;')
    a("    If Not CompOk('LD6', 'LED0603', False, 180.0, %s, %s, 0.002, Why) Then Fail('before: ' + Why);" % (f4(OLD_LD6[0]), f4(OLD_LD6[1])))
    a("    PreHidden('LD6', 2);")
    for n, (net, x, y) in LD6_PADS_OLD.items():
        a("    PrePad('LD6', '%s', '%s', %s, %s);" % (n, net, f4(x), f4(y)))
    a("    If DotWhere(%s, %s, %s, %s, W) <> 1 Then Fail('before: LD6 dot is ' + W + ', expected %s r 0.100 w 0.200');"
      % (f4(DOT_OLD[0]), f4(DOT_OLD[1]), f4(DOT_OLD[0]), f4(DOT_OLD[1]), E3_xy(DOT_OLD)))
    a("    C := Brd.GetPcbComponentByRefDes('R84');")
    a("    If C = Nil Then Fail('before: R84 is not on the board')")
    a("    Else If C.Layer <> eBottomLayer Then Fail('before: R84 is not on the Bottom side')")
    a("    Else If C.Pattern <> 'R0402' Then Fail('before: R84 footprint is ' + C.Pattern + ', expected R0402')")
    a("    Else If PadCount(C) <> 2 Then Fail('before: R84 has ' + IntToStr(PadCount(C)) + ' pads, expected 2');")
    for n, (net, x, y) in R84_PADS.items():
        a("    PrePad('R84', '%s', '%s', %s, %s);" % (n, net, f4(x), f4(y)))
    for r in P['mask_rules']:
        a("    If RuleCount('%s') <> 0 Then Fail('before: rule %s already exists (run once only)');" % (r['name'], r['name']))
    a("    If RuleCount('SolderMaskExpansion') <> 1 Then Fail('before: the board-wide rule SolderMaskExpansion is not there exactly once')")
    a('    Else')
    a('    Begin')
    a("        R := FindRule('SolderMaskExpansion');")
    a("        If R.Scope1Expression <> 'All' Then Fail('before: SolderMaskExpansion scope 1 is ' + R.Scope1Expression + ', expected All');")
    a("        If Abs(CoordToMMs(R.Expansion) - 0.05) > 0.0005 Then Fail('before: SolderMaskExpansion is ' + FloatToStr(CoordToMMs(R.Expansion)) + ' mm, expected 0.05');")
    a('    End;')
    for r in P['mask_rules']:
        for pd in r['pads']:
            ref, pn = pd.split('-')
            a("    PreMask('%s', '%s');" % (ref, pn))
    a('    If NBad > 0 Then')
    a('    Begin')
    a("        ShowMessage('Refusing (Fix1): ' + IntToStr(NBad) + ' precondition(s) failed; NOTHING was changed.' + #13#10 + Bad);")
    a('        Exit;')
    a('    End;')
    a('')
    a('    { ---- apply ---- }')
    a('    PCBServer.PreProcess;')
    a('    Try')
    a("        PlaceXY('LD6', %s, %s);" % (f4(new[0]), f4(new[1])))
    for r in P['mask_rules']:
        a("        AddMaskRule('%s', '%s');" % (r['name'], r['scope'].split("'")[1]))
    a('    Finally')
    a('        PCBServer.PostProcess;')
    a('    End;')
    a('    nC := 0;')
    for r in P['mask_rules']:
        a("    nC := nC + RefreshMask('%s');" % r['scope'].split("'")[1])
    a('    Brd.ViewManager_FullUpdate;')
    a('')
    a('    { ---- after ---- }')
    a("    If Not CompOk('LD6', 'LED0603', False, 180.0, %s, %s, 0.002, Why) Then Fail('after: ' + Why);" % (f4(new[0]), f4(new[1])))
    for n, (net, x, y) in LD6_PADS_OLD.items():
        a("    VPad('LD6', '%s', '%s', %s, %s);" % (n, net, f4(x + m['dx']), f4(y + m['dy'])))
    for n, (net, x, y) in R84_PADS.items():
        a("    VPad('R84', '%s', '%s', %s, %s);" % (n, net, f4(x), f4(y)))
    a("    k := DotWhere(%s, %s, %s, %s, W);" % (f4(dot_new[0]), f4(dot_new[1]), f4(DOT_OLD[0]), f4(DOT_OLD[1])))
    a("    If k = 1 Then Info := Info + 'LD6 dot moved with LD6 to ' + W + '; '")
    a("    Else If k = 2 Then Info := Info + 'LD6 dot stayed at ' + W + ' (legal too: fix1/silk_fix1.py); '")
    a("    Else Fail('after: LD6 dot is ' + W + ', expected %s or %s');" % (E3_xy(dot_new), E3_xy(DOT_OLD)))
    for r in P['mask_rules']:
        a("    PostRule('%s', '%s');" % (r['name'], r['scope'].split("'")[1]))
    a("    If RuleCount('SolderMaskExpansion') <> 1 Then Fail('after: SolderMaskExpansion (All) count changed');")
    npads = sum(len(r['pads']) for r in P['mask_rules'])
    a("    If nC <> %d Then Fail('after: ' + IntToStr(nC) + ' pad mask caches invalidated, expected %d');" % (npads, npads))
    for r in P['mask_rules']:
        for pd in r['pads']:
            ref, pn = pd.split('-')
            a("    Info := Info + #13#10 + MaskInfo('%s', '%s');" % (ref, pn))
    a('    If NBad > 0 Then')
    a("        ShowMessage('DO NOT SAVE (Fix1): ' + IntToStr(NBad) + ' check(s) failed. Close the PcbDoc WITHOUT saving and reopen it.' + #13#10 + Bad)")
    a('    Else')
    a("        ShowMessage('Fix1 OK: LD6 at %s, pads ' + IntToStr(NPadOk) + ' of 4 within 0.001 mm; rules %s and %s added (0 mm), ' +"
      % (E3_xy(new), P['mask_rules'][0]['name'], P['mask_rules'][1]['name']))
    a("            IntToStr(nC) + ' pad mask caches invalidated; ' + Info + #13#10 + 'Next: FabB3_Fix1Check (expect PASS), FabB3_Fix1Conn, then save.');")
    a('End;')
    body = VARS + E3.GUARD + E3.HELPERS + E3.PADS + PLACE + EXTRA + MASK_APPLY + POSTRULE + '\n' + '\n'.join(L) + '\n'
    return hdr, body


def check_script(P):
    m = P['moves'][0]
    new = (m['x'], m['y'])
    dot_new = (DOT_OLD[0] + m['dx'], round(DOT_OLD[1] + m['dy'], 4))
    hdr = """{ FabB3_Fix1Check.pas -- GENERATED %s by tools/route/rev3/fix1/emit_fix1.py from fix1_plan.json (md5 %s); do not
  edit by hand. READ-ONLY probe for fix 1 (changes nothing): LD6 at %s with its pads, R84's pads, the LD6 dot, both new
  rules (once, scope, 0 mm, enabled), the dominant SolderMaskExpansion rule of LD6-K/A and R84-1/2 is the new rule and
  their mask cache, when computed, reads 0; control pads keep their old rules (X1-1 / MH1 / MH2, R81-1, R136-1:
  SolderMaskExpansion; U2-49: SolderMaskExpansion_U2), so the new scopes caught nothing else. Run after FabB3_Fix1 and
  again after the save / close / mark / reopen. Procedure Fix1Check. }
""" % (STAMP, PLAN_MD5[:8], E3_xy(new))
    L = []
    a = L.append
    a('Procedure Fix1Check;')
    a('Var')
    a('    Why : String;')
    a('    W   : String;')
    a('    k   : Integer;')
    a('    v   : Double;')
    a('Begin')
    a("    Brd := GuardBoard('Fix1Check');")
    a('    If Brd = Nil Then Exit;')
    a("    Bad := '';")
    a('    NBad := 0;')
    a('    NPadOk := 0;')
    a("    Info := '';")
    a("    If Not CompOk('LD6', 'LED0603', False, 180.0, %s, %s, 0.002, Why) Then Fail(Why);" % (f4(new[0]), f4(new[1])))
    for n, (net, x, y) in LD6_PADS_OLD.items():
        a("    VPad('LD6', '%s', '%s', %s, %s);" % (n, net, f4(x + m['dx']), f4(y + m['dy'])))
    for n, (net, x, y) in R84_PADS.items():
        a("    VPad('R84', '%s', '%s', %s, %s);" % (n, net, f4(x), f4(y)))
    a("    k := DotWhere(%s, %s, %s, %s, W);" % (f4(dot_new[0]), f4(dot_new[1]), f4(DOT_OLD[0]), f4(DOT_OLD[1])))
    a("    If k = 0 Then Fail('LD6 dot is ' + W) Else Info := Info + 'LD6 dot ' + W + #13#10;")
    for r in P['mask_rules']:
        a("    PostRule('%s', '%s');" % (r['name'], r['scope'].split("'")[1]))
    for r in P['mask_rules']:
        for pd in r['pads']:
            ref, pn = pd.split('-')
            a("    If DomRule('%s', '%s') <> '%s' Then Fail('%s mask rule is ' + DomRule('%s', '%s') + ', expected %s');"
              % (ref, pn, r['name'], pd, ref, pn, r['name']))
            a("    k := MaskCache('%s', '%s', v);" % (ref, pn))
            a("    If k = eCacheManual Then Fail('%s mask is MANUAL')" % pd)
            a("    Else If (k <> eCacheInvalid) And (Abs(v) > 0.0001) Then Fail('%s mask cache reads ' + FormatFloat('0.0000', v) + ' mm, expected 0');" % pd)
            a("    Info := Info + MaskInfo('%s', '%s') + #13#10;" % (ref, pn))
    for ref, pn, rn in CONTROLS:
        a("    If DomRule('%s', '%s') <> '%s' Then Fail('control %s-%s mask rule is ' + DomRule('%s', '%s') + ', expected %s');"
          % (ref, pn, rn, ref, pn, ref, pn, rn))
    a('    If NBad > 0 Then')
    a("        ShowMessage('Fix1Check FAIL: ' + IntToStr(NBad) + ' check(s):' + #13#10 + Bad + #13#10 + Info)")
    a('    Else')
    a("        ShowMessage('Fix1Check PASS: LD6 + R84 ' + IntToStr(NPadOk) + ' of 4 pads in place, both rules on the 4 pads, controls unchanged.' + #13#10 + Info);")
    a('End;')
    body = VARS + E3.GUARD + E3.HELPERS + E3.PADS + EXTRA + POSTRULE + '\n' + '\n'.join(L) + '\n'
    return hdr, body


def conn_script():
    src = open(os.path.join(TOOLS, 'FabB3_RebuildConn.pas'), newline='').read()
    i = src.index('}') + 1
    body = src[i:]
    old_log = 'C:' + chr(92).join(['', 'Users', 'tambe', 'Documents', 'Electronics', 'Zulu_A7', 'Zulu_A7_Fab_B', 'Rev_3',
                                   'tools', 'connections_after_rev3.txt'])
    assert body.count(old_log) == 1 and body.count('RebuildConnR3') == 2, 'FabB3_RebuildConn.pas changed'
    body = body.replace(old_log, LOG).replace('RebuildConnR3', 'RebuildConnF1')
    hdr = """{ FabB3_Fix1Conn.pas -- GENERATED %s by tools/route/rev3/fix1/emit_fix1.py from FabB3_RebuildConn.pas; do not edit
  by hand. Same body (invalidate every net and re-analyse, remove the remaining connection objects, re-analyse, list
  survivors = real opens); only the procedure name (RebuildConnF1, so Altium's compiled-script cache of RebuildConnR3 is
  not reused) and the log (tools/route/rev3/fix1/connections_after_fix1.txt) differ. Fix 1 changes no copper, so the
  expected log is "removed 0 after first re-analysis; 0 after second". Run after FabB3_Fix1Check, then save. }
""" % STAMP
    return hdr, body


def E3_xy(p):
    return '(%s, %s)' % (f4(p[0]), f4(p[1]))


def read_back(P, t_fix, t_chk, t_conn):
    """every number and name the scripts carry, against the plan; independent regexes on the written text"""
    m = P['moves'][0]
    probs = []
    for t, nm in ((t_fix, 'Fix1'), (t_chk, 'Fix1Check'), (t_conn, 'Fix1Conn')):
        if t.count('Function TargetPath') != 1 or 'EndsWithTarget(Doc.DM_FullPath)' not in t or \
                'EndsWithTarget(Result.FileName)' not in t or "'Rev_1_2'" not in t:
            probs.append(nm + ': ENDS-WITH Rev 3 guard missing')
        if 'Pos(' in t and 'Rev_2' in t:
            probs.append(nm + ': a contains-guard / Rev_2 path')
    # every routine called is declared in the script or is a DelphiScript / Altium built-in (an undeclared name is fatal)
    builtin = {'ShowMessage', 'IntToStr', 'FloatToStr', 'FormatFloat', 'CoordToMMs', 'MMsToCoord', 'MkSet', 'Abs', 'Copy',
               'Length', 'UpperCase', 'Chr', 'Layer2String', 'GetWorkspace', 'If', 'And', 'Or', 'Not'}
    for t, nm in ((t_fix, 'Fix1'), (t_chk, 'Fix1Check'), (t_conn, 'Fix1Conn')):
        code = re.sub(r"'[^']*'", "''", re.sub(r'\{[^}]*\}', '', t))
        decl = set(re.findall(r'^(?:Function|Procedure) (\w+)', code, re.M))
        calls = set(re.findall(r'(?<![.\w])([A-Z]\w*)\s*\(', code))
        und = sorted(calls - decl - builtin)
        if und:
            probs.append(nm + ': undeclared routines ' + ', '.join(und))
    # Fix1: the move
    pl = re.findall(r"PlaceXY\('(\w+)', ([\d.]+), ([\d.]+)\)", t_fix)
    if pl != [(m['ref'], f4(m['x']), f4(m['y']))]:
        probs.append('PlaceXY %r' % pl)
    pre = re.findall(r"PrePad\('(\w+)', '(\w+)', '([^']*)', ([\d.]+), ([\d.]+)\)", t_fix)
    want_pre = [('LD6', n, net, f4(x), f4(y)) for n, (net, x, y) in LD6_PADS_OLD.items()] + \
               [('R84', n, net, f4(x), f4(y)) for n, (net, x, y) in R84_PADS.items()]
    if sorted(pre) != sorted(want_pre):
        probs.append('PrePad %r' % pre)
    base = {(p['ref'], p['pad']): p for p in json.load(open(os.path.join(R3, 'final', 'model_saved.json')))['pads']}
    res = {(p['ref'], p['pad']): p for p in json.load(open(os.path.join(HERE, 'model_fix1.json')))['pads']}
    for ref, n, net, x, y in pre:
        b = base[(ref, n)]
        if b['net'] != net or abs(b['x'] - float(x)) > 1e-4 or abs(b['y'] - float(y)) > 1e-4:
            probs.append('PrePad %s-%s vs model_saved %r' % (ref, n, (b['net'], b['x'], b['y'])))
    for t, nm in ((t_fix, 'Fix1'), (t_chk, 'Fix1Check')):
        vp = re.findall(r"VPad\('(\w+)', '(\w+)', '([^']*)', ([\d.]+), ([\d.]+)\)", t)
        if len(vp) != 4:
            probs.append(nm + ' VPad count %d' % len(vp))
        for ref, n, net, x, y in vp:
            r = res[(ref, n)]
            if r['net'] != net or abs(r['x'] - float(x)) > 1e-4 or abs(r['y'] - float(y)) > 1e-4:
                probs.append('%s VPad %s-%s vs model_fix1 %r' % (nm, ref, n, (r['net'], r['x'], r['y'])))
        co = re.findall(r"CompOk\('LD6', 'LED0603', False, 180\.0, ([\d.]+), ([\d.]+)", t)
        if (f4(m['x']), f4(m['y'])) not in co:
            probs.append(nm + ' CompOk new origin missing %r' % co)
    co = re.findall(r"CompOk\('LD6', 'LED0603', False, 180\.0, ([\d.]+), ([\d.]+)", t_fix)
    if (f4(m['x'] - m['dx']), f4(m['y'] - m['dy'])) not in co:
        probs.append('Fix1 CompOk old origin missing %r' % co)
    # rules
    ad = re.findall(r"AddMaskRule\('(\w+)', '(\w+)'\)", t_fix)
    want = [(r['name'], r['scope'].split("'")[1]) for r in P['mask_rules']]
    if ad != want:
        probs.append('AddMaskRule %r' % ad)
    if any(r['expansion_mm'] != 0.0 for r in P['mask_rules']) or 'R.Expansion := MMsToCoord(0.0);' not in t_fix:
        probs.append('rule expansion is not 0')
    for t, nm in ((t_fix, 'Fix1'), (t_chk, 'Fix1Check')):
        pr = re.findall(r"PostRule\('(\w+)', '(\w+)'\)", t)
        if pr != want:
            probs.append(nm + ' PostRule %r' % pr)
    rf = re.findall(r"RefreshMask\('(\w+)'\)", t_fix)
    if rf != [w[1] for w in want]:
        probs.append('RefreshMask %r' % rf)
    dom = re.findall(r"If DomRule\('(\w+)', '(\w+)'\) <> '(\w+)'", t_chk)
    want_dom = [(pd.split('-')[0], pd.split('-')[1], r['name']) for r in P['mask_rules'] for pd in r['pads']] + CONTROLS
    if dom != want_dom:
        probs.append('Fix1Check DomRule %r' % dom)
    # nothing in Fix1 touches copper: no factory other than the rule factory, no RemovePCBObject
    for bad in ('PCBObjectFactory', 'RemovePCBObject', '.Net :=', 'SaveToFile', 'FileSave'):
        if bad in t_fix or bad in t_chk:
            probs.append('unexpected %r in Fix1 / Fix1Check' % bad)
    for bad in ('PCBObjectFactory', 'PCBRuleFactory', 'BeginModify', '.X :=', '.Y :='):
        if bad in t_chk:
            probs.append('Fix1Check is not read-only: %r' % bad)
    # Fix1Conn
    cb = t_conn.split('}', 1)[1]          # body, after the header comment (which names RebuildConnR3 on purpose)
    if 'Procedure RebuildConnF1;' not in cb or "GuardBoard('RebuildConnF1')" not in cb or cb.count(LOG) != 1 \
            or 'RebuildConnR3' in cb or 'connections_after_rev3' in cb:
        probs.append('Fix1Conn name / log')
    # the copper delta is empty, so no copper script
    if any(P[k] for k in ('remove', 'remove_vias', 'tracks', 'vias')):
        probs.append('the plan has copper: FabBCopper_Rev3Fix1 is needed')
    return probs


def main():
    assert md5(PLAN_P) == PLAN_MD5, ('fix1_plan.json changed', md5(PLAN_P))
    P = json.load(open(PLAN_P))
    assert len(P['moves']) == 1 and P['moves'][0]['ref'] == 'LD6' and len(P['mask_rules']) == 2
    assert not any(P[k] for k in ('remove', 'remove_vias', 'tracks', 'vias')), 'copper delta not empty'
    h, b = fix1_script(P)
    t1 = write('FabB3_Fix1', h, b, 'Fix1')
    h, b = check_script(P)
    t2 = write('FabB3_Fix1Check', h, b, 'Fix1Check')
    h, b = conn_script()
    t3 = write('FabB3_Fix1Conn', h, b, 'RebuildConnF1')
    probs = read_back(P, t1, t2, t3)
    for t, n in ((t1, 'FabB3_Fix1'), (t2, 'FabB3_Fix1Check'), (t3, 'FabB3_Fix1Conn')):
        on_disk = open(os.path.join(TOOLS, n + '.pas'), newline='').read()
        if on_disk != t:
            probs.append(n + ' on disk differs from the generated text')
        if '\r' in on_disk:
            probs.append(n + ' has CR')
    print('read-back: %s' % ('OK, 0 problems' if not probs else '%d PROBLEMS' % len(probs)))
    for p in probs:
        print('  ', p)
    return 1 if probs else 0


if __name__ == '__main__':
    sys.exit(main())
