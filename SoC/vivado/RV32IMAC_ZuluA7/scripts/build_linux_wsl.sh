#!/bin/sh
set -eu

root=$(CDPATH= cd -- "$(dirname -- "$0")/.." && pwd)
buildroot="${BUILDROOT_ROOT:-$HOME/buildroot}"
output="${BUILDROOT_OUTPUT:-$HOME/build/zulu-a7-rv32imac-zulu-vivado}"
external="$root/reference/RV32IMAC/zulu_a7/buildroot"
staged="$output/zulu-platform/buildroot"
export PATH=/usr/local/sbin:/usr/local/bin:/usr/sbin:/usr/bin:/sbin:/bin

if [ ! -f "$buildroot/Makefile" ]; then
    echo "Buildroot not found: $buildroot" >&2
    exit 1
fi
if [ ! -e "$output" ]; then
    mkdir -p "$output/zulu-platform"
    cp -R "$external" "$staged"
    cp -R "$root/reference/RV32IMAC/zulu_a7/dts" "$output/zulu-platform/dts"
    printf '%s\n' "$external" > "$output/.zulu-buildroot-external"
elif [ ! -f "$output/.zulu-buildroot-external" ] ||
     [ "$(cat "$output/.zulu-buildroot-external")" != "$external" ]; then
    echo "Output is not owned by this build; refusing to overwrite: $output" >&2
    exit 1
fi
if [ ! -f "$output/.config" ]; then
    make -C "$buildroot" O="$output" BR2_EXTERNAL="$staged" zulu_a7_rv32imac_defconfig
fi
make -C "$buildroot" O="$output" BR2_EXTERNAL="$staged" -j2
echo "Linux payload: $output/images/fw_payload.bin"
