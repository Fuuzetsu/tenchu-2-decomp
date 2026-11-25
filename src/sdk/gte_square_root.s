# long SquareRoot0(long value)
# Handwritten PsyQ MSC01: leading-sign-bit reduction, signed halfword table,
# exponent restoration. Preserve COP2 latency, AT use and trapping arithmetic.
# Negative inputs retain unchecked reads into preceding SDK storage; -1 and 0
# take the zero return. The scalar arithmetic companion is tracked separately.
.set noreorder
.set noat
.text
.globl SquareRoot0
.type SquareRoot0, @function
SquareRoot0:
    mtc2    $a0, $30
    nop
    nop
    mfc2    $v0, $31
    addiu   $at, $zero, 32
    beq     $v0, $at, .Lzero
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
    lui     $t5, %hi(SdkSquareRootTable)
    addu    $t5, $t5, $t4
    lh      $t5, %lo(SdkSquareRootTable)($t5)
    nop
    sllv    $t5, $t5, $t1
    srl     $v0, $t5, 12
    jr      $ra
     nop
.Lzero:
    jr      $ra
     addiu  $v0, $zero, 0
.size SquareRoot0, .-SquareRoot0
