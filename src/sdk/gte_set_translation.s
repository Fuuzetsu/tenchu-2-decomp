# void SetTransMatrix(MATRIX *matrix)
# Snapshot all three full-word translations, then publish TRX/TRY/TRZ in order.
.set noreorder
.set noat
.text
.globl SetTransMatrix
.type SetTransMatrix, @function
SetTransMatrix:
    lw      $t0, 20($a0)
    lw      $t1, 24($a0)
    lw      $t2, 28($a0)
    ctc2    $t0, $5
    ctc2    $t1, $6
    ctc2    $t2, $7
    jr      $ra
     nop
.size SetTransMatrix, . - SetTransMatrix
