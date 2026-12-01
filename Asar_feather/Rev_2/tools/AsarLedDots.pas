{ AsarLedDots.pas -- 2026-11-27, cathode dots for the new LEDs LD5 (DONE) and LD6 (UART RX/TX), owner rule 2026-11-20:
  a polarity dot on every polarized part (docs/pin1_silk_dots.md). Same 0.40 mm dot as LD3/LD4 (arc r 0.10, width 0.20,
  Top Overlay, owned by the part). LD5: K + (0.975, -0.375) as on LD3/LD4, 0.275 mm to LD5-K's mask opening. LD6: 1.01 mm
  south of K (its east side is LD5's anode, 0.25 mm away), 0.31 mm to LD6-K's opening. Checked by
  tools/route/led_port/dot_check.py. Run AddLedDots with Asar_feather\Rev_1\Asar_feather.PrjPcbsar_feather.PcbDoc
  focused, then DRC and File > Save. }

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
    If (Doc = Nil) Or (Pos('\Asar_feather\Rev_1\Asar_feather.PrjPcb\asar_feather.PcbDoc', Doc.DM_FullPath) = 0) Then
    Begin
        ShowMessage('Refusing: focus Asar_feather\Rev_1\Asar_feather.PrjPcb\asar_feather.PcbDoc first.');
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
    Cm := CheckPart('LD5', 'K', True, 6.3300, 6.7600, Msg);
    If Cm = Nil Then Begin ShowMessage('Refusing, nothing changed: ' + Msg); Exit; End;
    If DotAt(Cm, eTopOverlay, 7.3050, 6.3850, 0.1000, 0.2000) <> Nil Then Begin ShowMessage('Refusing, nothing changed: LD5 already has a dot'); Exit; End;
    Cms.Add(Cm);
    Cm := CheckPart('LD6', 'K', True, 3.5800, 6.7600, Msg);
    If Cm = Nil Then Begin ShowMessage('Refusing, nothing changed: ' + Msg); Exit; End;
    If DotAt(Cm, eTopOverlay, 3.5800, 5.7500, 0.1000, 0.2000) <> Nil Then Begin ShowMessage('Refusing, nothing changed: LD6 already has a dot'); Exit; End;
    Cms.Add(Cm);
    PCBServer.PreProcess;
    Cm := Cms.Items[0];
    A := PCBServer.PCBObjectFactory(eArcObject, eNoDimension, eCreate_Default);
    A.XCenter := Brd.XOrigin + MMsToCoord(7.3050);
    A.YCenter := Brd.YOrigin + MMsToCoord(6.3850);
    A.Radius := MMsToCoord(0.1000);
    A.LineWidth := MMsToCoord(0.2000);
    A.StartAngle := 0;
    A.EndAngle := 360;
    A.Layer := eTopOverlay;
    Cm.AddPCBObject(A);
    Brd.AddPCBObject(A);
    Cm := Cms.Items[1];
    A := PCBServer.PCBObjectFactory(eArcObject, eNoDimension, eCreate_Default);
    A.XCenter := Brd.XOrigin + MMsToCoord(3.5800);
    A.YCenter := Brd.YOrigin + MMsToCoord(5.7500);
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
