$ErrorActionPreference = 'Stop'
$root = Split-Path -Parent $PSScriptRoot
$simulation = (New-TemporaryFile).FullName
$stubElf = (New-TemporaryFile).FullName
$stubBin = (New-TemporaryFile).FullName
Push-Location $root
try {
    if (-not (Test-Path 'firmware\blink_sd.bin')) {
        throw 'Build firmware\blink_sd.bin before running the SD-card model.'
    }
    & make -C firmware linux_fast_firmware.hex
    if ($LASTEXITCODE -ne 0) { throw 'Fast Linux bootloader build failed.' }
    & iverilog -g2012 -s zulu_spi_clock_tb -o $simulation rtl\zulu_spi.sv sim\zulu_spi_clock_tb.sv
    if ($LASTEXITCODE -ne 0) { throw 'SPI clock test compilation failed.' }
    & vvp $simulation
    if ($LASTEXITCODE -ne 0) { throw 'SPI clock test failed.' }
    & riscv-none-elf-gcc -march=rv32imac_zicsr_zifencei -mabi=ilp32 `
        -nostdlib -nostartfiles '-Wl,--build-id=none' '-Wl,-Ttext=0x80000000' `
        -o $stubElf sim\linux_boot_stub.S
    if ($LASTEXITCODE -ne 0) { throw 'Linux boot test stub compilation failed.' }
    & riscv-none-elf-objcopy -O binary $stubElf $stubBin
    if ($LASTEXITCODE -ne 0) { throw 'Linux boot test stub conversion failed.' }
    & iverilog -g2012 -DFAST_SD_TEST -s zulu_linux_boot_tb -o $simulation `
        rtl\rv32imac_pkg.sv rtl\rv32c_decoder.sv rtl\rv32_muldiv.sv `
        rtl\sv32_mmu.sv rtl\rv32imac_core.sv rtl\rv32imac_wb.sv `
        rtl\zulu_spi.sv rtl\zulu_uart_tx.sv rtl\zulu_uart_16550.sv `
        rtl\zulu_clint.sv rtl\zulu_plic.sv rtl\zulu_sdram_controller.sv `
        rtl\zulu_soc.sv sim\zulu_sdram_model.sv sim\zulu_boot_tb.sv sim\zulu_linux_boot_tb.sv
    if ($LASTEXITCODE -ne 0) { throw 'Fast Linux boot simulation compilation failed.' }
    & vvp $simulation +linux_file "+linux_image=$stubBin"
    if ($LASTEXITCODE -ne 0) { throw 'Fast Linux load or SPI register test failed.' }
    & vvp $simulation
    if ($LASTEXITCODE -ne 0) { throw 'Fast BOOT.BIN fallback test failed.' }
    & vvp $simulation +cmd0_fail
    if ($LASTEXITCODE -ne 0) { throw 'Fast SPI CMD0 failure test failed.' }
    & vvp $simulation +bad_card
    if ($LASTEXITCODE -ne 0) { throw 'Fast SPI invalid SDHC test failed.' }
}
finally {
    Pop-Location
    foreach ($file in @($simulation, $stubElf, $stubBin)) {
        if (Test-Path $file) { Remove-Item -LiteralPath $file }
    }
}
