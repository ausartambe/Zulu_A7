{ AsarX3Body_MX1.pas -- GENERATED 2026-12-16 by tools/route/x3_molex/altium/emit_body.py from plan final; do not edit by hand.
  Run X3BodyMX1 after PlaceX3MolexMX1: X3 (MOLEX-503398-1892) gets its 3D body, x 36.9500..51.0000, y 4.8800..17.9800,
  extruded 1.40 mm from the Bottom, standoff 0, Mechanical 13, colour $808080, as every other part of this board.
  The ECO footprint swap leaves X3 without a body. Refuses with NOTHING changed unless Rev_3 asar_feather.PcbDoc is
  focused, X3 is at its final place and owns no body. Re-measures the body afterwards. The body overhangs the board
  edge by 0.20 mm on purpose (card mouth). DO NOT SAVE or a script-error box: close WITHOUT saving and reopen. }

Var
    Brd : IPCB_Board;
    Report : String;
    NBad : Integer;

{ the tail of the only path this script accepts; Chr(92) is the path separator }
Function TargetPath : String;
Var
    S : String;
Begin
    S := Chr(92);
    Result := S + 'Asar_feather' + S + 'Rev_3' + S + 'Asar_feather.PrjPcb' + S + 'asar_feather.PcbDoc';
End;

Function EndsWithTarget(P : String) : Boolean;
Var
    tail, full : String;
Begin
    tail := UpperCase(TargetPath);
    full := UpperCase(P);
    Result := (Length(full) >= Length(tail)) And (Copy(full, Length(full) - Length(tail) + 1, Length(tail)) = tail);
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
        ShowMessage('Refusing (' + Who + '): the current board is ' + Result.FileName + ', not ' + TargetPath + '; nothing changed.');
        Result := Nil;
        Exit;
    End;
End;

Procedure Fail(S : String);
Begin
    NBad := NBad + 1;
    If NBad <= 30 Then Report := Report + S + #13#10;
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

{ True when Ref is the footprint Pat on the Bottom, its origin at (X, Y) within Tol and its rotation Rot }
Function CompAt(Ref, Pat : String; Rot, X, Y, Tol : Double) : Boolean;
Var
    C : IPCB_Component;
    cx, cy : Double;
Begin
    Result := False;
    C := Brd.GetPcbComponentByRefDes(Ref);
    If C = Nil Then Exit;
    If C.Pattern <> Pat Then Exit;
    If C.Layer <> eBottomLayer Then Exit;
    cx := CoordToMMs(C.X - Brd.XOrigin);
    cy := CoordToMMs(C.Y - Brd.YOrigin);
    If (Abs(cx - X) > Tol) Or (Abs(cy - Y) > Tol) Then Exit;
    If RotOff(C.Rotation, Rot) > 0.01 Then Exit;
    Result := True;
End;

{ number of 3D bodies part Ref owns; -1 when the part is missing }
Function NBodies(Ref : String) : Integer;
Var
    Cm : IPCB_Component;
    GI : IPCB_GroupIterator;
    O  : IPCB_Primitive;
Begin
    Result := -1;
    Cm := Brd.GetPcbComponentByRefDes(Ref);
    If Cm = Nil Then Exit;
    Result := 0;
    GI := Cm.GroupIterator_Create;
    GI.AddFilter_ObjectSet(MkSet(eComponentBodyObject));
    O := GI.FirstPCBObject;
    While O <> Nil Do
    Begin
        Result := Result + 1;
        O := GI.NextPCBObject;
    End;
    Cm.GroupIterator_Destroy(GI);
End;

{ part Ref owns exactly one 3D body, on Mechanical 13, whose extent is (X0, Y0)-(X1, Y1) within 0.005 mm }
Procedure BodyOk(Ref : String; X0, Y0, X1, Y1 : Double; What : String);
Var
    Cm : IPCB_Component;
    GI : IPCB_GroupIterator;
    O  : IPCB_Primitive;
    R  : TCoordRect;
    nb, ok : Integer;
    got : String;
Begin
    Cm := Brd.GetPcbComponentByRefDes(Ref);
    If Cm = Nil Then
    Begin
        Fail(What + ' ' + Ref + ' missing');
        Exit;
    End;
    nb := 0;
    ok := 0;
    got := '';
    GI := Cm.GroupIterator_Create;
    GI.AddFilter_ObjectSet(MkSet(eComponentBodyObject));
    O := GI.FirstPCBObject;
    While O <> Nil Do
    Begin
        nb := nb + 1;
        R := O.BoundingRectangle;
        got := got + ' ' + FmtXY(CoordToMMs(R.Left - Brd.XOrigin), CoordToMMs(R.Bottom - Brd.YOrigin)) + '-' +
               FmtXY(CoordToMMs(R.Right - Brd.XOrigin), CoordToMMs(R.Top - Brd.YOrigin));
        If (Abs(CoordToMMs(R.Left - Brd.XOrigin) - X0) <= 0.005) And (Abs(CoordToMMs(R.Bottom - Brd.YOrigin) - Y0) <= 0.005) And
           (Abs(CoordToMMs(R.Right - Brd.XOrigin) - X1) <= 0.005) And (Abs(CoordToMMs(R.Top - Brd.YOrigin) - Y1) <= 0.005) And
           (O.Layer = eMechanical13) Then ok := ok + 1;
        O := GI.NextPCBObject;
    End;
    Cm.GroupIterator_Destroy(GI);
    If (nb <> 1) Or (ok <> 1) Then
        Fail(What + ' ' + Ref + ' owns ' + IntToStr(nb) + ' body/bodies,' + got + '; expected one Mechanical-13 body ' +
             FmtXY(X0, Y0) + '-' + FmtXY(X1, Y1));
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

Procedure X3BodyMX1;
Var
    Cm : IPCB_Component;
    n : Integer;
Begin
    Brd := GuardBoard('X3BodyMX1');
    If Brd = Nil Then Exit;
    Report := '';
    NBad := 0;
    If Not CompAt('X3', 'MOLEX-503398-1892', 270.0, 43.9750, 11.4300, 0.002) Then
    Begin
        ShowMessage('Refusing (X3BodyMX1): X3 is not the MOLEX-503398-1892 at (43.9750, 11.4300) rotation 270 on the Bottom; run PlaceX3MolexMX1 first. Nothing changed.');
        Exit;
    End;
    n := NBodies('X3');
    If n <> 0 Then
    Begin
        ShowMessage('Refusing (X3BodyMX1): X3 already owns ' + IntToStr(n) + ' 3D body/bodies; nothing changed.');
        Exit;
    End;
    Cm := Brd.GetPcbComponentByRefDes('X3');
    PCBServer.PreProcess;
    Try
        AddBody(Cm, 36.9500, 4.8800, 51.0000, 17.9800, 1.40);
    Finally
        PCBServer.PostProcess;
    End;
    Brd.ViewManager_FullUpdate;
    BodyOk('X3', 36.9500, 4.8800, 51.0000, 17.9800, 'after');
    If NBad > 0 Then
        ShowMessage('DO NOT SAVE (X3BodyMX1): the body check failed. Close the PcbDoc WITHOUT saving and reopen it.' + #13#10 + Report)
    Else
        ShowMessage('SAVE (X3BodyMX1 OK): X3 owns one 3D body, (36.9500, 4.8800)-(51.0000, 17.9800), 1.40 mm high, Mechanical 13, Bottom. Next: CopperX3MolexMX1 (FeatherCopper_X3Molex_MX1.pas). Save once, after the keep-out script.');
End;
