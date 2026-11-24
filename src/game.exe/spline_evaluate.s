# EvaluateSpline(SVECTOR *out, SplineControl *control, SplineBasisRow *basis)
#
# Load the first three Hermite coefficients into GTE V0. Construct the
# rotation matrix with each row [key0.axis, key1.axis, start_tangent.axis].
# MVMVA shifts their combined product by 12; MAC1..3 are read without IR
# saturation. The end-tangent term is multiplied and shifted separately
# on the CPU with a logical shift, then added before narrowing to short.
# The output pad and all control/key/basis storage remain untouched.
#
# a0=output, a1=control, a2=basis then fourth coefficient.
# v0=key0, v1=adjacent key1. GTE rotation matrix, V0 and MAC registers are
# scratch state here. Preserve the handwritten load/command scheduling.

.set noreorder
.text
.globl EvaluateSpline
.type EvaluateSpline, @function
EvaluateSpline:
    lw      $v0, 0($a1)
    lwc2    $0, 0($a2)
    lwc2    $1, 4($a2)
    addiu   $v1, $v0, 8
    lhu     $t0, 0($v1)
    lhu     $t1, 0($v0)
    lhu     $t2, 2($v0)
    lhu     $t3, 4($a1)
    lhu     $t4, 6($a1)
    lhu     $t5, 2($v1)
    lhu     $t6, 4($v1)
    lhu     $t7, 4($v0)
    sll     $t0, $t0, 16
    or      $t0, $t0, $t1
    sll     $t2, $t2, 16
    or      $t2, $t2, $t3
    sll     $t4, $t4, 16
    or      $t4, $t4, $t5
    sll     $t6, $t6, 16
    or      $t6, $t6, $t7
    lhu     $t7, 8($a1)
    ctc2    $t0, $0
    ctc2    $t2, $1
    ctc2    $t4, $2
    ctc2    $t6, $3
    ctc2    $t7, $4
    lh      $a2, 6($a2)
    lh      $t0, 12($a1)
    lh      $t1, 14($a1)
    lh      $t2, 16($a1)
    .word   0x4a486012  # MVMVA: sf=1, rotation matrix, V0, no translation, lm=0
    mult    $t0, $a2
    mflo    $t0
    srl     $t0, $t0, 12
    mult    $t1, $a2
    mflo    $t1
    srl     $t1, $t1, 12
    mult    $t2, $a2
    mflo    $t2
    srl     $t2, $t2, 12
    mfc2    $t3, $25
    mfc2    $t4, $26
    mfc2    $t5, $27
    addu    $t0, $t0, $t3
    addu    $t1, $t1, $t4
    addu    $t2, $t2, $t5
    sh      $t0, 0($a0)
    sh      $t1, 2($a0)
    sh      $t2, 4($a0)
    jr      $ra
     nop
.size EvaluateSpline, .-EvaluateSpline
