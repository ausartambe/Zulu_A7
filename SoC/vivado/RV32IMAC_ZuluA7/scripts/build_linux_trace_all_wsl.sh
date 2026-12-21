#!/bin/bash
set -euo pipefail

root=$(CDPATH= cd -- "$(dirname -- "$0")/.." && pwd)
base="${BUILDROOT_OUTPUT:-$HOME/build/zulu-a7-rv32imac-zulu-vivado}"
source_work="${TRACE_FORMAT_SOURCE:-$HOME/build/zulu-a7-rv32imac-trace-format}"
rootfs_work="${FULL_SPEED_SOURCE:-$HOME/build/zulu-a7-rv32imac-full-speed}"
work="${TRACE_ALL_WORK:-$HOME/build/zulu-a7-rv32imac-trace-all}"
destination="${TRACE_ALL_OUTPUT:-$root/build/linux_diagnostics_trace_all}"
source_image="$root/build/linux_diagnostics_trace_format/fw_payload.bin"
dtb="$root/build/linux_diagnostics_trace_format/zulu_a7_trace_format.dtb"
patch_file="$root/reference/RV32IMAC/zulu_a7/patches/linux-6.18.7-zulu-trace-all-windows.patch"
cross="$base/host/bin/riscv32-buildroot-linux-musl-"

export PATH="$base/host/bin:/usr/local/sbin:/usr/local/bin:/usr/sbin:/usr/bin:/sbin:/bin"
export BR_BINARIES_DIR="$rootfs_work/images"

for required in "$source_work/linux/.config" "$source_work/linux/Module.symvers" \
    "$source_work/linux/usr/initramfs_data.o" "$source_work/linux/usr/initramfs_inc_data" \
    "$source_work/linux/arch/riscv/boot/Image" "$source_work/opensbi/Makefile" \
    "$rootfs_work/images/rootfs.cpio" "$source_image" "$dtb" "${cross}gcc" \
    "$patch_file"; do
    if [[ ! -f "$required" ]]; then
        echo "Missing required build input: $required" >&2
        exit 1
    fi
done
for target in "$work" "$destination"; do
    if [[ -e "$target" ]]; then
        echo "Refusing to overwrite existing output: $target" >&2
        exit 1
    fi
done
expected=52e768655fcbebb6adfc0c208685a158cdf7de400ffd2c9e199dcc189a1613b2
if [[ "$(sha256sum "$source_image" | cut -d' ' -f1)" != "$expected" ]]; then
    echo "The trace-format source image does not match the known working image" >&2
    exit 1
fi
cmp -n "$(wc -c < "$source_work/linux/arch/riscv/boot/Image")" \
    -i 4194304:0 "$source_image" "$source_work/linux/arch/riscv/boot/Image"
bash "$root/scripts/test_linux_trace_format_wsl.sh"
bash "$root/scripts/test_linux_trace_all_wsl.sh"
mkdir "$work"
find "$root/build" -type f -name fw_payload.bin -print0 | sort -z |
    xargs -0 sha256sum > "$work/preserved-images.sha256"
cp -a --reflink=auto "$source_work/linux" "$work/linux"
cp -a --reflink=auto "$source_work/opensbi" "$work/opensbi"
patch -d "$work/linux" -p1 < "$patch_file"

kernel="$work/linux"
make -C "$kernel" -j2 ARCH=riscv CROSS_COMPILE="$cross" Image 2>&1 |
    tee "$work/kernel-build.log"
if grep -Eiq 'warning:.*(frame size|stack frame)' "$work/kernel-build.log"; then
    echo "Kernel build reported a stack-frame warning" >&2
    exit 1
fi
if ! cmp -s "$source_work/linux/.config" "$kernel/.config" ||
   ! cmp -s "$source_work/linux/Module.symvers" "$kernel/Module.symvers" ||
   ! cmp -s "$source_work/linux/usr/initramfs_data.o" "$kernel/usr/initramfs_data.o" ||
   ! cmp -s "$source_work/linux/usr/initramfs_inc_data" "$kernel/usr/initramfs_inc_data"; then
    echo "Kernel configuration, module symbols or initramfs changed" >&2
    exit 1
fi
if ! /usr/sbin/depmod -n -a -e -F "$kernel/System.map" -b "$rootfs_work/rootfs" \
    "$(< "$kernel/include/config/kernel.release")" \
    > /dev/null 2> "$work/depmod-validation.log"; then
    cat "$work/depmod-validation.log" >&2
    exit 1
fi
if [[ -s "$work/depmod-validation.log" ]]; then
    cat "$work/depmod-validation.log" >&2
    exit 1
fi
make -C "$work/opensbi" -j2 O="$work/opensbi-output" \
    CROSS_COMPILE="$cross" PLATFORM=generic PLATFORM_RISCV_XLEN=32 \
    PLATFORM_RISCV_ISA=rv32imac_zicsr_zifencei PLATFORM_RISCV_ABI=ilp32 \
    FW_TEXT_START=0x80000000 FW_PAYLOAD_OFFSET=0x00400000 \
    FW_PAYLOAD_FDT_ADDR=0x83e00000 FW_FDT_PATH="$dtb" \
    FW_PAYLOAD_PATH="$kernel/arch/riscv/boot/Image"

firmware="$work/opensbi-output/platform/generic/firmware"
image="$firmware/fw_payload.bin"
size=$(wc -c < "$image")
if (( size > 65011712 )); then
    echo "Payload exceeds the loader's 62 MiB limit: $size bytes" >&2
    exit 1
fi
cmp -n "$(wc -c < "$kernel/arch/riscv/boot/Image")" \
    -i 4194304:0 "$image" "$kernel/arch/riscv/boot/Image"
dtb_address=$("${cross}nm" "$firmware/fw_payload.elf" |
    awk '$3 == "fw_fdt_bin" { print $1; found++ } END { if (found != 1) exit 1 }')
dtb_offset=$((16#$dtb_address - 0x80000000))
cmp -n "$(wc -c < "$dtb")" -i "$dtb_offset:0" "$image" "$dtb"
sha256sum -c "$work/preserved-images.sha256"
mkdir "$destination"
cp "$image" "$destination/fw_payload.bin"
cp "$dtb" "$destination/zulu_a7_trace_all.dtb"
(cd "$destination" && sha256sum fw_payload.bin > SHA256SUMS)
echo "Experimental all-window payload: $destination/fw_payload.bin ($size bytes)"
