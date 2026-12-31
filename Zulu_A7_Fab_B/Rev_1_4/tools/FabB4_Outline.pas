{ FabB4_Outline.pas -- GENERATED 2026-12-11 by tools/route/rev4/j1/final/emit_j1_scripts.py; do not edit by hand.
  Fab B Rev 4 J1 step: cut the board from 69.85 x 25.40 mm (2.75 x 1.00 in) to 68.58 x 25.40 mm (2.70 x 1.00 in).
  RUN SECOND (after FabB4_J1Place > PlaceJ1Rev4).  The method of no-PMOD tools/NoPmod_Board.pas (NoPmodOutline +
  NoPmodPolygons, run on no-PMOD revisions 1, 2 and 4; writing Board.BoardOutline directly does not stick):
   - the four Mechanical 1 edge tracks (0.10 mm) of the old rectangle are removed and four new ones drawn (Edge(),
     copied verbatim), selected, and PCB:PlaceBoardOutline (Mode BOARDOUTLINE_FROM_SEL_PRIMS) redefines the board shape
     (Board6 outline and the layer-stack board region) from them;
   - the L2_GND_PLANE (L2-GND, GND) and L5_VCC3V3_PLANE (L5-VCC3V3, VCC3V3) polygons' east vertices move 69.6000 -> 68.3300
     (the 0.25 mm pullback kept on every edge), PolygonRepour := eAlwaysRepour, Rebuild.
  Preconditions (nothing changes unless ALL hold): J1 at (65.1300, 12.7000) rot 90 (FabB4_J1Place ran); Mechanical 1 holds exactly four
  tracks, the edges of the 69.85 x 25.40 rectangle, 0.10 wide, free; the board outline has 4 or 5 vertices, all on x 0 or
  69.85 (two on 69.85), box 0,0..69.85,25.40; exactly two polygons, the two planes, each with two vertices on x 69.60 and the rest on
  x 0.25.  After: the same probes on 68.58 / 68.33; any miss is DO NOT SAVE.  Procedure OutlineRev4. }

Var
    Brd    : IPCB_Board;
    Bad    : String;
    NBad   : Integer;
    NPadOk : Integer;
    Info   : String;
    Kill   : TInterfaceList;
    Polys  : TInterfaceList;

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

Procedure Edge(Board : IPCB_Board; ax1, ay1, ax2, ay2 : Double);
Var
    T : IPCB_Track;
Begin
    T := PCBServer.PCBObjectFactory(eTrackObject, eNoDimension, eCreate_Default);
    T.X1 := Board.XOrigin + MMsToCoord(ax1); T.Y1 := Board.YOrigin + MMsToCoord(ay1);
    T.X2 := Board.XOrigin + MMsToCoord(ax2); T.Y2 := Board.YOrigin + MMsToCoord(ay2);
    T.Layer := eMechanical1;
    T.Width := MMsToCoord(0.1);
    Board.AddPCBObject(T);
    PCBServer.SendMessageToRobots(Board.I_ObjectAddress, c_BroadCast, PCBM_BoardRegisteration, T.I_ObjectAddress);
    T.Selected := True;
End;

{ Mechanical 1 tracks: how many there are }
Function Mech1Count : Integer;
Var
    It : IPCB_BoardIterator;
    T  : IPCB_Track;
Begin
    Result := 0;
    It := Brd.BoardIterator_Create;
    It.AddFilter_ObjectSet(MkSet(eTrackObject));
    It.AddFilter_LayerSet(MkSet(eMechanical1));
    It.AddFilter_Method(eProcessAll);
    T := It.FirstPCBObject;
    While T <> Nil Do
    Begin
        Result := Result + 1;
        T := It.NextPCBObject;
    End;
    Brd.BoardIterator_Destroy(It);
End;

{ Mechanical 1 tracks from (X1, Y1) to (X2, Y2) (either order, 0.002 mm), 0.10 mm wide, not in a component; AddKill: also
  collect them in Kill }
Function EdgeCount(X1, Y1, X2, Y2 : Double; AddKill : Boolean) : Integer;
Var
    It : IPCB_BoardIterator;
    T  : IPCB_Track;
    a, b : Boolean;
Begin
    Result := 0;
    It := Brd.BoardIterator_Create;
    It.AddFilter_ObjectSet(MkSet(eTrackObject));
    It.AddFilter_LayerSet(MkSet(eMechanical1));
    It.AddFilter_Method(eProcessAll);
    T := It.FirstPCBObject;
    While T <> Nil Do
    Begin
        a := (Abs(MX(T.X1) - X1) < 0.002) And (Abs(MY(T.Y1) - Y1) < 0.002) And (Abs(MX(T.X2) - X2) < 0.002) And (Abs(MY(T.Y2) - Y2) < 0.002);
        b := (Abs(MX(T.X1) - X2) < 0.002) And (Abs(MY(T.Y1) - Y2) < 0.002) And (Abs(MX(T.X2) - X1) < 0.002) And (Abs(MY(T.Y2) - Y1) < 0.002);
        If (a Or b) And (Abs(CoordToMMs(T.Width) - 0.1) < 0.002) And (Not T.InComponent) Then
        Begin
            Result := Result + 1;
            If AddKill Then Kill.Add(T);
        End;
        T := It.NextPCBObject;
    End;
    Brd.BoardIterator_Destroy(It);
End;

{ the four Mechanical 1 edges of the W x 25.40 rectangle, each exactly once, and nothing else on Mechanical 1 }
Procedure EdgesOk(W : Double; Stage : String);
Var
    n1, n2, n3, n4, nall : Integer;
Begin
    n1 := EdgeCount(0, 0, W, 0, False);
    n2 := EdgeCount(W, 0, W, 25.4, False);
    n3 := EdgeCount(W, 25.4, 0, 25.4, False);
    n4 := EdgeCount(0, 25.4, 0, 0, False);
    nall := Mech1Count;
    If (n1 <> 1) Or (n2 <> 1) Or (n3 <> 1) Or (n4 <> 1) Or (nall <> 4) Then
        Fail(Stage + ': Mechanical 1 holds ' + IntToStr(nall) + ' tracks; edges of the ' + FormatFloat('0.00', W) +
             ' x 25.40 rectangle (S, E, N, W) found ' + IntToStr(n1) + IntToStr(n2) + IntToStr(n3) + IntToStr(n4) + ' times (each must be 1, 4 tracks in all)');
End;

{ Brd.BoardOutline: 4 or 5 vertices, every vertex x on 0 or W (two on W), box 0,0 .. W,25.40 (0.002 mm) }
Procedure OutlineOk(W : Double; Stage : String);
Var
    k, n, ne : Integer;
    Seg : TPolySegment;
    x : Double;
    s : String;
    R : TCoordRect;
Begin
    n := Brd.BoardOutline.PointCount;
    ne := 0;
    s := '';
    For k := 0 To n - 1 Do
    Begin
        Seg := Brd.BoardOutline.Segments[k];
        x := MX(Seg.vx);
        s := s + FormatFloat('0.000', x) + ' ';
        If Abs(x - W) <= 0.002 Then ne := ne + 1
        Else If Abs(x) > 0.002 Then Fail(Stage + ': board outline vertex x ' + FormatFloat('0.0000', x) + ' is neither 0 nor ' + FormatFloat('0.00', W));
    End;
    If (n < 4) Or (n > 5) Or (ne <> 2) Then
        Fail(Stage + ': board outline has ' + IntToStr(n) + ' vertices, ' + IntToStr(ne) + ' of them on x ' + FormatFloat('0.00', W) + ' (expected 4 or 5, and 2): x ' + s);
    R := Brd.BoardOutline.BoundingRectangle;
    If (Abs(MX(R.Left)) > 0.002) Or (Abs(MY(R.Bottom)) > 0.002) Or (Abs(MX(R.Right) - W) > 0.002) Or (Abs(MY(R.Top) - 25.4) > 0.002) Then
        Fail(Stage + ': board outline box x ' + FormatFloat('0.0000', MX(R.Left)) + '..' + FormatFloat('0.0000', MX(R.Right)) + ' y ' +
             FormatFloat('0.0000', MY(R.Bottom)) + '..' + FormatFloat('0.0000', MY(R.Top)) + ', expected 0..' + FormatFloat('0.00', W) + ' x 0..25.40');
    Info := Info + Stage + ' outline: ' + IntToStr(n) + ' vertices, x ' + s + '; box x ' + FormatFloat('0.000', MX(R.Left)) + '..' +
            FormatFloat('0.000', MX(R.Right)) + ' y ' + FormatFloat('0.000', MY(R.Bottom)) + '..' + FormatFloat('0.000', MY(R.Top)) + #13#10;
End;

{ every polygon of the board into Polys }
Procedure FindPolys;
Var
    It : IPCB_BoardIterator;
    P  : IPCB_Polygon;
Begin
    It := Brd.BoardIterator_Create;
    It.AddFilter_ObjectSet(MkSet(ePolyObject));
    It.AddFilter_LayerSet(AllLayers);
    It.AddFilter_Method(eProcessAll);
    P := It.FirstPCBObject;
    While P <> Nil Do
    Begin
        Polys.Add(P);
        P := It.NextPCBObject;
    End;
    Brd.BoardIterator_Destroy(It);
End;

{ the polygon of Polys named Nm (Nil when not exactly one) }
Function PolyNamed(Nm : String) : IPCB_Polygon;
Var
    i, n : Integer;
    P : IPCB_Polygon;
Begin
    Result := Nil;
    n := 0;
    For i := 0 To Polys.Count - 1 Do
    Begin
        P := Polys.Items[i];
        If P.Name = Nm Then
        Begin
            Result := P;
            n := n + 1;
        End;
    End;
    If n <> 1 Then Result := Nil;
End;

{ plane polygon Nm: on layer Ly, net Net, 4 or 5 vertices, exactly two of them on x XE and the others on x X0 (0.002 mm) }
Procedure PolyOk(Nm : String; Ly : TLayer; Net : String; X0, XE : Double; Stage : String);
Var
    P : IPCB_Polygon;
    k, n, ne, nbad : Integer;
    Seg : TPolySegment;
    x : Double;
    s, nn : String;
Begin
    P := PolyNamed(Nm);
    If P = Nil Then Begin Fail(Stage + ': not exactly one polygon named ' + Nm); Exit; End;
    nn := '';
    If P.Net <> Nil Then nn := P.Net.Name;
    If P.Layer <> Ly Then Fail(Stage + ': polygon ' + Nm + ' is not on its plane layer');
    If nn <> Net Then Fail(Stage + ': polygon ' + Nm + ' net is "' + nn + '", expected "' + Net + '"');
    n := P.PointCount;
    ne := 0;
    nbad := 0;
    s := '';
    For k := 0 To n - 1 Do
    Begin
        Seg := P.Segments[k];
        x := MX(Seg.vx);
        s := s + FormatFloat('0.000', x) + ' ';
        If Abs(x - XE) <= 0.002 Then ne := ne + 1
        Else If Abs(x - X0) > 0.002 Then nbad := nbad + 1;
    End;
    If (n < 4) Or (n > 5) Or (ne <> 2) Or (nbad <> 0) Then
        Fail(Stage + ': polygon ' + Nm + ' vertex x ' + s + '(expected 4 or 5 vertices, two on ' + FormatFloat('0.00', XE) + ', the rest on ' + FormatFloat('0.00', X0) + ')');
    Info := Info + Stage + ' ' + Nm + ' x ' + s + #13#10;
End;

Procedure OutlineRev4;
Var
    Why : String;
    P   : IPCB_Polygon;
    Seg : TPolySegment;
    i, k, n, nk, moved : Integer;
Begin
    Brd := GuardBoard('OutlineRev4');
    If Brd = Nil Then Exit;
    Bad := '';
    NBad := 0;
    NPadOk := 0;
    Info := '';
    Kill := TInterfaceList.Create;
    Polys := TInterfaceList.Create;
    If (EdgeCount(68.58, 0, 68.58, 25.4, False) = 1) And (EdgeCount(69.85, 0, 69.85, 25.4, False) = 0) Then
    Begin
        ShowMessage('OutlineRev4: the 68.58 mm east edge is already on Mechanical 1; nothing changed (was this script run before?).');
        Kill.Free;
        Polys.Free;
        Exit;
    End;
    If Not CompOk('J1', '2X06', False, 90.0, 65.1300, 12.7000, 0.002, Why) Then Fail('before (run FabB4_J1Place first): ' + Why);
    EdgesOk(69.85, 'before');
    OutlineOk(69.85, 'before');
    FindPolys;
    If Polys.Count <> 2 Then Fail('before: ' + IntToStr(Polys.Count) + ' polygons on the board, expected 2 (the planes)');
    PolyOk('L2_GND_PLANE', eMidLayer3, 'GND', 0.25, 69.60, 'before');
    PolyOk('L5_VCC3V3_PLANE', eMidLayer4, 'VCC3V3', 0.25, 69.60, 'before');
    nk := EdgeCount(0.00, 0.00, 69.85, 0.00, True);
    nk := EdgeCount(69.85, 0.00, 69.85, 25.40, True);
    nk := EdgeCount(69.85, 25.40, 0.00, 25.40, True);
    nk := EdgeCount(0.00, 25.40, 0.00, 0.00, True);
    If Kill.Count <> 4 Then Fail('before: collected ' + IntToStr(Kill.Count) + ' old edge tracks, expected 4');
    If NBad > 0 Then
    Begin
        ShowMessage('Refusing (OutlineRev4): ' + IntToStr(NBad) + ' precondition(s) failed; NOTHING was changed.' + #13#10 + Bad + #13#10 + Info);
        Kill.Free;
        Polys.Free;
        Exit;
    End;

    { ---- apply: outline (NoPmodOutline) ---- }
    Brd.CurrentLayer := eMechanical1;
    ResetParameters;
    AddStringParameter('Scope', 'All');
    RunProcess('PCB:DeSelect');
    PCBServer.PreProcess;
    Try
        For i := 0 To Kill.Count - 1 Do Brd.RemovePCBObject(Kill.Items[i]);
        Edge(Brd, 0.00, 0.00, 68.58, 0.00);
        Edge(Brd, 68.58, 0.00, 68.58, 25.40);
        Edge(Brd, 68.58, 25.40, 0.00, 25.40);
        Edge(Brd, 0.00, 25.40, 0.00, 0.00);
    Finally
        PCBServer.PostProcess;
    End;
    Brd.ViewManager_FullUpdate;
    ResetParameters;
    AddStringParameter('Mode', 'BOARDOUTLINE_FROM_SEL_PRIMS');
    RunProcess('PCB:PlaceBoardOutline');
    ResetParameters;
    AddStringParameter('Scope', 'All');
    RunProcess('PCB:DeSelect');

    { ---- apply: planes (NoPmodPolygons) ---- }
    PCBServer.SystemOptions.PolygonRepour := eAlwaysRepour;
    For i := 0 To Polys.Count - 1 Do
    Begin
        P := Polys.Items[i];
        n := P.PointCount;
        moved := 0;
        P.BeginModify;
        For k := 0 To n - 1 Do
        Begin
            Seg := P.Segments[k];
            If Abs(MX(Seg.vx) - 69.60) <= 0.002 Then
            Begin
                Seg.vx := Brd.XOrigin + MMsToCoord(68.33);
                P.Segments[k] := Seg;
                moved := moved + 1;
            End;
        End;
        P.EndModify;
        P.Rebuild;
        Info := Info + P.Name + ': ' + IntToStr(moved) + ' vertices moved of ' + IntToStr(n) + #13#10;
    End;
    Brd.ViewManager_FullUpdate;

    { ---- after ---- }
    EdgesOk(68.58, 'after');
    If EdgeCount(69.85, 0, 69.85, 25.4, False) <> 0 Then Fail('after: the old east edge is still on Mechanical 1');
    OutlineOk(68.58, 'after');
    PolyOk('L2_GND_PLANE', eMidLayer3, 'GND', 0.25, 68.33, 'after');
    PolyOk('L5_VCC3V3_PLANE', eMidLayer4, 'VCC3V3', 0.25, 68.33, 'after');
    If NBad > 0 Then
        ShowMessage('DO NOT SAVE (OutlineRev4): ' + IntToStr(NBad) + ' check(s) failed. Close the PcbDoc WITHOUT saving and reopen it.' + #13#10 + Bad + #13#10 + Info)
    Else
        ShowMessage('OutlineRev4 OK: board 68.58 x 25.40 mm (Mechanical 1 edges, board outline), planes pulled back to x 68.33.' + #13#10 + Info + 'Next: FabBCopper_Rev4J1 > CopperRev4J1.');
    Kill.Free;
    Polys.Free;
End;
