param(
    [int[]] $Events = @(625, 615, 707)
)

$ErrorActionPreference = 'Stop'
$root = Split-Path -Parent $PSScriptRoot
$tools = 'C:\oss-cad-suite'
$work = Join-Path ([System.IO.Path]::GetTempPath()) ('zulu-icache-' + [guid]::NewGuid().ToString('N'))
$fixtureWork = Join-Path $work 'fixtures'
$objectWork = Join-Path $work 'verilated'
$oldPath = $env:PATH
$oldVerilatorRoot = $env:VERILATOR_ROOT

if ($Events.Count -eq 0) { throw 'Select at least one fixture event' }
foreach ($event in $Events) {
    if ($event -notin @(625, 615, 707)) { throw "Unknown fixture event: $event" }
}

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
    $env:VERILATOR_ROOT = Join-Path $tools 'share\verilator'
    Push-Location $root
    try {
        Invoke-CheckedNative {
            & "$tools\bin\iverilog.exe" -g2012 -s zulu_icache_prototype_tb `
                -o (Join-Path $work 'unit.vvp') `
                'rtl\zulu_icache.sv' 'sim\zulu_icache_prototype_tb.sv'
        } 'Cache unit test compilation failed'
        Invoke-CheckedNative { & "$tools\bin\vvp.exe" (Join-Path $work 'unit.vvp') } `
            'Cache unit test failed'

        Invoke-CheckedNative {
            & "$tools\bin\iverilog.exe" -g2012 -s zulu_icache_mmu_tb `
                -o (Join-Path $work 'mmu.vvp') 'rtl\rv32imac_pkg.sv' `
                'rtl\sv32_mmu.sv' 'rtl\zulu_icache.sv' 'sim\zulu_icache_mmu_tb.sv'
        } 'MMU/cache test compilation failed'
        Invoke-CheckedNative { & "$tools\bin\vvp.exe" (Join-Path $work 'mmu.vvp') } `
            'MMU/cache test failed'

        $linuxHome = (& wsl.exe -d Ubuntu-24.04 -- printenv HOME).Trim()
        if ($LASTEXITCODE -ne 0 -or -not $linuxHome) { throw 'Cannot locate WSL home directory' }
        $cross = "$linuxHome/build/zulu-a7-rv32imac-zulu-vivado/host/bin/riscv32-buildroot-linux-musl-"
        $stubSource = Convert-ToWslPath (Join-Path $root 'sim\linux_icache_boot_stub.S')
        $stubElf = Convert-ToWslPath (Join-Path $work 'icache-stub.elf')
        $stubBin = Join-Path $work 'icache-stub.bin'
        $linuxStubBin = Convert-ToWslPath $stubBin
        Invoke-CheckedNative {
            & wsl.exe -d Ubuntu-24.04 -- "${cross}gcc" -march=rv32imac_zicsr_zifencei `
                -mabi=ilp32 -nostdlib -static '-Wl,--build-id=none' `
                '-Wl,-Ttext=0x80000000' -o $stubElf $stubSource
        } 'Cache boot stub compilation failed'
        Invoke-CheckedNative {
            & wsl.exe -d Ubuntu-24.04 -- "${cross}objcopy" -O binary $stubElf $linuxStubBin
        } 'Cache boot stub conversion failed'
        Invoke-CheckedNative {
            & "$tools\bin\iverilog.exe" -g2012 -DFAST_SD_TEST -DICACHE_TEST `
                -s zulu_linux_boot_tb -o (Join-Path $work 'boot.vvp') `
                'rtl\rv32imac_pkg.sv' 'rtl\rv32c_decoder.sv' 'rtl\rv32_muldiv.sv' `
                'rtl\sv32_mmu.sv' 'rtl\rv32imac_core.sv' 'rtl\rv32imac_wb.sv' `
                'rtl\zulu_spi.sv' 'rtl\zulu_uart_tx.sv' 'rtl\zulu_uart_16550.sv' `
                'rtl\zulu_clint.sv' 'rtl\zulu_plic.sv' 'rtl\zulu_sdram_controller.sv' `
                'rtl\zulu_soc.sv' 'rtl\zulu_icache.sv' 'sim\zulu_sdram_model.sv' `
                'sim\zulu_boot_tb.sv' 'sim\zulu_linux_boot_tb.sv'
        } 'Cache/SDRAM boot test compilation failed'
        Invoke-CheckedNative {
            & "$tools\bin\vvp.exe" (Join-Path $work 'boot.vvp') +linux_file "+linux_image=$stubBin"
        } 'Cache/SDRAM boot test failed'

        $fixtureScript = Convert-ToWslPath (Join-Path $root 'scripts\prepare_icache_trace_fixture_wsl.sh')
        $linuxFixtures = Convert-ToWslPath $fixtureWork
        Invoke-CheckedNative {
            & wsl.exe -d Ubuntu-24.04 -- env "ICACHE_FIXTURE_WORK=$linuxFixtures" bash $fixtureScript
        } 'Trace fixture generation failed'

        Invoke-CheckedNative {
            & "$tools\bin\verilator_bin.exe" --cc --exe --main --timing -Wno-fatal `
                --top-module zulu_icache_trace_fixture_tb --Mdir $objectWork -o cache_sim `
                'rtl\rv32imac_pkg.sv' 'rtl\rv32c_decoder.sv' 'rtl\rv32_muldiv.sv' `
                'rtl\sv32_mmu.sv' 'rtl\rv32imac_core.sv' 'rtl\rv32imac_wb.sv' `
                'rtl\zulu_spi.sv' 'rtl\zulu_uart_tx.sv' 'rtl\zulu_uart_16550.sv' `
                'rtl\zulu_clint.sv' 'rtl\zulu_plic.sv' 'rtl\zulu_sdram_controller.sv' `
                'rtl\zulu_soc.sv' 'rtl\zulu_icache.sv' `
                'sim\zulu_icache_trace_fixture_tb.sv'
        } 'Verilator generation failed'
        $dependencyFile = Join-Path $objectWork 'Vzulu_icache_trace_fixture_tb__ver.d'
        if (Test-Path -LiteralPath $dependencyFile) { Remove-Item -LiteralPath $dependencyFile }
        $linuxObjects = Convert-ToWslPath $objectWork
        $linuxVerilatorRoot = Convert-ToWslPath $env:VERILATOR_ROOT
        Invoke-CheckedNative {
            & wsl.exe -d Ubuntu-24.04 --cd $linuxObjects -- make -j2 `
                -f Vzulu_icache_trace_fixture_tb.mk "VERILATOR_ROOT=$linuxVerilatorRoot"
        } 'Verilator simulator build failed'

        $linuxRoot = Convert-ToWslPath $root
        $simulator = Convert-ToWslPath (Join-Path $objectWork 'cache_sim')
        foreach ($event in $Events) {
            $fixture = Join-Path $fixtureWork "fixture-$event.bin"
            if (-not (Test-Path -LiteralPath $fixture)) { throw "Unknown fixture event: $event" }
            $linuxFixture = Convert-ToWslPath $fixture
            $retired = @()
            $writes = @()
            foreach ($mode in @('bypass', 'cache')) {
                $arguments = @("+fixture=$linuxFixture")
                if ($mode -eq 'bypass') { $arguments += '+disable_cache' }
                Write-Output "Event $event : $mode"
                $result = @(Invoke-CheckedNative {
                    & wsl.exe -d Ubuntu-24.04 --cd $linuxRoot -- $simulator @arguments
                } "Simulation failed: event $event, $mode")
                $result | Write-Output
                $text = $result -join "`n"
                if ($text -notmatch 'retired=(\d+)') { throw 'Missing retired-instruction count' }
                $retired += $Matches[1]
                if ($text -notmatch 'memory_writes=(\d+)') { throw 'Missing memory-write count' }
                $writes += $Matches[1]
            }
            if ($retired[0] -ne $retired[1] -or $writes[0] -ne $writes[1]) {
                throw "Cache and bypass disagree on event $event"
            }
        }
        Write-Output 'PASS: cache and bypass fixtures agree'
    } finally {
        Pop-Location
    }
} finally {
    $env:PATH = $oldPath
    $env:VERILATOR_ROOT = $oldVerilatorRoot
    Remove-Item -LiteralPath $work -Recurse -Force
}
