#!/bin/bash
set -euo pipefail

root=$(CDPATH= cd -- "$(dirname -- "$0")/.." && pwd)
source="${TRACE_FORMAT_SOURCE:-$HOME/build/zulu-a7-rv32imac-trace-format}/linux"
patch_file="$root/reference/RV32IMAC/zulu_a7/patches/linux-6.18.7-zulu-trace-all-windows.patch"
work=$(mktemp -d)
trap 'rm -rf -- "$work"' EXIT
flags=(-O2)
if [[ ${TRACE_ALL_SANITIZE:-0} == 1 ]]; then
    flags=(-O1 -g -fsanitize=address,undefined -fno-omit-frame-pointer)
fi

mkdir -p "$work/kernel/trace"
cp "$source/kernel/trace/trace_events.c" "$work/kernel/trace/"
patch -s -d "$work" -p1 < "$patch_file"

for version in baseline patched; do
    file="$source/kernel/trace/trace_events.c"
    if [[ $version == patched ]]; then
        file="$work/kernel/trace/trace_events.c"
    fi
    awk '/^static char \*eval_replace\(/ { copying=1 }
         /^#define TRACE_FORMAT_FILTER_WORDS / { copying=0 }
         /^static void update_event_printk\(/ { copying=1 }
         /^static void add_str_to_module\(/ { exit }
         copying { print }' "$file" > "$work/$version.inc"
    grep -q '^static void update_event_printk' "$work/$version.inc"
done
awk '/^#define TRACE_FORMAT_FILTER_WORDS / { copying=1 }
     /^static void update_event_printk\(/ { exit }
     copying { print }' "$work/kernel/trace/trace_events.c" \
    > "$work/trace_format_filter.inc"
grep -q '^static bool trace_format_filter_may_match' "$work/trace_format_filter.inc"

extract_update() {
    awk '/^void trace_event_update_all\(/ { copying=1 }
         copying { print }
         copying && /^}/ { exit }' "$1"
}
extract_update "$source/kernel/trace/trace_events.c" |
    sed 's/^void trace_event_update_all(/static void trace_event_update_reference(/' \
    > "$work/trace_format_reference.inc"
extract_update "$work/kernel/trace/trace_events.c" > "$work/trace_format_candidate.inc"
cc -std=c11 "${flags[@]}" -Wall -Wextra -Werror -DTEST_TRACE_ALL_WINDOWS -I "$work" \
    "$root/sim/trace_format_update_test.c" -o "$work/update_test"
"$work/update_test"

cc -std=gnu11 "${flags[@]}" -Wall -Wextra -Werror -Wno-format \
    -DTEST_TRACE_FORMAT_FILTER -I "$work" \
    "$root/sim/trace_eval_prefilter_test.c" -o "$work/format_test"
symbol() {
    awk -v name="$1" '$3 == name { print $1; found++ }
        END { if (found != 1) exit 1 }' "$source/System.map"
}
events_end=$(symbol __stop_ftrace_events)
if [[ $events_end != "$(symbol __start_ftrace_eval_maps)" ]]; then
    echo "Unexpected event/evaluation-map table layout" >&2
    exit 1
fi
"$work/format_test" "$source/vmlinux" "$(symbol __start_ftrace_events)" \
    "$events_end" "$(symbol __stop_ftrace_eval_maps)"
