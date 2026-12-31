{ FabB3_Place.pas -- GENERATED 2026-12-10 by tools/route/rev3/final/emit_rev3_scripts.py; do not edit by hand.
  Fab B Rev 3 placement (owner decisions; tools/route/rev3/prep/moves.json):
  X1 Top (30.4800, 21.2585) rot 0 -> (33.0200, 21.2585) rot 0; X4 Top (31.3900, 4.9000) rot 0 -> (33.3900, 4.9000) rot
  0; LD6 Top (35.1999, 20.4000) rot 180 -> (35.5000, 20.0000) rot 180; R136 Top (36.0000, 19.0500) rot 90 -> (35.6000,
  19.1000) rot 0; R84 Bottom (30.8500, 20.8499) rot 0 -> (32.1500, 20.1500) rot 180; R86 Bottom (30.8500, 22.0498) rot
  0 -> (31.7500, 22.9500) rot 270.
  X1 / X4 / LD6 are pure translations (component origin set, rotation kept, FabB_X3Place PlaceXY pattern). R136 / R84 /
  R86 also rotate: FabB_SyncPlace PlaceR pattern -- set the rotation, then the origin, and accept it only when pads 1 and
  2 land on the planned pads within 0.001 mm, trying +90 steps (a Bottom part's rotation sense is mirrored).
  Placement moves component primitives only (pads, X4 outline, LD6 cathode dot, bodies, hidden designators); free
  copper stays, so the released copper (prep/base_cur.json) is what FabBCopper_Rev3 expects next.
  RUN SECOND (after FabB3_X2Pads, before FabBCopper_Rev3). Preconditions (nothing moves unless all hold): each part's
  footprint, side, origin and rotation (0.002 mm), its designator AND comment hidden (the silk plan assumes it), its pad
  count, and every pad's name (unique), net and place (0.002 mm). After: all 25 pads re-measured against
  prep/base_new.json (0.001 mm) and the six origins (0.002 mm); a miss is DO NOT SAVE. Procedure Place3. }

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

{ FabB_SyncPlace PlaceR: the side never changes here (each part stays on its side; checked before) }
Procedure PlaceR(Ref : String; Bot : Boolean; Rot, X, Y, X1, Y1, X2, Y2 : Double);
Var
    k : Integer;
    ok : Boolean;
    r : Double;
Begin
    ok := False;
    k := 0;
    While (Not ok) And (k < 4) Do
    Begin
        r := Rot + 90 * k;
        While r >= 360 Do r := r - 360;
        PlaceAt(Ref, r, X, Y);
        ok := PadAt(Ref, '1', X1, Y1) And PadAt(Ref, '2', X2, Y2);
        k := k + 1;
    End;
    If Not ok Then
        Fail('after: ' + Ref + ' pads 1/2 do not land on ' + FmtXY(X1, Y1) + ' / ' + FmtXY(X2, Y2) + ' at any rotation')
    Else
        Info := Info + Ref + ' rotation ' + FormatFloat('0.#', r) + '; ';
End;

Procedure PostOrigin(Ref : String; X, Y : Double);
Var
    C : IPCB_Component;
Begin
    C := Brd.GetPcbComponentByRefDes(Ref);
    If (Abs(MX(C.X) - X) > 0.002) Or (Abs(MY(C.Y) - Y) > 0.002) Then
        Fail('after: ' + Ref + ' origin is ' + FmtXY(MX(C.X), MY(C.Y)) + ', expected ' + FmtXY(X, Y));
End;

Procedure Place3;
Var
    Why : String;
Begin
    Brd := GuardBoard('Place3');
    If Brd = Nil Then Exit;
    Bad := '';
    NBad := 0;
    NPadOk := 0;
    Info := '';
    If CompOk('X1', 'MOLEX-105017-0001', False, 0, 33.0200, 21.2585, 0.002, Why) Then
    Begin
        ShowMessage('Place3: X1 is already at (33.0200, 21.2585); nothing changed (was this script run before?).');
        Exit;
    End;
    If Not PadOk('X2', '10', 'CHAN7', 26.6700, 24.1300, 0.002, Why) Then Fail('before: run FabB3_X2Pads first -- ' + Why);
    If Not PadOk('X2', '30', 'CHAN20', 26.6700, 1.2700, 0.002, Why) Then Fail('before: run FabB3_X2Pads first -- ' + Why);
    If Not CompOk('X1', 'MOLEX-105017-0001', False, 0.0, 30.4800, 21.2585, 0.002, Why) Then Fail('before: ' + Why);
    PreHidden('X1', 13);
    PrePad('X1', '1', 'USB5V0', 31.7800, 21.2585);
    PrePad('X1', '2', 'USB_D_N', 31.1300, 21.2585);
    PrePad('X1', '3', 'USB_D_P', 30.4800, 21.2585);
    PrePad('X1', '4', '', 29.8300, 21.2585);
    PrePad('X1', '5', 'GND', 29.1801, 21.2585);
    PrePad('X1', 'MH1', 'GND', 27.9799, 21.2585);
    PrePad('X1', 'MH2', 'GND', 32.9801, 21.2585);
    PrePad('X1', 'MP1', 'GND', 27.2801, 23.9585);
    PrePad('X1', 'MP2', 'GND', 29.4800, 23.9585);
    PrePad('X1', 'MP3', 'GND', 31.4800, 23.9585);
    PrePad('X1', 'MP4', 'GND', 33.6799, 23.9585);
    PrePad('X1', 'MS1', 'GND', 26.9799, 23.9585);
    PrePad('X1', 'MS2', 'GND', 33.9801, 23.9585);
    If Not CompOk('X4', 'JST-S2B-PH-SM4-TB', False, 0.0, 31.3900, 4.9000, 0.002, Why) Then Fail('before: ' + Why);
    PreHidden('X4', 4);
    PrePad('X4', '1', 'VBATT', 30.3900, 7.7500);
    PrePad('X4', '2', 'GND', 32.3900, 7.7500);
    PrePad('X4', 'MP1', '', 28.0400, 2.0000);
    PrePad('X4', 'MP2', '', 34.7400, 2.0000);
    If Not CompOk('LD6', 'LED0603', False, 180.0, 35.1999, 20.4000, 0.002, Why) Then Fail('before: ' + Why);
    PreHidden('LD6', 2);
    PrePad('LD6', 'A', 'NetLD6_A', 36.0000, 20.4000);
    PrePad('LD6', 'K', 'FT-RXTX-LED', 34.3998, 20.4000);
    If Not CompOk('R136', 'R0201', False, 90.0, 36.0000, 19.0500, 0.002, Why) Then Fail('before: ' + Why);
    PreHidden('R136', 2);
    PrePad('R136', '1', 'VCC3V3', 36.0000, 18.7500);
    PrePad('R136', '2', 'NetLD6_A', 36.0000, 19.3500);
    If Not CompOk('R84', 'R0402', True, 0.0, 30.8500, 20.8499, 0.002, Why) Then Fail('before: ' + Why);
    PreHidden('R84', 2);
    PrePad('R84', '1', 'LED2', 30.2000, 20.8499);
    PrePad('R84', '2', 'N$LD2A', 31.5000, 20.8499);
    If Not CompOk('R86', 'R0402', True, 0.0, 30.8500, 22.0498, 0.002, Why) Then Fail('before: ' + Why);
    PreHidden('R86', 2);
    PrePad('R86', '1', 'GND', 30.2000, 22.0498);
    PrePad('R86', '2', 'N$BTN', 31.5000, 22.0498);
    If NBad > 0 Then
    Begin
        ShowMessage('Refusing (Place3): ' + IntToStr(NBad) + ' precondition(s) failed; NOTHING was changed.' + #13#10 + Bad);
        Exit;
    End;

    PCBServer.PreProcess;
    Try
        PlaceXY('X1', 33.0200, 21.2585);
        PlaceXY('X4', 33.3900, 4.9000);
        PlaceXY('LD6', 35.5000, 20.0000);
        PlaceR('R136', False, 0.0, 35.6000, 19.1000, 35.3000, 19.1000, 35.9000, 19.1000);
        PlaceR('R84', True, 180.0, 32.1500, 20.1500, 32.8000, 20.1500, 31.5000, 20.1500);
        PlaceR('R86', True, 270.0, 31.7500, 22.9500, 31.7500, 23.6000, 31.7500, 22.3000);
    Finally
        PCBServer.PostProcess;
    End;
    Brd.ViewManager_FullUpdate;

    VPad('X1', '1', 'USB5V0', 34.3200, 21.2585);
    VPad('X1', '2', 'USB_D_N', 33.6700, 21.2585);
    VPad('X1', '3', 'USB_D_P', 33.0200, 21.2585);
    VPad('X1', '4', '', 32.3700, 21.2585);
    VPad('X1', '5', 'GND', 31.7201, 21.2585);
    VPad('X1', 'MH1', 'GND', 30.5199, 21.2585);
    VPad('X1', 'MH2', 'GND', 35.5201, 21.2585);
    VPad('X1', 'MP1', 'GND', 29.8201, 23.9585);
    VPad('X1', 'MP2', 'GND', 32.0200, 23.9585);
    VPad('X1', 'MP3', 'GND', 34.0200, 23.9585);
    VPad('X1', 'MP4', 'GND', 36.2199, 23.9585);
    VPad('X1', 'MS1', 'GND', 29.5199, 23.9585);
    VPad('X1', 'MS2', 'GND', 36.5201, 23.9585);
    VPad('X4', '1', 'VBATT', 32.3900, 7.7500);
    VPad('X4', '2', 'GND', 34.3900, 7.7500);
    VPad('X4', 'MP1', '', 30.0400, 2.0000);
    VPad('X4', 'MP2', '', 36.7400, 2.0000);
    VPad('LD6', 'A', 'NetLD6_A', 36.3001, 20.0000);
    VPad('LD6', 'K', 'FT-RXTX-LED', 34.6999, 20.0000);
    VPad('R136', '1', 'VCC3V3', 35.3000, 19.1000);
    VPad('R136', '2', 'NetLD6_A', 35.9000, 19.1000);
    VPad('R84', '1', 'LED2', 32.8000, 20.1500);
    VPad('R84', '2', 'N$LD2A', 31.5000, 20.1500);
    VPad('R86', '1', 'GND', 31.7500, 23.6000);
    VPad('R86', '2', 'N$BTN', 31.7500, 22.3000);
    If Not CompOk('X1', 'MOLEX-105017-0001', False, 0.0, 33.0200, 21.2585, 0.002, Why) Then Fail('after: ' + Why);
    If Not CompOk('X4', 'JST-S2B-PH-SM4-TB', False, 0.0, 33.3900, 4.9000, 0.002, Why) Then Fail('after: ' + Why);
    If Not CompOk('LD6', 'LED0603', False, 180.0, 35.5000, 20.0000, 0.002, Why) Then Fail('after: ' + Why);
    PostOrigin('R136', 35.6000, 19.1000);
    PostOrigin('R84', 32.1500, 20.1500);
    PostOrigin('R86', 31.7500, 22.9500);
    If NBad > 0 Then
        ShowMessage('DO NOT SAVE: ' + IntToStr(NBad) + ' check(s) failed after the moves (' + IntToStr(NPadOk) +
            ' of 25 pads in place). Close the PcbDoc WITHOUT saving and reopen it.' + #13#10 + Bad)
    Else
        ShowMessage('Place3 OK: X1 +2.54, X4 +2.00, LD6, R136, R84, R86 placed; 25 of 25 pads within 0.001 mm of ' +
            'prep/base_new.json (' + Info + '). Next: FabBCopper_Rev3 (PlaceRev3). Save only after the whole sequence.');
End;
