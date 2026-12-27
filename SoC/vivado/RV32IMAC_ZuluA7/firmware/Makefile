RISCV_PREFIX ?= riscv-none-elf-
CC := $(RISCV_PREFIX)gcc
OBJCOPY := $(RISCV_PREFIX)objcopy
CFLAGS := -march=rv32imac_zicsr_zifencei -mabi=ilp32 -nostdlib -nostartfiles -ffreestanding -fno-builtin -fno-pic -mno-relax -Os -msmall-data-limit=0

all: blink_sd.bin firmware.hex

blink_sd.elf: blink_sd.S app_linker.ld
	$(CC) $(CFLAGS) -T app_linker.ld -Wl,--build-id=none -o $@ blink_sd.S

blink_sd.bin: blink_sd.elf
	$(OBJCOPY) -O binary $< $@

bootloader.elf: boot_start.S bootloader.c boot_linker.ld
	$(CC) $(CFLAGS) -T boot_linker.ld -Wl,--build-id=none -o $@ boot_start.S bootloader.c

firmware.hex: bootloader.elf
	$(OBJCOPY) -O verilog --verilog-data-width=4 $< $@

linux_bootloader.elf: boot_start.S bootloader.c boot_linker.ld
	$(CC) $(CFLAGS) -DLINUX_BOOT -T boot_linker.ld -Wl,--build-id=none -o $@ boot_start.S bootloader.c

linux_firmware.hex: linux_bootloader.elf
	$(OBJCOPY) -O verilog --verilog-data-width=4 $< $@

linux_fast_bootloader.elf: boot_start.S bootloader.c boot_linker.ld
	$(CC) $(CFLAGS) -DLINUX_BOOT -DFAST_SD_SPI -T boot_linker.ld -Wl,--build-id=none -o $@ boot_start.S bootloader.c

linux_fast_firmware.hex: linux_fast_bootloader.elf
	$(OBJCOPY) -O verilog --verilog-data-width=4 $< $@

../build/linux_sparse_sd/linux_sparse_bootloader.elf: boot_start.S bootloader.c sparse_image.c sparse_image.h boot_linker.ld
	mkdir -p $(@D)
	$(CC) $(CFLAGS) -fno-stack-protector -no-pie -DLINUX_BOOT -DFAST_SD_SPI -DSPARSE_LINUX_BOOT -T boot_linker.ld -Wl,--build-id=none -o $@ boot_start.S bootloader.c sparse_image.c

../build/linux_sparse_sd/linux_sparse_firmware.hex: ../build/linux_sparse_sd/linux_sparse_bootloader.elf
	$(OBJCOPY) -O verilog --verilog-data-width=4 $< $@

clean:
	$(RM) blink_sd.elf blink_sd.bin bootloader.elf firmware.hex linux_bootloader.elf linux_firmware.hex linux_fast_bootloader.elf linux_fast_firmware.hex
