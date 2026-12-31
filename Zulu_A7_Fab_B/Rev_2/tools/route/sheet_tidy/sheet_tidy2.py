"""Fab B Rev 6, 2026-12-18, second pass: text overlaps on the other five sheets: zulu_a7_0 (Block Diagram), zulu_a7_2
(General IO), zulu_a7_3 (Memory), zulu_a7_5 (FPGA Connections) and zulu_a7_6 (FPGA Power).

Same rules, guards and checks as sheet_tidy.py, which does the work; only the sheets, their input MD5s and the op list
(sheet_tidy2_ops.json, each op with its reason) differ. One rule is wider: a note may also move sideways. Drawing only.

Run with the sheets CLOSED in Altium, from Rev_6:
    python -B tools/route/sheet_tidy/sheet_tidy2.py            (dry run: checks, writes nothing)
    python -B tools/route/sheet_tidy/sheet_tidy2.py --apply    (backups/<sheet>.SchDoc.pre-tidy)
"""
import os

import sheet_tidy

sheet_tidy.OPS = os.path.join(sheet_tidy.HERE, 'sheet_tidy2_ops.json')
sheet_tidy.SRC_MD5 = {'zulu_a7_0': '3e9db23886f15036c722139886349497', 'zulu_a7_2': 'dea008f3c35427c629297ea4d9871fbc',
                      'zulu_a7_3': 'c457c63eff57ad56a36bab5973d43701', 'zulu_a7_5': 'c3fc05b4582bf20fa80ea5fd893eb4c1',
                      'zulu_a7_6': '59736165b89947ee22a9fbadd97fa0f0'}
sheet_tidy.MAY_SET = dict(sheet_tidy.MAY_SET, **{'4': {'Location.X', 'Location.X_Frac', 'Location.Y', 'Location.Y_Frac'}})

if __name__ == '__main__':
    sheet_tidy.main()
