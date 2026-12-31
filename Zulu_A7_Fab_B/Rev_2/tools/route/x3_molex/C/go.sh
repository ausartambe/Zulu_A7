#!/bin/sh
# go.sh CONFIG TAG [ROUNDS] [SECONDS]: route, clean, build the plan in the scratch folder and judge it
SP=${C_SCRATCH:?set it to a scratch folder}
cd "$(dirname "$0")/.."
python -B C/route.py $1 $SP/$2.json ${3:-60} ${4:-400} > $SP/$2.log || exit 1
grep "^round\|no path\|blocked" $SP/$2.log | tail -${TAILN:-3} | cut -c1-250
python -B C/clean.py $1 $SP/$2.json $SP/$2c.json
C_MODULE=trial_signals C_CONFIG=$1 C_SIGNALS=$SP/$2c.json python -B C/make_plan.py $SP/$2
python -B harness.py $SP/$2 --quick > $SP/$2.h
