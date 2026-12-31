{ FabBLedDots.pas -- 2026-11-28, Fab B Rev 2: cathode dots for the new LEDs LD5 (DONE) and LD6 (UART RX/TX), owner rule
  2026-11-20: a polarity dot on every polarized part (docs/pin1_silk_dots.md). Same 0.40 mm dot as LD1-LD4 (arc r 0.10,
  width 0.20, Top Overlay, owned by the part). LD5: K + (0.95, 0.575) exactly as LD1-LD4 (LD5 sits in their column),
  0.30 mm to LD5-K. LD6 (rotated 180, cathode west): K + (-0.95, -0.575), 0.30 mm to LD6-K and 0.275 mm to U2-50/51
  (the mirrored north spot lands on X1's mounting pad MH2). Port of the Asar Feather's AsarLedDots.pas. Run AddLedDots
  with the Fab B Rev 2 board focused, then DRC and File > Save. }

Var
    Brd : IPCB_Board;

Function FindPad(Cm : IPCB_Component; AName : String) : IPCB_Pad;
Var GI : IPCB_GroupIterator; O : IPCB_Primitive;
Begin
    Result := Nil;
    GI := Cm.GroupIterator_Create;
    GI.AddFilter_ObjectSet(MkSet(ePadObject));
    O := GI.FirstPCBObject;
    While O <> Nil Do
    Begin
        If O.Name = AName Then Result := O;
        O := GI.NextPCBObject;
    End;
    Cm.GroupIterator_Destroy(GI);
End;

Function DotAt(Cm : IPCB_Component; ALayer : TLayer; X, Y, R, W : Double) : IPCB_Arc;
Var GI : IPCB_GroupIterator; O : IPCB_Primitive;
Begin
    Result := Nil;
    GI := Cm.GroupIterator_Create;
    GI.AddFilter_ObjectSet(MkSet(eArcObject));
    O := GI.FirstPCBObject;
    While O <> Nil Do
    Begin
        If (O.Layer = ALayer) And (Abs(CoordToMMs(O.XCenter - Brd.XOrigin) - X) < 0.05) And
           (Abs(CoordToMMs(O.YCenter - Brd.YOrigin) - Y) < 0.05) Then Result := O;
        O := GI.NextPCBObject;
    End;
    Cm.GroupIterator_Destroy(GI);
End;

Function Ready(Doc : IDocument) : Boolean;
Begin
    Result := False;
    If (Doc = Nil) Or (Pos('\Zulu_A7_Fab_B\Rev_1_1\Imported zulu_a7.PrjPcb\zulu_a7_fab_b.PcbDoc', Doc.DM_FullPath) = 0) Then
    Begin
        ShowMessage('Refusing: focus Zulu_A7_Fab_B\Rev_1_1\Imported zulu_a7.PrjPcb\zulu_a7_fab_b.PcbDoc first.');
        Exit;
    End;
    Brd := PCBServer.GetCurrentPCBBoard;
    Result := Brd <> Nil;
End;

Function CheckPart(ARef, APad : String; ATop : Boolean; PX, PY : Double; Var Msg : String) : IPCB_Component;
Var Cm : IPCB_Component; P : IPCB_Pad;
Begin
    Result := Nil;
    Cm := Brd.GetPcbComponentByRefDes(ARef);
    If Cm = Nil Then Begin Msg := ARef + ' not found'; Exit; End;
    If ATop And (Cm.Layer <> eTopLayer) Then Begin Msg := ARef + ' is not on Top'; Exit; End;
    If (Not ATop) And (Cm.Layer <> eBottomLayer) Then Begin Msg := ARef + ' is not on Bottom'; Exit; End;
    P := FindPad(Cm, APad);
    If P = Nil Then Begin Msg := ARef + ' has no pad ' + APad; Exit; End;
    If (Abs(CoordToMMs(P.X - Brd.XOrigin) - PX) > 0.002) Or (Abs(CoordToMMs(P.Y - Brd.YOrigin) - PY) > 0.002) Then
    Begin Msg := ARef + '-' + APad + ' is not where the plan measured it'; Exit; End;
    Result := Cm;
End;

Procedure AddLedDots;
Var
    Cm : IPCB_Component;
    A : IPCB_Arc;
    Msg : String;
    Cms : TInterfaceList;
    i : Integer;
Begin
    If Not Ready(GetWorkspace.DM_FocusedDocument) Then Exit;
    Msg := '';
    Cms := TInterfaceList.Create;
    Cm := CheckPart('LD5', 'K', True, 23.0000, 14.1850, Msg);
    If Cm = Nil Then Begin ShowMessage('Refusing, nothing changed: ' + Msg); Exit; End;
    If DotAt(Cm, eTopOverlay, 23.9500, 14.7600, 0.1000, 0.2000) <> Nil Then Begin ShowMessage('Refusing, nothing changed: LD5 already has a dot'); Exit; End;
    Cms.Add(Cm);
    Cm := CheckPart('LD6', 'K', True, 34.4000, 20.4000, Msg);
    If Cm = Nil Then Begin ShowMessage('Refusing, nothing changed: ' + Msg); Exit; End;
    If DotAt(Cm, eTopOverlay, 33.4500, 19.8250, 0.1000, 0.2000) <> Nil Then Begin ShowMessage('Refusing, nothing changed: LD6 already has a dot'); Exit; End;
    Cms.Add(Cm);
    PCBServer.PreProcess;
    Cm := Cms.Items[0];
    A := PCBServer.PCBObjectFactory(eArcObject, eNoDimension, eCreate_Default);
    A.XCenter := Brd.XOrigin + MMsToCoord(23.9500);
    A.YCenter := Brd.YOrigin + MMsToCoord(14.7600);
    A.Radius := MMsToCoord(0.1000);
    A.LineWidth := MMsToCoord(0.2000);
    A.StartAngle := 0;
    A.EndAngle := 360;
    A.Layer := eTopOverlay;
    Cm.AddPCBObject(A);
    Brd.AddPCBObject(A);
    Cm := Cms.Items[1];
    A := PCBServer.PCBObjectFactory(eArcObject, eNoDimension, eCreate_Default);
    A.XCenter := Brd.XOrigin + MMsToCoord(33.4500);
    A.YCenter := Brd.YOrigin + MMsToCoord(19.8250);
    A.Radius := MMsToCoord(0.1000);
    A.LineWidth := MMsToCoord(0.2000);
    A.StartAngle := 0;
    A.EndAngle := 360;
    A.Layer := eTopOverlay;
    Cm.AddPCBObject(A);
    Brd.AddPCBObject(A);
    PCBServer.PostProcess;
    Brd.ViewManager_FullUpdate;
    ShowMessage('AddLedDots: 2 cathode dots added (LD5, LD6). Run DRC, then File > Save.');
End;
