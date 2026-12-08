ENTRY(_start)
MEMORY {
  APP (rwx) : ORIGIN = 0x00004000, LENGTH = 0x7000
}
SECTIONS {
  .text : { *(.text*) *(.rodata*) } > APP
  .data : { *(.data*) *(.sdata*) } > APP
  .bss (NOLOAD) : { *(.bss*) *(COMMON) } > APP
}
