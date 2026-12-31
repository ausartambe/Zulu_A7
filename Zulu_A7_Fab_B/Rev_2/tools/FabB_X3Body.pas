{ FabB_X3Body.pas -- GENERATED 2026-12-03 by tools/route/x3_3m/emit_x3_scripts.py; do not edit by hand.
  Fab B Rev 2: the 3D bodies of X3 = 3M 2908-05WB-MG (TS-2197-02), as no-PMOD Rev 4 NoPmodX3Body.pas + NoPmodX3Tab.pas:
    main body     x 1.80..16.00, y 5.70..19.70 (14.20 x 14.00)
    lock housing  x 0.80..1.80, y 5.70..10.10 (1.0 mm proud of the 14.20 edge at the G1 / mouth corner)
  both extruded 1.85 mm (tools/body_heights.json), Mechanical 13, projected Top, standoff 0, colour $808080 -- the boxes
  tools/body_check.py builds from tools/body_mech.json X3 (off + extra).
  Run X3Body with zulu_a7_fab_b.PcbDoc focused after FabB_X3Place. Refuses unless X3 is the 3M footprint at
  (8.900, 12.700) rotation 90 Top. The ECO footprint swap leaves X3 with no body (the Hirose body went with the old
  footprint): 0 bodies -> both added; 1 body (anything) -> removed and both added; 2 bodies matching both boxes (0.02 mm)
  -> already done, nothing changed; anything else -> refuses. Also checks that BTN's single body moved with it
  (x 16.875..20.075, y 10.82..15.02). Re-counts after; a miss is DO NOT SAVE. }

Var
    Brd   : IPCB_Board;
    Bad   : String;
    NBad  : Integer;


Function TargetPath : String;
Var
    S : String;
Begin
    S := Chr(92);
    Result := S + 'Zulu_A7_Fab_B' + S + 'Rev_1_1' + S + 'Imported zulu_a7.PrjPcb' + S + 'zulu_a7_fab_b.PcbDoc';
End;

Function GuardBoard(Who : String) : IPCB_Board;
Var
    Doc : IDocument;
Begin
    Result := Nil;
    Doc := GetWorkspace.DM_FocusedDocument;
    If (Doc = Nil) Or (Pos(TargetPath, Doc.DM_FullPath) = 0) Then
    Begin
        ShowMessage('Refusing (' + Who + '): focus' + TargetPath + ' first; nothing changed.');
        Exit;
    End;
    Result := PCBServer.GetCurrentPCBBoard;
    If Result = Nil Then
    Begin
        ShowMessage('Refusing (' + Who + '): no PCB board is current; nothing changed.');
        Exit;
    End;
    If Pos('zulu_a7_fab_b.PcbDoc', Result.FileName) = 0 Then
    Begin
        ShowMessage('Refusing (' + Who + '): the current board is ' + Result.FileName + ', not zulu_a7_fab_b.PcbDoc; nothing changed.');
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

Function CompAt(Ref, Pat : String; Rot, X, Y, Tol : Double) : Boolean;
Var
    C : IPCB_Component;
    cx, cy : Double;
Begin
    Result := False;
    C := Brd.GetPcbComponentByRefDes(Ref);
    If C = Nil Then Exit;
    If C.Pattern <> Pat Then Exit;
    If C.Layer <> eTopLayer Then Exit;
    cx := CoordToMMs(C.X - Brd.XOrigin);
    cy := CoordToMMs(C.Y - Brd.YOrigin);
    If (Abs(cx - X) > Tol) Or (Abs(cy - Y) > Tol) Then Exit;
    If RotOff(C.Rotation, Rot) > 0.01 Then Exit;
    Result := True;
End;


{ bodies of Ref: count, and how many match box A and box B within 0.02 mm (outline bounding box) }
Function Bodies(Ref : String; Var NA, NB : Integer; AX0, AY0, AX1, AY1, BX0, BY0, BX1, BY1 : Double) : Integer;
Var
    It : IPCB_BoardIterator;
    B  : IPCB_ComponentBody;
    Rc : TCoordRect;
    x0, y0, x1, y1 : Double;
Begin
    Result := 0;
    NA := 0;
    NB := 0;
    It := Brd.BoardIterator_Create;
    It.AddFilter_ObjectSet(MkSet(eComponentBodyObject));
    It.AddFilter_LayerSet(AllLayers);
    It.AddFilter_Method(eProcessAll);
    B := It.FirstPCBObject;
    While B <> Nil Do
    Begin
        If B.InComponent Then
        Begin
            If B.Component.Name.Text = Ref Then
            Begin
                Result := Result + 1;
                Rc := B.BoundingRectangle;
                x0 := CoordToMMs(Rc.Left - Brd.XOrigin);
                y0 := CoordToMMs(Rc.Bottom - Brd.YOrigin);
                x1 := CoordToMMs(Rc.Right - Brd.XOrigin);
                y1 := CoordToMMs(Rc.Top - Brd.YOrigin);
                If (Abs(x0 - AX0) < 0.02) And (Abs(y0 - AY0) < 0.02) And (Abs(x1 - AX1) < 0.02) And (Abs(y1 - AY1) < 0.02) Then NA := NA + 1;
                If (Abs(x0 - BX0) < 0.02) And (Abs(y0 - BY0) < 0.02) And (Abs(x1 - BX1) < 0.02) And (Abs(y1 - BY1) < 0.02) Then NB := NB + 1;
            End;
        End;
        B := It.NextPCBObject;
    End;
    Brd.BoardIterator_Destroy(It);
End;

Function FirstBody(Ref : String) : IPCB_ComponentBody;
Var
    It : IPCB_BoardIterator;
    B  : IPCB_ComponentBody;
Begin
    Result := Nil;
    It := Brd.BoardIterator_Create;
    It.AddFilter_ObjectSet(MkSet(eComponentBodyObject));
    It.AddFilter_LayerSet(AllLayers);
    It.AddFilter_Method(eProcessAll);
    B := It.FirstPCBObject;
    While B <> Nil Do
    Begin
        If B.InComponent Then
            If B.Component.Name.Text = Ref Then Result := B;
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
    B.BodyProjection := eBoardSide_Top;
    Md := B.ModelFactory_CreateExtruded(0, MMsToCoord(H), $808080);
    B.SetModel(Md);
    Cm.AddPCBObject(B);
    Brd.AddPCBObject(B);
End;

Procedure X3Body;
Var
    Cm  : IPCB_Component;
    Old : IPCB_ComponentBody;
    n, na, nb, k1, k2 : Integer;
    Removed : String;
Begin
    Brd := GuardBoard('X3Body');
    If Brd = Nil Then Exit;
    Bad := '';
    NBad := 0;
    Removed := 'none';
    If Not CompAt('X3', '3M-2908-05WB-MG', 90, 8.900000, 12.700000, 0.002) Then
    Begin
        ShowMessage('Refusing (X3Body): X3 is not the 3M-2908-05WB-MG at (8.900, 12.700) rotation 90 Top; run FabB_X3Place first. Nothing changed.');
        Exit;
    End;
    If Not CompAt('BTN', 'PTS810', 90, 18.475030, 12.920025, 0.002) Then
    Begin
        ShowMessage('Refusing (X3Body): BTN is not at (18.4750, 12.9200); run FabB_X3Place first. Nothing changed.');
        Exit;
    End;
    Cm := Brd.GetPcbComponentByRefDes('X3');
    n := Bodies('X3', na, nb, 1.800000, 5.700000, 16.000000, 19.700000, 0.800000, 5.700000, 1.800000, 10.100000);
    If (n = 2) And (na = 1) And (nb = 1) Then
    Begin
        ShowMessage('X3Body: X3 already has both 3M bodies; nothing changed.');
        Exit;
    End;
    If n > 1 Then
    Begin
        ShowMessage('Refusing (X3Body): X3 owns ' + IntToStr(n) + ' bodies that are not exactly the two 3M bodies; nothing changed.');
        Exit;
    End;
    PCBServer.PreProcess;
    Try
        If n = 1 Then
        Begin
            Old := FirstBody('X3');
            Removed := 'one old body';
            Cm.RemovePCBObject(Old);
            Brd.RemovePCBObject(Old);
        End;
        AddBody(Cm, 1.800000, 5.700000, 16.000000, 19.700000, 1.85);
        AddBody(Cm, 0.800000, 5.700000, 1.800000, 10.100000, 1.85);
    Finally
        PCBServer.PostProcess;
    End;
    Brd.ViewManager_FullUpdate;
    n := Bodies('X3', na, nb, 1.800000, 5.700000, 16.000000, 19.700000, 0.800000, 5.700000, 1.800000, 10.100000);
    If (n <> 2) Or (na <> 1) Or (nb <> 1) Then
        Fail('X3 has ' + IntToStr(n) + ' bodies after the change (main matches ' + IntToStr(na) + ', housing ' + IntToStr(nb) + ')');
    k1 := Bodies('BTN', k2, na, 16.875030, 10.820025, 20.075030, 15.020025, 16.875030, 10.820025, 20.075030, 15.020025);
    If (k1 <> 1) Or (k2 <> 1) Then
        Fail('BTN has ' + IntToStr(k1) + ' bodies, ' + IntToStr(k2) + ' at the moved box (did it follow the part?)');
    If NBad > 0 Then
        ShowMessage('DO NOT SAVE: ' + IntToStr(NBad) + ' check(s) failed. Close the PcbDoc WITHOUT saving and reopen it.' + #13#10 + Bad)
    Else
        ShowMessage('X3Body OK: removed ' + Removed + '; added the 3M body (14.20 x 14.00) and the lock housing, 1.85 mm, ' +
            'Mechanical 13, Top. BTN body moved with BTN. Next: the copper script, then FabB_X3Keepout.');
End;
