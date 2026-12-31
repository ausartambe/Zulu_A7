{ FabB3_Fix1.pas -- GENERATED 2026-12-10 by tools/route/rev3/fix1/emit_fix1.py from fix1_plan.json (md5 4a910b37); do not
  edit by hand. Fab B Rev 3 fix 1: the four Minimum Solder Mask Sliver violations (LD6-K / X1-1 0.034, LD6-A / X1-MH2
  0.034, LD6-K / X1-MH2 0.048, R84-2 / X1-MH1 0.066 Bottom).
    - LD6 Top LED0603 rot 180: origin (35.5000, 20.0000) -> (35.5000, 19.9700) (pure translation, -0.03 mm in y); its pads, its cathode dot
      (an LD6-owned Top Overlay arc, (33.7250, 19.9750) -> (33.7250, 19.9450)) and its hidden designator / comment ride along. No copper changes:
      the track ends and the FT-RXTX-LED via-in-pad stay inside the pads (fix1/gates).
    - new rules SolderMaskExpansion_LD6 and SolderMaskExpansion_R84: SolderMaskExpansion, scope InComponent, All, AnyNet, SameLayer, expansion 0 (1:1 openings,
      as SolderMaskExpansion_U1); a script-created rule lands at priority 1, above SolderMaskExpansion (All, 0.05).
      Then the 4 pads' mask caches are marked invalid so the rules reach them.
  Preconditions (nothing changes unless all hold): LD6 footprint, side, origin, rotation, hidden texts, 2 pads with
  their nets and places, its dot; R84 on the Bottom with pads 1/2 in place; neither rule exists; SolderMaskExpansion
  (All) is there once at 0.05; the 4 pads' dominant mask rule is SolderMaskExpansion and none is MANUAL.
  After: LD6 origin and pads (0.001 mm), R84 pads, the dot (moved with LD6, or left: either is legal), both rules read
  back; a miss is DO NOT SAVE. Dominant rule and cache per pad are reported (FabB3_Fix1Check checks them).
  RUN: focus the Rev 3 PcbDoc, Run Script FabB3_Fix1.PrjScr > Fix1; then FabB3_Fix1Check, FabB3_Fix1Conn, save. }

Var
    Brd    : IPCB_Board;
    Bad    : String;
    NBad   : Integer;
    NPadOk : Integer;
    Info   : String;

Function TargetPath : String;
Var
    S : String;
Begin
    S := Chr(92);
    Result := S + 'Zulu_A7_Fab_B' + S + 'Rev_1_2' + S + 'Imported zulu_a7.PrjPcb' + S + 'zulu_a7_fab_b.PcbDoc';
End;

Function EndsWithTarget(P : String) : Boolean;
Var
    T, U : String;
Begin
    T := UpperCase(TargetPath);
    U := UpperCase(P);
    Result := (Length(U) >= Length(T)) And (Copy(U, Length(U) - Length(T) + 1, Length(T)) = T);
End;

Function GuardBoard(Who : String) : IPCB_Board;
Var
    Doc : IDocument;
Begin
    Result := Nil;
    Doc := GetWorkspace.DM_FocusedDocument;
    If Doc = Nil Then
    Begin
        ShowMessage('Refusing (' + Who + '): no document is focused; nothing changed.');
        Exit;
    End;
    If Not EndsWithTarget(Doc.DM_FullPath) Then
    Begin
        ShowMessage('Refusing (' + Who + '): the focused document is ' + Doc.DM_FullPath + '; its path must end in ' +
            TargetPath + '. Nothing changed.');
        Exit;
    End;
    Result := PCBServer.GetCurrentPCBBoard;
    If Result = Nil Then
    Begin
        ShowMessage('Refusing (' + Who + '): no PCB board is current; nothing changed.');
        Exit;
    End;
    If Not EndsWithTarget(Result.FileName) Then
    Begin
        ShowMessage('Refusing (' + Who + '): the current board is ' + Result.FileName + ', not the Rev 3 board; nothing changed.');
        Result := Nil;
        Exit;
    End;
End;

Procedure Fail(S : String);
Begin
    NBad := NBad + 1;
    If NBad <= 30 Then Bad := Bad + S + #13#10;
End;

Function RotOff(A, B : Double) : Double;
Var
    d : Double;
Begin
    d := A - B;
    While d < 0 Do d := d + 360;
    While d >= 360 Do d := d - 360;
    If d > 180 Then d := 360 - d;
    Result := d;
End;

Function FmtXY(X, Y : Double) : String;
Begin
    Result := '(' + FormatFloat('0.0000', X) + ', ' + FormatFloat('0.0000', Y) + ')';
End;

Function MX(C : TCoord) : Double;
Begin
    Result := CoordToMMs(C - Brd.XOrigin);
End;

Function MY(C : TCoord) : Double;
Begin
    Result := CoordToMMs(C - Brd.YOrigin);
End;

Function FindPad(C : IPCB_Component; PName : String) : IPCB_Pad;
Var
    It : IPCB_GroupIterator;
    P  : IPCB_Pad;
Begin
    Result := Nil;
    It := C.GroupIterator_Create;
    It.AddFilter_ObjectSet(MkSet(ePadObject));
    P := It.FirstPCBObject;
    While P <> Nil Do
    Begin
        If P.Name = PName Then Result := P;
        P := It.NextPCBObject;
    End;
    C.GroupIterator_Destroy(It);
End;

Function PadNameCount(C : IPCB_Component; PName : String) : Integer;
Var
    It : IPCB_GroupIterator;
    P  : IPCB_Pad;
Begin
    Result := 0;
    It := C.GroupIterator_Create;
    It.AddFilter_ObjectSet(MkSet(ePadObject));
    P := It.FirstPCBObject;
    While P <> Nil Do
    Begin
        If P.Name = PName Then Result := Result + 1;
        P := It.NextPCBObject;
    End;
    C.GroupIterator_Destroy(It);
End;

Function PadCount(C : IPCB_Component) : Integer;
Var
    It : IPCB_GroupIterator;
    P  : IPCB_Pad;
Begin
    Result := 0;
    It := C.GroupIterator_Create;
    It.AddFilter_ObjectSet(MkSet(ePadObject));
    P := It.FirstPCBObject;
    While P <> Nil Do
    Begin
        Result := Result + 1;
        P := It.NextPCBObject;
    End;
    C.GroupIterator_Destroy(It);
End;

Function NetOf(P : IPCB_Pad) : String;
Begin
    Result := '';
    If P.Net <> Nil Then Result := P.Net.Name;
End;

{ pad Ref-PName: exactly one pad of that name, on Net, at (X, Y) within Tol }
Function PadOk(Ref, PName, Net : String; X, Y, Tol : Double; Var Why : String) : Boolean;
Var
    C : IPCB_Component;
    P : IPCB_Pad;
Begin
    Result := False;
    Why := '';
    C := Brd.GetPcbComponentByRefDes(Ref);
    If C = Nil Then Begin Why := Ref + ' not found'; Exit; End;
    If PadNameCount(C, PName) <> 1 Then Begin Why := Ref + ' has ' + IntToStr(PadNameCount(C, PName)) + ' pads named ' + PName; Exit; End;
    P := FindPad(C, PName);
    If NetOf(P) <> Net Then Begin Why := Ref + '-' + PName + ' net is "' + NetOf(P) + '", expected "' + Net + '"'; Exit; End;
    If (Abs(MX(P.X) - X) > Tol) Or (Abs(MY(P.Y) - Y) > Tol) Then
    Begin
        Why := Ref + '-' + PName + ' is at ' + FmtXY(MX(P.X), MY(P.Y)) + ', expected ' + FmtXY(X, Y);
        Exit;
    End;
    Result := True;
End;

Procedure PrePad(Ref, PName, Net : String; X, Y : Double);
Var
    Why : String;
Begin
    If Not PadOk(Ref, PName, Net, X, Y, 0.002, Why) Then Fail('before: ' + Why);
End;

Procedure VPad(Ref, PName, Net : String; X, Y : Double);
Var
    Why : String;
Begin
    If PadOk(Ref, PName, Net, X, Y, 0.001, Why) Then NPadOk := NPadOk + 1 Else Fail('after: ' + Why);
End;

{ component Ref: footprint, side, origin, rotation (Tol mm / 0.01 deg) }
Function CompOk(Ref, Pat : String; Bot : Boolean; Rot, X, Y, Tol : Double; Var Why : String) : Boolean;
Var
    C : IPCB_Component;
Begin
    Result := False;
    Why := '';
    C := Brd.GetPcbComponentByRefDes(Ref);
    If C = Nil Then Begin Why := Ref + ' is not on the board'; Exit; End;
    If C.Pattern <> Pat Then Begin Why := Ref + ' footprint is ' + C.Pattern + ', expected ' + Pat; Exit; End;
    If Bot And (C.Layer <> eBottomLayer) Then Begin Why := Ref + ' is not on the Bottom side'; Exit; End;
    If (Not Bot) And (C.Layer <> eTopLayer) Then Begin Why := Ref + ' is not on the Top side'; Exit; End;
    If (Abs(MX(C.X) - X) > Tol) Or (Abs(MY(C.Y) - Y) > Tol) Then
    Begin
        Why := Ref + ' origin is ' + FmtXY(MX(C.X), MY(C.Y)) + ', expected ' + FmtXY(X, Y);
        Exit;
    End;
    If RotOff(C.Rotation, Rot) > 0.01 Then
    Begin
        Why := Ref + ' rotation is ' + FormatFloat('0.###', C.Rotation) + ', expected ' + FormatFloat('0.###', Rot);
        Exit;
    End;
    Result := True;
End;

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

Procedure Fix1;
Var
    Why   : String;
    W     : String;
    C     : IPCB_Component;
    R     : IPCB_Rule;
    nC, k : Integer;
Begin
    Brd := GuardBoard('Fix1');
    If Brd = Nil Then Exit;
    Bad := '';
    NBad := 0;
    NPadOk := 0;
    Info := '';
    If CompOk('LD6', 'LED0603', False, 180.0, 35.5000, 19.9700, 0.002, Why) Then
    Begin
        ShowMessage('Fix1: LD6 is already at (35.5000, 19.9700); nothing changed (was this script run before?).');
        Exit;
    End;
    If Not CompOk('LD6', 'LED0603', False, 180.0, 35.5000, 20.0000, 0.002, Why) Then Fail('before: ' + Why);
    PreHidden('LD6', 2);
    PrePad('LD6', 'K', 'FT-RXTX-LED', 34.6999, 20.0000);
    PrePad('LD6', 'A', 'NetLD6_A', 36.3001, 20.0000);
    If DotWhere(33.7250, 19.9750, 33.7250, 19.9750, W) <> 1 Then Fail('before: LD6 dot is ' + W + ', expected (33.7250, 19.9750) r 0.100 w 0.200');
    C := Brd.GetPcbComponentByRefDes('R84');
    If C = Nil Then Fail('before: R84 is not on the board')
    Else If C.Layer <> eBottomLayer Then Fail('before: R84 is not on the Bottom side')
    Else If C.Pattern <> 'R0402' Then Fail('before: R84 footprint is ' + C.Pattern + ', expected R0402')
    Else If PadCount(C) <> 2 Then Fail('before: R84 has ' + IntToStr(PadCount(C)) + ' pads, expected 2');
    PrePad('R84', '1', 'LED2', 32.8000, 20.1500);
    PrePad('R84', '2', 'N$LD2A', 31.5000, 20.1500);
    If RuleCount('SolderMaskExpansion_LD6') <> 0 Then Fail('before: rule SolderMaskExpansion_LD6 already exists (run once only)');
    If RuleCount('SolderMaskExpansion_R84') <> 0 Then Fail('before: rule SolderMaskExpansion_R84 already exists (run once only)');
    If RuleCount('SolderMaskExpansion') <> 1 Then Fail('before: the board-wide rule SolderMaskExpansion is not there exactly once')
    Else
    Begin
        R := FindRule('SolderMaskExpansion');
        If R.Scope1Expression <> 'All' Then Fail('before: SolderMaskExpansion scope 1 is ' + R.Scope1Expression + ', expected All');
        If Abs(CoordToMMs(R.Expansion) - 0.05) > 0.0005 Then Fail('before: SolderMaskExpansion is ' + FloatToStr(CoordToMMs(R.Expansion)) + ' mm, expected 0.05');
    End;
    PreMask('LD6', 'K');
    PreMask('LD6', 'A');
    PreMask('R84', '1');
    PreMask('R84', '2');
    If NBad > 0 Then
    Begin
        ShowMessage('Refusing (Fix1): ' + IntToStr(NBad) + ' precondition(s) failed; NOTHING was changed.' + #13#10 + Bad);
        Exit;
    End;

    { ---- apply ---- }
    PCBServer.PreProcess;
    Try
        PlaceXY('LD6', 35.5000, 19.9700);
        AddMaskRule('SolderMaskExpansion_LD6', 'LD6');
        AddMaskRule('SolderMaskExpansion_R84', 'R84');
    Finally
        PCBServer.PostProcess;
    End;
    nC := 0;
    nC := nC + RefreshMask('LD6');
    nC := nC + RefreshMask('R84');
    Brd.ViewManager_FullUpdate;

    { ---- after ---- }
    If Not CompOk('LD6', 'LED0603', False, 180.0, 35.5000, 19.9700, 0.002, Why) Then Fail('after: ' + Why);
    VPad('LD6', 'K', 'FT-RXTX-LED', 34.6999, 19.9700);
    VPad('LD6', 'A', 'NetLD6_A', 36.3001, 19.9700);
    VPad('R84', '1', 'LED2', 32.8000, 20.1500);
    VPad('R84', '2', 'N$LD2A', 31.5000, 20.1500);
    k := DotWhere(33.7250, 19.9450, 33.7250, 19.9750, W);
    If k = 1 Then Info := Info + 'LD6 dot moved with LD6 to ' + W + '; '
    Else If k = 2 Then Info := Info + 'LD6 dot stayed at ' + W + ' (legal too: fix1/silk_fix1.py); '
    Else Fail('after: LD6 dot is ' + W + ', expected (33.7250, 19.9450) or (33.7250, 19.9750)');
    PostRule('SolderMaskExpansion_LD6', 'LD6');
    PostRule('SolderMaskExpansion_R84', 'R84');
    If RuleCount('SolderMaskExpansion') <> 1 Then Fail('after: SolderMaskExpansion (All) count changed');
    If nC <> 4 Then Fail('after: ' + IntToStr(nC) + ' pad mask caches invalidated, expected 4');
    Info := Info + #13#10 + MaskInfo('LD6', 'K');
    Info := Info + #13#10 + MaskInfo('LD6', 'A');
    Info := Info + #13#10 + MaskInfo('R84', '1');
    Info := Info + #13#10 + MaskInfo('R84', '2');
    If NBad > 0 Then
        ShowMessage('DO NOT SAVE (Fix1): ' + IntToStr(NBad) + ' check(s) failed. Close the PcbDoc WITHOUT saving and reopen it.' + #13#10 + Bad)
    Else
        ShowMessage('Fix1 OK: LD6 at (35.5000, 19.9700), pads ' + IntToStr(NPadOk) + ' of 4 within 0.001 mm; rules SolderMaskExpansion_LD6 and SolderMaskExpansion_R84 added (0 mm), ' +
            IntToStr(nC) + ' pad mask caches invalidated; ' + Info + #13#10 + 'Next: FabB3_Fix1Check (expect PASS), FabB3_Fix1Conn, then save.');
End;
