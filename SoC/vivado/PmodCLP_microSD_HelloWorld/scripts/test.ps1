$ErrorActionPreference = 'Stop'
$root = Split-Path -Parent $PSScriptRoot
$output = (New-TemporaryFile).FullName
Push-Location $root
try {
    if (-not (Test-Path 'firmware\firmware.hex')) { throw 'Build the firmware first.' }
    $sources = @(
        'rtl\rv32imac_pkg.sv', 'rtl\rv32c_decoder.sv', 'rtl\rv32_muldiv.sv',
        'rtl\sv32_mmu.sv', 'rtl\rv32imac_core.sv', 'rtl\rv32imac_wb.sv',
        'rtl\zulu_spi.sv', 'rtl\zulu_uart_tx.sv', 'rtl\zulu_soc.sv',
        'rtl\zulu_a7_top.sv', 'sim\lcd_tb.sv'
    )
    & iverilog -g2012 -s lcd_tb -o $output $sources
    if ($LASTEXITCODE -ne 0) { throw 'Icarus compilation failed.' }
    foreach ($case in @('', '+text=sim\alternate.txt', '+text=sim\long.txt', '+bad_card', '+missing_file', '+invalid_text', '+oversize')) {
        if ($case) { & vvp $output $case } else { & vvp $output }
        if ($LASTEXITCODE -ne 0) { throw "LCD/SD simulation failed: $case" }
    }
}
finally {
    Pop-Location
    if (Test-Path $output) { Remove-Item -LiteralPath $output }
}
