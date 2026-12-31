{ FabB_J1Mirror.pas -- Fab B Rev 2 (2026-12-07): J1 (Pmod 2x6, footprint 2X06, rot 90 at (66.40, 12.70)) gets the
  schematic / Digilent Pmod pin order. Each of J1's 12 pads is mirrored about the part's own centre line y 12.70:
  pin 1 moves from (65.13, 6.35) to (65.13, 19.05), pin 6 from 19.05 to 6.35, pin 7 from (67.67, 6.35) to (67.67,
  19.05), and so on. Every pad keeps its name, net and shape (pad 1 stays the square one); only its y changes.
  Run it BEFORE FabBCopper_PmodOrder (which removes the old Pmod copper and places the new).
  Refuses, changing nothing, unless zulu_a7_fab_b.PcbDoc of Rev_1_1 is focused and J1 has exactly 12 pads, each at
  its pre-change place (x 65.13 for 1-6, 67.67 for 7-12; y 6.35 + 2.54 * ((n - 1) mod 6)). }

Procedure J1Mirror;
Var
    Brd : IPCB_Board;
    Cm  : IPCB_Component;
    GI  : IPCB_GroupIterator;
    O   : IPCB_Primitive;
    L   : TInterfaceList;
    Seen : TStringList;
    n, k, cnt : Integer;
    x, y, ex, ey : Double;
    Msg : String;
Begin
    Brd := PCBServer.GetCurrentPCBBoard;
    If Brd = Nil Then Begin ShowMessage('Open zulu_a7_fab_b.PcbDoc first.'); Exit; End;
    If (Pos('ZULU_A7_FAB_B\REV_1_1', UpperCase(Brd.FileName)) = 0) Or (Pos('ZULU_A7_FAB_B.PCBDOC', UpperCase(Brd.FileName)) = 0) Then
    Begin ShowMessage('Refusing: the focused board is not Zulu_A7_Fab_B\Rev_1_1 zulu_a7_fab_b.PcbDoc: ' + Brd.FileName); Exit; End;
    Cm := Brd.GetPcbComponentByRefDes('J1');
    If Cm = Nil Then Begin ShowMessage('Refusing: J1 not found.'); Exit; End;
    L := TInterfaceList.Create;
    Seen := TStringList.Create;
    cnt := 0;
    Msg := '';
    GI := Cm.GroupIterator_Create;
    GI.AddFilter_ObjectSet(MkSet(ePadObject));
    O := GI.FirstPCBObject;
    While O <> Nil Do
    Begin
        cnt := cnt + 1;
        n := 0;
        For k := 1 To 12 Do If O.Name = IntToStr(k) Then n := k;
        If n = 0 Then Msg := Msg + ' unexpected pad "' + O.Name + '"'
        Else If Seen.IndexOf(O.Name) >= 0 Then Msg := Msg + ' duplicate pad ' + O.Name
        Else
        Begin
            x := CoordToMMs(O.X - Brd.XOrigin);
            y := CoordToMMs(O.Y - Brd.YOrigin);
            If n <= 6 Then ex := 65.13 Else ex := 67.67;
            ey := 6.35 + 2.54 * ((n - 1) Mod 6);
            If (Abs(x - ex) < 0.005) And (Abs(y - ey) < 0.005) Then Begin Seen.Add(O.Name); L.Add(O); End
            Else Msg := Msg + ' pad ' + O.Name + ' at (' + FloatToStr(x) + ', ' + FloatToStr(y) + ')';
        End;
        O := GI.NextPCBObject;
    End;
    Cm.GroupIterator_Destroy(GI);
    If (cnt <> 12) Or (L.Count <> 12) Or (Msg <> '') Then
    Begin ShowMessage('Refusing (nothing changed): J1 pads ' + IntToStr(cnt) + ', valid ' + IntToStr(L.Count) + ';' + Msg); Exit; End;

    PCBServer.PreProcess;
    For k := 0 To L.Count - 1 Do
    Begin
        O := L.Items[k];
        y := CoordToMMs(O.Y - Brd.YOrigin);
        O.BeginModify;
        O.MoveByXY(0, MMsToCoord(2 * 12.70 - 2 * y));
        O.EndModify;
    End;
    PCBServer.PostProcess;
    Brd.ViewManager_FullUpdate;
    Msg := '';
    For k := 0 To L.Count - 1 Do
    Begin
        O := L.Items[k];
        Msg := Msg + ' ' + O.Name + '@' + FloatToStr(CoordToMMs(O.X - Brd.XOrigin)) + '/' + FloatToStr(CoordToMMs(O.Y - Brd.YOrigin));
    End;
    ShowMessage('J1 mirrored (pin 1 now at the top of the inner column):' + Msg);
End;
