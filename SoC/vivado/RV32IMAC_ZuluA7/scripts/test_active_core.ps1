$ErrorActionPreference = 'Stop'
$root = Split-Path -Parent $PSScriptRoot
$output = (New-TemporaryFile).FullName
Push-Location $root
try {
    $sources = @('rtl\rv32imac_pkg.sv', 'rtl\rv32c_decoder.sv', 'rtl\rv32_muldiv.sv',
                 'rtl\sv32_mmu.sv', 'rtl\rv32imac_core.sv')
    foreach ($top in @('rv32imac_core_tb', 'rv32imac_privilege_tb')) {
        & iverilog -g2012 -s $top -o $output $sources "reference\RV32IMAC\$top.sv"
        if ($LASTEXITCODE -ne 0) { throw "Compilation failed: $top" }
        & vvp $output
        if ($LASTEXITCODE -ne 0) { throw "Simulation failed: $top" }
    }
}
finally {
    Pop-Location
    if (Test-Path -LiteralPath $output) { Remove-Item -LiteralPath $output }
}
