# void SetRotMatrix(MATRIX *matrix)
# Snapshot then publish only RT11..RT33; leave translation and other state alone.
.set noreorder
.set noat
.include "sdk_matrix_load.inc"
.text
.globl SetRotMatrix
.type SetRotMatrix, @function
SetRotMatrix:
    sdk_load_rotation
    jr      $ra
     nop
.size SetRotMatrix, . - SetRotMatrix
