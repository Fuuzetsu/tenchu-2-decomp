# Mode 6: shaded wire outlines. The quad emits a four-point polyline and a
# separate closing segment. Triangle repeats vertex zero before termination.
.Lwire_triangle:
    mtc2    $t0, $17
    mtc2    $t1, $18
    mtc2    $t2, $19
    lw      $a0, 0($a0)
    lw      $a1, 0($a1)
    lw      $a2, 0($a2)
    .word   0x4b58002d  # AVSZ3
    mfc2    $t6, $7
    lbu     $t0, 12($v0)
    lbu     $t1, 14($v0)
    lbu     $t2, 16($v0)
    srl     $t6, $t6, 2
    face_lookup_colors 0
    sw      $a0, 8($t8)
    sw      $a1, 16($t8)
    sw      $a2, 24($t8)
    sw      $a0, 32($t8)
    sw      $t0, 4($t8)
    sw      $t1, 12($t8)
    sw      $t2, 20($t8)
    sw      $t0, 28($t8)
    lui     $t4, 0x5555
    ori     $t4, $t4, 0x5555
    sw      $t4, 36($t8)
    addiu   $t4, $zero, 0x5c
    sb      $t4, 7($t8)
    sll     $t6, $t6, 2
    face_link_packet 9, 40
.Lwire_quad:
    face_quad_depth
    lw      $a0, 0($a0)
    lw      $a1, 0($a1)
    lw      $a2, 0($a2)
    lw      $a3, 0($a3)
    lbu     $t0, 12($v0)
    lbu     $t1, 14($v0)
    lbu     $t2, 16($v0)
    lbu     $t3, 18($v0)
    face_lookup_colors 1
    sw      $a0, 8($t8)
    sw      $a1, 16($t8)
    sw      $a3, 24($t8)
    sw      $a2, 32($t8)
    sw      $t0, 4($t8)
    sw      $t1, 12($t8)
    sw      $t3, 20($t8)
    sw      $t2, 28($t8)
    lui     $t4, 0x5555
    ori     $t4, $t4, 0x5555
    sw      $t4, 36($t8)
    addiu   $t4, $zero, 0x5c
    sb      $t4, 7($t8)
    sw      $a0, 48($t8)
    sw      $a2, 56($t8)
    sw      $t0, 44($t8)
    sw      $t2, 52($t8)
    addiu   $t4, $zero, 0x50
    sb      $t4, 47($t8)
    sll     $t6, $t6, 2
    addu    $t6, $t6, $t7
    lw      $t0, 0($t6)
    addiu   $t4, $zero, 9
    addiu   $t5, $zero, 4
    addiu   $t1, $t8, 40
    sw      $t1, 0($t8)
    sb      $t4, 3($t8)
    sw      $t0, 40($t8)
    sb      $t5, 43($t8)
    sw      $t8, 0($t6)
    sb      $zero, 3($t6)
    j       .Lnext_face
     addiu  $t8, $t8, 60
