{ FabB3_LD6Place.pas -- GENERATED 2026-12-10 by tools/route/rev3/ld6/final/emit_ld6_scripts.py; do not edit by hand.
  Fab B Rev 3, LD6 move (owner: "LD6 only, keep U2"; judged plan C, tools/route/rev3/ld6/DECISION.md):
  LD6 (LED0603, Top) (35.5000, 19.9700) rot 180 -> (27.8750, 20.5250) rot 0: K (cathode, FT-RXTX-LED) east at (28.6751, 20.5250), A (NetLD6_A) west
  at (27.0749, 20.5250), west of X1's shell; R136 (R0201, Top) (35.6000, 19.1000) rot 0 -> (27.3000, 21.4200) rot 0: 1 (VCC3V3) (27.0000, 21.4200), 2 (NetLD6_A) (27.6000, 21.4200).
  FabB3_Place PlaceR pattern with NAMED pads (set rotation, then origin; accepted only when both pads land within
  0.001 mm, trying +90 steps).  LD6's cathode dot (an LD6-owned Top Overlay arc, r 0.10 / w 0.20) rides with LD6:
  (33.7250, 19.9450) -> (29.6500, 20.5500) (rotated about the origin, then translated); FabB3_LD6Silk moves it next.
  Placement moves component primitives only; the free copper stays, so final/base_moved.json is what FabBCopper_LD6
  expects next.  RUN FIRST.  Preconditions (nothing moves unless all hold): both parts' footprint, side, origin and
  rotation (0.002 mm), designator and comment hidden, 2 pads each, every pad's name, net and place (0.002 mm), the dot
  at its released spot.  After: 4 pads (0.001 mm), origins, hidden texts, the dot at (29.6500, 20.5500), the free "LD6" label
  untouched; a miss is DO NOT SAVE.  Procedure PlaceLD6L. }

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

{ free (not in a component) texts on Lay whose text is Txt: NAll anywhere, NAt at anchor (X, Y) and rotation Rot }
Function FreeText(Lay : TLayer; Txt : String; X, Y, Rot, Tol : Double; Var NAt, NAll : Integer) : IPCB_Text;
Var
    It : IPCB_BoardIterator;
    O  : IPCB_Text;
Begin
    Result := Nil;
    NAt := 0;
    NAll := 0;
    It := Brd.BoardIterator_Create;
    It.AddFilter_ObjectSet(MkSet(eTextObject));
    It.AddFilter_LayerSet(MkSet(Lay));
    It.AddFilter_Method(eProcessAll);
    O := It.FirstPCBObject;
    While O <> Nil Do
    Begin
        If (Not O.InComponent) And (O.Text = Txt) Then
        Begin
            NAll := NAll + 1;
            If (Abs(MX(O.XLocation) - X) <= Tol) And (Abs(MY(O.YLocation) - Y) <= Tol) And (RotOff(O.Rotation, Rot) < 0.01) Then
            Begin
                Result := O;
                NAt := NAt + 1;
            End;
        End;
        O := It.NextPCBObject;
    End;
    Brd.BoardIterator_Destroy(It);
End;

{ exactly one free Txt on Lay, and it sits at (X, Y) / Rot }
Function OneTextAt(Lay : TLayer; Txt : String; X, Y, Rot, Tol : Double; Var Why : String) : IPCB_Text;
Var
    na, nall : Integer;
Begin
    Why := '';
    Result := FreeText(Lay, Txt, X, Y, Rot, Tol, na, nall);
    If (na <> 1) Or (nall <> 1) Then
    Begin
        Why := 'free text "' + Txt + '": ' + IntToStr(nall) + ' on the layer, ' + IntToStr(na) + ' at ' + FmtXY(X, Y) +
               ' rot ' + FormatFloat('0.#', Rot) + ' (each must be 1)';
        Result := Nil;
    End;
End;

Function BoxStr(T : IPCB_Text) : String;
Var
    R : TCoordRect;
Begin
    R := T.BoundingRectangle;
    Result := 'x ' + FormatFloat('0.000', MX(R.Left)) + '..' + FormatFloat('0.000', MX(R.Right)) + ' y ' +
              FormatFloat('0.000', MY(R.Bottom)) + '..' + FormatFloat('0.000', MY(R.Top));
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

Procedure HiddenOk(Ref, Stage : String; NP : Integer);
Var
    C : IPCB_Component;
Begin
    C := Brd.GetPcbComponentByRefDes(Ref);
    If C = Nil Then Begin Fail(Stage + ': ' + Ref + ' is not on the board'); Exit; End;
    If C.NameOn Then Fail(Stage + ': ' + Ref + ' designator is shown (the silk plan assumes it hidden)');
    If C.CommentOn Then Fail(Stage + ': ' + Ref + ' comment is shown (the silk plan assumes it hidden)');
    If PadCount(C) <> NP Then Fail(Stage + ': ' + Ref + ' has ' + IntToStr(PadCount(C)) + ' pads, expected ' + IntToStr(NP));
End;

Procedure PlaceAt(Ref : String; Rot, X, Y : Double);
Var
    C : IPCB_Component;
Begin
    C := Brd.GetPcbComponentByRefDes(Ref);
    C.BeginModify;
    C.Rotation := Rot;
    C.EndModify;
    C.BeginModify;
    C.X := Brd.XOrigin + MMsToCoord(X);
    C.Y := Brd.YOrigin + MMsToCoord(Y);
    C.EndModify;
End;

Function PadAt(Ref, PName : String; X, Y : Double) : Boolean;
Var
    C : IPCB_Component;
    P : IPCB_Pad;
Begin
    Result := False;
    C := Brd.GetPcbComponentByRefDes(Ref);
    If C = Nil Then Exit;
    P := FindPad(C, PName);
    If P = Nil Then Exit;
    If (Abs(MX(P.X) - X) <= 0.001) And (Abs(MY(P.Y) - Y) <= 0.001) Then Result := True;
End;

{ FabB3_Place PlaceR with NAMED pads (LD6: K / A, R136: 1 / 2): set the rotation, then the origin; accepted only when
  both pads land on the planned spots within 0.001 mm, trying +90 steps.  The side never changes (Top, checked before). }
Procedure PlaceRN(Ref : String; Rot, X, Y : Double; PA : String; XA, YA : Double; PB : String; XB, YB : Double);
Var
    k  : Integer;
    ok : Boolean;
    r  : Double;
Begin
    ok := False;
    k := 0;
    While (Not ok) And (k < 4) Do
    Begin
        r := Rot + 90 * k;
        While r >= 360 Do r := r - 360;
        PlaceAt(Ref, r, X, Y);
        ok := PadAt(Ref, PA, XA, YA) And PadAt(Ref, PB, XB, YB);
        k := k + 1;
    End;
    If Not ok Then
        Fail('after: ' + Ref + ' pads ' + PA + '/' + PB + ' do not land on ' + FmtXY(XA, YA) + ' / ' + FmtXY(XB, YB) + ' at any rotation')
    Else
        Info := Info + Ref + ' rotation ' + FormatFloat('0.#', r) + '; ';
End;

Procedure PlaceLD6L;
Var
    Why : String;
    W   : String;
    k   : Integer;
Begin
    Brd := GuardBoard('PlaceLD6L');
    If Brd = Nil Then Exit;
    Bad := '';
    NBad := 0;
    NPadOk := 0;
    Info := '';
    If CompOk('LD6', 'LED0603', False, 0.0, 27.8750, 20.5250, 0.002, Why) Then
    Begin
        ShowMessage('PlaceLD6L: LD6 is already at (27.8750, 20.5250) rot 0; nothing changed (was this script run before?).');
        Exit;
    End;
    If Not CompOk('LD6', 'LED0603', False, 180.0, 35.5000, 19.9700, 0.002, Why) Then Fail('before: ' + Why);
    HiddenOk('LD6', 'before', 2);
    PrePad('LD6', 'A', 'NetLD6_A', 36.3001, 19.9700);
    PrePad('LD6', 'K', 'FT-RXTX-LED', 34.6999, 19.9700);
    If DotWhere(33.7250, 19.9450, 33.7250, 19.9450, W) <> 1 Then Fail('before: LD6 dot is ' + W + ', expected (33.7250, 19.9450) r 0.100 w 0.200');
    If Not CompOk('R136', 'R0201', False, 0.0, 35.6000, 19.1000, 0.002, Why) Then Fail('before: ' + Why);
    HiddenOk('R136', 'before', 2);
    PrePad('R136', '1', 'VCC3V3', 35.3000, 19.1000);
    PrePad('R136', '2', 'NetLD6_A', 35.9000, 19.1000);
    If OneTextAt(eTopOverlay, 'LD6', 37.1400, 19.6000, 0.0, 0.002, Why) = Nil Then Fail('before: ' + Why);
    If NBad > 0 Then
    Begin
        ShowMessage('Refusing (PlaceLD6L): ' + IntToStr(NBad) + ' precondition(s) failed; NOTHING was changed.' + #13#10 + Bad);
        Exit;
    End;

    { ---- apply ---- }
    PCBServer.PreProcess;
    Try
        PlaceRN('LD6', 0.0, 27.8750, 20.5250, 'K', 28.6751, 20.5250, 'A', 27.0749, 20.5250);
        PlaceRN('R136', 0.0, 27.3000, 21.4200, '1', 27.0000, 21.4200, '2', 27.6000, 21.4200);
    Finally
        PCBServer.PostProcess;
    End;
    Brd.ViewManager_FullUpdate;

    { ---- after ---- }
    If Not CompOk('LD6', 'LED0603', False, 0.0, 27.8750, 20.5250, 0.002, Why) Then Fail('after: ' + Why);
    HiddenOk('LD6', 'after', 2);
    If Not CompOk('R136', 'R0201', False, 0.0, 27.3000, 21.4200, 0.002, Why) Then Fail('after: ' + Why);
    HiddenOk('R136', 'after', 2);
    VPad('LD6', 'K', 'FT-RXTX-LED', 28.6751, 20.5250);
    VPad('LD6', 'A', 'NetLD6_A', 27.0749, 20.5250);
    VPad('R136', '1', 'VCC3V3', 27.0000, 21.4200);
    VPad('R136', '2', 'NetLD6_A', 27.6000, 21.4200);
    k := DotWhere(29.6500, 20.5500, 33.7250, 19.9450, W);
    If k = 1 Then Info := Info + 'LD6 dot rode with LD6 to ' + W + '; '
    Else If k = 2 Then Fail('after: LD6 dot stayed at ' + W + ' (it did not move with LD6)')
    Else Fail('after: LD6 dot is ' + W + ', expected (29.6500, 20.5500) r 0.100 w 0.200');
    If OneTextAt(eTopOverlay, 'LD6', 37.1400, 19.6000, 0.0, 0.002, Why) = Nil Then Fail('after: ' + Why);
    If NBad > 0 Then
        ShowMessage('DO NOT SAVE (PlaceLD6L): ' + IntToStr(NBad) + ' check(s) failed. Close the PcbDoc WITHOUT saving and reopen it.' + #13#10 + Bad)
    Else
        ShowMessage('PlaceLD6L OK: LD6 at (27.8750, 20.5250) rot 0 and R136 at (27.3000, 21.4200) rot 0 (Top); ' + IntToStr(NPadOk) + ' of 4 pads within 0.001 mm; ' + Info + #13#10 + 'Next: FabBCopper_LD6 > CopperLD6.');
End;
