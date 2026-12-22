# Variable-width English for the story text (SLPS_014.77; MIPS I, little endian).
#
# The draw-character function 8004C524 (a0 = text) draws one glyph of the game's 12x12 font as a sprite at the
# cursor 801A3DD4, advances it by the fixed pitch at 801A3DD8 and returns the next text pointer (kept at 1F800000).
#
#   81 40              starts an English line when it follows a line break (zero width; it also makes the script parser take the line as text)
#   20-7E              one letter, drawn with the full-width glyph the build redrew in the English font (codes) and
#                      advanced by its own width (widths; read by the patched instruction at 8004CBD4)
#   '|'                a line break (as the caller's wrap); ' ' only advances; '%' digit: a name, as in Japanese (the caller prints it)
#
#   82 xx, 81 xx      a typed name (%0-%2, read from 80081D24) is full-width: its letters are drawn as ASCII too
#
#   84 BF              starts an English menu choice (zero width, not drawn): the $SETMENU parser keeps only 2-byte
#                      characters, so choices are written in full-width letters; after 84 BF those (and the
#                      full-width space and punctuation in fw81) are drawn as their ASCII letters
#
# English mode lasts until the line's end (a byte below 0x20).

	.set noreorder
	.set noat

	CONT    = 0x8004C588        # original: byte < 21 (end, line feed, control)
	HIGH    = 0x8004C5B0        # original: byte >= 21
	GLYPH   = 0x8004C61C        # typewriter checks, then the glyph lookup from the two bytes at a0
	ADVANCE = 0x8004CBC4        # cursor x += adv, wrap
	RETURN  = 0x8004CC64        # return the next pointer (1F800000)

	.section .hook, "ax"        # 8004C574: lbu v1,(a0); nop
	j       vwf
	lbu     $v1, 0($a0)

	.section .adv, "ax"         # 8004CBD4: lhu v1,0x3DD8(v1), v1 = 801A0000
	lhu     $v1, %lo(adv)($v1)

	.section .cave, "ax"
vwf:
	lui     $t0, %hi(adv)
	lui     $t1, 0x801A
	lhu     $t1, 0x3DD8($t1)
	nop
	sh      $t1, %lo(adv)($t0)      # default: the fixed pitch
	sltiu   $at, $v1, 0x20
	beqz    $at, 1f
	nop
	j       orig                    # end of line: English mode off
	sb      $zero, %lo(eng)($t0)
1:	lbu     $t2, 1($a0)
	lbu     $t3, %lo(eng)($t0)
	addiu   $at, $zero, 2
	beq     $t3, $at, 5f            # a menu choice
	lui     $t4, 0x8008
	addiu   $t4, $t4, 0x1D24        # or a name the game prints (%0-%2 at 80081D24, 20 bytes each): typed names are
	subu    $t4, $a0, $t4           # full-width
	sltiu   $t4, $t4, 0x3C
	beqz    $t4, 6f
	nop
5:	addiu   $at, $zero, 0x82        # full-width -> ASCII in t5 (0: none)
	bne     $v1, $at, 8f
	move    $t5, $zero
	addiu   $t3, $t2, -0x4F         # 824F-8258: 0-9
	sltiu   $at, $t3, 10
	bnez    $at, 9f
	addiu   $t5, $t3, 0x30
	addiu   $t3, $t2, -0x60         # 8260-8279: A-Z
	sltiu   $at, $t3, 26
	bnez    $at, 9f
	addiu   $t5, $t3, 0x41
	addiu   $t3, $t2, -0x81         # 8281-829A: a-z
	sltiu   $at, $t3, 26
	bnez    $at, 9f
	addiu   $t5, $t3, 0x61
	b       6f
	nop
8:	addiu   $at, $zero, 0x81
	bne     $v1, $at, 6f
	lui     $t3, %hi(fw81)
	addiu   $t3, $t3, %lo(fw81)
7:	lbu     $t4, 0($t3)             # (lo, ascii) pairs, 0-terminated
	lbu     $t5, 1($t3)
	beqz    $t4, 6f
	addiu   $t3, $t3, 2
	bne     $t4, $t2, 7b
	nop
9:	move    $v1, $t5
	b       ascii
	addiu   $t2, $a0, 2
6:	addiu   $at, $zero, 0x84        # 84 BF: an English menu choice
	bne     $v1, $at, 3f
	addiu   $at, $zero, 0xBF
	bne     $t2, $at, 3f
	addiu   $t1, $zero, 2
	sb      $t1, %lo(eng)($t0)
	addiu   $t2, $a0, 2
	lui     $at, 0x1F80
	j       RETURN
	sw      $t2, 0($at)
3:	addiu   $at, $zero, 0x81
	bne     $v1, $at, 2f
	nop
	addiu   $at, $zero, 0x40
	bne     $t2, $at, orig
	addiu   $t1, $zero, 1
	lbu     $t3, -1($a0)
	nop
	sltiu   $at, $t3, 0x20
	beqz    $at, orig               # after a printable byte (name entry grid): a plain full-width space
	nop
	sb      $t1, %lo(eng)($t0)      # 81 40 at a line's start: English line, zero width
	j       orig
	sh      $zero, %lo(adv)($t0)
2:	sltiu   $at, $v1, 0x7F
	beqz    $at, orig               # 7F and up: as the game (Shift-JIS)
	addiu   $at, $zero, 0x25
	beq     $v1, $at, orig          # '%': a name
	addiu   $at, $zero, 0x23
	beq     $v1, $at, orig          # '#', '$': as the game
	addiu   $at, $zero, 0x24
	beq     $v1, $at, orig          # (other ASCII is English even outside an 81 40 line: names the game copies)
	addiu   $t2, $a0, 1
ascii:
	lui     $at, 0x1F80
	sw      $t2, 0($at)             # next = a0 + 1 (+ 2 for a full-width letter)
	jal     letter
	addiu   $t5, $v1, -0x20
	lui     $t0, %hi(adv)
	sh      $t1, %lo(adv)($t0)
	addiu   $at, $zero, 0x7C        # '|'
	beq     $v1, $at, newline
	addiu   $at, $zero, 0x20
	bne     $v1, $at, glyph
	nop
	# a space: none at the start of a line (after the game's own wrap); break the line here if the next word
	# won't fit before the game's own wrap
	lui     $t0, 0x801A
	lh      $t2, 0x3DD4($t0)        # x
	lh      $t3, 0x3DC8($t0)        # the line's start
	nop
	slt     $at, $t3, $t2
	beqz    $at, RETURN_J
	nop
	lui     $t2, 0x1F80
	lw      $t2, 0($t2)             # the byte after the space
	move    $t7, $zero              # the next word's width
	lui     $t3, %hi(widths)
	addiu   $t3, $t3, %lo(widths)
3:	lbu     $t4, 0($t2)
	nop
	sltiu   $at, $t4, 0x21
	bnez    $at, 4f                 # end of line or another space
	sltiu   $at, $t4, 0x7F
	beqz    $at, 4f
	addiu   $at, $zero, 0x7C
	beq     $t4, $at, 4f            # '|'
	addiu   $at, $zero, 0x25
	beq     $t4, $at, 4f            # '%': a name (not measured)
	addu    $t5, $t3, $t4
	lbu     $t5, -0x20($t5)
	addiu   $t2, $t2, 1
	b       3b
	addu    $t7, $t7, $t5
4:	lui     $t0, 0x801A
	lh      $t4, 0x3DD4($t0)        # x
	lh      $t5, 0x3DD0($t0)        # the box's right limit: the game wraps once x passes it
	nop
	addiu   $t5, $t5, 12
	slti    $at, $t5, 0x75          # the caller also wraps at x >= 0x70
	bnez    $at, 5f
	nop
	addiu   $t5, $zero, 0x74
5:	addu    $t4, $t4, $t1           # + the space
	addu    $t4, $t4, $t7           # + the word
	slt     $at, $t5, $t4
	bnez    $at, newline
	nop
	j       ADVANCE
	nop
RETURN_J:
	j       RETURN
	nop
newline:                            # as the caller's own wrap: x = line start, y += line height (the game's
	lui     $t0, 0x801A             # newline at 8004CC00 stops the box past y limit 801A3DD2)
	lh      $t1, 0x3DC8($t0)
	lhu     $t2, 0x3DD6($t0)
	lhu     $t3, 0x3DDA($t0)
	sh      $t1, 0x3DD4($t0)
	addu    $t2, $t2, $t3
	j       RETURN
	sh      $t2, 0x3DD6($t0)
glyph:
	j       GLYPH
	nop

# t5 = letter - 0x20 -> a0 = `buf` holding its 2-byte glyph code (0A 00 for '|', 81 40 for ' '), t1 = its width
letter:
	lui     $t3, %hi(codes)
	addiu   $t3, $t3, %lo(codes)
	sll     $t4, $t5, 1
	addu    $t3, $t3, $t4
	lbu     $t4, 0($t3)
	lbu     $t3, 1($t3)
	lui     $a0, %hi(buf)
	addiu   $a0, $a0, %lo(buf)
	sb      $t4, 0($a0)
	sb      $t3, 1($a0)
	lui     $t3, %hi(widths)
	addiu   $t3, $t3, %lo(widths)
	addu    $t3, $t3, $t5
	jr      $ra
	lbu     $t1, 0($t3)

orig:                               # the replaced test: sltiu v0,v1,0x21; beqz v0,HIGH; addiu v0,a0,1
	sltiu   $v0, $v1, 0x21
	bnez    $v0, 5f
	addiu   $v0, $a0, 1
	j       HIGH
	nop
5:	j       CONT
	nop

	.balign 4
adv:	.2byte  12
eng:	.byte   0
	.byte   0
buf:	.byte   0, 0, 0, 0
fw81:	.byte   0x40, 0x20, 0x43, 0x2C, 0x44, 0x2E, 0x46, 0x3A, 0x47, 0x3B, 0x48, 0x3F, 0x49, 0x21, 0x5D, 0x2D
	.byte   0x66, 0x27, 0x68, 0x22, 0x69, 0x28, 0x6A, 0x29, 0x7C, 0x2D, 0, 0
codes:                              # ASCII 20-7E -> the 2-byte code drawn for it (hi, lo)
	.include "vwf-codes.s"
widths:                             # ASCII 20-7E -> advance in pixels
	.include "vwf-widths.s"

# Cross confirms and Circle cancels: the pad read joins its two button bytes here, with Circle's bit (0x20) and Cross's
# (0x40) swapped. The right stick's button bits are added after this, so the stick spins as before.
	.balign 4
paddig:                             # v0 = first byte, a3 = second -> v0
	sll   $v0, $v0, 8
	nor   $v0, $v0, $a3
	srl   $t0, $v0, 1
	xor   $t0, $t0, $v0
	andi  $t0, $t0, 0x20            # set when the two buttons differ
	xor   $v0, $v0, $t0
	sll   $t0, $t0, 1
	jr    $ra
	xor   $v0, $v0, $t0
padana:                             # v1 = first byte, a0 = second -> v1
	sll   $v1, $v1, 8
	nor   $v1, $v1, $a0
	srl   $t0, $v1, 1
	xor   $t0, $t0, $v1
	andi  $t0, $t0, 0x20
	xor   $v1, $v1, $t0
	sll   $t0, $t0, 1
	jr    $ra
	xor   $v1, $v1, $t0

	.section .dig1, "ax"
	jal   paddig
	nop

	.section .ana1, "ax"
	jal   padana
	nop

	.section .dig2, "ax"
	jal   paddig
	nop

	.section .ana2, "ax"
	jal   padana
	nop

# The tutorial's demo plays recorded pad words (Circle's bit first) and points at the button that does the same on the
# drawn pad: that is Cross now, and Circle for the Cross bit.
	.section .arrow, "a"
	.2byte 0x40, 0x20
