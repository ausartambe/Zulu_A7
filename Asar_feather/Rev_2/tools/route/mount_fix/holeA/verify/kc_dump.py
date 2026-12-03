"""Verifier's own board dump (read-only): KiCad's Altium importer -> exact pad polygons, tracks, arcs, vias, zones
(outline + filled polygons), footprint/board graphics and texts, board outline.  Board-relative mm, y up, the same
frame as tools/route_model.py (board-edge box centre -> (25.4, 11.43)).

    "C:/Program Files/KiCad/10.0/bin/python.exe" kc_dump.py <board.PcbDoc> <out.json>
"""
import json
import sys

import pcbnew
import wx

P, OUT = sys.argv[1], sys.argv[2]
app = wx.App(False)  # noqa: F841
wx.Log.SetActiveTarget(wx.LogStderr())
b = pcbnew.PCB_IO_MGR.FindPlugin(pcbnew.PCB_IO_MGR.ALTIUM_DESIGNER).LoadBoard(P, None)
mm = pcbnew.ToMM
c = b.GetBoardEdgesBoundingBox().GetCenter()
cx, cy = mm(c.x), -mm(c.y)


def rel(x, y):
    return [round(mm(x) - cx + 25.4, 5), round(-mm(y) - cy + 11.43, 5)]


def polys(ps):
    out = []
    for i in range(ps.OutlineCount()):
        o = ps.Outline(i)
        ring = [rel(o.CPoint(j).x, o.CPoint(j).y) for j in range(o.PointCount())]
        holes = []
        for h in range(ps.HoleCount(i)):
            hh = ps.Hole(i, h)
            holes.append([rel(hh.CPoint(j).x, hh.CPoint(j).y) for j in range(hh.PointCount())])
        out.append({'outline': ring, 'holes': holes})
    return out


CU = [l for l in b.GetEnabledLayers().CuStack()]
LN = {l: b.GetLayerName(l) for l in b.GetEnabledLayers().Seq()}
ERR = pcbnew.FromMM(0.0005)


def shape_poly(item, layer):
    ps = pcbnew.SHAPE_POLY_SET()
    item.TransformShapeToPolygon(ps, layer, 0, ERR, pcbnew.ERROR_INSIDE)
    return polys(ps)


def shape_rec(s):
    d = {'layer': LN.get(s.GetLayer(), str(s.GetLayer())), 'w': round(mm(s.GetWidth()), 5),
         'kind': s.GetShapeStr() if hasattr(s, 'GetShapeStr') else str(s.GetShape())}
    st = s.GetShape()
    if st == pcbnew.SHAPE_T_SEGMENT:
        d.update(a=rel(s.GetStart().x, s.GetStart().y), b=rel(s.GetEnd().x, s.GetEnd().y), t='seg')
    elif st == pcbnew.SHAPE_T_ARC:
        d.update(c=rel(s.GetCenter().x, s.GetCenter().y), r=round(mm(s.GetRadius()), 5),
                 a=rel(s.GetStart().x, s.GetStart().y), b=rel(s.GetEnd().x, s.GetEnd().y),
                 m=rel(s.GetArcMid().x, s.GetArcMid().y), t='arc')
    elif st == pcbnew.SHAPE_T_CIRCLE:
        d.update(c=rel(s.GetCenter().x, s.GetCenter().y), r=round(mm(s.GetRadius()), 5), t='circle',
                 filled=bool(s.IsSolidFill()) if hasattr(s, 'IsSolidFill') else None)
    elif st == pcbnew.SHAPE_T_RECTANGLE if hasattr(pcbnew, 'SHAPE_T_RECTANGLE') else st == pcbnew.SHAPE_T_RECT:
        d.update(a=rel(s.GetStart().x, s.GetStart().y), b=rel(s.GetEnd().x, s.GetEnd().y), t='rect')
    else:
        d['t'] = 'poly'
    # the item's own filled outline (width included), for distance work
    try:
        ps = pcbnew.SHAPE_POLY_SET()
        s.TransformShapeToPolygon(ps, s.GetLayer(), 0, ERR, pcbnew.ERROR_INSIDE)
        d['poly'] = polys(ps)
    except Exception as e:  # noqa: BLE001
        d['poly_err'] = str(e)
    return d


def text_rec(t, owner=None):
    bb = t.GetBoundingBox()
    x0, y1 = rel(bb.GetLeft(), bb.GetTop())
    x1, y0 = rel(bb.GetRight(), bb.GetBottom())
    d = {'owner': owner, 'text': t.GetShownText(False) if hasattr(t, 'GetShownText') else t.GetText(),
         'layer': LN.get(t.GetLayer(), str(t.GetLayer())), 'pos': rel(t.GetPosition().x, t.GetPosition().y),
         'h': round(mm(t.GetTextHeight()), 5), 'w': round(mm(t.GetTextWidth()), 5),
         'thick': round(mm(t.GetTextThickness()), 5), 'rot': t.GetTextAngleDegrees(),
         'visible': bool(t.IsVisible()), 'bbox': [x0, y0, x1, y1]}
    try:
        ps = pcbnew.SHAPE_POLY_SET()
        t.TransformShapeToPolygon(ps, t.GetLayer(), 0, ERR, pcbnew.ERROR_INSIDE)
        d['poly'] = polys(ps)
    except Exception as e:  # noqa: BLE001
        d['poly_err'] = str(e)
    return d


out = {'frame': [cx, cy], 'layers': [LN[l] for l in CU], 'fps': [], 'pads': [], 'tracks': [], 'vias': [],
       'zones': [], 'drawings': [], 'texts': []}
for fp in b.GetFootprints():
    ref = fp.GetReference()
    pos = rel(fp.GetPosition().x, fp.GetPosition().y)
    out['fps'].append({'ref': ref, 'pos': pos, 'rot': fp.GetOrientationDegrees(),
                       'side': 'Top' if fp.GetLayer() == pcbnew.F_Cu else 'Bottom',
                       'fpid': str(fp.GetFPID().GetLibItemName()), 'value': fp.GetValue(),
                       'ref_visible': bool(fp.Reference().IsVisible()), 'val_visible': bool(fp.Value().IsVisible()),
                       'attrs': fp.GetAttributes()})
    out['texts'].append(text_rec(fp.Reference(), ref))
    out['texts'].append(text_rec(fp.Value(), ref))
    for g in fp.GraphicalItems():
        if g.GetClass() in ('PCB_TEXT', 'FP_TEXT'):
            out['texts'].append(text_rec(g, ref))
        elif g.GetClass() in ('PCB_SHAPE', 'FP_SHAPE'):
            r = shape_rec(g)
            r['owner'] = ref
            out['drawings'].append(r)
    for p in fp.Pads():
        lay = [LN[l] for l in CU if p.IsOnLayer(l)]
        pr = {'ref': ref, 'pad': p.GetNumber(), 'net': p.GetNetname(), 'pos': rel(p.GetPosition().x, p.GetPosition().y),
              'rot': p.GetOrientationDegrees(), 'attr': int(p.GetAttribute()), 'layers': lay,
              'drill': [round(mm(p.GetDrillSize().x), 5), round(mm(p.GetDrillSize().y), 5)],
              'mask_on': [n for n, l in (('F.Mask', pcbnew.F_Mask), ('B.Mask', pcbnew.B_Mask)) if p.IsOnLayer(l)],
              'poly': {}}
        for l in CU:
            if p.IsOnLayer(l):
                pr['poly'][LN[l]] = shape_poly(p, l)
        try:
            pr['size'] = [round(mm(p.GetSize(pcbnew.F_Cu).x), 5), round(mm(p.GetSize(pcbnew.F_Cu).y), 5)]
            pr['shape'] = int(p.GetShape(pcbnew.F_Cu))
        except Exception:  # noqa: BLE001
            pr['size'] = [round(mm(p.GetSize().x), 5), round(mm(p.GetSize().y), 5)]
            pr['shape'] = int(p.GetShape())
        try:
            pr['mask_exp'] = [round(mm(p.GetSolderMaskExpansion(pcbnew.F_Mask)), 5),
                              round(mm(p.GetSolderMaskExpansion(pcbnew.B_Mask)), 5)]
        except Exception as e:  # noqa: BLE001
            pr['mask_exp_err'] = str(e)
        out['pads'].append(pr)
for t in b.GetTracks():
    cl = t.GetClass()
    if cl == 'PCB_VIA':
        a, z = t.TopLayer(), t.BottomLayer()
        out['vias'].append({'net': t.GetNetname(), 'pos': rel(t.GetPosition().x, t.GetPosition().y),
                            'size': round(mm(t.GetWidth(pcbnew.F_Cu)), 5), 'hole': round(mm(t.GetDrillValue()), 5),
                            'top': LN[a], 'bot': LN[z], 'type': int(t.GetViaType())})
    else:
        r = {'net': t.GetNetname(), 'layer': LN[t.GetLayer()], 'w': round(mm(t.GetWidth()), 5),
             'a': rel(t.GetStart().x, t.GetStart().y), 'b': rel(t.GetEnd().x, t.GetEnd().y), 'cls': cl}
        if cl == 'PCB_ARC':
            r['m'] = rel(t.GetMid().x, t.GetMid().y)
        out['tracks'].append(r)
for z in b.Zones():
    zr = {'name': z.GetZoneName(), 'net': z.GetNetname(), 'layers': [LN[l] for l in z.GetLayerSet().Seq() if l in LN],
          'keepout': bool(z.GetIsRuleArea()), 'outline': polys(z.Outline()), 'filled': {}}
    for l in z.GetLayerSet().Seq():
        if l in LN and z.HasFilledPolysForLayer(l):
            zr['filled'][LN[l]] = polys(z.GetFilledPolysList(l))
    out['zones'].append(zr)
for d in b.GetDrawings():
    if d.GetClass() == 'PCB_SHAPE':
        r = shape_rec(d)
        r['owner'] = None
        out['drawings'].append(r)
    elif d.GetClass() in ('PCB_TEXT',):
        out['texts'].append(text_rec(d, None))
json.dump(out, open(OUT, 'w'))
print('fps %d pads %d tracks %d vias %d zones %d drawings %d texts %d' % tuple(
    len(out[k]) for k in ('fps', 'pads', 'tracks', 'vias', 'zones', 'drawings', 'texts')))
