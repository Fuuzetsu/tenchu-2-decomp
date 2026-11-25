# SVECTOR *ApplyMatrixSV(MATRIX *matrix, SVECTOR *input, SVECTOR *output)
# Saturated IR results, with the output's padding halfword retained. Rotation
# and both input words are consumed before output; translation is not applied.
.set noreorder
.set noat
.include "gte_macros.inc"
.include "sdk_matrix_load.inc"
.text
.globl ApplyMatrixSV
.type ApplyMatrixSV, @function
ApplyMatrixSV:
    sdk_load_rotation
    lwc2    $0, 0($a1)
    lwc2    $1, 4($a1)
    nop
    rtv0
    mfc2    $t0, $9
    mfc2    $t1, $10
    mfc2    $t2, $11
    sh      $t0, 0($a2)
    sh      $t1, 2($a2)
    sh      $t2, 4($a2)
    addu    $v0, $a2, $zero
    jr      $ra
     nop
.size ApplyMatrixSV, . - ApplyMatrixSV
