# void PushMatrix(void)
# Save RT11..RT33 and TRX/TRY/TRZ in eight control words. The signed byte cursor
# only has an upper check; negative and non-slot-aligned offsets remain unchecked.
# Capture/store control pairs in order, then advance the saved cursor by 32.
# The full-stack path uses a shared RA slot around printf, not an o32 stack frame.
.set noreorder
.set noat
.text
.globl PushMatrix
.type PushMatrix, @function
PushMatrix:
    lui     $t6, %hi(SdkMatrixStackState)
    lw      $t6, %lo(SdkMatrixStackState)($t6)
    nop
    slti    $at, $t6, 640
    bnez    $at, .Lsave
     nop
    lui     $at, %hi(SdkMatrixSavedReturn)
    sw      $ra, %lo(SdkMatrixSavedReturn)($at)
    lui     $a0, %hi(SdkMatrixErrors)
    jal     printf
     addiu  $a0, $a0, %lo(SdkMatrixErrors)
    lui     $ra, %hi(SdkMatrixSavedReturn)
    lw      $ra, %lo(SdkMatrixSavedReturn)($ra)
    nop
    jr      $ra
     nop
.Lsave:
    lui     $t7, %hi(SdkMatrixStackState + 4)
    addiu   $t7, $t7, %lo(SdkMatrixStackState + 4)
    addu    $t7, $t7, $t6
    cfc2    $t0, $0
    cfc2    $t1, $1
    sw      $t0, 0($t7)
    sw      $t1, 4($t7)
    cfc2    $t0, $2
    cfc2    $t1, $3
    sw      $t0, 8($t7)
    sw      $t1, 12($t7)
    cfc2    $t0, $4
    nop
    sw      $t0, 16($t7)
    cfc2    $t0, $5
    cfc2    $t1, $6
    cfc2    $t2, $7
    sw      $t0, 20($t7)
    sw      $t1, 24($t7)
    sw      $t2, 28($t7)
    addi    $t6, $t6, 32
    lui     $at, %hi(SdkMatrixStackState)
    sw      $t6, %lo(SdkMatrixStackState)($at)
    jr      $ra
     nop
.size PushMatrix, . - PushMatrix
