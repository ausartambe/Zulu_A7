"""Asar Feather Rev 3, 2026-12-18: text overlaps on the schematic sheets, and one ground port less at U2.

WHY.  Sheets asar_a7_1 and asar_a7_4 were cleaned on 2026-12-01 (Rev_2/tools/sheet_overlap_fixes.py); the others still had
values and labels printed over wires, parts and each other. Fab B Rev 6 had the same drawing and was tidied on 2026-12-18;
the owner asked for the same here. The owner also asked to remove the GND port lying on its side at U2 pin 51 (FT2232HQ):
the bus it stands on already ends in a GND port on the left.

WHAT.  The guarded ops in sheet_tidy_ops.json, each with its reason. Most are the ops of
Zulu_A7_Fab_B/Rev_6/tools/route/sheet_tidy/sheet_tidy2_ops.json, matched to this board's records by UniqueID, text and
position; the Pmod and I2C ones have no counterpart here. Asar's own: the RESET and R86 ground labels on asar_a7_2, seven
on asar_a7_4 (the GND port and its junction dot, FT-VPLL, FT-VCORE, the values of C41, L4 and C38), U1B on asar_a7_6.
Drawing only: no part, pin, value or net changes.

The work, guards and checks are those of Zulu_A7_Fab_B/Rev_6/tools/route/sheet_tidy/sheet_tidy.py: input MD5s, named
records and fields, netlist of the whole project identical before and after, no loose label or port, no joint without its
dot and no dot without a joint. Wider here: a note may move sideways, and a GND port may be deleted.

Run with the sheets CLOSED in Altium, from Rev_3:
    python -B tools/sheet_tidy/asar_sheet_tidy.py            (dry run: checks, writes nothing)
    python -B tools/sheet_tidy/asar_sheet_tidy.py --apply    (backups/<sheet>.SchDoc.pre-tidy)
"""
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
sys.path.insert(0, os.path.normpath(os.path.join(ROOT, '..', '..', 'Zulu_A7_Fab_B', 'Rev_1_5', 'tools', 'route', 'sheet_tidy')))
import sheet_tidy  # noqa: E402

sheet_tidy.PROJECT = os.path.join(ROOT, 'Asar_feather.PrjPcb')
sheet_tidy.BACKUPS = os.path.join(ROOT, 'backups')
sheet_tidy.OPS = os.path.join(HERE, 'sheet_tidy_ops.json')
sheet_tidy.SRC_MD5 = {'asar_a7_0': '8751cc10b498e14e3a233b50a259fbb5', 'asar_a7_2': '39a76248a6657799c55d3d01fa522994',
                      'asar_a7_3': '9f8e1afd6f14c23cf415be1e6a197ef7', 'asar_a7_4': 'ce892a8ebcfabf9d4a2e2c3a01128ec6',
                      'asar_a7_5': '6ba41efc69ec5f4b94c4ea99069ee8d6', 'asar_a7_6': 'de2702442dcaaafb742f894072081dd8'}
sheet_tidy.MAY_SET = dict(sheet_tidy.MAY_SET, **{'4': {'Location.X', 'Location.X_Frac', 'Location.Y', 'Location.Y_Frac'}})
sheet_tidy.MAY_DELETE = sheet_tidy.MAY_DELETE | {'17'}

if __name__ == '__main__':
    sheet_tidy.main()
