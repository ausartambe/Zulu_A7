#!/bin/bash
set -euo pipefail

root=$(CDPATH= cd -- "$(dirname -- "$0")/.." && pwd)
base="${BUILDROOT_OUTPUT:-$HOME/build/zulu-a7-rv32imac-zulu-vivado}"
diagnostic="${DIAGNOSTIC_SOURCE:-$HOME/build/zulu-a7-rv32imac-diagnostics-uartfix}"
work="${FULL_SPEED_WORK:-$HOME/build/zulu-a7-rv32imac-full-speed}"
destination="${FULL_SPEED_OUTPUT:-$root/build/linux_diagnostics_full_speed}"
cross="$base/host/bin/riscv32-buildroot-linux-musl-"

export PATH="$base/host/bin:/usr/local/sbin:/usr/local/bin:/usr/sbin:/usr/bin:/sbin:/bin"

if [[ "${1:-}" == "--stage-rootfs" ]]; then
    rootfs="$work/rootfs"
    modules="$rootfs/lib/modules/$release"
    mkdir -p "$rootfs" "$work/images"
    (
        cd "$rootfs"
        cpio --extract --make-directories --preserve-modification-time \
            --no-absolute-filenames --quiet < "$base/images/rootfs.cpio"
    )
    [[ -d "$modules/kernel" && -f "$modules/modules.dep" ]]
    cp "$modules/modules.dep" "$work/modules.dep.original"
    find "$modules/kernel" -type f -name '*.ko' -print0 |
        LC_ALL=C sort -z > "$work/modules.list"
    count=0
    while IFS= read -r -d '' module; do
        xz --check=crc32 --lzma2=dict=1MiB --keep -- "$module"
        xz --decompress --stdout -- "$module.xz" | cmp -- "$module" -
        rm -- "$module"
        count=$((count + 1))
    done < "$work/modules.list"
    (( count > 0 ))
    /usr/sbin/depmod -a -b "$rootfs" "$release"

    canonicalize_deps() {
        sed 's/\.ko\.xz/.ko/g' "$1" | awk '
            {
                for (i = 3; i <= NF; i++) {
                    item = $i
                    j = i - 1
                    while (j >= 2 && $j > item) { $(j+1) = $j; j-- }
                    $(j+1) = item
                }
                print
            }' | LC_ALL=C sort
    }
    canonicalize_deps "$work/modules.dep.original" > "$work/deps.original"
    canonicalize_deps "$modules/modules.dep" > "$work/deps.compressed"
    if ! cmp -s "$work/deps.original" "$work/deps.compressed"; then
        echo "Compressed module dependency graph differs from the original" >&2
        diff -u "$work/deps.original" "$work/deps.compressed" >&2 || true
        exit 1
    fi
    while IFS= read -r -d '' module; do
        name=${module##*/}
        name=${name%.ko}
        /usr/sbin/modprobe --config /dev/null -d "$rootfs" -S "$release" \
            --dry-run "$name"
    done < "$work/modules.list"
    (
        cd "$rootfs"
        find . -print0 | LC_ALL=C sort -z |
            cpio --null --create --format=newc --reproducible --quiet \
                > "$work/images/rootfs.cpio"
    )
    echo "Verified and indexed $count individually compressed modules."
    exit 0
fi

for required in "$base/images/rootfs.cpio" "$base/host/bin/fakeroot" \
    "${cross}gcc" "$base/host/bin/dtc" "$diagnostic/linux/.config" \
    "$diagnostic/linux/Module.symvers" "$diagnostic/linux/include/config/kernel.release" \
    "$diagnostic/opensbi/Makefile"; do
    if [[ ! -f "$required" ]]; then
        echo "Missing required build input: $required" >&2
        exit 1
    fi
done
for tool in cpio xz /usr/sbin/depmod /usr/sbin/modprobe; do
    command -v "$tool" > /dev/null
done
if ! /usr/sbin/depmod -V | grep -q '+XZ'; then
    echo "System depmod must support XZ-compressed modules" >&2
    exit 1
fi
for target in "$work" "$destination"; do
    if [[ -e "$target" ]]; then
        echo "Refusing to overwrite existing output: $target" >&2
        exit 1
    fi
done

release=$(< "$diagnostic/linux/include/config/kernel.release")
export base work release
mkdir "$work"
cp -a --reflink=auto "$diagnostic/linux" "$work/linux"
cp -a --reflink=auto "$diagnostic/opensbi" "$work/opensbi"
"$base/host/bin/fakeroot" /bin/bash "$0" --stage-rootfs

export BR_BINARIES_DIR="$work/images"
kernel="$work/linux"
"$kernel/scripts/config" --file "$kernel/.config" \
    --enable MODULE_COMPRESS --enable MODULE_COMPRESS_XZ \
    --disable MODULE_COMPRESS_ALL --enable MODULE_DECOMPRESS
make -C "$kernel" ARCH=riscv CROSS_COMPILE="$cross" olddefconfig
for option in CONFIG_MODULE_COMPRESS=y CONFIG_MODULE_COMPRESS_XZ=y \
    CONFIG_MODULE_DECOMPRESS=y; do
    grep -Fxq "$option" "$kernel/.config"
done
make -C "$kernel" -j2 ARCH=riscv CROSS_COMPILE="$cross" Image
[[ "$(< "$kernel/include/config/kernel.release")" == "$release" ]]
if ! cmp -s "$diagnostic/linux/Module.symvers" "$kernel/Module.symvers"; then
    echo "Kernel module symbol versions changed; do not reuse the original modules" >&2
    exit 1
fi
if ! /usr/sbin/depmod -n -a -e -F "$kernel/System.map" -b "$work/rootfs" "$release" \
    > /dev/null 2> "$work/depmod-validation.log"; then
    cat "$work/depmod-validation.log" >&2
    exit 1
fi
if [[ -s "$work/depmod-validation.log" ]]; then
    cat "$work/depmod-validation.log" >&2
    exit 1
fi
"$base/host/bin/dtc" -I dts -O dtb -o "$work/zulu_a7_rv32imac.dtb" \
    "$root/reference/RV32IMAC/zulu_a7/dts/zulu_a7_rv32imac.dts"
make -C "$work/opensbi" -j2 O="$work/opensbi-output" \
    CROSS_COMPILE="$cross" PLATFORM=generic PLATFORM_RISCV_XLEN=32 \
    PLATFORM_RISCV_ISA=rv32imac_zicsr_zifencei PLATFORM_RISCV_ABI=ilp32 \
    FW_TEXT_START=0x80000000 FW_PAYLOAD_OFFSET=0x00400000 \
    FW_PAYLOAD_FDT_ADDR=0x83e00000 FW_FDT_PATH="$work/zulu_a7_rv32imac.dtb" \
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
cp "$work/zulu_a7_rv32imac.dtb" "$destination/zulu_a7_rv32imac.dtb"
(cd "$destination" && sha256sum fw_payload.bin > SHA256SUMS)
echo "Full-module experimental payload: $destination/fw_payload.bin ($size bytes)"
