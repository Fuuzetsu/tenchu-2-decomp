# VECTOR *ApplyMatrix(MATRIX *matrix, SVECTOR *input, VECTOR *output)
# The same transform as ApplyMatrixSV, but stores unsaturated MAC words.
# Input capture, GTE effects, padding retention and operation order stay exact.
.set noreorder
.set noat
.include "gte_macros.inc"
.include "sdk_matrix_load.inc"
.text
.globl ApplyMatrix
.type ApplyMatrix, @function
ApplyMatrix:
    sdk_load_rotation
    lwc2    $0, 0($a1)
    lwc2    $1, 4($a1)
    nop
    rtv0
    swc2    $25, 0($a2)
    swc2    $26, 4($a2)
    swc2    $27, 8($a2)
    addu    $v0, $a2, $zero
    jr      $ra
     nop
.size ApplyMatrix, . - ApplyMatrix
