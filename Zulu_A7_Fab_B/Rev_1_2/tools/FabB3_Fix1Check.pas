{ FabB3_Fix1Check.pas -- GENERATED 2026-12-10 by tools/route/rev3/fix1/emit_fix1.py from fix1_plan.json (md5 4a910b37); do not
  edit by hand. READ-ONLY probe for fix 1 (changes nothing): LD6 at (35.5000, 19.9700) with its pads, R84's pads, the LD6 dot, both new
  rules (once, scope, 0 mm, enabled), the dominant SolderMaskExpansion rule of LD6-K/A and R84-1/2 is the new rule and
  their mask cache, when computed, reads 0; control pads keep their old rules (X1-1 / MH1 / MH2, R81-1, R136-1:
  SolderMaskExpansion; U2-49: SolderMaskExpansion_U2), so the new scopes caught nothing else. Run after FabB3_Fix1 and
  again after the save / close / mark / reopen. Procedure Fix1Check. }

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

Procedure Fix1Check;
Var
    Why : String;
    W   : String;
    k   : Integer;
    v   : Double;
Begin
    Brd := GuardBoard('Fix1Check');
    If Brd = Nil Then Exit;
    Bad := '';
    NBad := 0;
    NPadOk := 0;
    Info := '';
    If Not CompOk('LD6', 'LED0603', False, 180.0, 35.5000, 19.9700, 0.002, Why) Then Fail(Why);
    VPad('LD6', 'K', 'FT-RXTX-LED', 34.6999, 19.9700);
    VPad('LD6', 'A', 'NetLD6_A', 36.3001, 19.9700);
    VPad('R84', '1', 'LED2', 32.8000, 20.1500);
    VPad('R84', '2', 'N$LD2A', 31.5000, 20.1500);
    k := DotWhere(33.7250, 19.9450, 33.7250, 19.9750, W);
    If k = 0 Then Fail('LD6 dot is ' + W) Else Info := Info + 'LD6 dot ' + W + #13#10;
    PostRule('SolderMaskExpansion_LD6', 'LD6');
    PostRule('SolderMaskExpansion_R84', 'R84');
    If DomRule('LD6', 'K') <> 'SolderMaskExpansion_LD6' Then Fail('LD6-K mask rule is ' + DomRule('LD6', 'K') + ', expected SolderMaskExpansion_LD6');
    k := MaskCache('LD6', 'K', v);
    If k = eCacheManual Then Fail('LD6-K mask is MANUAL')
    Else If (k <> eCacheInvalid) And (Abs(v) > 0.0001) Then Fail('LD6-K mask cache reads ' + FormatFloat('0.0000', v) + ' mm, expected 0');
    Info := Info + MaskInfo('LD6', 'K') + #13#10;
    If DomRule('LD6', 'A') <> 'SolderMaskExpansion_LD6' Then Fail('LD6-A mask rule is ' + DomRule('LD6', 'A') + ', expected SolderMaskExpansion_LD6');
    k := MaskCache('LD6', 'A', v);
    If k = eCacheManual Then Fail('LD6-A mask is MANUAL')
    Else If (k <> eCacheInvalid) And (Abs(v) > 0.0001) Then Fail('LD6-A mask cache reads ' + FormatFloat('0.0000', v) + ' mm, expected 0');
    Info := Info + MaskInfo('LD6', 'A') + #13#10;
    If DomRule('R84', '1') <> 'SolderMaskExpansion_R84' Then Fail('R84-1 mask rule is ' + DomRule('R84', '1') + ', expected SolderMaskExpansion_R84');
    k := MaskCache('R84', '1', v);
    If k = eCacheManual Then Fail('R84-1 mask is MANUAL')
    Else If (k <> eCacheInvalid) And (Abs(v) > 0.0001) Then Fail('R84-1 mask cache reads ' + FormatFloat('0.0000', v) + ' mm, expected 0');
    Info := Info + MaskInfo('R84', '1') + #13#10;
    If DomRule('R84', '2') <> 'SolderMaskExpansion_R84' Then Fail('R84-2 mask rule is ' + DomRule('R84', '2') + ', expected SolderMaskExpansion_R84');
    k := MaskCache('R84', '2', v);
    If k = eCacheManual Then Fail('R84-2 mask is MANUAL')
    Else If (k <> eCacheInvalid) And (Abs(v) > 0.0001) Then Fail('R84-2 mask cache reads ' + FormatFloat('0.0000', v) + ' mm, expected 0');
    Info := Info + MaskInfo('R84', '2') + #13#10;
    If DomRule('X1', '1') <> 'SolderMaskExpansion' Then Fail('control X1-1 mask rule is ' + DomRule('X1', '1') + ', expected SolderMaskExpansion');
    If DomRule('X1', 'MH2') <> 'SolderMaskExpansion' Then Fail('control X1-MH2 mask rule is ' + DomRule('X1', 'MH2') + ', expected SolderMaskExpansion');
    If DomRule('X1', 'MH1') <> 'SolderMaskExpansion' Then Fail('control X1-MH1 mask rule is ' + DomRule('X1', 'MH1') + ', expected SolderMaskExpansion');
    If DomRule('U2', '49') <> 'SolderMaskExpansion_U2' Then Fail('control U2-49 mask rule is ' + DomRule('U2', '49') + ', expected SolderMaskExpansion_U2');
    If DomRule('R81', '1') <> 'SolderMaskExpansion' Then Fail('control R81-1 mask rule is ' + DomRule('R81', '1') + ', expected SolderMaskExpansion');
    If DomRule('R136', '1') <> 'SolderMaskExpansion' Then Fail('control R136-1 mask rule is ' + DomRule('R136', '1') + ', expected SolderMaskExpansion');
    If NBad > 0 Then
        ShowMessage('Fix1Check FAIL: ' + IntToStr(NBad) + ' check(s):' + #13#10 + Bad + #13#10 + Info)
    Else
        ShowMessage('Fix1Check PASS: LD6 + R84 ' + IntToStr(NPadOk) + ' of 4 pads in place, both rules on the 4 pads, controls unchanged.' + #13#10 + Info);
End;
