/* One output section per patch site in SLPS_014.77 (file offset = addr - 0x80010000 + 0x800);
   tools/rom/vwf.py checks each against the bytes it replaces. */
SECTIONS
{
  .hook  0x8004C574 : { *(.hook) }   /* draw function: byte test (2 instructions) */
  .adv   0x8004CBD4 : { *(.adv) }    /* draw function: advance (1) */
  .cave  0x8019B460 : { *(.cave) }   /* zero bytes, unused (no writes from the menu through the story) */
  /DISCARD/ : { *(.text) *(.data) *(.bss) *(.MIPS.abiflags) *(.reginfo) *(.pdr) }
}
