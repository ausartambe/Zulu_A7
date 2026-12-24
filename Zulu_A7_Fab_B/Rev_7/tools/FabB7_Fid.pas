{ FabB7_Fid.pas -- six fiducials on the Rev 7 board, three on Top (FD1 to FD3) and three on Bottom (FD4 to FD6), run once.
  Free pads: round 1.0 mm copper, solder mask opening 2.0 mm, no paste, no net, not in the parts list. The name C7 on Top moves
  1.31 mm west for FD3. Procedure Fiducials. Afterwards: FabB7_FidRule (FidRule), Repour All, FabB7_Conn (ConnRev7), DRC, save. }

Var
    Brd  : IPCB_Board;
    Bad  : String;
    NBad : Integer;
    Hit  : IPCB_Text;
    PadHit : IPCB_Pad;

Function OnRev7(Who : String) : Boolean;
Var
    Doc : IDocument;
Begin
    Result := False; Bad := ''; NBad := 0;
    Doc := GetWorkspace.DM_FocusedDocument;
    If Doc <> Nil Then
        If Pos('\Zulu_A7_Fab_B\Rev_7\Imported zulu_a7.PrjPcb\zulu_a7_fab_b.PcbDoc', Doc.DM_FullPath) > 0 Then Result := True;
    If Result Then Brd := PCBServer.GetCurrentPCBBoard
    Else ShowMessage('Refusing (' + Who + '): focus Zulu_A7_Fab_B\Rev_7\Imported zulu_a7.PrjPcb\zulu_a7_fab_b.PcbDoc first; nothing changed.');
End;

Procedure Fail(S : String);
Begin
    NBad := NBad + 1;
    If NBad <= 25 Then Bad := Bad + S + #13#10;
End;

Function NearMM(A : TCoord; Org : TCoord; V : Double) : Boolean;
Begin
    Result := Abs(CoordToMMs(A - Org) - V) <= 0.003;
End;

{ free overlay texts with this string on the layer; Hit = the last one at X, Y }
Function TextAt(S : String; L : TLayer; X, Y : Double; Rot : Integer) : Integer;
Var
    It : IPCB_BoardIterator;
    T  : IPCB_Text;
Begin
    Result := 0; Hit := Nil;
    It := Brd.BoardIterator_Create;
    It.AddFilter_ObjectSet(MkSet(eTextObject)); It.AddFilter_LayerSet(MkSet(L)); It.AddFilter_Method(eProcessAll);
    T := It.FirstPCBObject;
    While T <> Nil Do
    Begin
        If (T.Text = S) And (Not T.InComponent) Then
            If NearMM(T.XLocation, Brd.XOrigin, X) And NearMM(T.YLocation, Brd.YOrigin, Y) And (Round(T.Rotation) = Rot) Then Begin Result := Result + 1; Hit := T; End;
        T := It.NextPCBObject;
    End;
    Brd.BoardIterator_Destroy(It);
End;

Procedure MoveText(S : String; L : TLayer; X0, Y0 : Double; R0 : Integer; X1, Y1 : Double; R1 : Integer);
Begin
    If TextAt(S, L, X0, Y0, R0) <> 1 Then Begin Fail(S + ' not found at its old place'); Exit; End;
    Hit.BeginModify;
    Hit.Rotation := R1; Hit.MoveToXY(Brd.XOrigin + MMsToCoord(X1), Brd.YOrigin + MMsToCoord(Y1));
    Hit.EndModify; Hit.GraphicallyInvalidate;
    If TextAt(S, L, X1, Y1, R1) <> 1 Then Fail(S + ' did not arrive');
End;

{ Free pads whose designator is AName; PadHit = the last one }
Function PadNamed(AName : String) : Integer;
Var
    It : IPCB_BoardIterator;
    P  : IPCB_Pad;
Begin
    Result := 0; PadHit := Nil;
    It := Brd.BoardIterator_Create;
    It.AddFilter_ObjectSet(MkSet(ePadObject)); It.AddFilter_LayerSet(AllLayers); It.AddFilter_Method(eProcessAll);
    P := It.FirstPCBObject;
    While P <> Nil Do
    Begin
        If Not P.InComponent Then If P.Name = AName Then Begin Result := Result + 1; PadHit := P; End;
        P := It.NextPCBObject;
    End;
    Brd.BoardIterator_Destroy(It);
End;

{ round 1.0 mm copper dot, no hole, no net; mask opening 2.0 mm; no paste }
Procedure Fid(AName : String; L : TLayer; X, Y : Double);
Var
    P : IPCB_Pad;
    C : TPadCache;
Begin
    P := PCBServer.PCBObjectFactory(ePadObject, eNoDimension, eCreate_Default);
    P.Name := AName;
    P.X := Brd.XOrigin + MMsToCoord(X); P.Y := Brd.YOrigin + MMsToCoord(Y);
    P.HoleSize := 0; P.Layer := L;
    P.TopShape := eRounded; P.MidShape := eRounded; P.BotShape := eRounded;
    P.TopXSize := MMsToCoord(1.0); P.TopYSize := MMsToCoord(1.0);
    P.MidXSize := MMsToCoord(1.0); P.MidYSize := MMsToCoord(1.0);
    P.BotXSize := MMsToCoord(1.0); P.BotYSize := MMsToCoord(1.0);
    C := P.GetState_Cache;
    C.SolderMaskExpansionValid := eCacheManual; C.SolderMaskExpansion := MMsToCoord(0.5);
    C.PasteMaskExpansionValid := eCacheManual; C.PasteMaskExpansion := -MMsToCoord(1.0);
    P.SetState_Cache := C;
    Brd.AddPCBObject(P);
    If PadNamed(AName) <> 1 Then Begin Fail(AName + ' was not made'); Exit; End;
    P := PadHit; C := P.GetState_Cache;
    If (Not NearMM(P.X, Brd.XOrigin, X)) Or (Not NearMM(P.Y, Brd.YOrigin, Y)) Then Fail(AName + ' is not at its place');
    If P.Layer <> L Then Fail(AName + ' is on another layer');
    If Abs(CoordToMMs(P.TopXSize) - 1.0) > 0.002 Then Fail(AName + ' size reads ' + FloatToStr(CoordToMMs(P.TopXSize)));
    If Abs(CoordToMMs(C.SolderMaskExpansion) - 0.5) > 0.002 Then Fail(AName + ' mask reads ' + FloatToStr(CoordToMMs(C.SolderMaskExpansion)));
    If CoordToMMs(C.PasteMaskExpansion) > -0.5 Then Fail(AName + ' paste reads ' + FloatToStr(CoordToMMs(C.PasteMaskExpansion)));
End;

Procedure Fiducials;
Var
    i : Integer;
Begin
    If Not OnRev7('Fiducials') Then Exit;
    For i := 1 To 6 Do If PadNamed('FD' + IntToStr(i)) <> 0 Then Fail('FD' + IntToStr(i) + ' is there already');
    If TextAt('C7', eTopOverlay, 36.2902, 22.1890, 0) <> 1 Then Fail('C7 is not at its old place');
    If NBad > 0 Then Begin ShowMessage('Refusing (Fiducials), nothing changed:' + #13#10 + Bad); Exit; End;
    Fid('FD1', eTopLayer, 17.2000, 7.6500);
    Fid('FD2', eTopLayer, 62.1000, 1.5000);
    Fid('FD3', eTopLayer, 37.5500, 22.3000);
    Fid('FD4', eBottomLayer, 2.0500, 3.2000);
    Fid('FD5', eBottomLayer, 62.1500, 1.5000);
    Fid('FD6', eBottomLayer, 66.4000, 23.0000);
    MoveText('C7', eTopOverlay, 36.2902, 22.1890, 0, 34.9850, 22.1890, 0);
    If NBad > 0 Then Begin ShowMessage('DO NOT SAVE (Fiducials):' + #13#10 + Bad); Exit; End;
    Brd.ViewManager_FullUpdate;
    ShowMessage('Fiducials OK: 6 pads made, C7 moved.' + #13#10 + 'Next: FabB7_FidRule (FidRule).');
End;
