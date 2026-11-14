# Near faces split into four textured packets at the same OT depth. XY
# interpolation uses signed floor averages; UV/color indices are unsigned.
# Corner colors retain the already faded values, but new edge/center colors
# use averages of the original face indices before looking up the palette.

.macro face_triangle_axis offset, load, store, shift
    \load   $t0, (8+\offset)($t8)
    \load   $t1, (20+\offset)($t8)
    \load   $t2, (32+\offset)($t8)
    addu    $a0, $t0, $t1
    \shift  $a0, $a0, 1
    addu    $a1, $t1, $t2
    \shift  $a1, $a1, 1
    addu    $a2, $t0, $t2
    \shift  $a2, $a2, 1
    \store  $a0, (0x14+\offset)($t8)
    \store  $a0, (0x30+\offset)($t8)
    \store  $a0, (0x80+\offset)($t8)
    \store  $a1, (0x48+\offset)($t8)
    \store  $a1, (0x64+\offset)($t8)
    \store  $a1, (0x8c+\offset)($t8)
    \store  $a2, (0x20+\offset)($t8)
    \store  $a2, (0x58+\offset)($t8)
    \store  $a2, (0x98+\offset)($t8)
    \store  $t1, (0x3c+\offset)($t8)
    \store  $t2, (0x70+\offset)($t8)
.endm

.macro face_edge_palette output, first, second
    addu    \output, \first, \second
    srl     \output, \output, 1
    sll     \output, \output, 2
    addu    \output, \output, $s0
.endm

.macro face_link_subdivision stride, words
    addu    $t6, $t6, $t7
    lw      $t0, 0($t6)
    addiu   $t1, $zero, \words
    addiu   $t2, $t8, \stride
    sw      $t2, 0($t8)
    sb      $t1, 3($t8)
    addiu   $t2, $t8, (2*\stride)
    sw      $t2, \stride($t8)
    sb      $t1, (\stride+3)($t8)
    addiu   $t2, $t8, (3*\stride)
    sw      $t2, (2*\stride)($t8)
    sb      $t1, (2*\stride+3)($t8)
    sw      $t0, (3*\stride)($t8)
    sb      $t1, (3*\stride+3)($t8)
    sw      $t8, 0($t6)
    sb      $zero, 3($t6)
    j       .Lnext_face
     addiu  $t8, $t8, (4*\stride)
.endm

.Lsubdivide_triangle:
    face_triangle_axis 0, lh, sh, sra
    face_triangle_axis 2, lh, sh, sra
    lh      $t0, 14($t8)
    lh      $t1, 26($t8)
    sh      $t0, 0x36($t8)
    sh      $t0, 0x5e($t8)
    sh      $t0, 0x86($t8)
    sh      $t1, 0x42($t8)
    sh      $t1, 0x6a($t8)
    sh      $t1, 0x92($t8)
    face_triangle_axis 4, lbu, sb, srl
    face_triangle_axis 5, lbu, sb, srl
    lw      $t3, 16($t8)
    lw      $t4, 28($t8)
    lbu     $a0, 12($v0)
    lbu     $a1, 14($v0)
    lbu     $a2, 16($v0)
    face_edge_palette $t0, $a0, $a1
    face_edge_palette $t1, $a1, $a2
    face_edge_palette $t2, $a0, $a2
    lw      $t0, 0($t0)
    lw      $t1, 0($t1)
    lw      $t2, 0($t2)
    sw      $t0, 0x10($t8)
    sw      $t0, 0x2c($t8)
    sw      $t0, 0x7c($t8)
    sw      $t1, 0x44($t8)
    sw      $t1, 0x60($t8)
    sw      $t1, 0x88($t8)
    sw      $t2, 0x1c($t8)
    sw      $t2, 0x54($t8)
    sw      $t2, 0x94($t8)
    sw      $t3, 0x38($t8)
    sw      $t4, 0x6c($t8)
    addiu   $t0, $zero, 0x34
    sb      $t0, 7($t8)
    sb      $t0, 0x2f($t8)
    sb      $t0, 0x57($t8)
    sb      $t0, 0x7f($t8)
    face_link_subdivision 40, 9

# Move an edge midpoint one pixel away from the quad center. Equality leaves
# it unchanged. This applies independently to X and Y, before narrowing.
.macro face_quad_edge output, first, second
    addu    \output, \first, \second
    sra     \output, \output, 1
    subu    $t5, \output, $t4
    bgtz    $t5, .Ledge_done_\@
     addiu  \output, \output, 1
    bltz    $t5, .Ledge_done_\@
     addiu  \output, \output, -2
    addiu   \output, \output, 1
.Ledge_done_\@:
.endm

.macro face_quad_axis offset
    lh      $t0, (8+\offset)($t8)
    lh      $t1, (20+\offset)($t8)
    lh      $t2, (32+\offset)($t8)
    lh      $t3, (44+\offset)($t8)
    addu    $t4, $t0, $t1
    addu    $t4, $t4, $t2
    addu    $t4, $t4, $t3
    sra     $t4, $t4, 2
    face_quad_edge $a0, $t0, $t1
    face_quad_edge $a1, $t1, $t3
    face_quad_edge $a2, $t2, $t3
    face_quad_edge $a3, $t0, $t2
    sh      $a0, (0x14+\offset)($t8)
    sh      $a0, (0x3c+\offset)($t8)
    sh      $a1, (0x60+\offset)($t8)
    sh      $a1, (0xb0+\offset)($t8)
    sh      $a2, (0x94+\offset)($t8)
    sh      $a2, (0xbc+\offset)($t8)
    sh      $a3, (0x20+\offset)($t8)
    sh      $a3, (0x70+\offset)($t8)
    sh      $t1, (0x48+\offset)($t8)
    sh      $t2, (0x88+\offset)($t8)
    sh      $t3, (0xc8+\offset)($t8)
    sh      $t4, (0x2c+\offset)($t8)
    sh      $t4, (0x54+\offset)($t8)
    sh      $t4, (0x7c+\offset)($t8)
    sh      $t4, (0xa4+\offset)($t8)
.endm

.macro face_quad_uv offset
    lbu     $t0, (12+\offset)($t8)
    lbu     $t1, (24+\offset)($t8)
    lbu     $t2, (36+\offset)($t8)
    lbu     $t3, (48+\offset)($t8)
    addu    $a0, $t0, $t1
    srl     $a0, $a0, 1
    addu    $a1, $t1, $t3
    srl     $a1, $a1, 1
    addu    $a2, $t2, $t3
    srl     $a2, $a2, 1
    addu    $a3, $t0, $t2
    srl     $a3, $a3, 1
    addu    $t0, $t0, $t1
    addu    $t4, $t2, $t3
    addu    $t0, $t0, $t4
    srl     $t0, $t0, 2
    sb      $a0, (0x18+\offset)($t8)
    sb      $a0, (0x40+\offset)($t8)
    sb      $a1, (0x64+\offset)($t8)
    sb      $a1, (0xb4+\offset)($t8)
    sb      $a2, (0x98+\offset)($t8)
    sb      $a2, (0xc0+\offset)($t8)
    sb      $a3, (0x24+\offset)($t8)
    sb      $a3, (0x74+\offset)($t8)
    sb      $t0, (0x30+\offset)($t8)
    sb      $t0, (0x58+\offset)($t8)
    sb      $t0, (0x80+\offset)($t8)
    sb      $t0, (0xa8+\offset)($t8)
    sb      $t1, (0x4c+\offset)($t8)
    sb      $t2, (0x8c+\offset)($t8)
    sb      $t3, (0xcc+\offset)($t8)
.endm

.Lsubdivide_quad:
    face_quad_axis 0
    face_quad_axis 2
    lh      $t0, 14($t8)
    lh      $t1, 26($t8)
    sh      $t0, 0x42($t8)
    sh      $t0, 0x76($t8)
    sh      $t0, 0xaa($t8)
    sh      $t1, 0x4e($t8)
    sh      $t1, 0x82($t8)
    sh      $t1, 0xb6($t8)
    face_quad_uv 0
    face_quad_uv 1
    lw      $t1, 16($t8)
    lw      $t2, 28($t8)
    lw      $t3, 40($t8)
    lbu     $a0, 12($v0)
    lbu     $a1, 14($v0)
    lbu     $a2, 16($v0)
    lbu     $a3, 18($v0)
    sw      $t1, 0x44($t8)
    sw      $t2, 0x84($t8)
    sw      $t3, 0xc4($t8)
    face_edge_palette $t0, $a0, $a1
    face_edge_palette $t1, $a1, $a3
    face_edge_palette $t2, $a2, $a3
    face_edge_palette $t3, $a0, $a2
    lw      $t0, 0($t0)
    lw      $t1, 0($t1)
    lw      $t2, 0($t2)
    lw      $t3, 0($t3)
    addu    $a0, $a0, $a1
    addu    $a2, $a2, $a3
    addu    $t4, $a0, $a2
    srl     $t4, $t4, 2
    sll     $t4, $t4, 2
    addu    $t4, $t4, $s0
    lw      $t4, 0($t4)
    sw      $t0, 0x10($t8)
    sw      $t0, 0x38($t8)
    sw      $t1, 0x5c($t8)
    sw      $t1, 0xac($t8)
    sw      $t2, 0x90($t8)
    sw      $t2, 0xb8($t8)
    sw      $t3, 0x1c($t8)
    sw      $t3, 0x6c($t8)
    sw      $t4, 0x28($t8)
    sw      $t4, 0x50($t8)
    sw      $t4, 0x78($t8)
    sw      $t4, 0xa0($t8)
    addiu   $t0, $zero, 0x3c
    sb      $t0, 7($t8)
    sb      $t0, 0x3b($t8)
    sb      $t0, 0x6f($t8)
    sb      $t0, 0xa3($t8)
    face_link_subdivision 52, 12
