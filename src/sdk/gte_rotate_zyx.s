# MATRIX *RotMatrixZYX(SVECTOR *rotation, MATRIX *matrix)
#
# Reviewed SDK instruction form; scalar companion: nonmatching/sdk/gte_rotate_zyx.c.
# t0..t2 = cos X/Y/Z; t3..t5 = signed sin X/Y/Z. t6..t9 are products/scratch.
# Products wrap to words before each >>12; mixed products are not narrowed early.
# Z is sampled after m20/m21/m22 are written. Matrix padding/translation survive.

.set noreorder
.set noat
.text
.globl RotMatrixZYX
.type RotMatrixZYX, @function
RotMatrixZYX:
    lh      $t7, 0($a0)
    addu    $v0, $a1, $zero
    bgez    $t7, .Lx_positive
     andi   $t9, $t7, 4095
    negu    $t7, $t7
    bgez    $t7, .Lx_magnitude
     andi   $t7, $t7, 4095
.Lx_magnitude:
    sll     $t8, $t7, 2
    lui     $t9, %hi(SdkRotationTrig)
    addu    $t9, $t9, $t8
    lw      $t9, %lo(SdkRotationTrig)($t9)
    nop
    sll     $t6, $t9, 16
    sra     $t6, $t6, 16
    negu    $t3, $t6
    j       .Lx_ready
     sra    $t0, $t9, 16
.Lx_positive:
    sll     $t8, $t9, 2
    lui     $t9, %hi(SdkRotationTrig)
    addu    $t9, $t9, $t8
    lw      $t9, %lo(SdkRotationTrig)($t9)
    nop
    sll     $t8, $t9, 16
    sra     $t3, $t8, 16
    sra     $t0, $t9, 16
.Lx_ready:
    lh      $t7, 2($a0)
    nop
    bgez    $t7, .Ly_positive
     andi   $t9, $t7, 4095
    negu    $t7, $t7
    bgez    $t7, .Ly_magnitude
     andi   $t7, $t7, 4095
.Ly_magnitude:
    sll     $t8, $t7, 2
    lui     $t9, %hi(SdkRotationTrig)
    addu    $t9, $t9, $t8
    lw      $t9, %lo(SdkRotationTrig)($t9)
    nop
    sll     $t6, $t9, 16
    sra     $t6, $t6, 16
    negu    $t4, $t6
    j       .Ly_ready
     sra    $t1, $t9, 16
.Ly_positive:
    sll     $t8, $t9, 2
    lui     $t9, %hi(SdkRotationTrig)
    addu    $t9, $t9, $t8
    lw      $t9, %lo(SdkRotationTrig)($t9)
    nop
    sll     $t6, $t9, 16
    sra     $t4, $t6, 16
    negu    $t6, $t4
    sra     $t1, $t9, 16
.Ly_ready:
    multu   $t3, $t1
    lh      $t7, 4($a0)
    sh      $t6, 12($a1)          # m20 = -sin Y
    mflo    $t8
    sra     $t6, $t8, 12
    nop
    multu   $t0, $t1
    sh      $t6, 14($a1)          # m21 = sin X * cos Y
    bgez    $t7, .Lz_positive
     andi   $t9, $t7, 4095
    mflo    $t8
    sra     $t6, $t8, 12
    sh      $t6, 16($a1)          # m22 = cos X * cos Y
    negu    $t7, $t7
    bgez    $t7, .Lz_magnitude
     andi   $t7, $t7, 4095
.Lz_magnitude:
    sll     $t8, $t7, 2
    lui     $t9, %hi(SdkRotationTrig)
    addu    $t9, $t9, $t8
    lw      $t9, %lo(SdkRotationTrig)($t9)
    nop
    sll     $t8, $t9, 16
    sra     $t8, $t8, 16
    negu    $t5, $t8
    j       .Lz_ready
     sra    $t2, $t9, 16
.Lz_positive:
    mflo    $t7
    sra     $t6, $t7, 12
    sh      $t6, 16($a1)
    sll     $t8, $t9, 2
    lui     $t9, %hi(SdkRotationTrig)
    addu    $t9, $t9, $t8
    lw      $t9, %lo(SdkRotationTrig)($t9)
    nop
    sll     $t8, $t9, 16
    sra     $t5, $t8, 16
    sra     $t2, $t9, 16
.Lz_ready:
    multu   $t1, $t2
    nop
    nop
    mflo    $t7
    sra     $t6, $t7, 12
    sh      $t6, 0($a1)           # m00 = cos Y * cos Z
    multu   $t5, $t1
    nop
    nop
    mflo    $t7
    sra     $t6, $t7, 12
    nop
    multu   $t3, $t4
    sh      $t6, 6($a1)           # m10 = sin Z * cos Y
    nop
    mflo    $t7
    sra     $t8, $t7, 12          # sxsy, full word
    nop
    multu   $t8, $t2
    nop
    nop
    mflo    $t7
    sra     $t6, $t7, 12
    nop
    multu   $t5, $t0
    nop
    nop
    mflo    $t7
    sra     $t9, $t7, 12
    subu    $t7, $t6, $t9
    multu   $t0, $t2
    sh      $t7, 2($a1)           # m01 = sxsy*cz - sz*cx
    nop
    mflo    $t6
    sra     $t7, $t6, 12
    nop
    multu   $t8, $t5
    nop
    nop
    mflo    $t6
    sra     $t9, $t6, 12
    addu    $t6, $t9, $t7
    multu   $t4, $t0
    sh      $t6, 8($a1)           # m11 = sxsy*sz + cx*cz
    nop
    mflo    $t7
    sra     $t8, $t7, 12          # sycx, full word
    nop
    multu   $t8, $t2
    nop
    nop
    mflo    $t7
    sra     $t6, $t7, 12
    nop
    multu   $t3, $t5
    nop
    nop
    mflo    $t7
    sra     $t9, $t7, 12
    addu    $t7, $t6, $t9
    multu   $t3, $t2
    sh      $t7, 4($a1)           # m02 = sycx*cz + sx*sz
    nop
    mflo    $t6
    sra     $t7, $t6, 12
    nop
    multu   $t8, $t5
    nop
    nop
    mflo    $t6
    sra     $t9, $t6, 12
    subu    $t6, $t9, $t7
    sh      $t6, 10($a1)          # m12 = sycx*sz - sx*cz
    jr      $ra
     nop
.size RotMatrixZYX, . - RotMatrixZYX
