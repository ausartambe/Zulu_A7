#!/bin/bash
set -euo pipefail

root=$(CDPATH= cd -- "$(dirname -- "$0")/.." && pwd)
kernel="${TRACE_FORMAT_SOURCE:-$HOME/build/zulu-a7-rv32imac-trace-format}/linux"
cross="${BUILDROOT_OUTPUT:-$HOME/build/zulu-a7-rv32imac-zulu-vivado}/host/bin/riscv32-buildroot-linux-musl-"
work="${ICACHE_FIXTURE_WORK:-$HOME/build/zulu-a7-rv32imac-icache-fixture}"

for required in "$kernel/kernel/trace/trace_events.c" "$kernel/System.map" \
    "$kernel/vmlinux" "${cross}gcc" "${cross}objcopy"; do
    if [[ ! -f "$required" ]]; then
        echo "Missing required fixture input: $required" >&2
        exit 1
    fi
done
if [[ -e "$work" ]]; then
    echo "Refusing to overwrite existing output: $work" >&2
    exit 1
fi
mkdir "$work"
source="$kernel/kernel/trace/trace_events.c"
awk '/^static char \*eval_replace\(/ { copying=1 }
     /^#define TRACE_FORMAT_FILTER_WORDS / { copying=0 }
     /^static void update_event_printk\(/ { copying=1 }
     /^static void add_str_to_module\(/ { exit }
     copying { print }' "$source" > "$work/baseline.inc"
cp "$work/baseline.inc" "$work/patched.inc"
awk '/^static char \*eval_replace\(/ { copying=1 }
     /^static void add_str_to_module\(/ { exit }
     copying { print }' "$source" > "$work/cache_kernel_helpers.inc"
awk '/^#define TRACE_FORMAT_FILTER_WORDS / { copying=1 }
     /^static void update_event_printk\(/ { exit }
     copying { print }' "$source" > "$work/trace_format_filter.inc"
grep -q '^static bool trace_format_filter_may_match' "$work/trace_format_filter.inc"

cc -std=gnu11 -O2 -Wall -Wextra -Wno-format -I "$work" \
    "$root/sim/zulu_icache_trace_fixture_gen.c" -o "$work/generator"
symbol() {
    awk -v name="$1" '$3 == name { print $1; found++ }
        END { if (found != 1) exit 1 }' "$kernel/System.map"
}
events_end=$(symbol __stop_ftrace_events)
if [[ $events_end != "$(symbol __start_ftrace_eval_maps)" ]]; then
    echo "Unexpected event/evaluation-map table layout" >&2
    exit 1
fi
for event in 625 615 707; do
    "$work/generator" "$kernel/vmlinux" "$(symbol __start_ftrace_events)" \
        "$events_end" "$(symbol __stop_ftrace_eval_maps)" "$event" \
        > "$work/cache_fixture_data.inc"
    "${cross}gcc" -march=rv32imac_zicsr -mabi=ilp32 -msmall-data-limit=0 \
        -std=gnu11 -O2 -ffreestanding -fno-builtin -fno-stack-protector \
        -nostdlib -static -Wl,--build-id=none \
        -Wl,-T,"$root/sim/zulu_icache_trace_fixture.ld" -I "$work" \
        "$root/sim/zulu_icache_trace_fixture_start.S" \
        "$root/sim/zulu_icache_trace_fixture.c" -o "$work/fixture-$event.elf"
    "${cross}objcopy" -O binary "$work/fixture-$event.elf" "$work/fixture-$event.bin"
done
echo "Fixtures written to $work"
