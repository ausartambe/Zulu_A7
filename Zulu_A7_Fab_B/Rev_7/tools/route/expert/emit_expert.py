"""emit_expert.py WHAT ...  -- writes the Altium scripts of the finishing pass into tools/ (FabB7X_*.pas, .PrjScr).
  place  PART.json ...            FabB7X_Place   procedure PlaceExpert   the moved capacitors (side, rotation, place), pads checked to 0.001 mm
  areas  PART.json ...            FabB7X_Areas   procedures AreaRules, SupplyAreas, GroundFill
  copper SCRATCH PART.json ...    FabB7X_Copper  procedure CopperExpert  (made by human_route/altium/emit_rev7.py from the difference of base and plan)
  silk   silk.json                FabB7X_Silk    procedure SilkExpert    labels, marks, hidden designators
  layers                          FabB7X_Layers  procedure LayerNames
  probe                           FabB7X_ProbeN  one property name each, tried on the L2 plane without changing it
Altium compiles a script file once per session: after a change use a new name (option --suffix 2)."""
import json, os, sys
sys.dont_write_bytecode = True
import xp
TOOLS = xp.HERE + '/../..'; sfx = ''
LAYER = {'Top Layer': 'eTopLayer', 'L2-GND': 'eMidLayer3', 'L3-SIG': 'eMidLayer1', 'L4-SIG': 'eMidLayer2', 'L5-VCC3V3': 'eMidLayer4', 'Bottom Layer': 'eBottomLayer'}
HEAD = r'''
Var
    Brd  : IPCB_Board;
    Bad  : String;
    NBad : Integer;
    Hit  : IPCB_Text;

Function OnRev7(Who : String) : Boolean;
Var
    Doc : IDocument;
Begin
    Result := False; Bad := ''; NBad := 0;
    Doc := GetWorkspace.DM_FocusedDocument;
    If Doc <> Nil Then
        If Pos('\Zulu_A7_Fab_B\Rev_7\Imported zulu_a7.PrjPcb\zulu_a7_fab_b.PcbDoc', Doc.DM_FullPath) > 0 Then Result := True;
    If Result Then Brd := PCBServer.GetCurrentPCBBoard
    Else ShowMessage('Refusing (' + Who + '): focus Zulu_A7_Fab_B\Rev_7\Imported zulu_a7.PrjPcb\zulu_a7_fab_b.PcbDoc first; nothing changed.');
End;

Procedure Fail(S : String);
Begin
    NBad := NBad + 1;
    If NBad <= 25 Then Bad := Bad + S + #13#10;
End;

Function NetByName(AName : String) : IPCB_Net;
Var
    It : IPCB_BoardIterator;
    N  : IPCB_Net;
Begin
    Result := Nil;
    It := Brd.BoardIterator_Create;
    It.AddFilter_ObjectSet(MkSet(eNetObject)); It.AddFilter_LayerSet(AllLayers); It.AddFilter_Method(eProcessAll);
    N := It.FirstPCBObject;
    While N <> Nil Do Begin If N.Name = AName Then Result := N; N := It.NextPCBObject; End;
    Brd.BoardIterator_Destroy(It);
End;
'''
PLACE = r'''
Function PadXY(C : IPCB_Component; PName : String; X, Y : Double) : Boolean;
Var
    It : IPCB_GroupIterator;
    P  : IPCB_Pad;
Begin
    Result := False;
    It := C.GroupIterator_Create;
    It.AddFilter_ObjectSet(MkSet(ePadObject));
    P := It.FirstPCBObject;
    While P <> Nil Do
    Begin
        If P.Name = PName Then
            If (Abs(CoordToMMs(P.X - Brd.XOrigin) - X) <= 0.002) And (Abs(CoordToMMs(P.Y - Brd.YOrigin) - Y) <= 0.002) Then Result := True;
        P := It.NextPCBObject;
    End;
    C.GroupIterator_Destroy(It);
End;

Function PadOf(C : IPCB_Component; PName : String) : IPCB_Pad;
Var
    It : IPCB_GroupIterator;
    P  : IPCB_Pad;
Begin
    Result := Nil;
    It := C.GroupIterator_Create;
    It.AddFilter_ObjectSet(MkSet(ePadObject));
    P := It.FirstPCBObject;
    While P <> Nil Do Begin If P.Name = PName Then Result := P; P := It.NextPCBObject; End;
    C.GroupIterator_Destroy(It);
End;

Procedure Pre(Ref, N1, N2 : String; X1, Y1, X2, Y2 : Double);
Var
    C : IPCB_Component;
Begin
    C := Brd.GetPcbComponentByRefDes(Ref);
    If C = Nil Then Begin Fail(Ref + ' is not on the board'); Exit; End;
    If Not (PadXY(C, '1', X1, Y1) And PadXY(C, '2', X2, Y2)) Then Fail(Ref + ' is not at its old place');
    If (PadOf(C, '1').Net.Name <> N1) Or (PadOf(C, '2').Net.Name <> N2) Then Fail(Ref + ' has other nets than expected');
End;

{ side, then each of the four rotations with pad 1 on its place, until pad 2 lands too }
Procedure Put(Ref : String; Bot : Boolean; X1, Y1, X2, Y2 : Double);
Var
    C : IPCB_Component;
    P : IPCB_Pad;
    k : Integer;
    Ok : Boolean;
Begin
    C := Brd.GetPcbComponentByRefDes(Ref);
    If Bot And (C.Layer <> eBottomLayer) Then Begin C.BeginModify; C.Layer := eBottomLayer; C.EndModify; End;
    If (Not Bot) And (C.Layer <> eTopLayer) Then Begin C.BeginModify; C.Layer := eTopLayer; C.EndModify; End;
    Ok := False; k := 0;
    While (Not Ok) And (k < 4) Do
    Begin
        C.BeginModify; C.Rotation := 90 * k; C.EndModify;
        P := PadOf(C, '1');
        C.BeginModify;
        C.X := C.X + Brd.XOrigin + MMsToCoord(X1) - P.X; C.Y := C.Y + Brd.YOrigin + MMsToCoord(Y1) - P.Y;
        C.EndModify;
        Ok := PadXY(C, '1', X1, Y1) And PadXY(C, '2', X2, Y2);
        k := k + 1;
    End;
    If Not Ok Then Fail(Ref + ': pads do not land') Else Bad := Bad + Ref + ' rotation ' + IntToStr(90 * (k - 1)) + '; ';
    C.GraphicallyInvalidate;
End;
'''


def lit(s, n=180):
    """a Delphi string literal holds at most 255 characters: long scopes are joined from pieces"""
    c = [s[i:i + n] for i in range(0, len(s), n)]; return (' +' + chr(10) + '        ').join("'%s'" % x.replace("'", "''") for x in c)

MECH = [(1, 'Board Outline'), (3, 'Part Outlines 1'), (4, 'Part Outlines 2'), (7, 'Footprint Drawing 1'), (8, 'Footprint Drawing 2'), (13, '3D Bodies'), (16, 'Connector Edge')]


def write(name, body, note):
    n = 'FabB7X_%s%s' % (name, sfx)
    t = '{ %s.pas -- GENERATED by tools/route/expert/emit_expert.py; do not edit by hand.\n  %s }\n' % (n, note) + HEAD + body
    open(TOOLS + '/%s.pas' % n, 'w', newline='\r\n', encoding='ascii').write(t)
    open(TOOLS + '/%s.PrjScr' % n, 'w', newline='\r\n').write('[Design]\nVersion=1.0\n\n[Document1]\nDocumentPath=%s.pas\n' % n); print('wrote', n, len(t.splitlines()), 'lines')


def place(parts):
    M = xp.base(); tp = {(q['ref'], q['pad']): q for q in M['tp']}; mv = [m for p in parts for m in p.get('moves', [])]
    L = ['', 'Procedure PlaceExpert;', 'Begin', "    If Not OnRev7('PlaceExpert') Then Exit;"]
    for m in mv:
        a, b = tp[(m['ref'], '1')], tp[(m['ref'], '2')]; L.append("    Pre('%s', '%s', '%s', %.4f, %.4f, %.4f, %.4f);" % (m['ref'], a['net'], b['net'], a['x'], a['y'], b['x'], b['y']))
    L += ["    If NBad > 0 Then Begin ShowMessage('Refusing (PlaceExpert), nothing changed:' + #13#10 + Bad); Exit; End;", '    PCBServer.PreProcess;']
    for m in mv: L.append("    Put('%s', %s, %.4f, %.4f, %.4f, %.4f);" % (m['ref'], m['layer'] == 'Bottom Layer', *m['pads']['1'], *m['pads']['2']))
    L += ['    PCBServer.PostProcess;', '    Brd.ViewManager_FullUpdate;',
          "    If NBad > 0 Then ShowMessage('DO NOT SAVE (PlaceExpert): ' + #13#10 + Bad) Else ShowMessage('PlaceExpert OK, %d parts: ' + Bad);" % len(mv), 'End;', '']
    write('Place', PLACE + '\n'.join(L), 'Moves %d capacitors of the finishing pass: %s.' % (len(mv), ', '.join(m['ref'] for m in mv)))


GND_AREAS = [   # Top without the FPGA field and its south fan-out: only scraps would fit between those tracks
    ('GND_TOP', 'Top Layer', [(.4, .4), (41.3, .4), (41.3, 17.0), (51.5, 17.0), (51.5, .4), (68.18, .4), (68.18, 25.0), (.4, 25.0)]),
    ('GND_BOTTOM', 'Bottom Layer', [(.4, .4), (68.18, .4), (68.18, 25.0), (.4, 25.0)])]
GN = ' Or '.join("InNamedPolygon('%s')" % a[0] for a in GND_AREAS)
EP = "(Name = 'U2-EP') Or (Name = 'U8-29')"
RULES = r'''
Function HasRule(AName : String) : Boolean;
Var
    It : IPCB_BoardIterator;
    R  : IPCB_Rule;
Begin
    Result := False;
    It := Brd.BoardIterator_Create;
    It.AddFilter_ObjectSet(MkSet(eRuleObject)); It.AddFilter_LayerSet(AllLayers); It.AddFilter_Method(eProcessAll);
    R := It.FirstPCBObject;
    While R <> Nil Do Begin If R.Name = AName Then Result := True; R := It.NextPCBObject; End;
    Brd.BoardIterator_Destroy(It);
End;

Procedure Clr(AName, S1, S2 : String; G : Double);
Var
    R : IPCB_Rule;
Begin
    R := PCBServer.PCBRuleFactory(eRule_Clearance);
    R.Name := AName; R.Scope1Expression := S1; R.Scope2Expression := S2;
    R.NetScope := eNetScope_DifferentNetsOnly; R.LayerKind := eRuleLayerKind_SameLayer; R.Gap := MMsToCoord(G);
    Brd.AddPCBObject(R);
    Bad := Bad + R.Name + ' priority ' + IntToStr(R.Priority) + '; ';
End;

{ Spokes = 0 means a solid joint }
Procedure Con(AName, S1, S2 : String; Spokes : Integer; W, G : Double);
Var
    R : IPCB_Rule;
Begin
    R := PCBServer.PCBRuleFactory(eRule_PolygonConnectStyle);
    R.Name := AName; R.Scope1Expression := S1; R.Scope2Expression := S2;
    R.NetScope := eNetScope_AnyNet; R.LayerKind := eRuleLayerKind_SameLayer;
    If Spokes = 0 Then R.ConnectStyle := eDirectConnectToPlane
    Else Begin R.ConnectStyle := eReliefConnectToPlane; R.ReliefEntries := Spokes; R.ReliefConductorWidth := MMsToCoord(W); R.ReliefAirGap := MMsToCoord(G); End;
    Brd.AddPCBObject(R);
    Bad := Bad + R.Name + ' priority ' + IntToStr(R.Priority) + '; ';
End;

Function PolyCount(AName : String) : Integer;
Var
    It : IPCB_BoardIterator;
    P  : IPCB_Polygon;
Begin
    Result := 0;
    It := Brd.BoardIterator_Create;
    It.AddFilter_ObjectSet(MkSet(ePolyObject)); It.AddFilter_LayerSet(AllLayers); It.AddFilter_Method(eProcessAll);
    P := It.FirstPCBObject;
    While P <> Nil Do Begin If (AName = '') Or (P.Name = AName) Then Result := Result + 1; P := It.NextPCBObject; End;
    Brd.BoardIterator_Destroy(It);
End;

Function NewArea(AName, ANet : String; L : TLayer; N : Integer; Neck : Double; Isl : Boolean) : IPCB_Polygon;
Var
    P : IPCB_Polygon;
Begin
    P := PCBServer.PCBObjectFactory(ePolyObject, eNoDimension, eCreate_Default);
    P.Layer := L; P.Net := NetByName(ANet); P.Name := AName;
    If P.Net = Nil Then Fail(AName + ': net ' + ANet + ' not found');
    P.PolygonType := eSignalLayerPolygon; P.PolyHatchStyle := ePolySolid; P.PourOver := ePolygonPourOver_SameNet;
    P.RemoveDead := True; P.RemoveNarrowNecks := True; P.NeckWidthThreshold := MMsToCoord(Neck); P.RemoveIslandsByArea := Isl;
    P.TrackSize := MMsToCoord(0.10); P.Grid := MMsToCoord(0.05); P.PointCount := N;
    If Isl Then P.IslandAreaThreshold := 124000000000.0;      { 0.80 mm2 in square coordinates of 1/10000 mil }
    Result := P;
End;

Procedure Pt(P : IPCB_Polygon; i : Integer; X, Y : Double);
Var
    Seg : TPolySegment;
Begin
    Seg := P.Segments[i];
    Seg.Kind := ePolySegmentLine; Seg.vx := Brd.XOrigin + MMsToCoord(X); Seg.vy := Brd.YOrigin + MMsToCoord(Y);
    P.Segments[i] := Seg;
End;

{ Altium keeps a closing corner behind the last one; left alone it sits on the board origin and pulls a spike through the area }
Procedure Done(P : IPCB_Polygon);
Var
    Seg : TPolySegment;
Begin
    Seg := P.Segments[0]; P.Segments[P.PointCount] := Seg;
    Brd.AddPCBObject(P);
    PCBServer.SendMessageToRobots(Brd.I_ObjectAddress, c_Broadcast, PCBM_BoardRegisteration, P.I_ObjectAddress);
    P.SetState_CopperPourInvalid;
    P.Rebuild;
End;
'''


def areas(parts):
    P = [q for p in parts for q in p.get('polys', [])]; names = [p['name'] for p in P]; assert len(set(names)) == len(names)
    inn = lambda ns: ' Or '.join("InNamedPolygon('%s')" % n for n in ns); by = {}
    for p in P: by.setdefault(round(p['clr'], 3), []).append(p['name'])
    small = sorted({t['ref'] for t in xp.base()['tp'] if t['net'] == 'GND' and not t['drill'] and t['ref'][0] in 'CR' and max(max(z['w'], z['h']) for z in t['layers'].values()) < .31})
    relief = sorted({r for p in P for r in p.get('relief', [])}); comps = lambda l: ' Or '.join("InComponent('%s')" % r for r in l)
    clr = lambda n, a, b, g: "    Clr('%s', %s, %s, %.3f);" % (n, lit(a), lit(b), g)
    con = lambda n, a, b, k, w=0, g=0: "    Con('%s', %s, %s, %d, %.2f, %.2f);" % (n, lit(a), lit(b), k, w, g)
    B = ['', 'Procedure AreaRules;', 'Begin', "    If Not OnRev7('AreaRules') Then Exit;",
         "    If HasRule('Clearance_GND_FILL') Then Begin ShowMessage('Refusing (AreaRules): the rules are there already; nothing changed.'); Exit; End;", '    PCBServer.PreProcess;',
         '    { created first = lowest priority of the new ones }', clr('Clearance_GND_FILL', GN, 'All', .20), clr('Clearance_GND_FILL_HOLES', GN, 'IsThruPin', .25),
         clr('Clearance_GND_FILL_USB', GN, "InNet('USB_D_P') Or InNet('USB_D_N')", .30)]
    B += [clr('Clearance_PWR_%03d' % round(c * 1000), inn(ns), 'All', c) for c, ns in sorted(by.items(), reverse=True)]
    # HasFootprint matches components, not pads (Altium docs), so the 0201 parts are named one by one
    B.append(clr('Clearance_GND_FILL_PWR', GN, inn(names), .20))
    # all other pads of the GND fill keep the board's own rule PolygonConnect: 4 spokes of 0.15 mm, gap 0.20 mm
    # the second object of a connect rule is the pour itself: InNamedPolygon only answers for its pieces, so the rule never matched (seen 2026-12-24).  Scoped by pad, second object All:
    # only pads on Top / Bottom are meant, and these nets have no other copper area on those layers; drilled pads keep the 4 spokes
    nets = sorted({p['net'] for p in P}); smd = 'IsPad And Not IsThruPin And (%s)' % ' Or '.join("InNet('%s')" % n for n in nets)
    B += [con('PolygonConnect_GND_0201', comps(small), 'All', 2, .15, .2), con('PolygonConnect_GND_EP', EP, 'All', 0), con('PolygonConnect_PWR', smd, 'All', 0)]
    if relief: B.append(con('PolygonConnect_PWR_SMALL', comps(relief), inn(names), 2, .25, .2))
    B += ['    PCBServer.PostProcess;', "    ShowMessage('AreaRules: ' + Bad);", 'End;', '', 'Procedure SupplyAreas;', 'Var', '    P : IPCB_Polygon;', 'Begin', "    If Not OnRev7('SupplyAreas') Then Exit;",
          "    If Not HasRule('Clearance_GND_FILL_PWR') Then Begin ShowMessage('Refusing: run AreaRules first; nothing changed.'); Exit; End;",
          "    If PolyCount('') <> 2 Then Begin ShowMessage('Refusing (SupplyAreas): expected the 2 planes only, found ' + IntToStr(PolyCount('')) + ' areas.'); Exit; End;",
          '    PCBServer.SystemOptions.PolygonRepour := eAlwaysRepour;', '    PCBServer.PreProcess;']
    def draw(name, net, layer, o, neck, isl):
        r = ["    P := NewArea('%s', '%s', %s, %d, %.3f, %s);" % (name, net, LAYER[layer], len(o), neck, isl)]
        return r + ['    Pt(P, %d, %.4f, %.4f);' % (i, x, y) for i, (x, y) in enumerate(o)] + ['    Done(P);']
    for p in P: B += draw(p['name'], p['net'], p['layer'], p['outline'], p.get('minw', .2), False)
    B += ['    PCBServer.PostProcess;', '    Brd.ViewManager_FullUpdate;', "    If NBad > 0 Then ShowMessage('DO NOT SAVE: ' + #13#10 + Bad);", "    ShowMessage('SupplyAreas: ' + IntToStr(PolyCount('')) + ' areas on the board, expected %d.');" % (len(P) + 2), 'End;', '',
          'Procedure GroundFill;', 'Var', '    P : IPCB_Polygon;', 'Begin', "    If Not OnRev7('GroundFill') Then Exit;",
          "    If Not HasRule('Clearance_GND_FILL_PWR') Then Begin ShowMessage('Refusing: run AreaRules first; nothing changed.'); Exit; End;",
          "    If PolyCount('') <> %d Then Begin ShowMessage('Refusing (GroundFill): expected %d areas, found ' + IntToStr(PolyCount(''))); Exit; End;" % (len(P) + 2, len(P) + 2),
          '    PCBServer.SystemOptions.PolygonRepour := eAlwaysRepour;', '    PCBServer.PreProcess;']
    for n, l, o in GND_AREAS: B += draw(n, 'GND', l, o, .2, True)
    B += ['    PCBServer.PostProcess;', '    Brd.ViewManager_FullUpdate;', "    If NBad > 0 Then ShowMessage('DO NOT SAVE: ' + #13#10 + Bad);", "    ShowMessage('GroundFill: ' + IntToStr(PolyCount('')) + ' areas on the board, expected %d.');" % (len(P) + 2 + len(GND_AREAS)), 'End;', '']
    write('Areas', RULES + '\n'.join(B), 'Rules and outlines of %d supply areas and of the GND fill.' % len(P))


SILK = r"""
Function NearMM(A : TCoord; Org : TCoord; V : Double) : Boolean;
Begin
    Result := Abs(CoordToMMs(A - Org) - V) <= 0.003;
End;

{ free overlay texts with this string on the layer; Hit = the last one at X, Y }
Var
    Hit : IPCB_Text;

Function TextAt(S : String; L : TLayer; X, Y : Double; Rot : Integer) : Integer;
Var
    It : IPCB_BoardIterator;
    T  : IPCB_Text;
Begin
    Result := 0; Hit := Nil;
    It := Brd.BoardIterator_Create;
    It.AddFilter_ObjectSet(MkSet(eTextObject)); It.AddFilter_LayerSet(MkSet(L)); It.AddFilter_Method(eProcessAll);
    T := It.FirstPCBObject;
    While T <> Nil Do
    Begin
        If (T.Text = S) And (Not T.InComponent) Then
            If NearMM(T.XLocation, Brd.XOrigin, X) And NearMM(T.YLocation, Brd.YOrigin, Y) And (Round(T.Rotation) = Rot) Then Begin Result := Result + 1; Hit := T; End;
        T := It.NextPCBObject;
    End;
    Brd.BoardIterator_Destroy(It);
End;

Procedure MoveText(S : String; L : TLayer; X0, Y0 : Double; R0 : Integer; X1, Y1 : Double; R1 : Integer);
Begin
    If TextAt(S, L, X0, Y0, R0) <> 1 Then Begin Fail(S + ' not found at its old place'); Exit; End;
    Hit.BeginModify;
    Hit.Rotation := R1; Hit.MoveToXY(Brd.XOrigin + MMsToCoord(X1), Brd.YOrigin + MMsToCoord(Y1));
    Hit.EndModify; Hit.GraphicallyInvalidate;
    If TextAt(S, L, X1, Y1, R1) <> 1 Then Fail(S + ' did not arrive');
End;

Procedure NewText(S : String; L : TLayer; X, Y : Double; Rot : Integer; Sz, Wd : Double);
Var
    T : IPCB_Text;
Begin
    If TextAt(S, L, X, Y, Rot) <> 0 Then Begin Fail(S + ' is there already'); Exit; End;
    T := PCBServer.PCBObjectFactory(eTextObject, eNoDimension, eCreate_Default);
    T.XLocation := Brd.XOrigin + MMsToCoord(X); T.YLocation := Brd.YOrigin + MMsToCoord(Y);
    T.Layer := L; T.Text := S; T.Size := MMsToCoord(Sz); T.Width := MMsToCoord(Wd); T.Rotation := Rot; T.UseTTFonts := False;
    Brd.AddPCBObject(T);
    PCBServer.SendMessageToRobots(Brd.I_ObjectAddress, c_Broadcast, PCBM_BoardRegisteration, T.I_ObjectAddress);
    If TextAt(S, L, X, Y, Rot) <> 1 Then Fail(S + ' was not made');
End;

Function LineOf(C : IPCB_Component; L : TLayer; X1, Y1, X2, Y2 : Double) : IPCB_Track;
Var
    It : IPCB_GroupIterator;
    O  : IPCB_Track;
Begin
    Result := Nil;
    It := C.GroupIterator_Create;
    It.AddFilter_ObjectSet(MkSet(eTrackObject));
    O := It.FirstPCBObject;
    While O <> Nil Do
    Begin
        If O.Layer = L Then
            If (NearMM(O.X1, Brd.XOrigin, X1) And NearMM(O.Y1, Brd.YOrigin, Y1) And NearMM(O.X2, Brd.XOrigin, X2) And NearMM(O.Y2, Brd.YOrigin, Y2)) Or
               (NearMM(O.X1, Brd.XOrigin, X2) And NearMM(O.Y1, Brd.YOrigin, Y2) And NearMM(O.X2, Brd.XOrigin, X1) And NearMM(O.Y2, Brd.YOrigin, Y1)) Then Result := O;
        O := It.NextPCBObject;
    End;
    C.GroupIterator_Destroy(It);
End;

Procedure NewLine(Ref : String; L : TLayer; Wd, X1, Y1, X2, Y2 : Double);
Var
    C : IPCB_Component;
    O : IPCB_Track;
Begin
    C := Brd.GetPcbComponentByRefDes(Ref);
    If C = Nil Then Begin Fail(Ref + ' missing'); Exit; End;
    If LineOf(C, L, X1, Y1, X2, Y2) <> Nil Then Begin Fail(Ref + ' has this line already'); Exit; End;
    O := PCBServer.PCBObjectFactory(eTrackObject, eNoDimension, eCreate_Default);
    O.X1 := Brd.XOrigin + MMsToCoord(X1); O.Y1 := Brd.YOrigin + MMsToCoord(Y1);
    O.X2 := Brd.XOrigin + MMsToCoord(X2); O.Y2 := Brd.YOrigin + MMsToCoord(Y2);
    O.Layer := L; O.Width := MMsToCoord(Wd);
    C.BeginModify;
    Brd.AddPCBObject(O); C.AddPCBObject(O);
    C.EndModify;
    C.GraphicallyInvalidate;
    If LineOf(C, L, X1, Y1, X2, Y2) = Nil Then Fail(Ref + ' line was not made');
End;

Procedure DropLine(Ref : String; L : TLayer; X1, Y1, X2, Y2 : Double);
Var
    C : IPCB_Component;
    O : IPCB_Track;
Begin
    C := Brd.GetPcbComponentByRefDes(Ref);
    O := LineOf(C, L, X1, Y1, X2, Y2);
    If O = Nil Then Begin Fail(Ref + ' line to remove not found'); Exit; End;
    C.BeginModify;
    C.RemovePCBObject(O); Brd.RemovePCBObject(O);
    C.EndModify;
    C.GraphicallyInvalidate;
    If LineOf(C, L, X1, Y1, X2, Y2) <> Nil Then Fail(Ref + ' line is still there');
End;

Procedure HideName(Ref : String);
Var
    C : IPCB_Component;
Begin
    C := Brd.GetPcbComponentByRefDes(Ref);
    If C = Nil Then Begin Fail(Ref + ' missing'); Exit; End;
    C.BeginModify; C.NameOn := False; C.EndModify;
    C.GraphicallyInvalidate;
    If C.NameOn Then Fail(Ref + ' name is still shown');
End;
"""


def silk(P):
    o = {'Top Overlay': 'eTopOverlay', 'Bottom Overlay': 'eBottomOverlay'}; p, = P; T = p['texts']
    B = ['', 'Procedure SilkExpert;', 'Begin', "    If Not OnRev7('SilkExpert') Then Exit;"]
    for m in T.get('move', []): B.append("    If TextAt('%s', %s, %.4f, %.4f, %d) <> 1 Then Fail('%s is not at its old place');" % (m['text'], o[m['layer']], *m['from'], m['text']))
    for t in p['tracks'].get('remove', []): B.append("    If LineOf(Brd.GetPcbComponentByRefDes('%s'), %s, %.4f, %.4f, %.4f, %.4f) = Nil Then Fail('%s line to remove is missing');" % (t['owner'], o[t['layer']], t['x1'], t['y1'], t['x2'], t['y2'], t['owner']))
    B += ["    If NBad > 0 Then Begin ShowMessage('Refusing (SilkExpert), nothing changed:' + #13#10 + Bad); Exit; End;", '    PCBServer.PreProcess;']
    for m in T.get('move', []): B.append("    MoveText('%s', %s, %.4f, %.4f, %d, %.4f, %.4f, %d);" % (m['text'], o[m['layer']], *m['from'], *m['to']))
    for t in T.get('add', []): assert not t['mirror']; B.append("    NewText('%s', %s, %.4f, %.4f, %d, %.4f, %.4f);" % (t['text'], o[t['layer']], t['x'], t['y'], t['rot'], t['h'], t['w']))
    for h in T.get('hide', []): B.append("    HideName('%s');" % h['ref'])
    for t in p['tracks'].get('remove', []): B.append("    DropLine('%s', %s, %.4f, %.4f, %.4f, %.4f);" % (t['owner'], o[t['layer']], t['x1'], t['y1'], t['x2'], t['y2']))
    for t in p['tracks'].get('add', []): B.append("    NewLine('%s', %s, %.4f, %.4f, %.4f, %.4f, %.4f);" % (t['owner'], o[t['layer']], t['w'], t['x1'], t['y1'], t['x2'], t['y2']))
    n = tuple(len(x) for x in (T.get('move', []), T.get('add', []), T.get('hide', []), p['tracks'].get('remove', []), p['tracks'].get('add', [])))
    B += ['    PCBServer.PostProcess;', '    Brd.ViewManager_FullUpdate;', "    If NBad > 0 Then ShowMessage('DO NOT SAVE (SilkExpert):' + #13#10 + Bad)",
          "    Else ShowMessage('SilkExpert OK: %d labels moved, %d added, %d names hidden, %d lines removed, %d added.');" % n, 'End;', '']
    body = SILK.replace("""{ free overlay texts with this string on the layer; Hit = the last one at X, Y }
Var
    Hit : IPCB_Text;
""", "{ free overlay texts with this string on the layer; Hit = the last one at X, Y }")
    write('Silk', body + '\n'.join(B), 'Overlay labels and marks of the finishing pass.')


def copper(scratch, parts):
    sys.path.insert(0, xp.HR + 'altium'); import emit_rev7
    M0, M1 = xp.base(), xp.base(); e = xp.apply(M1, parts); assert not e, e
    f = lambda q: {c: q[c] for c in ('net', 'layer', 'w', 'x1', 'y1', 'x2', 'y2')}; g = lambda v: dict(net=v['net'], x=v['x'], y=v['y'], size=v['size'], hole=v['hole'], **{'from': v['span'][0], 'to': v['span'][-1]})
    import collections
    def diff(A, B, key, form):
        c = collections.Counter(map(key, B)); out = []
        for z in A:
            if c[key(z)] > 0: c[key(z)] -= 1
            else: out.append(form(z))
        return out
    plan = {'remove': diff(M0['tracks'], M1['tracks'], xp.tkey, f), 'remove_vias': diff(M0['vias'], M1['vias'], xp.vkey, g), 'tracks': diff(M1['tracks'], M0['tracks'], xp.tkey, f), 'vias': diff(M1['vias'], M0['vias'], xp.vkey, g)}
    os.makedirs(scratch, exist_ok=True); names = []
    for n, d in (('plan', plan), ('base', M0), ('final', M1)): names.append('%s/x_%s.json' % (scratch, n)); json.dump(d, open(names[-1], 'w'))
    emit_rev7.TOOLS = os.path.abspath(scratch); a, sys.argv = sys.argv, ['emit_rev7.py'] + [os.path.abspath(n) for n in names]; emit_rev7.main(); sys.argv = a
    n = 'FabB7X_Copper' + sfx; t = open(scratch + '/FabB7_Copper.pas').read()
    t = t.replace('FabB7_Copper', n).replace('CopperRev7', 'CopperExpert').replace('GENERATED by tools/route/human_route/altium/emit_rev7.py (Rev7) from ' + os.path.relpath(names[0], os.path.dirname(os.path.abspath(scratch))).replace(chr(92), '/'), 'GENERATED by tools/route/expert/emit_expert.py copper')
    open(TOOLS + '/%s.pas' % n, 'w', newline='\r\n').write(t); open(TOOLS + '/%s.PrjScr' % n, 'w', newline='\r\n').write('[Design]\nVersion=1.0\n\n[Document1]\nDocumentPath=%s.pas\n' % n)
    json.dump({q: M1[q] for q in M1}, open(scratch + '/x_final.json', 'w'))
    print('wrote', n, {q: len(v) for q, v in plan.items()}, 'board after:', len(M1['tracks']), 'tracks', len(M1['vias']), 'vias', sum(len(v['span']) == 2 and v['hole'] < .16 and v['size'] > .28 for v in M1['vias']), 'lasers')


def main():
    global sfx
    a = sys.argv[2:]
    if '--suffix' in a: i = a.index('--suffix'); sfx = a[i + 1]; del a[i:i + 2]
    scratch = a.pop(0) if sys.argv[1] == 'copper' else ''; P = [json.load(open(x)) for x in a]
    if sys.argv[1] == 'place': place(P)
    if sys.argv[1] == 'areas': areas(P)
    if sys.argv[1] == 'silk': silk(P)
    if sys.argv[1] == 'copper': copper(scratch, P)
    if sys.argv[1] == 'layers':
        b = ['', 'Procedure Nm(L : TLayer; S : String);', 'Var', '    M : IPCB_MechanicalLayer;', 'Begin', '    M := Brd.LayerStack_V7.LayerObject_V7(L); M.Name := S;', '    If M.Name <> S Then Fail(S);', 'End;', '',
             'Procedure LayerNames;', 'Begin', "    If Not OnRev7('LayerNames') Then Exit;"] + ["    Nm(eMechanical%d, '%s');" % n for n in MECH] + \
            ['    Brd.SetState_DocumentHasChanged;', '    Brd.ViewManager_FullUpdate;', "    If NBad > 0 Then ShowMessage('DO NOT SAVE (LayerNames): ' + Bad) Else ShowMessage('LayerNames OK: %d drawing layers named.');" % len(MECH), 'End;', '']
        write('Layers', chr(10).join(b), 'Speaking names for the drawing layers; nothing is drawn or moved.')
    if sys.argv[1] == 'probe':
        for i, n in enumerate(('PourIndex', 'IslandAreaThreshold')):
            b = r'''
Procedure Probe%d;
Var
    It : IPCB_BoardIterator;
    P  : IPCB_Polygon;
Begin
    If Not OnRev7('Probe') Then Exit;
    It := Brd.BoardIterator_Create;
    It.AddFilter_ObjectSet(MkSet(ePolyObject)); It.AddFilter_LayerSet(AllLayers); It.AddFilter_Method(eProcessAll);
    P := It.FirstPCBObject;
    ShowMessage('%s of ' + P.Name + ' = ' + FloatToStr(P.%s));
    Brd.BoardIterator_Destroy(It);
End;
''' % (i, n, n)
            write('Probe%d' % i, b, 'Is %s a known property?  Reads only.' % n)
        for i, n in enumerate(('AirGapWidth', 'ReliefAirGap')):
            write('ProbeR%d' % i, """
Procedure ProbeR%d;
Var
    It : IPCB_BoardIterator;
    R  : IPCB_Rule;
Begin
    If Not OnRev7('Probe') Then Exit;
    It := Brd.BoardIterator_Create;
    It.AddFilter_ObjectSet(MkSet(eRuleObject)); It.AddFilter_LayerSet(AllLayers); It.AddFilter_Method(eProcessAll);
    R := It.FirstPCBObject;
    While R <> Nil Do
    Begin
        If R.Name = 'PolygonConnect' Then ShowMessage('%s of PolygonConnect = ' + FloatToStr(CoordToMMs(R.%s)));
        R := It.NextPCBObject;
    End;
    Brd.BoardIterator_Destroy(It);
End;
""" % (i, n, n), 'Is %s a known property of the connect rule?  Reads only.' % n)


if __name__ == '__main__': main()
