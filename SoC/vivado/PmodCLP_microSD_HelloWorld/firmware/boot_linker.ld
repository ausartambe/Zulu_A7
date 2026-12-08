ENTRY(_start)
MEMORY {
  ROM (rx)  : ORIGIN = 0x00000000, LENGTH = 16K
  RAM (rw)  : ORIGIN = 0x00013d00, LENGTH = 256
}
SECTIONS {
  .text : { *(.text.init) *(.text*) *(.rodata*) } > ROM
  .bss (NOLOAD) : {
    . = ALIGN(4);
    __bss_start = .;
    *(.bss*) *(COMMON)
    . = ALIGN(4);
    __bss_end = .;
  } > RAM
  .data : { *(.data*) *(.sdata*) } > RAM
  ASSERT(SIZEOF(.data) == 0, "Initialized bootloader data is not supported")
}
