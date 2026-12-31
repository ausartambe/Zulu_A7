{ FabB3_X2Bodies.pas -- GENERATED 2026-12-10 by tools/route/rev3/final/emit_rev3_scripts.py; do not edit by hand.
  Fab B Rev 3: X2's four bottom header-housing bodies follow the new strips (pins 10 / 30 moved 10.16 mm west):
    old (Rev 2, FabB_SyncBodies)            new (body_check.build on prep/base_new.json)
    X2[1-10]   x 35.5600..60.9600 y 22.8600..25.4000      X2[1-9]    x 38.1000..60.9600 y 22.8600..25.4000
    X2[11-20]  x 0.0000..25.4000 y 22.8600..25.4000      X2[10-20]  x 0.0000..27.9400 y 22.8600..25.4000
    X2[21-30]  x 35.5600..60.9600 y 0.0000..2.5400      X2[21-29]  x 38.1000..60.9600 y 0.0000..2.5400
    X2[31-40]  x 0.0000..25.4000 y 0.0000..2.5400      X2[30-40]  x 0.0000..27.9400 y 0.0000..2.5400
  each extruded 2.70 mm, Mechanical 13, projected Bottom, standoff 0, colour $808080 (FabB_SyncBodies AddBody).
  RUN after FabB3_X2Pads (X2-10 / X2-30 must already be at x 26.67). X2 owns exactly the 4 old bodies (bounding box
  within 0.02 mm, each once) -> all 4 removed, the 4 new added; already the 4 new -> nothing changed; anything else ->
  refuses. Re-counts after (4 bodies, each new box once, all projected Bottom); a miss is DO NOT SAVE.
  Procedure X2Bodies3. }

Var
    Brd    : IPCB_Board;
    Bad    : String;
    NBad   : Integer;
    NPadOk : Integer;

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

Function BodyTotal(Ref : String) : Integer;
Var
    It : IPCB_BoardIterator;
    B  : IPCB_ComponentBody;
Begin
    Result := 0;
    It := Brd.BoardIterator_Create;
    It.AddFilter_ObjectSet(MkSet(eComponentBodyObject));
    It.AddFilter_LayerSet(AllLayers);
    It.AddFilter_Method(eProcessAll);
    B := It.FirstPCBObject;
    While B <> Nil Do
    Begin
        If B.InComponent Then
            If B.Component.Name.Text = Ref Then Result := Result + 1;
        B := It.NextPCBObject;
    End;
    Brd.BoardIterator_Destroy(It);
End;

{ bodies of Ref whose bounding box is (X0, Y0)-(X1, Y1) within 0.02 mm (and projected Bottom when NeedBot) }
Function BoxCount(Ref : String; X0, Y0, X1, Y1 : Double; NeedBot : Boolean) : Integer;
Var
    It : IPCB_BoardIterator;
    B  : IPCB_ComponentBody;
    Rc : TCoordRect;
Begin
    Result := 0;
    It := Brd.BoardIterator_Create;
    It.AddFilter_ObjectSet(MkSet(eComponentBodyObject));
    It.AddFilter_LayerSet(AllLayers);
    It.AddFilter_Method(eProcessAll);
    B := It.FirstPCBObject;
    While B <> Nil Do
    Begin
        If B.InComponent Then
            If B.Component.Name.Text = Ref Then
            Begin
                Rc := B.BoundingRectangle;
                If (Abs(MX(Rc.Left) - X0) < 0.02) And (Abs(MY(Rc.Bottom) - Y0) < 0.02) And (Abs(MX(Rc.Right) - X1) < 0.02) And
                   (Abs(MY(Rc.Top) - Y1) < 0.02) Then
                    If (Not NeedBot) Or (B.BodyProjection = eBoardSide_Bottom) Then Result := Result + 1;
            End;
        B := It.NextPCBObject;
    End;
    Brd.BoardIterator_Destroy(It);
End;

Procedure AddBody(Cm : IPCB_Component; X0, Y0, X1, Y1, H : Double);
Var
    B  : IPCB_ComponentBody;
    Ct : IPCB_Contour;
    Md : IPCB_Model;
Begin
    B := PCBServer.PCBObjectFactory(eComponentBodyObject, eNoDimension, eCreate_Default);
    Ct := PCBServer.PCBContourFactory;
    Ct.AddPoint(Brd.XOrigin + MMsToCoord(X0), Brd.YOrigin + MMsToCoord(Y0));
    Ct.AddPoint(Brd.XOrigin + MMsToCoord(X1), Brd.YOrigin + MMsToCoord(Y0));
    Ct.AddPoint(Brd.XOrigin + MMsToCoord(X1), Brd.YOrigin + MMsToCoord(Y1));
    Ct.AddPoint(Brd.XOrigin + MMsToCoord(X0), Brd.YOrigin + MMsToCoord(Y1));
    B.SetOutlineContour(Ct);
    B.Layer := eMechanical13;
    B.BodyProjection := eBoardSide_Bottom;
    Md := B.ModelFactory_CreateExtruded(0, MMsToCoord(H), $808080);
    B.SetModel(Md);
    Cm.AddPCBObject(B);
    Brd.AddPCBObject(B);
End;

Procedure X2Bodies3;
Var
    Cm   : IPCB_Component;
    It   : IPCB_BoardIterator;
    B    : IPCB_ComponentBody;
    Kill : TInterfaceList;
    i, n, na, nn : Integer;
    Why  : String;
Begin
    Brd := GuardBoard('X2Bodies3');
    If Brd = Nil Then Exit;
    Bad := '';
    NBad := 0;
    NPadOk := 0;
    If Not CompOk('X2', 'ZULU-DIP37', False, 0, 0.0000, 0.0000, 0.002, Why) Then Fail('before: ' + Why);
    If Not PadOk('X2', '10', 'CHAN7', 26.6700, 24.1300, 0.002, Why) Then Fail('before: run FabB3_X2Pads first -- ' + Why);
    If Not PadOk('X2', '30', 'CHAN20', 26.6700, 1.2700, 0.002, Why) Then Fail('before: run FabB3_X2Pads first -- ' + Why);
    If NBad > 0 Then
    Begin
        ShowMessage('Refusing (X2Bodies3): ' + IntToStr(NBad) + ' precondition(s) failed; NOTHING was changed.' + #13#10 + Bad);
        Exit;
    End;
    n := BodyTotal('X2');
    na := 0;
    nn := 0;
    na := na + BoxCount('X2', 35.5600, 22.8600, 60.9600, 25.4000, False);
    na := na + BoxCount('X2', 0.0000, 22.8600, 25.4000, 25.4000, False);
    na := na + BoxCount('X2', 35.5600, 0.0000, 60.9600, 2.5400, False);
    na := na + BoxCount('X2', 0.0000, 0.0000, 25.4000, 2.5400, False);
    nn := nn + BoxCount('X2', 38.1000, 22.8600, 60.9600, 25.4000, False);
    nn := nn + BoxCount('X2', 0.0000, 22.8600, 27.9400, 25.4000, False);
    nn := nn + BoxCount('X2', 38.1000, 0.0000, 60.9600, 2.5400, False);
    nn := nn + BoxCount('X2', 0.0000, 0.0000, 27.9400, 2.5400, False);
    If (n = 4) And (nn = 4) Then
    Begin
        ShowMessage('X2Bodies3: X2 already has the four Rev 3 bodies; nothing changed.');
        Exit;
    End;
    If (n <> 4) Or (na <> 4) Then
    Begin
        ShowMessage('Refusing (X2Bodies3): X2 owns ' + IntToStr(n) + ' bodies, ' + IntToStr(na) + ' of them at the Rev 2 boxes ' +
            '(expected 4 and 4); NOTHING was changed.');
        Exit;
    End;
    If BoxCount('X2', 35.5600, 22.8600, 60.9600, 25.4000, False) <> 1 Then Fail('before: old body x 35.5600..60.9600 y 22.8600..25.4000 is not there exactly once');
    If BoxCount('X2', 0.0000, 22.8600, 25.4000, 25.4000, False) <> 1 Then Fail('before: old body x 0.0000..25.4000 y 22.8600..25.4000 is not there exactly once');
    If BoxCount('X2', 35.5600, 0.0000, 60.9600, 2.5400, False) <> 1 Then Fail('before: old body x 35.5600..60.9600 y 0.0000..2.5400 is not there exactly once');
    If BoxCount('X2', 0.0000, 0.0000, 25.4000, 2.5400, False) <> 1 Then Fail('before: old body x 0.0000..25.4000 y 0.0000..2.5400 is not there exactly once');
    If NBad > 0 Then
    Begin
        ShowMessage('Refusing (X2Bodies3): ' + IntToStr(NBad) + ' precondition(s) failed; NOTHING was changed.' + #13#10 + Bad);
        Exit;
    End;

    Cm := Brd.GetPcbComponentByRefDes('X2');
    Kill := TInterfaceList.Create;
    It := Brd.BoardIterator_Create;
    It.AddFilter_ObjectSet(MkSet(eComponentBodyObject));
    It.AddFilter_LayerSet(AllLayers);
    It.AddFilter_Method(eProcessAll);
    B := It.FirstPCBObject;
    While B <> Nil Do
    Begin
        If B.InComponent Then
            If B.Component.Name.Text = 'X2' Then Kill.Add(B);
        B := It.NextPCBObject;
    End;
    Brd.BoardIterator_Destroy(It);
    PCBServer.PreProcess;
    Try
        For i := 0 To Kill.Count - 1 Do
        Begin
            B := Kill.Items[i];
            Cm.RemovePCBObject(B);
            Brd.RemovePCBObject(B);
        End;
        AddBody(Cm, 38.1000, 22.8600, 60.9600, 25.4000, 2.700);
        AddBody(Cm, 0.0000, 22.8600, 27.9400, 25.4000, 2.700);
        AddBody(Cm, 38.1000, 0.0000, 60.9600, 2.5400, 2.700);
        AddBody(Cm, 0.0000, 0.0000, 27.9400, 2.5400, 2.700);
    Finally
        PCBServer.PostProcess;
    End;
    Brd.ViewManager_FullUpdate;
    n := BodyTotal('X2');
    If n <> 4 Then Fail('after: X2 owns ' + IntToStr(n) + ' bodies, expected 4');
    If BoxCount('X2', 38.1000, 22.8600, 60.9600, 25.4000, True) <> 1 Then Fail('after: new body x 38.1000..60.9600 y 22.8600..25.4000 is not there exactly once, projected Bottom');
    If BoxCount('X2', 0.0000, 22.8600, 27.9400, 25.4000, True) <> 1 Then Fail('after: new body x 0.0000..27.9400 y 22.8600..25.4000 is not there exactly once, projected Bottom');
    If BoxCount('X2', 38.1000, 0.0000, 60.9600, 2.5400, True) <> 1 Then Fail('after: new body x 38.1000..60.9600 y 0.0000..2.5400 is not there exactly once, projected Bottom');
    If BoxCount('X2', 0.0000, 0.0000, 27.9400, 2.5400, True) <> 1 Then Fail('after: new body x 0.0000..27.9400 y 0.0000..2.5400 is not there exactly once, projected Bottom');
    If NBad > 0 Then
        ShowMessage('DO NOT SAVE: ' + IntToStr(NBad) + ' check(s) failed. Close the PcbDoc WITHOUT saving and reopen it.' + #13#10 + Bad)
    Else
        ShowMessage('X2Bodies3 OK: removed ' + IntToStr(Kill.Count) + ' Rev 2 bodies, added the 4 Rev 3 header housings ' +
            '(1-9, 10-20, 21-29, 30-40; 2.70 mm, Mechanical 13, Bottom). Next: FabB3_Silk.');
    Kill.Free;
End;
