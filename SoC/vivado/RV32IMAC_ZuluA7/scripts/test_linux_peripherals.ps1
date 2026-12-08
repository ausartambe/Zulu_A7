$ErrorActionPreference = 'Stop'
$root = Split-Path -Parent $PSScriptRoot
$output = (New-TemporaryFile).FullName
Push-Location $root
try {
    & iverilog -g2012 -s rv32_linux_csr_tb -o $output `
        rtl\rv32imac_pkg.sv rtl\rv32c_decoder.sv rtl\rv32_muldiv.sv `
        rtl\sv32_mmu.sv rtl\rv32imac_core.sv sim\rv32_linux_csr_tb.sv
    if ($LASTEXITCODE -ne 0) { throw 'Linux CSR compilation failed.' }
    & vvp $output
    if ($LASTEXITCODE -ne 0) { throw 'Linux CSR simulation failed.' }
    & iverilog -g2012 -s zulu_linux_peripherals_tb -o $output `
        rtl\zulu_clint.sv rtl\zulu_plic.sv sim\zulu_linux_peripherals_tb.sv
    if ($LASTEXITCODE -ne 0) { throw 'Linux peripheral compilation failed.' }
    & vvp $output
    if ($LASTEXITCODE -ne 0) { throw 'Linux peripheral simulation failed.' }
    & iverilog -g2012 -s zulu_uart_16550_tb -o $output `
        rtl\zulu_uart_16550.sv sim\zulu_uart_16550_tb.sv
    if ($LASTEXITCODE -ne 0) { throw 'Linux UART compilation failed.' }
    & vvp $output
    if ($LASTEXITCODE -ne 0) { throw 'Linux UART simulation failed.' }
    & iverilog -g2012 -s zulu_sdram_timing_tb -o $output `
        rtl\zulu_sdram_controller.sv sim\zulu_sdram_model.sv sim\zulu_sdram_timing_tb.sv
    if ($LASTEXITCODE -ne 0) { throw 'SDRAM timing compilation failed.' }
    & vvp $output
    if ($LASTEXITCODE -ne 0) { throw 'SDRAM timing simulation failed.' }
    & iverilog -g2012 -s zulu_linux_board_tb -o $output `
        rtl\rv32imac_pkg.sv rtl\rv32c_decoder.sv rtl\rv32_muldiv.sv `
        rtl\sv32_mmu.sv rtl\rv32imac_core.sv rtl\rv32imac_wb.sv `
        rtl\zulu_spi.sv rtl\zulu_uart_tx.sv rtl\zulu_uart_16550.sv `
        rtl\zulu_clint.sv rtl\zulu_plic.sv rtl\zulu_sdram_controller.sv `
        rtl\zulu_soc.sv rtl\zulu_a7_linux_top.sv rtl\zulu_a7_linux_rev4_top.sv `
        sim\zulu_linux_board_tb.sv
    if ($LASTEXITCODE -ne 0) { throw 'Board GPIO compilation failed.' }
    & vvp $output
    if ($LASTEXITCODE -ne 0) { throw 'Board GPIO simulation failed.' }
}
finally {
    Pop-Location
    if (Test-Path $output) { Remove-Item -LiteralPath $output }
}
