# MATRIX *MulMatrix(MATRIX *left, MATRIX *right): replace left's rotation.
# Exact COP2 implementation; scalar arithmetic companion is kept separately.
.set noreorder
.set noat
.include "sdk_matrix_multiply.inc"
.text
.globl MulMatrix
.type MulMatrix, @function
MulMatrix:
    sdk_multiply_rotation $a0
.size MulMatrix, . - MulMatrix
