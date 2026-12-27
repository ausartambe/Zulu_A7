param([switch] $HostOnly)

$ErrorActionPreference = 'Stop'
$root = Split-Path -Parent $PSScriptRoot
$tools = 'C:\oss-cad-suite'
$work = Join-Path ([System.IO.Path]::GetTempPath()) ('zulu-sparse-' + [guid]::NewGuid().ToString('N'))
$oldPath = $env:PATH

function Convert-ToWslPath([string] $Path) {
    $result = & wsl.exe -d Ubuntu-24.04 -- wslpath -a -u "'$Path'"
    if ($LASTEXITCODE -ne 0) { throw "Cannot convert path: $Path" }
    return $result.Trim()
}

function Invoke-CheckedNative([scriptblock] $Command, [string] $Failure) {
    $ErrorActionPreference = 'Continue'
    $output = & $Command 2>&1
    $code = $LASTEXITCODE
    $output | ForEach-Object { Write-Output "$_" }
    if ($code -ne 0) { throw "$Failure (exit $code)" }
}

New-Item -ItemType Directory -Path $work | Out-Null
try {
    $env:PATH = "$tools\bin;$tools\lib;$oldPath"
    $linuxRoot = Convert-ToWslPath $root
    $linuxWork = Convert-ToWslPath $work
    $linuxHome = (& wsl.exe -d Ubuntu-24.04 -- printenv HOME).Trim()
    if ($LASTEXITCODE -ne 0 -or -not $linuxHome) { throw 'Cannot locate WSL home' }
    $cross = "$linuxHome/build/zulu-a7-rv32imac-zulu-vivado/host/bin/riscv32-buildroot-linux-musl-"
    Push-Location $root
    try {
        Invoke-CheckedNative {
            & wsl.exe -d Ubuntu-24.04 --cd $linuxRoot -- gcc -std=c11 -O2 -Wall -Wextra -Werror `
                '-fsanitize=undefined,address' -o "$linuxWork/host-test" `
                sim/test_sparse_image.c firmware/sparse_image.c
        } 'Sparse decoder test compilation failed'
        Invoke-CheckedNative {
            & wsl.exe -d Ubuntu-24.04 --cd $linuxRoot -- env `
                "SPARSE_REAL_PAYLOAD=$linuxRoot/build/linux_diagnostics_trace_all/fw_payload.bin" `
                python3 scripts/test_linux_sparse.py "$linuxWork/host-test"
        } 'Sparse decoder tests failed'
        if ($HostOnly) { return }

        Invoke-CheckedNative {
            & wsl.exe -d Ubuntu-24.04 --cd $linuxRoot -- make -C firmware `
                ../build/linux_sparse_sd/linux_sparse_firmware.hex "RISCV_PREFIX=$cross"
        } 'Sparse firmware build failed'
        Invoke-CheckedNative {
            & wsl.exe -d Ubuntu-24.04 --cd $linuxRoot -- "${cross}gcc" `
                -march=rv32imac_zicsr_zifencei -mabi=ilp32 -nostdlib -static `
                -fno-stack-protector '-Wl,--build-id=none' '-Wl,-Ttext=0x80000000' `
                -o "$linuxWork/stub.elf" sim/linux_sparse_boot_stub.S
        } 'Sparse boot stub compilation failed'
        Invoke-CheckedNative {
            & wsl.exe -d Ubuntu-24.04 -- "${cross}objcopy" -O binary `
                "$linuxWork/stub.elf" "$linuxWork/stub.bin"
        } 'Sparse boot stub conversion failed'
        $packFixture = "import sys; sys.path.insert(0,'scripts'); import pack_linux_sparse as p; from pathlib import Path; p.MIN_ZERO_SECTORS=1; Path(sys.argv[2]).write_bytes(p.pack_image(Path(sys.argv[1]).read_bytes())[0])"
        Invoke-CheckedNative {
            & wsl.exe -d Ubuntu-24.04 --cd $linuxRoot -- python3 -c $packFixture `
                "$linuxWork/stub.bin" "$linuxWork/stub.packed"
        } 'Sparse boot fixture packing failed'
        Invoke-CheckedNative {
            & "$tools\bin\iverilog.exe" -g2012 -DSPARSE_SD_TEST -DFAST_SD_TEST -DICACHE_TEST `
                -s zulu_linux_boot_tb -o (Join-Path $work 'boot.vvp') `
                rtl\rv32imac_pkg.sv rtl\rv32c_decoder.sv rtl\rv32_muldiv.sv `
                rtl\sv32_mmu.sv rtl\rv32imac_core.sv rtl\rv32imac_wb.sv `
                rtl\zulu_spi.sv rtl\zulu_uart_tx.sv rtl\zulu_uart_16550.sv `
                rtl\zulu_clint.sv rtl\zulu_plic.sv rtl\zulu_sdram_controller.sv `
                rtl\zulu_soc.sv rtl\zulu_icache.sv sim\zulu_sdram_model.sv `
                sim\zulu_boot_tb.sv sim\zulu_linux_boot_tb.sv
        } 'Sparse boot simulation compilation failed'
        $common = @('+sparse_file', "+sparse_image=$(Join-Path $work 'stub.packed')",
                    "+expected_image=$(Join-Path $work 'stub.bin')")
        foreach ($extra in @('', '+sparse_bad_header', '+sparse_bad_data', '+sparse_truncated')) {
            $argsForTest = @($common)
            if ($extra) { $argsForTest += $extra }
            Invoke-CheckedNative {
                & "$tools\bin\vvp.exe" (Join-Path $work 'boot.vvp') @argsForTest
            } "Sparse boot test failed: $extra"
        }
        Invoke-CheckedNative {
            & "$tools\bin\vvp.exe" (Join-Path $work 'boot.vvp') +linux_file `
                "+linux_image=$(Join-Path $work 'stub.bin')"
        } 'Raw Linux fallback test failed'
        Invoke-CheckedNative {
            & "$tools\bin\vvp.exe" (Join-Path $work 'boot.vvp')
        } 'BOOT.BIN fallback test failed'
    } finally {
        Pop-Location
    }
} finally {
    $env:PATH = $oldPath
    Remove-Item -LiteralPath $work -Recurse -Force
}
