$ErrorActionPreference = 'Stop'
$root = Split-Path -Parent $PSScriptRoot
$tools = 'C:\oss-cad-suite'
$work = Join-Path ([System.IO.Path]::GetTempPath()) ('zulu-linux-dcache-' + [guid]::NewGuid().ToString('N'))
$oldPath = $env:PATH
$oldVerilatorRoot = $env:VERILATOR_ROOT
$payloadPath = Join-Path $root 'build\linux_diagnostics_trace_all\fw_payload.bin'
if (-not (Test-Path -LiteralPath $payloadPath -PathType Leaf)) {
    throw "Linux payload not found: $payloadPath"
}

function Convert-ToWslPath([string] $Path) {
    $result = & wsl.exe -d Ubuntu-24.04 -- wslpath -a -u "'$Path'"
    if ($LASTEXITCODE -ne 0) { throw "Cannot convert path: $Path" }
    return $result.Trim()
}

function Invoke-Checked([scriptblock] $Command, [string] $Failure) {
    $ErrorActionPreference = 'Continue'
    & $Command 2>&1 | ForEach-Object { Write-Output "$_" }
    if ($LASTEXITCODE -ne 0) { throw "$Failure (exit $LASTEXITCODE)" }
}

New-Item -ItemType Directory -Path $work | Out-Null
try {
    $env:PATH = "$tools\bin;$tools\lib;$oldPath"
    $env:VERILATOR_ROOT = Join-Path $tools 'share\verilator'
    Push-Location $root
    try {
        Invoke-Checked {
            & "$tools\bin\verilator_bin.exe" --cc --exe --main --timing -Wno-fatal `
                -DDCACHE_TEST --top-module zulu_icache_linux_smoke_tb --Mdir $work -o linux_sim `
                'rtl\rv32imac_pkg.sv' 'rtl\rv32c_decoder.sv' 'rtl\rv32_muldiv.sv' `
                'rtl\sv32_mmu.sv' 'rtl\rv32imac_core.sv' 'rtl\rv32imac_wb.sv' `
                'rtl\zulu_spi.sv' 'rtl\zulu_uart_tx.sv' 'rtl\zulu_uart_16550.sv' `
                'rtl\zulu_clint.sv' 'rtl\zulu_plic.sv' 'rtl\zulu_sdram_controller.sv' `
                'rtl\zulu_soc.sv' 'rtl\zulu_icache.sv' 'rtl\zulu_dcache.sv' `
                'sim\zulu_icache_linux_smoke_tb.sv'
        } 'Linux smoke simulator generation failed'
        $dependencyFile = Join-Path $work 'Vzulu_icache_linux_smoke_tb__ver.d'
        if (Test-Path -LiteralPath $dependencyFile) { Remove-Item -LiteralPath $dependencyFile }
        $linuxWork = Convert-ToWslPath $work
        $linuxRoot = Convert-ToWslPath $root
        $linuxVerilatorRoot = Convert-ToWslPath $env:VERILATOR_ROOT
        Invoke-Checked {
            & wsl.exe -d Ubuntu-24.04 --cd $linuxWork -- make -j2 `
                -f Vzulu_icache_linux_smoke_tb.mk "VERILATOR_ROOT=$linuxVerilatorRoot"
        } 'Linux smoke simulator build failed'
        $payload = Convert-ToWslPath $payloadPath
        Invoke-Checked {
            & wsl.exe -d Ubuntu-24.04 --cd $linuxRoot -- "$linuxWork/linux_sim" "+sbi_fw=$payload"
        } 'Linux data-cache smoke test failed'
    } finally {
        Pop-Location
    }
} finally {
    $env:PATH = $oldPath
    $env:VERILATOR_ROOT = $oldVerilatorRoot
    Remove-Item -LiteralPath $work -Recurse -Force
}
