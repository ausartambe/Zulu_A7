#!/bin/bash
set -euo pipefail

root=$(CDPATH= cd -- "$(dirname -- "$0")/.." && pwd)
base="${BUILDROOT_OUTPUT:-$HOME/build/zulu-a7-rv32imac-zulu-vivado}"
source_work="${FULL_SPEED_SOURCE:-$HOME/build/zulu-a7-rv32imac-full-speed}"
work="${TRACE_SPEED_WORK:-$HOME/build/zulu-a7-rv32imac-trace-speed}"
destination="${TRACE_SPEED_OUTPUT:-$root/build/linux_diagnostics_trace_speed}"
cross="$base/host/bin/riscv32-buildroot-linux-musl-"
dts="$root/reference/RV32IMAC/zulu_a7/dts/zulu_a7_rv32imac.dts"
patches="$root/reference/RV32IMAC/zulu_a7/patches"

export PATH="$base/host/bin:/usr/local/sbin:/usr/local/bin:/usr/sbin:/usr/bin:/sbin:/bin"
export BR_BINARIES_DIR="$source_work/images"

for required in "$source_work/linux/.config" "$source_work/linux/Module.symvers" \
    "$source_work/linux/vmlinux" "$source_work/linux/System.map" \
    "$source_work/linux/usr/initramfs_data.o" \
    "$source_work/linux/usr/initramfs_inc_data" \
    "$source_work/opensbi/Makefile" "$source_work/images/rootfs.cpio" \
    "${cross}gcc" "$base/host/bin/dtc" "$dts" \
    "$patches/linux-6.18.7-zulu-boot-profile.patch" \
    "$patches/linux-6.18.7-zulu-trace-speed.patch"; do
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
if [[ $(grep -Fc 'initramfs_options=size=20M' "$dts") != 1 ]] ||
   grep -Eq 'initcall_debug|loglevel=' "$dts"; then
    echo "Unexpected device-tree boot arguments; refusing to build" >&2
    exit 1
fi

bash "$root/scripts/test_linux_trace_speed_wsl.sh"
mkdir "$work"
cp -a --reflink=auto "$source_work/linux" "$work/linux"
cp -a --reflink=auto "$source_work/opensbi" "$work/opensbi"
patch -d "$work/linux" -p1 < "$patches/linux-6.18.7-zulu-boot-profile.patch"
patch -d "$work/linux" -p1 < "$patches/linux-6.18.7-zulu-trace-speed.patch"
sed 's/initramfs_options=size=20M/initramfs_options=size=20M initcall_debug=1 loglevel=8/' \
    "$dts" > "$work/zulu_a7_trace_speed.dts"
"$base/host/bin/dtc" -I dts -O dtb -o "$work/zulu_a7_trace_speed.dtb" \
    "$work/zulu_a7_trace_speed.dts"

kernel="$work/linux"
make -C "$kernel" -j2 ARCH=riscv CROSS_COMPILE="$cross" Image
if ! cmp -s "$source_work/linux/.config" "$kernel/.config" ||
   ! cmp -s "$source_work/linux/Module.symvers" "$kernel/Module.symvers" ||
   ! cmp -s "$source_work/linux/usr/initramfs_data.o" "$kernel/usr/initramfs_data.o" ||
   ! cmp -s "$source_work/linux/usr/initramfs_inc_data" "$kernel/usr/initramfs_inc_data"; then
    echo "Kernel configuration, module symbols or initramfs changed" >&2
    exit 1
fi
if ! /usr/sbin/depmod -n -a -e -F "$kernel/System.map" -b "$source_work/rootfs" \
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
    FW_PAYLOAD_FDT_ADDR=0x83e00000 FW_FDT_PATH="$work/zulu_a7_trace_speed.dtb" \
    FW_PAYLOAD_PATH="$kernel/arch/riscv/boot/Image"

image="$work/opensbi-output/platform/generic/firmware/fw_payload.bin"
size=$(wc -c < "$image")
if (( size > 65011712 )); then
    echo "Payload exceeds the loader's 62 MiB limit: $size bytes" >&2
    exit 1
fi
cmp -n "$(wc -c < "$kernel/arch/riscv/boot/Image")" \
    -i 4194304:0 "$image" "$kernel/arch/riscv/boot/Image"
mkdir "$destination"
cp "$image" "$destination/fw_payload.bin"
cp "$work/zulu_a7_trace_speed.dtb" "$destination/zulu_a7_trace_speed.dtb"
(cd "$destination" && sha256sum fw_payload.bin > SHA256SUMS)
echo "Experimental trace-speed payload: $destination/fw_payload.bin ($size bytes)"
