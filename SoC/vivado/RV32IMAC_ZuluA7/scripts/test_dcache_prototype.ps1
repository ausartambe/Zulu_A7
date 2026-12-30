param(
    [int[]] $Events = @(625, 615, 707)
)

$ErrorActionPreference = 'Stop'
$root = Split-Path -Parent $PSScriptRoot
$tools = 'C:\oss-cad-suite'
$work = Join-Path ([System.IO.Path]::GetTempPath()) ('zulu-dcache-' + [guid]::NewGuid().ToString('N'))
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
            & "$tools\bin\iverilog.exe" -g2012 -s zulu_dcache_tb `
                -o (Join-Path $work 'unit.vvp') `
                'rtl\zulu_dcache.sv' 'sim\zulu_dcache_tb.sv'
        } 'Data-cache unit test compilation failed'
        Invoke-CheckedNative { & "$tools\bin\vvp.exe" (Join-Path $work 'unit.vvp') } `
            'Data-cache unit test failed'

        Invoke-CheckedNative {
            & "$tools\bin\iverilog.exe" -g2012 -s zulu_dcache_mmu_tb `
                -o (Join-Path $work 'mmu.vvp') `
                'rtl\rv32imac_pkg.sv' 'rtl\sv32_mmu.sv' 'rtl\zulu_icache.sv' `
                'rtl\zulu_dcache.sv' 'sim\zulu_dcache_mmu_tb.sv'
        } 'MMU/data-cache test compilation failed'
        Invoke-CheckedNative { & "$tools\bin\vvp.exe" (Join-Path $work 'mmu.vvp') } `
            'MMU/data-cache test failed'

        $linuxHome = (& wsl.exe -d Ubuntu-24.04 -- printenv HOME).Trim()
        if ($LASTEXITCODE -ne 0 -or -not $linuxHome) { throw 'Cannot locate WSL home directory' }
        $cross = "$linuxHome/build/zulu-a7-rv32imac-zulu-vivado/host/bin/riscv32-buildroot-linux-musl-"
        $linuxWork = Convert-ToWslPath $work
        $cpuSource = Convert-ToWslPath (Join-Path $root 'sim\zulu_dcache_cpu_test.S')
        Invoke-CheckedNative {
            & wsl.exe -d Ubuntu-24.04 -- "${cross}gcc" -march=rv32imac_zicsr_zifencei `
                -mabi=ilp32 -nostdlib -static '-Wl,--build-id=none' `
                '-Wl,-Ttext=0x80000000' -o "$linuxWork/cpu.elf" $cpuSource
        } 'CPU test fixture compilation failed'
        Invoke-CheckedNative {
            & wsl.exe -d Ubuntu-24.04 -- "${cross}objcopy" -O binary `
                "$linuxWork/cpu.elf" "$linuxWork/cpu.bin"
        } 'CPU test fixture conversion failed'
        Invoke-CheckedNative {
            & "$tools\bin\iverilog.exe" -g2012 -s zulu_dcache_cpu_tb `
                -o (Join-Path $work 'cpu.vvp') `
                'rtl\rv32imac_pkg.sv' 'rtl\rv32c_decoder.sv' 'rtl\rv32_muldiv.sv' `
                'rtl\sv32_mmu.sv' 'rtl\rv32imac_core.sv' 'rtl\rv32imac_wb.sv' `
                'rtl\zulu_icache.sv' 'rtl\zulu_dcache.sv' 'rtl\zulu_sdram_controller.sv' `
                'sim\zulu_sdram_model.sv' 'sim\zulu_dcache_cpu_tb.sv'
        } 'CPU/SDRAM data-cache test compilation failed'
        $cpuRetired = @()
        $cpuWrites = @()
        foreach ($mode in @('bypass', 'dcache')) {
            $arguments = @("+image=$(Join-Path $work 'cpu.bin')")
            if ($mode -eq 'dcache') { $arguments += '+dcache' }
            $result = @(Invoke-CheckedNative {
                & "$tools\bin\vvp.exe" (Join-Path $work 'cpu.vvp') @arguments
            } "CPU/SDRAM data-cache test failed: $mode")
            $result | Write-Output
            $text = $result -join "`n"
            if ($text -notmatch 'retired=(\d+)') { throw 'Missing CPU retired count' }
            $cpuRetired += $Matches[1]
            if ($text -notmatch 'memory_writes=(\d+)') { throw 'Missing CPU memory-write count' }
            $cpuWrites += $Matches[1]
        }
        if ($cpuRetired[0] -ne $cpuRetired[1] -or $cpuWrites[0] -ne $cpuWrites[1]) {
            throw 'CPU/SDRAM cache and bypass results disagree'
        }

        foreach ($loader in @('fast', 'sparse')) {
            $stubName = if ($loader -eq 'fast') { 'linux_icache_boot_stub.S' } else { 'linux_sparse_boot_stub.S' }
            $stubSource = Convert-ToWslPath (Join-Path $root "sim\$stubName")
            Invoke-CheckedNative {
                & wsl.exe -d Ubuntu-24.04 -- "${cross}gcc" -march=rv32imac_zicsr_zifencei `
                    -mabi=ilp32 -nostdlib -static '-Wl,--build-id=none' `
                    '-Wl,-Ttext=0x80000000' -o "$linuxWork/$loader.elf" $stubSource
            } "SoC $loader boot fixture compilation failed"
            Invoke-CheckedNative {
                & wsl.exe -d Ubuntu-24.04 -- "${cross}objcopy" -O binary `
                    "$linuxWork/$loader.elf" "$linuxWork/$loader.bin"
            } "SoC $loader boot fixture conversion failed"
            $defines = @('-DFAST_SD_TEST', '-DICACHE_TEST', '-DDCACHE_TEST')
            if ($loader -eq 'sparse') { $defines += '-DSPARSE_SD_TEST' }
            Invoke-CheckedNative {
                & "$tools\bin\iverilog.exe" -g2012 @defines -s zulu_linux_boot_tb `
                    -o (Join-Path $work "$loader.vvp") `
                    'rtl\rv32imac_pkg.sv' 'rtl\rv32c_decoder.sv' 'rtl\rv32_muldiv.sv' `
                    'rtl\sv32_mmu.sv' 'rtl\rv32imac_core.sv' 'rtl\rv32imac_wb.sv' `
                    'rtl\zulu_spi.sv' 'rtl\zulu_uart_tx.sv' 'rtl\zulu_uart_16550.sv' `
                    'rtl\zulu_clint.sv' 'rtl\zulu_plic.sv' 'rtl\zulu_sdram_controller.sv' `
                    'rtl\zulu_soc.sv' 'rtl\zulu_icache.sv' 'rtl\zulu_dcache.sv' `
                    'sim\zulu_sdram_model.sv' 'sim\zulu_boot_tb.sv' 'sim\zulu_linux_boot_tb.sv'
            } "SoC $loader data-cache boot compilation failed"
            if ($loader -eq 'fast') {
                $bootArguments = @('+linux_file', "+linux_image=$(Join-Path $work 'fast.bin')")
            } else {
                $pack = "import sys; sys.path.insert(0,'scripts'); import pack_linux_sparse as p; from pathlib import Path; p.MIN_ZERO_SECTORS=1; Path(sys.argv[2]).write_bytes(p.pack_image(Path(sys.argv[1]).read_bytes())[0])"
                $linuxRoot = Convert-ToWslPath $root
                Invoke-CheckedNative {
                    & wsl.exe -d Ubuntu-24.04 --cd $linuxRoot -- python3 -c $pack `
                        "$linuxWork/sparse.bin" "$linuxWork/sparse.packed"
                } 'Sparse boot fixture packing failed'
                $bootArguments = @('+sparse_file', "+sparse_image=$(Join-Path $work 'sparse.packed')",
                                   "+expected_image=$(Join-Path $work 'sparse.bin')")
            }
            Invoke-CheckedNative {
                & "$tools\bin\vvp.exe" (Join-Path $work "$loader.vvp") @bootArguments
            } "SoC $loader data-cache boot failed"
        }

        $fixtureScript = Convert-ToWslPath (Join-Path $root 'scripts\prepare_icache_trace_fixture_wsl.sh')
        $linuxFixtures = Convert-ToWslPath $fixtureWork
        Invoke-CheckedNative {
            & wsl.exe -d Ubuntu-24.04 -- env "ICACHE_FIXTURE_WORK=$linuxFixtures" bash $fixtureScript
        } 'Trace fixture generation failed'
        Invoke-CheckedNative {
            & "$tools\bin\verilator_bin.exe" --cc --exe --main --timing -Wno-fatal `
                -DDCACHE_TEST --top-module zulu_icache_trace_fixture_tb `
                --Mdir $objectWork -o cache_sim `
                'rtl\rv32imac_pkg.sv' 'rtl\rv32c_decoder.sv' 'rtl\rv32_muldiv.sv' `
                'rtl\sv32_mmu.sv' 'rtl\rv32imac_core.sv' 'rtl\rv32imac_wb.sv' `
                'rtl\zulu_spi.sv' 'rtl\zulu_uart_tx.sv' 'rtl\zulu_uart_16550.sv' `
                'rtl\zulu_clint.sv' 'rtl\zulu_plic.sv' 'rtl\zulu_sdram_controller.sv' `
                'rtl\zulu_soc.sv' 'rtl\zulu_icache.sv' 'rtl\zulu_dcache.sv' `
                'sim\zulu_icache_trace_fixture_tb.sv'
        } 'Trace simulator generation failed'
        $dependencyFile = Join-Path $objectWork 'Vzulu_icache_trace_fixture_tb__ver.d'
        if (Test-Path -LiteralPath $dependencyFile) { Remove-Item -LiteralPath $dependencyFile }
        $linuxObjects = Convert-ToWslPath $objectWork
        $linuxVerilatorRoot = Convert-ToWslPath $env:VERILATOR_ROOT
        Invoke-CheckedNative {
            & wsl.exe -d Ubuntu-24.04 --cd $linuxObjects -- make -j2 `
                -f Vzulu_icache_trace_fixture_tb.mk "VERILATOR_ROOT=$linuxVerilatorRoot"
        } 'Trace simulator build failed'

        $linuxRoot = Convert-ToWslPath $root
        $simulator = Convert-ToWslPath (Join-Path $objectWork 'cache_sim')
        foreach ($event in $Events) {
            $linuxFixture = Convert-ToWslPath (Join-Path $fixtureWork "fixture-$event.bin")
            $retired = @()
            $writes = @()
            foreach ($mode in @('bypass', 'dcache')) {
                $arguments = @("+fixture=$linuxFixture")
                if ($mode -eq 'dcache') { $arguments += '+dcache' }
                Write-Output "Event $event : $mode"
                $result = @(Invoke-CheckedNative {
                    & wsl.exe -d Ubuntu-24.04 --cd $linuxRoot -- $simulator @arguments
                } "Trace simulation failed: event $event, $mode")
                $result | Write-Output
                $text = $result -join "`n"
                if ($text -notmatch 'retired=(\d+)') { throw 'Missing trace retired count' }
                $retired += $Matches[1]
                if ($text -notmatch 'memory_writes=(\d+)') { throw 'Missing trace memory-write count' }
                $writes += $Matches[1]
            }
            if ($retired[0] -ne $retired[1] -or $writes[0] -ne $writes[1]) {
                throw "Data-cache and bypass disagree on event $event"
            }
        }
        Write-Output 'PASS: data-cache and bypass fixtures agree'
    } finally {
        Pop-Location
    }
} finally {
    $env:PATH = $oldPath
    $env:VERILATOR_ROOT = $oldVerilatorRoot
    Remove-Item -LiteralPath $work -Recurse -Force
}
