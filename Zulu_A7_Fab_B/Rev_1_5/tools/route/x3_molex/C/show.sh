#!/bin/sh
# show.sh TAG...: the figures of the trials side by side
SP=${C_SCRATCH:?set it to a scratch folder}
for q in "$@"; do echo "== $q"; grep "^round.*conf" $SP/$q.log | tail -n 1 | cut -c1-200; grep "^HARN" $SP/$q.h; grep "^WARN\|^FAIL" $SP/$q.h|cut -c1-150; grep "X3-[0-9].*net copper" $SP/$q.h | cut -c1-240; grep -A1 "PASS counts" $SP/$q.h; grep -A16 "WARN margins\|WARN octi" $SP/$q.h | grep warn | cut -c1-200; sed -n '/^SD-DAT1/,$p' $SP/$q.log | grep vias; done
