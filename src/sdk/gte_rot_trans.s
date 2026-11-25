# void RotTrans(SVECTOR *input, VECTOR *output, long *flags)
# Apply the live rotation and translation controls, store the three MAC words,
# then publish FLAG in the return delay slot. A null flags pointer still writes
# address zero (as used by the story camera); output padding is retained.
.set noreorder
.set noat
.include "gte_macros.inc"
.text
.globl RotTrans
.type RotTrans, @function
RotTrans:
    lwc2    $0, 0($a0)
    lwc2    $1, 4($a0)
    nop
    rtv0tr
    swc2    $25, 0($a1)
    swc2    $26, 4($a1)
    swc2    $27, 8($a1)
    cfc2    $v0, $31
    jr      $ra
     sw     $v0, 0($a2)
.size RotTrans, . - RotTrans
