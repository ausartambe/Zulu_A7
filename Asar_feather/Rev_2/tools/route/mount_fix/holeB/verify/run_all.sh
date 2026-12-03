#!/bin/sh
# Independent verification of the hole B plan (designer files read-only). Usage: sh run_all.sh > verify_out.txt 2>&1
cd "$(dirname "$0")"
for s in v1_apply.py v2_geom.py v2b_h2h.py v3_conn.py v3b_vias.py v4_mask.py v5_altium_bodies.py v6_bodies.py v7_silk.py v8_elec.py; do
  echo "################ $s (designer plan)"; python "$s"
done
echo "################ v3_conn.py with the VU stub removal added (plan_with_stub_fix.json)"
VPLAN=plan_with_stub_fix.json python v3_conn.py
echo "################ v4_mask.py with C161 0.05 north (parts_c161_north.json)"
VPLAN=plan_with_stub_fix.json VPARTS=parts_c161_north.json python v4_mask.py
