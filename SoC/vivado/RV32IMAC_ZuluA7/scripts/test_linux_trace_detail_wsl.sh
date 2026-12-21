#!/bin/bash
set -euo pipefail

root=$(CDPATH= cd -- "$(dirname -- "$0")/.." && pwd)
source="${TRACE_SPEED_WORK:-$HOME/build/zulu-a7-rv32imac-trace-speed}/linux"
patch_file="$root/reference/RV32IMAC/zulu_a7/patches/linux-6.18.7-zulu-trace-detail.patch"
work=$(mktemp -d)
trap 'rm -rf -- "$work"' EXIT

mkdir -p "$work/kernel/trace"
cp "$source/kernel/trace/"{trace.c,trace.h,trace_events.c} "$work/kernel/trace/"
patch -s -d "$work" -p1 < "$patch_file"
extract() {
    awk '/^void trace_event_update_all\(/ { copying=1 }
         copying { print }
         copying && /^}/ { exit }' "$1"
}
extract "$source/kernel/trace/trace_events.c" |
    sed 's/^void trace_event_update_all(/static void trace_event_update_reference(/' \
    > "$work/trace_detail_reference.inc"
extract "$work/kernel/trace/trace_events.c" > "$work/trace_detail_instrumented.inc"
cc -std=c11 -Wall -Wextra -Werror -I "$work" \
    "$root/sim/trace_detail_test.c" -o "$work/trace_detail_test"
"$work/trace_detail_test"
