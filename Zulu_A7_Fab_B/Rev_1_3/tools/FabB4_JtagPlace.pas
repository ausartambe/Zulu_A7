{ FabB4_JtagPlace.pas -- GENERATED 2026-12-11 by tools/route/rev4/jtag/final/emit_rev4_scripts.py; do not edit by hand.
  Fab B Rev 4: JP3 / JP4 JTAG headers beside X3 as on no-PMOD (owner request; judged plan C, tools/route/rev4/jtag/
  DECISION.md).  RUN FIRST.  Moves (origins mm, Components6-calibrated in final/placement.json):
    JP3  (64.3000, 21.6800) rot 0 TOP -> (11.4200, 21.0000) rot 0 TOP
    JP4  (64.3000, 3.7200) rot 0 TOP -> (3.8000, 21.0000) rot 0 TOP
    C11  (5.2999, 21.3900) rot 0 BOTTOM -> (4.6499, 22.3400) rot 0 BOTTOM
    C12  (7.5998, 21.3900) rot 0 BOTTOM -> (6.9498, 22.3400) rot 0 BOTTOM
    C13  (2.5999, 21.4400) rot 0 BOTTOM -> (2.1500, 19.5900) rot 180 BOTTOM
    R34  (11.4200, 19.2900) rot 0 BOTTOM -> (14.4200, 17.5900) rot 90 BOTTOM
    R35  (9.8998, 21.3900) rot 0 BOTTOM -> (10.5700, 22.3400) rot 180 BOTTOM
  Rev_1_2 PlaceRN pattern with NAMED anchor pads (set rotation, then origin; accepted only when both anchors land within
  0.001 mm, trying +90 steps).  Then JP3 / JP4 pads get the NoPmodJtagFix.pas local stack (Mode := ePadMode_LocalStack,
  Bottom land 1.30 mm; Top 1.524, Mid stays 1.408 round on pin 1 / 1.524 round on pins 2-3 as stored), and the X3, R34,
  JP3, JP4 designators are hidden (C11 C12 C13 R35 already are).  A placement moves component primitives only; the free
  copper stays, so final/base_moved.json is what FabBCopper_Rev4Jtag expects next.
  Preconditions (nothing changes unless ALL hold): the seven parts' footprint, side, origin (0.002 mm) and rotation,
  comments hidden, C11 C12 C13 R35 designators hidden, JP3 JP4 R34 designators SHOWN (the ones this script hides), pad
  counts, all 22 pads' names, nets and places (0.002 mm), the six JP pads Top 1.524 / Bottom 1.524 / hole 1.016, X3
  (3M-2908-05WB-MG, 12 pads) at its Components6 origin (8.9000, 12.7000) rot 90 on TOP with its designator SHOWN and comment hidden.
  After: origins + rotations, 22 pads within 0.001 mm with their nets, the six JP stacks, 8 designators hidden; any miss
  is DO NOT SAVE.  The title is not touched (owner 2026-12-11).  Procedure PlaceJtag4. }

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
    Result := S + 'Zulu_A7_Fab_B' + S + 'Rev_1_3' + S + 'Imported zulu_a7.PrjPcb' + S + 'zulu_a7_fab_b.PcbDoc';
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
        ShowMessage('Refusing (' + Who + '): the current board is ' + Result.FileName + ', not the Rev 4 board; nothing changed.');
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

{ part Ref: designator visibility as wanted (WantName), comment hidden, NP pads }
Procedure ShowOk(Ref, Stage : String; WantName : Boolean; NP : Integer);
Var
    C : IPCB_Component;
Begin
    C := Brd.GetPcbComponentByRefDes(Ref);
    If C = Nil Then Begin Fail(Stage + ': ' + Ref + ' is not on the board'); Exit; End;
    If C.NameOn And (Not WantName) Then Fail(Stage + ': ' + Ref + ' designator is shown (expected hidden)');
    If (Not C.NameOn) And WantName Then Fail(Stage + ': ' + Ref + ' designator is hidden (expected shown)');
    If C.CommentOn Then Fail(Stage + ': ' + Ref + ' comment is shown (the silk plan assumes it hidden)');
    If PadCount(C) <> NP Then Fail(Stage + ': ' + Ref + ' has ' + IntToStr(PadCount(C)) + ' pads, expected ' + IntToStr(NP));
End;

{ NoPmodJtagFix.pas writes: designator off }
Procedure HideName(Ref : String);
Var
    C : IPCB_Component;
Begin
    C := Brd.GetPcbComponentByRefDes(Ref);
    C.BeginModify;
    C.NameOn := False;
    C.EndModify;
End;

Function StackStr(P : IPCB_Pad) : String;
Begin
    Result := 'mode ' + IntToStr(P.Mode) + ' top ' + FormatFloat('0.000', CoordToMMs(P.TopXSize)) + 'x' +
              FormatFloat('0.000', CoordToMMs(P.TopYSize)) + '/' + IntToStr(P.TopShape) + ' mid ' +
              FormatFloat('0.000', CoordToMMs(P.MidXSize)) + 'x' + FormatFloat('0.000', CoordToMMs(P.MidYSize)) + '/' +
              IntToStr(P.MidShape) + ' bot ' + FormatFloat('0.000', CoordToMMs(P.BotXSize)) + 'x' +
              FormatFloat('0.000', CoordToMMs(P.BotYSize)) + '/' + IntToStr(P.BotShape) + ' hole ' +
              FormatFloat('0.000', CoordToMMs(P.HoleSize));
End;

{ pad Ref-PName lands (mm): Top TX square (Sq) or round, Bottom BX, hole 1.016; IsLocal: stack mode local, Mid MXs round,
  Bottom shape = Top shape }
Procedure StackOk(Ref, PName, Stage : String; TX, MXs, BX : Double; Sq, IsLocal : Boolean);
Var
    C : IPCB_Component;
    P : IPCB_Pad;
    s : String;
Begin
    C := Brd.GetPcbComponentByRefDes(Ref);
    If C = Nil Then Begin Fail(Stage + ': ' + Ref + ' is not on the board'); Exit; End;
    P := FindPad(C, PName);
    If P = Nil Then Begin Fail(Stage + ': ' + Ref + '-' + PName + ' not found'); Exit; End;
    s := Ref + '-' + PName + ' ' + StackStr(P);
    If (Abs(CoordToMMs(P.TopXSize) - TX) > 0.002) Or (Abs(CoordToMMs(P.TopYSize) - TX) > 0.002) Then
        Fail(Stage + ': ' + s + ' (Top land expected ' + FormatFloat('0.000', TX) + ')');
    If (Abs(CoordToMMs(P.BotXSize) - BX) > 0.002) Or (Abs(CoordToMMs(P.BotYSize) - BX) > 0.002) Then
        Fail(Stage + ': ' + s + ' (Bottom land expected ' + FormatFloat('0.000', BX) + ')');
    If Abs(CoordToMMs(P.HoleSize) - 1.016) > 0.002 Then Fail(Stage + ': ' + s + ' (hole expected 1.016)');
    If Sq And (P.TopShape = eRounded) Then Fail(Stage + ': ' + s + ' (pin 1 must stay square)');
    If (Not Sq) And (P.TopShape <> eRounded) Then Fail(Stage + ': ' + s + ' (expected round)');
    If IsLocal Then
    Begin
        If P.Mode <> ePadMode_LocalStack Then Fail(Stage + ': ' + s + ' (stack mode is not local)');
        If (Abs(CoordToMMs(P.MidXSize) - MXs) > 0.002) Or (Abs(CoordToMMs(P.MidYSize) - MXs) > 0.002) Then
            Fail(Stage + ': ' + s + ' (Mid land expected ' + FormatFloat('0.000', MXs) + ')');
        If P.MidShape <> eRounded Then Fail(Stage + ': ' + s + ' (Mid land expected round)');
        If P.BotShape <> P.TopShape Then Fail(Stage + ': ' + s + ' (Bottom shape differs from Top)');
    End;
    If Stage = 'check' Then Info := Info + s + #13#10;
End;

{ NoPmodJtagFix.pas loop, the same writes: every pad of Ref to a local (top / mid / bottom) stack, Bottom land 1.30 mm }
Procedure SetJpStack(Ref : String);
Var
    Cm : IPCB_Component;
    It : IPCB_GroupIterator;
    P  : IPCB_Pad;
Begin
    Cm := Brd.GetPcbComponentByRefDes(Ref);
    It := Cm.GroupIterator_Create;
    It.AddFilter_ObjectSet(MkSet(ePadObject));
    P := It.FirstPCBObject;
    While P <> Nil Do
    Begin
        P.BeginModify;
        P.Mode := ePadMode_LocalStack;
        P.BotXSize := MMsToCoord(1.30);
        P.BotYSize := MMsToCoord(1.30);
        P.EndModify;
        P := It.NextPCBObject;
    End;
    Cm.GroupIterator_Destroy(It);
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

Procedure PlaceJtag4;
Var
    Why : String;
Begin
    Brd := GuardBoard('PlaceJtag4');
    If Brd = Nil Then Exit;
    Bad := '';
    NBad := 0;
    NPadOk := 0;
    Info := '';
    If CompOk('JP3', '1X03-NOSILK', False, 0.0, 11.4200, 21.0000, 0.002, Why) Then
    Begin
        ShowMessage('PlaceJtag4: JP3 is already at (11.4200, 21.0000) rot 0; nothing changed (was this script run before?).');
        Exit;
    End;
    If Not CompOk('JP3', '1X03-NOSILK', False, 0.0, 64.3000, 21.6800, 0.002, Why) Then Fail('before: ' + Why);
    ShowOk('JP3', 'before', True, 3);
    PrePad('JP3', '1', 'TCK', 61.7600, 21.6800);
    PrePad('JP3', '2', 'TMS', 64.3000, 21.6800);
    PrePad('JP3', '3', 'GND', 66.8400, 21.6800);
    If Not CompOk('JP4', '1X03-NOSILK', False, 0.0, 64.3000, 3.7200, 0.002, Why) Then Fail('before: ' + Why);
    ShowOk('JP4', 'before', True, 3);
    PrePad('JP4', '1', 'TDI', 61.7600, 3.7200);
    PrePad('JP4', '2', 'TDO', 64.3000, 3.7200);
    PrePad('JP4', '3', 'VCC3V3', 66.8400, 3.7200);
    If Not CompOk('C11', 'C0402', True, 0.0, 5.2999, 21.3900, 0.002, Why) Then Fail('before: ' + Why);
    ShowOk('C11', 'before', False, 2);
    PrePad('C11', '1', 'GND', 4.6499, 21.3900);
    PrePad('C11', '2', 'VCC3V3', 5.9499, 21.3900);
    If Not CompOk('C12', 'C0402', True, 0.0, 7.5998, 21.3900, 0.002, Why) Then Fail('before: ' + Why);
    ShowOk('C12', 'before', False, 2);
    PrePad('C12', '1', 'GND', 6.9498, 21.3900);
    PrePad('C12', '2', 'VCC3V3', 8.2498, 21.3900);
    If Not CompOk('C13', 'C0603', True, 0.0, 2.5999, 21.4400, 0.002, Why) Then Fail('before: ' + Why);
    ShowOk('C13', 'before', False, 2);
    PrePad('C13', '1', 'GND', 1.7500, 21.4400);
    PrePad('C13', '2', 'VCC3V3', 3.4498, 21.4400);
    If Not CompOk('R34', '742C083', True, 0.0, 11.4200, 19.2900, 0.002, Why) Then Fail('before: ' + Why);
    ShowOk('R34', 'before', True, 8);
    PrePad('R34', '1', 'SD-DAT0', 11.0200, 20.1899);
    PrePad('R34', '2', 'SD-DAT1', 11.8201, 20.1899);
    PrePad('R34', '3', 'SD-DAT2', 12.6199, 20.1899);
    PrePad('R34', '4', 'SD-DAT3', 13.4200, 20.1899);
    PrePad('R34', '5', 'VCC3V3', 13.4200, 18.3901);
    PrePad('R34', '6', 'VCC3V3', 12.6199, 18.3901);
    PrePad('R34', '7', 'VCC3V3', 11.8201, 18.3901);
    PrePad('R34', '8', 'VCC3V3', 11.0200, 18.3901);
    If Not CompOk('R35', 'R0402', True, 0.0, 9.8998, 21.3900, 0.002, Why) Then Fail('before: ' + Why);
    ShowOk('R35', 'before', False, 2);
    PrePad('R35', '1', 'SD-CMD', 9.2498, 21.3900);
    PrePad('R35', '2', 'VCC3V3', 10.5498, 21.3900);
    StackOk('JP3', '1', 'before', 1.5240, 0, 1.5240, True, False);
    StackOk('JP3', '2', 'before', 1.5240, 0, 1.5240, False, False);
    StackOk('JP3', '3', 'before', 1.5240, 0, 1.5240, False, False);
    StackOk('JP4', '1', 'before', 1.5240, 0, 1.5240, True, False);
    StackOk('JP4', '2', 'before', 1.5240, 0, 1.5240, False, False);
    StackOk('JP4', '3', 'before', 1.5240, 0, 1.5240, False, False);
    If Not CompOk('X3', '3M-2908-05WB-MG', False, 90.0, 8.9000, 12.7000, 0.002, Why) Then Fail('before: ' + Why);
    ShowOk('X3', 'before', True, 12);
    If NBad > 0 Then
    Begin
        ShowMessage('Refusing (PlaceJtag4): ' + IntToStr(NBad) + ' precondition(s) failed; NOTHING was changed.' + #13#10 + Bad);
        Exit;
    End;

    { ---- apply ---- }
    PCBServer.PreProcess;
    Try
        PlaceRN('JP3', 0.0, 11.4200, 21.0000, '1', 8.8800, 21.0000, '3', 13.9600, 21.0000);
        PlaceRN('JP4', 0.0, 3.8000, 21.0000, '1', 1.2600, 21.0000, '3', 6.3400, 21.0000);
        PlaceRN('C11', 0.0, 4.6499, 22.3400, '1', 3.9999, 22.3400, '2', 5.2999, 22.3400);
        PlaceRN('C12', 0.0, 6.9498, 22.3400, '1', 6.2998, 22.3400, '2', 7.5998, 22.3400);
        PlaceRN('C13', 180.0, 2.1500, 19.5900, '1', 2.9999, 19.5900, '2', 1.3001, 19.5900);
        PlaceRN('R34', 90.0, 14.4200, 17.5900, '1', 13.5201, 17.1899, '5', 15.3199, 19.5900);
        PlaceRN('R35', 180.0, 10.5700, 22.3400, '1', 11.2200, 22.3400, '2', 9.9200, 22.3400);
        SetJpStack('JP3');
        SetJpStack('JP4');
        HideName('X3');
        HideName('R34');
        HideName('JP3');
        HideName('JP4');
    Finally
        PCBServer.PostProcess;
    End;
    Brd.ViewManager_FullUpdate;

    { ---- after ---- }
    If Not CompOk('JP3', '1X03-NOSILK', False, 0.0, 11.4200, 21.0000, 0.002, Why) Then Fail('after: ' + Why);
    ShowOk('JP3', 'after', False, 3);
    If Not CompOk('JP4', '1X03-NOSILK', False, 0.0, 3.8000, 21.0000, 0.002, Why) Then Fail('after: ' + Why);
    ShowOk('JP4', 'after', False, 3);
    If Not CompOk('C11', 'C0402', True, 0.0, 4.6499, 22.3400, 0.002, Why) Then Fail('after: ' + Why);
    ShowOk('C11', 'after', False, 2);
    If Not CompOk('C12', 'C0402', True, 0.0, 6.9498, 22.3400, 0.002, Why) Then Fail('after: ' + Why);
    ShowOk('C12', 'after', False, 2);
    If Not CompOk('C13', 'C0603', True, 180.0, 2.1500, 19.5900, 0.002, Why) Then Fail('after: ' + Why);
    ShowOk('C13', 'after', False, 2);
    If Not CompOk('R34', '742C083', True, 90.0, 14.4200, 17.5900, 0.002, Why) Then Fail('after: ' + Why);
    ShowOk('R34', 'after', False, 8);
    If Not CompOk('R35', 'R0402', True, 180.0, 10.5700, 22.3400, 0.002, Why) Then Fail('after: ' + Why);
    ShowOk('R35', 'after', False, 2);
    ShowOk('X3', 'after', False, 12);
    VPad('C11', '1', 'GND', 3.9999, 22.3400);
    VPad('C11', '2', 'VCC3V3', 5.2999, 22.3400);
    VPad('C12', '1', 'GND', 6.2998, 22.3400);
    VPad('C12', '2', 'VCC3V3', 7.5998, 22.3400);
    VPad('C13', '1', 'GND', 2.9999, 19.5900);
    VPad('C13', '2', 'VCC3V3', 1.3001, 19.5900);
    VPad('JP3', '1', 'TCK', 8.8800, 21.0000);
    VPad('JP3', '2', 'TMS', 11.4200, 21.0000);
    VPad('JP3', '3', 'GND', 13.9600, 21.0000);
    VPad('JP4', '1', 'TDI', 1.2600, 21.0000);
    VPad('JP4', '2', 'TDO', 3.8000, 21.0000);
    VPad('JP4', '3', 'VCC3V3', 6.3400, 21.0000);
    VPad('R34', '1', 'SD-DAT0', 13.5201, 17.1899);
    VPad('R34', '2', 'SD-DAT1', 13.5201, 17.9901);
    VPad('R34', '3', 'SD-DAT2', 13.5201, 18.7899);
    VPad('R34', '4', 'SD-DAT3', 13.5201, 19.5900);
    VPad('R34', '5', 'VCC3V3', 15.3199, 19.5900);
    VPad('R34', '6', 'VCC3V3', 15.3199, 18.7899);
    VPad('R34', '7', 'VCC3V3', 15.3199, 17.9901);
    VPad('R34', '8', 'VCC3V3', 15.3199, 17.1899);
    VPad('R35', '1', 'SD-CMD', 11.2200, 22.3400);
    VPad('R35', '2', 'VCC3V3', 9.9200, 22.3400);
    StackOk('JP3', '1', 'after', 1.5240, 1.4080, 1.3000, True, True);
    StackOk('JP3', '2', 'after', 1.5240, 1.5240, 1.3000, False, True);
    StackOk('JP3', '3', 'after', 1.5240, 1.5240, 1.3000, False, True);
    StackOk('JP4', '1', 'after', 1.5240, 1.4080, 1.3000, True, True);
    StackOk('JP4', '2', 'after', 1.5240, 1.5240, 1.3000, False, True);
    StackOk('JP4', '3', 'after', 1.5240, 1.5240, 1.3000, False, True);
    If NBad > 0 Then
        ShowMessage('DO NOT SAVE (PlaceJtag4): ' + IntToStr(NBad) + ' check(s) failed. Close the PcbDoc WITHOUT saving and reopen it.' + #13#10 + Bad)
    Else
        ShowMessage('PlaceJtag4 OK: 7 parts placed; ' + IntToStr(NPadOk) + ' of 22 pads within 0.001 mm; JP3 / JP4 local stack (Bottom 1.30); X3 R34 JP3 JP4 designators hidden; ' + Info + #13#10 + 'Next: FabBCopper_Rev4Jtag > CopperRev4Jtag.');
End;
