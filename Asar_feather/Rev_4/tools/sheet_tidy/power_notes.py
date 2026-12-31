"""Asar Feather Rev 3, 2026-12-19: capacitor notes on asar_a7_6 (FPGA Power) say what is fitted.

The sheet, its capacitors and its notes are those of Fab B Rev 6, so the texts, guards and checks are in
Zulu_A7_Fab_B/Rev_6/tools/route/sheet_tidy/power_notes.py; this file only points them at this board.

Run with the sheet closed or unmodified in Altium, from Rev_3:
    python -B tools/sheet_tidy/power_notes.py            (dry run: checks, writes nothing)
    python -B tools/sheet_tidy/power_notes.py --apply    (backups/asar_a7_6.SchDoc.pre-notes)
"""
import importlib.util
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
SHARED = os.path.normpath(os.path.join(ROOT, '..', '..', 'Zulu_A7_Fab_B', 'Rev_1_5', 'tools', 'route', 'sheet_tidy'))
sys.path.insert(0, SHARED)
spec = importlib.util.spec_from_file_location('fabb_power_notes', os.path.join(SHARED, 'power_notes.py'))
notes = importlib.util.module_from_spec(spec)
spec.loader.exec_module(notes)

notes.PROJECT = os.path.join(ROOT, 'Asar_feather.PrjPcb')
notes.BACKUPS = os.path.join(ROOT, 'backups')
notes.SHEET = 'asar_a7_6'
notes.SRC_MD5 = {'asar_a7_6': '6213348a525913048e0c74d605db7215'}

if __name__ == '__main__':
    notes.main()
