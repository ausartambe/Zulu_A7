#!/bin/bash
set -euo pipefail

root=$(CDPATH= cd -- "$(dirname -- "$0")/.." && pwd)
work="${CACHE_PROFILE_WORK:-$HOME/build/zulu-a7-rv32imac-cache-profile}"
image="${CACHE_PROFILE_IMAGE:-$root/build/linux_diagnostics_trace_speed/fw_payload.bin}"

if [[ ! -f "$image" ]]; then
    echo "Missing Linux payload: $image" >&2
    exit 1
fi
if [[ -e "$work" ]]; then
    echo "Refusing to overwrite existing output: $work" >&2
    exit 1
fi
mkdir "$work"
cd "$root"
"${VERILATOR:-verilator}" --binary --timing -Wno-fatal -j 2 \
    --top-module zulu_cache_profile_tb --Mdir "$work" -o cache_sim \
    rtl/rv32imac_pkg.sv rtl/rv32c_decoder.sv rtl/rv32_muldiv.sv \
    rtl/sv32_mmu.sv rtl/rv32imac_core.sv rtl/rv32imac_wb.sv \
    rtl/zulu_spi.sv rtl/zulu_uart_tx.sv rtl/zulu_uart_16550.sv \
    rtl/zulu_clint.sv rtl/zulu_plic.sv rtl/zulu_sdram_controller.sv \
    rtl/zulu_soc.sv sim/zulu_cache_reuse_counter.sv sim/zulu_cache_profile_tb.sv
sha256sum "$image"
"$work/cache_sim" "+sbi_fw=$image"
