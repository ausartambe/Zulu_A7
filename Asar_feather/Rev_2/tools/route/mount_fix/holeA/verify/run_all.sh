#!/bin/sh
# Verifier's checks for the hole A plan (read-only on the board). Order matters: dumps first, check4 before check3.
cd "$(dirname "$0")"
export PYTHONDONTWRITEBYTECODE=1
B=../../../../../Asar_feather.PrjPcb/asar_feather.PcbDoc
md5sum $B
"C:/Program Files/KiCad/10.0/bin/python.exe" kc_dump.py $B kc_base.json 2>/dev/null
"C:/Program Files/KiCad/10.0/bin/python.exe" ../../../../comps_from_board.py comps_mine.json 2>/dev/null
python raw_dump.py $B kc_base.json raw_base.json
python rules_dump.py $B > rules_rev2.txt
python cmp_model.py
python check1_apply.py > check1.txt
python check2_geom.py > check2.txt
python check4_pour.py > check4.txt        # ~10 min
python check4b_analyse.py > check4b.txt
python check3_conn.py > check3.txt
python check5_bodies.py > check5.txt
python check6_silk.py > check6.txt
python check7_assembly.py > check7.txt
python vu_branch.py
tail -n 1 check1.txt check2.txt check3.txt check5.txt check6.txt
