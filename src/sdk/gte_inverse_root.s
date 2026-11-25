# long InvSquareRoot(long value, long *mantissa, long *exponent)
# Complete handwritten MSC02 entry. The shared reciprocal table is sampled
# before exponent then mantissa stores. Invalid count leaves both outputs alone.
.set noreorder
.set noat
.text
.globl InvSquareRoot
.type InvSquareRoot, @function
InvSquareRoot:
    mtc2    $a0, $30
    nop
    nop
    mfc2    $v0, $31
    addiu   $at, $zero, 32
    beq     $v0, $at, .Linvalid
     nop
    beq     $v0, $zero, .Linvalid
     nop
    andi    $t0, $v0, 1
    addiu   $at, $zero, -2
    and     $t2, $v0, $at
    addiu   $t1, $zero, 31
    sub     $t1, $t1, $t2
    sra     $t1, $t1, 1
    addi    $t3, $t2, -24
    bltz    $t3, .Lshift_right
     nop
    sllv    $t4, $a0, $t3
    beq     $zero, $zero, .Lsample
.Lshift_right:
     addiu  $t3, $zero, 24
    sub     $t3, $t3, $t2
    srav    $t4, $a0, $t3
.Lsample:
    addi    $t4, $t4, -64
    sll     $t4, $t4, 1
    lui     $t5, %hi(SdkInvSquareRootTable)
    addu    $t5, $t5, $t4
    lh      $t5, %lo(SdkInvSquareRootTable)($t5)
    sw      $t1, 0($a2)
    sw      $t5, 0($a1)
    addiu   $v0, $zero, 1
    jr      $ra
     nop
.Linvalid:
    jr      $ra
     addiu  $v0, $zero, -1
.size InvSquareRoot, .-InvSquareRoot
