# MATRIX *RotMatrixX(long angle, MATRIX *matrix)
#
# Original SDK register/scheduling form, separate from matching C coverage.
# See nonmatching/sdk/gte_rotate_x.c for the independently checked scalar form.
# Rotate the Y/Z rows in place. The first row, padding and translation are retained.
# All six old coefficients are loaded before the first result store.
#
# t0=cosine, t1=signed sine; t2..t4=old Y row, t5..t7=old Z row.
# t8/t9 hold low-word products and their wrapped sums/differences. Every product
# uses MULTU's low word, followed by an arithmetic shift before halfword storage.
# Keep the original multiply latency slots and MFLO-to-next-MULT spacing.

.set noreorder
.set noat
.text
.globl RotMatrixX
.type RotMatrixX, @function
RotMatrixX:
    addu    $t7, $a0, $zero
    addu    $v0, $a1, $zero
    bgez    $t7, .Lpositive_angle
     andi   $t9, $t7, 4095
    negu    $t7, $t7
    # The original branch and its mask retain the INT_MIN wrapping path.
    bgez    $t7, .Lmagnitude_ready
     andi   $t7, $t7, 4095
.Lmagnitude_ready:
    sll     $t8, $t7, 2
    lui     $t9, %hi(SdkRotationTrig)
    addu    $t9, $t9, $t8
    lw      $t9, %lo(SdkRotationTrig)($t9)
    nop
    sll     $t6, $t9, 16
    sra     $t6, $t6, 16
    negu    $t1, $t6
    j       .Lrotate_rows
     sra    $t0, $t9, 16
.Lpositive_angle:
    sll     $t8, $t9, 2
    lui     $t9, %hi(SdkRotationTrig)
    addu    $t9, $t9, $t8
    lw      $t9, %lo(SdkRotationTrig)($t9)
    nop
    sll     $t8, $t9, 16
    sra     $t1, $t8, 16
    sra     $t0, $t9, 16
.Lrotate_rows:
    lh      $t2, 6($a1)
    lh      $t5, 12($a1)
    multu   $t0, $t2
    lh      $t3, 8($a1)
    lh      $t6, 14($a1)
    mflo    $t8
    lh      $t4, 10($a1)
    lh      $t7, 16($a1)
    multu   $t1, $t5
    nop
    nop
    mflo    $t9
    subu    $t9, $t8, $t9
    sra     $t8, $t9, 12
    multu   $t0, $t3
    sh      $t8, 6($a1)
    nop
    mflo    $t8
    nop
    nop
    multu   $t1, $t6
    nop
    nop
    mflo    $t9
    subu    $t9, $t8, $t9
    sra     $t8, $t9, 12
    multu   $t0, $t4
    sh      $t8, 8($a1)
    nop
    mflo    $t8
    nop
    nop
    multu   $t1, $t7
    nop
    nop
    mflo    $t9
    subu    $t9, $t8, $t9
    sra     $t8, $t9, 12
    multu   $t1, $t2
    sh      $t8, 10($a1)
    nop
    mflo    $t8
    nop
    nop
    multu   $t0, $t5
    nop
    nop
    mflo    $t9
    addu    $t9, $t8, $t9
    sra     $t8, $t9, 12
    multu   $t1, $t3
    sh      $t8, 12($a1)
    nop
    mflo    $t8
    nop
    nop
    multu   $t0, $t6
    nop
    nop
    mflo    $t9
    addu    $t9, $t8, $t9
    sra     $t8, $t9, 12
    multu   $t1, $t4
    sh      $t8, 14($a1)
    nop
    mflo    $t8
    nop
    nop
    multu   $t0, $t7
    nop
    nop
    mflo    $t9
    addu    $t9, $t8, $t9
    sra     $t8, $t9, 12
    sh      $t8, 16($a1)
    jr      $ra
     nop
.size RotMatrixX, . - RotMatrixX
