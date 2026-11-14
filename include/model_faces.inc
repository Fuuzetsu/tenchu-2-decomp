# Packet-building operations shared by the handwritten face handlers.
# v0=28-byte face; a0..a3=projected-vertex pointers, then packed XY;
# t0..t3=depths or palette entries; t6=OT index/byte offset; t8=packet cursor.
# s0=palette, s1=far limit minus 256, s7=second-pass color, fp=GPU opcode.
# All macros retain the original interleaved loads/stores and delay slots.

.macro face_quad_depth
    addu    $t6, $t0, $t1
    addu    $t6, $t6, $t2
    addu    $t6, $t6, $t3
    srl     $t6, $t6, 6
.endm

.macro face_max_depth quad
    subu    $t4, $t0, $t1
    bgez    $t4, .Lmax_first_\@
     addu   $t4, $t0, $zero
    addu    $t4, $t1, $zero
.Lmax_first_\@:
.if \quad
    subu    $t5, $t2, $t3
    bgez    $t5, .Lmax_second_\@
     addu   $t5, $t2, $zero
    addu    $t5, $t3, $zero
.Lmax_second_\@:
    subu    $t6, $t4, $t5
    bgez    $t6, .Lmax_done_\@
     addu   $t6, $t4, $zero
    addu    $t6, $t5, $zero
.else
    subu    $t5, $t2, $t4
    bgez    $t5, .Lmax_done_\@
     addu   $t6, $t2, $zero
    addu    $t6, $t4, $zero
.endif
.Lmax_done_\@:
    srl     $t6, $t6, 4
.endm

.macro face_lookup_colors quad
    sll     $t0, $t0, 2
    sll     $t1, $t1, 2
    sll     $t2, $t2, 2
.if \quad
    sll     $t3, $t3, 2
.endif
    addu    $t0, $t0, $s0
    addu    $t1, $t1, $s0
    addu    $t2, $t2, $s0
.if \quad
    addu    $t3, $t3, $s0
.endif
    lw      $t0, 0($t0)
    lw      $t1, 0($t1)
    lw      $t2, 0($t2)
.if \quad
    lw      $t3, 0($t3)
.endif
.endm

.macro face_textured_vertices quad
    lw      $a0, 0($a0)
    lw      $a1, 0($a1)
    lw      $a2, 0($a2)
.if \quad
    lw      $a3, 0($a3)
.endif
    lbu     $t0, 12($v0)
    lbu     $t1, 14($v0)
    lbu     $t2, 16($v0)
.if \quad
    lbu     $t3, 18($v0)
.endif
    sw      $a0, 8($t8)
    sw      $a1, 20($t8)
    sw      $a2, 32($t8)
.if \quad
    sw      $a3, 44($t8)
.endif
    lhu     $a0, 4($v0)
    lhu     $a1, 6($v0)
    lhu     $a2, 8($v0)
.if \quad
    lhu     $a3, 10($v0)
.endif
    face_lookup_colors \quad
    sh      $a0, 12($t8)
    sh      $a1, 24($t8)
    sh      $a2, 36($t8)
.if \quad
    sh      $a3, 48($t8)
.endif
    sw      $t0, 4($t8)
    sw      $t1, 16($t8)
    sw      $t2, 28($t8)
.if \quad
    sw      $t3, 40($t8)
.endif
.endm

# Resolve one depth-adjusted palette color. While starting a later vertex,
# publish the preceding lookup. Optional second-pass colors are also written
# by opaque mode 3, even though that mode never links a second-pass packet.
.macro face_fog_vertex depth, input, previous=-1, fog_previous=-1, second=0
    lbu     $t4, \input($v0)
    srl     \depth, \depth, 4
    subu    \depth, \depth, $s1
.if \previous >= 0
    sw      $t5, \previous($t8)
.endif
.if \fog_previous >= 0
    sw      $s7, \fog_previous($t8)
.endif
    blez    \depth, .Lfog_ready_\@
.if \second
     addiu  $s7, $zero, 255
    subu    $t5, $s7, \depth
    blez    $t5, .Lfog_intensity_\@
     addu   $s7, $zero, $zero
    addu    $s7, $t5, $zero
.Lfog_intensity_\@:
    subu    \depth, $t4, \depth
.else
     subu   \depth, $t4, \depth
.endif
    blez    \depth, .Lfog_ready_\@
     addu   $t4, $zero, $zero
    addu    $t4, \depth, $zero
.Lfog_ready_\@:
    sll     $t5, $t4, 2
    addu    $t5, $t5, $s0
    lw      $t5, 0($t5)
.if \second
    sll     $s7, $s7, 2
    addu    $s7, $s7, $s0
    lw      $s7, 0($s7)
.endif
.endm

.macro face_fog_vertices quad, second
    face_fog_vertex $t0, 12, -1, -1, \second
.if \second
    face_fog_vertex $t1, 14, 4, (44 + 12 * \quad), 1
    face_fog_vertex $t2, 16, 16, (52 + 12 * \quad), 1
.else
    face_fog_vertex $t1, 14, 4
    face_fog_vertex $t2, 16, 16
.endif
.if \quad
.if \second
    face_fog_vertex $t3, 18, 28, 72, 1
.else
    face_fog_vertex $t3, 18, 28
.endif
.endif
    lw      $a0, 0($a0)
    lw      $a1, 0($a1)
    lw      $a2, 0($a2)
.if \quad
    lw      $a3, 0($a3)
.endif
    sw      $t5, (28 + 12 * \quad)($t8)
.if \second
    sw      $s7, (60 + 20 * \quad)($t8)
.endif
    lhu     $t0, 4($v0)
    lhu     $t1, 6($v0)
    lhu     $t2, 8($v0)
.if \quad
    lhu     $t3, 10($v0)
.endif
    sw      $a0, 8($t8)
    sw      $a1, 20($t8)
    sw      $a2, 32($t8)
.if \quad
    sw      $a3, 44($t8)
.endif
    sh      $t0, 12($t8)
    sh      $t1, 24($t8)
    sh      $t2, 36($t8)
.if \quad
    sh      $t3, 48($t8)
.endif
.endm

# Link one textured/wireframe packet at an already scaled OT byte offset.
.macro face_link_packet words, bytes
    addu    $t6, $t6, $t7
    lw      $t0, 0($t6)
    addiu   $t1, $zero, \words
    sw      $t8, 0($t6)
    sb      $zero, 3($t6)
    sw      $t0, 0($t8)
    sb      $t1, 3($t8)
    j       .Lnext_face
     addiu  $t8, $t8, \bytes
.endm

# Link a textured packet, optionally followed in memory by a second pass.
# DMA traversal reverses that insertion: draw-mode command, fog, texture.
.macro face_link_fog quad, second
    addu    $t6, $t6, $t7
    lw      $t4, 0($t6)
.if \second && !\quad
    addiu   $t5, $zero, 0x36
    sb      $t5, 7($t8)
.else
    sb      $fp, 7($t8)
.endif
    addiu   $t5, $zero, (9 + 3 * \quad)
    sw      $t8, 0($t6)
    sb      $zero, 3($t6)
    sw      $t4, 0($t8)
    sb      $t5, 3($t8)
    addu    $t4, $t8, $zero
.if !\second
    j       .Lnext_face
     addiu  $t8, $t8, (40 + 12 * \quad)
.else
    addiu   $t8, $t8, (40 + 12 * \quad)
    sw      $a0, 8($t8)
    sw      $a1, 16($t8)
    sw      $a2, 24($t8)
.if \quad
    sw      $a3, 32($t8)
.endif
    addiu   $t5, $zero, (0x32 + 8 * \quad)
    sb      $t5, 7($t8)
    addiu   $t5, $zero, (6 + 2 * \quad)
    sw      $t8, 0($t6)
    sb      $zero, 3($t6)
    sw      $t4, 0($t8)
    sb      $t5, 3($t8)
    addu    $t4, $t8, $zero
    addiu   $t8, $t8, 36  # Triangle retains an unused eight-byte gap.
    lui     $t2, 0xe100
    ori     $t2, $t2, 0x0640
    sw      $t2, 4($t8)
    addiu   $t5, $zero, 1
    sw      $t8, 0($t6)
    sb      $zero, 3($t6)
    sw      $t4, 0($t8)
    sb      $t5, 3($t8)
    j       .Lnext_face
     addiu  $t8, $t8, 8
.endif
.endm
