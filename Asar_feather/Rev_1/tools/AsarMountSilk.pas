{ AsarMountSilk.pas -- GENERATED 2026-12-02 by tools/route/mount_fix/emit_scripts.py from tools/route/mount_fix/silk.json;
  do not edit by hand. Level 1 mounting-hole fix, all four corners, step (c) of 3 (after PlaceMount and PlaceMountFix).
  MoveMountSilk moves the free Top Overlay legend: 'X1' (2.250, 17.350) -> (5.000, 14.000), hole B.
  The 8 component-owned primitives in silk.json (cathode dots, U4 outline and pin-1 dot, U10 pin-1 tick) moved
  with their parts in PlaceMount; this script only checks them. Refuses with NOTHING changed unless the Rev_1
  board is focused, every free text is found exactly once at its OLD place (text, size, stroke, rotation) and not
  yet at its NEW place, and every owned primitive is found exactly once at its NEW place and no longer at its OLD
  place (i.e. PlaceMount has run). Designators and comments of the moved parts stay hidden (NameOn/CommentOn False).
  Then Repour All, RebuildConnections (AsarRebuildConn.pas), DRC, save. }

Var
    Brd : IPCB_Board;
    Found : IPCB_Text;
    Report : String;
    NBad : Integer;

Function FreeTexts(Txt : String; X, Y, H, W, Rot : Double) : Integer;
Var
    It : IPCB_BoardIterator;
    T  : IPCB_Text;
Begin
    Result := 0;
    Found := Nil;
    It := Brd.BoardIterator_Create;
    It.AddFilter_ObjectSet(MkSet(eTextObject));
    It.AddFilter_LayerSet(MkSet(eTopOverlay));
    It.AddFilter_Method(eProcessAll);
    T := It.FirstPCBObject;
    While T <> Nil Do
    Begin
        If (Not T.InComponent) And (T.Text = Txt) And (Abs(CoordToMMs(T.XLocation - Brd.XOrigin) - X) < 0.005) And
           (Abs(CoordToMMs(T.YLocation - Brd.YOrigin) - Y) < 0.005) And (Abs(CoordToMMs(T.Size) - H) < 0.005) And
           (Abs(CoordToMMs(T.Width) - W) < 0.005) And (Abs(T.Rotation - Rot) < 0.01) Then
        Begin
            Result := Result + 1;
            Found := T;
        End;
        T := It.NextPCBObject;
    End;
    Brd.BoardIterator_Destroy(It);
End;

Function OwnedArcs(D : String; X, Y, R, W : Double) : Integer;
Var
    C  : IPCB_Component;
    GI : IPCB_GroupIterator;
    O  : IPCB_Primitive;
Begin
    Result := -1;
    C := Brd.GetPcbComponentByRefDes(D);
    If C = Nil Then Exit;
    Result := 0;
    GI := C.GroupIterator_Create;
    GI.AddFilter_ObjectSet(MkSet(eArcObject));
    O := GI.FirstPCBObject;
    While O <> Nil Do
    Begin
        If (O.Layer = eTopOverlay) And (Abs(CoordToMMs(O.XCenter - Brd.XOrigin) - X) < 0.005) And
           (Abs(CoordToMMs(O.YCenter - Brd.YOrigin) - Y) < 0.005) And (Abs(CoordToMMs(O.Radius) - R) < 0.005) And
           (Abs(CoordToMMs(O.LineWidth) - W) < 0.005) Then Result := Result + 1;
        O := GI.NextPCBObject;
    End;
    C.GroupIterator_Destroy(GI);
End;

Function OwnedTracks(D : String; X1, Y1, X2, Y2, W : Double) : Integer;
Var
    C  : IPCB_Component;
    GI : IPCB_GroupIterator;
    O  : IPCB_Primitive;
    ax, ay, bx, by : Double;
Begin
    Result := -1;
    C := Brd.GetPcbComponentByRefDes(D);
    If C = Nil Then Exit;
    Result := 0;
    GI := C.GroupIterator_Create;
    GI.AddFilter_ObjectSet(MkSet(eTrackObject));
    O := GI.FirstPCBObject;
    While O <> Nil Do
    Begin
        If O.Layer = eTopOverlay Then
        Begin
            ax := CoordToMMs(O.X1 - Brd.XOrigin);
            ay := CoordToMMs(O.Y1 - Brd.YOrigin);
            bx := CoordToMMs(O.X2 - Brd.XOrigin);
            by := CoordToMMs(O.Y2 - Brd.YOrigin);
            If (Abs(CoordToMMs(O.Width) - W) < 0.005) And
               (((Abs(ax - X1) < 0.005) And (Abs(ay - Y1) < 0.005) And (Abs(bx - X2) < 0.005) And (Abs(by - Y2) < 0.005)) Or
                ((Abs(ax - X2) < 0.005) And (Abs(ay - Y2) < 0.005) And (Abs(bx - X1) < 0.005) And (Abs(by - Y1) < 0.005))) Then
                Result := Result + 1;
        End;
        O := GI.NextPCBObject;
    End;
    C.GroupIterator_Destroy(GI);
End;

Procedure Want(n, Need : Integer; What : String);
Begin
    If n <> Need Then
    Begin
        NBad := NBad + 1;
        Report := Report + What + ' found ' + IntToStr(n) + ' times (want ' + IntToStr(Need) + '); ';
    End;
End;

Procedure MoveMountSilk;
Var
    Doc : IDocument;
    R : TCoordRect;
    S : String;
Begin
    Doc := GetWorkspace.DM_FocusedDocument;
    If (Doc = Nil) Or (Pos('\Rev_1\Asar_feather.PrjPcb\asar_feather.PcbDoc', Doc.DM_FullPath) = 0) Then
    Begin
        ShowMessage('Refusing: focus Asar_feather\Rev_1\Asar_feather.PrjPcb\asar_feather.PcbDoc first; nothing changed.');
        Exit;
    End;
    Brd := PCBServer.GetCurrentPCBBoard;
    If Brd = Nil Then Begin ShowMessage('Refusing: no PCB is focused; nothing changed.'); Exit; End;
    If Pos('\Rev_1\Asar_feather.PrjPcb\asar_feather.PcbDoc', Brd.FileName) = 0 Then
    Begin
        ShowMessage('Refusing: the current PCB is not Asar_feather\Rev_1\Asar_feather.PrjPcb\asar_feather.PcbDoc; nothing changed.');
        Exit;
    End;
    Report := '';
    NBad := 0;
    { owned silk: moved with its part by PlaceMount (new place exactly once, old place empty) }
    Want(OwnedArcs('LD3', 8.1650, 2.6550, 0.1000, 0.2000), 1, 'LD3 dot at new (8.165,2.655)');
    Want(OwnedArcs('LD3', 7.3050, 2.6550, 0.1000, 0.2000), 0, 'LD3 dot still at old (7.305,2.655)');
    Want(OwnedArcs('LD4', 8.1650, 3.9550, 0.1000, 0.2000), 1, 'LD4 dot at new (8.165,3.955)');
    Want(OwnedArcs('LD4', 7.3050, 3.9550, 0.1000, 0.2000), 0, 'LD4 dot still at old (7.305,3.955)');
    Want(OwnedArcs('LD5', 8.1650, 6.3850, 0.1000, 0.2000), 1, 'LD5 dot at new (8.165,6.385)');
    Want(OwnedArcs('LD5', 7.3050, 6.3850, 0.1000, 0.2000), 0, 'LD5 dot still at old (7.305,6.385)');
    Want(OwnedTracks('U10', 5.2500, 15.4000, 5.0500, 15.4000, 0.1500), 1, 'U10 line at new (5.250,15.400)-(5.050,15.400)');
    Want(OwnedTracks('U10', 4.1500, 17.3500, 4.1500, 17.5500, 0.1500), 0, 'U10 line still at old (4.150,17.350)-(4.150,17.550)');
    Want(OwnedTracks('U4', 39.9500, 17.5500, 39.9500, 18.0500, 0.1500), 1, 'U4 line at new (39.950,17.550)-(39.950,18.050)');
    Want(OwnedTracks('U4', 40.5000, 17.5500, 40.5000, 18.0500, 0.1500), 0, 'U4 line still at old (40.500,17.550)-(40.500,18.050)');
    Want(OwnedTracks('U4', 43.8800, 12.9500, 45.9500, 12.9500, 0.1500), 1, 'U4 line at new (43.880,12.950)-(45.950,12.950)');
    Want(OwnedTracks('U4', 44.4300, 12.9500, 46.5000, 12.9500, 0.1500), 0, 'U4 line still at old (44.430,12.950)-(46.500,12.950)');
    Want(OwnedTracks('U4', 41.5500, 18.2500, 45.9500, 18.2500, 0.1500), 1, 'U4 line at new (41.550,18.250)-(45.950,18.250)');
    Want(OwnedTracks('U4', 42.1000, 18.2500, 46.5000, 18.2500, 0.1500), 0, 'U4 line still at old (42.100,18.250)-(46.500,18.250)');
    Want(OwnedArcs('U4', 40.4250, 18.2750, 0.1000, 0.2000), 1, 'U4 dot at new (40.425,18.275)');
    Want(OwnedArcs('U4', 40.9750, 18.2750, 0.1000, 0.2000), 0, 'U4 dot still at old (40.975,18.275)');
    { free texts: old place exactly once, new place empty }
    Want(FreeTexts('X1', 5.0000, 14.0000, 0.8000, 0.1500, 0.0), 0, 'free X1 already at new (5.000,14.000)');
    Want(FreeTexts('X1', 2.2500, 17.3500, 0.8000, 0.1500, 0.0), 1, 'free X1 at old (2.250,17.350)');
    If NBad > 0 Then
    Begin
        ShowMessage('Refusing, nothing changed (' + IntToStr(NBad) + ' problems): ' + Report);
        Exit;
    End;
    S := '';
    FreeTexts('X1', 2.2500, 17.3500, 0.8000, 0.1500, 0.0);
    PCBServer.PreProcess;
    Found.BeginModify;
    Found.XLocation := Brd.XOrigin + MMsToCoord(5.0000);
    Found.YLocation := Brd.YOrigin + MMsToCoord(14.0000);
    Found.EndModify;
    PCBServer.PostProcess;
    Want(FreeTexts('X1', 5.0000, 14.0000, 0.8000, 0.1500, 0.0), 1, 'free X1 at new after the move');
    Want(FreeTexts('X1', 2.2500, 17.3500, 0.8000, 0.1500, 0.0), 0, 'free X1 at old after the move');
    FreeTexts('X1', 5.0000, 14.0000, 0.8000, 0.1500, 0.0);
    If Found <> Nil Then
    Begin
        R := Found.BoundingRectangle;
        S := S + Found.Text + ' box x ' + FormatFloat('0.000', CoordToMMs(R.Left - Brd.XOrigin)) + '..' + FormatFloat('0.000', CoordToMMs(R.Right - Brd.XOrigin)) +
             ' y ' + FormatFloat('0.000', CoordToMMs(R.Bottom - Brd.YOrigin)) + '..' + FormatFloat('0.000', CoordToMMs(R.Top - Brd.YOrigin)) + '; ';
    End;
    Brd.ViewManager_FullUpdate;
    ShowMessage('MoveMountSilk: moved 1 free text(s); 8 owned primitives checked. ' + S + 'Problems after the move: ' + IntToStr(NBad) + ' ' + Report +
        'Undo if that is not 0; else Repour All, RebuildConnections, DRC, save.');
End;
