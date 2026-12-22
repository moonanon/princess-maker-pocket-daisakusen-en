/* One output section per patch site in SLPS_014.77 (file offset = addr - 0x80010000 + 0x800);
   tools/rom/vwf.py checks each against the bytes it replaces. */
SECTIONS
{
  .hook  0x8004C574 : { *(.hook) }   /* draw function: byte test (2 instructions) */
  .adv   0x8004CBD4 : { *(.adv) }    /* draw function: advance (1) */
  .dig1  0x800528CC : { *(.dig1) }   /* pad read, port 1, digital pad: the button word (2) */
  .ana1  0x80052948 : { *(.ana1) }   /* port 1, analog pad (2) */
  .dig2  0x80052D10 : { *(.dig2) }   /* port 2, digital pad (2) */
  .ana2  0x80052D8C : { *(.ana2) }   /* port 2, analog pad (2) */
  .arrow 0x80172508 : { *(.arrow) }  /* tutorial pad: the button each pointer stands for (first 2 of 9 halfwords) */
  .cave  0x8019B460 : { *(.cave) }   /* zero bytes, unused (no writes from the menu through the story) */
  /DISCARD/ : { *(.text) *(.data) *(.bss) *(.MIPS.abiflags) *(.reginfo) *(.pdr) }
}
