.include "gte_macros.inc"
.include "sdk_matrix_load.inc"

# Compute A * B a column at a time. The GTE saturates each result to a signed
# halfword. Both complete inputs are consumed before any destination store.
# The last SWC2 writes a sign-extended IR3 word: it also overwrites MATRIX's
# padding halfword. Translation is retained. A0/A1 select the output owner.
.macro sdk_multiply_rotation destination
    sdk_load_rotation

    # First column of B, packed into VXY0/VZ0.
    lhu     $t0, 0($a1)
    lw      $t1, 4($a1)
    lw      $t2, 12($a1)
    lui     $at, 0xffff
    and     $t1, $t1, $at
    or      $t0, $t0, $t1
    mtc2    $t0, $0
    mtc2    $t2, $1
    nop
    rtv0

    # Load the second column while the first result completes.
    lhu     $t0, 2($a1)
    lw      $t1, 8($a1)
    lh      $t2, 14($a1)
    sll     $t1, $t1, 16
    or      $t0, $t0, $t1
    mfc2    $t3, $9
    mfc2    $t4, $10
    mfc2    $t5, $11
    mtc2    $t0, $0
    mtc2    $t2, $1
    nop
    rtv0

    # Third column. No output has been stored yet, including when A == B.
    lhu     $t0, 4($a1)
    lw      $t1, 8($a1)
    lw      $t2, 16($a1)
    lui     $at, 0xffff
    and     $t1, $t1, $at
    or      $t0, $t0, $t1
    mfc2    $t6, $9
    mfc2    $t7, $10
    mfc2    $t8, $11
    mtc2    $t0, $0
    mtc2    $t2, $1
    nop
    rtv0

    # Preserve the original packed store order: offsets 0, 12, 4, 8, 16.
    andi    $t3, $t3, 0xffff
    sll     $t6, $t6, 16
    or      $t6, $t6, $t3
    sw      $t6, 0(\destination)
    andi    $t5, $t5, 0xffff
    sll     $t8, $t8, 16
    or      $t8, $t8, $t5
    sw      $t8, 12(\destination)
    mfc2    $t0, $9
    mfc2    $t1, $10
    andi    $t0, $t0, 0xffff
    sll     $t4, $t4, 16
    or      $t0, $t0, $t4
    sw      $t0, 4(\destination)
    andi    $t7, $t7, 0xffff
    sll     $t1, $t1, 16
    or      $t1, $t1, $t7
    sw      $t1, 8(\destination)
    swc2    $11, 16(\destination)
    addu    $v0, \destination, $zero
    jr      $ra
     nop
.endm
