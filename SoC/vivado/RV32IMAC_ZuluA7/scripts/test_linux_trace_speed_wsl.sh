#!/bin/bash
set -euo pipefail

root=$(CDPATH= cd -- "$(dirname -- "$0")/.." && pwd)
source_work="${FULL_SPEED_SOURCE:-$HOME/build/zulu-a7-rv32imac-full-speed}"
kernel="$source_work/linux"
patch_file="$root/reference/RV32IMAC/zulu_a7/patches/linux-6.18.7-zulu-trace-speed.patch"
tmp=$(mktemp -d)
cleanup() {
    rm -f -- "$tmp/baseline.inc" "$tmp/patched.inc" "$tmp/test" \
        "$tmp/kernel/trace/trace_events.c"
    rmdir "$tmp/kernel/trace" "$tmp/kernel" "$tmp"
}
trap cleanup EXIT

mkdir -p "$tmp/kernel/trace"
cp "$kernel/kernel/trace/trace_events.c" "$tmp/kernel/trace/trace_events.c"
patch -d "$tmp" -p1 < "$patch_file"
for version in baseline patched; do
    source="$kernel/kernel/trace/trace_events.c"
    if [[ $version == patched ]]; then
        source="$tmp/kernel/trace/trace_events.c"
    fi
    awk '/^static char \*eval_replace\(/ { found=1 }
         /^static void add_str_to_module\(/ { exit }
         found { print }' "$source" > "$tmp/$version.inc"
    grep -q '^static void update_event_printk' "$tmp/$version.inc"
done
cc -std=gnu11 -O2 -Wall -Wextra -Wno-format -I "$tmp" \
    "$root/sim/trace_eval_prefilter_test.c" -o "$tmp/test"
symbol() {
    awk -v name="$1" '$3 == name { print $1; found++ }
        END { if (found != 1) exit 1 }' "$kernel/System.map"
}
events_end=$(symbol __stop_ftrace_events)
if [[ $events_end != "$(symbol __start_ftrace_eval_maps)" ]]; then
    echo "Unexpected event/evaluation-map table layout" >&2
    exit 1
fi
"$tmp/test" "$kernel/vmlinux" "$(symbol __start_ftrace_events)" \
    "$events_end" "$(symbol __stop_ftrace_eval_maps)"
