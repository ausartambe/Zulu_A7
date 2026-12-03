#!/bin/sh
# Independent verification of the hole C Level 1 fix (Rev 2). Read-only on the board and the designer's files;
# writes only in this folder. Plain python except the two optional KiCad re-reads at the end.
cd "$(dirname "$0")"
PY="python -B"
$PY v1_apply.py        > v1_apply.txt 2>&1
$PY crosscheck_decode.py > crosscheck_decode.txt 2>&1
$PY v2_geom.py         > /dev/null 2>&1      # writes v2_geom.txt
$PY v2b_holes.py       > v2b_holes.txt 2>&1
$PY v3_conn.py         > v3_conn.txt 2>&1
$PY v4_pour.py         > v4_pour.txt 2>&1
$PY v5_bodies.py       > v5_bodies.txt 2>&1
$PY v6_mask_silk.py    > v6_mask_silk.txt 2>&1
$PY v7_sweep.py        > v7_sweep.txt 2>&1
$PY v8_tombstone.py    > v8_tombstone.txt 2>&1
$PY selftest.py        > selftest.txt 2>&1
grep -h "PASS\|FAIL" v1_apply.txt v2_geom.txt v3_conn.txt v4_pour.txt v5_bodies.txt v6_mask_silk.txt v7_sweep.txt selftest.txt
# optional: base model / comps against fresh KiCad reads of the saved board (md5 df27fef9 / equal to comps_base.json)
# (cd ../../../.. && ASAR_MODEL=route/mount_fix/holeC/verify/model_fresh.json "C:/Program Files/KiCad/10.0/bin/python.exe" route_model.py)
# (cd ../../../.. && "C:/Program Files/KiCad/10.0/bin/python.exe" comps_from_board.py route/mount_fix/holeC/verify/comps_fresh.json)
