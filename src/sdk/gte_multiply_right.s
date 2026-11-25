# MATRIX *MulMatrix2(MATRIX *left, MATRIX *right): replace right's rotation.
.set noreorder
.set noat
.include "sdk_matrix_multiply.inc"
.text
.globl MulMatrix2
.type MulMatrix2, @function
MulMatrix2:
    sdk_multiply_rotation $a1
.size MulMatrix2, . - MulMatrix2
