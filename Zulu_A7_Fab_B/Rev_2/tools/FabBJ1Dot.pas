{ FabBJ1Dot.pas -- 2026-12-07, owner's yes after the Pmod-order review (docs/pmod_order.md).
  AddJ1Dot: one Top Overlay pin-1 dot for the Pmod header J1, owned by J1, the same size as the 14 dots of
  docs/pin1_silk_dots.md (full arc r 0.10, width 0.20 = a 0.40 mm dot), at (63.40, 19.05): just west of pin 1
  (the square pad at the north end of the inner column), 0.26 mm outside the socket body (63.86..68.94) so it stays
  visible with the socket soldered and a module fitted. Measured on the 2026-12-07 Gerbers: 0.59 mm to pad-1 copper,
  0.54 mm to its mask opening, 3.6 mm to other silk.
  RemoveJ1Dot: takes it off again (only an arc of exactly that size at that spot).
  Run with Zulu_A7_Fab_B\Rev_1_1\Imported zulu_a7.PrjPcb\zulu_a7_fab_b.PcbDoc focused, then DRC and File > Save. }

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

Function DotAt(Cm : IPCB_Component) : IPCB_Arc;
Var GI : IPCB_GroupIterator; O : IPCB_Primitive;
Begin
    Result := Nil;
    GI := Cm.GroupIterator_Create;
    GI.AddFilter_ObjectSet(MkSet(eArcObject));
    O := GI.FirstPCBObject;
    While O <> Nil Do
    Begin
        If (O.Layer = eTopOverlay) And (Abs(CoordToMMs(O.XCenter - Brd.XOrigin) - 63.4000) < 0.05) And
           (Abs(CoordToMMs(O.YCenter - Brd.YOrigin) - 19.0500) < 0.05) Then Result := O;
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

Function CheckJ1(Var Msg : String) : IPCB_Component;
Var Cm : IPCB_Component; P : IPCB_Pad;
Begin
    Result := Nil;
    Cm := Brd.GetPcbComponentByRefDes('J1');
    If Cm = Nil Then Begin Msg := 'J1 not found'; Exit; End;
    If Cm.Layer <> eTopLayer Then Begin Msg := 'J1 is not on Top'; Exit; End;
    P := FindPad(Cm, '1');
    If P = Nil Then Begin Msg := 'J1 has no pad 1'; Exit; End;
    If (Abs(CoordToMMs(P.X - Brd.XOrigin) - 65.1300) > 0.002) Or (Abs(CoordToMMs(P.Y - Brd.YOrigin) - 19.0500) > 0.002) Then
    Begin Msg := 'J1-1 is not at (65.13, 19.05): not the Pmod-order board'; Exit; End;
    Result := Cm;
End;

Procedure AddJ1Dot;
Var Cm : IPCB_Component; A : IPCB_Arc; Msg : String;
Begin
    If Not Ready(GetWorkspace.DM_FocusedDocument) Then Exit;
    Msg := '';
    Cm := CheckJ1(Msg);
    If Cm = Nil Then Begin ShowMessage('Refusing, nothing changed: ' + Msg); Exit; End;
    If DotAt(Cm) <> Nil Then Begin ShowMessage('Refusing, nothing changed: J1 already has a dot'); Exit; End;
    PCBServer.PreProcess;
    A := PCBServer.PCBObjectFactory(eArcObject, eNoDimension, eCreate_Default);
    A.XCenter := Brd.XOrigin + MMsToCoord(63.4000);
    A.YCenter := Brd.YOrigin + MMsToCoord(19.0500);
    A.Radius := MMsToCoord(0.1000);
    A.LineWidth := MMsToCoord(0.2000);
    A.StartAngle := 0;
    A.EndAngle := 360;
    A.Layer := eTopOverlay;
    Cm.AddPCBObject(A);
    Brd.AddPCBObject(A);
    PCBServer.PostProcess;
    Brd.ViewManager_FullUpdate;
    ShowMessage('Added the J1 pin-1 dot at (63.40, 19.05). Run DRC, then File > Save.');
End;

Procedure RemoveJ1Dot;
Var Cm : IPCB_Component; A : IPCB_Arc; Msg : String;
Begin
    If Not Ready(GetWorkspace.DM_FocusedDocument) Then Exit;
    Msg := '';
    Cm := CheckJ1(Msg);
    If Cm = Nil Then Begin ShowMessage('Refusing, nothing changed: ' + Msg); Exit; End;
    A := DotAt(Cm);
    If (A = Nil) Or (Abs(CoordToMMs(A.Radius) - 0.1000) > 0.001) Or (Abs(CoordToMMs(A.LineWidth) - 0.2000) > 0.001) Then
    Begin ShowMessage('Nothing removed: no J1 dot of the planned size at (63.40, 19.05)'); Exit; End;
    Cm.RemovePCBObject(A);
    Brd.RemovePCBObject(A);
    Brd.ViewManager_FullUpdate;
    ShowMessage('Removed the J1 pin-1 dot. Run DRC, then File > Save.');
End;
