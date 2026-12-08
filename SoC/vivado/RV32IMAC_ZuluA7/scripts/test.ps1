$ErrorActionPreference = 'Stop'
$root = Split-Path -Parent $PSScriptRoot
$output = (New-TemporaryFile).FullName
Push-Location $root
try {
    if (-not (Test-Path 'firmware\firmware.hex') -or -not (Test-Path 'firmware\blink_sd.bin')) {
        throw 'Build the firmware first.'
    }
    $sources = @(
        'rtl\rv32imac_pkg.sv', 'rtl\rv32c_decoder.sv', 'rtl\rv32_muldiv.sv',
        'rtl\sv32_mmu.sv', 'rtl\rv32imac_core.sv', 'rtl\rv32imac_wb.sv',
        'rtl\zulu_spi.sv', 'rtl\zulu_uart_tx.sv', 'rtl\zulu_soc.sv', 'rtl\zulu_a7_top.sv',
        'sim\zulu_boot_tb.sv'
    )
    & iverilog -g2012 -s zulu_boot_tb -o $output $sources
    if ($LASTEXITCODE -ne 0) { throw 'Icarus compilation failed.' }
    & vvp $output
    if ($LASTEXITCODE -ne 0) { throw 'SD boot test failed.' }
    & vvp $output +bad_card
    if ($LASTEXITCODE -ne 0) { throw 'Invalid SD card test failed.' }
    & vvp $output +missing_file
    if ($LASTEXITCODE -ne 0) { throw 'Missing BOOT.BIN test failed.' }
}
finally {
    Pop-Location
    if (Test-Path $output) { Remove-Item -LiteralPath $output }
}
