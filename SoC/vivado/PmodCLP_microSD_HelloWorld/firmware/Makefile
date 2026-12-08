RISCV_PREFIX ?= riscv-none-elf-
CC := $(RISCV_PREFIX)gcc
OBJCOPY := $(RISCV_PREFIX)objcopy
CFLAGS := -march=rv32imac_zicsr_zifencei -mabi=ilp32 -nostdlib -nostartfiles -ffreestanding -fno-builtin -fno-pic -mno-relax -Os -msmall-data-limit=0

all: firmware.hex

bootloader.elf: boot_start.S bootloader.c boot_linker.ld
	$(CC) $(CFLAGS) -T boot_linker.ld -Wl,--build-id=none -o $@ boot_start.S bootloader.c

firmware.hex: bootloader.elf
	$(OBJCOPY) -O verilog --verilog-data-width=4 $< $@

clean:
	$(RM) bootloader.elf firmware.hex
