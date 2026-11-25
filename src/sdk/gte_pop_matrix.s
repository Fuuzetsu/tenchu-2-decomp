# void PopMatrix(void)
# The SDK ignores arguments. A positive byte cursor is decremented and published
# BEFORE any slot is read; no upper/alignment check is added. This matters when
# the selected slot overlaps the cursor or other shared state.
.set noreorder
.set noat
.text
.globl PopMatrix
.type PopMatrix, @function
PopMatrix:
    lui     $t6, %hi(SdkMatrixStackState)
    lw      $t6, %lo(SdkMatrixStackState)($t6)
    nop
    bgtz    $t6, .Lrestore
     nop
    lui     $at, %hi(SdkMatrixSavedReturn)
    sw      $ra, %lo(SdkMatrixSavedReturn)($at)
    lui     $a0, %hi(SdkMatrixErrors + 49)
    jal     printf
     addiu  $a0, $a0, %lo(SdkMatrixErrors + 49)
    lui     $ra, %hi(SdkMatrixSavedReturn)
    lw      $ra, %lo(SdkMatrixSavedReturn)($ra)
    nop
    jr      $ra
     nop
.Lrestore:
    addi    $t6, $t6, -32
    lui     $at, %hi(SdkMatrixStackState)
    sw      $t6, %lo(SdkMatrixStackState)($at)
    lui     $t7, %hi(SdkMatrixStackState + 4)
    addiu   $t7, $t7, %lo(SdkMatrixStackState + 4)
    addu    $t7, $t7, $t6
    lw      $t0, 0($t7)
    lw      $t1, 4($t7)
    ctc2    $t0, $0
    ctc2    $t1, $1
    lw      $t0, 8($t7)
    lw      $t1, 12($t7)
    ctc2    $t0, $2
    ctc2    $t1, $3
    lw      $t0, 16($t7)
    nop
    ctc2    $t0, $4
    nop
    lw      $t0, 20($t7)
    lw      $t1, 24($t7)
    lw      $t2, 28($t7)
    ctc2    $t0, $5
    ctc2    $t1, $6
    ctc2    $t2, $7
    jr      $ra
     nop
.size PopMatrix, . - PopMatrix
