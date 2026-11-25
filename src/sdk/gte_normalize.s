# Three public MSC02 normalization entries and their register-ABI arithmetic
# helper. VectorNormalS branches into VectorNormalSS's common short-store tail.
# All inputs are loaded before outputs, including in-place/overlapping vectors.
# The helper takes T0..T2, preserves A3 (saved return), returns length squared in
# V0 and normalized components in T0..T2. It is not a conventional C ABI function.
.set noreorder
.set noat
.text
.globl VectorNormalS, VectorNormal, VectorNormalSS, SdkNormalizeComponents
.type VectorNormalS, @function
VectorNormalS:
    lw      $t0, 0($a0)
    lw      $t1, 4($a0)
    lw      $t2, 8($a0)
    beq     $zero, $zero, .Lshort_result
     nop
.size VectorNormalS, .-VectorNormalS
.type VectorNormal, @function
VectorNormal:
    lw      $t0, 0($a0)
    lw      $t1, 4($a0)
    lw      $t2, 8($a0)
    addu    $a3, $ra, $zero
    jal     SdkNormalizeComponents
     nop
    sw      $t0, 0($a1)
    sw      $t1, 4($a1)
    sw      $t2, 8($a1)
    addu    $ra, $a3, $zero
    jr      $ra
     nop
.size VectorNormal, .-VectorNormal
.type VectorNormalSS, @function
VectorNormalSS:
    lh      $t0, 0($a0)
    lh      $t1, 2($a0)
    lh      $t2, 4($a0)
.Lshort_result:
    addu    $a3, $ra, $zero
    jal     SdkNormalizeComponents
     nop
    sh      $t0, 0($a1)
    sh      $t1, 2($a1)
    sh      $t2, 4($a1)
    addu    $ra, $a3, $zero
    jr      $ra
     nop
.size VectorNormalSS, .-VectorNormalSS
.type SdkNormalizeComponents, @function
SdkNormalizeComponents:
    # SQR consumes signed IR1..3; retain the original trapping ADD pair.
    mtc2    $t0, $9
    mtc2    $t1, $10
    mtc2    $t2, $11
    nop
    cop2    0x00a00428 # SQR, sf=0, lm=0
    mfc2    $t3, $25
    mfc2    $t4, $26
    mfc2    $t5, $27
    add     $t3, $t3, $t4
    add     $v0, $t3, $t5
    mtc2    $v0, $30
    nop
    nop
    mfc2    $v1, $31
    addiu   $at, $zero, -2
    and     $v1, $v1, $at
    addiu   $t6, $zero, 31
    sub     $t6, $t6, $v1
    sra     $t6, $t6, 1
    addi    $t3, $v1, -24
    bltz    $t3, .Lshift_right
     nop
    beq     $zero, $zero, .Lsample
     sllv   $t4, $v0, $t3
.Lshift_right:
    addiu   $t3, $zero, 24
    sub     $t3, $t3, $v1
    srav    $t4, $v0, $t3
.Lsample:
    # Zero length retains index -64; there is no special zero-vector path.
    addi    $t4, $t4, -64
    sll     $t4, $t4, 1
    lui     $t5, %hi(SdkInvSquareRootTable)
    addu    $t5, $t5, $t4
    lh      $t5, %lo(SdkInvSquareRootTable)($t5)
    nop
    mtc2    $t5, $8
    mtc2    $t0, $9
    mtc2    $t1, $10
    mtc2    $t2, $11
    nop
    nop
    cop2    0x0190003d # GPF, sf=0, lm=0
    mfc2    $t0, $25
    mfc2    $t1, $26
    mfc2    $t2, $27
    srav    $t0, $t0, $t6
    srav    $t1, $t1, $t6
    srav    $t2, $t2, $t6
    jr      $ra
     nop
.size SdkNormalizeComponents, .-SdkNormalizeComponents
