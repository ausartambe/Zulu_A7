#!/bin/sh
set -eu

root=$(CDPATH= cd -- "$(dirname -- "$0")/.." && pwd)
base="${BUILDROOT_OUTPUT:-$HOME/build/zulu-a7-rv32imac-zulu-vivado}"
work="${DIAGNOSTIC_WORK:-$HOME/build/zulu-a7-rv32imac-diagnostics}"
destination="${DIAGNOSTIC_OUTPUT:-$root/build/linux_diagnostics}"
patches="$root/reference/RV32IMAC/zulu_a7/patches"
linux="$base/build/linux-6.18.7"
opensbi="$base/build/opensbi-1.9"
cross="$base/host/bin/riscv32-buildroot-linux-musl-"

export PATH="$base/host/bin:/usr/local/sbin:/usr/local/bin:/usr/sbin:/usr/bin:/sbin:/bin"
export BR_BINARIES_DIR="$base/images"

for required in "$base/.zulu-buildroot-external" "$linux/.config" \
    "$opensbi/Makefile" "$base/images/rootfs.cpio" "${cross}gcc" \
    "$base/host/bin/dtc"; do
    if [ ! -f "$required" ]; then
        echo "Missing required Buildroot input: $required" >&2
        exit 1
    fi
done
for target in "$work" "$destination"; do
    if [ -e "$target" ]; then
        echo "Refusing to overwrite existing diagnostic directory: $target" >&2
        exit 1
    fi
done

mkdir "$work"
cp -a --reflink=auto "$linux" "$work/linux"
cp -a --reflink=auto "$opensbi" "$work/opensbi"
patch -d "$work/linux" -p1 < "$patches/linux-6.18.7-zulu-diagnostics.patch"
patch -d "$work/opensbi" -p1 < "$patches/opensbi-1.9-zulu-diagnostics.patch"

make -C "$work/linux" -j2 ARCH=riscv CROSS_COMPILE="$cross" Image
"$base/host/bin/dtc" -I dts -O dtb -o "$work/zulu_a7_rv32imac.dtb" \
    "$root/reference/RV32IMAC/zulu_a7/dts/zulu_a7_rv32imac.dts"
make -C "$work/opensbi" -j2 O="$work/opensbi-output" \
    CROSS_COMPILE="$cross" PLATFORM=generic PLATFORM_RISCV_XLEN=32 \
    PLATFORM_RISCV_ISA=rv32imac_zicsr_zifencei PLATFORM_RISCV_ABI=ilp32 \
    FW_TEXT_START=0x80000000 FW_PAYLOAD_OFFSET=0x00400000 \
    FW_PAYLOAD_FDT_ADDR=0x83e00000 FW_FDT_PATH="$work/zulu_a7_rv32imac.dtb" \
    FW_PAYLOAD_PATH="$work/linux/arch/riscv/boot/Image"

image="$work/opensbi-output/platform/generic/firmware/fw_payload.bin"
kernel="$work/linux/arch/riscv/boot/Image"
size=$(wc -c < "$image")
if [ "$size" -gt 65011712 ]; then
    echo "Diagnostic payload exceeds the loader's 62 MiB limit: $size bytes" >&2
    exit 1
fi
cmp -n "$(wc -c < "$kernel")" -i 4194304:0 "$image" "$kernel"

mkdir "$destination"
cp "$image" "$destination/fw_payload.bin"
cp "$work/zulu_a7_rv32imac.dtb" "$destination/zulu_a7_rv32imac.dtb"
(cd "$destination" && sha256sum fw_payload.bin > SHA256SUMS)
echo "Diagnostic payload: $destination/fw_payload.bin ($size bytes)"
